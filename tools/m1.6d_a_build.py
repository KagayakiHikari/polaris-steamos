#!/usr/bin/env python3
"""Host-only exact-size control construction; never accesses a phone."""
import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess

project = Path('/mnt/c/polaris-project')
base = Path('/home/project-user/mix2s-steamos-build')
out = base / 'build/m1.6d-a'
dest = project / 'artifacts/m1.6d-a'
target = 544542333
cmdline = 'rdinit=/init loglevel=8 ignore_loglevel printk.time=1 panic=0 console=tty0'

def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def header(path):
    with path.open('rb') as f:
        h = f.read(4096)
    assert h[:8] == b'ANDROID!'
    vals = struct.unpack_from('<10I', h, 8)
    names = ('kernel_size','kernel_addr','ramdisk_size','ramdisk_addr',
             'second_size','second_addr','tags_addr','page_size','version','os_version')
    d = dict(zip(names, vals))
    d['cmdline'] = (h[64:576].split(b'\0')[0] + h[608:1632].split(b'\0')[0]).decode()
    d['kernel_offset'] = d['page_size']
    d['ramdisk_offset'] = d['page_size'] * (1 + (d['kernel_size'] + d['page_size'] - 1)//d['page_size'])
    d['header_size'] = struct.unpack_from('<I', h, 1644)[0]
    return d, h

def extract(path, offset, size, output):
    with path.open('rb') as src, output.open('xb') as dst:
        src.seek(offset)
        while size:
            chunk = src.read(min(size, 8*1024*1024))
            assert chunk
            dst.write(chunk)
            size -= len(chunk)

def check_zero(path, length):
    with path.open('rb') as f:
        left = length
        while left:
            b = f.read(min(left, 8*1024*1024))
            assert b and b == bytes(len(b)), 'nonzero prefix'
            left -= len(b)

assert not out.exists(), 'Refusing to overwrite existing staging'
assert not dest.exists(), 'Refusing to overwrite existing artifacts'
proven = project / 'artifacts/m1.3b/boot-m1.3b-firstboot.img'
failed = project / 'artifacts/m1.6b/boot-m1.6b-archram.img'
kernel = project / 'artifacts/m1.3a/Image.gz-dtb'
assert digest(proven) == '361d00a566795b6b39527243be31c9669ea68dd4c7425e41e147bba390a363a3'
assert failed.stat().st_size == 556646400
assert digest(failed) == '6f176450e0437bc2c67aa6167ce4a172240abb14c45ec64e5d4477bff5a856d5'
kh = '48d6c199785bab24ce548e7c9337b5196aba42a1f325c353ea42559d9d65b408'
rh = '7cf368584d08d09b93cb89aeac4e9f7304839aaf1edb6da9de1f17cde9801443'
assert kernel.stat().st_size == 12098320 and digest(kernel) == kh
ph, _ = header(proven)
fh, fraw = header(failed)
assert ph['ramdisk_size'] == 1810674
assert fh['ramdisk_size'] == target
out.mkdir(parents=True)
rescue = out / 'proven-rescue.cpio.gz'
extract(proven, ph['ramdisk_offset'], ph['ramdisk_size'], rescue)
assert digest(rescue) == rh
subprocess.run(['gzip','-t',str(rescue)], check=True)
prefix_size = target - rescue.stat().st_size
assert prefix_size == 542731659
prefix = out / 'zero-prefix.bin'
with prefix.open('xb') as f:
    f.truncate(prefix_size)
check_zero(prefix, prefix_size)
ramdisk = out / 'ramdisk-m1.6d-largecontrol.bin'
with ramdisk.open('xb') as f:
    for source in (prefix, rescue):
        with source.open('rb') as src:
            shutil.copyfileobj(src, f, 8*1024*1024)
assert ramdisk.stat().st_size == target
check_zero(ramdisk, prefix_size)
with ramdisk.open('rb') as f:
    f.seek(prefix_size)
    assert f.read() == rescue.read_bytes()
image = out / 'boot-m1.6d-a-largecontrol.img'
subprocess.run(['python3',str(base/'bootimg/m1.3a/tools/mkbootimg/mkbootimg.py'),
 '--kernel',str(kernel),'--ramdisk',str(ramdisk),'--header_version','1',
 '--base','0','--kernel_offset','0x8000','--ramdisk_offset','0x1000000',
 '--second_offset','0','--tags_offset','0x100','--pagesize','4096',
 '--cmdline',cmdline,'--output',str(image)], check=True)
ch, craw = header(image)
assert ch == fh, (ch, fh)
# Only Android image id (content checksum) may differ in the header page.
assert craw[:576] == fraw[:576] and craw[608:] == fraw[608:]
assert ch['version'] == 1 and ch['header_size'] == 1648
assert ch['kernel_addr'] == 0x8000 and ch['ramdisk_addr'] == 0x1000000
assert ch['page_size'] == 4096 and ch['cmdline'] == cmdline
assert image.stat().st_size == failed.stat().st_size == 556646400
ek, er = out/'extracted-kernel', out/'extracted-ramdisk'
extract(image, ch['kernel_offset'], ch['kernel_size'], ek)
extract(image, ch['ramdisk_offset'], ch['ramdisk_size'], er)
assert digest(ek) == kh
assert er.stat().st_size == target and digest(er) == digest(ramdisk)
check_zero(er, prefix_size)
tail = out/'extracted-rescue.cpio.gz'
extract(er, prefix_size, target-prefix_size, tail)
assert tail.read_bytes() == rescue.read_bytes() and digest(tail) == rh
dest.mkdir(parents=True)
published = dest/image.name
shutil.copyfile(image, published)
assert digest(published) == digest(image)
print(json.dumps(dict(header=ch, zero_prefix=prefix_size,
 zero_validation='every prefix byte checked in sparse source, combined ramdisk and extracted ramdisk',
 rescue_sha256=rh, kernel_sha256=kh, ramdisk_sha256=digest(ramdisk),
 boot_size=image.stat().st_size, boot_sha256=digest(image),
 load_start=hex(ch['ramdisk_addr']), load_end=hex(ch['ramdisk_addr']+target),
 same_load_span=True, offline_verification='PASS'), indent=2))
