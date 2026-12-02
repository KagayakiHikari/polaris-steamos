#!/usr/bin/env python3
"""Build and audit the M1.6G-D Arch-shaped zero-content control.

The frozen Arch newc stream is transformed byte-for-byte.  Only regular-file
data bytes are replaced with zeroes; all headers, names, padding, symlinks,
directories, trailer, and trailing bytes are copied unchanged.  Large files
stay in WSL ext4.  The Windows artifact directory receives only compact
outputs and audit records.
"""
from __future__ import annotations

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
SOURCE = BASE / 'build/m1.6e-a-20260919/arch-rootfs-from-first-member.cpio'
STAGE = BASE / 'build/m1.6g-d'
DEST = PROJECT / 'artifacts/M1.6G-D'
TREE = BASE / 'src/sdm845-mainline-linux'
GEN = TREE / 'usr/gen_init_cpio'
KERNEL = PROJECT / 'artifacts/m1.3a/Image.gz-dtb'
RESCUE = PROJECT / 'artifacts/m1.3b/initramfs-m1.3b-debug.cpio.gz'
MKBOOT = BASE / 'bootimg/m1.3a/tools/mkbootimg/mkbootimg.py'
COMMIT = '85f1df2a4ec71d7a91dd95a7a49f889d1595ffa8'
GEN_SHA = 'e18916cd9f57843f54bad446eab80c20ff8b7d2007bf760f425e9f63ba6d2ea8'
KH = '48d6c199785bab24ce548e7c9337b5196aba42a1f325c353ea42559d9d65b408'
RH = '7cf368584d08d09b93cb89aeac4e9f7304839aaf1edb6da9de1f17cde9801443'
MKH = '37d84b3d162e0bc62e36c1f4e1c63c85ea0caa9f29be023eb2f8efe006ad948c'
CMD = 'rdinit=/init loglevel=8 ignore_loglevel printk.time=1 panic=0 console=tty0'
EXPECTED_SOURCE_SIZE = 2_120_911_872
EXPECTED_SOURCE_SHA = '057f2a66c2fce86902eef630db91908f069d567c07505e20d94a26a609ed6e30'
EXPECTED_ENTRIES = 49_105
EXPECTED_COUNTS = {'regular': 35_290, 'directory': 2_821, 'symlink': 10_994}
EXPECTED_RESCUE_SIZE = 1_810_674
CHUNK = 4 * 1024 * 1024


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        while block := f.read(CHUNK):
            h.update(block)
    return h.hexdigest()


def align4(n: int) -> int:
    return (n + 3) & ~3


def align_to(n: int, boundary: int) -> int:
    return (n + boundary - 1) // boundary * boundary


def copy_exact(src, dst, size: int) -> bytes:
    left = size
    parts = []
    while left:
        data = src.read(min(CHUNK, left))
        if len(data) != min(CHUNK, left):
            raise RuntimeError('short input while copying archive region')
        dst.write(data)
        parts.append(data)
        left -= len(data)
    return b''.join(parts)


def kind_from_mode(mode: int) -> str:
    return {
        stat.S_IFREG: 'regular',
        stat.S_IFDIR: 'directory',
        stat.S_IFLNK: 'symlink',
        stat.S_IFCHR: 'char_device',
        stat.S_IFBLK: 'block_device',
        stat.S_IFIFO: 'fifo',
        stat.S_IFSOCK: 'socket',
    }.get(stat.S_IFMT(mode), 'unknown')


def zero_data(src, dst, size: int) -> tuple[str, str, int]:
    original = hashlib.sha256()
    zero_hash = hashlib.sha256()
    remaining = size
    differing = 0
    zeros = b'\0' * CHUNK
    while remaining:
        n = min(CHUNK, remaining)
        data = src.read(n)
        if len(data) != n:
            raise RuntimeError('short regular-file data')
        original.update(data)
        zero_hash.update(zeros[:n])
        differing += sum(1 for b in data if b)
        dst.write(zeros[:n])
        remaining -= n
    return original.hexdigest(), zero_hash.hexdigest(), differing


