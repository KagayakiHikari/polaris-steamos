#!/usr/bin/env python3
"""Build and offline-audit M1.6F-E: /proc + /sys parity control."""
from __future__ import annotations

import gzip
import hashlib
import json
import lzma
import shutil
import stat
import struct
import subprocess
from pathlib import Path

PROJECT = Path('/mnt/c/polaris-project')
BASE = Path('/home/project-user/mix2s-steamos-build')
STAGE = BASE / 'build/m1.6f-e'
DEST = PROJECT / 'artifacts/M1.6F-E'
SOURCE = BASE / 'src/sdm845-mainline-linux'
GEN = SOURCE / 'usr/gen_init_cpio'
ARCH_CPIO = BASE / 'build/m1.6e-a-20260919/arch-rootfs-from-first-member.cpio'
FA_CPIO = BASE / 'build/m1.6f-a/tiny-e5-newc.cpio'
FIRST_XZ = PROJECT / 'artifacts/M1.6F-A/tiny-e5-newc-crc32.xz'
OVERLAY = PROJECT / 'artifacts/M1.6F-C/m1.6b-debug-overlay.cpio.gz'
KERNEL = PROJECT / 'artifacts/m1.3a/Image.gz-dtb'
MKBOOT = BASE / 'bootimg/m1.3a/tools/mkbootimg/mkbootimg.py'
KERNEL_COMMIT = '85f1df2a4ec71d7a91dd95a7a49f889d1595ffa8'
KERNEL_SHA = '48d6c199785bab24ce548e7c9337b5196aba42a1f325c353ea42559d9d65b408'
MKBOOT_SHA = '37d84b3d162e0bc62e36c1f4e1c63c85ea0caa9f29be023eb2f8efe006ad948c'
FA_CPIO_SHA = '19b1a5196236e112228b1986ff6f21f0d07f7b4aca9ba7ec30c0efca8301012f'
FA_XZ_SHA = 'f7456248cacd4f97cd08526fce5934ef3015d60010808521a965abf9616330ac'
OVERLAY_SHA = 'c9b9faccce43461165a9609076275d922d0f1f38270f00ef8ceeef2cbf9b012b'
CMDLINE = 'rdinit=/init loglevel=8 ignore_loglevel printk.time=1 panic=0 console=tty0'


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        while block := f.read(4 * 1024 * 1024):
            h.update(block)
    return h.hexdigest()


def sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def align(n: int, a: int = 4) -> int:
    return (n + a - 1) // a * a


def run_capture(args: list[str]) -> str:
    return subprocess.run(args, check=True, text=True, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT).stdout


def parse_cpio_bytes(data: bytes) -> tuple[list[dict], int]:
    entries = []
    pos = 0
    while True:
        assert data[pos:pos + 6] in (b'070701', b'070702'), pos
        fields = [int(data[pos + 6 + i * 8:pos + 14 + i * 8], 16) for i in range(13)]
        ino, mode, uid, gid, nlink, mtime, size = fields[:7]
        namesize = fields[11]
        name_start = pos + 110
        name_end = name_start + namesize
        assert data[name_end - 1:name_end] == b'\0'
        name = data[name_start:name_end - 1].decode()
        data_start = align(name_end)
        data_end = data_start + size
        assert data_end <= len(data)
        entries.append({
            'name': name, 'mode': mode, 'uid': uid, 'gid': gid,
            'nlink': nlink, 'mtime': mtime, 'size': size,
            'type': stat.S_IFMT(mode), 'data_start': data_start,
            'data_end': data_end, 'data': data[data_start:data_end],
        })
        pos = align(data_end)
        if name == 'TRAILER!!!':
            assert all(b == 0 for b in data[pos:])
            return entries, pos


