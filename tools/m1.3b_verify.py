#!/usr/bin/env python3
"""Verify immutable inputs, module closure, newc metadata, and boot v1 layout."""
from pathlib import Path
import gzip
import hashlib
import stat
import struct
import subprocess

BASE = Path('/home/project-user/mix2s-steamos-build')
PROJECT = Path('/mnt/c/polaris-project')
BUILD = BASE / 'build/kernel-7.1-polaris'
SOURCE = BASE / 'src/sdm845-mainline-linux'
OUT = BASE / 'bootimg/m1.3b'
ART = PROJECT / 'artifacts/m1.3b'
STAGE = BASE / 'initramfs/m1.3b-root'
RELEASE = '7.1.0-rc1-sdm845-g85f1df2a4ec7'
VERMAGIC = RELEASE + ' SMP preempt mod_unload aarch64'
CMDLINE = 'rdinit=/init loglevel=8 ignore_loglevel printk.time=1 panic=0 console=tty0'
LIMIT = 67092480

def sha(data):
    return hashlib.sha256(data).hexdigest()

def run(*args):
    return subprocess.check_output(args, text=True).strip()

def filehash(path):
    return sha(path.read_bytes())

assert run('git', '-C', str(SOURCE), 'rev-parse', 'HEAD') == '85f1df2a4ec71d7a91dd95a7a49f889d1595ffa8'
assert not run('git', '-C', str(SOURCE), 'status', '--porcelain')
assert filehash(BUILD / '.config') == 'e0bf575f0f126cc7362db62477ded7ff5d0024a876791db49a2e94a107add678'
assert (BUILD / 'include/config/kernel.release').read_text().strip() == RELEASE
inputs = {
    'artifacts/m1.1b/Image.gz': '400f5f364a5a870b0cf5f6622b24ef3ed07d20edda80e4eac7a744a77766000e',
    'artifacts/m1.1b/sdm845-xiaomi-polaris.dtb': 'e10e4eeb2c54663c28421c9b7fccbf8a8e74650ace113d0ab67d415134e6a2d0',
    'artifacts/m1.2/initramfs-m1.2.cpio.gz': '000f4a7b180c40e1b7f9dac0f62c81f2e9a28225bebb629626772ee7c0c3997a',
    'artifacts/m1.3a/Image.gz-dtb': '48d6c199785bab24ce548e7c9337b5196aba42a1f325c353ea42559d9d65b408',
    'artifacts/m1.3a/boot-m1.3a-structural.img': '5efb65196968f911baa0656d0a3aa51afb10c600571230f1932ca37d8bf7d7dd',
}
for path, expected in inputs.items():
    assert filehash(PROJECT / path) == expected, path
assert filehash(BUILD / 'arch/arm64/boot/Image.gz') == inputs['artifacts/m1.1b/Image.gz']
assert filehash(BUILD / 'arch/arm64/boot/dts/qcom/sdm845-xiaomi-polaris.dtb') == inputs['artifacts/m1.1b/sdm845-xiaomi-polaris.dtb']

config = (BUILD / '.config').read_text().splitlines()
config_names = ['USB', 'USB_GADGET', 'USB_DWC3', 'USB_DWC3_QCOM', 'CONFIGFS_FS',
                'USB_LIBCOMPOSITE', 'USB_CONFIGFS', 'USB_U_SERIAL', 'USB_F_ACM',
                'USB_CONFIGFS_ACM', 'USB_G_SERIAL', 'DEVTMPFS', 'DEVTMPFS_MOUNT',
                'TTY', 'VT', 'VT_CONSOLE', 'FRAMEBUFFER_CONSOLE', 'DRM', 'DRM_MSM',
                'DRM_FBDEV_EMULATION', 'PHY_QCOM_QUSB2', 'USB_DWC3_DUAL_ROLE']
config_report = []
for name in config_names:
    key = 'CONFIG_' + name
    value = next((line.split('=', 1)[1] for line in config if line.startswith(key + '=')),
                 'disabled' if '# ' + key + ' is not set' in config else 'not present')
    config_report.append(f'{key}={value}')

# Read all newc entries directly, including numeric ownership and rdev fields.
ramdisk = (ART / 'initramfs-m1.3b-debug.cpio.gz').read_bytes()
archive = gzip.decompress(ramdisk)
pos = 0
entries = {}
while True:
    assert archive[pos:pos + 6] == b'070701'
    values = [int(archive[pos + 6 + i * 8:pos + 14 + i * 8], 16) for i in range(13)]
    ino, mode, uid, gid, nlink, mtime, size, major, minor, rmajor, rminor, namesize, check = values
    name = archive[pos + 110:pos + 110 + namesize - 1].decode()
    assert archive[pos + 110 + namesize - 1] == 0
    start = (pos + 110 + namesize + 3) & ~3
    payload = archive[start:start + size]
    pos = (start + size + 3) & ~3
    if name == 'TRAILER!!!':
        break
    name = name.removeprefix('./')
    assert uid == gid == 0, name
    assert not stat.S_ISBLK(mode), name
    assert name not in entries
    entries[name] = (mode, rmajor, rminor, payload)
