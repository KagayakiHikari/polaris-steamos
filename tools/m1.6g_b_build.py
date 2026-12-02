#!/usr/bin/env python3
"""Derive and execute the M1.6G-B builder from the frozen F-B method.

The large sparse source and 1.5 GiB newc remain in the WSL ext4 staging area.
Only the compact XZ, final boot image, and small audit records are archived on D:.
"""
from pathlib import Path


SOURCE = Path('/mnt/c/polaris-project/tools/m1.6f_b_build.py')
code = SOURCE.read_text()

for old, new in [
    ('M1.6F-B', 'M1.6G-B'),
    ('m1.6f-b', 'm1.6g-b'),
    ('1 GiB decompressed-output', '1.5 GiB decompressed-output'),
]:
    count = code.count(old)
    if count < 1:
        raise SystemExit(f'refusing transform: missing stage marker {old!r}')
    code = code.replace(old, new)

replacements = [
    ("LARGE = 1073741824", "LARGE = 1610612736"),
    ("EXPECTED = 1073742336", "EXPECTED = 1610613248"),
    ("largecontrol-1g-newc.cpio", "largecontrol-1.5g-newc.cpio"),
    ("largecontrol-1g-newc-crc32.xz", "largecontrol-1.5g-newc-crc32.xz"),
    ("ramdisk-m1.6g-b-xz-1g-output-stress.bin", "ramdisk-m1.6g-b-xz-1.5g-output-stress.bin"),
    ("boot-m1.6g-b-xz-1g-output-stress.img", "boot-m1.6g-b-xz-1.5g-output-stress.img"),
    ("assert '1073742336 B' in xz_list", "assert f'{EXPECTED} B' in xz_list"),
    ("import hashlib, json, lzma, shutil, struct, subprocess", "import hashlib, json, lzma, os, shutil, struct, subprocess"),
    ("assert source.stat().st_size == LARGE\n", "assert source.stat().st_size == LARGE\nos.utime(source, (1789810590, 1789810590))\n"),
    ("shutil.copyfile(ramdisk, DEST / ramdisk.name)\n", ""),
    ("f'{sha(p)}  {p.name}' for p in [DEST / image.name, DEST / ramdisk.name, DEST / xz.name,", "f'{sha(p)}  {p.name}' for p in [DEST / image.name, DEST / xz.name,"),
]

for old, new in replacements:
    count = code.count(old)
    if count != 1:
        raise SystemExit(f'refusing transform: expected exactly one occurrence of {old!r}, got {count}')
    code = code.replace(old, new)

required = [
    "STAGE = BASE / 'build/m1.6g-b'",
    "DEST = PROJECT / 'artifacts/M1.6G-B'",
    "LARGE = 1610612736",
    "EXPECTED = 1610613248",
    "largecontrol-1.5g-newc-crc32.xz",
    "boot-m1.6g-b-xz-1.5g-output-stress.img",
    "os.utime(source, (1789810590, 1789810590))",
]
for marker in required:
    if marker not in code:
        raise SystemExit(f'transformed builder missing marker: {marker}')

if "shutil.copyfile(ramdisk, DEST / ramdisk.name)" in code:
    raise SystemExit('storage gate failed: combined ramdisk would be copied to D:')

exec(compile(code, str(SOURCE) + ' [M1.6G-B transformed]', 'exec'), {'__name__': '__main__'})
