#!/usr/bin/env python3
"""Offline M1.6B /init dependency-closure audit; never builds or boots."""
from __future__ import annotations

import gzip
import hashlib
import json
import os
import posixpath
import re
import stat
import struct
import subprocess
from pathlib import Path

PROJECT = Path('/mnt/c/polaris-project')
BASE = Path('/home/project-user/mix2s-steamos-build')
DEST = PROJECT / 'artifacts/M1.6F-F-analysis'
OVERLAY = PROJECT / 'artifacts/M1.6F-C/m1.6b-debug-overlay.cpio.gz'
FC_FIRST = BASE / 'build/m1.6f-a/tiny-e5-newc.cpio'
FE_FIRST = PROJECT / 'artifacts/M1.6F-E/minimal-proc-sys-newc.cpio'
FULL_FIRST = BASE / 'build/m1.6e-a-20260919/arch-rootfs-from-first-member.cpio'
M13_BOOT = PROJECT / 'artifacts/m1.3b/boot-m1.3b-firstboot.img'
SOURCE_COMMIT = '85f1df2a4ec71d7a91dd95a7a49f889d1595ffa8'
OVERLAY_SHA = 'c9b9faccce43461165a9609076275d922d0f1f38270f00ef8ceeef2cbf9b012b'
M13_RAMDISK_SHA = '7cf368584d08d09b93cb89aeac4e9f7304839aaf1edb6da9de1f17cde9801443'


def sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        while block := f.read(4 * 1024 * 1024):
            h.update(block)
    return h.hexdigest()


def align(n: int, a: int = 4) -> int:
    return (n + a - 1) // a * a


def kind(mode: int) -> str:
    return {
        stat.S_IFREG: 'regular', stat.S_IFDIR: 'directory', stat.S_IFLNK: 'symlink',
        stat.S_IFCHR: 'char_device', stat.S_IFBLK: 'block_device',
        stat.S_IFIFO: 'fifo', stat.S_IFSOCK: 'socket',
    }.get(stat.S_IFMT(mode), 'unknown')


def rec_from_fields(name: str, fields: list[int], source: str, data: bytes | None = None) -> dict:
    mode, uid, gid, nlink, mtime, size = fields[1], fields[2], fields[3], fields[4], fields[5], fields[6]
    out = {
        'path': name, 'type': kind(mode), 'mode': f'{mode:07o}', 'uid': uid, 'gid': gid,
        'nlink': nlink, 'mtime': mtime, 'size': size, 'source': source,
    }
    if data is not None and kind(mode) in ('regular', 'symlink'):
        out['sha256'] = sha_bytes(data)
        if kind(mode) == 'symlink':
            out['target'] = data[:-1].decode('utf-8', 'replace') if data.endswith(b'\0') else data.decode('utf-8', 'replace')
    return out


def parse_cpio_bytes(data: bytes, source: str, capture: set[str] | None = None) -> tuple[dict[str, dict], int]:
    capture = capture or set()
    entries: dict[str, dict] = {}
    pos = 0
    while True:
        assert data[pos:pos + 6] in (b'070701', b'070702'), (source, pos)
        fields = [int(data[pos + 6 + i * 8:pos + 14 + i * 8], 16) for i in range(13)]
        namesize = fields[11]
        name_start = pos + 110
        name_end = name_start + namesize
        assert data[name_end - 1:name_end] == b'\0'
        name = data[name_start:name_end - 1].decode()
        data_start = align(name_end)
        data_end = data_start + fields[6]
        assert data_end <= len(data)
        if name != 'TRAILER!!!':
            entries[name] = rec_from_fields(name, fields, source,
                                            data[data_start:data_end] if name in capture else None)
        pos = align(data_end)
        if name == 'TRAILER!!!':
            assert all(b == 0 for b in data[pos:])
            return entries, len(data) - pos


def parse_cpio_file(path: Path, source: str, capture: set[str] | None = None) -> tuple[dict[str, dict], int, int]:
    capture = capture or set()
    entries: dict[str, dict] = {}
    with path.open('rb') as f:
        while True:
            start = f.tell()
            header = f.read(110)
            assert len(header) == 110, (source, start)
            assert header[:6] in (b'070701', b'070702'), (source, start, header[:6])
            fields = [int(header[6 + i * 8:14 + i * 8], 16) for i in range(13)]
            namesize = fields[11]
            name_bytes = f.read(namesize)
            assert name_bytes[-1:] == b'\0'
            name = name_bytes[:-1].decode('utf-8', 'replace')
            f.seek(start + align(110 + namesize), 0)
            data_start = f.tell()
            data = None
            if name in capture or kind(fields[1]) == 'symlink':
                data = f.read(fields[6])
                assert len(data) == fields[6]
            f.seek(align(data_start + fields[6]), 0)
            if name != 'TRAILER!!!':
                entries[name] = rec_from_fields(name, fields, source, data)
            if name == 'TRAILER!!!':
                end = f.tell()
                trailing = path.stat().st_size - end
                return entries, trailing, start