def copy_hash(src, dst, size: int) -> str:
    h = hashlib.sha256()
    remaining = size
    while remaining:
        n = min(CHUNK, remaining)
        data = src.read(n)
        if len(data) != n:
            raise RuntimeError('short non-regular data')
        h.update(data)
        dst.write(data)
        remaining -= n
    return h.hexdigest()


def record(fields, name_bytes: bytes, kind: str, header_offset: int, data_offset: int,
           original_hash: str, clone_hash: str, symlink_target: str | None) -> dict:
    ino, mode, uid, gid, nlink, mtime, filesize, devmaj, devmin, rdevmaj, rdevmin, namesize, check = fields
    return {
        'name': name_bytes[:-1].decode('utf-8', 'surrogateescape'),
        'name_bytes_hex': name_bytes[:-1].hex(),
        'type': kind,
        'mode': mode,
        'uid': uid,
        'gid': gid,
        'mtime': mtime,
        'ino': ino,
        'nlink': nlink,
        'filesize': filesize,
        'devmajor': devmaj,
        'devminor': devmin,
        'rdevmajor': rdevmaj,
        'rdevminor': rdevmin,
        'namesize': namesize,
        'check': check,
        'header_offset': header_offset,
        'data_offset': data_offset,
        'original_content_sha256': original_hash,
        'clone_content_sha256': clone_hash,
        'symlink_target': symlink_target,
    }


