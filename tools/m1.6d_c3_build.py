#!/usr/bin/env python3
"""Build and validate the authorized 128 MiB control; host files only."""
import hashlib
import json
from pathlib import Path
import shutil
import stat
import struct
import subprocess

PROJECT = Path('/mnt/c/polaris-project')
BASE = Path('/home/project-user/mix2s-steamos-build')
OUT = BASE / 'build/m1.6d-c3'
DEST = PROJECT / 'artifacts/m1.6d-c3'
SOURCE = BASE / 'src/sdm845-mainline-linux'
GEN = SOURCE / 'usr/gen_init_cpio'
MK = BASE / 'bootimg/m1.3a/tools/mkbootimg'
KERNEL = PROJECT / 'artifacts/m1.3a/Image.gz-dtb'
PROVEN = PROJECT / 'artifacts/m1.3b/boot-m1.3b-firstboot.img'
C2 = PROJECT / 'artifacts/m1.6d-c2/boot-m1.6d-c2-256m-control.img'
KH = '48d6c199785bab24ce548e7c9337b5196aba42a1f325c353ea42559d9d65b408'
RH = '7cf368584d08d09b93cb89aeac4e9f7304839aaf1edb6da9de1f17cde9801443'
CMD = 'rdinit=/init loglevel=8 ignore_loglevel printk.time=1 panic=0 console=tty0'
TARGET = 128 * 1024 * 1024


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def align(n, a):
    return (n + a - 1) // a * a


def header(path):
    with path.open('rb') as f:
        raw = f.read(4096)
    assert raw[:8] == b'ANDROID!'
    names = ('kernel_size', 'kernel_addr', 'ramdisk_size', 'ramdisk_addr',
             'second_size', 'second_addr', 'tags_addr', 'page_size', 'version', 'os_version')
    h = dict(zip(names, struct.unpack_from('<10I', raw, 8)))
    h['cmdline'] = (raw[64:576].split(bytes(1))[0] + raw[608:1632].split(bytes(1))[0]).decode()
    h['recovery_dtbo_size'], h['recovery_dtbo_offset'], h['header_size'] = struct.unpack_from('<IQI', raw, 1632)
    return h, raw


def extract(path, offset, size, dest):
    with path.open('rb') as f, dest.open('xb') as out:
        f.seek(offset)
        left = size
        while left:
            b = f.read(min(left, 4 * 1024 * 1024))
            assert b
            out.write(b)
            left -= len(b)


def zeros(f, count):
    assert count >= 0
    while count:
        b = f.read(min(count, 4 * 1024 * 1024))
        assert b and b == bytes(len(b)), 'nonzero or truncated zero region'
        count -= len(b)


def entry(f):
    raw = f.read(110)
    assert len(raw) == 110 and raw[:6] == b'070701'
    fields = [int(raw[6+i*8:14+i*8], 16) for i in range(13)]
    name = f.read(fields[11])
    assert name.endswith(bytes(1))
    zeros(f, align(f.tell(), 4) - f.tell())
    return name[:-1].decode(), fields


def validate_ramdisk(path, archive_size, filler_size, rescue):
    assert path.stat().st_size == TARGET
    with path.open('rb') as f:
        name, fields = entry(f)
        assert name == 'largecontrol.bin'
        assert fields[1] == stat.S_IFREG | 0o400
        assert fields[2:5] == [0, 0, 1]
        assert fields[6] == filler_size
        assert fields[:6] == previous_fields[:6]
        assert fields[7:] == previous_fields[7:]
        zeros(f, filler_size)
        zeros(f, align(f.tell(), 4) - f.tell())
        name, fields = entry(f)
        assert name == 'TRAILER!!!' and fields[6] == 0
        assert 0 <= archive_size - f.tell() < 512
        zeros(f, archive_size - f.tell())
        zeros(f, padding)
        assert f.tell() == rescue_offset
        assert f.read() == rescue.read_bytes()


assert not OUT.exists() and not DEST.exists(), 'Do not overwrite existing trial'
assert TARGET == 134217728
assert GEN.is_file() and MK.is_dir()
commit = subprocess.check_output(['git', '-c', f'safe.directory={SOURCE}', '-C', str(SOURCE), 'rev-parse', 'HEAD'], text=True).strip()
assert commit == '85f1df2a4ec71d7a91dd95a7a49f889d1595ffa8'
assert digest(PROVEN) == '361d00a566795b6b39527243be31c9669ea68dd4c7425e41e147bba390a363a3'
assert digest(C2) == 'da8571bdccac77afbccf26a04b74f0a1c791fc3907721509c1e33f5752b45d8f'
assert KERNEL.stat().st_size == 12098320 and digest(KERNEL) == KH
ph, _ = header(PROVEN)
c2h, c2raw = header(C2)
assert ph['ramdisk_size'] == 1810674
c2_ramdisk_offset = c2h['page_size'] + align(c2h['kernel_size'], c2h['page_size'])
with C2.open('rb') as f:
    f.seek(c2_ramdisk_offset)
    name, previous_fields = entry(f)
    assert name == 'largecontrol.bin'

