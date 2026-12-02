#!/usr/bin/env python3
"""Build and fully offline-audit the M1.6E-B CRC32 Arch/XZ candidate."""

from __future__ import annotations

import gzip
import hashlib
import json
import lzma
import os
import shutil
import struct
import subprocess
from pathlib import Path


PROJECT = Path("/mnt/c/polaris-project")
BASE = Path("/home/project-user/mix2s-steamos-build")
WORK = BASE / "build/m1.6e-b"
DEST = PROJECT / "artifacts/M1.6E-B"
ORIGINAL_BOOT = PROJECT / "artifacts/m1.6b/boot-m1.6b-archram.img"
EXACT_CPIO = BASE / "build/m1.6e-a-20260919/arch-rootfs-from-first-member.cpio"
REPRO_CRC64 = WORK / "reproduced-original-crc64.xz"
CRC32_XZ = WORK / "arch-rootfs-cpio-crc32.xz"
MKDIR = BASE / "bootimg/m1.3a/tools/mkbootimg"
MKBOOTIMG = MKDIR / "mkbootimg.py"

BOOT_SIZE = 556_646_400
BOOT_HASH = "6f176450e0437bc2c67aa6167ce4a172240abb14c45ec64e5d4477bff5a856d5"
KERNEL_SIZE = 12_098_320
KERNEL_HASH = "48d6c199785bab24ce548e7c9337b5196aba42a1f325c353ea42559d9d65b408"
ORIGINAL_RAMDISK_SIZE = 544_542_333
ORIGINAL_RAMDISK_HASH = "4be525e7758e362ebd0239241943a1a1690fb1e6ffb8db5f56a270753b2939db"
ORIGINAL_XZ_SIZE = 542_732_968
ORIGINAL_XZ_HASH = "1829d4a6d68fa8f2ea9e82c7d1bdc6979b82cc172a94ee9a1acb602e019370e0"
CPIO_SIZE = 2_120_911_872
CPIO_HASH = "057f2a66c2fce86902eef630db91908f069d567c07505e20d94a26a609ed6e30"
OVERLAY_SIZE = 1_809_365
OVERLAY_HASH = "c9b9faccce43461165a9609076275d922d0f1f38270f00ef8ceeef2cbf9b012b"
MKBOOTIMG_HASH = "37d84b3d162e0bc62e36c1f4e1c63c85ea0caa9f29be023eb2f8efe006ad948c"
SOURCE_COMMIT = "85f1df2a4ec71d7a91dd95a7a49f889d1595ffa8"
CMDLINE = "rdinit=/init loglevel=8 ignore_loglevel printk.time=1 panic=0 console=tty0"
MAX_DOWNLOAD = 805_306_368
BOOT_PARTITION = 67_108_864
FLASH_SAFE_LIMIT = 67_092_480
CHUNK = 4 * 1024 * 1024


def sha256(path: Path, limit: int | None = None) -> str:
    h = hashlib.sha256()
    left = limit
    with path.open("rb") as f:
        while left is None or left:
            data = f.read(CHUNK if left is None else min(CHUNK, left))
            if not data:
                break
            h.update(data)
            if left is not None:
                left -= len(data)
    if left not in (None, 0):
        raise RuntimeError(f"short hash read: {path}")
    return h.hexdigest()


def align(n: int, a: int) -> int:
    return (n + a - 1) // a * a


def copy_region(src: Path, dst: Path, offset: int, size: int) -> str:
    assert not dst.exists(), f"refusing to overwrite {dst}"
    h = hashlib.sha256()
    with src.open("rb") as inp, dst.open("xb") as out:
        inp.seek(offset)
        left = size
        while left:
            data = inp.read(min(CHUNK, left))
            assert data, "short source region"
            out.write(data)
            h.update(data)
            left -= len(data)
    return h.hexdigest()


def hash_region(src: Path, offset: int, size: int) -> str:
    h = hashlib.sha256()
    with src.open("rb") as f:
        f.seek(offset)
        left = size
        while left:
            data = f.read(min(CHUNK, left))
            assert data, "short source region"
            h.update(data)
            left -= len(data)
    return h.hexdigest()


def boot_header(path: Path) -> tuple[dict, bytes]:
    with path.open("rb") as f:
        raw = f.read(4096)
    assert raw[:8] == b"ANDROID!"
    names = ("kernel_size", "kernel_addr", "ramdisk_size", "ramdisk_addr",
             "second_size", "second_addr", "tags_addr", "page_size",
             "header_version", "os_version")
    h = dict(zip(names, struct.unpack_from("<10I", raw, 8)))
    h["cmdline"] = (raw[64:576] + raw[608:1632]).split(b"\0", 1)[0].decode()
    h["stored_id"] = raw[576:608].hex()
    h["recovery_dtbo_size"], h["recovery_dtbo_offset"], h["header_size"] = struct.unpack_from(
        "<IQI", raw, 1632
    )
    return h, raw


