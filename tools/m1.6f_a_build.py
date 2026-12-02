#!/usr/bin/env python3
"""Build and offline-audit the M1.6F-A tiny CRC32-XZ -> gzip control."""
from __future__ import annotations

import hashlib
import json
import lzma
import shutil
import struct
import subprocess
from pathlib import Path

PROJECT = Path('/mnt/c/polaris-project')
BASE = Path('/home/project-user/mix2s-steamos-build')
STAGE = BASE / 'build/m1.6f-a'
DEST = PROJECT / 'artifacts/M1.6F-A'
CPIO = BASE / 'build/m1.6d-e4/tinycontrol.cpio'
RESCUE = PROJECT / 'artifacts/m1.3b/initramfs-m1.3b-debug.cpio.gz'
KERNEL = PROJECT / 'artifacts/m1.3a/Image.gz-dtb'
MKDIR = BASE / 'bootimg/m1.3a/tools/mkbootimg'
MKBOOT = MKDIR / 'mkbootimg.py'
UNPACK = MKDIR / 'unpack_bootimg.py'
SOURCE = BASE / 'src/sdm845-mainline-linux'
KERNEL_COMMIT = '85f1df2a4ec71d7a91dd95a7a49f889d1595ffa8'
CPIO_SHA = '19b1a5196236e112228b1986ff6f21f0d07f7b4aca9ba7ec30c0efca8301012f'
RESCUE_SHA = '7cf368584d08d09b93cb89aeac4e9f7304839aaf1edb6da9de1f17cde9801443'
KERNEL_SHA = '48d6c199785bab24ce548e7c9337b5196aba42a1f325c353ea42559d9d65b408'
MKBOOT_SHA = '37d84b3d162e0bc62e36c1f4e1c63c85ea0caa9f29be023eb2f8efe006ad948c'
CMDLINE = 'rdinit=/init loglevel=8 ignore_loglevel printk.time=1 panic=0 console=tty0'


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        while block := f.read(4 * 1024 * 1024):
            h.update(block)
    return h.hexdigest()


def sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def align(n: int, a: int = 4) -> int:
    return (n + a - 1) // a * a


def parse_header(path: Path) -> dict:
    raw = path.read_bytes()[:4096]
    assert raw[:8] == b'ANDROID!'
    names = ('kernel_size', 'kernel_addr', 'ramdisk_size', 'ramdisk_addr',
             'second_size', 'second_addr', 'tags_addr', 'page_size', 'version', 'os_version')
    h = dict(zip(names, struct.unpack_from('<10I', raw, 8)))
    h['cmdline'] = (raw[64:576].split(b'\0', 1)[0] + raw[608:1632].split(b'\0', 1)[0]).decode()
    h['header_size'] = struct.unpack_from('<I', raw, 1644)[0]
    return h


def extract(path: Path, offset: int, size: int, out: Path) -> None:
    with path.open('rb') as src, out.open('wb') as dst:
        src.seek(offset)
        left = size
        while left:
            block = src.read(min(left, 4 * 1024 * 1024))
            assert block
            dst.write(block)
            left -= len(block)


def parse_newc(data: bytes) -> list[dict]:
    entries = []
    pos = 0
    while True:
        assert data[pos:pos + 6] == b'070701', pos
        fields = [int(data[pos + 6 + i * 8:pos + 14 + i * 8], 16) for i in range(13)]
        mode, uid, gid, filesize, namesize = fields[1], fields[2], fields[3], fields[6], fields[11]
        name_start = pos + 110
        name_end = name_start + namesize
        name = data[name_start:name_end - 1].decode()
        file_start = align(name_end)
        file_end = file_start + filesize
        entries.append({'name': name, 'mode': mode, 'uid': uid, 'gid': gid,
                        'size': filesize, 'data_start': file_start, 'data_end': file_end})
        pos = align(file_end)
        if name == 'TRAILER!!!':
            # The frozen E5 4608-byte cpio contains 260 trailing NUL bytes
            # after the aligned TRAILER!!! record. Preserve those exact bytes;
            # they are part of the required identity, not regenerated padding.
            assert data[pos:] == bytes(len(data) - pos), (pos, len(data))
            return entries


