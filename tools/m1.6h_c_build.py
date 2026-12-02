#!/usr/bin/env python3
"""Build and audit M1.6H-C 47 MiB same-family zero-tail boundary control."""
from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
from pathlib import Path


PROJECT = Path('/mnt/c/polaris-project')
BASE = Path('/home/project-user/mix2s-steamos-build')
STAGE = BASE / 'build/m1.6h-c'
DEST = PROJECT / 'artifacts/M1.6H-C'
H_B_TOOL = PROJECT / 'tools/m1.6h_b_build.py'

spec = importlib.util.spec_from_file_location('m1_6h_b_build_for_h_c', H_B_TOOL)
if spec is None or spec.loader is None:
    raise RuntimeError('cannot load H-B build utilities')
h = importlib.util.module_from_spec(spec)
spec.loader.exec_module(h)

TARGET_RAMDISK_SIZE = 47 * 1024 * 1024
BASE_SIZE = h.BASE_SIZE
ZERO_SUFFIX_SIZE = TARGET_RAMDISK_SIZE - BASE_SIZE
EXPECTED_BOOT_SIZE = 61_386_752
GD_XZ = h.GD_XZ
RESCUE = h.RESCUE
KERNEL = h.KERNEL
MKBOOT = h.MKBOOT
DTB = h.DTB
DTS = h.DTS
SOURCE = h.SOURCE
SOURCE_COMMIT = h.SOURCE_COMMIT
IO_CHUNK = h.IO_CHUNK
ZERO_CHUNK = h.ZERO_CHUNK
CMDLINE = h.CMDLINE


def say(message: str) -> None:
    print(message, flush=True)


