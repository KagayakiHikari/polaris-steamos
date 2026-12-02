#!/usr/bin/env python3
"""Build and audit M1.6G-F Arch-scale synthetic entropy control."""
from __future__ import annotations

import csv
import gzip
import hashlib
import json
import lzma
import os
import stat
import struct
import subprocess
from collections import Counter
from pathlib import Path


PROJECT = Path('/mnt/c/polaris-project')
BASE = Path('/home/project-user/mix2s-steamos-build')
STAGE = BASE / 'build/m1.6g-f'
DEST = PROJECT / 'artifacts/M1.6G-F'
ZERO_CPIO = BASE / 'build/m1.6g-d/arch-shaped-zero-content.cpio'
ZERO_XZ = BASE / 'build/m1.6g-d/arch-shaped-zero-content-crc32.xz'
REAL_XZ = BASE / 'build/m1.6e-b/arch-rootfs-cpio-crc32.xz'
KERNEL = PROJECT / 'artifacts/m1.3a/Image.gz-dtb'
RESCUE = PROJECT / 'artifacts/m1.3b/initramfs-m1.3b-debug.cpio.gz'
PROVEN_BOOT = PROJECT / 'artifacts/m1.3b/boot-m1.3b-firstboot.img'
MKBOOT = BASE / 'bootimg/m1.3a/tools/mkbootimg/mkbootimg.py'

CPIO_SIZE = 2_120_911_872
CPIO_SHA = 'a48466812ada030132c4955d083d8452be1c6081f2fd8ad8d402cbeff4e19498'
ZERO_XZ_SIZE = 1_180_376
ZERO_XZ_SHA = '5456804878563d415fc2836549dc9c9418bd910771d937cb798a996340c2847b'
REAL_XZ_SIZE = 542_732_628
REAL_XZ_SHA = 'e32b48afdeb6862b971a8faefc2a92ed2efb2044520336cd9cd80021a8c70507'
EXPECTED_COUNTS = {'regular': 35_290, 'directory': 2_821, 'symlink': 10_994}
EXPECTED_ENTRIES = 49_105
EXPECTED_REGULAR_BYTES = 2_112_939_831
EXPECTED_TRAILING = 84
RESCUE_SIZE = 1_810_674
RESCUE_SHA = '7cf368584d08d09b93cb89aeac4e9f7304839aaf1edb6da9de1f17cde9801443'
KERNEL_SIZE = 12_098_320
KERNEL_SHA = '48d6c199785bab24ce548e7c9337b5196aba42a1f325c353ea42559d9d65b408'
MKBOOT_SHA = '37d84b3d162e0bc62e36c1f4e1c63c85ea0caa9f29be023eb2f8efe006ad948c'
CMDLINE = 'rdinit=/init loglevel=8 ignore_loglevel printk.time=1 panic=0 console=tty0'
BLOCK = 24 * 1024 * 1024
SEGMENT = 1024 * 1024
SEED = b'M1.6G-F:block-profile:v1'
MAX_ATTEMPTS = 3
HARD_DELTA = 4 * 1024 * 1024
PREFERRED_DELTA = 1024 * 1024
FASTBOOT_MAX = 805_306_368
IO_CHUNK = 4 * 1024 * 1024


def say(message: str) -> None:
    print(message, flush=True)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        while data := f.read(IO_CHUNK):
            h.update(data)
    return h.hexdigest()


def require(path: Path, size: int, digest: str, label: str) -> None:
    if not path.is_file():
        raise RuntimeError(f'{label} missing: {path}')
    actual_size = path.stat().st_size
    actual_sha = sha256(path)
    if actual_size != size or actual_sha != digest:
        raise RuntimeError(f'{label} identity mismatch: size={actual_size}, sha256={actual_sha}')


def align4(value: int) -> int:
    return (value + 3) & ~3


def align(value: int, boundary: int) -> int:
    return (value + boundary - 1) // boundary * boundary


def kind(mode: int) -> str:
    return {
        stat.S_IFREG: 'regular',
        stat.S_IFDIR: 'directory',
        stat.S_IFLNK: 'symlink',
        stat.S_IFCHR: 'char_device',
        stat.S_IFBLK: 'block_device',
        stat.S_IFIFO: 'fifo',
        stat.S_IFSOCK: 'socket',
    }.get(stat.S_IFMT(mode), 'unknown')