def image_id(kernel: Path, ramdisk: Path) -> str:
    digest = hashlib.sha1()
    for item in (kernel, ramdisk):
        with item.open("rb") as f:
            while data := f.read(CHUNK):
                digest.update(data)
        digest.update(struct.pack("<I", item.stat().st_size))
    digest.update(struct.pack("<I", 0))  # second
    digest.update(struct.pack("<I", 0))  # recovery_dtbo for header v1
    return digest.digest().hex() + "00" * 12


def stream_xz_hash(path: Path) -> dict:
    dec = lzma.LZMADecompressor(format=lzma.FORMAT_XZ)
    fed = produced_size = 0
    out_hash = hashlib.sha256()
    with path.open("rb") as f:
        while not dec.eof:
            data = f.read(1024 * 1024)
            assert data, "XZ did not reach stream end"
            fed += len(data)
            out = dec.decompress(data, max_length=8 * 1024 * 1024)
            while True:
                if out:
                    out_hash.update(out)
                    produced_size += len(out)
                if dec.eof or dec.needs_input:
                    break
                out = dec.decompress(b"", max_length=8 * 1024 * 1024)
        unused = len(dec.unused_data)
    return {
        "consumed": fed - unused,
        "unused_in_last_chunk": unused,
        "produced": produced_size,
        "produced_sha256": out_hash.hexdigest(),
    }


def parse_overlay(data: bytes) -> dict:
    pos = 0
    names = []
    while True:
        assert data[pos:pos + 6] in (b"070701", b"070702")
        hdr = data[pos:pos + 110]
        fields = [int(hdr[6 + i * 8:14 + i * 8], 16) for i in range(13)]
        namesize, filesize = fields[11], fields[6]
        name_at = pos + 110
        name = data[name_at:name_at + namesize - 1].decode()
        names.append(name)
        body = align(name_at + namesize, 4)
        pos = align(body + filesize, 4)
        if name == "TRAILER!!!":
            break
    assert not any(data[pos:])
    required = {"init", "mix2s/busybox", "mix2s/modules/libcomposite.ko",
                "mix2s/modules/u_serial.ko", "mix2s/modules/usb_f_acm.ko"}
    return {"entries": len(names) - 1, "names": names[:-1],
            "required_present": required.issubset(names), "trailing_zero_bytes": len(data) - pos}


def run(*args: str, stdout=None) -> subprocess.CompletedProcess:
    return subprocess.run(args, check=True, text=stdout is subprocess.PIPE, stdout=stdout)


assert ORIGINAL_BOOT.stat().st_size == BOOT_SIZE and sha256(ORIGINAL_BOOT) == BOOT_HASH
assert EXACT_CPIO.stat().st_size == CPIO_SIZE and sha256(EXACT_CPIO) == CPIO_HASH
assert REPRO_CRC64.stat().st_size == ORIGINAL_XZ_SIZE and sha256(REPRO_CRC64) == ORIGINAL_XZ_HASH
assert CRC32_XZ.is_file()
assert sha256(MKBOOTIMG) == MKBOOTIMG_HASH
assert not DEST.exists(), "refusing to overwrite M1.6E-B artifacts"

source = BASE / "src/sdm845-mainline-linux"
commit = subprocess.check_output(["git", "-c", f"safe.directory={source}", "-C", str(source),
                                  "rev-parse", "HEAD"], text=True).strip()
assert commit == SOURCE_COMMIT
decoder_source = (source / "lib/xz/xz_dec_stream.c").read_text()
assert "if (s->check_type > XZ_CHECK_CRC32)" in decoder_source
decoder_build_sources = [source / "lib/decompress_unxz.c", source / "lib/xz/xz_private.h",
                         source / "lib/xz/xz_dec_stream.c"]
assert all("#define XZ_DEC_ANY_CHECK" not in p.read_text(errors="ignore")
           for p in decoder_build_sources)