assert not any(archive[pos:])
for name, dev in [('dev/console', (5, 1)), ('dev/null', (1, 3))]:
    mode, maj, minor, _ = entries[name]
    assert stat.S_ISCHR(mode) and (maj, minor) == dev
assert {name for name, entry in entries.items() if stat.S_ISCHR(entry[0])} == {'dev/console', 'dev/null'}
assert entries['init'][0] & 0o111 == 0o111
assert entries['init'][3] == (ART / 'init').read_bytes()
run('/bin/sh', '-n', str(ART / 'init'))
busybox = entries['bin/busybox'][3]
assert sha(busybox) == '8adb4a60418e70695e45ab6410e88cc39e2a75d625f66994593acf92db5cbaf2'
assert busybox[4] == 2 and struct.unpack_from('<H', busybox, 18)[0] == 183
assert 'INTERP' not in run('aarch64-linux-gnu-readelf', '-l', str(STAGE / 'bin/busybox'))
assert 'NEEDED' not in run('aarch64-linux-gnu-readelf', '-d', str(STAGE / 'bin/busybox'))
for name in ['sh', 'mount', 'umount', 'ls', 'cat', 'dmesg', 'uname', 'sleep',
             'mkdir', 'setsid', 'readlink', 'tail', 'insmod', 'modprobe', 'lsmod', 'ln', 'stty']:
    mode, _, _, payload = entries['bin/' + name]
    assert stat.S_ISLNK(mode) and payload == b'/bin/busybox', name
assert entries['sbin/cttyhack'][3] == b'/bin/busybox'
for name in ['insmod', 'modprobe', 'lsmod']:
    assert b'\x00' + name.encode() + b'\x00' in busybox

module_paths = ['drivers/usb/gadget/libcomposite.ko', 'drivers/usb/gadget/function/u_serial.ko',
                'drivers/usb/gadget/function/usb_f_acm.ko']
expected_deps = [set(), {'libcomposite'}, {'libcomposite', 'u_serial'}]
module_report = ['Route: ConfigFS ACM', 'KERNELRELEASE: ' + RELEASE,
                 'Loading: fixed ordered insmod; no modprobe metadata required.',
                 'ConfigFS, DWC3/QCOM, QUSB2 PHY: built into kernel.', '', *config_report, '']
seen = set()
expected_entries = set()
for relative, dependencies in zip(module_paths, expected_deps):
    path = BUILD / relative
    name = run('modinfo', '-F', 'name', str(path))
    vermagic = run('modinfo', '-F', 'vermagic', str(path))
    actual_deps = set(filter(None, run('modinfo', '-F', 'depends', str(path)).split(',')))
    assert vermagic == VERMAGIC, name
    assert actual_deps == dependencies and actual_deps <= seen, name
    seen.add(name)
    payload = path.read_bytes()
    assert payload[4] == 2 and struct.unpack_from('<H', payload, 18)[0] == 183
    entry_name = f'lib/modules/{RELEASE}/kernel/{relative}'
    expected_entries.add(entry_name)
    assert entries[entry_name][3] == payload
    module_report.extend([relative, '  Architecture: AArch64 ELF64',
                          '  Vermagic: ' + vermagic,
                          '  Dependencies: ' + (','.join(sorted(dependencies)) or '(builtins only)'),
                          f'  Size: {len(payload)}', '  SHA-256: ' + sha(payload)])
assert {name for name in entries if name.endswith('.ko')} == expected_entries

image = (ART / 'boot-m1.3b-firstboot.img').read_bytes()
fields = struct.unpack_from('<8s10I16s512s32s1024sIQI', image)
magic, ks, ka, rs, ra, ss, sa, ta, pg, hv, osver, board, cmd, ident, extra, rds, rdo, hs = fields
assert (magic, ks, ka, rs, ra, ss, sa, ta, pg, hv, hs, rds, rdo) == (
    b'ANDROID!', 12098320, 0x8000, len(ramdisk), 0x1000000, 0, 0, 0x100, 4096, 1, 1648, 0, 0)