def parse_cpio(path: Path) -> dict:
    entries = []
    counts = Counter()
    regular_bytes = 0
    with path.open('rb') as f:
        offset = 0
        while True:
            header_offset = offset
            header = f.read(110)
            if len(header) != 110 or header[:6] != b'070701':
                raise RuntimeError(f'newc header failure at {header_offset}')
            offset += 110
            fields = [int(header[6 + i * 8:14 + i * 8], 16) for i in range(13)]
            namesize, filesize = fields[11], fields[6]
            name_raw = f.read(namesize)
            if len(name_raw) != namesize or not name_raw.endswith(b'\0'):
                raise RuntimeError(f'newc name failure at {header_offset}')
            offset += namesize
            name_padding = align4(offset) - offset
            pad = f.read(name_padding)
            if len(pad) != name_padding or any(pad):
                raise RuntimeError(f'newc name padding failure at {header_offset}')
            offset += name_padding
            name = name_raw[:-1].decode('utf-8', 'surrogateescape')
            data_offset = offset
            if name == 'TRAILER!!!':
                if filesize:
                    f.seek(filesize, os.SEEK_CUR)
                    offset += filesize
                data_padding = align4(offset) - offset
                pad = f.read(data_padding)
                if len(pad) != data_padding or any(pad):
                    raise RuntimeError('trailer padding failure')
                offset += data_padding
                trailer_offset = header_offset
                archive_end = offset
                break
            entry_kind = kind(fields[1])
            payload_hash = None
            symlink_target = None
            if entry_kind == 'symlink':
                payload = f.read(filesize)
                if len(payload) != filesize:
                    raise RuntimeError('short symlink payload')
                payload_hash = hashlib.sha256(payload).hexdigest()
                symlink_target = payload.decode('utf-8', 'surrogateescape')
            else:
                f.seek(filesize, os.SEEK_CUR)
            offset += filesize
            data_padding = align4(offset) - offset
            pad = f.read(data_padding)
            if len(pad) != data_padding or any(pad):
                raise RuntimeError(f'newc data padding failure at {header_offset}')
            offset += data_padding
            entry = {
                'name': name,
                'name_hex': name_raw[:-1].hex(),
                'type': entry_kind,
                'ino': fields[0], 'mode': fields[1], 'uid': fields[2], 'gid': fields[3],
                'nlink': fields[4], 'mtime': fields[5], 'filesize': filesize,
                'devmajor': fields[7], 'devminor': fields[8],
                'rdevmajor': fields[9], 'rdevminor': fields[10],
                'namesize': namesize, 'check': fields[12],
                'header_offset': header_offset, 'data_offset': data_offset,
                'payload_sha256': payload_hash, 'symlink_target': symlink_target,
            }
            entries.append(entry)
            counts[entry_kind] += 1
            if entry_kind == 'regular':
                regular_bytes += filesize
        trailing = path.stat().st_size - archive_end
        tail = f.read()
        if len(tail) != trailing or any(tail):
            raise RuntimeError('non-zero or truncated CPIO trailing region')
    return {
        'size': path.stat().st_size,
        'entries': entries,
        'entry_count': len(entries),
        'counts': dict(counts),
        'regular_logical_bytes': regular_bytes,
        'trailer_offset': trailer_offset,
        'archive_end': archive_end,
        'trailing_bytes': trailing,
        'trailing_sha256': hashlib.sha256(tail).hexdigest(),
    }


STRUCTURAL_KEYS = (
    'name_hex', 'type', 'ino', 'mode', 'uid', 'gid', 'nlink', 'mtime', 'filesize',
    'devmajor', 'devminor', 'rdevmajor', 'rdevminor', 'namesize', 'check',
    'header_offset', 'data_offset', 'payload_sha256', 'symlink_target',
)


def compare_structure(reference: dict, candidate: dict) -> dict:
    differences = Counter()
    if len(reference['entries']) != len(candidate['entries']):
        differences['entry_count'] += 1
    for left, right in zip(reference['entries'], candidate['entries']):
        for key in STRUCTURAL_KEYS:
            if left.get(key) != right.get(key):
                differences[key] += 1
    for key in ('size', 'trailer_offset', 'archive_end', 'trailing_bytes', 'trailing_sha256'):
        if reference[key] != candidate[key]:
            differences[key] += 1
    return {'differences': dict(differences), 'all_structural_fields_match': not differences}


def xz_robot(path: Path) -> tuple[list[dict], str]:
    output = subprocess.check_output(
        ['xz', '--robot', '--list', '--verbose', '--verbose', str(path)], text=True
    )
    blocks = []
    for line in output.splitlines():
        fields = line.split('\t')
        if fields[0] != 'block':
            continue
        blocks.append({
            'index': int(fields[2]),
            'compressed_offset': int(fields[4]),
            'uncompressed_offset': int(fields[5]),
            'compressed_size': int(fields[6]),
            'uncompressed_size': int(fields[7]),
            'check': fields[9],
            'filters': fields[-1],
        })
    return blocks, output


def make_block_chunks(entries: list[dict], block_count: int) -> tuple[list[list[tuple[int, int]]], list[int]]:
    chunks: list[list[tuple[int, int]]] = [[] for _ in range(block_count)]
    capacities = [0] * block_count
    for entry in entries:
        if entry['type'] != 'regular' or entry['filesize'] == 0:
            continue
        start = entry['data_offset']
        end = start + entry['filesize']
        cursor = start
        while cursor < end:
            block_index = cursor // BLOCK
            block_end = min((block_index + 1) * BLOCK, CPIO_SIZE)
            region_end = min(end, block_end)
            while cursor < region_end:
                part = min(SEGMENT, region_end - cursor)
                chunks[block_index].append((cursor, part))
                capacities[block_index] += part
                cursor += part
    return chunks, capacities