def stream_xz_consumed(blob: bytes) -> tuple[int, bytes]:
    dec = lzma.LZMADecompressor(format=lzma.FORMAT_XZ)
    output = bytearray()
    pos = 0
    step = 4096
    while pos < len(blob) and not dec.eof:
        end = min(pos + step, len(blob))
        piece = blob[pos:end]
        output.extend(dec.decompress(piece))
        if dec.eof:
            consumed = end - len(dec.unused_data)
            return consumed, bytes(output)
        pos = end
    raise AssertionError('XZ stream did not reach EOF')


def run_capture(args: list[str]) -> str:
    return subprocess.run(args, check=True, text=True, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT).stdout


assert not STAGE.exists(), 'Refusing to overwrite M1.6F-A staging'
assert not DEST.exists(), 'Refusing to overwrite M1.6F-A artifacts'
assert CPIO.is_file() and CPIO.stat().st_size == 4608 and sha(CPIO) == CPIO_SHA
assert RESCUE.is_file() and RESCUE.stat().st_size == 1810674 and sha(RESCUE) == RESCUE_SHA
assert KERNEL.is_file() and KERNEL.stat().st_size == 12098320 and sha(KERNEL) == KERNEL_SHA
assert MKBOOT.is_file() and sha(MKBOOT) == MKBOOT_SHA
assert subprocess.check_output(['git', '-C', str(SOURCE), 'rev-parse', 'HEAD'], text=True).strip() == KERNEL_COMMIT

STAGE.mkdir(parents=True)
DEST.mkdir(parents=True)
cpio = CPIO.read_bytes()
rescue = RESCUE.read_bytes()
entries = parse_newc(cpio)
large = next(e for e in entries if e['name'] == 'largecontrol.bin')
assert large['size'] == 4096 and large['mode'] & 0o7777 == 0o400 and large['uid'] == 0 and large['gid'] == 0
assert cpio[large['data_start']:large['data_end']] == bytes(4096)
assert entries[-1]['name'] == 'TRAILER!!!'

tiny_cpio = STAGE / 'tiny-e5-newc.cpio'
tiny_xz = STAGE / 'tiny-e5-newc-crc32.xz'
ramdisk = STAGE / 'ramdisk-m1.6f-a-tiny-crc32-xz-gzip-control.bin'
tiny_cpio.write_bytes(cpio)
subprocess.run(['xz', '--check=crc32', '--threads=1', '-6', '-c', str(tiny_cpio)],
               check=True, stdout=tiny_xz.open('wb'))
xz_bytes = tiny_xz.read_bytes()
assert xz_bytes[:6] == bytes.fromhex('fd377a585a00')
assert xz_bytes[7] == 1
assert run_capture(['xz', '-t', str(tiny_xz)]) == ''
xz_list = run_capture(['xz', '--list', '--verbose', str(tiny_xz)])
decompressed = STAGE / 'tiny-e5-newc-decompressed.cpio'
subprocess.run(['xz', '-d', '-c', str(tiny_xz)], check=True, stdout=decompressed.open('wb'))
assert decompressed.stat().st_size == 4608 and sha(decompressed) == CPIO_SHA and decompressed.read_bytes() == cpio

ramdisk.write_bytes(xz_bytes + rescue)
combined = ramdisk.read_bytes()
rescue_offset = len(xz_bytes)
assert combined[rescue_offset:rescue_offset + 2] == b'\x1f\x8b'
consumed, stream_out = stream_xz_consumed(combined)
assert consumed == rescue_offset and stream_out == cpio
rescue_check = STAGE / 'rescue-check.gz'
rescue_check.write_bytes(combined[consumed:])
assert run_capture(['gzip', '-t', str(rescue_check)]) == ''
assert sha(rescue_check) == RESCUE_SHA

