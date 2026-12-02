#!/usr/bin/env python3
"""Build and offline-verify the M1.6D-E6 alignment-corrected 64 MiB control."""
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
OUT = BASE / 'build/m1.6d-e6'
DEST = PROJECT / 'artifacts/M1.6D-E6'
SOURCE = BASE / 'src/sdm845-mainline-linux'
MK = BASE / 'bootimg/m1.3a/tools/mkbootimg'
KERNEL = PROJECT / 'artifacts/m1.3a/Image.gz-dtb'
C4 = PROJECT / 'artifacts/M1.6D-C4/boot-m1.6d-c4-64m-control.img'
RESCUE = PROJECT / 'artifacts/m1.3b/initramfs-m1.3b-debug.cpio.gz'
KH = '48d6c199785bab24ce548e7c9337b5196aba42a1f325c353ea42559d9d65b408'
RH = '7cf368584d08d09b93cb89aeac4e9f7304839aaf1edb6da9de1f17cde9801443'
C4H = '52473999812cb29f164ea9680161805c79ded9c625043d538176e10ec3f29531'
MKH = '37d84b3d162e0bc62e36c1f4e1c63c85ea0caa9f29be023eb2f8efe006ad948c'
CMD = 'rdinit=/init loglevel=8 ignore_loglevel printk.time=1 panic=0 console=tty0'
RAMDISK_SIZE = 64 * 1024 * 1024
CPIO_SIZE = 65297920
C4_PADDING = 270
E6_PADDING = 272
C4_RESCUE_OFFSET = 65298190
E6_RESCUE_OFFSET = 65298192
LARGE_FILE_SIZE = 65297408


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


def extract(path: Path, offset: int, size: int, dest: Path) -> None:
    with path.open('rb') as src, dest.open('xb') as out:
        src.seek(offset)
        left = size
        while left:
            block = src.read(min(left, 4 * 1024 * 1024))
            assert block
            out.write(block)
            left -= len(block)


def parse_newc(data: bytes) -> list[dict]:
    entries = []
    pos = 0
    while pos + 110 <= len(data):
        header = data[pos:pos + 110]
        assert header[:6] == b'070701'
        fields = [int(header[6 + i * 8:14 + i * 8], 16) for i in range(13)]
        name_start = pos + 110
        name_end = name_start + fields[11]
        name_raw = data[name_start:name_end]
        assert len(name_raw) == fields[11] and name_raw.endswith(b'\0')
        name = name_raw[:-1].decode('ascii')
        content = align(name_end, 4)
        data_end = content + fields[6]
        next_pos = align(data_end, 4)
        assert next_pos <= len(data)
        entries.append({'name': name, 'fields': fields, 'content': content,
                        'data_end': data_end, 'next': next_pos})
        pos = next_pos
        if name == 'TRAILER!!!':
            break
    assert entries and entries[-1]['name'] == 'TRAILER!!!'
    assert data[entries[-1]['next']:] == bytes(len(data) - entries[-1]['next'])
    return entries


def record(fields: list[int]) -> dict:
    names = ('ino', 'mode', 'uid', 'gid', 'nlink', 'mtime', 'filesize',
             'devmajor', 'devminor', 'rdevmajor', 'rdevminor', 'namesize', 'check')
    return dict(zip(names, fields))


assert not OUT.exists(), 'Refusing to overwrite E6 build staging'
assert not DEST.exists(), 'Refusing to overwrite E6 artifacts'
assert C4.is_file() and C4.stat().st_size == 79212544 and sha256(C4) == C4H
assert KERNEL.is_file() and KERNEL.stat().st_size == 12098320 and sha256(KERNEL) == KH
assert RESCUE.is_file() and RESCUE.stat().st_size == 1810674 and sha256(RESCUE) == RH
assert MK.is_dir() and sha256(MK / 'mkbootimg.py') == MKH
commit = subprocess.check_output(['git', '-c', f'safe.directory={SOURCE}', '-C', str(SOURCE), 'rev-parse', 'HEAD'], text=True).strip()
assert commit == '85f1df2a4ec71d7a91dd95a7a49f889d1595ffa8'
source = (SOURCE / 'init/initramfs.c').read_text()
assert 'while (byte_count && *victim == \'\\0\')' in source
assert 'if (byte_count && (this_header & 3))' in source
assert 'unpack_to_rootfs' in source and 'write_buffer' in source

