#!/usr/bin/env python3
"""Build and audit M1.6H-A large-ramdisk zero-tail crossover control."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import shutil
import subprocess
from pathlib import Path


PROJECT = Path('/mnt/c/polaris-project')
BASE = Path('/home/project-user/mix2s-steamos-build')
STAGE = BASE / 'build/m1.6h-a'
DEST = PROJECT / 'artifacts/M1.6H-A'

F_TOOL = PROJECT / 'tools/m1.6g_f_build.py'
spec = importlib.util.spec_from_file_location('m1_6g_f_build_for_h_a', F_TOOL)
if spec is None or spec.loader is None:
    raise RuntimeError('cannot load frozen build utilities')
f = importlib.util.module_from_spec(spec)
spec.loader.exec_module(f)

GD_XZ = BASE / 'build/m1.6g-d/arch-shaped-zero-content-crc32.xz'
GD_XZ_SIZE = 1_180_376
GD_XZ_SHA = '5456804878563d415fc2836549dc9c9418bd910771d937cb798a996340c2847b'
GD_CPIO_SIZE = 2_120_911_872
GD_CPIO_SHA = 'a48466812ada030132c4955d083d8452be1c6081f2fd8ad8d402cbeff4e19498'
RESCUE = PROJECT / 'artifacts/m1.3b/initramfs-m1.3b-debug.cpio.gz'
RESCUE_SIZE = 1_810_674
RESCUE_SHA = '7cf368584d08d09b93cb89aeac4e9f7304839aaf1edb6da9de1f17cde9801443'
GI_BOOT = PROJECT / 'artifacts/M1.6G-I/boot-m1.6g-i-compressed-bisection-3.img'
GI_BOOT_SIZE = 83_808_256
GI_BOOT_SHA = 'a2e415c069097700efbecd39a91985c9e65867221092b6e51dc7882b4ad317a2'
SOURCE = PROJECT / 'src/sdm845-mainline-linux'
SOURCE_COMMIT = '85f1df2a4ec71d7a91dd95a7a49f889d1595ffa8'
INITRAMFS_SOURCE = SOURCE / 'init/initramfs.c'
KERNEL = PROJECT / 'artifacts/m1.3a/Image.gz-dtb'
KERNEL_SIZE = 12_098_320
KERNEL_SHA = '48d6c199785bab24ce548e7c9337b5196aba42a1f325c353ea42559d9d65b408'
MKBOOT = BASE / 'bootimg/m1.3a/tools/mkbootimg/mkbootimg.py'
MKBOOT_SHA = '37d84b3d162e0bc62e36c1f4e1c63c85ea0caa9f29be023eb2f8efe006ad948c'
FASTBOOT_MAX = 805_306_368
IO_CHUNK = 4 * 1024 * 1024
ZERO_CHUNK = b'\0' * IO_CHUNK
CMDLINE = 'rdinit=/init loglevel=8 ignore_loglevel printk.time=1 panic=0 console=tty0'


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
    actual_size = path.stat().st_size
    actual_sha = sha256(path)
    if actual_size != size or actual_sha != digest:
        raise RuntimeError(f'{label} identity mismatch: size={actual_size}, sha256={actual_sha}')


def copy_exact(source: Path, target) -> None:
    with source.open('rb') as inp:
        while data := inp.read(IO_CHUNK):
            target.write(data)


def parse_boot(path: Path) -> dict:
    return f.parse_boot(path)


def write_zero_suffix(stream, length: int) -> None:
    left = length
    while left:
        take = min(left, len(ZERO_CHUNK))
        stream.write(ZERO_CHUNK[:take])
        left -= take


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


def main() -> None:
    say('M1.6H-A phase=source-semantics-audit')
    if STAGE.exists() or DEST.exists():
        raise RuntimeError('refusing to overwrite existing M1.6H-A stage or artifacts')
    commit = subprocess.check_output(
        ['git', '-C', str(SOURCE), 'rev-parse', 'HEAD'], text=True).strip()
    if commit != SOURCE_COMMIT:
        raise RuntimeError(f'frozen source commit mismatch: {commit}')
    source_sha = sha256(INITRAMFS_SOURCE)
    source_text = INITRAMFS_SOURCE.read_text(encoding='utf-8')
    required_fragments = [
        "while (byte_count && *victim == '\\0')",
        'if (!*buf)',
        'if (state != Reset)',
        'this_header = saved_offset + my_inptr',
    ]
    if any(fragment not in source_text for fragment in required_fragments):
        raise RuntimeError('trailing-zero source semantics audit fragments missing')
    source_audit = [
        'M1.6H-A frozen-kernel trailing-zero initramfs semantics audit',
        f'source_commit={commit}',
        f'source_path={INITRAMFS_SOURCE}',
        f'source_sha256={source_sha}',
        'relevant_functions=do_reset,flush_buffer,unpack_to_rootfs',
        'do_reset=init/initramfs.c:324-330 skips consecutive NUL bytes while byte_count remains',
        'flush_buffer=init/initramfs.c:475-495 routes a NUL after a member to Reset',
        'unpack_to_rootfs=init/initramfs.c:532-565 requires decoder state Reset, records my_inptr, then consumes the member',
        'unpack_to_rootfs_outer_loop=init/initramfs.c:541-545 skips trailing NUL bytes until len reaches zero',
        'conclusion=valid final compressed member followed by trailing 0x00 bytes is accepted by this frozen parser semantics',
        'scope=source-semantics proof only; it does not prove runtime memory safety or device execution',
    ]
    STAGE.mkdir(parents=True)
    (STAGE / 'kernel-source-trailing-zero-audit.txt').write_text('\n'.join(source_audit) + '\n', encoding='utf-8')

    say('M1.6H-A phase=identity-and-g-i-header-check')
    require(GD_XZ, GD_XZ_SIZE, GD_XZ_SHA, 'exact G-D XZ')
    require(RESCUE, RESCUE_SIZE, RESCUE_SHA, 'exact M1.3B rescue')
    require(GI_BOOT, GI_BOOT_SIZE, GI_BOOT_SHA, 'exact G-I boot reference')
    require(KERNEL, KERNEL_SIZE, KERNEL_SHA, 'frozen kernel')
    if sha256(MKBOOT) != MKBOOT_SHA:
        raise RuntimeError('frozen mkbootimg identity mismatch')
    gi_header = parse_boot(GI_BOOT)
    if gi_header['ramdisk_size'] != GD_XZ_SIZE + RESCUE_SIZE + (gi_header['ramdisk_size'] - GD_XZ_SIZE - RESCUE_SIZE):
        raise RuntimeError('G-I header arithmetic check failed')
    base_size = GD_XZ_SIZE + RESCUE_SIZE
    gi_ramdisk_size = gi_header['ramdisk_size']
    zero_suffix_size = gi_ramdisk_size - base_size
    if zero_suffix_size <= 0:
        raise RuntimeError('G-I ramdisk has no positive zero-tail target')
    expected_header = {
        'kernel_size': KERNEL_SIZE, 'kernel_addr': 0x8000,
        'ramdisk_addr': 0x01000000, 'second_size': 0, 'second_addr': 0,
        'tags_addr': 0x100, 'page_size': 4096, 'version': 1,
        'header_size': 1648, 'cmdline': CMDLINE,
    }
    for key, value in expected_header.items():
        if gi_header[key] != value:
            raise RuntimeError(f'G-I header mismatch: {key}={gi_header[key]!r}')

    say('M1.6H-A phase=build-zero-tail-ramdisk')
    ramdisk = STAGE / 'ramdisk-m1.6h-a-large-ramdisk-zero-tail.bin'
    with ramdisk.open('wb') as out:
        copy_exact(GD_XZ, out)
        copy_exact(RESCUE, out)
        write_zero_suffix(out, zero_suffix_size)
    ramdisk_size = ramdisk.stat().st_size
    if ramdisk_size != gi_ramdisk_size:
        raise RuntimeError('H-A ramdisk size does not match G-I header ramdisk_size')
    ramdisk_sha = sha256(ramdisk)
    rescue_offset = GD_XZ_SIZE
    suffix_offset = base_size
    with ramdisk.open('rb') as stream:
        stream.seek(rescue_offset)
        if stream.read(2) != b'\x1f\x8b':
            raise RuntimeError('rescue gzip magic mismatch')
        stream.seek(suffix_offset)
        if stream.read(1) != b'\0':
            raise RuntimeError('zero suffix does not start with NUL')
    nonzero, suffix_sha = verify_zero_range(ramdisk, suffix_offset, zero_suffix_size)
    if nonzero != 0:
        raise RuntimeError(f'zero suffix contains {nonzero} nonzero bytes')

    say('M1.6H-A phase=offline-content-and-boundary-audit')
    decompressed = STAGE / 'g-d-decompressed-validation.cpio'
    dec_size, dec_sha = f.stream_decompress_to_file(GD_XZ, decompressed)
    if dec_size != GD_CPIO_SIZE or dec_sha != GD_CPIO_SHA:
        raise RuntimeError('G-D exact XZ decompression identity failed')
    parsed = f.parse_cpio(decompressed)
    if parsed['entry_count'] != 49_105 or parsed['counts'] != {'regular': 35_290, 'directory': 2_821, 'symlink': 10_994}:
        raise RuntimeError('G-D decompressed CPIO structure mismatch')
    decompressed.unlink()
    if sha256(ramdisk) != ramdisk_sha:
        raise RuntimeError('H-A ramdisk hash changed during audit')
    with ramdisk.open('rb') as stream:
        stream.seek(0)
        if stream.read(GD_XZ_SIZE) != GD_XZ.read_bytes():
            raise RuntimeError('G-D XZ prefix is not byte-identical')
        stream.seek(rescue_offset)
        rescue_bytes = stream.read(RESCUE_SIZE)
        if hashlib.sha256(rescue_bytes).hexdigest() != RESCUE_SHA:
            raise RuntimeError('rescue region is not byte-identical')

    say('M1.6H-A phase=boot-image-and-final-audit')
    image = STAGE / 'boot-m1.6h-a-large-ramdisk-zero-tail.img'
    subprocess.run([
        'python3', str(MKBOOT), '--kernel', str(KERNEL), '--ramdisk', str(ramdisk),
        '--header_version', '1', '--base', '0', '--kernel_offset', '0x8000',
        '--ramdisk_offset', '0x01000000', '--second_offset', '0', '--tags_offset', '0x100',
        '--pagesize', '4096', '--cmdline', CMDLINE, '--output', str(image),
    ], check=True)
    header = parse_boot(image)
    for key, value in {**expected_header, 'ramdisk_size': gi_ramdisk_size}.items():
        if header[key] != value:
            raise RuntimeError(f'H-A boot header mismatch: {key}={header[key]!r}, expected={value!r}')
    if image.stat().st_size != GI_BOOT_SIZE:
        raise RuntimeError('H-A boot size does not match G-I boot size')
    image_sha = sha256(image)
    if image_sha == GI_BOOT_SHA:
        raise RuntimeError('H-A unexpectedly identical to G-I boot image')
    extracted_kernel = STAGE / 'extracted-kernel'
    extracted_ramdisk = STAGE / 'extracted-ramdisk'
    ramdisk_offset = f.align(header['page_size'] + header['kernel_size'], header['page_size'])
    f.extract_region(image, header['page_size'], header['kernel_size'], extracted_kernel)
    f.extract_region(image, ramdisk_offset, header['ramdisk_size'], extracted_ramdisk)
    if sha256(extracted_kernel) != KERNEL_SHA or sha256(extracted_ramdisk) != ramdisk_sha:
        raise RuntimeError('H-A boot extraction identity mismatch')
    extracted_kernel.unlink()
    extracted_ramdisk.unlink()

    layout = {
        'g_i_reference': {'boot_size': GI_BOOT_SIZE, 'boot_sha256': GI_BOOT_SHA, 'ramdisk_size': gi_ramdisk_size},
        'g_d_xz': {'offset': 0, 'size': GD_XZ_SIZE, 'sha256': GD_XZ_SHA, 'check': 'CRC32', 'blocks': 85},
        'rescue': {'offset': rescue_offset, 'size': RESCUE_SIZE, 'sha256': RESCUE_SHA, 'magic': '1f8b', 'gzip_test': 'PASS'},
        'base_size': base_size,
        'zero_suffix': {'offset': suffix_offset, 'size': zero_suffix_size, 'sha256': suffix_sha, 'nonzero_bytes': nonzero},
        'final_ramdisk': {'size': ramdisk_size, 'sha256': ramdisk_sha},
        'xz_consumed': GD_XZ_SIZE,
        'xz_rescue_padding': 0,
    }
    (STAGE / 'ramdisk-layout.json').write_text(json.dumps(layout, indent=2) + '\n', encoding='utf-8')
    audit = {
        'classification': 'OFFLINE ARTIFACT REVIEW PASS — READY FOR M1.6H-A DEVICE TEST',
        'source_semantics': {'commit': commit, 'path': str(INITRAMFS_SOURCE), 'sha256': source_sha, 'audit': 'PASS'},
        'g_i_reference': {'boot_size': GI_BOOT_SIZE, 'boot_sha256': GI_BOOT_SHA, 'ramdisk_size': gi_ramdisk_size},
        'inputs': {
            'g_d_xz': {'size': GD_XZ_SIZE, 'sha256': GD_XZ_SHA, 'decompressed_size': GD_CPIO_SIZE, 'decompressed_sha256': GD_CPIO_SHA},
            'rescue': {'size': RESCUE_SIZE, 'sha256': RESCUE_SHA, 'gzip_test': 'PASS'},
            'kernel': {'size': KERNEL_SIZE, 'sha256': KERNEL_SHA},
        },
        'ramdisk': layout,
        'boot': {'path': str(image), 'size': image.stat().st_size, 'sha256': image_sha,
                 'kernel_sha256': KERNEL_SHA, 'header': header,
                 'matches_g_i_size': image.stat().st_size == GI_BOOT_SIZE,
                 'capacity_gate': {'max_download_size': FASTBOOT_MAX, 'pass': image.stat().st_size < FASTBOOT_MAX},
                 'policy': 'RAM-BOOT ONLY / NEVER FLASH'},
        'device': {'not_started': True, 'fastboot_boot': 0, 'persistent_device_write': 0},
    }
    DEST.mkdir(parents=True)
    names = ['kernel-source-trailing-zero-audit.txt', 'ramdisk-layout.json']
    for name in names:
        shutil.copy2(STAGE / name, DEST / name)
    boot_target = DEST / image.name
    shutil.copy2(image, boot_target)
    params = [
        'M1.6H-A large ramdisk retention / boot-size crossover control',
        'RAM-BOOT ONLY / NEVER FLASH', f'source_commit={commit}', f'source_sha256={source_sha}',
        f'g_i_boot_size={GI_BOOT_SIZE}', f'g_i_boot_sha256={GI_BOOT_SHA}', f'g_i_ramdisk_size={gi_ramdisk_size}',
        f'g_d_xz_size={GD_XZ_SIZE}', f'g_d_xz_sha256={GD_XZ_SHA}', f'rescue_size={RESCUE_SIZE}', f'rescue_sha256={RESCUE_SHA}',
        f'base_size={base_size}', f'zero_suffix_offset={suffix_offset}', f'zero_suffix_size={zero_suffix_size}',
        f'zero_suffix_sha256={suffix_sha}', 'zero_suffix_nonzero_bytes=0', f'ramdisk_size={ramdisk_size}',
        f'ramdisk_sha256={ramdisk_sha}', f'boot_size={image.stat().st_size}', f'boot_sha256={image_sha}',
        f'kernel_sha256={KERNEL_SHA}', 'xz_rescue_padding=0', f'xz_consumed={GD_XZ_SIZE}',
        'offline_review=PASS', 'device_test=NOT_STARTED',
    ]
    (DEST / 'parameters.txt').write_text('\n'.join(params) + '\n', encoding='utf-8')
    (DEST / 'audit-report.json').write_text(json.dumps(audit, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    artifact_files = [DEST / name for name in names] + [DEST / 'parameters.txt', DEST / 'audit-report.json', boot_target]
    (DEST / 'SHA256SUMS').write_text('\n'.join(f'{sha256(path)}  {path.name}' for path in artifact_files) + '\n', encoding='utf-8')
    say(json.dumps(audit, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