original_h, original_raw = boot_header(ORIGINAL_BOOT)
assert original_h["header_version"] == 1 and original_h["page_size"] == 4096
assert original_h["kernel_size"] == KERNEL_SIZE
assert original_h["ramdisk_size"] == ORIGINAL_RAMDISK_SIZE
assert original_h["cmdline"] == CMDLINE
kernel_at = original_h["page_size"]
ramdisk_at = kernel_at + align(original_h["kernel_size"], original_h["page_size"])
assert ramdisk_at == 12_103_680
assert hash_region(ORIGINAL_BOOT, ramdisk_at, ORIGINAL_RAMDISK_SIZE) == ORIGINAL_RAMDISK_HASH
assert hash_region(ORIGINAL_BOOT, ramdisk_at, ORIGINAL_XZ_SIZE) == ORIGINAL_XZ_HASH

kernel = WORK / "frozen-kernel-from-original-boot.bin"
overlay = WORK / "frozen-overlay-from-original-boot.cpio.gz"
assert copy_region(ORIGINAL_BOOT, kernel, kernel_at, KERNEL_SIZE) == KERNEL_HASH
overlay_at = ramdisk_at + ORIGINAL_XZ_SIZE
assert copy_region(ORIGINAL_BOOT, overlay, overlay_at, OVERLAY_SIZE) == OVERLAY_HASH
assert overlay.stat().st_size == OVERLAY_SIZE
overlay_data = gzip.decompress(overlay.read_bytes())
overlay_audit = parse_overlay(overlay_data)
assert overlay_audit["entries"] == 11 and overlay_audit["required_present"]

with CRC32_XZ.open("rb") as f:
    xz_header = f.read(12)
assert xz_header[:6] == b"\xfd7zXZ\x00" and xz_header[7] == 1
run("xz", "-t", str(CRC32_XZ))
xz_list = subprocess.check_output(["xz", "--robot", "--list", "--verbose", "--verbose", str(CRC32_XZ)], text=True)
(WORK / "crc32-xz-list-robot.txt").write_text(xz_list)
file_line = next(line for line in xz_list.splitlines() if line.startswith("file\t"))
parts = file_line.split("\t")
assert int(parts[2]) == 85 and int(parts[3]) == CRC32_XZ.stat().st_size
assert int(parts[4]) == CPIO_SIZE and parts[6] == "CRC32"
assert all("--lzma2=dict=8MiB" in line for line in xz_list.splitlines() if line.startswith("block\t"))

validation_cpio = WORK / "validated-crc32-decompressed.cpio"
assert not validation_cpio.exists()
with validation_cpio.open("xb") as out:
    run("xz", "-dc", str(CRC32_XZ), stdout=out)
assert validation_cpio.stat().st_size == CPIO_SIZE and sha256(validation_cpio) == CPIO_HASH

combined = WORK / "ramdisk-m1.6e-b-crc32.bin"
assert not combined.exists()
with combined.open("xb") as out:
    for item in (CRC32_XZ, overlay):
        with item.open("rb") as inp:
            shutil.copyfileobj(inp, out, CHUNK)
combined_size = CRC32_XZ.stat().st_size + OVERLAY_SIZE
assert combined.stat().st_size == combined_size
with combined.open("rb") as f:
    f.seek(CRC32_XZ.stat().st_size)
    assert f.read(2) == b"\x1f\x8b"
combined_hash = sha256(combined)
stream_audit = stream_xz_hash(combined)
assert stream_audit["consumed"] == CRC32_XZ.stat().st_size
assert stream_audit["produced"] == CPIO_SIZE and stream_audit["produced_sha256"] == CPIO_HASH

image = WORK / "boot-m1.6e-b-archram-crc32.img"
assert not image.exists()
run("python3", str(MKBOOTIMG), "--kernel", str(kernel), "--ramdisk", str(combined),
    "--header_version", "1", "--base", "0", "--kernel_offset", "0x8000",
    "--ramdisk_offset", "0x1000000", "--second_offset", "0", "--tags_offset", "0x100",
    "--pagesize", "4096", "--cmdline", CMDLINE, "--output", str(image))
new_h, new_raw = boot_header(image)
assert new_h["header_version"] == 1 and new_h["page_size"] == 4096
assert new_h["kernel_size"] == KERNEL_SIZE and new_h["ramdisk_size"] == combined_size
assert new_h["kernel_addr"] == 0x8000 and new_h["ramdisk_addr"] == 0x01000000
assert new_h["tags_addr"] == 0x100 and new_h["second_size"] == 0
assert new_h["cmdline"] == CMDLINE and new_h["recovery_dtbo_size"] == 0
recomputed_id = image_id(kernel, combined)
assert new_h["stored_id"] == recomputed_id
masked_old, masked_new = bytearray(original_raw), bytearray(new_raw)
for lo, hi in ((16, 20), (576, 608)):
    masked_old[lo:hi] = masked_new[lo:hi] = bytes(hi - lo)