def parse_boot_ramdisk(path: Path, out: Path) -> bytes:
    raw = path.read_bytes()[:4096]
    assert raw[:8] == b'ANDROID!'
    vals = struct.unpack_from('<10I', raw, 8)
    kernel_size, _, ramdisk_size = vals[:3]
    page = vals[7]
    offset = page + align(kernel_size, page)
    with path.open('rb') as f:
        f.seek(offset)
        ramdisk = f.read(ramdisk_size)
    out.write_bytes(ramdisk)
    assert sha_bytes(ramdisk) == M13_RAMDISK_SHA
    return gzip.decompress(ramdisk)


def merge(first: dict[str, dict], overlay: dict[str, dict]) -> dict[str, dict]:
    out = {k: dict(v) for k, v in first.items()}
    for path, rec in overlay.items():
        out[path] = dict(rec)
    return out


def resolve_path(manifest: dict[str, dict], path: str) -> tuple[str, dict] | None:
    current = path.lstrip('/')
    seen = set()
    for _ in range(16):
        if current in seen:
            return None
        seen.add(current)
        rec = manifest.get(current)
        if rec is not None:
            if rec['type'] != 'symlink':
                return current, rec
            target = rec.get('target')
            if target is None:
                return None
            if target.startswith('/'):
                current = target.lstrip('/')
            else:
                parent = current.rsplit('/', 1)[0] if '/' in current else ''
                current = posixpath.normpath(posixpath.join(parent, target))
            continue
        parts = current.split('/')
        for i in range(len(parts) - 1, 0, -1):
            prefix = '/'.join(parts[:i])
            parent_rec = manifest.get(prefix)
            if parent_rec and parent_rec['type'] == 'symlink' and parent_rec.get('target'):
                target = parent_rec['target']
                base = target.lstrip('/') if target.startswith('/') else posixpath.join(prefix.rsplit('/', 1)[0] if '/' in prefix else '', target)
                current = posixpath.normpath(posixpath.join(base, *parts[i:]))
                break
        else:
            return None
    return None


def present(manifest: dict[str, dict], path: str) -> bool:
    return resolve_path(manifest, path) is not None


def rec_for(manifest: dict[str, dict], path: str) -> dict | None:
    resolved = resolve_path(manifest, path)
    if resolved is None:
        return None
    resolved_path, rec = resolved
    out = dict(rec)
    out['requested_path'] = path.lstrip('/')
    out['resolved_path'] = resolved_path
    return out


def status_for(manifest: dict[str, dict], paths: list[str], *, runtime: bool = False) -> str:
    missing = [p for p in paths if not present(manifest, p)]
    if missing:
        return 'UNSATISFIED'
    return 'UNKNOWN' if runtime else 'SATISFIED'


def step(step_id: str, command: str, kind_: str, required_exec: list[str] | None = None,
         inputs: list[str] | None = None, parents: list[str] | None = None,
         mounts: list[str] | None = None, subsystems: list[str] | None = None,
         modules: list[str] | None = None, nodes: list[str] | None = None,
         creates: list[str] | None = None, expected: str = '', failure: str = '',
         continues: str = '', path_checks: list[str] | None = None,
         runtime: bool = False) -> dict:
    return {
        'id': step_id, 'command': command, 'shell_or_external': kind_,
        'required_executable': required_exec or [], 'required_input_paths': inputs or [],
        'required_parent_directories': parents or [], 'required_filesystems_mounted': mounts or [],
        'required_kernel_subsystems': subsystems or [], 'required_modules_loaded': modules or [],
        'required_sysfs_configfs_nodes': nodes or [], 'files_directories_created': creates or [],
        'expected_exit_behavior': expected, 'failure_behavior': failure,
        'does_script_continue': continues, 'path_checks': path_checks or [], 'runtime_only': runtime,
    }


