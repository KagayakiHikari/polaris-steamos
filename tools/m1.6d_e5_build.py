#!/usr/bin/env python3
"""Build and offline-verify the M1.6D-E5 alignment-corrected tiny control."""
from __future__ import annotations

import gzip
import hashlib
import json
import shutil
import struct
import subprocess
from pathlib import Path

PROJECT = Path('/mnt/c/polaris-project')
BASE = Path('/home/project-user/mix2s-steamos-build')
OUT = BASE / 'build/m1.6d-e5'
DEST = PROJECT / 'artifacts/M1.6D-E5'
SOURCE = BASE / 'src/sdm845-mainline-linux'
MK = BASE / 'bootimg/m1.3a/tools/mkbootimg'
KERNEL = PROJECT / 'artifacts/m1.3a/Image.gz-dtb'
E4_CPIO = BASE / 'build/m1.6d-e4/tinycontrol.cpio'
E4_IMAGE = PROJECT / 'artifacts/M1.6D-E4/boot-m1.6d-e4-tinyconcat.img'
RESCUE = PROJECT / 'artifacts/m1.3b/initramfs-m1.3b-debug.cpio.gz'
KH = '48d6c199785bab24ce548e7c9337b5196aba42a1f325c353ea42559d9d65b408'
RH = '7cf368584d08d09b93cb89aeac4e9f7304839aaf1edb6da9de1f17cde9801443'
E4_CPIO_H = '19b1a5196236e112228b1986ff6f21f0d07f7b4aca9ba7ec30c0efca8301012f'
E4_H = 'e1bac2ab1d9d3f657c558a6fde35fa50d9ddb7bf94cd4d1e9d699ee545da91e8'
CMD = 'rdinit=/init loglevel=8 ignore_loglevel printk.time=1 panic=0 console=tty0'
PADDING = 272
E4_PADDING = 270


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        while block := f.read(4 * 1024 * 1024):
            h.update(block)
    return h.hexdigest()


def align(n: int, a: int) -> int:
    return (n + a - 1) // a * a


def header(path: Path) -> tuple[dict, bytes]:
    raw = path.read_bytes()[:4096]
    assert raw[:8] == b'ANDROID!'
    names = ('kernel_size', 'kernel_addr', 'ramdisk_size', 'ramdisk_addr',
             'second_size', 'second_addr', 'tags_addr', 'page_size', 'version', 'os_version')
    h = dict(zip(names, struct.unpack_from('<10I', raw, 8)))
    h['cmdline'] = (raw[64:576].split(b'\0', 1)[0] + raw[608:1632].split(b'\0', 1)[0]).decode()
    h['recovery_dtbo_size'], h['recovery_dtbo_offset'], h['header_size'] = struct.unpack_from('<IQI', raw, 1632)
    return h, raw


def extract(path: Path, offset: int, size: int, dest: Path) -> None:
    with path.open('rb') as src, dest.open('wb') as out:
        src.seek(offset)
        left = size
        while left:
            block = src.read(min(left, 4 * 1024 * 1024))
            assert block
            out.write(block)
            left -= len(block)


assert not OUT.exists(), 'Refusing to overwrite E5 build staging'
assert not DEST.exists(), 'Refusing to overwrite E5 artifacts'
assert E4_CPIO.is_file() and sha256(E4_CPIO) == E4_CPIO_H
assert E4_CPIO.stat().st_size == 4608
assert E4_IMAGE.is_file() and sha256(E4_IMAGE) == E4_H
assert KERNEL.stat().st_size == 12098320 and sha256(KERNEL) == KH
assert RESCUE.stat().st_size == 1810674 and sha256(RESCUE) == RH
assert sha256(MK / 'mkbootimg.py') == '37d84b3d162e0bc62e36c1f4e1c63c85ea0caa9f29be023eb2f8efe006ad948c'

OUT.mkdir(parents=True)
cpio = E4_CPIO.read_bytes()
rescue = RESCUE.read_bytes()
ramdisk = OUT / 'ramdisk-m1.6d-e5-aligned-tinyconcat.bin'
ramdisk.write_bytes(cpio + bytes(PADDING) + rescue)
rescue_offset = len(cpio) + PADDING
assert len(cpio) == 4608 and PADDING == 272 and rescue_offset == 4880
assert rescue_offset % 4 == 0
assert ramdisk.stat().st_size == 1815554
data = ramdisk.read_bytes()
assert data[len(cpio):rescue_offset] == bytes(PADDING)
assert data[rescue_offset:] == rescue
assert hashlib.sha256(data[rescue_offset:]).hexdigest() == RH
gzip.decompress(data[rescue_offset:])

e4h, e4raw = header(E4_IMAGE)
image = OUT / 'boot-m1.6d-e5-aligned-tinyconcat.img'
subprocess.run([
    'python3', str(MK / 'mkbootimg.py'), '--kernel', str(KERNEL), '--ramdisk', str(ramdisk),
    '--header_version', '1', '--base', '0', '--kernel_offset', '0x8000',
    '--ramdisk_offset', '0x1000000', '--second_offset', '0', '--tags_offset', '0x100',
    '--pagesize', '4096', '--cmdline', CMD, '--output', str(image)
], check=True)
ih, raw = header(image)
assert ih['version'] == 1 and ih['page_size'] == 4096 and ih['header_size'] == 1648
assert ih['kernel_size'] == 12098320 and ih['ramdisk_size'] == 1815554
assert ih['ramdisk_addr'] == 0x1000000 and ih['cmdline'] == CMD
assert ih['second_size'] == 0 and ih['recovery_dtbo_size'] == 0
masked, reference = bytearray(raw), bytearray(e4raw)
for lo, hi in ((16, 20), (576, 608)):
    masked[lo:hi] = reference[lo:hi] = bytes(hi - lo)
