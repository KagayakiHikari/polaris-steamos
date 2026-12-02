#!/usr/bin/env python3
"""Build the M1.6G-E exact-Arch-XZ plus proven-rescue crossover control."""
from __future__ import annotations

import gzip
import hashlib
import json
import lzma
import os
import stat
import struct
import subprocess
from pathlib import Path


PROJECT = Path('/mnt/c/polaris-project')
BASE = Path('/home/project-user/mix2s-steamos-build')
WORK = BASE / 'build/m1.6g-e'
DEST = PROJECT / 'artifacts/M1.6G-E'
XZ = BASE / 'build/m1.6e-b/arch-rootfs-cpio-crc32.xz'
ORIGINAL_XZ = PROJECT / 'artifacts/M1.6E-B/boot-m1.6e-b-archram-crc32.img'
RESCUE_BOOT = PROJECT / 'artifacts/m1.3b/boot-m1.3b-firstboot.img'
RESCUE = PROJECT / 'artifacts/m1.3b/initramfs-m1.3b-debug.cpio.gz'
KERNEL = PROJECT / 'artifacts/m1.3a/Image.gz-dtb'
MKBOOT = BASE / 'bootimg/m1.3a/tools/mkbootimg/mkbootimg.py'
COMMIT = '85f1df2a4ec71d7a91dd95a7a49f889d1595ffa8'
KH = '48d6c199785bab24ce548e7c9337b5196aba42a1f325c353ea42559d9d65b408'
XZ_HASH = 'e32b48afdeb6862b971a8faefc2a92ed2efb2044520336cd9cd80021a8c70507'
CPIO_HASH = '057f2a66c2fce86902eef630db91908f069d567c07505e20d94a26a609ed6e30'
RESCUE_HASH = '7cf368584d08d09b93cb89aeac4e9f7304839aaf1edb6da9de1f17cde9801443'
RESCUE_SIZE = 1_810_674
MKH = '37d84b3d162e0bc62e36c1f4e1c63c85ea0caa9f29be023eb2f8efe006ad948c'
CMD = 'rdinit=/init loglevel=8 ignore_loglevel printk.time=1 panic=0 console=tty0'
CPIO_SIZE = 2_120_911_872
XZ_SIZE = 542_732_628
RAMDISK_SIZE = 544_543_302
MAX_DOWNLOAD = 805_306_368
BOOT_PARTITION = 67_108_864
CHUNK = 4 * 1024 * 1024


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        while data := f.read(CHUNK):
            h.update(data)
    return h.hexdigest()


def align(n: int, boundary: int) -> int:
    return (n + boundary - 1) // boundary * boundary


def copy_region(src: Path, dst: Path, offset: int, size: int) -> str:
    h = hashlib.sha256()
    with src.open('rb') as inp, dst.open('xb') as out:
        inp.seek(offset)
        left = size
        while left:
            data = inp.read(min(CHUNK, left))
            if not data:
                raise RuntimeError('short region')
            out.write(data)
            h.update(data)
            left -= len(data)
    return h.hexdigest()


def stream_xz(path: Path, expected_size: int, expected_hash: str) -> dict:
    dec = lzma.LZMADecompressor(format=lzma.FORMAT_XZ)
    fed = produced = 0
    h = hashlib.sha256()
    with path.open('rb') as f:
        while not dec.eof:
            data = f.read(CHUNK)
            if not data:
                raise RuntimeError('XZ ended before stream EOF')
            fed += len(data)
            pending = data
            while True:
                out = dec.decompress(pending, max_length=CHUNK)
                pending = b''
                if out:
                    h.update(out)
                    produced += len(out)
                if dec.eof or dec.needs_input:
                    break
    unused = len(dec.unused_data)
    consumed = fed - unused
    if produced != expected_size or h.hexdigest() != expected_hash:
        raise RuntimeError(f'XZ decompressed identity mismatch: {produced} {h.hexdigest()}')
    return {'consumed': consumed, 'produced': produced, 'sha256': h.hexdigest(), 'unused': unused}


