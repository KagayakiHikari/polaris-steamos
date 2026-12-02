#!/usr/bin/env python3
"""Read-only Steam graphics-provider readiness audit; never executes guest ELF files."""
import argparse
import json
import os
import re
import subprocess
from pathlib import Path

ARCHES = {
    "i386-linux-gnu": ("ELF32", "Intel 80386", "lib/ld-linux.so.2", ["usr/lib/i386-linux-gnu", "lib/i386-linux-gnu", "usr/lib32", "lib"]),
    "x86_64-linux-gnu": ("ELF64", "Advanced Micro Devices X86-64", "lib64/ld-linux-x86-64.so.2", ["usr/lib/x86_64-linux-gnu", "lib/x86_64-linux-gnu", "usr/lib64", "lib64"]),
}


def guest_resolve(root: Path, guest_path: str):
    """Resolve paths in guest-root namespace, including absolute symlink targets."""
    pending = list(Path(guest_path.lstrip('/')).parts)
    stack, hops = [], 0
    while pending:
        part = pending.pop(0)
        if part in ('', '.'):
            continue
        if part == '..':
            if not stack:
                return None
            stack.pop()
            continue
        candidate = root.joinpath(*stack, part)
        if candidate.is_symlink():
            hops += 1
            if hops > 40:
                return None
            target = os.readlink(candidate)
            if target.startswith('/'):
                stack = []
            pending = list(Path(target.lstrip('/')).parts) + pending
        else:
            stack.append(part)
    result = root.joinpath(*stack)
    try:
        result.relative_to(root)
    except ValueError:
        return None
    return result if result.exists() else None


def elf_info(path, readelf):
    env = os.environ.copy()
    env['LC_ALL'] = 'C'
    try:
        p = subprocess.run([readelf, '-h', '-d', str(path)], text=True, capture_output=True, env=env, timeout=15)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return None, [], f"readelf failed: {exc}"
    if p.returncode:
        return None, [], p.stderr.strip() or f"readelf exited {p.returncode}"
    cls = re.search(r'^\s*Class:\s*(\S+)', p.stdout, re.M)
    machine = re.search(r'^\s*Machine:\s*(.+)$', p.stdout, re.M)
    needed = re.findall(r'\(NEEDED\).*?\[([^]]+)\]', p.stdout)
    if not cls or not machine:
        return None, needed, 'ELF class or machine missing from readelf output'
    return (cls.group(1), machine.group(1).strip()), needed, None


def validate_driver_soname(value):
    if not value or value in ('.', '..') or '/' in value or '\\' in value or Path(value).name != value:
        raise ValueError('driver SONAME must be a single filename, not a path')
    return value


