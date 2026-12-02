#!/usr/bin/env python3
"""Build and offline-verify the M1.6D-E10 aligned 44 MiB-class control."""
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
OUT = BASE / 'build/m1.6d-e10'
DEST = PROJECT / 'artifacts/M1.6D-E10'
SOURCE = BASE / 'src/sdm845-mainline-linux'
GEN = SOURCE / 'usr/gen_init_cpio'
MK = BASE / 'bootimg/m1.3a/tools/mkbootimg'
KERNEL = PROJECT / 'artifacts/m1.3a/Image.gz-dtb'
RESCUE = PROJECT / 'artifacts/m1.3b/initramfs-m1.3b-debug.cpio.gz'
E9_IMAGE = PROJECT / 'artifacts/M1.6D-E9/boot-m1.6d-e9-aligned-40m-control.img'
E8_IMAGE = PROJECT / 'artifacts/M1.6D-E8/boot-m1.6d-e8-aligned-48m-control.img'
KH = '48d6c199785bab24ce548e7c9337b5196aba42a1f325c353ea42559d9d65b408'
RH = '7cf368584d08d09b93cb89aeac4e9f7304839aaf1edb6da9de1f17cde9801443'
E9H = '970dec707905fda0475b0256f8d01b009d3a994be9454bd7143a8b4512fbfb21'
E8H = 'bdc0ef3f4cfe3af56710059f176c00eb5aa4325de2e23ad8433f92ef3b1e254b'
MKH = '37d84b3d162e0bc62e36c1f4e1c63c85ea0caa9f29be023eb2f8efe006ad948c'
CMD = 'rdinit=/init loglevel=8 ignore_loglevel printk.time=1 panic=0 console=tty0'
CPIO_MTIME = 1789667144
CONTROL_SIZE = 44325888
CPIO_SIZE = 44326400
PADDING = 272
RESCUE_OFFSET = 44326672
RAMDISK_SIZE = 46137346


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


def parse_newc(data: bytes) -> list[dict]:
    entries = []
    pos = 0
    while pos + 110 <= len(data):
        raw = data[pos:pos + 110]
        assert raw[:6] == b'070701'
        fields = [int(raw[6 + i * 8:14 + i * 8], 16) for i in range(13)]
        name_start = pos + 110
        name_end = name_start + fields[11]
        name_raw = data[name_start:name_end]
        assert name_raw.endswith(b'\0')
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


assert not OUT.exists(), 'Refusing to overwrite E10 build staging'
assert not DEST.exists(), 'Refusing to overwrite E10 artifacts'
assert GEN.is_file() and MK.is_dir()
assert KERNEL.is_file() and KERNEL.stat().st_size == 12098320 and sha256(KERNEL) == KH
assert RESCUE.is_file() and RESCUE.stat().st_size == 1810674 and sha256(RESCUE) == RH
assert E9_IMAGE.is_file() and sha256(E9_IMAGE) == E9H
assert E8_IMAGE.is_file() and sha256(E8_IMAGE) == E8H
assert sha256(MK / 'mkbootimg.py') == MKH
commit = subprocess.check_output(['git', '-c', f'safe.directory={SOURCE}', '-C', str(SOURCE), 'rev-parse', 'HEAD'], text=True).strip()
assert commit == '85f1df2a4ec71d7a91dd95a7a49f889d1595ffa8'
source = (SOURCE / 'init/initramfs.c').read_text()
assert 'if (byte_count && (this_header & 3))' in source

OUT.mkdir(parents=True)
large_file = OUT / 'largecontrol.bin'
with large_file.open('wb') as f:
    f.truncate(CONTROL_SIZE)
assert large_file.stat().st_size == CONTROL_SIZE
manifest = OUT / 'largecontrol.list'
manifest.write_text(f'file /largecontrol.bin {large_file} 0400 0 0\n')
cpio = OUT / 'largecontrol.cpio'
with cpio.open('xb') as f:
    subprocess.run([str(GEN), '-t', str(CPIO_MTIME), str(manifest)], stdout=f, check=True)