def find_archive_metadata(path: Path, wanted: set[str]) -> dict[str, dict]:
    found = {}
    with path.open('rb') as f:
        while True:
            header = f.read(110)
            assert len(header) == 110
            assert header[:6] in (b'070701', b'070702')
            fields = [int(header[6 + i * 8:14 + i * 8], 16) for i in range(13)]
            mode, uid, gid, nlink, mtime, size, namesize = (
                fields[1], fields[2], fields[3], fields[4], fields[5], fields[6], fields[11]
            )
            name = f.read(namesize)[:-1].decode()
            f.seek(align(110 + namesize) - (110 + namesize), 1)
            data_offset = f.tell()
            if name in wanted:
                found[name] = {
                    'name': name, 'mode': mode, 'uid': uid, 'gid': gid,
                    'nlink': nlink, 'mtime': mtime, 'size': size,
                    'type': stat.S_IFMT(mode), 'data_offset': data_offset,
                }
            f.seek(align(data_offset + size), 0)
            if name == 'TRAILER!!!':
                break
    return found


def parse_boot(path: Path) -> dict:
    raw = path.read_bytes()[:4096]
    assert raw[:8] == b'ANDROID!'
    names = ('kernel_size', 'kernel_addr', 'ramdisk_size', 'ramdisk_addr',
             'second_size', 'second_addr', 'tags_addr', 'page_size', 'version', 'os_version')
    h = dict(zip(names, struct.unpack_from('<10I', raw, 8)))
    h['cmdline'] = (raw[64:576].split(b'\0', 1)[0] +
                    raw[608:1632].split(b'\0', 1)[0]).decode()
    h['header_size'] = struct.unpack_from('<I', raw, 1644)[0]
    return h


def extract(path: Path, offset: int, size: int, out: Path) -> None:
    with path.open('rb') as src, out.open('wb') as dst:
        src.seek(offset)
        remaining = size
        while remaining:
            block = src.read(min(4 * 1024 * 1024, remaining))
            assert block
            dst.write(block)
            remaining -= len(block)


def stream_xz_consumed(blob: bytes) -> tuple[int, bytes]:
    dec = lzma.LZMADecompressor(format=lzma.FORMAT_XZ)
    output = bytearray()
    pos = 0
    while pos < len(blob) and not dec.eof:
        end = min(pos + 4096, len(blob))
        output.extend(dec.decompress(blob[pos:end]))
        if dec.eof:
            return end - len(dec.unused_data), bytes(output)
        pos = end
    raise AssertionError('XZ stream did not reach EOF')


assert not STAGE.exists(), f'Refusing to overwrite staging: {STAGE}'
assert not DEST.exists(), f'Refusing to overwrite artifacts: {DEST}'
for path in (GEN, ARCH_CPIO, FA_CPIO, FIRST_XZ, OVERLAY, KERNEL, MKBOOT):
    assert path.is_file(), path
assert sha(FIRST_XZ) == FA_XZ_SHA
assert sha(OVERLAY) == OVERLAY_SHA and OVERLAY.stat().st_size == 1809365
assert sha(KERNEL) == KERNEL_SHA and KERNEL.stat().st_size == 12098320
assert sha(MKBOOT) == MKBOOT_SHA
assert subprocess.check_output(['git', '-c', f'safe.directory={SOURCE}', '-C', str(SOURCE),
                                'rev-parse', 'HEAD'], text=True).strip() == KERNEL_COMMIT

STAGE.mkdir(parents=True)
arch_meta = find_archive_metadata(ARCH_CPIO, {'proc', 'sys'})
assert set(arch_meta) == {'proc', 'sys'}, arch_meta.keys()
for name in ('proc', 'sys'):
    assert arch_meta[name]['type'] == stat.S_IFDIR
    assert arch_meta[name]['uid'] == 0 and arch_meta[name]['gid'] == 0
    assert arch_meta[name]['size'] == 0
assert arch_meta['proc']['mtime'] == arch_meta['sys']['mtime']
ARCH_TIMESTAMP = arch_meta['proc']['mtime']
assert (arch_meta['proc']['mode'] & 0o7777) == 0o555
assert (arch_meta['sys']['mode'] & 0o7777) == 0o555

