#!/usr/bin/env python3
"""Build and audit M1.6G-G compressed-input bisection midpoint #1."""
from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import lzma
import subprocess
from pathlib import Path


PROJECT = Path('/mnt/c/polaris-project')
BASE = Path('/home/project-user/mix2s-steamos-build')
STAGE = BASE / 'build/m1.6g-g'
DEST = PROJECT / 'artifacts/M1.6G-G'
PARENT_TOOL = PROJECT / 'tools/m1.6g_f_build.py'

spec = importlib.util.spec_from_file_location('m1_6g_f_build', PARENT_TOOL)
if spec is None or spec.loader is None:
    raise RuntimeError('cannot load M1.6G-F builder utilities')
f = importlib.util.module_from_spec(spec)
spec.loader.exec_module(f)
f.STAGE = STAGE

GF_CPIO = BASE / 'build/m1.6g-f/arch-shaped-synthetic-entropy-final.cpio'
GF_CPIO_SHA = 'd3211a31fa80e8d2c0c452cc331693fc1070821497390e4cc3907a9d1383f359'
GF_XZ_SIZE = 546_297_316
GF_XZ_SHA = 'fb314872cf72b88625960ed890cc5d7e7a6c1295f823f1add28d8be065da43d1'
GF_ENTROPY = 541_552_100
GF_PLAN = PROJECT / 'artifacts/M1.6G-F/entropy-plan.json'
LOW_PASS = 1_180_376
HIGH_FAIL = GF_XZ_SIZE
TARGET = (LOW_PASS + HIGH_FAIL) // 2
INITIAL_ENTROPY = GF_ENTROPY // 2
MAX_ATTEMPTS = 3
HARD_DELTA = 4 * 1024 * 1024
PREFERRED_DELTA = 2 * 1024 * 1024


def say(message: str) -> None:
    print(message, flush=True)