def parse_header(path: Path) -> dict:
    raw = path.read_bytes()[:4096]
    if raw[:8] != b'ANDROID!':
        raise RuntimeError('boot header magic mismatch')
    names = ('kernel_size', 'kernel_addr', 'ramdisk_size', 'ramdisk_addr', 'second_size',
             'second_addr', 'tags_addr', 'page_size', 'version', 'os_version')
    h = dict(zip(names, struct.unpack_from('<10I', raw, 8)))
    h['cmdline'] = (raw[64:576] + raw[608:1632]).split(b'\0', 1)[0].decode()
    h['header_size'] = struct.unpack_from('<I', raw, 1644)[0]
    return h


def parse_cpio(data: bytes) -> list[dict]:
    out = []
    pos = 0
    while True:
        if len(data) - pos < 110 or data[pos:pos + 6] != b'070701':
            raise RuntimeError(f'newc parse failure at {pos}')
        start = pos
        header = data[pos:pos + 110]
        fields = [int(header[6 + i * 8:14 + i * 8], 16) for i in range(13)]
        mode, uid, gid, nlink, mtime, filesize = fields[1], fields[2], fields[3], fields[4], fields[5], fields[6]
        namesize = fields[11]
        pos += 110
        name_bytes = data[pos:pos + namesize]
        if len(name_bytes) != namesize or not name_bytes.endswith(b'\0'):
            raise RuntimeError('invalid cpio name')
        pos += namesize
        pos = align(pos, 4)
        payload = data[pos:pos + filesize]
        if len(payload) != filesize:
            raise RuntimeError('invalid cpio payload')
        data_offset = pos
        pos = align(pos + filesize, 4)
        name = name_bytes[:-1].decode('utf-8', 'surrogateescape').lstrip('/')
        if name == 'TRAILER!!!':
            return out
        out.append({'name': name, 'type': stat.S_IFMT(mode), 'mode': mode, 'uid': uid, 'gid': gid,
                    'nlink': nlink, 'mtime': mtime, 'size': filesize, 'data_offset': data_offset,
                    'payload': payload, 'header_offset': start})


def stream_combined(path: Path, expected_rescue: bytes, expected_cpio_hash: str) -> dict:
    dec = lzma.LZMADecompressor(format=lzma.FORMAT_XZ)
    fed = produced = 0
    h = hashlib.sha256()
    with path.open('rb') as f:
        while not dec.eof:
            data = f.read(CHUNK)
            if not data:
                raise RuntimeError('combined XZ EOF failure')
            fed += len(data)
            pending = data
            while True:
                out = dec.decompress(pending, max_length=CHUNK)
                pending = b''
                if out:
                    h.update(out)
                    produced += len(out)
                if dec.eof or dec.needs_input:
                    break
    unused = dec.unused_data
    consumed = fed - len(unused)
    if produced != CPIO_SIZE or h.hexdigest() != expected_cpio_hash or unused != expected_rescue:
        raise RuntimeError('combined member audit mismatch')
    return {'consumed': consumed, 'produced': produced, 'produced_sha256': h.hexdigest(),
            'rescue_size': len(unused), 'rescue_sha256': hashlib.sha256(unused).hexdigest()}


def extract_rescue_from_boot(path: Path, out: Path) -> str:
    h = parse_header(path)
    offset = align(h['page_size'] + h['kernel_size'], h['page_size'])
    if h['ramdisk_size'] != RESCUE_SIZE:
        raise RuntimeError('M1.3B boot ramdisk size mismatch')
    return copy_region(path, out, offset, h['ramdisk_size'])