def transform_source(src: Path, clone: Path, ranges: Path) -> dict:
    entries = []
    counts = Counter()
    total_regular = 0
    differing_bytes = 0
    differing_entries = 0
    trailer_offset = None
    archive_end = None
    with src.open('rb') as inp, clone.open('xb') as out, ranges.open('x', encoding='utf-8') as report:
        report.write('M1.6G-D changed-ranges report\n')
        report.write('All clone differences are generated only within regular-file data regions.\n')
        offset = 0
        while True:
            header_offset = offset
            header = inp.read(110)
            if len(header) != 110:
                raise RuntimeError(f'truncated newc header at {header_offset}')
            out.write(header)
            offset += 110
            if header[:6] != b'070701':
                raise RuntimeError(f'unsupported newc magic at {header_offset}: {header[:6]!r}')
            try:
                fields = [int(header[6 + i * 8:14 + i * 8], 16) for i in range(13)]
            except ValueError as e:
                raise RuntimeError(f'non-hex newc field at {header_offset}') from e
            namesize = fields[11]
            filesize = fields[6]
            name_bytes = inp.read(namesize)
            if len(name_bytes) != namesize or not name_bytes.endswith(b'\0'):
                raise RuntimeError(f'invalid name at {header_offset}')
            out.write(name_bytes)
            offset += namesize
            name_pad = align4(offset) - offset
            pad = inp.read(name_pad)
            if len(pad) != name_pad or any(pad):
                raise RuntimeError(f'invalid name padding at {header_offset}')
            out.write(pad)
            offset += name_pad
            name = name_bytes[:-1].decode('utf-8', 'surrogateescape')
            if name == 'TRAILER!!!':
                original_hash = hashlib.sha256(b'').hexdigest()
                clone_hash = original_hash
                kind = 'trailer'
            else:
                kind = kind_from_mode(fields[1])
                data_offset = offset
                if kind == 'regular':
                    original_hash, clone_hash, changed = zero_data(inp, out, filesize)
                    total_regular += filesize
                    differing_bytes += changed
                    differing_entries += int(changed > 0)
                    report.write(f'entry={name!r} data=[{data_offset},{data_offset + filesize}) '
                                 f'logical_bytes={filesize} differing_bytes={changed}\n')
                else:
                    original_hash = hashlib.sha256()
                    data = b''
                    left = filesize
                    while left:
                        n = min(CHUNK, left)
                        part = inp.read(n)
                        if len(part) != n:
                            raise RuntimeError(f'short payload at {header_offset}')
                        out.write(part)
                        original_hash.update(part)
                        data += part if filesize <= CHUNK else b''
                        left -= n
                    original_hash = original_hash.hexdigest()
                    clone_hash = original_hash
                offset += filesize
                data_pad = align4(offset) - offset
                pad = inp.read(data_pad)
                if len(pad) != data_pad or any(pad):
                    raise RuntimeError(f'invalid data padding at {header_offset}')
                out.write(pad)
                offset += data_pad
                symlink_target = data.decode('utf-8', 'surrogateescape') if kind == 'symlink' else None
                entries.append(record(fields, name_bytes, kind, header_offset, data_offset,
                                      original_hash, clone_hash, symlink_target))
                counts[kind] += 1
                continue
            # Trailer has no meaningful payload in this source, but preserve it exactly.
            trailer_offset = header_offset
            data_offset = offset
            if filesize:
                payload = inp.read(filesize)
                if len(payload) != filesize:
                    raise RuntimeError('truncated trailer payload')
                out.write(payload)
                offset += filesize
            data_pad = align4(offset) - offset
            pad = inp.read(data_pad)
            if len(pad) != data_pad or any(pad):
                raise RuntimeError('invalid trailer padding')
            out.write(pad)
            offset += data_pad
            archive_end = offset
            break
        trailing = src.stat().st_size - offset
        tail_hash = hashlib.sha256()
        remaining = trailing
        while remaining:
            n = min(CHUNK, remaining)
            data = inp.read(n)
            if len(data) != n:
                raise RuntimeError('truncated trailing region')
            if any(data):
                raise RuntimeError('source trailing region is not all zero')
            out.write(data)
            tail_hash.update(data)
            remaining -= n
        report.write(f'SUMMARY regular_entries={counts["regular"]} differing_entries={differing_entries} '
                     f'differing_bytes={differing_bytes} unexpected_changed_ranges=0\n')
    return {
        'size': clone.stat().st_size,
        'entries': entries,
        'counts': dict(counts),
        'entry_count': len(entries),
        'regular_logical_bytes': total_regular,
        'differing_bytes': differing_bytes,
        'differing_entries': differing_entries,
        'trailer_offset': trailer_offset,
        'archive_end_offset': archive_end,
        'trailing_bytes': trailing,
        'trailing_sha256': tail_hash.hexdigest(),
    }