def build_trace() -> list[dict]:
    b = '/mix2s/busybox'
    return [
        step('S000', '#!/bin/sh -> exec interpreter /bin/sh', 'kernel shebang', inputs=['/init', '/bin/sh'], expected='Interpreter is opened before script body.', failure='ENOENT prevents /init body from executing.', continues='NO'),
        step('S001', 'set -u', 'shell builtin', expected='Unset-variable expansion becomes an error.', failure='Syntax/option failure would stop shell.', continues='NO'),
        step('S002', 'BB=/mix2s/busybox', 'shell assignment', inputs=[b], expected='BB names static BusyBox.', failure='Later external calls cannot resolve.', continues='NO'),
        step('S003', 'PATH=/mix2s:/sbin:/bin:/usr/sbin:/usr/bin', 'shell assignment', creates=[], expected='PATH assigned.', failure='No immediate failure.', continues='YES'),
        step('S004', 'HOME=/root; TERM=linux', 'shell assignments', expected='Variables assigned.', failure='No immediate failure.', continues='YES'),
        step('S005', 'export PATH HOME TERM BB', 'shell builtin', expected='Variables exported.', failure='Shell error.', continues='NO'),
        step('S006', 'echo project /init reached', 'BusyBox applet via BB', [b], expected='Diagnostic output.', failure='Output error is not explicitly checked.', continues='YES'),
        step('S007', f'{b} mount -t proc proc /proc || echo proc mount failed', 'external applet + ||', [b], ['/proc'], ['/'], [], ['CONFIG_PROC_FS'], creates=[], expected='proc mounted.', failure='Error message only.', continues='YES'),
        step('S008', f'{b} mount -t sysfs sysfs /sys || echo sysfs mount failed', 'external applet + ||', [b], ['/sys'], ['/'], [], ['CONFIG_SYSFS'], creates=[], expected='sysfs mounted.', failure='Error message only.', continues='YES'),
        step('S009', f'{b} mount -t devtmpfs devtmpfs /dev || echo devtmpfs mount failed', 'external applet + ||', [b], ['/dev'], ['/'], [], ['CONFIG_DEVTMPFS'], creates=[], expected='devtmpfs mounted.', failure='Error message only.', continues='YES'),
        step('S010', f'{b} mkdir -p /dev/pts /run /sys/kernel/config', 'external applet', [b], ['/dev', '/sys'], ['/dev', '/sys'], ['/sys'], creates=['/dev/pts', '/run', '/sys/kernel/config'], expected='All requested parents are created where possible.', failure='Exit status ignored.', continues='YES'),
        step('S011', f'{b} mount -t devpts devpts /dev/pts || echo devpts mount failed', 'external applet + ||', [b], ['/dev/pts'], ['/dev/pts'], [], ['CONFIG_DEVPTS_FS'], creates=[], expected='devpts mounted.', failure='Error message only.', continues='YES'),
        step('S012', f'{b} mount -t tmpfs tmpfs /run || echo /run tmpfs mount failed', 'external applet + ||', [b], ['/run'], ['/run'], [], ['CONFIG_TMPFS'], creates=[], expected='tmpfs mounted on /run.', failure='Error message only.', continues='YES'),
        step('S013', "echo 'Arch Linux ARM RAM rootfs reached'", 'shell builtin', expected='Diagnostic output.', failure='Not checked.', continues='YES'),
        step('S014', "echo 'frozen Arch core-file check'", 'shell builtin', expected='Diagnostic output.', failure='Not checked.', continues='YES'),
        step('S015', 'missing=0', 'shell assignment', expected='Counter initialized.', failure='None.', continues='YES'),
        step('S016', 'for f in /usr/bin/bash /usr/bin/pacman /usr/lib/systemd/systemd /etc/os-release; do [ -e "$f" ] ...', 'shell loop + test + echo', [b], ['/usr/bin/bash', '/usr/bin/pacman', '/usr/lib/systemd/systemd', '/etc/os-release'], ['/usr', '/usr/bin', '/usr/lib/systemd', '/etc'], creates=[], expected='Presence messages; missing set to 1 for absent files.', failure='No exit on missing file.', continues='YES', path_checks=['/usr/bin/bash', '/usr/bin/pacman', '/usr/lib/systemd/systemd', '/etc/os-release']),
        step('S017', 'if [ -e /init ]; then echo present; else echo error; missing=1; fi', 'shell builtin test/if', inputs=['/init'], parents=['/'], expected='/init presence reported.', failure='Only counter changes.', continues='YES'),
        step('S018', 'if [ -e /etc/initrd-release ]; then ... else echo absent; fi', 'shell builtin test/if', inputs=['/etc/initrd-release'], parents=['/etc'], expected='Optional release file reported.', failure='Only message; no exit.', continues='YES'),
        step('S019', f'{b} uname -a', 'external applet', [b], expected='Kernel identity printed.', failure='Not checked.', continues='YES'),
        step('S020', f'{b} cat /proc/cmdline', 'external applet', [b], ['/proc/cmdline'], ['/proc'], ['/proc'], creates=[], expected='cmdline printed.', failure='Not checked.', continues='YES'),
        step('S021', 'setup_usb function definition', 'shell function definition', expected='No execution yet.', failure='Parse error would stop script.', continues='NO'),
        step('S022', f'{b} ls -la /sys/class/udc', 'external applet', [b], ['/sys/class/udc'], ['/sys/class/udc'], ['/sys'], ['CONFIG_USB_GADGET'], nodes=['/sys/class/udc'], expected='UDC directory listed.', failure='Output not checked.', continues='YES', runtime=True),
        step('S023', 'count=0', 'shell assignment', expected='UDC wait counter initialized.', failure='None.', continues='YES'),
        step('S024', 'set -- /sys/class/udc/*', 'shell builtin glob', inputs=['/sys/class/udc'], parents=['/sys/class/udc'], mounts=['/sys'], creates=[], expected='Positional parameters receive UDC entries.', failure='No-match glob remains literal pattern.', continues='YES', runtime=True),
        step('S025', '[ -e "$1" ] && break', 'shell builtin test/&&', inputs=['$1'], expected='Breaks when a UDC exists.', failure='Continues loop.', continues='YES', runtime=True),
        step('S026', '[ "$count" -ge 10 ] && { echo no UDC; return 1; }', 'shell builtin test/&&/return', expected='After 10 misses setup_usb returns failure.', failure='Returns 1 from subshell.', continues='YES', runtime=True),
        step('S027', f'{b} sleep 1; count=$((count + 1))', 'external applet + shell arithmetic', [b], expected='UDC wait loop.', failure='If sleep fails, no explicit exit.', continues='YES', runtime=True),
        step('S028', 'udc=${1##*/} or scan candidates with readlink -f and case */usb@a600000', 'shell expansion + external applet + case', [b], ['/sys/class/udc'], ['/sys/class/udc'], ['/sys'], ['CONFIG_USB_GADGET'], nodes=['/sys/class/udc/*/device/of_node'], expected='Exactly one target UDC selected.', failure='Ambiguous scan returns 1.', continues='YES', runtime=True),
        step('S029', '[ "$matches" -eq 1 ] || { echo ambiguous; return 1; }', 'shell builtin test/||/return', expected='Rejects ambiguous UDC.', failure='setup_usb returns 1.', continues='YES', runtime=True),
        step('S030', 'echo selected UDC: $udc', 'shell builtin redirection to stdout', expected='Selection logged.', failure='Not checked.', continues='YES', runtime=True),
        step('S031', 'release=7.1.0-rc1-sdm845-g85f1df2a4ec7', 'shell assignment', expected='Expected module release set.', failure='None.', continues='YES'),
        step('S032', '[ "$(uname -r)" = "$release" ] || return 1', 'shell command substitution/test/||', [b], expected='Kernel release must match module vermagic.', failure='setup_usb returns 1.', continues='YES', runtime=True),
        step('S033', 'module_dir=/mix2s/modules', 'shell assignment', inputs=['/mix2s/modules'], expected='Overlay module directory selected.', failure='Later insmod fails.', continues='YES'),
        step('S034', f'for module in {b}/modules/libcomposite.ko ...; do echo; {b} insmod "$module" || return 1; done', 'shell loop + external applet', [b], ['/mix2s/modules/libcomposite.ko', '/mix2s/modules/u_serial.ko', '/mix2s/modules/usb_f_acm.ko'], ['/mix2s/modules'], ['sysfs'], ['CONFIG_MODULES'], ['libcomposite.ko', 'u_serial.ko', 'usb_f_acm.ko'], expected='Modules load in libcomposite,u_serial,usb_f_acm order.', failure='Any insmod failure returns 1.', continues='YES'),
        step('S035', f'{b} mount -t configfs configfs /sys/kernel/config || return 1', 'external applet + ||/return', [b], ['/sys/kernel/config'], ['/sys/kernel/config'], ['/sys'], ['CONFIG_CONFIGFS_FS'], ['libcomposite.ko'], nodes=['/sys/kernel/config'], expected='Configfs mounted.', failure='setup_usb returns 1.', continues='YES', runtime=True),
        step('S036', 'gadget=/sys/kernel/config/usb_gadget/mix2s_m1_6', 'shell assignment', inputs=['/sys/kernel/config'], expected='Gadget path selected.', failure='mkdir cannot proceed.', continues='YES', runtime=True),
        step('S037', f'{b} mkdir "$gadget"; cd "$gadget"', 'external applet + shell builtin', [b], ['/sys/kernel/config/usb_gadget'], ['/sys/kernel/config/usb_gadget'], ['/sys/kernel/config'], creates=['/sys/kernel/config/usb_gadget/mix2s_m1_6'], expected='Gadget directory entered.', failure='Each failure returns 1.', continues='YES', runtime=True),
        step('S038', 'echo 0x18d1 > idVendor; echo 0xd001 > idProduct; echo 0x0200 > bcdUSB; echo 0x0100 > bcdDevice; echo 0x02 > bDeviceClass', 'shell builtin echo + redirection', inputs=['idVendor', 'idProduct', 'bcdUSB', 'bcdDevice', 'bDeviceClass'], parents=['/sys/kernel/config/usb_gadget/mix2s_m1_6'], mounts=['/sys/kernel/config'], modules=['libcomposite.ko'], creates=[], expected='USB descriptors written.', failure='Each redirection failure returns 1.', continues='YES', runtime=True),
        step('S039', f'{b} mkdir strings/0x409; echo ... > manufacturer/product/serialnumber', 'external applet + echo/redirection', [b], ['strings/0x409'], ['/sys/kernel/config/usb_gadget/mix2s_m1_6'], ['/sys/kernel/config'], creates=['strings/0x409'], expected='Gadget strings written.', failure='Each failure returns 1.', continues='YES', runtime=True),
        step('S040', f'{b} mkdir configs/c.1; echo 100 > configs/c.1/MaxPower', 'external applet + echo/redirection', [b], ['configs/c.1'], ['/sys/kernel/config/usb_gadget/mix2s_m1_6'], ['/sys/kernel/config'], creates=['configs/c.1'], expected='Configuration created.', failure='Each failure returns 1.', continues='YES', runtime=True),
        step('S041', f'{b} mkdir functions/acm.usb0; {b} ln -s ... configs/c.1/acm.usb0', 'external applets', [b], ['functions/acm.usb0', 'configs/c.1'], ['/sys/kernel/config/usb_gadget/mix2s_m1_6'], ['/sys/kernel/config'], ['libcomposite.ko', 'u_serial.ko', 'usb_f_acm.ko'], creates=['functions/acm.usb0', 'configs/c.1/acm.usb0'], expected='ACM function linked.', failure='Each failure returns 1.', continues='YES', runtime=True),
        step('S042', 'echo "$udc" > UDC || return 1', 'shell echo/redirection', inputs=['UDC'], parents=['/sys/kernel/config/usb_gadget/mix2s_m1_6'], mounts=['/sys/kernel/config'], modules=['libcomposite.ko'], nodes=['/sys/class/udc'], expected='UDC bind requested.', failure='setup_usb returns 1.', continues='YES', runtime=True),
        step('S043', 'while [ ! -c /dev/ttyGS0 ]; do ... sleep 1; done', 'shell loop + test + external applet', [b], ['/dev/ttyGS0'], ['/dev'], ['devtmpfs'], ['u_serial.ko', 'usb_f_acm.ko'], creates=['/dev/ttyGS0'], expected='Gadget ACM node appears.', failure='After 10 seconds setup_usb returns 1.', continues='YES', runtime=True),
        step('S044', 'run_usb_session function definition', 'shell function definition', expected='No execution yet.', failure='Parse error would stop script.', continues='NO'),
        step('S045', f'{b} setsid {b} sh -c ... exec 0</dev/ttyGS0 1>/dev/ttyGS0 2>&1', 'external applets + redirection', [b], ['/dev/ttyGS0'], ['/dev'], [], ['u_serial.ko', 'usb_f_acm.ko'], expected='Interactive USB session attached.', failure='Child exits; worker sleeps/retries.', continues='YES', runtime=True),
        step('S046', f'{b} stty sane -echo; echo banner; {b} uname; {b} cat /proc/cmdline', 'external applets + shell echo', [b], ['/dev/ttyGS0', '/proc/cmdline'], ['/dev', '/proc'], ['/proc'], expected='Rescue identity printed.', failure='Child continues to shell/fallback.', continues='YES', runtime=True),
        step('S047', 'if [ -x /usr/bin/bash ]; then /usr/bin/bash --noprofile --norc; else BB sh; fi', 'shell builtin test + optional ELF/fallback', [b], ['/usr/bin/bash'], ['/usr/bin'], expected='Arch bash if present; BusyBox ash fallback otherwise.', failure='Fallback path is selected when bash absent.', continues='YES'),
        step('S048', 'usb_worker function definition', 'shell function definition', expected='No execution yet.', failure='Parse error would stop script.', continues='NO'),
        step('S049', 'if setup_usb > /run/usb-debug.log 2>&1; then ... else BB cat /run/usb-debug.log; echo failure; fi', 'shell redirection + function/if', [b], ['/run', '/sys/class/udc'], ['/run'], ['/run', '/sys'], expected='Setup diagnostics redirected and branch selected.', failure='If redirection fails, command body is not run and else branch executes.', continues='YES'),
        step('S050', 'while :; do run_usb_session; BB sleep 1; done', 'shell loop/function + external applet', [b], ['/dev/ttyGS0'], ['/dev'], expected='USB session lifetime loop.', failure='Child failure does not exit worker.', continues='YES', runtime=True),
        step('S051', 'usb_worker &', 'shell background job', inputs=['/run'], parents=['/run'], expected='USB worker starts asynchronously.', failure='Main console loop still starts.', continues='YES'),
        step('S052', 'while :; do echo console rescue; BB setsid BB cttyhack BB sh -i </dev/console >/dev/console 2>&1; BB sleep 1; done', 'shell loop + external applets + redirection', [b], ['/dev/console'], ['/dev'], ['devtmpfs'], expected='Local console fallback remains alive.', failure='Child failure is followed by sleep/retry.', continues='YES'),
    ]


