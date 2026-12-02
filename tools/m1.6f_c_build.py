#!/usr/bin/env python3
"""Build and audit the M1.6F-C tiny XZ plus exact M1.6B overlay control."""
from __future__ import annotations
import gzip, hashlib, json, lzma, shutil, struct, subprocess
from pathlib import Path

PROJECT = Path('/mnt/c/polaris-project')
BASE = Path('/home/project-user/mix2s-steamos-build')
STAGE = BASE / 'build/m1.6f-c'
DEST = PROJECT / 'artifacts/M1.6F-C'
FIRST = PROJECT / 'artifacts/M1.6F-A/tiny-e5-newc-crc32.xz'
OVERLAY = PROJECT / 'artifacts/m1.6b/m1.6b-debug-overlay.cpio.gz'
KERNEL = PROJECT / 'artifacts/m1.3a/Image.gz-dtb'
MKBOOT = BASE / 'bootimg/m1.3a/tools/mkbootimg/mkbootimg.py'
FIRST_SHA = 'f7456248cacd4f97cd08526fce5934ef3015d60010808521a965abf9616330ac'
CPIO_SHA = '19b1a5196236e112228b1986ff6f21f0d07f7b4aca9ba7ec30c0efca8301012f'
OVERLAY_SHA = 'c9b9faccce43461165a9609076275d922d0f1f38270f00ef8ceeef2cbf9b012b'
RESCUE_SHA = OVERLAY_SHA
KH = '48d6c199785bab24ce548e7c9337b5196aba42a1f325c353ea42559d9d65b408'
MKH = '37d84b3d162e0bc62e36c1f4e1c63c85ea0caa9f29be023eb2f8efe006ad948c'
CMD = 'rdinit=/init loglevel=8 ignore_loglevel printk.time=1 panic=0 console=tty0'

def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()

def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        while block := f.read(4 * 1024 * 1024):
            h.update(block)
    return h.hexdigest()

def align(n, a=4):
    return (n + a - 1) // a * a

def parse_cpio(data):
    entries = []
    pos = 0
    while True:
        assert data[pos:pos+6] == b'070701'
        fields = [int(data[pos+6+i*8:pos+14+i*8], 16) for i in range(13)]
        mode, uid, gid, size, namesize = fields[1], fields[2], fields[3], fields[6], fields[11]
        ns = pos + 110
        ne = ns + namesize
        assert data[ne-1:ne] == b'\0'
        name = data[ns:ne-1].decode()
        fs = align(ne)
        fe = fs + size
        assert fe <= len(data)
        entries.append({'name':name, 'mode':mode, 'uid':uid, 'gid':gid,
                        'size':size, 'data':data[fs:fe]})
        pos = align(fe)
        if name == 'TRAILER!!!':
            assert data[pos:] == bytes(len(data) - pos)
            return entries

def parse_boot(path):
    raw = path.read_bytes()[:4096]
    assert raw[:8] == b'ANDROID!'
    names = ('kernel_size','kernel_addr','ramdisk_size','ramdisk_addr','second_size',
             'second_addr','tags_addr','page_size','version','os_version')
    h = dict(zip(names, struct.unpack_from('<10I', raw, 8)))
    h['cmdline'] = (raw[64:576].split(b'\0',1)[0] +
                    raw[608:1632].split(b'\0',1)[0]).decode()
    h['header_size'] = struct.unpack_from('<I', raw, 1644)[0]
    return h

def extract(path, off, size, out):
    with path.open('rb') as src, out.open('wb') as dst:
        src.seek(off)
        left = size
        while left:
            b = src.read(min(left, 4 * 1024 * 1024))
            assert b
            dst.write(b)
            left -= len(b)

def stream_boundary(data, expected_cpio):
    dec = lzma.LZMADecompressor(format=lzma.FORMAT_XZ)
    out = bytearray()
    pos = 0
    consumed = None
    while pos < len(data) and not dec.eof:
        end = min(pos + 4096, len(data))
        piece = data[pos:end]
        out.extend(dec.decompress(piece))
        if dec.eof:
            consumed = end - len(dec.unused_data)
            break
        pos = end
    assert consumed is not None and bytes(out) == expected_cpio
    return consumed, bytes(out)

