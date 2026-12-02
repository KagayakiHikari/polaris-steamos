#!/usr/bin/env python3
"""Offline synthetic and adversarial tests for the S3H3A manifest parser."""

from __future__ import annotations

import base64
import hashlib
import json
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

from m1_7b_s3h3a_manifest import (
    FORMAT,
    ManifestError,
    build_manifest_bytes,
    parse_capture,
    parse_transcript_bytes,
    write_new,
)

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / "artifacts" / "M1.7B-S3H3A"


def fake_digest(index: int) -> str:
    return hashlib.sha256(f"M1.7B-S3H3A synthetic chunk {index:03d}".encode("ascii")).hexdigest()


def transcript_text() -> bytes:
    lines = []
    full_bytes = 512 * 1024 * 1024
    tail_bytes = 8_368_128
    for index in range(108):
        offset = index * full_bytes
        length = full_bytes if index < 107 else tail_bytes
        sectors = length // 512
        sector_offset = offset // 512
        bs = 4_194_304 if index < 107 else 512
        skip = index * 128 if index < 107 else 112_197_632
        count = 128 if index < 107 else 16_344
        reader = "full-4MiB" if index < 107 else "tail-sector-exact"
        lines.append(
            f"CHUNK_BEGIN {index:03d} offset_sector={sector_offset} sectors={sectors} "
            f"offset_byte={offset} length_byte={length} reader={reader} bs={bs} "
            f"skip_blocks={skip} count_blocks={count}"
        )
        lines.append(
            f"CHUNK_END {index:03d} offset_sector={sector_offset} sectors={sectors} "
            f"offset_byte={offset} length_byte={length} sha256={fake_digest(index)} "
            f"reader={reader} bs={bs} skip_blocks={skip} count_blocks={count}"
        )
        if (index + 1) % 8 == 0 or index == 107:
            lines.append(f"HASH_PROGRESS {index + 1}/108")
    lines.extend(("PRE_MANIFEST_COMPLETE chunks=108 sectors=112213976 bytes=57453555712", "/ # "))
    return ("\r\n".join(lines) + "\r\n").encode("ascii")


def raw_journal(payload: bytes, *, session_status: str = "complete", prompt: bool = True,
                forced_offsets: tuple[int, ...] = ()) -> bytes:
    start = datetime(2026, 9, 21, tzinfo=timezone.utc)
    events = [{
        "type": "session_start", "format": FORMAT, "session_id": "synthetic-s3h3a",
        "started_utc": start.isoformat().replace("+00:00", "Z"), "port": "SYNTHETIC",
        "baud_rate": 0,
        "encoding_assumption": "Raw bytes base64; ASCII protocol markers only.",
    }]
    cursor = 0
    seq = 0
    # Deliberately split in varied, sometimes tiny chunks to exercise byte
    # reconstruction across arbitrary serial read boundaries.
    pattern = (1, 3, 19, 257, 4096, 61, 1024)
    n = 0
    while cursor < len(payload):
        size = pattern[n % len(pattern)]
        upcoming = [offset for offset in forced_offsets if offset > cursor]
        if upcoming:
            size = min(size, min(upcoming) - cursor)
        fragment = payload[cursor:cursor + size]
        seq += 1
        events.append({
            "type": "rx", "seq": seq,
            "host_utc": (start + timedelta(milliseconds=n)).isoformat().replace("+00:00", "Z"),
            "offset": cursor, "length": len(fragment),
            "data_b64": base64.b64encode(fragment).decode("ascii"),
        })
        cursor += len(fragment)
        n += 1
    events.append({
        "type": "session_end", "session_id": "synthetic-s3h3a",
        "ended_utc": (start + timedelta(seconds=5)).isoformat().replace("+00:00", "Z"),
        "status": session_status, "rx_bytes": len(payload),
        "completion_marker_observed": b"PRE_MANIFEST_COMPLETE" in payload,
        "prompt_observed": prompt,
    })
    return b"".join(json.dumps(event, sort_keys=True, separators=(",", ":")).encode("utf-8") + b"\n" for event in events)


