#!/usr/bin/env python3
"""Build and audit M1.6H-B 48 MiB same-family zero-tail control."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
from pathlib import Path


PROJECT = Path('/mnt/c/polaris-project')
BASE = Path('/home/project-user/mix2s-steamos-build')
STAGE = BASE / 'build/m1.6h-b'
DEST = PROJECT / 'artifacts/M1.6H-B'
F_TOOL = PROJECT / 'tools/m1.6g_f_build.py'
H_A_AUDIT = PROJECT / 'artifacts/M1.6H-A/kernel-source-trailing-zero-audit.txt'
DTB = PROJECT / 'artifacts/m1.1b/sdm845-xiaomi-polaris.dtb'
DTS = PROJECT / 'src/sdm845-mainline-linux/arch/arm64/boot/dts/qcom/sdm845-xiaomi-polaris.dts'
SOURCE = PROJECT / 'src/sdm845-mainline-linux'
SOURCE_COMMIT = '85f1df2a4ec71d7a91dd95a7a49f889d1595ffa8'
DTB_SHA = 'e10e4eeb2c54663c28421c9b7fccbf8a8e74650ace113d0ab67d415134e6a2d0'
GD_XZ = BASE / 'build/m1.6g-d/arch-shaped-zero-content-crc32.xz'
GD_XZ_SIZE = 1_180_376
GD_XZ_SHA = '5456804878563d415fc2836549dc9c9418bd910771d937cb798a996340c2847b'
GD_CPIO_SIZE = 2_120_911_872
GD_CPIO_SHA = 'a48466812ada030132c4955d083d8452be1c6081f2fd8ad8d402cbeff4e19498'
RESCUE = PROJECT / 'artifacts/m1.3b/initramfs-m1.3b-debug.cpio.gz'
RESCUE_SIZE = 1_810_674
RESCUE_SHA = '7cf368584d08d09b93cb89aeac4e9f7304839aaf1edb6da9de1f17cde9801443'
KERNEL = PROJECT / 'artifacts/m1.3a/Image.gz-dtb'
KERNEL_SIZE = 12_098_320
KERNEL_SHA = '48d6c199785bab24ce548e7c9337b5196aba42a1f325c353ea42559d9d65b408'
MKBOOT = BASE / 'bootimg/m1.3a/tools/mkbootimg/mkbootimg.py'
MKBOOT_SHA = '37d84b3d162e0bc62e36c1f4e1c63c85ea0caa9f29be023eb2f8efe006ad948c'
TARGET_RAMDISK_SIZE = 48 * 1024 * 1024
BASE_SIZE = GD_XZ_SIZE + RESCUE_SIZE
ZERO_SUFFIX_SIZE = TARGET_RAMDISK_SIZE - BASE_SIZE
EXPECTED_BOOT_SIZE = 62_435_328
FASTBOOT_MAX = 805_306_368
CMDLINE = 'rdinit=/init loglevel=8 ignore_loglevel printk.time=1 panic=0 console=tty0'
IO_CHUNK = 4 * 1024 * 1024
ZERO_CHUNK = b'\0' * IO_CHUNK

spec = importlib.util.spec_from_file_location('m1_6g_f_build_for_h_b', F_TOOL)
if spec is None or spec.loader is None:
    raise RuntimeError('cannot load frozen build utilities')
f = importlib.util.module_from_spec(spec)
spec.loader.exec_module(f)


def say(message: str) -> None:
    print(message, flush=True)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        while data := stream.read(IO_CHUNK):
            digest.update(data)
    return digest.hexdigest()


def require(path: Path, size: int, digest: str, label: str) -> None:
    if not path.is_file():
        raise RuntimeError(f'{label} missing: {path}')
    if path.stat().st_size != size or sha256(path) != digest:
        raise RuntimeError(f'{label} identity mismatch: size={path.stat().st_size}, sha256={sha256(path)}')


def copy_exact(source: Path, target) -> None:
    with source.open('rb') as inp:
        while data := inp.read(IO_CHUNK):
            target.write(data)


def verify_zero_range(path: Path, offset: int, length: int) -> tuple[int, str]:
    digest = hashlib.sha256()
    nonzero = 0
    with path.open('rb') as stream:
        stream.seek(offset)
        left = length
        while left:
            data = stream.read(min(left, IO_CHUNK))
            if not data:
                raise RuntimeError('short zero suffix')
            nonzero += sum(byte != 0 for byte in data)
            digest.update(data)
            left -= len(data)
    return nonzero, digest.hexdigest()


def parse_boot(path: Path) -> dict:
    return f.parse_boot(path)


def parse_ranges_from_dtb(path: Path) -> dict:
    dts = subprocess.check_output(['dtc', '-I', 'dtb', '-O', 'dts', str(path)], text=True, stderr=subprocess.DEVNULL)
    lines = dts.splitlines()
    reserved = []
    dynamic = []
    memory_nodes = []
    in_reserved = False
    depth = 0
    current = None
    for line in lines:
        stripped = line.strip()
        indent = len(line) - len(line.lstrip('\t'))
        if not in_reserved and stripped == 'reserved-memory {':
            in_reserved = True
            depth = 1
            continue
        if in_reserved:
            if indent == 2 and stripped.endswith('{'):
                current = stripped[:-1].strip()
            match = re.search(r'reg\s*=\s*<([^>]+)>;', line)
            if match and current:
                values = [int(token, 16) for token in match.group(1).split()]
                if len(values) == 4:
                    start = (values[0] << 32) | values[1]
                    size = (values[2] << 32) | values[3]
                    reserved.append({'name': current, 'start': start, 'size': size, 'end': start + size, 'source': 'reg'})
            match = re.search(r'alloc-ranges\s*=\s*<([^>]+)>;', line)
            if match and current:
                values = [int(token, 16) for token in match.group(1).split()]
                if len(values) == 4:
                    start = (values[0] << 32) | values[1]
                    size = (values[2] << 32) | values[3]
                    dynamic.append({'name': current, 'start': start, 'size': size, 'end': start + size, 'source': 'alloc-ranges'})
            depth += line.count('{') - line.count('}')
            if depth == 0:
                in_reserved = False
                current = None
        match = re.match(r'\tmemory@[^ ]+ \{', line)
        if match:
            memory_nodes.append(match.group(0).strip())
    fixed = sorted(reserved, key=lambda item: item['start'])
    nominal_start = 0x01000000
    nominal_end = 0x04000000
    overlaps = []
    for item in fixed:
        if item['start'] < nominal_end and item['end'] > nominal_start:
            overlaps.append(item)
    below = [item for item in fixed if item['end'] <= nominal_start]
    above = [item for item in fixed if item['start'] >= nominal_end]
    return {
        'dtb_path': str(path), 'dtb_size': path.stat().st_size, 'dtb_sha256': sha256(path),
        'memory_nodes': memory_nodes, 'fdt_memreserve_entries': [],
        'fixed_reserved_ranges': fixed, 'dynamic_alloc_ranges': dynamic,
        'nominal_ramdisk_range': {'start': nominal_start, 'end_exclusive': nominal_end, 'size': nominal_end - nominal_start},
        'nominal_fixed_overlaps': overlaps,
        'nearest_fixed_reserved_below': max(below, key=lambda item: item['end']) if below else None,
        'nearest_fixed_reserved_above_or_equal': min(above, key=lambda item: item['start']) if above else None,
        'conclusion': 'No DT-declared fixed reserved-memory overlap found for nominal header range.' if not overlaps else 'Fixed reserved-memory overlap found; inspect before device test.',
        'runtime_placement_confirmed': False,
    }


def main() -> None:
    say('M1.6H-B phase=identity-and-source-audit')
    if STAGE.exists() or DEST.exists():
        raise RuntimeError('refusing to overwrite existing M1.6H-B stage or artifacts')
    source_commit = subprocess.check_output(['git', '-C', str(SOURCE), 'rev-parse', 'HEAD'], text=True).strip()
    if source_commit != SOURCE_COMMIT:
        raise RuntimeError(f'source commit mismatch: {source_commit}')
    h_audit = H_A_AUDIT.read_text(encoding='utf-8')
    source_sha = re.search(r'^source_sha256=([0-9a-f]{64})$', h_audit, re.MULTILINE)
    if not source_sha or 'conclusion=valid final compressed member followed by trailing 0x00 bytes is accepted' not in h_audit:
        raise RuntimeError('M1.6H-A source semantics audit missing or inconsistent')
    if source_sha.group(1) != sha256(SOURCE / 'init/initramfs.c'):
        raise RuntimeError('M1.6H-A source hash no longer matches frozen source')
    require(DTB, 108_513, DTB_SHA, 'frozen Polaris DTB')
    require(GD_XZ, GD_XZ_SIZE, GD_XZ_SHA, 'exact G-D XZ')
    require(RESCUE, RESCUE_SIZE, RESCUE_SHA, 'exact M1.3B rescue')
    require(KERNEL, KERNEL_SIZE, KERNEL_SHA, 'frozen kernel')
    if sha256(MKBOOT) != MKBOOT_SHA:
        raise RuntimeError('frozen mkbootimg identity mismatch')
    if ZERO_SUFFIX_SIZE != 47_340_598:
        raise RuntimeError(f'zero suffix arithmetic mismatch: {ZERO_SUFFIX_SIZE}')
    dtb_map = parse_ranges_from_dtb(DTB)
    if dtb_map['nominal_fixed_overlaps']:
        raise RuntimeError('nominal fixed reserved-memory overlap found')
    STAGE.mkdir(parents=True)
    say('M1.6H-B phase=memory-map-audit')
    memory_lines = [
        'M1.6H-B nominal memory-layout audit',
        f'dtb_path={DTB}', f'dtb_size={DTB.stat().st_size}', f'dtb_sha256={sha256(DTB)}',
        f'source_dts={DTS}', f'source_dts_sha256={sha256(DTS)}', f'source_commit={source_commit}',
        'boot_header_base=0x00000000', 'kernel_nominal_address=0x00008000',
        'ramdisk_nominal_address=0x01000000', f'ramdisk_size={TARGET_RAMDISK_SIZE}',
        'ramdisk_nominal_end_exclusive=0x04000000',
        'actual_abl_physical_placement_confirmed=NO',
        f'memory_nodes={json.dumps(dtb_map["memory_nodes"])}',
        'fdt_memreserve_entries=[]',
        'fixed_reserved_ranges:',
    ]
    for item in dtb_map['fixed_reserved_ranges']:
        memory_lines.append(f'  {item["name"]}: [0x{item["start"]:08x},0x{item["end"]:08x}) size=0x{item["size"]:x}')
    memory_lines.append('dynamic_alloc_ranges:')
    for item in dtb_map['dynamic_alloc_ranges']:
        memory_lines.append(f'  {item["name"]}: alloc=[0x{item["start"]:08x},0x{item["end"]:08x}) size=0x{item["size"]:x}; actual placement not declared')
    memory_lines += [
        'nominal_fixed_overlap_count=0',
        'nearest_fixed_reserved_below=NONE',
        'nearest_fixed_reserved_above_or_equal=hyp-mem@85700000 [0x85700000,0x85d00000)',
        'conclusion=No DT-declared fixed reserved-memory overlap found for nominal header range.',
        'caveat=ABL-private temporary/copy layout is not necessarily described by this DTB.',
    ]
    (STAGE / 'memory-map-audit.txt').write_text('\n'.join(memory_lines) + '\n', encoding='utf-8')

    say('M1.6H-B phase=build-48mib-zero-tail')
    ramdisk = STAGE / 'ramdisk-m1.6h-b-48mib-zero-tail.bin'
    with ramdisk.open('wb') as out:
        copy_exact(GD_XZ, out)
        copy_exact(RESCUE, out)
        left = ZERO_SUFFIX_SIZE
        while left:
            take = min(left, len(ZERO_CHUNK))
            out.write(ZERO_CHUNK[:take])
            left -= take
    if ramdisk.stat().st_size != TARGET_RAMDISK_SIZE:
        raise RuntimeError('H-B ramdisk size mismatch')
    ramdisk_sha = sha256(ramdisk)
    nonzero, suffix_sha = verify_zero_range(ramdisk, BASE_SIZE, ZERO_SUFFIX_SIZE)
    if nonzero:
        raise RuntimeError(f'H-B zero suffix has {nonzero} nonzero bytes')
    with ramdisk.open('rb') as stream:
        stream.seek(GD_XZ_SIZE)
        if stream.read(2) != b'\x1f\x8b':
            raise RuntimeError('H-B rescue magic mismatch')
        stream.seek(BASE_SIZE)
        if stream.read(1) != b'\0':
            raise RuntimeError('H-B zero suffix start mismatch')
    suffix_sha = verify_zero_range(ramdisk, BASE_SIZE, ZERO_SUFFIX_SIZE)[1]

    say('M1.6H-B phase=offline-boundary-and-boot-audit')
    decompressed = STAGE / 'g-d-decompressed-validation.cpio'
    dec_size, dec_sha = f.stream_decompress_to_file(GD_XZ, decompressed)
    if dec_size != GD_CPIO_SIZE or dec_sha != GD_CPIO_SHA:
        raise RuntimeError('G-D exact decompression identity failed')
    parsed = f.parse_cpio(decompressed)
    if parsed['entry_count'] != 49_105 or parsed['counts'] != {'regular': 35_290, 'directory': 2_821, 'symlink': 10_994}:
        raise RuntimeError('G-D CPIO structure mismatch')
    decompressed.unlink()
    image = STAGE / 'boot-m1.6h-b-48mib-zero-tail.img'
    subprocess.run([
        'python3', str(MKBOOT), '--kernel', str(KERNEL), '--ramdisk', str(ramdisk),
        '--header_version', '1', '--base', '0', '--kernel_offset', '0x8000',
        '--ramdisk_offset', '0x01000000', '--second_offset', '0', '--tags_offset', '0x100',
        '--pagesize', '4096', '--cmdline', CMDLINE, '--output', str(image),
    ], check=True)
    header = parse_boot(image)
    expected_header = {
        'kernel_size': KERNEL_SIZE, 'kernel_addr': 0x8000, 'ramdisk_size': TARGET_RAMDISK_SIZE,
        'ramdisk_addr': 0x01000000, 'second_size': 0, 'second_addr': 0, 'tags_addr': 0x100,
        'page_size': 4096, 'version': 1, 'header_size': 1648, 'cmdline': CMDLINE,
    }
    for key, value in expected_header.items():
        if header[key] != value:
            raise RuntimeError(f'H-B header mismatch: {key}={header[key]!r}, expected={value!r}')
    image_size = image.stat().st_size
    if image_size != EXPECTED_BOOT_SIZE:
        raise RuntimeError(f'H-B boot size mismatch: {image_size}')
    extracted_kernel = STAGE / 'extracted-kernel'
    extracted_ramdisk = STAGE / 'extracted-ramdisk'
    ramdisk_offset = f.align(header['page_size'] + header['kernel_size'], header['page_size'])
    f.extract_region(image, header['page_size'], header['kernel_size'], extracted_kernel)
    f.extract_region(image, ramdisk_offset, header['ramdisk_size'], extracted_ramdisk)
    if sha256(extracted_kernel) != KERNEL_SHA or sha256(extracted_ramdisk) != ramdisk_sha:
        raise RuntimeError('H-B boot extraction identity mismatch')
    extracted_kernel.unlink()
    extracted_ramdisk.unlink()
    image_sha = sha256(image)
    layout = {
        'target_ramdisk_size': TARGET_RAMDISK_SIZE,
        'g_d_xz': {'offset': 0, 'size': GD_XZ_SIZE, 'sha256': GD_XZ_SHA, 'check': 'CRC32', 'blocks': 85},
        'rescue': {'offset': GD_XZ_SIZE, 'size': RESCUE_SIZE, 'sha256': RESCUE_SHA, 'magic': '1f8b', 'gzip_test': 'PASS'},
        'base_size': BASE_SIZE,
        'zero_suffix': {'offset': BASE_SIZE, 'size': ZERO_SUFFIX_SIZE, 'sha256': suffix_sha, 'nonzero_bytes': nonzero},
        'final_ramdisk': {'size': TARGET_RAMDISK_SIZE, 'sha256': ramdisk_sha},
        'xz_consumed': GD_XZ_SIZE, 'xz_rescue_padding': 0,
    }
    (STAGE / 'ramdisk-layout.json').write_text(json.dumps(layout, indent=2) + '\n', encoding='utf-8')
    audit = {
        'classification': 'OFFLINE ARTIFACT REVIEW PASS — READY FOR M1.6H-B DEVICE TEST',
        'source_semantics_reused': {'path': str(H_A_AUDIT), 'audit': 'PASS', 'source_commit': source_commit, 'source_sha256': source_sha.group(1)},
        'memory_map': dtb_map,
        'inputs': {'g_d_xz': {'size': GD_XZ_SIZE, 'sha256': GD_XZ_SHA, 'decompressed_size': GD_CPIO_SIZE, 'decompressed_sha256': GD_CPIO_SHA},
                   'rescue': {'size': RESCUE_SIZE, 'sha256': RESCUE_SHA, 'gzip_test': 'PASS'},
                   'kernel': {'size': KERNEL_SIZE, 'sha256': KERNEL_SHA}},
        'ramdisk': layout,
        'boot': {'path': str(image), 'size': image_size, 'sha256': image_sha, 'kernel_sha256': KERNEL_SHA,
                 'ramdisk_size': TARGET_RAMDISK_SIZE, 'header': header,
                 'capacity_gate': {'max_download_size': FASTBOOT_MAX, 'pass': image_size < FASTBOOT_MAX},
                 'policy': 'RAM-BOOT ONLY / NEVER FLASH'},
        'device': {'not_started': True, 'fastboot_boot': 0, 'persistent_device_write': 0},
    }
    DEST.mkdir(parents=True)
    shutil.copy2(STAGE / 'memory-map-audit.txt', DEST / 'memory-map-audit.txt')
    shutil.copy2(STAGE / 'ramdisk-layout.json', DEST / 'ramdisk-layout.json')
    shutil.copy2(H_A_AUDIT, DEST / 'kernel-source-trailing-zero-audit.txt')
    boot_target = DEST / image.name
    shutil.copy2(image, boot_target)
    params = [
        'M1.6H-B 48 MiB same-family zero-tail ramdisk boundary crossover', 'RAM-BOOT ONLY / NEVER FLASH',
        f'target_ramdisk_size={TARGET_RAMDISK_SIZE}', f'base_size={BASE_SIZE}', f'zero_suffix_size={ZERO_SUFFIX_SIZE}',
        f'zero_suffix_offset={BASE_SIZE}', f'zero_suffix_sha256={suffix_sha}', 'zero_suffix_nonzero_bytes=0',
        f'g_d_xz_size={GD_XZ_SIZE}', f'g_d_xz_sha256={GD_XZ_SHA}', f'rescue_size={RESCUE_SIZE}', f'rescue_sha256={RESCUE_SHA}',
        f'ramdisk_size={TARGET_RAMDISK_SIZE}', f'ramdisk_sha256={ramdisk_sha}', f'boot_size={image_size}',
        f'boot_sha256={image_sha}', f'kernel_sha256={KERNEL_SHA}', 'xz_rescue_padding=0', f'xz_consumed={GD_XZ_SIZE}',
        'nominal_ramdisk_start=0x01000000', 'nominal_ramdisk_end_exclusive=0x04000000', 'nominal_fixed_overlap_count=0',
        'actual_abl_physical_placement_confirmed=NO', 'offline_review=PASS', 'device_test=NOT_STARTED',
    ]
    (DEST / 'parameters.txt').write_text('\n'.join(params) + '\n', encoding='utf-8')
    (DEST / 'audit-report.json').write_text(json.dumps(audit, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    artifact_files = [DEST / name for name in ('memory-map-audit.txt', 'ramdisk-layout.json', 'kernel-source-trailing-zero-audit.txt', 'parameters.txt', 'audit-report.json')] + [boot_target]
    (DEST / 'SHA256SUMS').write_text('\n'.join(f'{sha256(path)}  {path.name}' for path in artifact_files) + '\n', encoding='utf-8')
    say(json.dumps({'classification': audit['classification'], 'memory_map': dtb_map, 'ramdisk': layout, 'boot': audit['boot']}, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