fa_cpio = FA_CPIO.read_bytes()
fa_entries, fa_trailing_start = parse_cpio_bytes(fa_cpio)
fa_large = next(e for e in fa_entries if e['name'] in ('largecontrol.bin', '/largecontrol.bin'))
assert fa_large['size'] == 4096 and fa_large['uid'] == 0 and fa_large['gid'] == 0
assert (fa_large['mode'] & 0o7777) == 0o400 and fa_large['data'] == bytes(4096)
large_source = STAGE / 'largecontrol.bin'
large_source.write_bytes(fa_large['data'])
assert large_source.stat().st_size == 4096 and large_source.read_bytes() == bytes(4096)

spec = STAGE / 'minimal-proc-sys.list'
spec.write_text('\n'.join([
    f'dir /proc {arch_meta["proc"]["mode"] & 0o7777:04o} {arch_meta["proc"]["uid"]} {arch_meta["proc"]["gid"]}',
    f'dir /sys {arch_meta["sys"]["mode"] & 0o7777:04o} {arch_meta["sys"]["uid"]} {arch_meta["sys"]["gid"]}',
    f'file /largecontrol.bin {large_source} 0400 0 0',
]) + '\n')
new_cpio = STAGE / 'minimal-proc-sys-newc.cpio'
subprocess.run([str(GEN), '-t', str(ARCH_TIMESTAMP), '-o', str(new_cpio), str(spec)],
               check=True)
new_cpio_bytes = new_cpio.read_bytes()
new_entries, new_trailing_start = parse_cpio_bytes(new_cpio_bytes)
assert [e['name'] for e in new_entries[:-1]] == ['proc', 'sys', 'largecontrol.bin']
assert new_entries[-1]['name'] == 'TRAILER!!!'
new_by_name = {e['name']: e for e in new_entries}
for name in ('proc', 'sys'):
    got = new_by_name[name]
    want = arch_meta[name]
    assert got['type'] == stat.S_IFDIR and got['mode'] == want['mode']
    assert got['uid'] == want['uid'] and got['gid'] == want['gid']
    assert got['mtime'] == want['mtime'] and got['size'] == 0
got_large = new_by_name['largecontrol.bin']
assert got_large['size'] == 4096 and got_large['uid'] == 0 and got_large['gid'] == 0
assert (got_large['mode'] & 0o7777) == 0o400 and got_large['data'] == bytes(4096)

def semantic(e: dict) -> tuple:
    return (e['type'], e['mode'] & 0o7777, e['uid'], e['gid'], e['size'], e['data'])

fa_sem = {e['name']: e for e in fa_entries if e['name'] not in ('.', 'TRAILER!!!')}
new_sem = {e['name']: e for e in new_entries if e['name'] != 'TRAILER!!!'}
assert set(new_sem) - set(fa_sem) == {'proc', 'sys'}
assert set(fa_sem) - set(new_sem) == set()
assert semantic(new_sem['largecontrol.bin']) == semantic(fa_sem['largecontrol.bin'])
assert all(semantic(new_sem[name]) == semantic(fa_sem[name]) for name in ('largecontrol.bin',))

xz = STAGE / 'tiny-proc-sys-newc-crc32.xz'
with xz.open('wb') as out:
    subprocess.run(['xz', '--check=crc32', '--threads=1', '-6', '-c', str(new_cpio)],
                   check=True, stdout=out)
xz_bytes = xz.read_bytes()
assert xz_bytes[:6] == bytes.fromhex('fd377a585a00') and xz_bytes[7] == 1
run_capture(['xz', '-t', str(xz)])
xz_list = run_capture(['xz', '--list', '--verbose', str(xz)])
decompressed = STAGE / 'decompressed-newc.cpio'
with decompressed.open('wb') as out:
    subprocess.run(['xz', '-d', '-c', str(xz)], check=True, stdout=out)
assert decompressed.read_bytes() == new_cpio_bytes
assert sha(decompressed) == sha(new_cpio)
re_entries, re_trailing = parse_cpio_bytes(decompressed.read_bytes())
assert [e['name'] for e in re_entries[:-1]] == ['proc', 'sys', 'largecontrol.bin']

