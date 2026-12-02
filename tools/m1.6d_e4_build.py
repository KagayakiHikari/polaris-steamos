#!/usr/bin/env python3
"""Build and offline-verify the authorized M1.6D-E4 tiny concatenated control."""
from __future__ import annotations

import gzip
import hashlib
import json
import shutil
import stat
import struct
import subprocess
from pathlib import Path

PROJECT = Path('/mnt/c/polaris-project')
BASE = Path('/home/project-user/mix2s-steamos-build')
OUT = BASE / 'build/m1.6d-e4'
DEST = PROJECT / 'artifacts/M1.6D-E4'
SOURCE = BASE / 'src/sdm845-mainline-linux'
GEN = SOURCE / 'usr/gen_init_cpio'
MK = BASE / 'bootimg/m1.3a/tools/mkbootimg'
KERNEL = PROJECT / 'artifacts/m1.3a/Image.gz-dtb'
PROVEN = PROJECT / 'artifacts/m1.3b/boot-m1.3b-firstboot.img'
RESCUE = PROJECT / 'artifacts/m1.3b/initramfs-m1.3b-debug.cpio.gz'
C4 = PROJECT / 'artifacts/M1.6D-C4/boot-m1.6d-c4-64m-control.img'
KH = '48d6c199785bab24ce548e7c9337b5196aba42a1f325c353ea42559d9d65b408'
RH = '7cf368584d08d09b93cb89aeac4e9f7304839aaf1edb6da9de1f17cde9801443'
C4H = '52473999812cb29f164ea9680161805c79ded9c625043d538176e10ec3f29531'
CMD = 'rdinit=/init loglevel=8 ignore_loglevel printk.time=1 panic=0 console=tty0'
CPIO_MTIME = 1789667144
PADDING = 270


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        while block := f.read(4 * 1024 * 1024):
            h.update(block)
    return h.hexdigest()


def align(n: int, a: int) -> int:
    return (n + a - 1) // a * a


def parse_header(path: Path) -> tuple[dict, bytes]:
    raw = path.read_bytes()[:4096]
    assert raw[:8] == b'ANDROID!'
    names = ('kernel_size', 'kernel_addr', 'ramdisk_size', 'ramdisk_addr',
             'second_size', 'second_addr', 'tags_addr', 'page_size', 'version', 'os_version')
    h = dict(zip(names, struct.unpack_from('<10I', raw, 8)))
    h['cmdline'] = (raw[64:576].split(b'\0', 1)[0] + raw[608:1632].split(b'\0', 1)[0]).decode()
    h['recovery_dtbo_size'], h['recovery_dtbo_offset'], h['header_size'] = struct.unpack_from('<IQI', raw, 1632)
    return h, raw


def newc_fields(raw: bytes) -> list[int]:
    assert len(raw) == 110 and raw[:6] == b'070701'
    return [int(raw[6 + i * 8:14 + i * 8], 16) for i in range(13)]


def parse_newc(data: bytes) -> list[dict]:
    entries = []
    pos = 0
    while pos + 110 <= len(data):
        fields = newc_fields(data[pos:pos + 110])
        name_start = pos + 110
        name_end = name_start + fields[11]
        name_raw = data[name_start:name_end]
        assert name_raw.endswith(b'\0')
        name = name_raw[:-1].decode('ascii')
        content = align(name_end, 4)
        next_pos = align(content + fields[6], 4)
        entries.append({'name': name, 'fields': fields, 'header_offset': pos,
                        'content_offset': content, 'next_offset': next_pos})
        pos = next_pos
        if name == 'TRAILER!!!':
            break
    return entries


def extract(path: Path, offset: int, size: int, dest: Path) -> None:
    with path.open('rb') as src, dest.open('wb') as out:
        src.seek(offset)
        left = size
        while left:
            block = src.read(min(left, 4 * 1024 * 1024))
            assert block
            out.write(block)
            left -= len(block)


def entry_record(fields: list[int]) -> dict:
    keys = ('ino', 'mode', 'uid', 'gid', 'nlink', 'mtime', 'filesize',
            'devmajor', 'devminor', 'rdevmajor', 'rdevminor', 'namesize', 'check')
    return dict(zip(keys, fields))


