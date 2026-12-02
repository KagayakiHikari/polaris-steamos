#!/usr/bin/env python3
"""M1.6D-E2 offline differential analysis; never accesses a device."""
from __future__ import annotations

import gzip
import hashlib
import json
import os
import struct
from pathlib import Path

PROJECT = Path('/mnt/c/polaris-project')
BASE = Path('/home/project-user/mix2s-steamos-build')
OUT = PROJECT / 'artifacts/M1.6D-E2-analysis'
STAGE = BASE / 'build/m1.6d-e2'
MK = BASE / 'bootimg/m1.3a/tools/mkbootimg'
IMAGES = {
    'M1.3B': PROJECT / 'artifacts/m1.3b/boot-m1.3b-firstboot.img',
    'C4': PROJECT / 'artifacts/M1.6D-C4/boot-m1.6d-c4-64m-control.img',
    'C3': PROJECT / 'artifacts/m1.6d-c3/boot-m1.6d-c3-128m-control.img',
}
EXPECTED = {
    'M1.3B': (13_918_208, '361d00a566795b6b39527243be31c9669ea68dd4c7425e41e147bba390a363a3'),
    'C4': (79_212_544, '52473999812cb29f164ea9680161805c79ded9c625043d538176e10ec3f29531'),
    'C3': (146_321_408, '87e9b4c7f5ac35b2200dac0aac1bb4994033aa810dd0cd5264bfc1ea82a1c57b'),
}
EXPECTED_KERNEL = (12_098_320, '48d6c199785bab24ce548e7c9337b5196aba42a1f325c353ea42559d9d65b408')
EXPECTED_RESCUE = (1_810_674, '7cf368584d08d09b93cb89aeac4e9f7304839aaf1edb6da9de1f17cde9801443')
FIELDS = ('kernel_size', 'kernel_addr', 'ramdisk_size', 'ramdisk_addr',
          'second_size', 'second_addr', 'tags_addr', 'page_size', 'version',
          'os_version')
CMDLINE = 'rdinit=/init loglevel=8 ignore_loglevel printk.time=1 panic=0 console=tty0'