def main() -> None:
    if not XZ.is_file() or XZ.stat().st_size != XZ_SIZE or sha(XZ) != XZ_HASH:
        raise SystemExit('M1.6G-E BLOCKED — EXACT CORRECTED ARCH XZ NOT RECOVERABLE')
    if WORK.exists() or DEST.exists():
        raise RuntimeError('refusing to overwrite M1.6G-E work or artifacts')
    if not RESCUE.is_file() or RESCUE.stat().st_size != RESCUE_SIZE or sha(RESCUE) != RESCUE_HASH:
        raise RuntimeError('M1.3B rescue identity mismatch')
    for path, expected in [(KERNEL, KH), (MKBOOT, MKH)]:
        if not path.is_file() or sha(path) != expected:
            raise RuntimeError(f'frozen input mismatch: {path}')
    WORK.mkdir(parents=True)
    rescue_from_boot = WORK / 'rescue-from-m1.3b-boot.cpio.gz'
    rescue_boot_hash = extract_rescue_from_boot(RESCUE_BOOT, rescue_from_boot)
    if rescue_boot_hash != RESCUE_HASH or rescue_from_boot.read_bytes() != RESCUE.read_bytes():
        raise RuntimeError('M1.3B boot-extracted rescue is not byte-identical')
    rescue = RESCUE.read_bytes()
    xz_header = XZ.read_bytes()[:12]
    if xz_header[:6] != bytes.fromhex('fd377a585a00') or xz_header[7] != 1:
        raise RuntimeError('corrected XZ header/check mismatch')
    subprocess.run(['xz', '-t', str(XZ)], check=True, stdout=subprocess.DEVNULL)
    xz_list = subprocess.check_output(['xz', '--list', '--verbose', str(XZ)], text=True)
    if 'Blocks:            85' not in xz_list or '2120911872 B' not in xz_list or 'Check:             CRC32' not in xz_list:
        raise RuntimeError('corrected XZ geometry mismatch')
    first_stream = stream_xz(XZ, CPIO_SIZE, CPIO_HASH)
    rescue_cpio = WORK / 'rescue.cpio'
    with gzip.open(RESCUE, 'rb') as inp, rescue_cpio.open('xb') as out:
        while data := inp.read(CHUNK):
            out.write(data)
    rescue_entries = parse_cpio(rescue_cpio.read_bytes())
    names = {e['name'] for e in rescue_entries}
    version = '7.1.0-rc1-sdm845-g85f1df2a4ec7'
    module_root = f'lib/modules/{version}/kernel/drivers/usb/gadget'
    critical = ['init', 'bin/busybox', 'dev', 'dev/console', 'dev/null',
                f'{module_root}/libcomposite.ko', f'{module_root}/function/u_serial.ko',
                f'{module_root}/function/usb_f_acm.ko']
    missing = [p for p in critical if p not in names]
    init = next((e for e in rescue_entries if e['name'] == 'init'), None)
    if missing or init is None or not init['payload'].startswith(b'#!/bin/sh'):
        raise RuntimeError(f'M1.3B merged critical path failure: missing={missing}')
    merged_audit = {'critical_paths': critical, 'missing': missing, 'init_shebang': '#!/bin/sh',
                    'rescue_entries': len(rescue_entries), 'actual_path_layout': 'bin-and-lib-modules',
                    'pass': True}
    ramdisk = WORK / 'ramdisk-m1.6g-e-full-arch-proven-rescue.bin'
    with ramdisk.open('xb') as out:
        with XZ.open('rb') as inp:
            while data := inp.read(CHUNK):
                out.write(data)
        out.write(rescue)
    if ramdisk.stat().st_size != RAMDISK_SIZE:
        raise RuntimeError('ramdisk size mismatch')
    with ramdisk.open('rb') as f:
        f.seek(XZ_SIZE)
        if f.read(2) != b'\x1f\x8b':
            raise RuntimeError('rescue gzip magic mismatch')
    boundary = stream_combined(ramdisk, rescue, CPIO_HASH)
    image = WORK / 'boot-m1.6g-e-full-arch-proven-rescue.img'
    subprocess.run(['python3', str(MKBOOT), '--kernel', str(KERNEL), '--ramdisk', str(ramdisk),
                    '--header_version', '1', '--base', '0', '--kernel_offset', '0x8000',
                    '--ramdisk_offset', '0x01000000', '--second_offset', '0', '--tags_offset', '0x100',
                    '--pagesize', '4096', '--cmdline', CMD, '--output', str(image)], check=True)
    header = parse_header(image)
    if header['version'] != 1 or header['page_size'] != 4096 or header['ramdisk_size'] != RAMDISK_SIZE or header['cmdline'] != CMD:
        raise RuntimeError('boot header mismatch')
    kernel_at = header['page_size']
    ramdisk_at = align(header['page_size'] + header['kernel_size'], header['page_size'])
    final_kernel = WORK / 'final-kernel'
    final_ramdisk = WORK / 'final-ramdisk'
    if copy_region(image, final_kernel, kernel_at, header['kernel_size']) != KH:
        raise RuntimeError('final kernel mismatch')
    if copy_region(image, final_ramdisk, ramdisk_at, header['ramdisk_size']) != sha(ramdisk):
        raise RuntimeError('final ramdisk mismatch')
    final_boundary = stream_combined(final_ramdisk, rescue, CPIO_HASH)
    if final_boundary['consumed'] != XZ_SIZE:
        raise RuntimeError('final XZ consumed boundary mismatch')
    image_hash = sha(image)
    if image.stat().st_size >= MAX_DOWNLOAD:
        raise RuntimeError('candidate exceeds fastboot max-download-size')
    DEST.mkdir(parents=True)
    dest_image = DEST / image.name
    dest_image.write_bytes(image.read_bytes())
    (DEST / 'xz-list.txt').write_text(xz_list, encoding='utf-8')
    audit = {
        'classification': 'OFFLINE ARTIFACT REVIEW PASS — READY FOR M1.6G-E DEVICE TEST',
        'first_member': {'path': str(XZ), 'size': XZ_SIZE, 'sha256': XZ_HASH, 'header': xz_header.hex(),
                         'check': 'CRC32', 'check_id': 1, 'blocks': 85, 'uncompressed_size': CPIO_SIZE,
                         'uncompressed_sha256': CPIO_HASH, 'stream': first_stream},
        'proven_rescue': {'size': RESCUE_SIZE, 'sha256': RESCUE_HASH, 'gzip_test': 'PASS',
                          'boot_extracted_sha256': rescue_boot_hash},
        'merged_rescue': merged_audit,
        'combined': {'size': RAMDISK_SIZE, 'sha256': sha(ramdisk), 'padding': 0,
                     'rescue_offset': XZ_SIZE, 'stream': boundary},
        'boot': {'path': str(image), 'size': image.stat().st_size, 'sha256': image_hash,
                 'kernel_sha256': KH, 'ramdisk_size': RAMDISK_SIZE, 'ramdisk_sha256': sha(ramdisk),
                 'header': header},
        'comparison': {'m1.6e_c_first_xz_sha256': XZ_HASH, 'm1.6e_c_second_member': 'M1.6B overlay',
                       'm1.6g_e_second_member': 'M1.3B proven rescue', 'first_member_byte_identical': True},
        'recommended_next_experiment': 'M1.7A — PROVEN BUSYBOX RESCUE → ARCH USERSPACE HANDOFF DESIGN',
        'recommended_next_experiment_executed': False,
    }
    (DEST / 'merged-rescue-audit.txt').write_text(json.dumps(merged_audit, indent=2) + '\n', encoding='utf-8')
    params = [
        'M1.6G-E full real Arch CRC32 XZ + proven M1.3B rescue crossover control', 'RAM-BOOT ONLY / NEVER FLASH',
        f'first_member_size={XZ_SIZE}', f'first_member_sha256={XZ_HASH}', 'first_member_check=CRC32',
        'first_member_blocks=85', f'decompressed_size={CPIO_SIZE}', f'decompressed_sha256={CPIO_HASH}',
        f'rescue_size={RESCUE_SIZE}', f'rescue_sha256={RESCUE_HASH}', f'rescue_offset={XZ_SIZE}',
        f'combined_ramdisk_size={RAMDISK_SIZE}', f'combined_ramdisk_sha256={sha(ramdisk)}',
        f'kernel_sha256={KH}', f'boot_size={image.stat().st_size}', f'boot_sha256={image_hash}',
        f'mkbootimg_sha256={MKH}', f'physical_boot_partition={BOOT_PARTITION}',
        f'max_download_size={MAX_DOWNLOAD}', 'offline_review=PASS',
    ]
    (DEST / 'parameters.txt').write_text('\n'.join(params) + '\n', encoding='utf-8')
    (DEST / 'audit-report.json').write_text(json.dumps(audit, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    files = [dest_image, DEST / 'xz-list.txt', DEST / 'merged-rescue-audit.txt', DEST / 'parameters.txt', DEST / 'audit-report.json']
    (DEST / 'SHA256SUMS').write_text('\n'.join(f'{sha(p)}  {p.name}' for p in files) + '\n', encoding='utf-8')
    print(json.dumps({'classification': audit['classification'], 'first_member': audit['first_member'],
                      'rescue': audit['proven_rescue'], 'combined': audit['combined'], 'boot': audit['boot']}, indent=2))


if __name__ == '__main__':
    main()
