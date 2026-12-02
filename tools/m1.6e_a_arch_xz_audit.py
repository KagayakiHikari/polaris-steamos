#!/usr/bin/env python3
"""Offline audit of the frozen M1.6C Android boot image.

Large extracted members remain in the caller-selected WSL ext4 directory.
Only the compact JSON report is intended for the Windows project tree.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import lzma
import os
import stat
import struct
from collections import Counter
from pathlib import Path


CHUNK = 1024 * 1024
EXPECTED_BOOT_SIZE = 556_646_400
EXPECTED_BOOT_SHA256 = "6f176450e0437bc2c67aa6167ce4a172240abb14c45ec64e5d4477bff5a856d5"
EXPECTED_KERNEL_SIZE = 12_098_320
EXPECTED_KERNEL_SHA256 = "48d6c199785bab24ce548e7c9337b5196aba42a1f325c353ea42559d9d65b408"
EXPECTED_RAMDISK_SIZE = 544_542_333
EXPECTED_RAMDISK_SHA256 = "4be525e7758e362ebd0239241943a1a1690fb1e6ffb8db5f56a270753b2939db"
HISTORICAL_XZ_SIZE = 542_732_968
HISTORICAL_XZ_SHA256 = "1829d4a6d68fa8f2ea9e82c7d1bdc6979b82cc172a94ee9a1acb602e019370e0"
PROVEN_RESCUE_SIZE = 1_810_674
PROVEN_RESCUE_SHA256 = "7cf368584d08d09b93cb89aeac4e9f7304839aaf1edb6da9de1f17cde9801443"


def sha256_file(path: Path, limit: int | None = None) -> str:
    h = hashlib.sha256()
    remaining = limit
    with path.open("rb") as f:
        while remaining is None or remaining:
            n = CHUNK if remaining is None else min(CHUNK, remaining)
            data = f.read(n)
            if not data:
                break
            h.update(data)
            if remaining is not None:
                remaining -= len(data)
    if remaining not in (None, 0):
        raise RuntimeError(f"short read hashing {path}: {remaining} bytes missing")
    return h.hexdigest()


def copy_region(src: Path, dst: Path, offset: int, size: int) -> str:
    if dst.exists():
        raise RuntimeError(f"refusing to overwrite existing output: {dst}")
    h = hashlib.sha256()
    remaining = size
    with src.open("rb") as inp, dst.open("xb") as out:
        inp.seek(offset)
        while remaining:
            data = inp.read(min(CHUNK, remaining))
            if not data:
                raise RuntimeError(f"short region in {src}")
            out.write(data)
            h.update(data)
            remaining -= len(data)
    return h.hexdigest()


def align(value: int, boundary: int) -> int:
    return (value + boundary - 1) // boundary * boundary


def parse_boot_image(boot: Path, work: Path) -> dict:
    with boot.open("rb") as f:
        header = f.read(4096)
    if header[:8] != b"ANDROID!":
        raise RuntimeError("boot image does not start with ANDROID!")
    kernel_size, kernel_addr, ramdisk_size, ramdisk_addr = struct.unpack_from("<4I", header, 8)
    second_size, second_addr, tags_addr, page_size, header_version, os_version = struct.unpack_from(
        "<6I", header, 24
    )
    if page_size == 0 or page_size & (page_size - 1):
        raise RuntimeError(f"invalid page size {page_size}")
    cmdline = (header[64:576] + header[608:1632]).split(b"\0", 1)[0].decode("ascii", "replace")
    kernel_offset = page_size
    ramdisk_offset = kernel_offset + align(kernel_size, page_size)
    expected_image_size = ramdisk_offset + align(ramdisk_size, page_size)
    kernel_path = work / "kernel-from-frozen-boot.bin"
    ramdisk_path = work / "ramdisk-from-frozen-boot.bin"
    kernel_hash = copy_region(boot, kernel_path, kernel_offset, kernel_size)
    ramdisk_hash = copy_region(boot, ramdisk_path, ramdisk_offset, ramdisk_size)
    result = {
        "magic": header[:8].decode("ascii"),
        "header_version": header_version,
        "page_size": page_size,
        "kernel_size": kernel_size,
        "kernel_addr": kernel_addr,
        "kernel_file_offset": kernel_offset,
        "kernel_sha256": kernel_hash,
        "ramdisk_size": ramdisk_size,
        "ramdisk_addr": ramdisk_addr,
        "ramdisk_file_offset": ramdisk_offset,
        "ramdisk_sha256": ramdisk_hash,
        "second_size": second_size,
        "second_addr": second_addr,
        "tags_addr": tags_addr,
        "os_version": os_version,
        "cmdline": cmdline,
        "expected_image_size_from_payloads": expected_image_size,
        "actual_image_size": boot.stat().st_size,
        "kernel_path": str(kernel_path),
        "ramdisk_path": str(ramdisk_path),
    }
    if kernel_size != EXPECTED_KERNEL_SIZE or kernel_hash != EXPECTED_KERNEL_SHA256:
        raise RuntimeError("frozen kernel identity mismatch")
    if ramdisk_size != EXPECTED_RAMDISK_SIZE or ramdisk_hash != EXPECTED_RAMDISK_SHA256:
        raise RuntimeError("frozen ramdisk identity mismatch")
    return result


def decompress_first_xz(ramdisk: Path, out_cpio: Path) -> dict:
    if out_cpio.exists():
        raise RuntimeError(f"refusing to overwrite existing output: {out_cpio}")
    dec = lzma.LZMADecompressor(format=lzma.FORMAT_XZ)
    total_fed = 0
    out_size = 0
    out_hash = hashlib.sha256()
    unused = b""
    with ramdisk.open("rb") as inp, out_cpio.open("xb") as out:
        while not dec.eof:
            data = inp.read(CHUNK)
            if not data:
                raise RuntimeError("EOF before XZ stream end")
            total_fed += len(data)
            produced = dec.decompress(data, max_length=8 * CHUNK)
            while True:
                if produced:
                    out.write(produced)
                    out_hash.update(produced)
                    out_size += len(produced)
                if dec.eof or dec.needs_input:
                    break
                produced = dec.decompress(b"", max_length=8 * CHUNK)
        unused = dec.unused_data
    consumed = total_fed - len(unused)
    with ramdisk.open("rb") as f:
        f.seek(consumed)
        following = f.read(64)
    nul_count = 0
    while nul_count < len(following) and following[nul_count] == 0:
        nul_count += 1
    next_offset = consumed + nul_count
    return {
        "start": 0,
        "magic_hex": ramdisk.read_bytes()[:6].hex(" ") if ramdisk.stat().st_size < CHUNK else None,
        "total_fed": total_fed,
        "unused_in_last_chunk": len(unused),
        "consumed": consumed,
        "decompressed_size": out_size,
        "decompressed_sha256": out_hash.hexdigest(),
        "following_64_hex": following.hex(" "),
        "padding_nuls": nul_count,
        "next_nonzero_offset": next_offset,
        "next_magic_hex": following[nul_count:nul_count + 6].hex(" "),
        "cpio_path": str(out_cpio),
    }


def extract_members(ramdisk: Path, work: Path, xz_info: dict) -> dict:
    xz_path = work / "first-member.cpio.xz"
    second_path = work / "second-member.cpio.gz"
    xz_hash = copy_region(ramdisk, xz_path, 0, xz_info["consumed"])
    second_offset = xz_info["next_nonzero_offset"]
    second_size = ramdisk.stat().st_size - second_offset
    second_hash = copy_region(ramdisk, second_path, second_offset, second_size)
    return {
        "xz_path": str(xz_path),
        "xz_size": xz_info["consumed"],
        "xz_sha256": xz_hash,
        "xz_matches_historical_reference": (
            xz_info["consumed"] == HISTORICAL_XZ_SIZE and xz_hash == HISTORICAL_XZ_SHA256
        ),
        "second_path": str(second_path),
        "second_offset": second_offset,
        "second_size": second_size,
        "second_sha256": second_hash,
        "second_matches_proven_m1_3b": (
            second_size == PROVEN_RESCUE_SIZE and second_hash == PROVEN_RESCUE_SHA256
        ),
    }


def decompress_gzip(src: Path, dst: Path) -> dict:
    if dst.exists():
        raise RuntimeError(f"refusing to overwrite existing output: {dst}")
    h = hashlib.sha256()
    size = 0
    with gzip.open(src, "rb") as inp, dst.open("xb") as out:
        while True:
            data = inp.read(CHUNK)
            if not data:
                break
            out.write(data)
            h.update(data)
            size += len(data)
    return {"path": str(dst), "size": size, "sha256": h.hexdigest()}


def normalize_name(name: str) -> str:
    while name.startswith("./"):
        name = name[2:]
    return name.lstrip("/")


def audit_newc(path: Path) -> tuple[dict, dict[str, dict]]:
    entries: dict[str, dict] = {}
    counts = Counter()
    largest: list[tuple[int, str]] = []
    regular_logical = 0
    regular_page_rounded = 0
    offset = 0
    trailer_offset = None
    first_error = None
    with path.open("rb") as f:
        while True:
            start = offset
            header = f.read(110)
            if len(header) != 110:
                first_error = {"offset": start, "reason": f"truncated header ({len(header)} bytes)"}
                break
            offset += 110
            magic = header[:6]
            if magic not in (b"070701", b"070702"):
                first_error = {"offset": start, "reason": f"invalid newc magic {magic!r}"}
                break
            try:
                fields = [int(header[6 + i * 8:14 + i * 8], 16) for i in range(13)]
            except ValueError:
                first_error = {"offset": start, "reason": "non-hex newc header field"}
                break
            ino, mode, uid, gid, nlink, mtime, filesize, devmaj, devmin, rdevmaj, rdevmin, namesize, check = fields
            if namesize < 1 or namesize > 1_048_576:
                first_error = {"offset": start, "reason": f"invalid namesize {namesize}"}
                break
            name_bytes = f.read(namesize)
            if len(name_bytes) != namesize:
                first_error = {"offset": offset, "reason": "truncated name"}
                break
            offset += namesize
            if name_bytes[-1:] != b"\0":
                first_error = {"offset": start, "reason": "name is not NUL terminated"}
                break
            name = name_bytes[:-1].decode("utf-8", "surrogateescape")
            name_pad = (-offset) & 3
            pad = f.read(name_pad)
            if len(pad) != name_pad or any(pad):
                first_error = {"offset": offset, "reason": "invalid/truncated name padding"}
                break
            offset += name_pad
            data_offset = offset
            f.seek(filesize, os.SEEK_CUR)
            if f.tell() != offset + filesize:
                first_error = {"offset": offset, "reason": "truncated file data"}
                break
            offset += filesize
            data_pad = (-offset) & 3
            pad = f.read(data_pad)
            if len(pad) != data_pad or any(pad):
                first_error = {"offset": offset, "reason": "invalid/truncated data padding"}
                break
            offset += data_pad
            norm = normalize_name(name)
            if name == "TRAILER!!!" or norm == "TRAILER!!!":
                trailer_offset = start
                break
            kind_bits = stat.S_IFMT(mode)
            kind = {
                stat.S_IFREG: "regular",
                stat.S_IFDIR: "directory",
                stat.S_IFLNK: "symlink",
                stat.S_IFCHR: "char_device",
                stat.S_IFBLK: "block_device",
                stat.S_IFIFO: "fifo",
                stat.S_IFSOCK: "socket",
            }.get(kind_bits, "unknown")
            counts[kind] += 1
            if kind == "regular":
                regular_logical += filesize
                regular_page_rounded += align(filesize, 4096) if filesize else 0
                largest.append((filesize, norm))
            entries[norm] = {
                "original_name": name,
                "mode": mode,
                "kind": kind,
                "size": filesize,
                "header_offset": start,
                "data_offset": data_offset,
                "rdevmajor": rdevmaj,
                "rdevminor": rdevmin,
            }
        trailing_start = offset
        trailing_size = path.stat().st_size - trailing_start
        nonzero_trailing = 0
        while True:
            data = f.read(CHUNK)
            if not data:
                break
            nonzero_trailing += sum(1 for b in data if b)
    largest.sort(reverse=True)
    report = {
        "path": str(path),
        "stream_size": path.stat().st_size,
        "valid_newc": first_error is None and trailer_offset is not None,
        "entry_count": sum(counts.values()),
        "counts": dict(counts),
        "regular_file_logical_bytes": regular_logical,
        "regular_file_page_rounded_bytes": regular_page_rounded,
        "trailer_present": trailer_offset is not None,
        "trailer_offset": trailer_offset,
        "archive_end_offset": trailing_start,
        "trailing_bytes": trailing_size,
        "nonzero_trailing_bytes": nonzero_trailing,
        "first_structural_error": first_error,
        "largest_regular_files": [{"path": n, "size": s} for s, n in largest[:20]],
    }
    return report, entries


def critical(entries: dict[str, dict]) -> dict:
    exact = [
        "init", "bin/busybox", "mix2s/busybox", "dev", "dev/console", "dev/null",
        "proc", "sys", "run", "mix2s/modules/libcomposite.ko",
        "mix2s/modules/u_serial.ko", "mix2s/modules/usb_f_acm.ko",
        "usr/bin/bash", "usr/bin/pacman", "usr/lib/systemd/systemd", "etc/os-release",
    ]
    return {p: entries.get(p) for p in exact}


def file_text(path: Path, entry: dict, limit: int = 131072) -> str | None:
    if not entry or entry["kind"] != "regular" or entry["size"] > limit:
        return None
    with path.open("rb") as f:
        f.seek(entry["data_offset"])
        return f.read(entry["size"]).decode("utf-8", "replace")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--boot", type=Path, required=True)
    p.add_argument("--work", type=Path, required=True)
    p.add_argument("--report", type=Path, required=True)
    args = p.parse_args()
    boot = args.boot.resolve()
    work = args.work.resolve()
    if work.exists():
        raise RuntimeError(f"refusing to reuse work directory: {work}")
    work.mkdir(parents=True)
    boot_size = boot.stat().st_size
    boot_hash = sha256_file(boot)
    if boot_size != EXPECTED_BOOT_SIZE or boot_hash != EXPECTED_BOOT_SHA256:
        raise RuntimeError("original Arch candidate identity mismatch")
    boot_info = parse_boot_image(boot, work)
    ramdisk = Path(boot_info["ramdisk_path"])
    with ramdisk.open("rb") as f:
        xz_stream_header = f.read(12)
    first_magic = xz_stream_header[:6]
    if first_magic != b"\xfd7zXZ\x00":
        raise RuntimeError(f"first ramdisk member is not XZ: {first_magic.hex()}")
    arch_cpio = work / "arch-rootfs-from-first-member.cpio"
    xz_info = decompress_first_xz(ramdisk, arch_cpio)
    xz_info["magic_hex"] = first_magic.hex(" ")
    xz_info["stream_header_hex"] = xz_stream_header.hex(" ")
    xz_info["check_id"] = xz_stream_header[7]
    xz_info["check_name"] = {0: "none", 1: "CRC32", 4: "CRC64", 10: "SHA-256"}.get(
        xz_stream_header[7], f"check-id-{xz_stream_header[7]}"
    )
    members = extract_members(ramdisk, work, xz_info)
    second_path = Path(members["second_path"])
    with second_path.open("rb") as f:
        second_magic = f.read(2)
    if second_magic != b"\x1f\x8b":
        raise RuntimeError(f"second member is not gzip: {second_magic.hex()}")
    overlay_cpio = work / "overlay-from-second-member.cpio"
    overlay_decompressed = decompress_gzip(second_path, overlay_cpio)
    arch_audit, arch_entries = audit_newc(arch_cpio)
    overlay_audit, overlay_entries = audit_newc(overlay_cpio)
    overlay_replaces = sorted(set(arch_entries).intersection(overlay_entries))
    overlay_adds = sorted(set(overlay_entries).difference(arch_entries))
    init_text = file_text(overlay_cpio, overlay_entries.get("init"))
    report = {
        "boot": {"path": str(boot), "size": boot_size, "sha256": boot_hash},
        "boot_header": boot_info,
        "frozen_decoder": {
            "source_commit": "85f1df2a4ec71d7a91dd95a7a49f889d1595ffa8",
            "xz_dec_any_check_defined": False,
            "supported_check_ids": [0, 1],
            "actual_check_id": xz_info["check_id"],
            "actual_check_name": xz_info["check_name"],
            "expected_result": "XZ_OPTIONS_ERROR",
            "expected_input_bytes_consumed_on_failure": 12,
            "reaches_second_member": False,
        },
        "xz": xz_info,
        "members": members,
        "second_magic_hex": second_magic.hex(" "),
        "overlay_decompressed": overlay_decompressed,
        "arch_cpio": arch_audit,
        "overlay_cpio": overlay_audit,
        "arch_critical_paths": critical(arch_entries),
        "overlay_critical_paths": critical(overlay_entries),
        "overlay_init_text": init_text,
        "merge": {
            "archive_order": ["Arch XZ newc", "debug overlay gzip newc"],
            "overlay_add_count": len(overlay_adds),
            "overlay_replace_count": len(overlay_replaces),
            "overlay_adds": overlay_adds,
            "overlay_replaces": overlay_replaces,
            "final_has_init": "init" in overlay_entries or "init" in arch_entries,
            "final_init_from": "overlay" if "init" in overlay_entries else ("Arch" if "init" in arch_entries else None),
        },
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    if args.report.exists():
        raise RuntimeError(f"refusing to overwrite report: {args.report}")
    args.report.write_text(json.dumps(report, indent=2, sort_keys=True), encoding="utf-8")
    print(json.dumps({
        "boot": report["boot"],
        "kernel": {"size": boot_info["kernel_size"], "sha256": boot_info["kernel_sha256"]},
        "ramdisk": {"size": boot_info["ramdisk_size"], "sha256": boot_info["ramdisk_sha256"]},
        "frozen_decoder": report["frozen_decoder"],
        "xz": xz_info,
        "members": members,
        "arch_cpio": arch_audit,
        "overlay_cpio": overlay_audit,
        "merge": report["merge"],
    }, indent=2))


if __name__ == "__main__":
    main()
