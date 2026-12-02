#!/usr/bin/env python3
"""Build a bounded N8-B RAM-only graphics runtime delivery bundle."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import tarfile
from pathlib import Path


EXPECTED = {
    "harness": "b635b374465092b4effca871b2f9a5b0b6f374a09cbc8678054e102863e03b10",
    "sqe": "1c21b527d9183487cc550dabbb3f43e555df5a977a461934fc61f0635a9aa90c",
    "gmu": "da8d9b1b1f5c1a0b311f32567093b4828f3c80031dd8435f91ac13c664e173a6",
    "zap": "c0a830808c7ae886e5a5b6dec48afb9c9805d0579d9cac498ebc36b8b06bedde",
}
FINGERPRINT = "f34b66c988e27d2811234531270304d4afa2ef97f025db9b911489993a74c74b"
NEEDED_RE = re.compile(r"\(NEEDED\).*?\[([^]]+)\]")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def elf_needed(path: Path) -> list[str]:
    result = subprocess.run(
        ["aarch64-linux-gnu-readelf", "-d", str(path)],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if result.returncode != 0:
        return []
    return NEEDED_RE.findall(result.stdout)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("runtime", type=Path)
    ap.add_argument("n5c_root", type=Path)
    ap.add_argument("firmware", type=Path)
    ap.add_argument("out", type=Path)
    args = ap.parse_args()
    runtime = args.runtime.resolve(strict=True)
    n5c = args.n5c_root.resolve(strict=True)
    fw = args.firmware.resolve(strict=True)
    out = args.out.resolve()
    if out.exists():
        raise SystemExit(f"refusing to overwrite existing output: {out}")
    out.mkdir(parents=True, exist_ok=False)
    bundle = out / "bundle"
    (bundle / "n8b-runtime").mkdir(parents=True)
    (bundle / "n8b-firmware/qcom").mkdir(parents=True)

    selected: set[str] = set()
    external: dict[str, str] = {}
    queue: list[str] = []

    roots = [
        "opt/n8b/bin/n8b_gbm_kms",
        "usr/lib/libEGL.so.1",
        "usr/lib/libEGL_mesa.so.0",
        "usr/lib/libGLESv2.so.2",
        "usr/lib/libgbm.so.1",
        "usr/lib/libdrm.so.2",
        "usr/lib/libGLdispatch.so.0",
        "usr/lib/gbm/dri_gbm.so",
        "usr/share/glvnd/egl_vendor.d/50_mesa.json",
        "usr/share/drirc.d/00-mesa-defaults.conf",
        # Gallium's Freedreno driver is in this DSO; the EGL vendor DSO loads it.
        "usr/lib/libgallium-26.2.3-arch1.1.so",
        "usr/lib/libdrm_freedreno.so.1",
    ]

    def runtime_path(rel: str) -> Path:
        p = (runtime / rel).resolve(strict=True)
        if not p.is_relative_to(runtime):
            raise SystemExit(f"runtime symlink escapes frozen tree: {rel} -> {p}")
        return p

    def add_runtime(rel: str) -> None:
        if rel in selected:
            return
        original = runtime / rel
        if not original.exists() and not original.is_symlink():
            raise SystemExit(f"required runtime file missing: {rel}")
        selected.add(rel)
        resolved = runtime_path(rel)
        resolved_rel = resolved.relative_to(runtime).as_posix()
        if resolved_rel not in selected:
            selected.add(resolved_rel)
        queue.append(resolved_rel)

    for root in roots:
        add_runtime(root)

    search_dirs = ["usr/lib", "usr/lib64", "lib", "lib64"]
    while queue:
        rel = queue.pop()
        elf = runtime / rel
        for soname in elf_needed(elf):
            candidates = [f"{d}/{soname}" for d in search_dirs]
            found = next((c for c in candidates if (runtime / c).exists() or (runtime / c).is_symlink()), None)
            if found:
                add_runtime(found)
                continue
            host = next((n5c / d / soname for d in search_dirs if (n5c / d / soname).exists()), None)
            if host is None:
                raise SystemExit(f"unresolved dependency {soname}, required by {rel}")
            external[soname] = str(host.relative_to(n5c))

    records: list[dict[str, object]] = []
    sums: list[str] = []

    def copy_entry(source: Path, target: Path, archive_rel: str) -> None:
        target.parent.mkdir(parents=True, exist_ok=True)
        st = source.lstat()
        if source.is_symlink():
            target.symlink_to(os.readlink(source))
            records.append({"path": archive_rel, "type": "symlink", "target": os.readlink(source)})
            return
        shutil.copy2(source, target, follow_symlinks=False)
        digest = sha256(source)
        records.append({"path": archive_rel, "type": "file", "size": st.st_size, "mode": st.st_mode & 0o7777, "sha256": digest})
        sums.append(f"{digest}  {archive_rel}")

    for rel in sorted(selected):
        src = runtime / rel
        dest_rel = f"n8b-runtime/{rel}"
        copy_entry(src, bundle / dest_rel, dest_rel)

    harness = runtime / "opt/n8b/bin/n8b_gbm_kms"
    if sha256(harness) != EXPECTED["harness"]:
        raise SystemExit("N8-B harness hash mismatch")

    firmware_files = [
        (fw / "a630_sqe.fw", "n8b-firmware/qcom/a630_sqe.fw", EXPECTED["sqe"]),
        (fw / "a630_gmu.bin", "n8b-firmware/qcom/a630_gmu.bin", EXPECTED["gmu"]),
        (fw / "sdm845/Xiaomi/polaris/a630_zap.mbn", "n8b-firmware/qcom/sdm845/Xiaomi/polaris/a630_zap.mbn", EXPECTED["zap"]),
    ]
    for source, rel, expected in firmware_files:
        if sha256(source) != expected:
            raise SystemExit(f"firmware hash mismatch: {source}")
        copy_entry(source, bundle / rel, rel)

    manifest = {
        "source_runtime_fingerprint_sha256": FINGERPRINT,
        "bundle_scope": "N8-B harness + recursively resolved AArch64 runtime dependencies + GBM/EGL configuration + verified A630 firmware",
        "file_count": len(records),
        "regular_file_count": sum(r["type"] == "file" for r in records),
        "regular_file_bytes": sum(int(r.get("size", 0)) for r in records),
        "n5c_provided_dependencies": external,
        "files": records,
    }
    (bundle / "n8b-bundle-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    (bundle / "n8b-bundle.SHA256SUMS").write_text("\n".join(sums) + "\n")
    archive = out / "n8b-rndis-bundle.tar.gz"
    with tarfile.open(archive, "w:gz", compresslevel=6) as tf:
        for item in sorted(bundle.iterdir(), key=lambda p: p.name):
            tf.add(item, arcname=item.name, recursive=True)
    print(json.dumps({
        "runtime_fingerprint": FINGERPRINT,
        "file_count": len(records),
        "regular_file_count": manifest["regular_file_count"],
        "regular_file_bytes": manifest["regular_file_bytes"],
        "bundle_archive": str(archive),
        "bundle_archive_size": archive.stat().st_size,
        "bundle_archive_sha256": sha256(archive),
        "external_n5c_dependencies": external,
        "copied_payload_sha256_manifest": str(bundle / "n8b-bundle.SHA256SUMS"),
    }, indent=2))


if __name__ == "__main__":
    main()