assert not STAGE.exists(), 'Refusing to overwrite M1.6F-C staging'
assert not DEST.exists(), 'Refusing to overwrite M1.6F-C artifacts'
assert FIRST.is_file() and FIRST.stat().st_size == 164 and sha(FIRST) == FIRST_SHA
assert OVERLAY.is_file() and OVERLAY.stat().st_size == 1809365 and sha(OVERLAY) == OVERLAY_SHA
assert KERNEL.is_file() and KERNEL.stat().st_size == 12098320 and sha(KERNEL) == KH
assert MKBOOT.is_file() and sha(MKBOOT) == MKH

STAGE.mkdir(parents=True)
first = FIRST.read_bytes()
overlay = OVERLAY.read_bytes()
assert first[:12] == bytes.fromhex('fd377a585a0000016922de36') and first[7] == 1
assert subprocess.run(['gzip','-t',str(OVERLAY)], check=True).returncode == 0
tiny_cpio = lzma.decompress(first)
assert len(tiny_cpio) == 4608 and sha_bytes(tiny_cpio) == CPIO_SHA
tiny_entries = parse_cpio(tiny_cpio)
large = next(e for e in tiny_entries if e['name'] in ('largecontrol.bin','/largecontrol.bin'))
assert large['size'] == 4096 and large['mode'] & 0o7777 == 0o400
assert large['uid'] == 0 and large['gid'] == 0 and large['data'] == bytes(4096)

overlay_cpio = gzip.decompress(overlay)
overlay_entries = parse_cpio(overlay_cpio)
nontrailer = [e for e in overlay_entries if e['name'] != 'TRAILER!!!']
assert len(nontrailer) == 11
init = next(e for e in nontrailer if e['name'] == 'init')
assert init['size'] == 4772
assert any(e['name'] == 'mix2s/busybox' for e in nontrailer)
for module in ('mix2s/modules/libcomposite.ko','mix2s/modules/u_serial.ko','mix2s/modules/usb_f_acm.ko'):
    assert any(e['name'] == module for e in nontrailer)

ramdisk = STAGE / 'ramdisk-m1.6f-c-tiny-crc32-xz-m1.6b-overlay.bin'
ramdisk.write_bytes(first + overlay)
combined = ramdisk.read_bytes()
assert len(combined) == 1809529
assert combined[164:166] == b'\x1f\x8b'
consumed, decoded = stream_boundary(combined, tiny_cpio)
assert consumed == 164 and sha_bytes(combined[consumed:]) == OVERLAY_SHA
subprocess.run(['gzip','-t',str(STAGE / 'm1.6b-debug-overlay.cpio.gz')], check=False) if False else None
overlay_check = STAGE / 'overlay-check.gz'
overlay_check.write_bytes(combined[consumed:])
assert subprocess.run(['gzip','-t',str(overlay_check)], check=True).returncode == 0

image = STAGE / 'boot-m1.6f-c-tiny-crc32-xz-m1.6b-overlay.img'
subprocess.run(['python3',str(MKBOOT),'--kernel',str(KERNEL),'--ramdisk',str(ramdisk),
                '--header_version','1','--base','0','--kernel_offset','0x8000',
                '--ramdisk_offset','0x01000000','--second_offset','0',
                '--tags_offset','0x100','--pagesize','4096','--cmdline',CMD,
                '--output',str(image)], check=True)