def sha256_path(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        while block := f.read(4 * 1024 * 1024):
            h.update(block)
    return h.hexdigest()


def sha1_payload(parts: list[bytes]) -> bytes:
    h = hashlib.sha1()
    for data in parts:
        h.update(data)
        h.update(struct.pack('<I', len(data)))
    return h.digest()


def align(n: int, a: int) -> int:
    return (n + a - 1) // a * a


def read_at(path: Path, offset: int, size: int) -> bytes:
    with path.open('rb') as f:
        f.seek(offset)
        data = f.read(size)
    assert len(data) == size, (path, offset, size, len(data))
    return data


def parse_header(path: Path) -> tuple[dict, bytes]:
    raw = read_at(path, 0, 4096)
    assert raw[:8] == b'ANDROID!'
    h = dict(zip(FIELDS, struct.unpack_from('<10I', raw, 8)))
    h['name_raw_hex'] = raw[48:64].hex()
    h['cmdline_first'] = raw[64:576].split(b'\0', 1)[0].decode('ascii')
    h['id_hex'] = raw[576:608].hex()
    h['extra_cmdline'] = raw[608:1632].split(b'\0', 1)[0].decode('ascii')
    h['recovery_dtbo_size'], h['recovery_dtbo_offset'], h['header_size'] = struct.unpack_from('<IQI', raw, 1632)
    h['raw_offsets'] = {
        'magic': [0, 8], 'legacy_fields': [8, 48], 'name': [48, 64],
        'cmdline': [64, 576], 'id': [576, 608], 'extra_cmdline': [608, 1632],
        'recovery_dtbo_size': [1632, 1636], 'recovery_dtbo_offset': [1636, 1644],
        'header_size': [1644, 1648],
    }
    h['cmdline'] = h['cmdline_first'] + h['extra_cmdline']
    return h, raw


def extract_payload(path: Path, offset: int, size: int, dest: Path) -> None:
    with path.open('rb') as src, dest.open('wb') as out:
        src.seek(offset)
        left = size
        while left:
            block = src.read(min(left, 4 * 1024 * 1024))
            assert block
            out.write(block)
            left -= len(block)


def newc_header(raw: bytes) -> list[int]:
    assert len(raw) == 110 and raw[:6] == b'070701'
    return [int(raw[6 + i * 8:14 + i * 8], 16) for i in range(13)]


def parse_newc(data: bytes, limit: int | None = None) -> list[dict]:
    entries = []
    pos = 0
    end = len(data) if limit is None else limit
    while pos + 110 <= end:
        fields = newc_header(data[pos:pos + 110])
        name_start = pos + 110
        name_end = name_start + fields[11]
        name_raw = data[name_start:name_end]
        assert name_raw.endswith(b'\0')
        name = name_raw[:-1].decode('ascii')
        content = align(name_end, 4)
        next_pos = align(content + fields[6], 4)
        entries.append({'name': name, 'fields': fields, 'header_offset': pos,
                        'name_offset': name_start, 'content_offset': content,
                        'next_offset': next_pos})
        pos = next_pos
        if name == 'TRAILER!!!':
            break
    return entries


def cpio_entry_record(fields: list[int]) -> dict:
    names = ('ino', 'mode', 'uid', 'gid', 'nlink', 'mtime', 'filesize',
             'devmajor', 'devminor', 'rdevmajor', 'rdevminor', 'namesize', 'check')
    return dict(zip(names, fields))


def ranges_for_diff(a: Path, b: Path, common: int, chunk: int = 4 * 1024 * 1024) -> list[list[int]]:
    ranges: list[list[int]] = []
    active = None
    offset = 0
    with a.open('rb') as fa, b.open('rb') as fb:
        while offset < common:
            n = min(chunk, common - offset)
            aa, bb = fa.read(n), fb.read(n)
            assert len(aa) == n and len(bb) == n
            for i, (x, y) in enumerate(zip(aa, bb)):
                if x != y:
                    if active is None:
                        active = [offset + i, offset + i + 1]
                    else:
                        active[1] = offset + i + 1
                elif active is not None:
                    ranges.append(active)
                    active = None
            offset += n
    if active is not None:
        ranges.append(active)
    return ranges


def hex_ranges(raw: bytes) -> list[list[int]]:
    out: list[list[int]] = []
    active = None
    for i, value in enumerate(raw):
        if value:
            if active is None:
                active = [i, i + 1]
            else:
                active[1] = i + 1
        elif active is not None:
            out.append(active)
            active = None
    if active is not None:
        out.append(active)
    return out


def write_header_dump(name: str, raw: bytes, h: dict) -> None:
    lines = [f'{name} raw header page (first 1648 bytes)', '']
    for off in range(0, 1648, 16):
        lines.append(f'{off:04x}: {raw[off:off+16].hex()}')
    lines += ['', 'Decoded fields:']
    for key, value in h.items():
        if key not in ('raw_offsets',):
            lines.append(f'{key}={value}')
    (OUT / f'{name.lower()}-header.txt').write_text('\n'.join(lines) + '\n')


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    STAGE.mkdir(parents=True, exist_ok=True)
    identities = {}
    headers = {}
    raws = {}
    payloads = {}
    for name, path in IMAGES.items():
        assert path.is_file(), path
        size, expected_sha = EXPECTED[name]
        actual_size = path.stat().st_size
        actual_sha = sha256_path(path)
        if (actual_size, actual_sha) != (size, expected_sha):
            raise SystemExit(f'E2 BLOCKED — FROZEN ARTIFACT IDENTITY MISMATCH: {name} size={actual_size} sha256={actual_sha}')
        h, raw = parse_header(path)
        assert h['version'] == 1 and h['page_size'] == 4096 and h['header_size'] == 1648
        assert h['cmdline'] == CMDLINE
        ramdisk_offset = h['page_size'] + align(h['kernel_size'], h['page_size'])
        kernel_path = STAGE / f'{name.lower()}-kernel'
        ramdisk_path = STAGE / f'{name.lower()}-ramdisk'
        extract_payload(path, h['page_size'], h['kernel_size'], kernel_path)
        extract_payload(path, ramdisk_offset, h['ramdisk_size'], ramdisk_path)
        payloads[name] = {'kernel': kernel_path, 'ramdisk': ramdisk_path}
        identities[name] = {'path': str(path), 'size': actual_size, 'sha256': actual_sha,
                            'kernel_offset': h['page_size'], 'ramdisk_offset': ramdisk_offset,
                            'kernel_sha256': sha256_path(kernel_path), 'ramdisk_sha256': sha256_path(ramdisk_path)}
        headers[name], raws[name] = h, raw
        write_header_dump(name, raw, h)
        assert (kernel_path.stat().st_size, sha256_path(kernel_path)) == EXPECTED_KERNEL

    # Gzip/cpio audit for the proven positive control.
    m13b_ramdisk = payloads['M1.3B']['ramdisk'].read_bytes()
    decompressed = gzip.decompress(m13b_ramdisk)
    assert len(decompressed) > 110
    m13b_entries = parse_newc(decompressed)
    m13b_names = [e['name'] for e in m13b_entries]
    assert 'init' in m13b_names and 'TRAILER!!!' in m13b_names
    m13b_modules = [n for n in m13b_names if n.endswith('.ko')]
    (STAGE / 'm1.3b-cpio.list').write_text('\n'.join(m13b_names) + '\n')
    gzip_report = {'compressed_size': len(m13b_ramdisk), 'compressed_sha256': sha256_path(payloads['M1.3B']['ramdisk']),
                   'decompressed_size': len(decompressed), 'entries': len(m13b_names),
                   'init_present': True, 'module_count': len(m13b_modules), 'module_names': m13b_modules,
                   'gzip_test': 'PASS', 'cpio_format': 'newc'}

    # C3/C4 uncompressed control archive and rescue tail audit.
    controls = {}
    for name, archive_size, filler_size, rescue_offset in (
        ('C4', 65_297_920, 65_297_408, 65_298_190),
        ('C3', 132_406_784, 132_406_272, 132_407_054),
    ):
        ramdisk = payloads[name]['ramdisk']
        data = ramdisk.read_bytes()
        assert len(data) == headers[name]['ramdisk_size']
        entries = parse_newc(data, archive_size)
        assert [e['name'] for e in entries] == ['largecontrol.bin', 'TRAILER!!!']
        first, trailer = entries
        first_record = cpio_entry_record(first['fields'])
        trailer_record = cpio_entry_record(trailer['fields'])
        assert first_record['filesize'] == filler_size
        assert trailer_record['filesize'] == 0
        assert data[archive_size:rescue_offset] == bytes(rescue_offset - archive_size)
        rescue = data[rescue_offset:]
        assert (len(rescue), hashlib.sha256(rescue).hexdigest()) == EXPECTED_RESCUE
        gzip.decompress(rescue)
        assert data[first['content_offset']:first['content_offset'] + filler_size] == bytes(filler_size)
        controls[name] = {
            'ramdisk_sha256': identities[name]['ramdisk_sha256'], 'archive_size': archive_size,
            'archive_sha256': hashlib.sha256(data[:archive_size]).hexdigest(),
            'entries': [first_record, trailer_record], 'archive_end': archive_size,
            'outer_padding': rescue_offset - archive_size, 'rescue_offset': rescue_offset,
            'rescue_size': len(rescue), 'rescue_sha256': hashlib.sha256(rescue).hexdigest(),
            'gzip_integrity': 'PASS', 'filler_zero_check': 'PASS',
        }

    # Header fields and arithmetic layout.
    layout = {}
    for name, h in headers.items():
        kernel_padded = align(h['kernel_size'], h['page_size'])
        ramdisk_padded = align(h['ramdisk_size'], h['page_size'])
        eof = h['page_size'] + kernel_padded + ramdisk_padded
        assert eof == identities[name]['size']
        layout[name] = {
            'header_page': [0, h['page_size']], 'kernel': [h['page_size'], h['page_size'] + h['kernel_size']],
            'kernel_padding': [h['page_size'] + h['kernel_size'], h['page_size'] + kernel_padded],
            'ramdisk': [identities[name]['ramdisk_offset'], identities[name]['ramdisk_offset'] + h['ramdisk_size']],
            'ramdisk_padding': [identities[name]['ramdisk_offset'] + h['ramdisk_size'], eof],
            'eof': eof, 'kernel_padded': kernel_padded, 'ramdisk_padded': ramdisk_padded,
            'kernel_load_interval': [h['kernel_addr'], h['kernel_addr'] + h['kernel_size']],
            'ramdisk_load_interval': [h['ramdisk_addr'], h['ramdisk_addr'] + h['ramdisk_size']],
        }

    # Recompute Android v1 content checksum exactly as the frozen mkbootimg source does.
    checksum = {}
    for name in IMAGES:
        kernel = payloads[name]['kernel'].read_bytes()
        ramdisk = payloads[name]['ramdisk'].read_bytes()
        digest = sha1_payload([kernel, ramdisk, b'', b''])  # second and recovery_dtbo are absent, so each adds size 0.
        stored = bytes.fromhex(headers[name]['id_hex'])
        checksum[name] = {'stored_id_hex': stored.hex(), 'recomputed_sha1': digest.hex(),
                          'stored_digest_prefix': stored[:20].hex(), 'stored_zero_suffix': stored[20:].hex(),
                          'match': stored[:20] == digest and stored[20:] == bytes(12)}
        assert checksum[name]['match']

    # Header and binary differentials, compacted as byte ranges.
    header_diff = {}
    for other in ('C4', 'C3'):
        ranges = hex_ranges(bytes(x ^ y for x, y in zip(raws['M1.3B'][:1648], raws[other][:1648])))
        allowed = ((16, 20), (576, 608))
        within_allowed = all(any(lo <= start and end <= hi for lo, hi in allowed) for start, end in ranges)
        header_diff[f'M1.3B_vs_{other}'] = {
            'differing_ranges': ranges, 'allowed_variable_ranges': [[16, 20], [576, 608]],
            'classification': 'EXPECTED DIFFERENCE' if within_allowed else 'UNEXPECTED DIFFERENCE',
            'note': 'The ID range may split when an individual digest byte happens to match; all differing bytes remain inside the 20-byte digest field.'
        }
    binary_diff = {}
    for left, right in (('M1.3B', 'C4'), ('M1.3B', 'C3'), ('C4', 'C3')):
        common = min(IMAGES[left].stat().st_size, IMAGES[right].stat().st_size)
        ranges = ranges_for_diff(IMAGES[left], IMAGES[right], common)
        binary_diff[f'{left}_vs_{right}'] = {'common_bytes_compared': common, 'differing_range_count': len(ranges),
                                             'first_ranges': ranges[:12], 'last_ranges': ranges[-12:]}
    assert identities['M1.3B']['kernel_sha256'] == identities['C4']['kernel_sha256'] == identities['C3']['kernel_sha256'] == EXPECTED_KERNEL[1]

    mk_sha = sha256_path(MK / 'mkbootimg.py')
    source_commit = os.popen("git -C /home/project-user/mix2s-steamos-build/bootimg/m1.3a rev-parse HEAD 2>/dev/null").read().strip()
    if not source_commit:
        source_commit = 'd2bb0af5ba6d3198a3e99529c97eda1be0b5a093 (recorded in M1.3A/M1.3B build records; mkbootimg directory itself is not a Git checkout)'
    invocation = {
        'M1.3B': 'python3 .../mkbootimg.py --kernel .../Image.gz-dtb --ramdisk .../initramfs-m1.3b-debug.cpio.gz --header_version 1 --base 0 --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 --tags_offset 0x100 --pagesize 4096 --cmdline "' + CMDLINE + '"',
        'C4': 'python3 .../mkbootimg.py --kernel .../Image.gz-dtb --ramdisk .../ramdisk-m1.6d-c4-64m.bin --header_version 1 --base 0 --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 --tags_offset 0x100 --pagesize 4096 --cmdline "' + CMDLINE + '"',
        'C3': 'python3 .../mkbootimg.py --kernel .../Image.gz-dtb --ramdisk .../ramdisk-m1.6d-c3-128m.bin --header_version 1 --base 0 --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 --tags_offset 0x100 --pagesize 4096 --cmdline "' + CMDLINE + '"',
    }

    report = {
        'classification': 'M1.6D-E2 COMPLETE — C4 OFFLINE STRUCTURE VALID, ROOT CAUSE UNRESOLVED',
        'identities': identities, 'headers': headers, 'layout': layout,
        'gzip_m1_3b': gzip_report, 'controls': controls, 'checksum': checksum,
        'header_differential': header_diff, 'binary_differential': binary_diff,
        'kernel_expected': {'size': EXPECTED_KERNEL[0], 'sha256': EXPECTED_KERNEL[1]},
        'mkbootimg': {'path': str(MK / 'mkbootimg.py'), 'sha256': mk_sha, 'source_tree_commit': source_commit,
                      'expected_sha256': '37d84b3d162e0bc62e36c1f4e1c63c85ea0caa9f29be023eb2f8efe006ad948c',
                      'invocation_recovery': invocation},
        'observations': {'device_operations': 0, 'fastboot_boot': 0, 'flash': 0, 'erase': 0,
                         'format': 0, 'ufs_mount': 0, 'ufs_write': 0, 'new_boot_candidate_generated': 0},
    }
    (OUT / 'e2-report.json').write_text(json.dumps(report, indent=2) + '\n')
    (OUT / 'e2-hashes.txt').write_text('\n'.join(f'{n} {v["size"]} {v["sha256"]}' for n, v in identities.items()) + '\n')
    (OUT / 'e2-header-differential.json').write_text(json.dumps({'header': header_diff, 'binary': binary_diff}, indent=2) + '\n')
    print(json.dumps({'classification': report['classification'], 'identities': identities,
                      'header_differential': header_diff, 'checksum': checksum,
                      'controls': controls, 'layout': layout, 'mkbootimg': report['mkbootimg']}, indent=2))


if __name__ == '__main__':
    main()