overlay_bytes = OVERLAY.read_bytes()
assert subprocess.run(['gzip', '-t', str(OVERLAY)], check=True).returncode == 0
overlay_cpio = gzip.decompress(overlay_bytes)
overlay_entries, _ = parse_cpio_bytes(overlay_cpio)
overlay_names = {e['name'] for e in overlay_entries}
assert {'init', 'mix2s/busybox', 'mix2s/modules/libcomposite.ko',
        'mix2s/modules/u_serial.ko', 'mix2s/modules/usb_f_acm.ko'} <= overlay_names

ramdisk = STAGE / 'ramdisk-m1.6f-e-minimal-arch-dependency-control.bin'
ramdisk.write_bytes(xz_bytes + overlay_bytes)
combined = ramdisk.read_bytes()
overlay_offset = len(xz_bytes)
assert combined[overlay_offset:overlay_offset + 2] == b'\x1f\x8b'
consumed, stream_out = stream_xz_consumed(combined)
assert consumed == overlay_offset and stream_out == new_cpio_bytes
assert combined[consumed:] == overlay_bytes

image = STAGE / 'boot-m1.6f-e-minimal-arch-dependency-control.img'
subprocess.run([
    'python3', str(MKBOOT), '--kernel', str(KERNEL), '--ramdisk', str(ramdisk),
    '--header_version', '1', '--base', '0', '--kernel_offset', '0x8000',
    '--ramdisk_offset', '0x01000000', '--second_offset', '0', '--tags_offset', '0x100',
    '--pagesize', '4096', '--cmdline', CMDLINE, '--output', str(image)
], check=True)
h = parse_boot(image)
assert h['version'] == 1 and h['page_size'] == 4096 and h['header_size'] == 1648
assert h['kernel_size'] == KERNEL.stat().st_size and h['ramdisk_size'] == len(combined)
assert h['ramdisk_addr'] == 0x01000000 and h['cmdline'] == CMDLINE and h['second_size'] == 0
kernel_offset = h['page_size']
ramdisk_offset = kernel_offset + align(h['kernel_size'], h['page_size'])
extracted_kernel = STAGE / 'extracted-kernel'
extracted_ramdisk = STAGE / 'extracted-ramdisk'
extract(image, kernel_offset, h['kernel_size'], extracted_kernel)
extract(image, ramdisk_offset, h['ramdisk_size'], extracted_ramdisk)
assert sha(extracted_kernel) == KERNEL_SHA and extracted_ramdisk.read_bytes() == combined
final_consumed, final_cpio = stream_xz_consumed(extracted_ramdisk.read_bytes())
assert final_consumed == overlay_offset and final_cpio == new_cpio_bytes
assert extracted_ramdisk.read_bytes()[final_consumed:] == overlay_bytes

DEST.mkdir(parents=True)
for source in (new_cpio, spec, xz, OVERLAY, ramdisk, image):
    shutil.copyfile(source, DEST / source.name)