def entropy_segments(chunks: list[list[tuple[int, int]]], capacities: list[int], quotas: list[int]) -> list[tuple[int, int, int]]:
    result = []
    for block_index, block_chunks in enumerate(chunks):
        capacity = capacities[block_index]
        quota = quotas[block_index]
        if quota < 0 or quota > capacity:
            raise RuntimeError(f'invalid entropy quota for block {block_index + 1}')
        cumulative = 0
        allocated = 0
        for offset, length in block_chunks:
            cumulative += length
            target = (cumulative * quota) // capacity if capacity else 0
            amount = target - allocated
            if amount:
                if amount > length or amount > SEGMENT:
                    raise RuntimeError('entropy segment exceeds source chunk')
                result.append((offset, amount, block_index))
            allocated = target
        if allocated != quota:
            raise RuntimeError(f'quota allocation mismatch in block {block_index + 1}')
    return result


def copy_n(inp, out, count: int, hasher: hashlib._Hash) -> None:
    left = count
    while left:
        data = inp.read(min(IO_CHUNK, left))
        if not data:
            raise RuntimeError('short copy')
        out.write(data)
        hasher.update(data)
        left -= len(data)


def write_synthetic(source: Path, output: Path, segments: list[tuple[int, int, int]]) -> dict:
    digest = hashlib.sha256()
    changed = 0
    cursor = 0
    with source.open('rb') as inp, output.open('wb') as out:
        for offset, length, block_index in segments:
            if offset < cursor:
                raise RuntimeError('overlapping entropy segments')
            copy_n(inp, out, offset - cursor, digest)
            original = inp.read(length)
            if len(original) != length or any(original):
                raise RuntimeError(f'G-D regular payload is not zero at {offset}')
            key = SEED + struct.pack('<Q', block_index) + struct.pack('<Q', offset)
            generated = hashlib.shake_256(key).digest(length)
            out.write(generated)
            digest.update(generated)
            changed += len(generated) - generated.count(0)
            cursor = offset + length
        copy_n(inp, out, source.stat().st_size - cursor, digest)
        if inp.read(1):
            raise RuntimeError('source grew during transform')
    return {
        'size': output.stat().st_size,
        'sha256': digest.hexdigest(),
        'entropy_bytes': sum(length for _, length, _ in segments),
        'actual_nonzero_changed_bytes': changed,
        'segment_count': len(segments),
        'max_segment_bytes': max((length for _, length, _ in segments), default=0),
    }


def verify_entropy(output: Path, segments: list[tuple[int, int, int]]) -> dict:
    checked = 0
    with output.open('rb') as f:
        for offset, length, block_index in segments:
            f.seek(offset)
            actual = f.read(length)
            key = SEED + struct.pack('<Q', block_index) + struct.pack('<Q', offset)
            expected = hashlib.shake_256(key).digest(length)
            if actual != expected:
                raise RuntimeError(f'entropy digest mismatch at {offset}')
            checked += length
    return {'segments_verified': len(segments), 'entropy_bytes_verified': checked, 'unexpected_changed_ranges': 0}


def compress_cpio(source: Path, output: Path) -> tuple[list[dict], str, str]:
    with output.open('wb') as out:
        subprocess.run(
            ['xz', '-6', '--threads=0', '--block-size=24MiB', '--check=crc32', '-c', str(source)],
            check=True, stdout=out,
        )
    subprocess.run(['xz', '-t', str(output)], check=True)
    blocks, robot = xz_robot(output)
    human = subprocess.check_output(['xz', '--list', '--verbose', '--verbose', str(output)], text=True)
    if len(blocks) != 85 or sum(row['uncompressed_size'] for row in blocks) != CPIO_SIZE:
        raise RuntimeError('synthetic XZ block geometry mismatch')
    if any(row['check'] != 'CRC32' or 'dict=8MiB' not in row['filters'] for row in blocks):
        raise RuntimeError('synthetic XZ policy mismatch')
    return blocks, robot, human


def stream_decompress_to_file(path: Path, output: Path) -> tuple[int, str]:
    total = 0
    digest = hashlib.sha256()
    with lzma.open(path, 'rb') as inp, output.open('wb') as out:
        while data := inp.read(IO_CHUNK):
            out.write(data)
            digest.update(data)
            total += len(data)
    return total, digest.hexdigest()


def parse_boot(path: Path) -> dict:
    with path.open('rb') as f:
        raw = f.read(4096)
    if raw[:8] != b'ANDROID!':
        raise RuntimeError('boot magic mismatch')
    names = ('kernel_size', 'kernel_addr', 'ramdisk_size', 'ramdisk_addr', 'second_size',
             'second_addr', 'tags_addr', 'page_size', 'version', 'os_version')
    result = dict(zip(names, struct.unpack_from('<10I', raw, 8)))
    result['cmdline'] = (raw[64:576] + raw[608:1632]).split(b'\0', 1)[0].decode()
    result['header_size'] = struct.unpack_from('<I', raw, 1644)[0]
    return result