assert (cmd.split(b'\0')[0] + extra.split(b'\0')[0]).decode() == CMDLINE
assert not any(extra) and not any(cmd[len(CMDLINE):])
assert not any(board) and osver == 0
kp = pg
rp = kp + ((ks + pg - 1) // pg) * pg
end = rp + ((rs + pg - 1) // pg) * pg
assert len(image) == end < LIMIT
assert not any(image[hs:kp]) and not any(image[kp + ks:rp]) and not any(image[rp + rs:end])
kernel = image[kp:kp + ks]
assert sha(kernel) == inputs['artifacts/m1.3a/Image.gz-dtb']
assert sha(kernel[:11989807]) == inputs['artifacts/m1.1b/Image.gz']
assert sha(kernel[11989807:]) == inputs['artifacts/m1.1b/sdm845-xiaomi-polaris.dtb']
assert image[rp:rp + rs] == ramdisk
assert (OUT / 'extracted/kernel').read_bytes() == kernel
assert (OUT / 'extracted/ramdisk').read_bytes() == ramdisk
assert gzip.decompress((OUT / 'extracted/ramdisk').read_bytes()) == archive
assert image[-64:-60] != b'AVBf'
# Header v1 image ID is a SHA-1 checksum, not an AVB or boot signature.
checksum = hashlib.sha1()
for payload in (kernel, ramdisk, b'', b''):
    checksum.update(payload)
    checksum.update(struct.pack('<I', len(payload)))
assert ident == checksum.digest() + bytes(12)
assert (OUT / 'boot-m1.3b-firstboot.img').read_bytes() == image
assert (BASE / 'initramfs/output/initramfs-m1.3b-debug.cpio.gz').read_bytes() == ramdisk
tool = BASE / 'bootimg/m1.3a/tools/mkbootimg'
assert not run('git', '-C', str(tool), 'status', '--porcelain', '--untracked-files=no')
assert filehash(tool / 'mkbootimg.py') == '37d84b3d162e0bc62e36c1f4e1c63c85ea0caa9f29be023eb2f8efe006ad948c'
parameters = [
    'M1.3B first-boot candidate (offline verified; NOT device-tested)',
    'Primary debug: USB CDC ACM via ConfigFS', 'UART: optional future physical-debug path; not relied upon',
    'KERNELRELEASE: ' + RELEASE, 'cmdline: ' + CMDLINE,
    'base=0x00000000 kernel_offset=0x00008000 ramdisk_offset=0x01000000',
    'second_offset=0x00000000 tags_offset=0x00000100 pagesize=4096 header_version=1',
    'magic=ANDROID! header_size=1648 kernel_size=12098320 kernel_addr=0x00008000',
    f'ramdisk_size={rs} ramdisk_addr=0x01000000 tags_addr=0x00000100',
    'second_size=0 second_addr=0 recovery_dtbo_size=0 recovery_dtbo_offset=0',
    f'kernel_file_offset={kp} ramdisk_file_offset={rp} padded_end={end}',
    'Header/kernel/ramdisk alignment padding: all zero',
    'kernel SHA-256: ' + sha(kernel), 'debug initramfs SHA-256: ' + sha(ramdisk),
    f'debug initramfs size: {len(ramdisk)}', f'boot image size: {len(image)}',
    'boot image SHA-256: ' + sha(image), f'safety margin: {LIMIT - len(image)}',
    'AOSP mkbootimg revision: ' + run('git', '-C', str(tool), 'rev-parse', 'HEAD'),
    'mkbootimg.py SHA-256: ' + filehash(tool / 'mkbootimg.py'),
    'Standalone DTB/second/recovery_dtbo/AVB footer/boot signature: absent',
    'Kernel source/config/Image.gz/DTB and previous artifacts: unchanged',
    'Fixed insmod dependency closure and AArch64/vermagic: PASS',
    'newc ownership/root nodes/links/executable init: PASS',
    'AOSP extraction + independent raw-header/payload checks: PASS',
    'gzip integrity and shell syntax: PASS',
    'Device operations: none', '', *[f'{k}: {v}' for k, v in inputs.items()],
]
(ART / 'usb-modules.txt').write_text('\n'.join(module_report) + '\n')
(ART / 'boot-m1.3b-parameters.txt').write_text('\n'.join(parameters) + '\n')
files = ['boot-m1.3b-firstboot.img', 'initramfs-m1.3b-debug.cpio.gz', 'init',
         'boot-m1.3b-parameters.txt', 'usb-modules.txt']
(ART / 'SHA256SUMS').write_text(''.join(f'{filehash(ART / name)}  {name}\n' for name in files))
assert {p.name for p in ART.iterdir()} == set(files + ['SHA256SUMS'])
tests = run('python3', str(PROJECT / 'tools/m1.3b_test_usb.py'))
log = (OUT / 'logs/modules-build.log').read_text() + '\n' + '\n'.join(parameters) + '\n\n' + tests + '\n'
host = OUT / 'logs/fastboot-host.txt'
assert host.exists(), 'Capture host-only fastboot precheck before final verification'
log += '\n' + host.read_text(encoding='utf-8-sig')
(PROJECT / 'logs/m1.3b-firstboot-build.log').write_text(log)
(OUT / 'logs/m1.3b-firstboot-build.log').write_text(log)
print('\n'.join(parameters))
print('\n' + '\n'.join(module_report))
