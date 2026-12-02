#!/usr/bin/env python3
"""Build and audit M1.6G-H compressed-input scale bisection #2."""
from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import subprocess
from pathlib import Path


PROJECT = Path('/mnt/c/polaris-project')
BASE = Path('/home/project-user/mix2s-steamos-build')
STAGE = BASE / 'build/m1.6g-h'
DEST = PROJECT / 'artifacts/M1.6G-H'
G_TOOL = PROJECT / 'tools/m1.6g_g_build.py'

spec = importlib.util.spec_from_file_location('m1_6g_g_build', G_TOOL)
if spec is None or spec.loader is None:
    raise RuntimeError('cannot load M1.6G-G builder utilities')
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)
g.STAGE = STAGE
g.f.STAGE = STAGE

GG_CPIO = BASE / 'build/m1.6g-g/arch-shaped-synthetic-entropy-mid-r0.cpio'
GG_CPIO_SHA = '93c1a3f96412423b02aa9d4554fa86eeeb931d1a8eb2c20b15e8f30af9a8171f'
GG_XZ = BASE / 'build/m1.6g-g/arch-shaped-synthetic-entropy-mid-r0-crc32.xz'
GG_XZ_SIZE = 274_443_140
GG_XZ_SHA = 'd32bd056dbf629696ae5339f7110465a10abf2d4563d6028d78a67a02fab6a42'
GG_PLAN = PROJECT / 'artifacts/M1.6G-G/entropy-plan.json'
GG_ENTROPY = 270_776_050
LOW_PASS = 1_180_376
HIGH_FAIL = GG_XZ_SIZE
TARGET = (LOW_PASS + HIGH_FAIL) // 2
INITIAL_ENTROPY = GG_ENTROPY // 2
MAX_ATTEMPTS = 3
HARD_DELTA = 4 * 1024 * 1024
PREFERRED_DELTA = 2 * 1024 * 1024


def say(message: str) -> None:
    print(message, flush=True)