def extract_region(source: Path, offset: int, size: int, output: Path) -> None:
    with source.open('rb') as inp, output.open('wb') as out:
        inp.seek(offset)
        left = size
        while left:
            data = inp.read(min(IO_CHUNK, left))
            if not data:
                raise RuntimeError('short boot extraction')
            out.write(data)
            left -= len(data)


def stream_boundary(path: Path, xz_size: int, cpio_sha: str, rescue: bytes) -> dict:
    dec = lzma.LZMADecompressor(format=lzma.FORMAT_XZ)
    fed = 0
    produced = 0
    digest = hashlib.sha256()
    with path.open('rb') as f:
        while not dec.eof:
            data = f.read(IO_CHUNK)
            if not data:
                raise RuntimeError('EOF before XZ stream end')
            fed += len(data)
            pending = data
            while True:
                out = dec.decompress(pending, max_length=IO_CHUNK)
                pending = b''
                if out:
                    digest.update(out)
                    produced += len(out)
                if dec.eof or dec.needs_input:
                    break
        consumed = fed - len(dec.unused_data)
        f.seek(consumed)
        remaining = f.read()
    if consumed != xz_size or produced != CPIO_SIZE or digest.hexdigest() != cpio_sha:
        raise RuntimeError('combined XZ boundary/decompression mismatch')
    if remaining != rescue:
        raise RuntimeError('combined rescue identity mismatch')
    return {
        'xz_consumed': consumed, 'padding': 0, 'rescue_offset': consumed,
        'rescue_size': len(remaining), 'rescue_sha256': hashlib.sha256(remaining).hexdigest(),
        'rescue_magic': remaining[:2].hex(), 'decompressed_size': produced,
        'decompressed_sha256': digest.hexdigest(),
    }


def rescue_audit(rescue: bytes) -> dict:
    raw = gzip.decompress(rescue)
    tmp = STAGE / 'rescue-validation.cpio'
    tmp.write_bytes(raw)
    parsed = parse_cpio(tmp)
    tmp.unlink()
    names = {entry['name'].lstrip('/') for entry in parsed['entries']}
    module_root = 'lib/modules/7.1.0-rc1-sdm845-g85f1df2a4ec7/kernel/drivers/usb/gadget'
    critical = [
        'init', 'bin/busybox', 'dev', 'dev/console', 'dev/null',
        f'{module_root}/libcomposite.ko',
        f'{module_root}/function/u_serial.ko',
        f'{module_root}/function/usb_f_acm.ko',
    ]
    missing = [name for name in critical if name not in names]
    if missing:
        raise RuntimeError(f'actual M1.3B rescue paths missing: {missing}')
    return {
        'size': len(rescue), 'sha256': hashlib.sha256(rescue).hexdigest(),
        'gzip_test': 'PASS', 'entry_count': parsed['entry_count'],
        'critical_paths': critical, 'missing': missing,
        'actual_path_layout': 'bin-and-versioned-lib-modules', 'pass': True,
    }