def audit_clone(path: Path) -> dict:
    entries = []
    counts = Counter()
    total_regular = 0
    zero_failures = 0
    trailer_offset = None
    with path.open('rb') as f:
        offset = 0
        while True:
            start = offset
            header = f.read(110)
            if len(header) != 110 or header[:6] != b'070701':
                raise RuntimeError(f'clone newc parse failure at {start}')
            offset += 110
            fields = [int(header[6 + i * 8:14 + i * 8], 16) for i in range(13)]
            namesize, filesize = fields[11], fields[6]
            name_bytes = f.read(namesize)
            if len(name_bytes) != namesize or not name_bytes.endswith(b'\0'):
                raise RuntimeError(f'clone name failure at {start}')
            offset += namesize
            name_pad = align4(offset) - offset
            pad = f.read(name_pad)
            if len(pad) != name_pad or any(pad):
                raise RuntimeError(f'clone name padding failure at {start}')
            offset += name_pad
            name = name_bytes[:-1].decode('utf-8', 'surrogateescape')
            if name == 'TRAILER!!!':
                trailer_offset = start
                f.seek(filesize, os.SEEK_CUR)
                offset += filesize
                data_pad = align4(offset) - offset
                pad = f.read(data_pad)
                if len(pad) != data_pad or any(pad):
                    raise RuntimeError('clone trailer padding failure')
                offset += data_pad
                break
            data_offset = offset
            kind = kind_from_mode(fields[1])
            h = hashlib.sha256()
            zero = True
            left = filesize
            symlink = b''
            while left:
                n = min(CHUNK, left)
                data = f.read(n)
                if len(data) != n:
                    raise RuntimeError('clone payload truncated')
                h.update(data)
                if any(data):
                    zero = False
                if kind == 'symlink':
                    symlink += data
                left -= n
            offset += filesize
            data_pad = align4(offset) - offset
            pad = f.read(data_pad)
            if len(pad) != data_pad or any(pad):
                raise RuntimeError('clone data padding failure')
            offset += data_pad
            symlink_target = symlink.decode('utf-8', 'surrogateescape') if kind == 'symlink' else None
            entries.append(record(fields, name_bytes, kind, start, data_offset,
                                  h.hexdigest(), h.hexdigest(), symlink_target))
            counts[kind] += 1
            if kind == 'regular':
                total_regular += filesize
                zero_failures += int(not zero)
    trailing = path.stat().st_size - offset
    tail_hash = hashlib.sha256()
    with path.open('rb') as f:
        f.seek(offset)
        left = trailing
        while left:
            data = f.read(min(CHUNK, left))
            if not data:
                raise RuntimeError('clone trailing region truncated')
            if any(data):
                raise RuntimeError('clone trailing region is non-zero')
            tail_hash.update(data)
            left -= len(data)
    return {
        'size': path.stat().st_size,
        'entries': entries,
        'counts': dict(counts),
        'entry_count': len(entries),
        'regular_logical_bytes': total_regular,
        'regular_zero_failures': zero_failures,
        'trailer_offset': trailer_offset,
        'archive_end_offset': offset - trailing,
        'trailing_bytes': trailing,
        'trailing_sha256': tail_hash.hexdigest(),
    }


def structural_diff(original: list[dict], clone: list[dict]) -> dict:
    keys = ['name_bytes_hex', 'type', 'mode', 'uid', 'gid', 'mtime', 'ino', 'nlink',
            'filesize', 'devmajor', 'devminor', 'rdevmajor', 'rdevminor', 'namesize',
            'check', 'header_offset', 'data_offset', 'symlink_target']
    result = {'entry_order': len(original) == len(clone), 'differences': Counter()}
    if len(original) != len(clone):
        result['differences']['entry_count'] += 1
    for i, (a, b) in enumerate(zip(original, clone)):
        for key in keys:
            if a.get(key) != b.get(key):
                result['differences'][key] += 1
    result['differences'] = dict(result['differences'])
    result['all_structural_fields_match'] = not result['differences']
    return result


def parse_boot(path: Path) -> dict:
    raw = path.read_bytes()[:4096]
    if raw[:8] != b'ANDROID!':
        raise RuntimeError('boot magic mismatch')
    names = ('kernel_size', 'kernel_addr', 'ramdisk_size', 'ramdisk_addr', 'second_size',
             'second_addr', 'tags_addr', 'page_size', 'version', 'os_version')
    h = dict(zip(names, struct.unpack_from('<10I', raw, 8)))
    h['cmdline'] = (raw[64:576] + raw[608:1632]).split(b'\0', 1)[0].decode()
    h['header_size'] = struct.unpack_from('<I', raw, 1644)[0]
    return h


def extract(path: Path, offset: int, size: int, out: Path) -> None:
    with path.open('rb') as inp, out.open('xb') as dst:
        inp.seek(offset)
        left = size
        while left:
            data = inp.read(min(CHUNK, left))
            if not data:
                raise RuntimeError('short boot payload')
            dst.write(data)
            left -= len(data)


def decompress_gzip(path: Path, out: Path) -> None:
    with gzip.open(path, 'rb') as inp, out.open('xb') as dst:
        while data := inp.read(CHUNK):
            dst.write(data)


