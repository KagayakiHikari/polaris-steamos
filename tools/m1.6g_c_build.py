#!/usr/bin/env python3
"""Build the exact-Arch-size M1.6G-C output control.

This derives the already reviewed M1.6G-B builder.  Only the single sparse
file size, exact CPIO size, artifact names, and the expected 85-block geometry
are changed.  Large intermediates remain in WSL ext4.
"""
from pathlib import Path


SOURCE = Path('/mnt/c/polaris-project/tools/m1.6g_b_build.py')
code = SOURCE.read_text()

for old, new in [
    ('M1.6G-B', 'M1.6G-C'),
    ('m1.6g-b', 'm1.6g-c'),
    ('1.5 GiB decompressed-output', 'exact Arch-size decompressed-output'),
    ('1.5 GiB', 'exact Arch-size'),
]:
    count = code.count(old)
    if count < 1:
        raise SystemExit(f'refusing transform: missing stage marker {old!r}')
    code = code.replace(old, new)

replacements = [
    ('LARGE = 1610612736', 'LARGE = 2120911360'),
    ('EXPECTED = 1610613248', 'EXPECTED = 2120911872'),
    ('largecontrol-1.5g-newc.cpio', 'largecontrol-exact-arch-size-newc.cpio'),
    ('largecontrol-1.5g-newc-crc32.xz', 'largecontrol-exact-arch-size-newc-crc32.xz'),
    ('ramdisk-m1.6g-c-xz-1.5g-output-stress.bin', 'ramdisk-m1.6g-c-exact-arch-size-output-control.bin'),
    ('boot-m1.6g-c-xz-1.5g-output-stress.img', 'boot-m1.6g-c-exact-arch-size-output-control.img'),
    ("assert f'{EXPECTED} B' in xz_list", "assert f'{EXPECTED} B' in xz_list\\nassert 'Blocks:            85' in xz_list"),
]

for old, new in replacements:
    count = code.count(old)
    if count < 1:
        raise SystemExit(f'refusing transform: missing required occurrence of {old!r}')
    code = code.replace(old, new)

required = [
    "STAGE = BASE / 'build/m1.6g-c'",
    "DEST = PROJECT / 'artifacts/M1.6G-C'",
    'LARGE = 2120911360',
    'EXPECTED = 2120911872',
    'largecontrol-exact-arch-size-newc-crc32.xz',
    'boot-m1.6g-c-exact-arch-size-output-control.img',
    "assert 'Blocks:            85' in xz_list",
]
for marker in required:
    if marker not in code:
        raise SystemExit(f'transformed builder missing marker: {marker}')

exec(compile(code, str(SOURCE) + ' [M1.6G-C transformed]', 'exec'), {'__name__': '__main__'})