assert not OUT.exists(), 'Refusing to overwrite E4 build staging'
assert not DEST.exists(), 'Refusing to overwrite E4 artifacts'
assert GEN.is_file() and MK.is_dir()
assert KERNEL.stat().st_size == 12098320 and sha256(KERNEL) == KH
assert sha256(RESCUE) == RH and RESCUE.stat().st_size == 1810674
assert sha256(C4) == C4H and C4.stat().st_size == 79212544

OUT.mkdir(parents=True)
source_file = OUT / 'largecontrol.bin'
source_file.write_bytes(bytes(4096))
assert source_file.stat().st_size == 4096 and source_file.read_bytes() == bytes(4096)
manifest = OUT / 'tinycontrol.list'
manifest.write_text(f'file /largecontrol.bin {source_file} 0400 0 0\n')
archive = OUT / 'tinycontrol.cpio'
with archive.open('wb') as out:
    subprocess.run([str(GEN), '-t', str(CPIO_MTIME), str(manifest)], stdout=out, check=True)
archive_bytes = archive.read_bytes()
entries = parse_newc(archive_bytes)
assert [e['name'] for e in entries] == ['largecontrol.bin', 'TRAILER!!!']
first, trailer = entries
first_fields = entry_record(first['fields'])
trailer_fields = entry_record(trailer['fields'])
assert first_fields['mode'] == stat.S_IFREG | 0o400
assert first_fields['uid'] == 0 and first_fields['gid'] == 0 and first_fields['filesize'] == 4096
assert first_fields['mtime'] == CPIO_MTIME and trailer_fields['filesize'] == 0
assert archive_bytes[first['content_offset']:first['content_offset'] + 4096] == bytes(4096)
assert archive.stat().st_size >= trailer['next_offset']
assert archive_bytes[trailer['next_offset']:] == bytes(archive.stat().st_size - trailer['next_offset'])

rescue = RESCUE.read_bytes()
assert len(rescue) == 1810674 and hashlib.sha256(rescue).hexdigest() == RH
gzip.decompress(rescue)
ramdisk = OUT / 'ramdisk-m1.6d-e4-tinyconcat.bin'
ramdisk.write_bytes(archive_bytes + bytes(PADDING) + rescue)
rescue_offset = len(archive_bytes) + PADDING
assert ramdisk.stat().st_size == rescue_offset + len(rescue)
assert ramdisk.read_bytes()[len(archive_bytes):rescue_offset] == bytes(PADDING)
assert ramdisk.read_bytes()[rescue_offset:] == rescue

c4h, c4raw = parse_header(C4)
assert c4h['version'] == 1 and c4h['page_size'] == 4096 and c4h['header_size'] == 1648
assert c4h['cmdline'] == CMD
image = OUT / 'boot-m1.6d-e4-tinyconcat.img'
subprocess.run([
    'python3', str(MK / 'mkbootimg.py'), '--kernel', str(KERNEL), '--ramdisk', str(ramdisk),
    '--header_version', '1', '--base', '0', '--kernel_offset', '0x8000',
    '--ramdisk_offset', '0x1000000', '--second_offset', '0', '--tags_offset', '0x100',
    '--pagesize', '4096', '--cmdline', CMD, '--output', str(image)
], check=True)
ih, raw = parse_header(image)
assert ih['version'] == 1 and ih['page_size'] == 4096 and ih['header_size'] == 1648
assert ih['kernel_size'] == 12098320 and ih['ramdisk_size'] == ramdisk.stat().st_size
assert ih['ramdisk_addr'] == 0x1000000 and ih['cmdline'] == CMD
assert ih['second_size'] == 0 and ih['recovery_dtbo_size'] == 0
assert ih['kernel_size'] == c4h['kernel_size'] and ih['kernel_addr'] == c4h['kernel_addr']
masked, reference = bytearray(raw), bytearray(c4raw)
for lo, hi in ((16, 20), (576, 608)):
    masked[lo:hi] = reference[lo:hi] = bytes(hi - lo)