OUT.mkdir(parents=True)
rescue = OUT / 'proven-rescue.cpio.gz'
extract(PROVEN, ph['page_size'] + align(ph['kernel_size'], ph['page_size']), ph['ramdisk_size'], rescue)
assert rescue.stat().st_size == 1810674 and digest(rescue) == RH
subprocess.run(['gzip', '-t', str(rescue)], check=True)
rescue_offset = TARGET - rescue.stat().st_size
archive_size = rescue_offset // 512 * 512
padding = rescue_offset - archive_size
assert (rescue_offset, archive_size, padding) == (132407054, 132406784, 270)

empty = OUT / 'probe-empty'
empty.touch()
probe_list = OUT / 'probe.list'
probe_list.write_text(f'file /largecontrol.bin {empty} 0400 0 0\n')
probe = OUT / 'probe.cpio'
with probe.open('xb') as f:
    subprocess.run([str(GEN), '-t', str(previous_fields[5]), str(probe_list)], stdout=f, check=True)
assert probe.stat().st_size == 512
filler_size = archive_size - probe.stat().st_size
assert filler_size == 132406272
filler = OUT / 'largecontrol.bin'
with filler.open('xb') as f:
    f.truncate(filler_size)
manifest = OUT / 'largecontrol.list'
manifest.write_text(f'file /largecontrol.bin {filler} 0400 0 0\n')
archive = OUT / 'largecontrol.cpio'
with archive.open('xb') as f:
    subprocess.run([str(GEN), '-t', str(previous_fields[5]), str(manifest)], stdout=f, check=True)
assert archive.stat().st_size == archive_size
listed = subprocess.run(['cpio', '-it'], stdin=archive.open('rb'), capture_output=True, check=True)
assert listed.stdout.decode().splitlines() == ['largecontrol.bin']
ramdisk = OUT / 'ramdisk-m1.6d-c3-128m.bin'
with ramdisk.open('xb') as f:
    with archive.open('rb') as a:
        shutil.copyfileobj(a, f)
    f.write(bytes(padding))
    f.write(rescue.read_bytes())
validate_ramdisk(ramdisk, archive_size, filler_size, rescue)

image = OUT / 'boot-m1.6d-c3-128m-control.img'
subprocess.run(['python3', str(MK/'mkbootimg.py'), '--kernel', str(KERNEL), '--ramdisk', str(ramdisk),
                '--header_version', '1', '--base', '0', '--kernel_offset', '0x8000',
                '--ramdisk_offset', '0x1000000', '--second_offset', '0', '--tags_offset', '0x100',
                '--pagesize', '4096', '--cmdline', CMD, '--output', str(image)], check=True)
ih, raw = header(image)
expected_header = dict(c2h, ramdisk_size=TARGET)
assert ih == expected_header, (ih, expected_header)
assert ih['version'] == 1 and ih['header_size'] == 1648 and ih['cmdline'] == CMD
assert ih['kernel_size'] == 12098320 and ih['kernel_addr'] == 0x8000 and ih['ramdisk_addr'] == 0x1000000
assert ih['second_size'] == 0 and ih['recovery_dtbo_size'] == 0
# Only ramdisk size and the content checksum may change within the header page.
masked, previous = bytearray(raw), bytearray(c2raw)
for lo, hi in ((16,20), (576,608)):
    masked[lo:hi] = previous[lo:hi] = bytes(hi-lo)
assert masked == previous
formula = ih['page_size'] + align(ih['kernel_size'], ih['page_size']) + align(TARGET, ih['page_size'])
assert image.stat().st_size == formula
with (OUT/'unpack.txt').open('x') as log:
    subprocess.run(['python3', str(MK/'unpack_bootimg.py'), '--boot_img', str(image), '--out', str(OUT/'unpacked')], stdout=log, check=True)
assert digest(OUT/'unpacked/kernel') == KH
extracted = OUT/'unpacked/ramdisk'
assert digest(extracted) == digest(ramdisk)
validate_ramdisk(extracted, archive_size, filler_size, rescue)
report = dict(target=TARGET, cpio_size=archive_size, cpio_sha256=digest(archive), filler_size=filler_size,
              padding=padding, rescue_offset=rescue_offset, rescue_size=rescue.stat().st_size,
              rescue_sha256=RH, kernel_sha256=KH, ramdisk_sha256=digest(ramdisk),
              boot_size=image.stat().st_size, boot_sha256=digest(image), page_alignment_size=formula,
              load_start='0x01000000', load_end=hex(ih['ramdisk_addr']+TARGET),
              kernel_commit=commit, cpio_mtime=previous_fields[5], header=ih, offline_verification='PASS')
DEST.mkdir()
shutil.copyfile(image, DEST/image.name)
assert digest(DEST/image.name) == report['boot_sha256']
(OUT/'offline-report.json').write_text(json.dumps(report, indent=2)+'\n')
print(json.dumps(report, indent=2))