assert cpio.stat().st_size == CPIO_SIZE
cpio_data = cpio.read_bytes()
entries = parse_newc(cpio_data)
assert [e['name'] for e in entries] == ['largecontrol.bin', 'TRAILER!!!']
large, trailer = entries
large_rec, trailer_rec = record(large['fields']), record(trailer['fields'])
assert large_rec['mode'] == stat.S_IFREG | 0o400
assert large_rec['uid'] == 0 and large_rec['gid'] == 0
assert large_rec['filesize'] == CONTROL_SIZE and large_rec['mtime'] == CPIO_MTIME
assert trailer_rec['filesize'] == 0
assert cpio_data[large['content']:large['data_end']] == bytes(CONTROL_SIZE)
assert cpio_data[trailer['next']:] == bytes(CPIO_SIZE - trailer['next'])

rescue_data = RESCUE.read_bytes()
assert len(rescue_data) == 1810674 and sha256(RESCUE) == RH
gzip.decompress(rescue_data)
assert RESCUE_OFFSET == CPIO_SIZE + PADDING and RESCUE_OFFSET % 4 == 0
ramdisk = OUT / 'ramdisk-m1.6d-e10-aligned-44m-control.bin'
ramdisk.write_bytes(cpio_data + bytes(PADDING) + rescue_data)
assert ramdisk.stat().st_size == RAMDISK_SIZE
ramdisk_data = ramdisk.read_bytes()
assert ramdisk_data[:CPIO_SIZE] == cpio_data
assert ramdisk_data[CPIO_SIZE:RESCUE_OFFSET] == bytes(PADDING)
assert ramdisk_data[RESCUE_OFFSET:] == rescue_data

image = OUT / 'boot-m1.6d-e10-aligned-44m-control.img'
subprocess.run(['python3', str(MK / 'mkbootimg.py'), '--kernel', str(KERNEL), '--ramdisk', str(ramdisk),
                '--header_version', '1', '--base', '0', '--kernel_offset', '0x8000',
                '--ramdisk_offset', '0x1000000', '--second_offset', '0', '--tags_offset', '0x100',
                '--pagesize', '4096', '--cmdline', CMD, '--output', str(image)], check=True)
ih, raw = header(image)
assert ih['version'] == 1 and ih['page_size'] == 4096 and ih['header_size'] == 1648
assert ih['kernel_size'] == 12098320 and ih['ramdisk_size'] == RAMDISK_SIZE
assert ih['ramdisk_addr'] == 0x1000000 and ih['cmdline'] == CMD
assert ih['second_size'] == 0 and ih['recovery_dtbo_size'] == 0
for reference_path in (E9_IMAGE, E8_IMAGE):
    _, reference_raw = header(reference_path)
    masked, reference = bytearray(raw), bytearray(reference_raw)
    for lo, hi in ((16, 20), (576, 608)):
        masked[lo:hi] = reference[lo:hi] = bytes(hi - lo)
    assert masked == reference, f'unexpected header difference vs {reference_path}'
expected_size = ih['page_size'] + align(ih['kernel_size'], ih['page_size']) + align(RAMDISK_SIZE, ih['page_size'])
assert expected_size == 58245120 and image.stat().st_size == expected_size

unpacked = OUT / 'unpacked'
with (OUT / 'unpack.txt').open('w') as log:
    subprocess.run(['python3', str(MK / 'unpack_bootimg.py'), '--boot_img', str(image), '--out', str(unpacked)], stdout=log, check=True)
assert sha256(unpacked / 'kernel') == KH and sha256(unpacked / 'ramdisk') == sha256(ramdisk)
unpacked_data = (unpacked / 'ramdisk').read_bytes()
assert unpacked_data[:CPIO_SIZE] == cpio_data
assert unpacked_data[CPIO_SIZE:RESCUE_OFFSET] == bytes(PADDING)
assert unpacked_data[RESCUE_OFFSET:] == rescue_data