def audit(root, readelf='readelf', driver_soname='libvulkan_freedreno.so'):
    driver_soname = validate_driver_soname(driver_soname)
    root = Path(root).absolute()
    out = {
        "scope": "readiness/preflight",
        "provider_protocol": "steam-runtime-graphics-provider.json section 5, format v0 layout requirements",
        "root": str(root), "driver_soname": driver_soname, "checks": {}, "architectures": {}, "symlinks": [],
        "blockers": [], "warnings": [],
        "limitations": [
            "DT_NEEDED closure is resolved against conventional guest multiarch/default library directories; ld.so.cache contents are presence-checked but not decoded.",
            "Static ELF dependency presence does not establish Vulkan runtime operation, GPU access, driver compatibility, or device/game readiness.",
        ],
    }
    for path in ('etc/ld.so.cache', 'sbin/ldconfig', 'usr/lib'):
        resolved = guest_resolve(root, '/' + path)
        out['checks'][path] = {"present": bool(resolved), "resolved_guest_path": '/' + str(resolved.relative_to(root)) if resolved else None}
        if not resolved:
            out['blockers'].append({"kind": "required_path_missing", "path": '/' + path})
    # Report root layout symlinks that are absolute or dangling; dangling optional links are warnings.
    for base, dirs, files in os.walk(root, followlinks=False):
        for name in dirs + files:
            p = Path(base) / name
            if not p.is_symlink():
                continue
            rel = '/' + p.relative_to(root).as_posix()
            target = os.readlink(p)
            resolved = guest_resolve(root, rel)
            if len(p.relative_to(root).parts) == 1 and (target.startswith('/') or not resolved):
                entry = {"path": rel, "target": target, "resolves_inside_root": bool(resolved), "resolved_guest_path": '/' + str(resolved.relative_to(root)) if resolved else None}
                out['symlinks'].append(entry)
                if not resolved:
                    out['warnings'].append({"kind": "dangling_optional_root_symlink", **entry})
    for arch, (cls, machine, interp, libdirs) in ARCHES.items():
        item = {"expected_class": cls, "expected_machine": machine, "interpreter": interp,
                "interpreter_present": False, "targets": {}, "closure_missing": []}
        interpreter = guest_resolve(root, '/' + interp)
        item['interpreter_present'] = bool(interpreter)
        if not interpreter:
            out['blockers'].append({"kind": "required_interpreter_missing", "architecture": arch, "path": '/' + interp})
        else:
            ident, _, err = elf_info(interpreter, readelf)
            item['interpreter_elf'] = {"class": ident[0] if ident else None, "machine": ident[1] if ident else None, "error": err}
            if err or ident != (cls, machine):
                out['blockers'].append({"kind": "interpreter_elf_invalid", "architecture": arch, "path": '/' + interp, "actual": ident, "error": err})
        for filename in ('libvulkan.so.1', driver_soname):
            rel = libdirs[0] + '/' + filename
            f = guest_resolve(root, '/' + rel)
            target = {"path": '/' + rel, "present": bool(f), "elf_class": None, "machine": None, "architecture_matches": False, "needed": [], "readelf_error": None}
            item['targets'][filename] = target
            if not f:
                out['blockers'].append({"kind": "required_elf_missing", "architecture": arch, "path": '/' + rel})
                continue
            ident, needed, err = elf_info(f, readelf)
            target.update({"elf_class": ident[0] if ident else None, "machine": ident[1] if ident else None,
                           "architecture_matches": ident == (cls, machine), "needed": needed, "readelf_error": err})
            if err or ident != (cls, machine):
                out['blockers'].append({"kind": "required_elf_invalid", "architecture": arch, "path": '/' + rel, "actual": ident, "error": err})
            if filename == driver_soname and not err and ident == (cls, machine):
                seen, queue = set(), [(f, n) for n in needed]
                while queue:
                    parent, soname = queue.pop(0)
                    if soname in seen:
                        continue
                    seen.add(soname)
                    found = next((candidate for d in libdirs if (candidate := guest_resolve(root, '/' + d + '/' + soname))), None)
                    if not found:
                        missing = {"needed_by": '/' + parent.relative_to(root).as_posix(), "soname": soname}
                        item['closure_missing'].append(missing)
                        out['blockers'].append({"kind": "closure_dependency_missing", "architecture": arch, **missing})
                        continue
                    child_id, child_needed, child_err = elf_info(found, readelf)
                    if child_err or child_id != (cls, machine):
                        bad = {"needed_by": '/' + parent.relative_to(root).as_posix(), "soname": soname,
                               "reason": child_err or "wrong ELF architecture", "found": '/' + found.relative_to(root).as_posix()}
                        item['closure_missing'].append(bad)
                        out['blockers'].append({"kind": "closure_dependency_invalid", "architecture": arch, **bad})
                        continue
                    queue.extend((found, dep) for dep in child_needed)
        out['architectures'][arch] = item
    out['preflight_status'] = 'blocked' if out['blockers'] else 'ready'
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', required=True)
    parser.add_argument('--readelf', default='readelf')
    parser.add_argument('--driver-soname', default='libvulkan_freedreno.so', type=validate_driver_soname)
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    report = audit(args.root, args.readelf, args.driver_soname)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if report['blockers'] else 0


if __name__ == '__main__':
    raise SystemExit(main())