OUT.mkdir(parents=True)
c4h, c4raw = parse_header(C4)
assert c4h['version'] == 1 and c4h['page_size'] == 4096 and c4h['header_size'] == 1648
assert c4h['cmdline'] == CMD and c4h['kernel_size'] == 12098320
assert c4h['ramdisk_size'] == RAMDISK_SIZE and c4h['ramdisk_addr'] == 0x1000000
c4_ramdisk_offset = c4h['page_size'] + align(c4h['kernel_size'], c4h['page_size'])
c4_ramdisk = OUT / 'extracted-c4-ramdisk.bin'
extract(C4, c4_ramdisk_offset, RAMDISK_SIZE, c4_ramdisk)
assert c4_ramdisk.stat().st_size == RAMDISK_SIZE
c4_data = c4_ramdisk.read_bytes()
cpio = OUT / 'frozen-c4-first-member.cpio'
cpio.write_bytes(c4_data[:CPIO_SIZE])
assert cpio.stat().st_size == CPIO_SIZE and cpio.read_bytes()[:6] == b'070701'
entries = parse_newc(cpio.read_bytes())
assert [e['name'] for e in entries] == ['largecontrol.bin', 'TRAILER!!!']
large, trailer = entries
large_rec, trailer_rec = record(large['fields']), record(trailer['fields'])
assert large_rec['mode'] == stat.S_IFREG | 0o400
assert large_rec['uid'] == 0 and large_rec['gid'] == 0 and large_rec['filesize'] == LARGE_FILE_SIZE
assert trailer_rec['filesize'] == 0
cpio_data = cpio.read_bytes()
assert cpio_data[large['content']:large['data_end']] == bytes(LARGE_FILE_SIZE)
assert cpio_data[trailer['next']:] == bytes(CPIO_SIZE - trailer['next'])
assert c4_data[CPIO_SIZE:C4_RESCUE_OFFSET] == bytes(C4_PADDING)
rescue = OUT / 'frozen-c4-rescue.cpio.gz'
rescue.write_bytes(c4_data[C4_RESCUE_OFFSET:])
assert rescue.stat().st_size == 1810674 and sha256(rescue) == RH
assert rescue.read_bytes() == RESCUE.read_bytes()
gzip.decompress(rescue.read_bytes())
assert C4_RESCUE_OFFSET == CPIO_SIZE + C4_PADDING and C4_RESCUE_OFFSET % 4 == 2

ramdisk = OUT / 'ramdisk-m1.6d-e6-aligned-64m-control.bin'
ramdisk.write_bytes(cpio_data + bytes(E6_PADDING) + rescue.read_bytes())
assert ramdisk.stat().st_size == 67108866
ramdisk_data = ramdisk.read_bytes()
assert ramdisk_data[:CPIO_SIZE] == cpio_data
assert ramdisk_data[CPIO_SIZE:E6_RESCUE_OFFSET] == bytes(E6_PADDING)
assert ramdisk_data[E6_RESCUE_OFFSET:] == rescue.read_bytes()
assert E6_RESCUE_OFFSET == CPIO_SIZE + E6_PADDING and E6_RESCUE_OFFSET % 4 == 0

image = OUT / 'boot-m1.6d-e6-aligned-64m-control.img'
subprocess.run(['python3', str(MK / 'mkbootimg.py'), '--kernel', str(KERNEL), '--ramdisk', str(ramdisk),
                '--header_version', '1', '--base', '0', '--kernel_offset', '0x8000',
                '--ramdisk_offset', '0x1000000', '--second_offset', '0', '--tags_offset', '0x100',
                '--pagesize', '4096', '--cmdline', CMD, '--output', str(image)], check=True)
ih, raw = parse_header(image)
assert ih['version'] == 1 and ih['page_size'] == 4096 and ih['header_size'] == 1648
assert ih['cmdline'] == CMD and ih['kernel_size'] == 12098320 and ih['ramdisk_size'] == 67108866
assert ih['ramdisk_addr'] == 0x1000000 and ih['second_size'] == 0 and ih['recovery_dtbo_size'] == 0
masked, reference = bytearray(raw), bytearray(c4raw)
for lo, hi in ((16, 20), (576, 608)):
    masked[lo:hi] = reference[lo:hi] = bytes(hi - lo)
assert masked == reference, 'unexpected boot header difference'
expected_size = ih['page_size'] + align(ih['kernel_size'], ih['page_size']) + align(ih['ramdisk_size'], ih['page_size'])
assert expected_size == 79216640 and image.stat().st_size == expected_size

unpacked = OUT / 'unpacked'
with (OUT / 'unpack.txt').open('w') as log:
    subprocess.run(['python3', str(MK / 'unpack_bootimg.py'), '--boot_img', str(image), '--out', str(unpacked)], stdout=log, check=True)
assert sha256(unpacked / 'kernel') == KH and sha256(unpacked / 'ramdisk') == sha256(ramdisk)
unpacked_data = (unpacked / 'ramdisk').read_bytes()
assert unpacked_data[:CPIO_SIZE] == cpio_data
assert unpacked_data[CPIO_SIZE:E6_RESCUE_OFFSET] == bytes(E6_PADDING)
assert unpacked_data[E6_RESCUE_OFFSET:] == rescue.read_bytes()