ramdisk_hash, image_hash = sha256(ramdisk), sha256(image)
DEST.mkdir(parents=True)
shutil.copyfile(image, DEST / image.name)
(DEST / 'parameters.txt').write_text('\n'.join([
    'M1.6D-E10 alignment-corrected 44 MiB-class initramfs control', 'RAM-BOOT ONLY / DO NOT FLASH',
    f'header_version={ih["version"]}', 'base=0x00000000', 'kernel_offset=0x00008000',
    'ramdisk_offset=0x01000000', 'second_offset=0', 'tags_offset=0x00000100', 'page_size=4096',
    f'cmdline={CMD}', 'kernel_size=12098320', f'kernel_sha256={KH}', f'control_size={CONTROL_SIZE}',
    f'cpio_size={CPIO_SIZE}', f'cpio_sha256={sha256(cpio)}', f'cpio_mtime={CPIO_MTIME}',
    'control_mode=0100400', 'control_uid=0', 'control_gid=0', 'control_all_zero=yes',
    f'padding={PADDING}', f'rescue_offset={RESCUE_OFFSET}', 'rescue_offset_mod4=0',
    f'rescue_size={RESCUE.stat().st_size}', f'rescue_sha256={RH}', f'ramdisk_size={RAMDISK_SIZE}',
    f'ramdisk_sha256={ramdisk_hash}', f'boot_size={image.stat().st_size}', f'boot_sha256={image_hash}',
    f'kernel_source_commit={commit}', f'mkbootimg_sha256={MKH}',
    'difference_from_e9_e8=control/archive/ramdisk sizes and derived image ID/hash/total only',
    'unexpected_differences=none', 'offline_verification=PASS',
]) + '\n')
(DEST / 'alignment-audit.txt').write_text('\n'.join([
    'M1.6D-E10 aligned 44 MiB-class control audit', f'source_commit={commit}', 'source=init/initramfs.c',
    'E9: aligned 40 MiB-class concatenation; current PASS',
    f'E10: cpio_size={CPIO_SIZE} padding={PADDING} rescue_offset={RESCUE_OFFSET} mod4=0 aligned=YES',
    'E8: aligned 48 MiB-class concatenation; accepted/no USB-rescue',
    'E6: aligned 64 MiB-class concatenation; accepted/no USB-rescue',
    f'ramdisk_size={RAMDISK_SIZE} (44 MiB + 2 bytes)',
    'header_declared_ramdisk_interval=[0x01000000,0x03C00002)',
    'This is a parser-boundary and artifact audit, not a simulation of complete boot execution.',
]) + '\n')
(DEST / 'SHA256SUMS').write_text('\n'.join([
    f'{image_hash}  {image.name}', f'{sha256(DEST / "parameters.txt")}  parameters.txt',
    f'{sha256(DEST / "alignment-audit.txt")}  alignment-audit.txt',
]) + '\n')
report = {'classification': 'OFFLINE ARTIFACT REVIEW PASS — READY FOR E10 DEVICE TEST',
          'control_size': CONTROL_SIZE, 'cpio_size': CPIO_SIZE, 'cpio_sha256': sha256(cpio),
          'padding': PADDING, 'rescue_offset': RESCUE_OFFSET, 'rescue_offset_mod4': 0,
          'rescue_size': RESCUE.stat().st_size, 'rescue_sha256': RH, 'ramdisk_size': RAMDISK_SIZE,
          'ramdisk_sha256': ramdisk_hash, 'boot_size': image.stat().st_size, 'boot_sha256': image_hash,
          'kernel_sha256': KH, 'header_declared_interval': '[0x01000000,0x03C00002)',
          'source_commit': commit, 'mkbootimg_sha256': MKH, 'unexpected_differences': 'none',
          'offline_verification': 'PASS'}
(OUT / 'offline-report.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report, indent=2))