def expect_parser_rejects(name: str, payload: bytes) -> None:
    try:
        parse_transcript_bytes(payload)
    except ManifestError:
        return
    raise AssertionError(f"{name}: malformed transcript was accepted")


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_or_verify(path: Path, data: bytes) -> None:
    if path.exists():
        if path.read_bytes() != data:
            raise RuntimeError(f"existing generated evidence differs; refusing overwrite: {path}")
        return
    write_new(path, data)


def main() -> int:
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    source = transcript_text()
    raw_artifact = ARTIFACTS / "synthetic-transcript.log"
    out_sha_artifact = ARTIFACTS / "synthetic-manifest.sha256"
    out_csv_artifact = ARTIFACTS / "synthetic-manifest.csv"
    write_or_verify(raw_artifact, raw_journal(source))

    parsed = parse_capture(raw_artifact)
    if len(parsed) != 108 or [chunk.index for chunk in parsed] != list(range(108)):
        raise AssertionError("valid synthetic manifest did not contain ordered indices 000..107")
    if parsed[-1].offset_byte + parsed[-1].length_byte != 57_453_555_712:
        raise AssertionError("valid synthetic coverage did not end at the exact partition boundary")
    prompt_prefixed = parse_transcript_bytes(b"/ # " + source)
    if len(prompt_prefixed) != 108 or prompt_prefixed[0].index != 0:
        raise AssertionError("leading rescue prompt prefix hid the first CHUNK_BEGIN")
    sha_bytes, csv_bytes, combined = build_manifest_bytes(parsed)
    write_or_verify(out_sha_artifact, sha_bytes)
    write_or_verify(out_csv_artifact, csv_bytes)

    post_source = source.replace(b"PRE_MANIFEST_COMPLETE", b"POST_MANIFEST_COMPLETE")
    post_chunks = parse_transcript_bytes(post_source, completion_marker="POST_MANIFEST_COMPLETE")
    if len(post_chunks) != 108 or post_chunks != parsed:
        raise AssertionError("POST completion-marker profile changed the parsed chunk set")
    expect_parser_rejects("POST marker under PRE profile", post_source)

    smoke_text = (
        "RESCUE_ALIVE\r\nCAPTURE_TEST_BEGIN\r\n"
        "CHUNK_BEGIN 000 offset_sector=0 sectors=1048576 offset_byte=0 length_byte=536870912\r\n"
        "CHUNK_END 000 offset_sector=0 sectors=1048576 offset_byte=0 length_byte=536870912 "
        "sha256=0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef\r\n"
        "HASH_PROGRESS 1/1\r\nPRE_MANIFEST_COMPLETE\r\nCAPTURE_TEST_END\r\n/ # \r\n"
    ).encode("ascii")
    split_at = smoke_text.index(b"sha256=") + 5
    with tempfile.TemporaryDirectory(prefix="m17b-s3h3b-smoke-parser-") as tmp:
        smoke_raw = Path(tmp) / "smoke.raw.jsonl"
        smoke_raw.write_bytes(raw_journal(smoke_text, forced_offsets=(split_at,)))
        smoke_chunks = parse_capture(smoke_raw, profile="smoke-one-chunk")
        if len(smoke_chunks) != 1 or smoke_chunks[0].sha256 != "0123456789abcdef" * 4:
            raise AssertionError("one-chunk smoke parser profile failed")
        smoke_events = [json.loads(line) for line in smoke_raw.read_text(encoding="utf-8").splitlines()]
        rx_payloads = [base64.b64decode(event["data_b64"]) for event in smoke_events if event.get("type") == "rx"]
        if not any(left.endswith(b"sha25") and right.startswith(b"6=") for left, right in zip(rx_payloads, rx_payloads[1:])):
            raise AssertionError("synthetic RX fragmentation did not split sha256 across receive records")

    decoded_lines = source.decode("ascii").splitlines()

    missing = [line for line in decoded_lines if not (line.startswith("CHUNK_BEGIN 057 ") or line.startswith("CHUNK_END 057 "))]
    expect_parser_rejects("missing chunk 057", ("\n".join(missing) + "\n").encode("ascii"))

    missing_hash = list(decoded_lines)
    end57_no_hash = next(i for i, line in enumerate(missing_hash) if line.startswith("CHUNK_END 057 "))
    missing_hash[end57_no_hash] = " ".join(
        field for field in missing_hash[end57_no_hash].split() if not field.startswith("sha256=")
    )
    expect_parser_rejects("missing sha256 field", ("\n".join(missing_hash) + "\n").encode("ascii"))

    duplicate = list(decoded_lines)
    begin20 = next(line for line in duplicate if line.startswith("CHUNK_BEGIN 020 "))
    end20 = next(line for line in duplicate if line.startswith("CHUNK_END 020 "))
    marker_i = next(i for i, line in enumerate(duplicate) if line.startswith("PRE_MANIFEST_COMPLETE"))
    duplicate[marker_i:marker_i] = [begin20, end20]
    expect_parser_rejects("duplicate chunk 020", ("\n".join(duplicate) + "\n").encode("ascii"))

    malformed = [line.replace("sha256=", "sha256=", 1) for line in decoded_lines]
    end57 = next(i for i, line in enumerate(malformed) if line.startswith("CHUNK_END 057 "))
    fields = malformed[end57].split()
    fields = ["sha256=" + ("a" * 63) if field.startswith("sha256=") else field for field in fields]
    malformed[end57] = " ".join(fields)
    expect_parser_rejects("malformed 63-char SHA", ("\n".join(malformed) + "\n").encode("ascii"))

    wrong_offset = list(decoded_lines)
    end80 = next(i for i, line in enumerate(wrong_offset) if line.startswith("CHUNK_END 080 "))
    wrong_offset[end80] = wrong_offset[end80].replace("offset_byte=42949672960", "offset_byte=42949673472", 1)
    expect_parser_rejects("wrong offset chunk 080", ("\n".join(wrong_offset) + "\n").encode("ascii"))

    truncated = [line for line in decoded_lines if not line.startswith("PRE_MANIFEST_COMPLETE")]
    expect_parser_rejects("truncated completion marker", ("\n".join(truncated) + "\n").encode("ascii"))

    # Progress is informational: removing one progress line must not invalidate
    # the 108 complete CHUNK_END records and completion marker.
    no_progress = [line for line in decoded_lines if line != "HASH_PROGRESS 24/108"]
    if len(parse_transcript_bytes(("\n".join(no_progress) + "\n").encode("ascii"))) != 108:
        raise AssertionError("parser incorrectly depended on HASH_PROGRESS")

    # Reparse from raw alone: delete only the generated manifest outputs in a
    # disposable temporary directory, parse again, and compare exact file hashes.
    with tempfile.TemporaryDirectory(prefix="m17b-s3h3a-reparse-") as tmp:
        tmpdir = Path(tmp)
        raw_copy = tmpdir / "source.raw.log"
        raw_copy.write_bytes(raw_artifact.read_bytes())
        sha_path = tmpdir / "userdata-pre-chunks.sha256"
        csv_path = tmpdir / "userdata-pre-manifest.csv"
        reparsed = parse_capture(raw_copy)
        re_sha, re_csv, re_combined = build_manifest_bytes(reparsed)
        write_new(sha_path, re_sha)
        write_new(csv_path, re_csv)
        first_hashes = (digest(sha_path), digest(csv_path), re_combined)
        sha_path.unlink()
        csv_path.unlink()
        reparsed_again = parse_capture(raw_copy)
        again_sha, again_csv, again_combined = build_manifest_bytes(reparsed_again)
        write_new(sha_path, again_sha)
        write_new(csv_path, again_csv)
        second_hashes = (digest(sha_path), digest(csv_path), again_combined)
        if first_hashes != second_hashes:
            raise AssertionError("raw-only reparse outputs were not byte-identical")

    # Simulate an unexpected parser exception after loading the closed capture.
    # The sole source-of-truth file must remain present and byte-identical.
    crash_path = ARTIFACTS / "synthetic-transcript.log"
    before = digest(crash_path)
    import m1_7b_s3h3a_manifest as manifest_module
    original_loader = manifest_module._load_lossless_rx
    try:
        def injected_crash(path: Path) -> bytes:
            original_loader(path)
            raise RuntimeError("injected parser crash after raw read")
        manifest_module._load_lossless_rx = injected_crash
        try:
            manifest_module.parse_capture(crash_path)
        except RuntimeError:
            pass
        else:
            raise AssertionError("injected parser crash did not occur")
    finally:
        manifest_module._load_lossless_rx = original_loader
    if not crash_path.exists() or digest(crash_path) != before:
        raise AssertionError("parser failure changed or removed raw transcript")

    tests = [
        ("108-chunk valid transcript", "PASS"),
        ("108-chunk POST completion marker profile", "PASS; PRE default correctly rejects POST marker"),
        ("leading rescue prompt adjacent to CHUNK_BEGIN 000", "PASS; raw bytes unchanged by parser"),
        ("one-chunk live-smoke parser profile", "PASS; exact digest retained across fragmented RX"),
        ("missing chunk 057", "PASS — correctly rejected"),
        ("missing sha256 field", "PASS — correctly rejected"),
        ("duplicate chunk 020", "PASS — correctly rejected"),
        ("malformed 63-character SHA", "PASS — correctly rejected"),
        ("wrong offset chunk 080", "PASS — correctly rejected"),
        ("truncated transcript / no PRE_MANIFEST_COMPLETE", "PASS — correctly rejected"),
        ("missing HASH_PROGRESS marker", "PASS — accepted; progress is non-authoritative"),
        ("parser crash preserves raw transcript", "PASS — raw file exists and SHA-256 unchanged"),
    ]
    report = [
        "# S3H3A offline parser tests",
        "",
        "All tests used synthetic data only. No serial port, device, or UFS was accessed.",
        "",
    ]
    report += [f"- {name}: {status}" for name, status in tests]
    report += [
        "", f"Parsed rows: {len(parsed)}", "Index coverage: 000..107 exactly once",
        f"Final byte end: {parsed[-1].offset_byte + parsed[-1].length_byte}",
        f"Synthetic SHA list SHA-256: {digest(out_sha_artifact)}",
        f"Synthetic CSV SHA-256: {digest(out_csv_artifact)}",
        f"Combined manifest SHA-256 (SHA list + NUL + CSV): {combined}",
        "", "Negative-test PASS means the malformed input was rejected.",
    ]
    (ARTIFACTS / "parser-test-results.md").write_text("\n".join(report) + "\n", encoding="utf-8", newline="\n")
    reparse_report = [
        "# Raw-only reparse verification", "",
        "The generated SHA list and CSV were deleted from a disposable test directory.",
        "Both were regenerated using only the closed synthetic-transcript.log raw journal.",
        "", f"First SHA list digest: {first_hashes[0]}", f"Second SHA list digest: {second_hashes[0]}",
        f"First CSV digest: {first_hashes[1]}", f"Second CSV digest: {second_hashes[1]}",
        f"First combined manifest digest: {first_hashes[2]}", f"Second combined manifest digest: {second_hashes[2]}",
        "", "Result: identical byte-for-byte; raw transcript remained unchanged.",
    ]
    (ARTIFACTS / "raw-reparse-test.md").write_text("\n".join(reparse_report) + "\n", encoding="utf-8", newline="\n")
    print("synthetic transcript: PASS")
    print("adversarial tests: PASS (6 malformed cases rejected)")
    print("progress independence: PASS")
    print("parser crash raw preservation: PASS")
    print("raw-only reparse: PASS")
    print(f"combined manifest sha256: {combined}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"S3H3A_TEST_FAIL: {exc}", file=sys.stderr)
        raise