assert masked == reference
formula = ih['page_size'] + align(ih['kernel_size'], ih['page_size']) + align(ih['ramdisk_size'], ih['page_size'])
assert image.stat().st_size == formula

unpacked = OUT / 'unpacked'
subprocess.run(['python3', str(MK / 'unpack_bootimg.py'), '--boot_img', str(image), '--out', str(unpacked)],
               stdout=(OUT / 'unpack.txt').open('w'), check=True)
assert sha256(unpacked / 'kernel') == KH
assert sha256(unpacked / 'ramdisk') == sha256(ramdisk)
extracted = (unpacked / 'ramdisk').read_bytes()
assert extracted[:len(archive_bytes)] == archive_bytes
assert extracted[len(archive_bytes):rescue_offset] == bytes(PADDING)
assert extracted[rescue_offset:] == rescue

report = {
    'classification': 'OFFLINE ARTIFACT REVIEW PASS — READY FOR E4 DEVICE TEST',
    'control_file_size': 4096,
    'control_file_sha256': sha256(source_file),
    'cpio_size': archive.stat().st_size,
    'cpio_sha256': sha256(archive),
    'cpio_trailer_end': trailer['next_offset'],
    'cpio_trailing_zero_padding': archive.stat().st_size - trailer['next_offset'],
    'cpio_entries': [entry_record(first['fields']), entry_record(trailer['fields'])],
    'padding': PADDING,
    'rescue_offset': rescue_offset,
    'rescue_size': len(rescue),
    'rescue_sha256': RH,
    'ramdisk_size': ramdisk.stat().st_size,
    'ramdisk_sha256': sha256(ramdisk),
    'boot_size': image.stat().st_size,
    'boot_sha256': sha256(image),
    'kernel_size': KERNEL.stat().st_size,
    'kernel_sha256': KH,
    'header': ih,
    'header_difference_from_c4': 'ramdisk_size and derived 20-byte image ID only',
    'mkbootimg_sha256': sha256(MK / 'mkbootimg.py'),
    'kernel_source_commit': subprocess.check_output(['git', '-c', f'safe.directory={SOURCE}', '-C', str(SOURCE), 'rev-parse', 'HEAD'], text=True).strip(),
    'offline_verification': 'PASS',
}
DEST.mkdir(parents=True)
shutil.copyfile(image, DEST / image.name)
(DEST / 'parameters.txt').write_text('\n'.join([
    'M1.6D-E4 tiny concatenated initramfs structure control', 'RAM-BOOT ONLY / DO NOT FLASH',
    'header_version=1', 'base=0x00000000', 'kernel_offset=0x00008000',
    'ramdisk_offset=0x01000000', 'second_offset=0', 'tags_offset=0x00000100', 'page_size=4096',
    f'cmdline={CMD}', f'kernel_size={KERNEL.stat().st_size}', f'kernel_sha256={KH}',
    'control_file=/largecontrol.bin', 'control_file_size=4096', f'control_file_sha256={sha256(source_file)}',
    f'cpio_size={archive.stat().st_size}', f'cpio_sha256={sha256(archive)}',
    f'cpio_trailer_end={trailer["next_offset"]}', f'cpio_trailing_zero_padding={archive.stat().st_size - trailer["next_offset"]}',
    'control_mode=0100400', 'control_uid=0', 'control_gid=0', f'cpio_mtime={CPIO_MTIME}',
    f'padding={PADDING}', f'rescue_offset={rescue_offset}', f'rescue_size={len(rescue)}', f'rescue_sha256={RH}',
    f'ramdisk_size={ramdisk.stat().st_size}', f'ramdisk_sha256={sha256(ramdisk)}',
    f'boot_size={image.stat().st_size}', f'boot_sha256={sha256(image)}',
    f'mkbootimg_sha256={sha256(MK / "mkbootimg.py")}',
    'difference_from_c4=control filesize/ramdisk size and derived hashes only', 'offline_verification=PASS',
]) + '\n')
(DEST / 'SHA256SUMS').write_text('\n'.join([
    f'{sha256(image)}  {image.name}',
    f'{sha256(DEST / "parameters.txt")}  parameters.txt',
]) + '\n')
(OUT / 'offline-report.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report, indent=2))