h = parse_boot(image)
assert h['version'] == 1 and h['page_size'] == 4096 and h['header_size'] == 1648
assert h['kernel_size'] == 12098320 and h['ramdisk_size'] == 1809529
assert h['ramdisk_addr'] == 0x01000000 and h['cmdline'] == CMD and h['second_size'] == 0
kernel_out = STAGE / 'extracted-kernel'
ramdisk_out = STAGE / 'extracted-ramdisk'
kernel_off = h['page_size']
ramdisk_off = kernel_off + ((h['kernel_size'] + h['page_size'] - 1) // h['page_size']) * h['page_size']
extract(image, kernel_off, h['kernel_size'], kernel_out)
extract(image, ramdisk_off, h['ramdisk_size'], ramdisk_out)
assert sha(kernel_out) == KH and sha(ramdisk_out) == sha(ramdisk)
final_ramdisk = ramdisk_out.read_bytes()
final_consumed, final_decoded = stream_boundary(final_ramdisk, tiny_cpio)
assert final_consumed == 164 and sha_bytes(final_ramdisk[final_consumed:]) == OVERLAY_SHA

DEST.mkdir(parents=True)
for p in (FIRST, OVERLAY):
    shutil.copyfile(p, DEST / p.name)
shutil.copyfile(ramdisk, DEST / ramdisk.name)
shutil.copyfile(image, DEST / image.name)
parameters = '\n'.join([
    'M1.6F-C tiny CRC32 XZ + exact M1.6B overlay parity control',
    'RAM-BOOT ONLY / DO NOT FLASH',
    f'first_xz_size={len(first)}', f'first_xz_sha256={sha(FIRST)}',
    'first_xz_check_id=1', 'first_xz_check=CRC32',
    f'tiny_cpio_size={len(tiny_cpio)}', f'tiny_cpio_sha256={sha_bytes(tiny_cpio)}',
    f'overlay_size={len(overlay)}', f'overlay_sha256={sha(OVERLAY)}',
    'overlay_gzip_test=PASS', 'overlay_entry_count=11', 'overlay_init_size=4772',
    'overlay_modules=libcomposite.ko,u_serial.ko,usb_f_acm.ko',
    'xz_consumed=164', 'overlay_offset=164', 'outer_padding=0',
    f'combined_ramdisk_size={len(combined)}', f'combined_ramdisk_sha256={sha(ramdisk)}',
    'header_version=1', 'base=0x00000000', 'kernel_offset=0x00008000',
    'ramdisk_offset=0x01000000', 'tags_offset=0x00000100', 'second_offset=0x00000000',
    'page_size=4096', f'cmdline={CMD}', f'kernel_size={KERNEL.stat().st_size}',
    f'kernel_sha256={KH}', f'boot_size={image.stat().st_size}', f'boot_sha256={sha(image)}',
    f'mkbootimg_sha256={MKH}', 'offline_review=PASS'])
(DEST / 'parameters.txt').write_text(parameters + '\n')
report = {'classification':'OFFLINE ARTIFACT REVIEW PASS — READY FOR M1.6F-C DEVICE TEST',
          'first_xz_size':len(first), 'first_xz_sha256':sha(FIRST), 'first_xz_check':'CRC32',
          'tiny_cpio_size':len(tiny_cpio), 'tiny_cpio_sha256':sha_bytes(tiny_cpio),
          'overlay_size':len(overlay), 'overlay_sha256':sha(OVERLAY),
          'overlay_gzip':'PASS', 'overlay_entry_count':11, 'overlay_init_size':4772,
          'xz_consumed':consumed, 'overlay_offset':164, 'combined_ramdisk_size':len(combined),
          'combined_ramdisk_sha256':sha(ramdisk), 'boot_size':image.stat().st_size,
          'boot_sha256':sha(image), 'kernel_sha256':KH, 'header':h,
          'offline_review':'PASS'}
(DEST / 'audit-report.json').write_text(json.dumps(report, indent=2) + '\n')
(DEST / 'SHA256SUMS').write_text('\n'.join(
    f'{sha(p)}  {p.name}' for p in [DEST / FIRST.name, DEST / OVERLAY.name,
                                     DEST / ramdisk.name, DEST / image.name,
                                     DEST / 'parameters.txt', DEST / 'audit-report.json']) + '\n')
print(json.dumps(report, indent=2))