(DEST / 'xz-list.txt').write_text(xz_list)
params = [
    'M1.6F-E minimal /proc + /sys Arch dependency parity control',
    'RAM-BOOT ONLY / DO NOT FLASH', f'source_commit={KERNEL_COMMIT}',
    f'arch_cpio_path={ARCH_CPIO}', f'arch_timestamp={ARCH_TIMESTAMP}',
    f'proc_mode={arch_meta["proc"]["mode"]:07o}', f'proc_uid={arch_meta["proc"]["uid"]}',
    f'proc_gid={arch_meta["proc"]["gid"]}', f'proc_mtime={arch_meta["proc"]["mtime"]}',
    f'sys_mode={arch_meta["sys"]["mode"]:07o}', f'sys_uid={arch_meta["sys"]["uid"]}',
    f'sys_gid={arch_meta["sys"]["gid"]}', f'sys_mtime={arch_meta["sys"]["mtime"]}',
    'entries=proc,sys,largecontrol.bin,TRAILER!!!', f'cpio_size={len(new_cpio_bytes)}',
    f'cpio_sha256={sha(new_cpio)}', f'cpio_trailing_zero_bytes={len(new_cpio_bytes)-new_trailing_start}',
    'largecontrol_size=4096', 'largecontrol_mode=0100400', 'largecontrol_uid=0',
    'largecontrol_gid=0', 'largecontrol_all_zero=yes', f'xz_size={len(xz_bytes)}',
    f'xz_sha256={sha(xz)}', 'xz_check_id=1', 'xz_check=CRC32', 'xz_threads=1',
    'xz_preset=6', f'decompressed_size={len(new_cpio_bytes)}',
    f'decompressed_sha256={sha(decompressed)}', f'xz_consumed={overlay_offset}',
    'outer_padding=0', f'overlay_offset={overlay_offset}',
    f'overlay_size={len(overlay_bytes)}', f'overlay_sha256={sha(OVERLAY)}',
    'overlay_gzip_test=PASS', f'combined_ramdisk_size={len(combined)}',
    f'combined_ramdisk_sha256={sha(ramdisk)}', 'header_version=1', 'base=0x00000000',
    'kernel_offset=0x00008000', 'ramdisk_offset=0x01000000', 'tags_offset=0x00000100',
    'second_offset=0x00000000', 'page_size=4096', f'cmdline={CMDLINE}',
    f'kernel_size={KERNEL.stat().st_size}', f'kernel_sha256={KERNEL_SHA}',
    f'boot_size={image.stat().st_size}', f'boot_sha256={sha(image)}',
    f'mkbootimg_sha256={MKBOOT_SHA}', 'offline_review=PASS',
]
(DEST / 'parameters.txt').write_text('\n'.join(params) + '\n')
report = {
    'classification': 'OFFLINE ARTIFACT REVIEW PASS — READY FOR M1.6F-E DEVICE TEST',
    'source_commit': KERNEL_COMMIT, 'arch_timestamp': ARCH_TIMESTAMP,
    'proc': {k: arch_meta['proc'][k] for k in ('mode', 'uid', 'gid', 'mtime', 'size')},
    'sys': {k: arch_meta['sys'][k] for k in ('mode', 'uid', 'gid', 'mtime', 'size')},
    'entries': [e['name'] for e in new_entries], 'cpio_size': len(new_cpio_bytes),
    'cpio_sha256': sha(new_cpio), 'cpio_trailing_zero_bytes': len(new_cpio_bytes)-new_trailing_start,
    'semantic_added_vs_fa': ['proc', 'sys'], 'semantic_unexpected_changes': [],
    'xz_size': len(xz_bytes), 'xz_sha256': sha(xz), 'xz_check_id': 1,
    'xz_check': 'CRC32', 'decompressed_size': len(new_cpio_bytes),
    'decompressed_sha256': sha(decompressed), 'xz_consumed': overlay_offset,
    'overlay_offset': overlay_offset, 'outer_padding': 0,
    'overlay_size': len(overlay_bytes), 'overlay_sha256': sha(OVERLAY),
    'overlay_gzip_test': 'PASS', 'combined_ramdisk_size': len(combined),
    'combined_ramdisk_sha256': sha(ramdisk), 'boot_size': image.stat().st_size,
    'boot_sha256': sha(image), 'kernel_sha256': KERNEL_SHA, 'header': h,
    'offline_review': 'PASS',
}
(DEST / 'audit-report.json').write_text(json.dumps(report, indent=2) + '\n')
(DEST / 'SHA256SUMS').write_text('\n'.join(
    f'{sha(p)}  {p.name}' for p in [DEST / image.name, DEST / ramdisk.name, DEST / xz.name,
                                     DEST / OVERLAY.name, DEST / new_cpio.name,
                                     DEST / 'parameters.txt', DEST / 'xz-list.txt',
                                     DEST / 'audit-report.json']) + '\n')
print(json.dumps(report, indent=2))