def main() -> None:
    say('M1.6H-C phase=identity-and-memory-map-audit')
    if STAGE.exists() or DEST.exists():
        raise RuntimeError('refusing to overwrite existing M1.6H-C stage or artifacts')
    if ZERO_SUFFIX_SIZE != 46_292_022:
        raise RuntimeError(f'zero suffix arithmetic mismatch: {ZERO_SUFFIX_SIZE}')
    source_commit = subprocess.check_output(['git', '-C', str(SOURCE), 'rev-parse', 'HEAD'], text=True).strip()
    if source_commit != SOURCE_COMMIT:
        raise RuntimeError(f'source commit mismatch: {source_commit}')
    h_audit = h.H_A_AUDIT.read_text(encoding='utf-8')
    if 'conclusion=valid final compressed member followed by trailing 0x00 bytes is accepted' not in h_audit:
        raise RuntimeError('H-A trailing-zero audit missing')
    current_source_sha = h.sha256(SOURCE / 'init/initramfs.c')
    if f'source_sha256={current_source_sha}' not in h_audit:
        raise RuntimeError('H-A source audit no longer matches frozen source')
    h.require(h.DTB, 108_513, h.DTB_SHA, 'frozen Polaris DTB')
    h.require(h.GD_XZ, h.GD_XZ_SIZE, h.GD_XZ_SHA, 'exact G-D XZ')
    h.require(h.RESCUE, h.RESCUE_SIZE, h.RESCUE_SHA, 'exact M1.3B rescue')
    h.require(h.KERNEL, h.KERNEL_SIZE, h.KERNEL_SHA, 'frozen kernel')
    if h.sha256(h.MKBOOT) != h.MKBOOT_SHA:
        raise RuntimeError('frozen mkbootimg identity mismatch')
    memory_map = h.parse_ranges_from_dtb(DTB)
    if memory_map['nominal_fixed_overlaps']:
        raise RuntimeError('nominal fixed DT overlap found')
    STAGE.mkdir(parents=True)
    memory_lines = [
        'M1.6H-C nominal memory-layout audit', f'dtb_path={DTB}',
        f'dtb_size={DTB.stat().st_size}', f'dtb_sha256={h.sha256(DTB)}',
        f'source_dts={DTS}', f'source_dts_sha256={h.sha256(DTS)}', f'source_commit={source_commit}',
        'boot_header_base=0x00000000', 'kernel_nominal_address=0x00008000',
        'ramdisk_nominal_address=0x01000000', f'ramdisk_size={TARGET_RAMDISK_SIZE}',
        'ramdisk_nominal_end_exclusive=0x03f00000', 'actual_abl_physical_placement_confirmed=NO',
        'memory_nodes=' + json.dumps(memory_map['memory_nodes']), 'fdt_memreserve_entries=[]',
        'nominal_fixed_overlap_count=0', 'nearest_fixed_reserved_below=NONE',
        'nearest_fixed_reserved_above_or_equal=hyp-mem@85700000 [0x85700000,0x85d00000)',
        'conclusion=No DT-declared fixed reserved-memory overlap found for nominal header range.',
        'caveat=ABL-private temporary/copy layout is not necessarily described by this DTB.',
    ]
    (STAGE / 'memory-map-audit.txt').write_text('\n'.join(memory_lines) + '\n', encoding='utf-8')

    say('M1.6H-C phase=build-47mib-zero-tail')
    ramdisk = STAGE / 'ramdisk-m1.6h-c-47mib-zero-tail.bin'
    with ramdisk.open('wb') as out:
        h.copy_exact(GD_XZ, out)
        h.copy_exact(RESCUE, out)
        left = ZERO_SUFFIX_SIZE
        while left:
            take = min(left, len(ZERO_CHUNK))
            out.write(ZERO_CHUNK[:take])
            left -= take
    if ramdisk.stat().st_size != TARGET_RAMDISK_SIZE:
        raise RuntimeError('H-C ramdisk size mismatch')
    suffix_nonzero, suffix_sha = h.verify_zero_range(ramdisk, BASE_SIZE, ZERO_SUFFIX_SIZE)
    if suffix_nonzero:
        raise RuntimeError(f'H-C zero suffix has {suffix_nonzero} nonzero bytes')
    with ramdisk.open('rb') as stream:
        stream.seek(h.GD_XZ_SIZE)
        if stream.read(2) != b'\x1f\x8b':
            raise RuntimeError('H-C rescue magic mismatch')

    say('M1.6H-C phase=offline-boundary-and-boot-audit')
    decompressed = STAGE / 'g-d-decompressed-validation.cpio'
    dec_size, dec_sha = h.f.stream_decompress_to_file(GD_XZ, decompressed)
    if dec_size != h.GD_CPIO_SIZE or dec_sha != h.GD_CPIO_SHA:
        raise RuntimeError('G-D exact decompression identity failed')
    parsed = h.f.parse_cpio(decompressed)
    if parsed['entry_count'] != 49_105 or parsed['counts'] != {'regular': 35_290, 'directory': 2_821, 'symlink': 10_994}:
        raise RuntimeError('G-D CPIO structure mismatch')
    decompressed.unlink()
    image = STAGE / 'boot-m1.6h-c-47mib-zero-tail.img'
    subprocess.run([
        'python3', str(MKBOOT), '--kernel', str(KERNEL), '--ramdisk', str(ramdisk),
        '--header_version', '1', '--base', '0', '--kernel_offset', '0x8000',
        '--ramdisk_offset', '0x01000000', '--second_offset', '0', '--tags_offset', '0x100',
        '--pagesize', '4096', '--cmdline', CMDLINE, '--output', str(image),
    ], check=True)
    header = h.parse_boot(image)
    expected = {
        'kernel_size': h.KERNEL_SIZE, 'kernel_addr': 0x8000, 'ramdisk_size': TARGET_RAMDISK_SIZE,
        'ramdisk_addr': 0x01000000, 'second_size': 0, 'second_addr': 0, 'tags_addr': 0x100,
        'page_size': 4096, 'version': 1, 'header_size': 1648, 'cmdline': CMDLINE,
    }
    for key, value in expected.items():
        if header[key] != value:
            raise RuntimeError(f'H-C header mismatch: {key}={header[key]!r}, expected={value!r}')
    image_size = image.stat().st_size
    if image_size != EXPECTED_BOOT_SIZE:
        raise RuntimeError(f'H-C boot size mismatch: {image_size}')
    image_sha = h.sha256(image)
    extracted_kernel = STAGE / 'extracted-kernel'
    extracted_ramdisk = STAGE / 'extracted-ramdisk'
    ramdisk_offset = h.f.align(header['page_size'] + header['kernel_size'], header['page_size'])
    h.f.extract_region(image, header['page_size'], header['kernel_size'], extracted_kernel)
    h.f.extract_region(image, ramdisk_offset, header['ramdisk_size'], extracted_ramdisk)
    ramdisk_sha = h.sha256(ramdisk)
    if h.sha256(extracted_kernel) != h.KERNEL_SHA or h.sha256(extracted_ramdisk) != ramdisk_sha:
        raise RuntimeError('H-C boot extraction identity mismatch')
    extracted_kernel.unlink()
    extracted_ramdisk.unlink()
    layout = {
        'target_ramdisk_size': TARGET_RAMDISK_SIZE,
        'g_d_xz': {'offset': 0, 'size': h.GD_XZ_SIZE, 'sha256': h.GD_XZ_SHA, 'check': 'CRC32', 'blocks': 85},
        'rescue': {'offset': h.GD_XZ_SIZE, 'size': h.RESCUE_SIZE, 'sha256': h.RESCUE_SHA, 'magic': '1f8b', 'gzip_test': 'PASS'},
        'base_size': BASE_SIZE,
        'zero_suffix': {'offset': BASE_SIZE, 'size': ZERO_SUFFIX_SIZE, 'sha256': suffix_sha, 'nonzero_bytes': suffix_nonzero},
        'final_ramdisk': {'size': TARGET_RAMDISK_SIZE, 'sha256': ramdisk_sha},
        'xz_consumed': h.GD_XZ_SIZE, 'xz_rescue_padding': 0,
    }
    (STAGE / 'ramdisk-layout.json').write_text(json.dumps(layout, indent=2) + '\n', encoding='utf-8')
    audit = {
        'classification': 'OFFLINE ARTIFACT REVIEW PASS — READY FOR M1.6H-C DEVICE TEST',
        'source_semantics_reused': {'path': str(h.H_A_AUDIT), 'audit': 'PASS', 'source_commit': source_commit, 'source_sha256': current_source_sha},
        'memory_map': memory_map,
        'inputs': {'g_d_xz': {'size': h.GD_XZ_SIZE, 'sha256': h.GD_XZ_SHA, 'decompressed_size': h.GD_CPIO_SIZE, 'decompressed_sha256': h.GD_CPIO_SHA},
                   'rescue': {'size': h.RESCUE_SIZE, 'sha256': h.RESCUE_SHA, 'gzip_test': 'PASS'},
                   'kernel': {'size': h.KERNEL_SIZE, 'sha256': h.KERNEL_SHA}},
        'ramdisk': layout,
        'boot': {'path': str(image), 'size': image_size, 'sha256': image_sha, 'kernel_sha256': h.KERNEL_SHA,
                 'ramdisk_size': TARGET_RAMDISK_SIZE, 'header': header,
                 'capacity_gate': {'max_download_size': h.FASTBOOT_MAX, 'pass': image_size < h.FASTBOOT_MAX},
                 'policy': 'RAM-BOOT ONLY / NEVER FLASH'},
        'device': {'not_started': True, 'fastboot_boot': 0, 'persistent_device_write': 0},
    }
    DEST.mkdir(parents=True)
    for name in ('memory-map-audit.txt', 'ramdisk-layout.json'):
        shutil.copy2(STAGE / name, DEST / name)
    shutil.copy2(h.H_A_AUDIT, DEST / 'kernel-source-trailing-zero-audit.txt')
    boot_target = DEST / image.name
    shutil.copy2(image, boot_target)
    params = [
        'M1.6H-C 47 MiB same-family zero-tail boundary control', 'RAM-BOOT ONLY / NEVER FLASH',
        f'target_ramdisk_size={TARGET_RAMDISK_SIZE}', f'base_size={BASE_SIZE}', f'zero_suffix_size={ZERO_SUFFIX_SIZE}',
        f'zero_suffix_offset={BASE_SIZE}', f'zero_suffix_sha256={suffix_sha}', 'zero_suffix_nonzero_bytes=0',
        f'g_d_xz_size={h.GD_XZ_SIZE}', f'g_d_xz_sha256={h.GD_XZ_SHA}', f'rescue_size={h.RESCUE_SIZE}', f'rescue_sha256={h.RESCUE_SHA}',
        f'ramdisk_size={TARGET_RAMDISK_SIZE}', f'ramdisk_sha256={ramdisk_sha}', f'boot_size={image_size}',
        f'boot_sha256={image_sha}', f'kernel_sha256={h.KERNEL_SHA}', 'xz_rescue_padding=0', f'xz_consumed={h.GD_XZ_SIZE}',
        'nominal_ramdisk_start=0x01000000', 'nominal_ramdisk_end_exclusive=0x03f00000', 'nominal_fixed_overlap_count=0',
        'actual_abl_physical_placement_confirmed=NO', 'offline_review=PASS', 'device_test=NOT_STARTED',
    ]
    (DEST / 'parameters.txt').write_text('\n'.join(params) + '\n', encoding='utf-8')
    (DEST / 'audit-report.json').write_text(json.dumps(audit, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    files = [DEST / name for name in ('memory-map-audit.txt', 'ramdisk-layout.json', 'kernel-source-trailing-zero-audit.txt', 'parameters.txt', 'audit-report.json')] + [boot_target]
    (DEST / 'SHA256SUMS').write_text('\n'.join(f'{h.sha256(path)}  {path.name}' for path in files) + '\n', encoding='utf-8')
    say(json.dumps({'classification': audit['classification'], 'ramdisk': layout, 'boot': audit['boot']}, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