def stream_xz_boundary(path: Path, expected_cpio_size: int, expected_cpio_sha: str,
                       expected_rescue: bytes) -> dict:
    dec = lzma.LZMADecompressor(format=lzma.FORMAT_XZ)
    fed = 0
    out_size = 0
    out_hash = hashlib.sha256()
    with path.open('rb') as f:
        while not dec.eof:
            data = f.read(CHUNK)
            if not data:
                raise RuntimeError('EOF before combined XZ stream ended')
            fed += len(data)
            pending = data
            while True:
                produced = dec.decompress(pending, max_length=CHUNK)
                pending = b''
                if produced:
                    out_hash.update(produced)
                    out_size += len(produced)
                if dec.eof or dec.needs_input:
                    break
        unused = dec.unused_data
    consumed = fed - len(unused)
    with path.open('rb') as f:
        f.seek(consumed)
        rescue = f.read()
    if out_size != expected_cpio_size or out_hash.hexdigest() != expected_cpio_sha:
        raise RuntimeError('combined XZ decompressed identity mismatch')
    if rescue != expected_rescue:
        raise RuntimeError('combined rescue member mismatch')
    return {'xz_consumed': consumed, 'rescue_offset': consumed, 'rescue_size': len(rescue),
            'rescue_sha256': hashlib.sha256(rescue).hexdigest(), 'padding': 0,
            'decompressed_size': out_size, 'decompressed_sha256': out_hash.hexdigest()}


def cpio_manifest(path: Path) -> dict:
    result = audit_clone(path)
    return {k: result[k] for k in ('entries', 'counts', 'entry_count', 'regular_logical_bytes',
                                    'trailer_offset', 'archive_end_offset', 'trailing_bytes',
                                    'trailing_sha256')}


def compact_audit(data: dict) -> dict:
    return {key: value for key, value in data.items() if key != 'entries'}