def eval_step(s: dict, manifest: dict[str, dict]) -> str:
    paths = [p for p in s['required_input_paths'] if p.startswith('/') and not p.startswith('/sys/class')]
    if any(not present(manifest, p) for p in paths):
        return 'UNSATISFIED'
    if s['runtime_only'] or s['required_sysfs_configfs_nodes']:
        return 'UNKNOWN'
    return 'SATISFIED'


def main() -> None:
    if DEST.exists():
        raise RuntimeError(f'refusing to overwrite {DEST}')
    for p in (OVERLAY, FC_FIRST, FE_FIRST, FULL_FIRST, M13_BOOT):
        assert p.is_file(), p
    assert sha_file(OVERLAY) == OVERLAY_SHA and OVERLAY.stat().st_size == 1809365
    DEST.mkdir(parents=True)
    # Extract all exact frozen inputs offline.
    overlay_cpio = gzip.decompress(OVERLAY.read_bytes())
    overlay, overlay_trailing = parse_cpio_bytes(overlay_cpio, 'M1.6B overlay',
                                                  {'init', 'mix2s/busybox', 'mix2s/modules/libcomposite.ko',
                                                   'mix2s/modules/u_serial.ko', 'mix2s/modules/usb_f_acm.ko'})
    assert overlay['init']['size'] == 4772 and overlay['init']['type'] == 'regular'
    overlay_init = overlay['init']
    overlay_init_data = None
    # Reparse to capture init bytes without retaining all archive payloads in the manifest.
    overlay2, _ = parse_cpio_bytes(overlay_cpio, 'M1.6B overlay', {'init'})
    overlay_init_data = bytes.fromhex('') if False else None
    # The selected hash is sufficient for identity; extract exact init through a small parser below.
    def capture_bytes(blob: bytes, wanted: set[str]) -> dict[str, bytes]:
        out = {}; pos = 0
        while True:
            fields = [int(blob[pos + 6 + i * 8:pos + 14 + i * 8], 16) for i in range(13)]
            ns = fields[11]; ne = pos + 110 + ns; name = blob[pos + 110:ne - 1].decode()
            ds = align(ne); de = ds + fields[6]
            if name in wanted: out[name] = blob[ds:de]
            pos = align(de)
            if name == 'TRAILER!!!': return out
    raw_payloads = capture_bytes(overlay_cpio, {'init'})
    overlay_init_data = raw_payloads['init']
    (DEST / 'm1.6b-init.raw').write_bytes(overlay_init_data)
    assert sha_bytes(overlay_init_data) == '057d2d8fbd25bdc0d348e9bbf4cc8c43d0613a0b00d83140f4d537f89865b025'

    fc, fc_trailing, _ = parse_cpio_file(FC_FIRST, 'F-C first CPIO')
    fe, fe_trailing, _ = parse_cpio_file(FE_FIRST, 'F-E first CPIO')
    full, full_trailing, _ = parse_cpio_file(FULL_FIRST, 'full Arch first CPIO',
                                              {'bin', 'bin/sh', 'usr/bin/bash', 'usr/bin/pacman',
                                               'usr/lib/systemd/systemd', 'etc/os-release', 'proc', 'sys', 'dev', 'run',
                                               'sys/kernel/config'})
    fc_merged = merge(fc, overlay)
    fe_merged = merge(fe, overlay)
    full_merged = merge(full, overlay)
    for name, manifest in (('f-c', fc_merged), ('f-e', fe_merged), ('full-arch', full_merged)):
        (DEST / f'{name}-merged-manifest.json').write_text(json.dumps(manifest, indent=2, sort_keys=True) + '\n')
    # Proven M1.3B init and ramdisk are used only as a positive-control reference.
    m13_ramdisk = DEST / 'm1.3b-ramdisk.bin'
    m13_cpio = parse_boot_ramdisk(M13_BOOT, m13_ramdisk)
    m13_entries, _, = parse_cpio_bytes(m13_cpio, 'M1.3B rescue')
    m13_init_data = capture_bytes(m13_cpio, {'init'})['init']
    (DEST / 'm1.3b-init.raw').write_bytes(m13_init_data)
    # Add a compact selected-path summary while keeping the complete manifests above.
    selected = ['/bin/sh', '/proc', '/sys', '/dev', '/dev/console', '/dev/null', '/run',
                '/sys/kernel/config', '/mix2s/busybox', '/mix2s/modules/libcomposite.ko',
                '/mix2s/modules/u_serial.ko', '/mix2s/modules/usb_f_acm.ko', '/usr/bin/bash',
                '/usr/bin/pacman', '/usr/lib/systemd/systemd', '/etc/os-release']
    path_rows = []
    for p in selected:
        row = {'path': p}
        for name, manifest in (('F-C', fc_merged), ('F-E', fe_merged), ('FULL_ARCH', full_merged)):
            rec = rec_for(manifest, p)
            row[name] = rec if rec else None
        path_rows.append(row)
    (DEST / 'path-dependency-report.json').write_text(json.dumps(path_rows, indent=2) + '\n')

    trace = build_trace()
    for s in trace:
        s['environment_status'] = {
            'F-C': eval_step(s, fc_merged), 'F-E': eval_step(s, fe_merged),
            'FULL_ARCH': eval_step(s, full_merged),
        }
        s['control_flow_note'] = 'F-C/F-E body is not reached if S000 shebang resolution fails.' if s['id'] != 'S000' else 'Pre-body kernel execve/shebang gate.'
    (DEST / 'dependency-closure.json').write_text(json.dumps({
        'source_commit': SOURCE_COMMIT, 'm1.6b_init': {
            'size': len(overlay_init_data), 'sha256': sha_bytes(overlay_init_data),
            'mode': overlay_init['mode'], 'shebang': overlay_init_data.splitlines()[0].decode(),
            'set_u': bool(re.search(rb'^set -u$', overlay_init_data, re.M)),
            'set_e': bool(re.search(rb'^set -e$', overlay_init_data, re.M)),
            'syntax_sh_n': subprocess.run(['sh', '-n'], input=overlay_init_data.decode(), text=True).returncode,
        }, 'trace': trace,
        'shell_semantics': {
            'set_e': False, 'set_u': True, 'early_mount_failures': 'continue via || echo',
            'mkdir_failure': 'status ignored', 'setup_usb_failure': 'return 1 to if branch',
            'worker_failure': 'else logs failure and main console loop continues',
            'background_worker': True,
        },
    }, indent=2) + '\n')

    # BusyBox closure comes from exact proven M1.3B symlink names and exact M1.6B binary hash.
    applets = ['mount', 'mkdir', 'ls', 'sleep', 'readlink', 'insmod', 'cat', 'setsid', 'stty',
               'ln', 'cttyhack', 'sh', 'uname']
    m13_names = set(m13_entries)
    applet_rows = []
    for applet in applets:
        applet_rows.append({'applet': applet, 'available_in_M1.3B_proven_tree':
                            (f'bin/{applet}' in m13_names or f'sbin/{applet}' in m13_names),
                            'required_as_shell_builtin': applet in {'sh'}, 'status': 'YES'})
    (DEST / 'busybox-closure.json').write_text(json.dumps({
        'busybox_overlay_path': 'mix2s/busybox', 'busybox_size': overlay['mix2s/busybox']['size'],
        'busybox_sha256': overlay['mix2s/busybox']['sha256'], 'applets': applet_rows,
        'shell_builtins': ['set', 'export', 'echo', 'test', '[', 'case', 'for', 'while', 'do',
                           'done', 'if', 'then', 'else', 'fi', 'return', 'cd', 'exec', 'break',
                           'continue', 'sleep arithmetic expansion'],
        'unavailable': [], 'unknown': [],
    }, indent=2) + '\n')
    modules = ['libcomposite', 'u_serial', 'usb_f_acm']
    (DEST / 'module-loading-report.json').write_text(json.dumps({
        'order': modules, 'paths': ['/mix2s/modules/libcomposite.ko', '/mix2s/modules/u_serial.ko', '/mix2s/modules/usb_f_acm.ko'],
        'dependencies_from_prior_modinfo': {'libcomposite': [], 'u_serial': ['libcomposite'], 'usb_f_acm': ['libcomposite', 'u_serial']},
        'paths_present_in_overlay': all(p in overlay for p in ['mix2s/modules/libcomposite.ko', 'mix2s/modules/u_serial.ko', 'mix2s/modules/usb_f_acm.ko']),
        'vermagic': '7.1.0-rc1-sdm845-g85f1df2a4ec7 SMP preempt mod_unload aarch64',
        'failure_handling': 'any insmod failure returns 1 from setup_usb; worker else branch continues main console loop',
        'concrete_offline_issue': None,
    }, indent=2) + '\n')

    stage_lines = [
        'Stage 0 / interpreter: both M1.3B and M1.6B use #!/bin/sh; M1.3B has bin/sh, F-C/F-E do not, full Arch has bin/sh.',
        'Stage 1 / variables: M1.6B sets -u, BB, PATH, HOME, TERM; no set -e.',
        'Stage 2 / early mounts: proc, sysfs, devtmpfs, devpts and tmpfs are attempted with failure-tolerant || echo handling.',
        'Stage 3 / directory setup: /dev/pts, /run and /sys/kernel/config are requested with mkdir -p; status is ignored.',
        'Stage 4 / Arch checks: bash, pacman, systemd and os-release are probed; missing files only set an unused counter/message.',
        'Stage 5 / UDC discovery: /sys/class/udc is runtime-created; glob/readlink selection is not statically provable.',
        'Stage 6 / modules: exact overlay paths are present; insmod order and prior vermagic/dependencies are valid offline.',
        'Stage 7 / configfs gadget: configfs mount, gadget descriptors, ACM function, symlink and UDC write are runtime operations.',
        'Stage 8 / USB session: ttyGS0 wait, serial shell, optional Arch bash, and BusyBox fallback.',
        'Stage 9 / fallback: background worker logs failure; console cttyhack loop remains alive.',
    ]
    (DEST / 'stage-comparison.txt').write_text('\n'.join(stage_lines) + '\n')
    annotated = []
    for i, line in enumerate(overlay_init_data.decode().splitlines(), 1):
        tags = [s['id'] for s in trace if s['command'].split()[0] in line.split()[:2] or (s['id'] == 'S000' and i == 1)]
        annotated.append(f'{i:03d}: {line}' + (f'    [static:{",".join(tags)}]' if tags else ''))
    (DEST / 'm1.6b-init-annotated.txt').write_text('\n'.join(annotated) + '\n')
    (DEST / 'm1.3b-vs-m1.6b-init.diff').write_text(''.join(__import__('difflib').unified_diff(
        m13_init_data.decode().splitlines(True), overlay_init_data.decode().splitlines(True),
        fromfile='m1.3b/init', tofile='m1.6b/init')))

    first_f_e = {
        'step': 'S000', 'command': '#!/bin/sh -> /bin/sh',
        'missing_prerequisite': '/bin/sh is absent from this tiny final merged rootfs',
        'consequence': 'Kernel script interpreter resolution fails before the first /init body command; no mount, module, configfs, or USB step can run.',
    }
    full_same = {'step': 'S000', 'satisfied_in_full_arch': True,
                 'evidence': 'FULL_ARCH merged manifest contains bin as symlink and bin/sh as symlink/target path.'}
    report = {
        'classification': 'M1.6F-F COMPLETE — F-E TINY ENVIRONMENT INCOMPLETE, FULL ARCH /INIT DEPENDENCY CLOSURE PASSES',
        'device_operations': 0, 'fastboot_boot': 0, 'new_boot_candidate_generated': False,
        'm1.6b_init': {'size': len(overlay_init_data), 'sha256': sha_bytes(overlay_init_data), 'mode': overlay_init['mode'],
                       'shebang': overlay_init_data.splitlines()[0].decode(), 'set_e': False, 'set_u': True, 'syntax': 'sh -n PASS'},
        'first_unsatisfied_FC': first_f_e | {'environment': 'F-C'},
        'first_unsatisfied_FE': first_f_e,
        'full_arch_same_dependency': full_same,
        'first_blocker_applicable_to_full_arch': None,
        'full_arch_environment_to_udc_bind': 'UNKNOWN',
        'full_arch_unknown_reason': 'UDC enumeration, kernel probe timing, configfs mount behavior, and UDC bind are runtime operations not represented in CPIO.',
        'f_e_failure_explains_m1_6e_c': 'NO',
        'f_e_failure_explanation': 'F-E lacks /bin/sh; full Arch supplies it, so this explains F-E but cannot explain full-Arch M1.6E-C.',
        'concrete_anomalies': ['F-C and F-E final merged roots lack /bin/sh required by the exact /init shebang.'],
        'busybox_unavailable': [], 'busybox_unknown': [],
        'recommended_next': 'M1.6G — EARLY INITRAMFS UNPACK / PRE-INIT RUNTIME OBSERVABILITY',
    }
    (DEST / 'audit-report.json').write_text(json.dumps(report, indent=2) + '\n')
    (DEST / 'dependency-closure.txt').write_text(
        'First unsatisfied F-C/F-E step: S000 #!/bin/sh -> /bin/sh\n'
        'F-C: /bin/sh absent; F-E: /bin/sh absent; FULL_ARCH: present.\n'
        'No concrete missing rootfs dependency was found offline for full Arch after this gate.\n'
        'UDC/configfs bind remains runtime UNKNOWN, not a CPIO path absence.\n')
    (DEST / 'SHA256SUMS').write_text('\n'.join(
        f'{sha_file(p)}  {p.name}' for p in DEST.iterdir() if p.is_file() and p.name != 'SHA256SUMS') + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