assert masked == reference
formula = ih['page_size'] + align(ih['kernel_size'], ih['page_size']) + align(ih['ramdisk_size'], ih['page_size'])
assert image.stat().st_size == formula

unpacked = OUT / 'unpacked'
with (OUT / 'unpack.txt').open('w') as log:
    subprocess.run(['python3', str(MK / 'unpack_bootimg.py'), '--boot_img', str(image), '--out', str(unpacked)], stdout=log, check=True)
assert sha256(unpacked / 'kernel') == KH
assert sha256(unpacked / 'ramdisk') == sha256(ramdisk)
extracted = (unpacked / 'ramdisk').read_bytes()
assert extracted[:len(cpio)] == cpio
assert extracted[len(cpio):rescue_offset] == bytes(PADDING)
assert extracted[rescue_offset:] == rescue

DEST.mkdir(parents=True)
alignment_lines = [
    'M1.6D frozen-kernel initramfs transition arithmetic audit',
    'source_commit=85f1df2a4ec71d7a91dd95a7a49f889d1595ffa8',
    'source=init/initramfs.c',
    'do_reset=skip NUL while byte_count; if byte_count and (this_header & 3), error("broken padding")',
    '',
    'experiment,cpio_end_or_preceding_member,padding,next_member_offset,offset_mod4,parser_aligned_transition',
    'D-B,542731264,395,542731659,3,NO',
    'C1,501505536,270,501505806,2,NO',
    'C2,266624512,270,266624782,2,NO',
    'C3,132406784,270,132407054,2,NO',
    'C4,65297920,270,65298190,2,NO',
    'E4,4608,270,4878,2,NO',
    'E5,4608,272,4880,0,YES',
    '',
    'This is a boundary arithmetic audit, not proof that any device reached the parser.',
]
(DEST / 'alignment-audit.txt').write_text('\n'.join(alignment_lines) + '\n')

report = {
    'classification': 'OFFLINE ARTIFACT REVIEW PASS — READY FOR E5 DEVICE TEST',
    'source_commit': '85f1df2a4ec71d7a91dd95a7a49f889d1595ffa8',
    'cpio_size': len(cpio), 'cpio_sha256': E4_CPIO_H,
    'outer_padding': PADDING, 'rescue_offset': rescue_offset,
    'rescue_offset_mod4': rescue_offset % 4, 'rescue_size': len(rescue), 'rescue_sha256': RH,
    'ramdisk_size': ramdisk.stat().st_size, 'ramdisk_sha256': sha256(ramdisk),
    'boot_size': image.stat().st_size, 'boot_sha256': sha256(image),
    'kernel_size': KERNEL.stat().st_size, 'kernel_sha256': KH,
    'header': ih, 'difference_from_e4': 'outer padding 270 to 272; ramdisk/rescue offset and derived image ID/hash',
    'unexpected_differences': 'none', 'offline_verification': 'PASS',
}
shutil.copyfile(image, DEST / image.name)
(DEST / 'parameters.txt').write_text('\n'.join([
    'M1.6D-E5 alignment-corrected tiny concatenated initramfs control', 'RAM-BOOT ONLY / DO NOT FLASH',
    'header_version=1', 'base=0x00000000', 'kernel_offset=0x00008000', 'ramdisk_offset=0x01000000',
    'second_offset=0', 'tags_offset=0x00000100', 'page_size=4096', f'cmdline={CMD}',
    'kernel_size=12098320', f'kernel_sha256={KH}', f'exact_e4_cpio_size={len(cpio)}', f'exact_e4_cpio_sha256={E4_CPIO_H}',
    f'outer_padding={PADDING}', f'rescue_offset={rescue_offset}', f'rescue_offset_mod4={rescue_offset % 4}',
    f'rescue_size={len(rescue)}', f'rescue_sha256={RH}', f'ramdisk_size={ramdisk.stat().st_size}',
    f'ramdisk_sha256={sha256(ramdisk)}', f'boot_size={image.stat().st_size}', f'boot_sha256={sha256(image)}',
    'mkbootimg_sha256=37d84b3d162e0bc62e36c1f4e1c63c85ea0caa9f29be023eb2f8efe006ad948c',
    'difference_from_e4=outer padding 270 to 272 only; derived offsets/sizes/ID/hash change', 'offline_verification=PASS',
]) + '\n')
(DEST / 'SHA256SUMS').write_text('\n'.join([
    f'{sha256(image)}  {image.name}', f'{sha256(DEST / "parameters.txt")}  parameters.txt', f'{sha256(DEST / "alignment-audit.txt")}  alignment-audit.txt',
]) + '\n')
(OUT / 'offline-report.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report, indent=2))