ramdisk_hash, image_hash = sha256(ramdisk), sha256(image)
DEST.mkdir(parents=True)
shutil.copyfile(image, DEST / image.name)
(DEST / 'parameters.txt').write_text('\n'.join([
    'M1.6D-E6 alignment-corrected 64 MiB-class initramfs control', 'RAM-BOOT ONLY / DO NOT FLASH',
    f'c4_image_size={C4.stat().st_size}', f'c4_image_sha256={C4H}', f'header_version={ih["version"]}',
    'base=0x00000000', 'kernel_offset=0x00008000', 'ramdisk_offset=0x01000000', 'second_offset=0',
    'tags_offset=0x00000100', 'page_size=4096', f'cmdline={CMD}', f'kernel_size=12098320', f'kernel_sha256={KH}',
    f'cpio_size={CPIO_SIZE}', f'cpio_sha256={sha256(cpio)}', f'largecontrol_size={large_rec["filesize"]}',
    'largecontrol_mode=0100400', 'largecontrol_uid=0', 'largecontrol_gid=0', 'largecontrol_all_zero=yes',
    f'c4_padding={C4_PADDING}', f'c4_rescue_offset={C4_RESCUE_OFFSET}', 'c4_rescue_offset_mod4=2',
    f'outer_padding={E6_PADDING}', f'rescue_offset={E6_RESCUE_OFFSET}', 'rescue_offset_mod4=0',
    f'rescue_size={rescue.stat().st_size}', f'rescue_sha256={RH}', f'ramdisk_size={ramdisk.stat().st_size}',
    f'ramdisk_sha256={ramdisk_hash}', f'boot_size={image.stat().st_size}', f'boot_sha256={image_hash}',
    f'kernel_source_commit={commit}', f'mkbootimg_sha256={MKH}',
    'difference_from_c4=outer padding 270 to 272 only; derived offset/size/ID/hash change',
    'unexpected_differences=none', 'offline_verification=PASS',
]) + '\n')
(DEST / 'alignment-audit.txt').write_text('\n'.join([
    'M1.6D-E6 frozen C4 extraction and parser-boundary audit', f'source_commit={commit}', 'source=init/initramfs.c',
    'do_reset=skip NUL while byte_count; if byte_count and (this_header & 3), error("broken padding")',
    '', 'C4: cpio_size=65297920 padding=270 rescue_offset=65298190 mod4=2 parser_alignment=INVALID',
    'E6: cpio_size=65297920 padding=272 rescue_offset=65298192 mod4=0 parser_alignment=VALID',
    'ramdisk_size=67108866 (64 MiB + 2 bytes)', 'header_declared_ramdisk_interval=[0x01000000,0x05000002)',
    'This is a frozen-parser boundary audit, not a simulation of complete boot execution.',
]) + '\n')
(DEST / 'SHA256SUMS').write_text('\n'.join([
    f'{image_hash}  {image.name}', f'{sha256(DEST / "parameters.txt")}  parameters.txt',
    f'{sha256(DEST / "alignment-audit.txt")}  alignment-audit.txt',
]) + '\n')
report = {'classification': 'OFFLINE ARTIFACT REVIEW PASS — READY FOR E6 DEVICE TEST',
          'c4_image_size': C4.stat().st_size, 'c4_image_sha256': C4H, 'source_commit': commit,
          'cpio_size': CPIO_SIZE, 'cpio_sha256': sha256(cpio), 'largecontrol_size': large_rec['filesize'],
          'largecontrol_mode': oct(large_rec['mode']), 'largecontrol_uid': large_rec['uid'],
          'largecontrol_gid': large_rec['gid'], 'largecontrol_all_zero': True, 'c4_padding': C4_PADDING,
          'c4_rescue_offset': C4_RESCUE_OFFSET, 'c4_rescue_offset_mod4': 2, 'outer_padding': E6_PADDING,
          'rescue_offset': E6_RESCUE_OFFSET, 'rescue_offset_mod4': 0, 'rescue_size': rescue.stat().st_size,
          'rescue_sha256': RH, 'ramdisk_size': ramdisk.stat().st_size, 'ramdisk_sha256': ramdisk_hash,
          'boot_size': image.stat().st_size, 'boot_sha256': image_hash, 'kernel_size': KERNEL.stat().st_size,
          'kernel_sha256': KH, 'mkbootimg_sha256': MKH, 'header': ih, 'expected_image_size': expected_size,
          'unexpected_differences': 'none', 'offline_verification': 'PASS'}
(OUT / 'offline-report.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report, indent=2))