def allocate_initial(parent_quotas: list[int]) -> list[int]:
    quotas = [value // 2 for value in parent_quotas]
    residual = INITIAL_ENTROPY - sum(quotas)
    for index in range(len(quotas)):
        if residual == 0:
            break
        if quotas[index] < parent_quotas[index]:
            quotas[index] += 1
            residual -= 1
    if residual != 0 or sum(quotas) != INITIAL_ENTROPY:
        raise RuntimeError('initial half-quota residual allocation failed')
    return quotas


def allocate_proportional(total: int, parent_quotas: list[int]) -> list[int]:
    if not 0 <= total <= sum(parent_quotas):
        raise RuntimeError('requested entropy total outside parent bounds')
    result = []
    cumulative_parent = 0
    allocated = 0
    parent_total = sum(parent_quotas)
    for value in parent_quotas:
        cumulative_parent += value
        target_cumulative = cumulative_parent * total // parent_total
        quota = target_cumulative - allocated
        result.append(quota)
        allocated = target_cumulative
    if sum(result) != total or any(q > p for q, p in zip(result, parent_quotas)):
        raise RuntimeError('proportional nested quota allocation failed')
    return result


def nested_segments(parent_segments: list[tuple[int, int, int]], parent_quotas: list[int],
                    child_quotas: list[int]) -> list[tuple[int, int, int]]:
    by_block: list[list[tuple[int, int, int]]] = [[] for _ in parent_quotas]
    for segment in parent_segments:
        by_block[segment[2]].append(segment)
    result = []
    for block_index, segments in enumerate(by_block):
        parent_total = parent_quotas[block_index]
        child_total = child_quotas[block_index]
        if not 0 <= child_total <= parent_total:
            raise RuntimeError(f'child quota exceeds G-F in block {block_index + 1}')
        cumulative = 0
        allocated = 0
        for offset, parent_length, parent_block in segments:
            cumulative += parent_length
            target_cumulative = cumulative * child_total // parent_total if parent_total else 0
            child_length = target_cumulative - allocated
            if child_length:
                if child_length > parent_length:
                    raise RuntimeError('child segment exceeds G-F segment')
                result.append((offset, child_length, parent_block))
            allocated = target_cumulative
        if allocated != child_total:
            raise RuntimeError(f'nested segment allocation mismatch in block {block_index + 1}')
    return result


def nested_audit(parent_path: Path, child_path: Path,
                 parent_segments: list[tuple[int, int, int]],
                 child_segments: list[tuple[int, int, int]]) -> dict:
    parent_map = {offset: (length, block) for offset, length, block in parent_segments}
    checked = 0
    violations = []
    with parent_path.open('rb') as parent, child_path.open('rb') as child:
        for offset, length, block in child_segments:
            inherited = parent_map.get(offset)
            if inherited is None or inherited[1] != block or length > inherited[0]:
                violations.append({'offset': offset, 'length': length, 'block': block})
                continue
            parent.seek(offset)
            child.seek(offset)
            if parent.read(length) != child.read(length):
                violations.append({'offset': offset, 'length': length, 'block': block, 'reason': 'prefix bytes differ'})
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
    say('M1.6G-G phase=identity-and-parent-check')
    if STAGE.exists() or DEST.exists():
        raise RuntimeError('refusing to overwrite existing M1.6G-G stage or artifacts')
    f.require(f.ZERO_CPIO, f.CPIO_SIZE, f.CPIO_SHA, 'G-D zero CPIO')
    f.require(GF_CPIO, f.CPIO_SIZE, GF_CPIO_SHA, 'G-F synthetic CPIO')
    f.require(f.ZERO_XZ, f.ZERO_XZ_SIZE, f.ZERO_XZ_SHA, 'G-D zero XZ')
    gf_xz = BASE / 'build/m1.6g-f/arch-shaped-synthetic-entropy-final-crc32.xz'
    f.require(gf_xz, GF_XZ_SIZE, GF_XZ_SHA, 'G-F synthetic XZ')
    f.require(f.RESCUE, f.RESCUE_SIZE, f.RESCUE_SHA, 'M1.3B rescue')
    f.require(f.KERNEL, f.KERNEL_SIZE, f.KERNEL_SHA, 'frozen kernel')
    if not f.MKBOOT.is_file() or f.sha256(f.MKBOOT) != f.MKBOOT_SHA:
        raise RuntimeError('frozen mkbootimg identity mismatch')
    if not GF_PLAN.is_file():
        raise RuntimeError('G-F entropy plan missing')
    parent_plan = json.loads(GF_PLAN.read_text(encoding='utf-8'))
    parent_quotas = [int(value) for value in parent_plan['final_quotas']]
    if (parent_plan['seed_utf8'] != f.SEED.decode() or len(parent_quotas) != 85 or
            sum(parent_quotas) != GF_ENTROPY or parent_plan['max_segment_bytes'] != f.SEGMENT):
        raise RuntimeError('G-F entropy parent plan mismatch')
    xz_version = subprocess.check_output(['xz', '--version'], text=True).splitlines()[0]
    if xz_version != 'xz (XZ Utils) 5.4.5':
        raise RuntimeError(f'XZ Utils version mismatch: {xz_version}')
    STAGE.mkdir(parents=True)

    say('M1.6G-G phase=structural-and-nesting-baseline')
    baseline = f.parse_cpio(f.ZERO_CPIO)
    parent_structure = f.parse_cpio(GF_CPIO)
    if not f.compare_structure(baseline, parent_structure)['all_structural_fields_match']:
        raise RuntimeError('G-F parent structure differs from G-D baseline')
    chunks, capacities = f.make_block_chunks(baseline['entries'], 85)
    parent_segments = f.entropy_segments(chunks, capacities, parent_quotas)
    parent_entropy_check = f.verify_entropy(GF_CPIO, parent_segments)
    if parent_entropy_check['entropy_bytes_verified'] != GF_ENTROPY:
        raise RuntimeError('G-F parent entropy verification failed')

    quotas = allocate_initial(parent_quotas)
    if sum(quotas) != INITIAL_ENTROPY:
        raise RuntimeError('initial entropy total mismatch')
    tuning_rows = []
    final_cpio = None
    final_xz = None
    final_transform = None
    final_structure = None
    final_nested = None
    final_blocks = None
    final_human = None
    final_segments = None
    for attempt in range(MAX_ATTEMPTS):
        say(f'M1.6G-G phase=entropy-transform round={attempt} entropy_bytes={sum(quotas)}')
        cpio = STAGE / f'arch-shaped-synthetic-entropy-mid-r{attempt}.cpio'
        xz = STAGE / f'arch-shaped-synthetic-entropy-mid-r{attempt}-crc32.xz'
        segments = nested_segments(parent_segments, parent_quotas, quotas)
        transform = f.write_synthetic(f.ZERO_CPIO, cpio, segments)
        parsed = f.parse_cpio(cpio)
        structure_diff = f.compare_structure(baseline, parsed)
        if (transform['size'] != f.CPIO_SIZE or parsed['entry_count'] != f.EXPECTED_ENTRIES or
                parsed['counts'] != f.EXPECTED_COUNTS or not structure_diff['all_structural_fields_match']):
            raise RuntimeError('G-G structural audit failed')
        entropy_check = f.verify_entropy(cpio, segments)
        nesting = nested_audit(GF_CPIO, cpio, parent_segments, segments)
        if not nesting['nested_prefix_property'] or entropy_check['unexpected_changed_ranges'] != 0:
            raise RuntimeError('G-G nested entropy audit failed')
        say(f'M1.6G-G phase=xz-compress round={attempt}')
        blocks, robot, human = f.compress_cpio(cpio, xz)
        size = xz.stat().st_size
        signed_delta = size - TARGET
        tuning_rows.append({
            'round': attempt, 'entropy_bytes': sum(quotas), 'xz_size': size,
            'target_size': TARGET, 'signed_delta': signed_delta,
            'absolute_delta': abs(signed_delta),
            'within_2MiB': abs(signed_delta) <= PREFERRED_DELTA,
            'within_4MiB': abs(signed_delta) <= HARD_DELTA,
        })
        say(f'M1.6G-G measurement round={attempt} xz_size={size} signed_delta={signed_delta}')
        final_cpio, final_xz = cpio, xz
        final_transform = transform
        final_structure = {
            'size': parsed['size'], 'sha256': transform['sha256'],
            'entry_count': parsed['entry_count'], 'counts': parsed['counts'],
            'regular_logical_bytes': parsed['regular_logical_bytes'],
            'trailing_bytes': parsed['trailing_bytes'],
            'structure_comparison': structure_diff,
            'entropy_verification': entropy_check,
        }
        final_nested, final_blocks, final_human, final_segments = nesting, blocks, human, segments
        if abs(signed_delta) <= HARD_DELTA:
            break
        if attempt + 1 == MAX_ATTEMPTS:
            raise RuntimeError('M1.6G-G BLOCKED — MIDPOINT COMPRESSED-SIZE TARGET NOT MATCHED')
        next_total = min(max(sum(quotas) + TARGET - size, 0), GF_ENTROPY)
        quotas = allocate_proportional(next_total, parent_quotas)
        cpio.unlink()
        xz.unlink()
    if final_cpio is None or final_xz is None:
        raise RuntimeError('no final G-G candidate')

    write_csv(STAGE / 'tuning-rounds.csv', tuning_rows)
    entropy_plan = {
        'generator': 'Python hashlib.shake_256',
        'seed_utf8': f.SEED.decode(),
        'parent': 'M1.6G-F final entropy workload',
        'parent_entropy_bytes': GF_ENTROPY,
        'initial_entropy_bytes': INITIAL_ENTROPY,
        'final_entropy_bytes': sum(quotas),
        'initial_rule': 'floor(Q_GF_i/2), residual assigned by ascending block index',
        'tuning_rule': 'E_new=clamp(E + target-current, 0, G-F total), distributed by G-F block proportions',
        'distribution': 'same 85-block/subchunk ordering and SHAKE stream; child prefix length never exceeds G-F',
        'final_quotas': quotas,
        'tuning_rounds': len(tuning_rows),
    }
    (STAGE / 'entropy-plan.json').write_text(json.dumps(entropy_plan, indent=2) + '\n', encoding='utf-8')
    (STAGE / 'nested-entropy-audit.json').write_text(json.dumps(final_nested, indent=2) + '\n', encoding='utf-8')
    (STAGE / 'synthetic-structure-audit.json').write_text(
        json.dumps(final_structure, indent=2, ensure_ascii=False) + '\n', encoding='utf-8'
    )
    final_size = final_xz.stat().st_size
    final_xz_sha = f.sha256(final_xz)
    block_rows = []
    for index, (zero, parent, current, quota, parent_quota) in enumerate(
            zip(f.xz_robot(f.ZERO_XZ)[0], f.xz_robot(gf_xz)[0], final_blocks, quotas, parent_quotas), 1):
        block_rows.append({
            'block_index': index,
            'uncompressed_offset': current['uncompressed_offset'],
            'uncompressed_size': current['uncompressed_size'],
            'G-D_zero_compressed_size': zero['compressed_size'],
            'G-F_parent_compressed_size': parent['compressed_size'],
            'G-G_compressed_size': current['compressed_size'],
            'G-F_entropy_quota': parent_quota,
            'G-G_entropy_quota': quota,
            'nested_quota': quota <= parent_quota,
        })
    write_csv(STAGE / 'block-profile-final.csv', block_rows)
    (STAGE / 'xz-list.txt').write_text(final_human, encoding='utf-8')

    say('M1.6G-G phase=exact-decompression-validation')
    decompressed = STAGE / 'decompressed-validation.cpio'
    decompressed_size, decompressed_sha = f.stream_decompress_to_file(final_xz, decompressed)
    if decompressed_size != f.CPIO_SIZE or decompressed_sha != final_transform['sha256']:
        raise RuntimeError('G-G exact decompression identity failed')
    decompressed_structure = f.parse_cpio(decompressed)
    if not f.compare_structure(baseline, decompressed_structure)['all_structural_fields_match']:
        raise RuntimeError('G-G decompressed structural audit failed')
    decompressed.unlink()

    rescue = f.RESCUE.read_bytes()
    rescue_info = f.rescue_audit(rescue)
    ramdisk = STAGE / 'ramdisk-m1.6g-g.bin'
    with ramdisk.open('wb') as out, final_xz.open('rb') as inp:
        while data := inp.read(f.IO_CHUNK):
            out.write(data)
        out.write(rescue)
    ramdisk_sha = f.sha256(ramdisk)
    boundary = f.stream_boundary(ramdisk, final_size, final_transform['sha256'], rescue)

    say('M1.6G-G phase=boot-image-and-final-audit')
    image = STAGE / 'boot-m1.6g-g-compressed-midpoint.img'
    subprocess.run([
        'python3', str(f.MKBOOT), '--kernel', str(f.KERNEL), '--ramdisk', str(ramdisk),
        '--header_version', '1', '--base', '0', '--kernel_offset', '0x8000',
        '--ramdisk_offset', '0x01000000', '--second_offset', '0', '--tags_offset', '0x100',
        '--pagesize', '4096', '--cmdline', f.CMDLINE, '--output', str(image),
    ], check=True)
    header = f.parse_boot(image)
    expected = {
        'kernel_size': f.KERNEL_SIZE, 'kernel_addr': 0x8000,
        'ramdisk_size': ramdisk.stat().st_size, 'ramdisk_addr': 0x01000000,
        'second_size': 0, 'second_addr': 0, 'tags_addr': 0x100,
        'page_size': 4096, 'version': 1, 'header_size': 1648, 'cmdline': f.CMDLINE,
    }
    for key, value in expected.items():
        if header[key] != value:
            raise RuntimeError(f'boot header mismatch: {key}')
    extracted_kernel = STAGE / 'extracted-kernel'
    extracted_ramdisk = STAGE / 'extracted-ramdisk'
    kernel_offset = header['page_size']
    ramdisk_offset = f.align(kernel_offset + header['kernel_size'], header['page_size'])
    f.extract_region(image, kernel_offset, header['kernel_size'], extracted_kernel)
    f.extract_region(image, ramdisk_offset, header['ramdisk_size'], extracted_ramdisk)
    if f.sha256(extracted_kernel) != f.KERNEL_SHA or f.sha256(extracted_ramdisk) != ramdisk_sha:
        raise RuntimeError('boot extraction identity failed')
    if f.stream_boundary(extracted_ramdisk, final_size, final_transform['sha256'], rescue) != boundary:
        raise RuntimeError('boot ramdisk boundary audit failed')
    extracted_kernel.unlink()
    extracted_ramdisk.unlink()
    image_size = image.stat().st_size
    image_sha = f.sha256(image)
    if image_size >= f.FASTBOOT_MAX:
        raise RuntimeError('G-G candidate exceeds fastboot max-download-size')

    pass_next = (final_size + HIGH_FAIL) // 2
    fail_next = (LOW_PASS + final_size) // 2
    audit = {
        'classification': 'OFFLINE ARTIFACT REVIEW PASS — READY FOR M1.6G-G DEVICE TEST',
        'bisection': {
            'known_pass_xz': LOW_PASS, 'known_fail_xz': HIGH_FAIL,
            'nominal_midpoint_target': TARGET, 'actual_xz_size': final_size,
            'target_signed_delta': final_size - TARGET,
            'target_absolute_delta': abs(final_size - TARGET),
            'next_target_if_pass': pass_next, 'next_target_if_fail': fail_next,
        },
        'entropy_plan': entropy_plan,
        'nested_entropy_audit': final_nested,
        'synthetic_cpio': {
            'path': str(final_cpio), **final_transform, 'structure': final_structure,
        },
        'xz': {
            'path': str(final_xz), 'size': final_size, 'sha256': final_xz_sha,
            'target': TARGET, 'signed_delta': final_size - TARGET,
            'absolute_delta': abs(final_size - TARGET),
            'percentage_delta': abs(final_size - TARGET) / TARGET * 100,
            'check': 'CRC32', 'blocks': 85, 'block_size': '24MiB',
            'dictionary': '8MiB', 'xz_version': xz_version, 'xz_test': 'PASS',
            'decompressed_size': decompressed_size, 'decompressed_sha256': decompressed_sha,
        },
        'boundary': boundary,
        'proven_rescue': rescue_info,
        'boot': {
            'path': str(image), 'size': image_size, 'sha256': image_sha,
            'kernel_sha256': f.KERNEL_SHA, 'ramdisk_size': ramdisk.stat().st_size,
            'ramdisk_sha256': ramdisk_sha, 'header': header,
            'capacity_gate': {'max_download_size': f.FASTBOOT_MAX, 'pass': image_size < f.FASTBOOT_MAX},
            'policy': 'RAM-BOOT ONLY / NEVER FLASH',
        },
        'tuning_rounds': tuning_rows,
        'recommended_next': 'M1.6G-H — COMPRESSED-INPUT SCALE BISECTION #2',
        'recommended_next_experiment_executed': False,
    }

    DEST.mkdir(parents=True)
    compact_names = [
        'entropy-plan.json', 'nested-entropy-audit.json', 'tuning-rounds.csv',
        'block-profile-final.csv', 'synthetic-structure-audit.json', 'xz-list.txt',
    ]
    for name in compact_names:
        (DEST / name).write_bytes((STAGE / name).read_bytes())
    boot_target = DEST / image.name
    with image.open('rb') as inp, boot_target.open('wb') as out:
        while data := inp.read(f.IO_CHUNK):
            out.write(data)
    parameters = [
        'M1.6G-G compressed-input scale bisection #1', 'RAM-BOOT ONLY / NEVER FLASH',
        f'known_pass_xz={LOW_PASS}', f'known_fail_xz={HIGH_FAIL}',
        f'nominal_target={TARGET}', f'actual_xz_size={final_size}',
        f'absolute_target_delta={abs(final_size - TARGET)}',
        f'percentage_target_delta={abs(final_size - TARGET) / TARGET * 100:.9f}',
        f'gf_entropy_bytes={GF_ENTROPY}', f'gg_entropy_bytes={sum(quotas)}',
        f'tuning_rounds={len(tuning_rows)}', 'nested_prefix_property=PASS',
        f'cpio_path={final_cpio}', f'cpio_size={f.CPIO_SIZE}',
        f'cpio_sha256={final_transform["sha256"]}', f'xz_path={final_xz}',
        f'xz_sha256={final_xz_sha}', 'xz_check=CRC32', 'xz_blocks=85',
        f'rescue_offset={final_size}', f'rescue_sha256={f.RESCUE_SHA}',
        f'ramdisk_size={ramdisk.stat().st_size}', f'ramdisk_sha256={ramdisk_sha}',
        f'boot_size={image_size}', f'boot_sha256={image_sha}', f'kernel_sha256={f.KERNEL_SHA}',
        f'next_target_if_pass={pass_next}', f'next_target_if_fail={fail_next}',
        'offline_review=PASS',
    ]
    (DEST / 'parameters.txt').write_text('\n'.join(parameters) + '\n', encoding='utf-8')
    (DEST / 'audit-report.json').write_text(json.dumps(audit, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    artifact_files = [DEST / name for name in compact_names] + [DEST / 'parameters.txt', DEST / 'audit-report.json', boot_target]
    (DEST / 'SHA256SUMS').write_text(
        '\n'.join(f'{f.sha256(path)}  {path.name}' for path in artifact_files) + '\n', encoding='utf-8'
    )
    say(json.dumps({
        'classification': audit['classification'], 'bisection': audit['bisection'],
        'entropy': {'G-F': GF_ENTROPY, 'G-G': sum(quotas), 'rounds': len(tuning_rows)},
        'nested': final_nested, 'cpio': audit['synthetic_cpio'], 'xz': audit['xz'],
        'boundary': boundary, 'boot': audit['boot'],
    }, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