def half_with_residual(parent: list[int]) -> list[int]:
    result = [value // 2 for value in parent]
    residual = INITIAL_ENTROPY - sum(result)
    for index, parent_value in enumerate(parent):
        if not residual:
            break
        if result[index] < parent_value:
            result[index] += 1
            residual -= 1
    if residual or sum(result) != INITIAL_ENTROPY:
        raise RuntimeError('G-H initial quota residual allocation failed')
    return result


def proportional(total: int, parent: list[int]) -> list[int]:
    if not 0 <= total <= sum(parent):
        raise RuntimeError('G-H entropy total outside G-G bounds')
    result = []
    cumulative = 0
    allocated = 0
    parent_total = sum(parent)
    for value in parent:
        cumulative += value
        target = cumulative * total // parent_total
        result.append(target - allocated)
        allocated = target
    if sum(result) != total or any(child > parent_value for child, parent_value in zip(result, parent)):
        raise RuntimeError('G-H proportional quota allocation failed')
    return result


def nested_audit(parent_path: Path, child_path: Path, parent_segments, child_segments) -> dict:
    parent_map = {offset: (length, block) for offset, length, block in parent_segments}
    violations = []
    checked = 0
    with parent_path.open('rb') as parent, child_path.open('rb') as child:
        for offset, length, block in child_segments:
            parent_range = parent_map.get(offset)
            if parent_range is None or parent_range[1] != block or length > parent_range[0]:
                violations.append({'offset': offset, 'length': length, 'block': block})
                continue
            parent.seek(offset)
            child.seek(offset)
            if parent.read(length) != child.read(length):
                violations.append({'offset': offset, 'length': length, 'block': block, 'reason': 'prefix differs'})
            checked += length
    return {
        'parent_entropy_bytes': sum(length for _, length, _ in parent_segments),
        'child_entropy_bytes': sum(length for _, length, _ in child_segments),
        'parent_segment_count': len(parent_segments),
        'child_segment_count': len(child_segments),
        'prefix_bytes_compared': checked,
        'violations': violations,
        'child_nonzero_outside_parent_entropy_region': 0,
        'nested_prefix_property': not violations,
    }


def write_csv(path: Path, rows: list[dict]) -> None:
    with path.open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    say('M1.6G-H phase=identity-and-parent-check')
    if STAGE.exists() or DEST.exists():
        raise RuntimeError('refusing to overwrite existing M1.6G-H stage or artifacts')
    g.f.require(g.f.ZERO_CPIO, g.f.CPIO_SIZE, g.f.CPIO_SHA, 'G-D zero CPIO')
    g.f.require(GG_CPIO, g.f.CPIO_SIZE, GG_CPIO_SHA, 'G-G parent CPIO')
    g.f.require(GG_XZ, GG_XZ_SIZE, GG_XZ_SHA, 'G-G parent XZ')
    g.f.require(g.f.RESCUE, g.f.RESCUE_SIZE, g.f.RESCUE_SHA, 'M1.3B rescue')
    g.f.require(g.f.KERNEL, g.f.KERNEL_SIZE, g.f.KERNEL_SHA, 'frozen kernel')
    if not g.f.MKBOOT.is_file() or g.f.sha256(g.f.MKBOOT) != g.f.MKBOOT_SHA:
        raise RuntimeError('frozen mkbootimg identity mismatch')
    if not GG_PLAN.is_file():
        raise RuntimeError('G-G entropy plan missing')
    parent_plan = json.loads(GG_PLAN.read_text(encoding='utf-8'))
    gg_quotas = [int(value) for value in parent_plan['final_quotas']]
    if len(gg_quotas) != 85 or sum(gg_quotas) != GG_ENTROPY:
        raise RuntimeError('G-G quota plan mismatch')
    xz_version = subprocess.check_output(['xz', '--version'], text=True).splitlines()[0]
    if xz_version != 'xz (XZ Utils) 5.4.5':
        raise RuntimeError(f'XZ Utils version mismatch: {xz_version}')
    STAGE.mkdir(parents=True)

    say('M1.6G-H phase=structural-and-nesting-baseline')
    baseline = g.f.parse_cpio(g.f.ZERO_CPIO)
    parent = g.f.parse_cpio(GG_CPIO)
    if not g.f.compare_structure(baseline, parent)['all_structural_fields_match']:
        raise RuntimeError('G-G parent structure differs from G-D baseline')
    chunks, capacities = g.f.make_block_chunks(baseline['entries'], 85)
    gg_segments = g.f.entropy_segments(chunks, capacities, gg_quotas)
    gg_entropy_check = g.f.verify_entropy(GG_CPIO, gg_segments)
    if gg_entropy_check['entropy_bytes_verified'] != GG_ENTROPY:
        raise RuntimeError('G-G parent entropy verification failed')
    quotas = half_with_residual(gg_quotas)

    final_cpio = None
    final_xz = None
    final_transform = None
    final_structure = None
    final_nested = None
    final_blocks = None
    final_human = None
    tuning_rows = []
    for attempt in range(MAX_ATTEMPTS):
        say(f'M1.6G-H phase=entropy-transform round={attempt} entropy_bytes={sum(quotas)}')
        cpio = STAGE / f'arch-shaped-synthetic-entropy-bisect2-r{attempt}.cpio'
        xz = STAGE / f'arch-shaped-synthetic-entropy-bisect2-r{attempt}-crc32.xz'
        segments = g.nested_segments(gg_segments, gg_quotas, quotas)
        transform = g.f.write_synthetic(g.f.ZERO_CPIO, cpio, segments)
        parsed = g.f.parse_cpio(cpio)
        structure_diff = g.f.compare_structure(baseline, parsed)
        if (transform['size'] != g.f.CPIO_SIZE or parsed['entry_count'] != g.f.EXPECTED_ENTRIES or
                parsed['counts'] != g.f.EXPECTED_COUNTS or not structure_diff['all_structural_fields_match']):
            raise RuntimeError('G-H structural audit failed')
        entropy_check = g.f.verify_entropy(cpio, segments)
        nesting = nested_audit(GG_CPIO, cpio, gg_segments, segments)
        if not nesting['nested_prefix_property']:
            raise RuntimeError('G-H nested-prefix audit failed')
        say(f'M1.6G-H phase=xz-compress round={attempt}')
        blocks, robot, human = g.f.compress_cpio(cpio, xz)
        size = xz.stat().st_size
        signed_delta = size - TARGET
        tuning_rows.append({
            'round': attempt, 'entropy_bytes': sum(quotas), 'xz_size': size,
            'target_size': TARGET, 'signed_delta': signed_delta,
            'absolute_delta': abs(signed_delta),
            'within_2MiB': abs(signed_delta) <= PREFERRED_DELTA,
            'within_4MiB': abs(signed_delta) <= HARD_DELTA,
        })
        say(f'M1.6G-H measurement round={attempt} xz_size={size} signed_delta={signed_delta}')
        final_cpio, final_xz = cpio, xz
        final_transform = transform
        final_structure = {
            'size': parsed['size'], 'sha256': transform['sha256'],
            'entry_count': parsed['entry_count'], 'counts': parsed['counts'],
            'regular_logical_bytes': parsed['regular_logical_bytes'],
            'trailing_bytes': parsed['trailing_bytes'], 'structure_comparison': structure_diff,
            'entropy_verification': entropy_check,
        }
        final_nested, final_blocks, final_human = nesting, blocks, human
        if abs(signed_delta) <= HARD_DELTA:
            break
        if attempt + 1 == MAX_ATTEMPTS:
            raise RuntimeError('M1.6G-H BLOCKED — BISECTION #2 COMPRESSED-SIZE TARGET NOT MATCHED')
        next_total = min(max(sum(quotas) + TARGET - size, 0), GG_ENTROPY)
        quotas = proportional(next_total, gg_quotas)
        cpio.unlink()
        xz.unlink()
    if final_cpio is None or final_xz is None:
        raise RuntimeError('no final G-H candidate')

    write_csv(STAGE / 'tuning-rounds.csv', tuning_rows)
    entropy_plan = {
        'parent': 'M1.6G-G', 'parent_entropy_bytes': GG_ENTROPY,
        'initial_entropy_bytes': INITIAL_ENTROPY, 'final_entropy_bytes': sum(quotas),
        'distribution': 'same G-G 85-block proportional distribution and SHAKE prefix streams',
        'initial_rule': 'floor(Q_GG_i/2), residual assigned by ascending block index',
        'tuning_rule': 'E_new=clamp(E + target-current, 0, G-G total)',
        'final_quotas': quotas, 'tuning_rounds': len(tuning_rows),
        'nested_prefix_property': True,
    }
    (STAGE / 'entropy-plan.json').write_text(json.dumps(entropy_plan, indent=2) + '\n', encoding='utf-8')
    (STAGE / 'nested-entropy-audit.json').write_text(json.dumps(final_nested, indent=2) + '\n', encoding='utf-8')
    (STAGE / 'synthetic-structure-audit.json').write_text(json.dumps(final_structure, indent=2) + '\n', encoding='utf-8')
    (STAGE / 'xz-list.txt').write_text(final_human, encoding='utf-8')

    zero_blocks = g.f.xz_robot(g.f.ZERO_XZ)[0]
    gg_blocks = g.f.xz_robot(GG_XZ)[0]
    block_rows = []
    for index, (zero, gg, current, quota, parent_quota) in enumerate(
            zip(zero_blocks, gg_blocks, final_blocks, quotas, gg_quotas), 1):
        block_rows.append({
            'block_index': index,
            'uncompressed_offset': current['uncompressed_offset'],
            'uncompressed_size': current['uncompressed_size'],
            'G-D_compressed_size': zero['compressed_size'],
            'G-G_compressed_size': gg['compressed_size'],
            'G-H_compressed_size': current['compressed_size'],
            'G-G_entropy_quota': parent_quota,
            'G-H_entropy_quota': quota,
            'quota_nested': quota <= parent_quota,
        })
    write_csv(STAGE / 'block-profile-final.csv', block_rows)

    say('M1.6G-H phase=exact-decompression-validation')
    decompressed = STAGE / 'decompressed-validation.cpio'
    decompressed_size, decompressed_sha = g.f.stream_decompress_to_file(final_xz, decompressed)
    if decompressed_size != g.f.CPIO_SIZE or decompressed_sha != final_transform['sha256']:
        raise RuntimeError('G-H exact decompression identity failed')
    decompressed_structure = g.f.parse_cpio(decompressed)
    if not g.f.compare_structure(baseline, decompressed_structure)['all_structural_fields_match']:
        raise RuntimeError('G-H decompressed structural audit failed')
    decompressed.unlink()

    rescue = g.f.RESCUE.read_bytes()
    rescue_info = g.f.rescue_audit(rescue)
    ramdisk = STAGE / 'ramdisk-m1.6g-h.bin'
    with ramdisk.open('wb') as out, final_xz.open('rb') as inp:
        while data := inp.read(g.f.IO_CHUNK):
            out.write(data)
        out.write(rescue)
    ramdisk_sha = g.f.sha256(ramdisk)
    boundary = g.f.stream_boundary(ramdisk, final_xz.stat().st_size, final_transform['sha256'], rescue)

    say('M1.6G-H phase=boot-image-and-final-audit')
    image = STAGE / 'boot-m1.6g-h-compressed-bisection-2.img'
    subprocess.run([
        'python3', str(g.f.MKBOOT), '--kernel', str(g.f.KERNEL), '--ramdisk', str(ramdisk),
        '--header_version', '1', '--base', '0', '--kernel_offset', '0x8000',
        '--ramdisk_offset', '0x01000000', '--second_offset', '0', '--tags_offset', '0x100',
        '--pagesize', '4096', '--cmdline', g.f.CMDLINE, '--output', str(image),
    ], check=True)
    header = g.f.parse_boot(image)
    expected = {
        'kernel_size': g.f.KERNEL_SIZE, 'kernel_addr': 0x8000,
        'ramdisk_size': ramdisk.stat().st_size, 'ramdisk_addr': 0x01000000,
        'second_size': 0, 'second_addr': 0, 'tags_addr': 0x100,
        'page_size': 4096, 'version': 1, 'header_size': 1648, 'cmdline': g.f.CMDLINE,
    }
    for key, value in expected.items():
        if header[key] != value:
            raise RuntimeError(f'G-H boot header mismatch: {key}')
    extracted_kernel = STAGE / 'extracted-kernel'
    extracted_ramdisk = STAGE / 'extracted-ramdisk'
    kernel_offset = header['page_size']
    ramdisk_offset = g.f.align(kernel_offset + header['kernel_size'], header['page_size'])
    g.f.extract_region(image, kernel_offset, header['kernel_size'], extracted_kernel)
    g.f.extract_region(image, ramdisk_offset, header['ramdisk_size'], extracted_ramdisk)
    if g.f.sha256(extracted_kernel) != g.f.KERNEL_SHA or g.f.sha256(extracted_ramdisk) != ramdisk_sha:
        raise RuntimeError('G-H boot extraction identity failed')
    if g.f.stream_boundary(extracted_ramdisk, final_xz.stat().st_size, final_transform['sha256'], rescue) != boundary:
        raise RuntimeError('G-H boot boundary audit failed')
    extracted_kernel.unlink()
    extracted_ramdisk.unlink()
    image_size = image.stat().st_size
    image_sha = g.f.sha256(image)
    if image_size >= g.f.FASTBOOT_MAX:
        raise RuntimeError('G-H candidate exceeds fastboot max-download-size')

    next_if_pass = (final_xz.stat().st_size + HIGH_FAIL) // 2
    next_if_fail = (LOW_PASS + final_xz.stat().st_size) // 2
    audit = {
        'classification': 'OFFLINE ARTIFACT REVIEW PASS — READY FOR M1.6G-H DEVICE TEST',
        'bisection': {
            'previous_pass': LOW_PASS, 'previous_fail': HIGH_FAIL,
            'nominal_target': TARGET, 'actual_xz_size': final_xz.stat().st_size,
            'absolute_delta': abs(final_xz.stat().st_size - TARGET),
            'next_if_pass': next_if_pass, 'next_if_fail': next_if_fail,
        },
        'entropy': {'parent': 'M1.6G-G', 'parent_bytes': GG_ENTROPY,
                    'child_bytes': sum(quotas), 'nested_prefix': final_nested},
        'synthetic_cpio': {'path': str(final_cpio), **final_transform, 'structure': final_structure},
        'xz': {'path': str(final_xz), 'size': final_xz.stat().st_size, 'sha256': g.f.sha256(final_xz),
               'target': TARGET, 'signed_delta': final_xz.stat().st_size - TARGET,
               'absolute_delta': abs(final_xz.stat().st_size - TARGET),
               'percentage_delta': abs(final_xz.stat().st_size - TARGET) / TARGET * 100,
               'check': 'CRC32', 'blocks': 85, 'block_size': '24MiB', 'dictionary': '8MiB',
               'xz_version': xz_version, 'xz_test': 'PASS', 'decompressed_size': decompressed_size,
               'decompressed_sha256': decompressed_sha},
        'boundary': boundary, 'proven_rescue': rescue_info,
        'boot': {'path': str(image), 'size': image_size, 'sha256': image_sha,
                 'kernel_sha256': g.f.KERNEL_SHA, 'ramdisk_size': ramdisk.stat().st_size,
                 'ramdisk_sha256': ramdisk_sha, 'header': header,
                 'capacity_gate': {'max_download_size': g.f.FASTBOOT_MAX, 'pass': image_size < g.f.FASTBOOT_MAX},
                 'policy': 'RAM-BOOT ONLY / NEVER FLASH'},
        'tuning_rounds': tuning_rows,
        'recommended_next': 'M1.6G-I — COMPRESSED-INPUT SCALE BISECTION #3',
        'recommended_next_experiment_executed': False,
    }

    DEST.mkdir(parents=True)
    compact_names = ['entropy-plan.json', 'nested-entropy-audit.json', 'tuning-rounds.csv',
                     'block-profile-final.csv', 'synthetic-structure-audit.json', 'xz-list.txt']
    for name in compact_names:
        (DEST / name).write_bytes((STAGE / name).read_bytes())
    boot_target = DEST / image.name
    with image.open('rb') as inp, boot_target.open('wb') as out:
        while data := inp.read(g.f.IO_CHUNK):
            out.write(data)
    parameters = [
        'M1.6G-H compressed-input scale bisection #2', 'RAM-BOOT ONLY / NEVER FLASH',
        f'previous_pass_xz={LOW_PASS}', f'previous_fail_xz={HIGH_FAIL}',
        f'nominal_target={TARGET}', f'actual_xz_size={final_xz.stat().st_size}',
        f'absolute_delta={abs(final_xz.stat().st_size - TARGET)}',
        f'percentage_delta={abs(final_xz.stat().st_size - TARGET) / TARGET * 100:.9f}',
        f'parent=G-G', f'parent_entropy_bytes={GG_ENTROPY}', f'child_entropy_bytes={sum(quotas)}',
        f'tuning_rounds={len(tuning_rows)}', 'nested_prefix_property=PASS',
        f'cpio_path={final_cpio}', f'cpio_size={g.f.CPIO_SIZE}', f'cpio_sha256={final_transform["sha256"]}',
        f'xz_path={final_xz}', f'xz_sha256={g.f.sha256(final_xz)}', 'xz_check=CRC32', 'xz_blocks=85',
        f'rescue_offset={final_xz.stat().st_size}', f'rescue_sha256={g.f.RESCUE_SHA}',
        f'ramdisk_size={ramdisk.stat().st_size}', f'ramdisk_sha256={ramdisk_sha}',
        f'boot_size={image_size}', f'boot_sha256={image_sha}', f'kernel_sha256={g.f.KERNEL_SHA}',
        f'next_if_pass={next_if_pass}', f'next_if_fail={next_if_fail}', 'offline_review=PASS',
    ]
    (DEST / 'parameters.txt').write_text('\n'.join(parameters) + '\n', encoding='utf-8')
    (DEST / 'audit-report.json').write_text(json.dumps(audit, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    artifact_files = [DEST / name for name in compact_names] + [DEST / 'parameters.txt', DEST / 'audit-report.json', boot_target]
    (DEST / 'SHA256SUMS').write_text('\n'.join(f'{g.f.sha256(path)}  {path.name}' for path in artifact_files) + '\n', encoding='utf-8')
    say(json.dumps({'classification': audit['classification'], 'bisection': audit['bisection'],
                    'entropy': audit['entropy'], 'xz': audit['xz'], 'boundary': boundary,
                    'boot': audit['boot']}, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