assert masked_old == masked_new

# Final acceptance starts from the completed boot image, not build variables.
final_kernel = WORK / "final-extracted-kernel.bin"
final_ramdisk = WORK / "final-extracted-ramdisk.bin"
final_ramdisk_at = new_h["page_size"] + align(new_h["kernel_size"], new_h["page_size"])
assert copy_region(image, final_kernel, new_h["page_size"], new_h["kernel_size"]) == KERNEL_HASH
assert copy_region(image, final_ramdisk, final_ramdisk_at, new_h["ramdisk_size"]) == combined_hash
with final_ramdisk.open("rb") as f:
    final_header = f.read(12)
assert final_header[:6] == b"\xfd7zXZ\x00" and final_header[7] == 1
final_stream = stream_xz_hash(final_ramdisk)
assert final_stream["consumed"] == CRC32_XZ.stat().st_size
assert final_stream["produced"] == CPIO_SIZE and final_stream["produced_sha256"] == CPIO_HASH
final_overlay = WORK / "final-extracted-overlay.cpio.gz"
assert copy_region(final_ramdisk, final_overlay, final_stream["consumed"], OVERLAY_SIZE) == OVERLAY_HASH
run("gzip", "-t", str(final_overlay))
assert final_stream["consumed"] + OVERLAY_SIZE == final_ramdisk.stat().st_size

image_hash = sha256(image)
assert image.stat().st_size < MAX_DOWNLOAD
DEST.mkdir(parents=True)
dest_image = DEST / image.name
shutil.copyfile(image, dest_image)
assert dest_image.stat().st_size == image.stat().st_size and sha256(dest_image) == image_hash

parameters = {
    "classification": "M1.6E-B COMPLETE — CRC32-COMPATIBLE ARCH/XZ OFFLINE CANDIDATE VALIDATED",
    "purpose": "OFFLINE CANDIDATE ONLY / RAM-BOOT ONLY / NEVER FLASH",
    "encoder_reproduction": "xz 5.4.5 -6 --threads=0 --block-size=24MiB; CRC64 reproduction byte-identical",
    "crc32_xz_size": CRC32_XZ.stat().st_size,
    "crc32_xz_sha256": sha256(CRC32_XZ),
    "crc32_xz_header_hex": xz_header.hex(" "),
    "crc32_xz_check_id": 1,
    "crc32_xz_blocks": 85,
    "crc32_xz_dictionary": "8 MiB",
    "arch_cpio_size": CPIO_SIZE,
    "arch_cpio_sha256": CPIO_HASH,
    "overlay_size": OVERLAY_SIZE,
    "overlay_sha256": OVERLAY_HASH,
    "overlay_offset": CRC32_XZ.stat().st_size,
    "combined_ramdisk_size": combined_size,
    "combined_ramdisk_sha256": combined_hash,
    "kernel_size": KERNEL_SIZE,
    "kernel_sha256": KERNEL_HASH,
    "boot_size": image.stat().st_size,
    "boot_sha256": image_hash,
    "stored_image_id": new_h["stored_id"],
    "recomputed_image_id": recomputed_id,
    "header": new_h,
    "stream_audit": stream_audit,
    "final_stream_audit": final_stream,
    "overlay_audit": overlay_audit,
    "unexpected_changes": "NONE",
    "physical_boot_partition": BOOT_PARTITION,
    "flash_safe_limit": FLASH_SAFE_LIMIT,
    "historical_fastboot_max_download": MAX_DOWNLOAD,
    "candidate_below_max_download": image.stat().st_size < MAX_DOWNLOAD,
    "source_commit": SOURCE_COMMIT,
    "mkbootimg_sha256": MKBOOTIMG_HASH,
    "safety": {"device_operations": 0, "fastboot_boot": 0, "flash": 0, "erase": 0,
               "format": 0, "ufs_mount_write": 0, "persistent_device_write": 0},
}
(DEST / "audit-report.json").write_text(json.dumps(parameters, indent=2) + "\n")
(DEST / "parameters.txt").write_text("\n".join(f"{k}={v}" for k, v in parameters.items()
                                                 if not isinstance(v, (dict, list))) + "\n")
(DEST / "SHA256SUMS").write_text("\n".join([
    f"{image_hash}  {image.name}",
    f"{sha256(DEST / 'parameters.txt')}  parameters.txt",
    f"{sha256(DEST / 'audit-report.json')}  audit-report.json",
]) + "\n")
print(json.dumps(parameters, indent=2))