def write_csv(path: Path, fieldnames: list[str], rows: list[dict]) -> None:
    with path.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    say('M1.6G-F phase=identity-check')
    if STAGE.exists() or DEST.exists():
        raise RuntimeError('refusing to overwrite existing M1.6G-F stage or artifacts')
    require(ZERO_CPIO, CPIO_SIZE, CPIO_SHA, 'G-D zero CPIO')
    require(ZERO_XZ, ZERO_XZ_SIZE, ZERO_XZ_SHA, 'G-D zero XZ')
    require(REAL_XZ, REAL_XZ_SIZE, REAL_XZ_SHA, 'real Arch XZ')
    require(RESCUE, RESCUE_SIZE, RESCUE_SHA, 'M1.3B rescue')
    require(KERNEL, KERNEL_SIZE, KERNEL_SHA, 'frozen kernel')
    require(MKBOOT, MKBOOT.stat().st_size, MKBOOT_SHA, 'frozen mkbootimg')
    xz_version = subprocess.check_output(['xz', '--version'], text=True).splitlines()[0]
    if xz_version != 'xz (XZ Utils) 5.4.5':
        raise RuntimeError(f'XZ Utils version mismatch: {xz_version}')
    STAGE.mkdir(parents=True)

    say('M1.6G-F phase=structural-baseline')
    baseline = parse_cpio(ZERO_CPIO)
    if (baseline['size'] != CPIO_SIZE or baseline['entry_count'] != EXPECTED_ENTRIES or
            baseline['counts'] != EXPECTED_COUNTS or
            baseline['regular_logical_bytes'] != EXPECTED_REGULAR_BYTES or
            baseline['trailing_bytes'] != EXPECTED_TRAILING):
        raise RuntimeError(f'G-D structural baseline mismatch: {baseline}')
    real_blocks, real_robot = xz_robot(REAL_XZ)
    zero_blocks, zero_robot = xz_robot(ZERO_XZ)
    if len(real_blocks) != 85 or len(zero_blocks) != 85:
        raise RuntimeError('real/zero XZ block count mismatch')
    for real, zero in zip(real_blocks, zero_blocks):
        if (real['index'], real['uncompressed_offset'], real['uncompressed_size']) != (
                zero['index'], zero['uncompressed_offset'], zero['uncompressed_size']):
            raise RuntimeError('real/zero XZ uncompressed block boundaries differ')
    chunks, capacities = make_block_chunks(baseline['entries'], 85)
    if sum(capacities) != EXPECTED_REGULAR_BYTES:
        raise RuntimeError('regular block capacity sum mismatch')
    initial_quotas = [min(max(r['compressed_size'] - z['compressed_size'], 0), capacity)
                      for r, z, capacity in zip(real_blocks, zero_blocks, capacities)]
    quotas = initial_quotas[:]
    baseline_rows = []
    for index, (real, zero, capacity, quota) in enumerate(zip(real_blocks, zero_blocks, capacities, quotas), 1):
        baseline_rows.append({
            'block_index': index,
            'uncompressed_offset': real['uncompressed_offset'],
            'uncompressed_size': real['uncompressed_size'],
            'real_compressed_size': real['compressed_size'],
            'zero_compressed_size': zero['compressed_size'],
            'regular_payload_capacity': capacity,
            'initial_entropy_quota': quota,
            'quota_clamped': quota != max(real['compressed_size'] - zero['compressed_size'], 0),
        })
    write_csv(STAGE / 'block-profile-baseline.csv', list(baseline_rows[0]), baseline_rows)
    (STAGE / 'real-xz-robot.txt').write_text(real_robot, encoding='utf-8')
    (STAGE / 'zero-xz-robot.txt').write_text(zero_robot, encoding='utf-8')

    synthetic = STAGE / 'arch-shaped-synthetic-entropy-final.cpio'
    synthetic_xz = STAGE / 'arch-shaped-synthetic-entropy-final-crc32.xz'
    tuning_rows = []
    final_segments = []
    final_transform = None
    final_structure = None
    final_changed = None
    final_blocks = None
    final_robot = None
    final_human = None
    for attempt in range(1, MAX_ATTEMPTS + 1):
        say(f'M1.6G-F phase=entropy-transform attempt={attempt} entropy_bytes={sum(quotas)}')
        final_segments = entropy_segments(chunks, capacities, quotas)
        final_transform = write_synthetic(ZERO_CPIO, synthetic, final_segments)
        if final_transform['size'] != CPIO_SIZE:
            raise RuntimeError('synthetic CPIO size mismatch')
        parsed = parse_cpio(synthetic)
        diff = compare_structure(baseline, parsed)
        if (parsed['entry_count'] != EXPECTED_ENTRIES or parsed['counts'] != EXPECTED_COUNTS or
                parsed['regular_logical_bytes'] != EXPECTED_REGULAR_BYTES or
                not diff['all_structural_fields_match']):
            raise RuntimeError(f'synthetic structural audit failed: {diff}')
        final_changed = verify_entropy(synthetic, final_segments)
        final_structure = {
            'size': parsed['size'], 'sha256': final_transform['sha256'],
            'entry_count': parsed['entry_count'], 'counts': parsed['counts'],
            'regular_logical_bytes': parsed['regular_logical_bytes'],
            'trailer_offset': parsed['trailer_offset'], 'archive_end': parsed['archive_end'],
            'trailing_bytes': parsed['trailing_bytes'],
            'structure_comparison': diff,
            'entropy_verification': final_changed,
        }
        say(f'M1.6G-F phase=xz-compress attempt={attempt}')
        final_blocks, final_robot, final_human = compress_cpio(synthetic, synthetic_xz)
        current_size = synthetic_xz.stat().st_size
        signed_delta = current_size - REAL_XZ_SIZE
        tuning_rows.append({
            'round': attempt, 'entropy_bytes': sum(quotas), 'xz_size': current_size,
            'target_size': REAL_XZ_SIZE, 'signed_delta': signed_delta,
            'absolute_delta': abs(signed_delta), 'within_1MiB': abs(signed_delta) <= PREFERRED_DELTA,
            'within_4MiB': abs(signed_delta) <= HARD_DELTA,
        })
        say(f'M1.6G-F measurement attempt={attempt} xz_size={current_size} signed_delta={signed_delta}')
        if abs(signed_delta) <= HARD_DELTA:
            break
        if attempt == MAX_ATTEMPTS:
            raise RuntimeError('M1.6G-F BLOCKED — SYNTHETIC COMPRESSED-SIZE TARGET NOT MATCHED')
        quotas = [min(max(old + real['compressed_size'] - current['compressed_size'], 0), capacity)
                  for old, real, current, capacity in zip(quotas, real_blocks, final_blocks, capacities)]
    else:
        raise RuntimeError('unreachable tuning state')

    write_csv(STAGE / 'tuning-rounds.csv', list(tuning_rows[0]), tuning_rows)
    final_size = synthetic_xz.stat().st_size
    final_xz_sha = sha256(synthetic_xz)
    final_quotas = quotas[:]
    entropy_plan = {
        'generator': 'Python hashlib.shake_256',
        'seed_utf8': SEED.decode(),
        'block_index_encoding': 'uint64 little-endian, zero-based',
        'absolute_cpio_offset_encoding': 'uint64 little-endian',
        'segment_rule': 'SHAKE256(seed + block_index_le64 + absolute_offset_le64).digest(segment_length)',
        'max_segment_bytes': SEGMENT,
        'distribution': 'per-XZ-block proportional cumulative allocation across regular-data subchunks; entropy prefix plus zero remainder',
        'initial_entropy_bytes': sum(initial_quotas),
        'final_entropy_bytes': sum(final_quotas),
        'initial_quotas': initial_quotas,
        'final_quotas': final_quotas,
        'regular_capacities': capacities,
        'tuning_rounds': len(tuning_rows),
    }
    (STAGE / 'entropy-plan.json').write_text(json.dumps(entropy_plan, indent=2) + '\n', encoding='utf-8')
    (STAGE / 'synthetic-structure-audit.json').write_text(
        json.dumps(final_structure, indent=2, ensure_ascii=False) + '\n', encoding='utf-8'
    )
    changed_report = [
        'M1.6G-F changed-range audit',
        f'source={ZERO_CPIO}', f'candidate={synthetic}',
        'allowed_change_region=regular-file DATA bytes only',
        f'planned_entropy_bytes={final_transform["entropy_bytes"]}',
        f'actual_nonzero_changed_bytes={final_transform["actual_nonzero_changed_bytes"]}',
        f'entropy_segments={final_transform["segment_count"]}',
        f'max_segment_bytes={final_transform["max_segment_bytes"]}',
        f'expected_entropy_bytes_verified={final_changed["entropy_bytes_verified"]}',
        f'unexpected_changed_ranges={final_changed["unexpected_changed_ranges"]}',
        'structural_and_non-regular_bytes_byte-identical=yes',
    ]
    (STAGE / 'changed-ranges-report.txt').write_text('\n'.join(changed_report) + '\n', encoding='utf-8')

    final_rows = []
    absolute_deltas = []
    for index, (real, zero, current, capacity, quota) in enumerate(
            zip(real_blocks, zero_blocks, final_blocks, capacities, final_quotas), 1):
        delta = abs(current['compressed_size'] - real['compressed_size'])
        absolute_deltas.append(delta)
        final_rows.append({
            'block_index': index,
            'uncompressed_offset': current['uncompressed_offset'],
            'uncompressed_size': current['uncompressed_size'],
            'real_compressed_size': real['compressed_size'],
            'zero_compressed_size': zero['compressed_size'],
            'synthetic_compressed_size': current['compressed_size'],
            'absolute_delta': delta,
            'regular_payload_capacity': capacity,
            'final_entropy_quota': quota,
        })
    write_csv(STAGE / 'block-profile-final.csv', list(final_rows[0]), final_rows)
    ordered_deltas = sorted(absolute_deltas)
    median_delta = ordered_deltas[len(ordered_deltas) // 2]
    maximum_delta = max(absolute_deltas)
    (STAGE / 'synthetic-xz-robot.txt').write_text(final_robot, encoding='utf-8')
    (STAGE / 'xz-list.txt').write_text(final_human, encoding='utf-8')

    say('M1.6G-F phase=exact-decompression-validation')
    decompressed = STAGE / 'decompressed-validation.cpio'
    decompressed_size, decompressed_sha = stream_decompress_to_file(synthetic_xz, decompressed)
    if decompressed_size != CPIO_SIZE or decompressed_sha != final_transform['sha256']:
        raise RuntimeError('exact decompression identity mismatch')
    decompressed_parsed = parse_cpio(decompressed)
    decompressed_diff = compare_structure(baseline, decompressed_parsed)
    if not decompressed_diff['all_structural_fields_match']:
        raise RuntimeError('decompressed structural audit failed')
    decompressed.unlink()

    rescue = RESCUE.read_bytes()
    rescue_info = rescue_audit(rescue)
    with gzip.open(RESCUE, 'rb') as inp:
        while inp.read(IO_CHUNK):
            pass
    extracted_proven = STAGE / 'proven-boot-rescue.bin'
    proven_header = parse_boot(PROVEN_BOOT)
    proven_ramdisk_offset = align(proven_header['page_size'] + proven_header['kernel_size'], proven_header['page_size'])
    extract_region(PROVEN_BOOT, proven_ramdisk_offset, proven_header['ramdisk_size'], extracted_proven)
    if extracted_proven.stat().st_size != RESCUE_SIZE or sha256(extracted_proven) != RESCUE_SHA:
        raise RuntimeError('rescue does not match exact proven M1.3B boot member')
    extracted_proven.unlink()

    say('M1.6G-F phase=combined-ramdisk-and-boot')
    ramdisk = STAGE / 'ramdisk-m1.6g-f.bin'
    with ramdisk.open('wb') as out, synthetic_xz.open('rb') as inp:
        while data := inp.read(IO_CHUNK):
            out.write(data)
        out.write(rescue)
    ramdisk_sha = sha256(ramdisk)
    if ramdisk.stat().st_size != final_size + RESCUE_SIZE:
        raise RuntimeError('combined ramdisk size mismatch')
    with ramdisk.open('rb') as f:
        f.seek(final_size)
        if f.read(2) != b'\x1f\x8b':
            raise RuntimeError('rescue boundary gzip magic mismatch')
    boundary = stream_boundary(ramdisk, final_size, final_transform['sha256'], rescue)

    image = STAGE / 'boot-m1.6g-f-arch-scale-synthetic-entropy.img'
    subprocess.run([
        'python3', str(MKBOOT), '--kernel', str(KERNEL), '--ramdisk', str(ramdisk),
        '--header_version', '1', '--base', '0', '--kernel_offset', '0x8000',
        '--ramdisk_offset', '0x01000000', '--second_offset', '0', '--tags_offset', '0x100',
        '--pagesize', '4096', '--cmdline', CMDLINE, '--output', str(image),
    ], check=True)
    header = parse_boot(image)
    expected_header = {
        'kernel_size': KERNEL_SIZE, 'kernel_addr': 0x8000,
        'ramdisk_size': ramdisk.stat().st_size, 'ramdisk_addr': 0x01000000,
        'second_size': 0, 'second_addr': 0, 'tags_addr': 0x100,
        'page_size': 4096, 'version': 1, 'cmdline': CMDLINE, 'header_size': 1648,
    }
    for key, value in expected_header.items():
        if header[key] != value:
            raise RuntimeError(f'boot header mismatch: {key}={header[key]!r}, expected={value!r}')
    extracted_kernel = STAGE / 'extracted-kernel'
    extracted_ramdisk = STAGE / 'extracted-ramdisk'
    kernel_offset = header['page_size']
    ramdisk_offset = align(kernel_offset + header['kernel_size'], header['page_size'])
    extract_region(image, kernel_offset, header['kernel_size'], extracted_kernel)
    extract_region(image, ramdisk_offset, header['ramdisk_size'], extracted_ramdisk)
    if sha256(extracted_kernel) != KERNEL_SHA or sha256(extracted_ramdisk) != ramdisk_sha:
        raise RuntimeError('final boot extraction identity mismatch')
    final_boundary = stream_boundary(extracted_ramdisk, final_size, final_transform['sha256'], rescue)
    if final_boundary != boundary:
        raise RuntimeError('final boot boundary audit mismatch')
    extracted_kernel.unlink()
    extracted_ramdisk.unlink()
    image_size = image.stat().st_size
    image_sha = sha256(image)
    if image_size >= FASTBOOT_MAX:
        raise RuntimeError('candidate exceeds fastboot max-download-size')

    comparison = [
        {'property': 'CPIO bytes', 'G-D': CPIO_SIZE, 'G-F': CPIO_SIZE, 'G-E real Arch': CPIO_SIZE},
        {'property': 'Entries', 'G-D': EXPECTED_ENTRIES, 'G-F': EXPECTED_ENTRIES, 'G-E real Arch': EXPECTED_ENTRIES},
        {'property': 'Regular data', 'G-D': 'zero', 'G-F': 'synthetic entropy', 'G-E real Arch': 'real'},
        {'property': 'XZ blocks', 'G-D': 85, 'G-F': 85, 'G-E real Arch': 85},
        {'property': 'XZ size', 'G-D': ZERO_XZ_SIZE, 'G-F': final_size, 'G-E real Arch': REAL_XZ_SIZE},
        {'property': 'Rescue', 'G-D': 'M1.3B', 'G-F': 'M1.3B', 'G-E real Arch': 'M1.3B'},
        {'property': 'Result', 'G-D': 'PASS', 'G-F': 'pending device test', 'G-E real Arch': 'FAIL'},
    ]

    audit = {
        'classification': 'OFFLINE ARTIFACT REVIEW PASS — READY FOR M1.6G-F DEVICE TEST',
        'baseline': {
            'path': str(ZERO_CPIO), 'size': CPIO_SIZE, 'sha256': CPIO_SHA,
            'entry_count': baseline['entry_count'], 'counts': baseline['counts'],
            'regular_logical_bytes': baseline['regular_logical_bytes'],
            'trailing_bytes': baseline['trailing_bytes'],
        },
        'entropy_plan': entropy_plan,
        'synthetic_cpio': {
            'path': str(synthetic), **final_transform,
            'structure': final_structure, 'changed_ranges': final_changed,
        },
        'synthetic_xz': {
            'path': str(synthetic_xz), 'size': final_size, 'sha256': final_xz_sha,
            'target_size': REAL_XZ_SIZE, 'signed_delta': final_size - REAL_XZ_SIZE,
            'absolute_delta': abs(final_size - REAL_XZ_SIZE),
            'percentage_delta': abs(final_size - REAL_XZ_SIZE) / REAL_XZ_SIZE * 100,
            'check': 'CRC32', 'block_size': '24MiB', 'block_count': 85,
            'dictionary': '8MiB', 'preset': 6, 'threads': 0, 'xz_version': xz_version,
            'xz_test': 'PASS', 'decompressed_size': decompressed_size,
            'decompressed_sha256': decompressed_sha,
            'median_absolute_block_delta': median_delta,
            'maximum_absolute_block_delta': maximum_delta,
        },
        'boundary': boundary,
        'proven_rescue': rescue_info,
        'boot': {
            'path': str(image), 'size': image_size, 'sha256': image_sha,
            'kernel_sha256': KERNEL_SHA, 'ramdisk_size': ramdisk.stat().st_size,
            'ramdisk_sha256': ramdisk_sha, 'header': header,
            'capacity_gate': {'max_download_size': FASTBOOT_MAX, 'pass': image_size < FASTBOOT_MAX},
            'policy': 'RAM-BOOT ONLY / NEVER FLASH',
        },
        'comparison': comparison,
        'tuning_rounds': tuning_rows,
        'recommended_next_if_pass': 'M1.6G-G — REAL-CONTENT / SYNTHETIC-CONTENT CROSSOVER BISECTION',
        'recommended_next_if_fail': 'M1.6G-G — COMPRESSED-INPUT SCALE BISECTION',
        'recommended_next_experiment_executed': False,
    }

    DEST.mkdir(parents=True)
    copy_names = [
        'block-profile-baseline.csv', 'entropy-plan.json', 'tuning-rounds.csv',
        'synthetic-structure-audit.json', 'changed-ranges-report.txt',
        'block-profile-final.csv', 'xz-list.txt',
    ]
    for name in copy_names:
        source = STAGE / name
        target = DEST / name
        target.write_bytes(source.read_bytes())
    boot_target = DEST / image.name
    with image.open('rb') as inp, boot_target.open('wb') as out:
        while data := inp.read(IO_CHUNK):
            out.write(data)
    parameters = [
        'M1.6G-F Arch-scale synthetic entropy / compressed-input stress control',
        'RAM-BOOT ONLY / NEVER FLASH',
        f'zero_cpio_size={CPIO_SIZE}', f'zero_cpio_sha256={CPIO_SHA}',
        f'entries={EXPECTED_ENTRIES}', f'counts={json.dumps(EXPECTED_COUNTS, sort_keys=True)}',
        f'regular_logical_bytes={EXPECTED_REGULAR_BYTES}',
        f'generator=hashlib.shake_256', f'seed={SEED.decode()}',
        f'initial_entropy_bytes={sum(initial_quotas)}', f'final_entropy_bytes={sum(final_quotas)}',
        f'tuning_rounds={len(tuning_rows)}',
        f'synthetic_cpio_path={synthetic}', f'synthetic_cpio_size={CPIO_SIZE}',
        f'synthetic_cpio_sha256={final_transform["sha256"]}',
        f'synthetic_xz_path={synthetic_xz}', f'synthetic_xz_size={final_size}',
        f'synthetic_xz_sha256={final_xz_sha}', f'real_xz_target_size={REAL_XZ_SIZE}',
        f'absolute_size_delta={abs(final_size - REAL_XZ_SIZE)}',
        f'percentage_size_delta={abs(final_size - REAL_XZ_SIZE) / REAL_XZ_SIZE * 100:.9f}',
        f'median_absolute_block_delta={median_delta}', f'maximum_absolute_block_delta={maximum_delta}',
        f'rescue_size={RESCUE_SIZE}', f'rescue_sha256={RESCUE_SHA}', f'rescue_offset={final_size}',
        f'combined_ramdisk_size={ramdisk.stat().st_size}', f'combined_ramdisk_sha256={ramdisk_sha}',
        f'kernel_sha256={KERNEL_SHA}', f'boot_size={image_size}', f'boot_sha256={image_sha}',
        f'mkbootimg_sha256={MKBOOT_SHA}', f'fastboot_max_download_size={FASTBOOT_MAX}',
        'offline_review=PASS',
    ]
    (DEST / 'parameters.txt').write_text('\n'.join(parameters) + '\n', encoding='utf-8')
    (DEST / 'audit-report.json').write_text(json.dumps(audit, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    artifact_files = [DEST / name for name in copy_names] + [DEST / 'parameters.txt', DEST / 'audit-report.json', boot_target]
    (DEST / 'SHA256SUMS').write_text(
        '\n'.join(f'{sha256(path)}  {path.name}' for path in artifact_files) + '\n', encoding='utf-8'
    )
    say(json.dumps({
        'classification': audit['classification'],
        'synthetic_cpio': {'path': str(synthetic), 'size': CPIO_SIZE, 'sha256': final_transform['sha256']},
        'entropy': {'initial_bytes': sum(initial_quotas), 'final_bytes': sum(final_quotas), 'rounds': len(tuning_rows)},
        'synthetic_xz': audit['synthetic_xz'],
        'boundary': boundary,
        'boot': audit['boot'],
    }, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