image = STAGE / 'boot-m1.6f-a-tiny-crc32-xz-gzip-control.img'
subprocess.run([
    'python3', str(MKBOOT), '--kernel', str(KERNEL), '--ramdisk', str(ramdisk),
    '--header_version', '1', '--base', '0x00000000', '--kernel_offset', '0x00008000',
    '--ramdisk_offset', '0x01000000', '--second_offset', '0x00000000',
    '--tags_offset', '0x00000100', '--pagesize', '4096', '--cmdline', CMDLINE,
    '--output', str(image)
], check=True)
h = parse_header(image)
assert h['version'] == 1 and h['page_size'] == 4096 and h['header_size'] == 1648
assert h['kernel_size'] == 12098320 and h['ramdisk_size'] == len(combined)
assert h['ramdisk_addr'] == 0x01000000 and h['cmdline'] == CMDLINE
assert h['second_size'] == 0
kernel_off = h['page_size']
ramdisk_off = kernel_off + align(h['kernel_size'], h['page_size'])
extracted_kernel = STAGE / 'extracted-kernel'
extracted_ramdisk = STAGE / 'extracted-ramdisk'
extract(image, kernel_off, h['kernel_size'], extracted_kernel)
extract(image, ramdisk_off, h['ramdisk_size'], extracted_ramdisk)
assert sha(extracted_kernel) == KERNEL_SHA and sha(extracted_ramdisk) == sha(ramdisk)
extracted = extracted_ramdisk.read_bytes()
consumed2, stream_out2 = stream_xz_consumed(extracted)
assert consumed2 == rescue_offset and stream_out2 == cpio
assert sha_bytes(extracted[consumed2:]) == RESCUE_SHA

shutil.copyfile(tiny_xz, DEST / tiny_xz.name)
shutil.copyfile(ramdisk, DEST / ramdisk.name)
shutil.copyfile(image, DEST / image.name)
(DEST / 'xz-list.txt').write_text(xz_list)
(DEST / 'parameters.txt').write_text('\n'.join([
    'M1.6F-A TINY CRC32 XZ -> proven gzip rescue control', 'RAM-BOOT ONLY / DO NOT FLASH',
    f'source_commit={KERNEL_COMMIT}', f'cpio_size={len(cpio)}', f'cpio_sha256={CPIO_SHA}',
    f'xz_size={len(xz_bytes)}', f'xz_sha256={sha(tiny_xz)}', f'xz_header={xz_bytes[:12].hex()}',
    'xz_check_id=1', 'xz_check=CRC32', 'xz_threads=1', 'xz_preset=6',
    'decompressed_size=4608', f'decompressed_sha256={sha(decompressed)}',
    f'rescue_offset={rescue_offset}', f'rescue_magic={combined[rescue_offset:rescue_offset+2].hex()}',
    f'rescue_size={len(rescue)}', f'rescue_sha256={RESCUE_SHA}',
    f'combined_ramdisk_size={len(combined)}', f'combined_ramdisk_sha256={sha(ramdisk)}',
    'outer_padding=0', 'header_version=1', 'base=0x00000000', 'kernel_offset=0x00008000',
    'ramdisk_offset=0x01000000', 'second_offset=0x00000000', 'tags_offset=0x00000100',
    'page_size=4096', f'cmdline={CMDLINE}', f'kernel_size={KERNEL.stat().st_size}',
    f'kernel_sha256={KERNEL_SHA}', f'boot_size={image.stat().st_size}', f'boot_sha256={sha(image)}',
    f'mkbootimg_sha256={MKBOOT_SHA}', 'offline_review=PASS',
]) + '\n')

report = {
    'classification': 'OFFLINE ARTIFACT REVIEW PASS — READY FOR M1.6F-A DEVICE TEST',
    'kernel_commit': KERNEL_COMMIT, 'cpio_size': len(cpio), 'cpio_sha256': CPIO_SHA,
    'xz_size': len(xz_bytes), 'xz_sha256': sha(tiny_xz), 'xz_header': xz_bytes[:12].hex(),
    'xz_check_id': 1, 'xz_check': 'CRC32', 'decompressed_size': len(stream_out),
    'decompressed_sha256': sha(decompressed), 'xz_consumed': consumed,
    'rescue_offset': rescue_offset, 'rescue_size': len(rescue), 'rescue_sha256': RESCUE_SHA,
    'combined_ramdisk_size': len(combined), 'combined_ramdisk_sha256': sha(ramdisk),
    'boot_size': image.stat().st_size, 'boot_sha256': sha(image), 'kernel_sha256': KERNEL_SHA,
    'header': h, 'outer_padding': 0, 'offline_review': 'PASS',
}
(DEST / 'audit-report.json').write_text(json.dumps(report, indent=2) + '\n')
(DEST / 'SHA256SUMS').write_text('\n'.join(
    f'{sha(p)}  {p.name}' for p in [DEST / image.name, DEST / ramdisk.name, DEST / tiny_xz.name,
                                     DEST / 'parameters.txt', DEST / 'xz-list.txt', DEST / 'audit-report.json']) + '\n')
print(json.dumps(report, indent=2))