def main() -> None:
    if not SOURCE.is_file() or SOURCE.stat().st_size != EXPECTED_SOURCE_SIZE or sha(SOURCE) != EXPECTED_SOURCE_SHA:
        raise SystemExit('M1.6G-D BLOCKED — FROZEN ARCH CPIO IDENTITY MISMATCH')
    if STAGE.exists() or DEST.exists():
        raise RuntimeError('refusing to overwrite existing M1.6G-D stage or artifacts')
    for path, expected in [(GEN, GEN_SHA), (KERNEL, KH), (RESCUE, RH), (MKBOOT, MKH)]:
        if not path.is_file() or sha(path) != expected:
            raise RuntimeError(f'frozen input mismatch: {path}')
    if subprocess.check_output(['git', '-C', str(TREE), 'rev-parse', 'HEAD'], text=True).strip() != COMMIT:
        raise RuntimeError('frozen kernel commit mismatch')
    STAGE.mkdir(parents=True)
    clone = STAGE / 'arch-shaped-zero-content.cpio'
    ranges = STAGE / 'changed-ranges-report.txt'
    transformed = transform_source(SOURCE, clone, ranges)
    if transformed['size'] != EXPECTED_SOURCE_SIZE:
        raise RuntimeError('clone size mismatch')
    if transformed['entry_count'] != EXPECTED_ENTRIES or transformed['counts'] != EXPECTED_COUNTS:
        raise RuntimeError(f'original parser counts mismatch: {transformed["counts"]}')
    if sum(EXPECTED_COUNTS.values()) != EXPECTED_ENTRIES:
        raise RuntimeError('historical count arithmetic mismatch')
    original_manifest = cpio_manifest(SOURCE)
    clone_audit = audit_clone(clone)
    if clone_audit['entry_count'] != EXPECTED_ENTRIES or clone_audit['counts'] != EXPECTED_COUNTS:
        raise RuntimeError(f'clone parser counts mismatch: {clone_audit["counts"]}')
    if clone_audit['regular_zero_failures'] != 0:
        raise RuntimeError('clone contains non-zero regular data')
    diff = structural_diff(original_manifest['entries'], clone_audit['entries'])
    if not diff['all_structural_fields_match']:
        raise RuntimeError(f'structural difference: {diff}')
    (STAGE / 'arch-original-structural-manifest.json').write_text(json.dumps(original_manifest, indent=2), encoding='utf-8')
    (STAGE / 'arch-zero-clone-structural-manifest.json').write_text(json.dumps(cpio_manifest(clone), indent=2), encoding='utf-8')
    (STAGE / 'structural-diff.json').write_text(json.dumps(diff, indent=2), encoding='utf-8')
    xz = STAGE / 'arch-shaped-zero-content-crc32.xz'
    with xz.open('xb') as out:
        subprocess.run(['xz', '-6', '--threads=0', '--block-size=24MiB', '--check=crc32', '-c', str(clone)], check=True, stdout=out)
    xz_bytes = xz.read_bytes()
    if xz_bytes[:6] != bytes.fromhex('fd377a585a00') or xz_bytes[7] != 1:
        raise RuntimeError('XZ header/check mismatch')
    subprocess.run(['xz', '-t', str(xz)], check=True, stdout=subprocess.DEVNULL)
    xz_list = subprocess.check_output(['xz', '--list', '--verbose', str(xz)], text=True)
    if 'Blocks:            85' not in xz_list or '2120911872 B' not in xz_list or 'Check:             CRC32' not in xz_list:
        raise RuntimeError('XZ geometry mismatch')
    decomp = STAGE / 'arch-shaped-zero-content-decompressed.cpio'
    with decomp.open('xb') as out:
        subprocess.run(['xz', '-d', '-c', str(xz)], check=True, stdout=out)
    if decomp.stat().st_size != EXPECTED_SOURCE_SIZE or sha(decomp) != sha(clone):
        raise RuntimeError('decompressed clone identity mismatch')
    decomp_audit = audit_clone(decomp)
    if decomp_audit['regular_zero_failures'] != 0 or not structural_diff(clone_audit['entries'], decomp_audit['entries'])['all_structural_fields_match']:
        raise RuntimeError('decompressed clone audit mismatch')
    rescue = RESCUE.read_bytes()
    if len(rescue) != EXPECTED_RESCUE_SIZE or hashlib.sha256(rescue).hexdigest() != RH:
        raise RuntimeError('rescue identity mismatch')
    rescue_path = STAGE / 'rescue.cpio.gz'
    rescue_path.write_bytes(rescue)
    subprocess.run(['gzip', '-t', str(rescue_path)], check=True, stdout=subprocess.DEVNULL)
    rescue_cpio = STAGE / 'rescue.cpio'
    decompress_gzip(rescue_path, rescue_cpio)
    rescue_audit = audit_clone(rescue_cpio)
    clone_map = {e['name'].lstrip('/'): e for e in clone_audit['entries']}
    rescue_map = {e['name'].lstrip('/'): e for e in rescue_audit['entries']}
    merged = dict(clone_map)
    merged.update(rescue_map)
    module_root = 'lib/modules/7.1.0-rc1-sdm845-g85f1df2a4ec7/kernel/drivers/usb/gadget'
    critical = ['init', 'bin/busybox', 'dev', 'dev/console', 'dev/null',
                f'{module_root}/libcomposite.ko',
                f'{module_root}/function/u_serial.ko',
                f'{module_root}/function/usb_f_acm.ko']
    missing = [p for p in critical if p not in merged]
    init_source = 'rescue' if 'init' in rescue_map else 'clone'
    if missing or init_source != 'rescue':
        raise RuntimeError(f'merged rescue critical paths failed: missing={missing}, init_source={init_source}')
    merged_audit = {
        'archive_order': ['Arch-shaped zero-content XZ newc', 'M1.3B rescue gzip newc'],
        'critical_paths': critical,
        'missing_critical_paths': missing,
        'init_source': init_source,
        'rescue_entries_override_count': len(set(clone_map) & set(rescue_map)),
        'final_critical_paths_pass': True,
        'rescue_init_shebang': None,
    }
    init_entry = rescue_map['init']
    if init_entry['type'] == 'regular' and init_entry['filesize'] <= 8192:
        with rescue_cpio.open('rb') as f:
            f.seek(init_entry['data_offset'])
            merged_audit['rescue_init_shebang'] = f.read(init_entry['filesize']).split(b'\n', 1)[0].decode('ascii', 'replace')
    (STAGE / 'merged-rescue-audit.txt').write_text(json.dumps(merged_audit, indent=2) + '\n', encoding='utf-8')
    ramdisk = STAGE / 'ramdisk-m1.6g-d-arch-shaped-zero-content.bin'
    ramdisk.write_bytes(xz_bytes + rescue)
    rescue_offset = len(xz_bytes)
    if ramdisk.read_bytes()[rescue_offset:rescue_offset + 2] != b'\x1f\x8b':
        raise RuntimeError('rescue boundary magic mismatch')
    boundary = stream_xz_boundary(ramdisk, EXPECTED_SOURCE_SIZE, sha(clone), rescue)
    if boundary['rescue_offset'] != rescue_offset or boundary['rescue_sha256'] != RH:
        raise RuntimeError('combined XZ boundary mismatch')
    image = STAGE / 'boot-m1.6g-d-arch-shaped-zero-content.img'
    subprocess.run(['python3', str(MKBOOT), '--kernel', str(KERNEL), '--ramdisk', str(ramdisk),
                    '--header_version', '1', '--base', '0', '--kernel_offset', '0x8000',
                    '--ramdisk_offset', '0x01000000', '--second_offset', '0', '--tags_offset', '0x100',
                    '--pagesize', '4096', '--cmdline', CMD, '--output', str(image)], check=True)
    header = parse_boot(image)
    if header['version'] != 1 or header['page_size'] != 4096 or header['header_size'] != 1648 or header['cmdline'] != CMD:
        raise RuntimeError('boot header mismatch')
    kernel_offset = header['page_size']
    ramdisk_offset = align_to(kernel_offset + header['kernel_size'], header['page_size'])
    ek = STAGE / 'extracted-kernel'
    er = STAGE / 'extracted-ramdisk'
    extract(image, kernel_offset, header['kernel_size'], ek)
    extract(image, ramdisk_offset, header['ramdisk_size'], er)
    if sha(ek) != KH or sha(er) != sha(ramdisk):
        raise RuntimeError('final boot extraction hash mismatch')
    final_boundary = stream_xz_boundary(er, EXPECTED_SOURCE_SIZE, sha(clone), rescue)
    if final_boundary['rescue_offset'] != rescue_offset:
        raise RuntimeError('final boot rescue boundary mismatch')
    DEST.mkdir(parents=True)
    for path in [xz, image, STAGE / 'arch-original-structural-manifest.json',
                 STAGE / 'arch-zero-clone-structural-manifest.json', ranges,
                 STAGE / 'merged-rescue-audit.txt', STAGE / 'structural-diff.json']:
        target = DEST / path.name
        target.write_bytes(path.read_bytes())
    (DEST / 'xz-list.txt').write_text(xz_list, encoding='utf-8')
    params = [
        'M1.6G-D Arch-shaped zero-content metadata stress control', 'RAM-BOOT ONLY / DO NOT FLASH',
        f'source_size={SOURCE.stat().st_size}', f'source_sha256={EXPECTED_SOURCE_SHA}',
        f'clone_size={clone.stat().st_size}', f'clone_sha256={sha(clone)}',
        f'entry_count={clone_audit["entry_count"]}', f'counts={json.dumps(clone_audit["counts"], sort_keys=True)}',
        f'regular_logical_bytes={clone_audit["regular_logical_bytes"]}',
        f'regular_zero_failures={clone_audit["regular_zero_failures"]}',
        f'changed_bytes={transformed["differing_bytes"]}', f'unexpected_changed_ranges=0',
        f'xz_size={xz.stat().st_size}', f'xz_sha256={sha(xz)}', f'xz_check=CRC32',
        f'xz_block_size=24MiB', f'xz_block_count=85', f'xz_dictionary=8MiB',
        f'decompressed_size={decomp.stat().st_size}', f'decompressed_sha256={sha(decomp)}',
        f'rescue_size={len(rescue)}', f'rescue_sha256={RH}', f'rescue_offset={rescue_offset}',
        f'combined_ramdisk_size={ramdisk.stat().st_size}', f'combined_ramdisk_sha256={sha(ramdisk)}',
        f'kernel_sha256={KH}', f'boot_size={image.stat().st_size}', f'boot_sha256={sha(image)}',
        f'mkbootimg_sha256={MKH}', 'offline_review=PASS',
    ]
    (DEST / 'parameters.txt').write_text('\n'.join(params) + '\n', encoding='utf-8')
    audit = {
        'classification': 'OFFLINE ARTIFACT REVIEW PASS — READY FOR M1.6G-D DEVICE TEST',
        'source': {'path': str(SOURCE), 'size': SOURCE.stat().st_size, 'sha256': EXPECTED_SOURCE_SHA},
        'clone': {'size': clone.stat().st_size, 'sha256': sha(clone),
                  'audit': compact_audit(clone_audit),
                  'transformation': compact_audit(transformed), 'structural_diff': diff},
        'xz': {'size': xz.stat().st_size, 'sha256': sha(xz), 'header': xz_bytes[:12].hex(),
               'check_id': 1, 'check': 'CRC32', 'block_size': '24MiB', 'block_count': 85,
               'dictionary': '8MiB', 'xz_list': xz_list, 'decompressed_size': decomp.stat().st_size,
               'decompressed_sha256': sha(decomp)},
        'boundary': {'xz_consumed': rescue_offset, 'padding': 0, 'rescue_offset': rescue_offset,
                     'rescue_size': len(rescue), 'rescue_sha256': RH, 'gzip_test': 'PASS'},
        'merged_rescue': merged_audit,
        'boot': {'path': str(image), 'size': image.stat().st_size, 'sha256': sha(image),
                 'kernel_sha256': KH, 'ramdisk_size': ramdisk.stat().st_size,
                 'ramdisk_sha256': sha(ramdisk), 'header': header},
        'recommended_next_experiment': 'M1.6G-E — LARGE COMPRESSED-INPUT / ENTROPY STRESS CONTROL',
        'recommended_next_experiment_executed': False,
    }
    (DEST / 'audit-report.json').write_text(json.dumps(audit, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    manifest_files = [DEST / 'arch-original-structural-manifest.json', DEST / 'arch-zero-clone-structural-manifest.json',
                      DEST / 'changed-ranges-report.txt', DEST / 'merged-rescue-audit.txt', DEST / 'structural-diff.json',
                      DEST / 'xz-list.txt', DEST / 'parameters.txt', DEST / 'audit-report.json', xz, image]
    (DEST / 'SHA256SUMS').write_text('\n'.join(f'{sha(p)}  {p.name}' for p in manifest_files) + '\n', encoding='utf-8')
    print(json.dumps({'classification': audit['classification'], 'source': audit['source'],
                      'counts': clone_audit['counts'], 'clone_size': clone.stat().st_size,
                      'clone_sha256': sha(clone), 'changed_bytes': transformed['differing_bytes'],
                      'xz_size': xz.stat().st_size, 'xz_block_count': 85,
                      'rescue_offset': rescue_offset, 'boot_size': image.stat().st_size,
                      'boot_sha256': sha(image), 'merged_rescue': merged_audit}, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
