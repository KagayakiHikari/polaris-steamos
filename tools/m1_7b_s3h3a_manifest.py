#!/usr/bin/env python3
"""Offline parser for lossless M1.7B-S3H3A JSONL/base64 serial captures."""

from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import io
import json
import re
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

FORMAT = "m1.7b-s3h3a-raw-v1"
SECTORS = 112_213_976
SECTOR_BYTES = 512
CHUNK_BYTES = 512 * 1024 * 1024
FULL_CHUNKS = 107
TAIL_BYTES = 8_368_128
TOTAL_CHUNKS = 108
TOTAL_BYTES = SECTORS * SECTOR_BYTES
SMOKE_SHA256 = "0123456789abcdef" * 4

BEGIN_RE = re.compile(r"^CHUNK_BEGIN\s+(\d{3})(?:\s|$)")
END_RE = re.compile(r"^CHUNK_END\s+(\d{3})\s+(.+)$")
KV_RE = re.compile(r"([A-Za-z_][A-Za-z0-9_]*)=([^\s]+)")
HEX_RE = re.compile(r"^[0-9a-f]{64}$")


class ManifestError(ValueError):
    pass


@dataclass(frozen=True)
class Chunk:
    index: int
    offset_byte: int
    length_byte: int
    sha256: str


def _load_lossless_rx(path: Path) -> bytes:
    """Reconstruct RX bytes from a closed JSONL capture without editing it."""
    try:
        raw_bytes = path.read_bytes()
    except OSError as exc:
        raise ManifestError(f"cannot read raw capture: {exc}") from exc
    if not raw_bytes.endswith(b"\n"):
        raise ManifestError("raw journal lacks a complete final record newline")
    raw_lines = raw_bytes.splitlines()
    if not raw_lines:
        raise ManifestError("raw capture is empty")

    events = []
    for line_no, raw_line in enumerate(raw_lines, 1):
        try:
            event = json.loads(raw_line.decode("utf-8", errors="strict"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ManifestError(f"invalid JSONL record at line {line_no}: {exc}") from exc
        if not isinstance(event, dict):
            raise ManifestError(f"JSONL record {line_no} is not an object")
        events.append(event)

    if events[0].get("type") != "session_start" or events[0].get("format") != FORMAT:
        raise ManifestError("missing/unsupported session_start header")
    session_id = events[0].get("session_id")
    if not isinstance(session_id, str) or not session_id:
        raise ManifestError("session_start must contain a session_id")
    if not isinstance(events[0].get("started_utc"), str) or not isinstance(events[0].get("encoding_assumption"), str):
        raise ManifestError("session_start must record timestamp and encoding assumptions")
    if events[-1].get("type") != "session_end":
        raise ManifestError("raw capture was not closed with session_end")
    if sum(e.get("type") == "session_start" for e in events) != 1:
        raise ManifestError("expected exactly one session_start")
    if sum(e.get("type") == "session_end" for e in events) != 1:
        raise ManifestError("expected exactly one session_end")

    seqs = []
    rx_parts = []
    expected_offset = 0
    for event in events[1:-1]:
        if event.get("type") not in ("rx", "tx"):
            raise ManifestError(f"unexpected event type: {event.get('type')!r}")
        seq = event.get("seq")
        if not isinstance(seq, int) or seq <= 0:
            raise ManifestError("event sequence is missing or invalid")
        seqs.append(seq)
        try:
            payload = base64.b64decode(event["data_b64"], validate=True)
        except (KeyError, ValueError, TypeError) as exc:
            raise ManifestError(f"invalid base64 payload at event {seq}") from exc
        if len(payload) != event.get("length"):
            raise ManifestError(f"payload length mismatch at event {seq}")
        if event["type"] == "rx":
            if event.get("offset") != expected_offset:
                raise ManifestError(f"RX byte gap/overlap at event {seq}")
            expected_offset += len(payload)
            rx_parts.append(payload)
    if seqs != list(range(1, len(seqs) + 1)):
        raise ManifestError("RX/TX event sequence is not contiguous from 1")

    footer = events[-1]
    if footer.get("session_id") != session_id:
        raise ManifestError("session_end ID does not match session_start")
    if not isinstance(footer.get("ended_utc"), str):
        raise ManifestError("session_end must record an end timestamp")
    if footer.get("status") != "complete":
        raise ManifestError("capture session did not finish normally")
    if footer.get("completion_marker_observed") is not True:
        raise ManifestError("capture footer does not confirm a completion marker")
    if footer.get("prompt_observed") is not True:
        raise ManifestError("capture footer does not confirm trailing shell prompt")
    if footer.get("rx_bytes") != expected_offset:
        raise ManifestError("session_end RX byte count mismatch")
    return b"".join(rx_parts)


def parse_transcript_bytes(
    stream: bytes,
    profile: str = "userdata",
    completion_marker: str = "PRE_MANIFEST_COMPLETE",
) -> list[Chunk]:
    """Validate all chunk records. HASH_PROGRESS is deliberately non-authoritative."""
    # Protocol markers are ASCII; latin-1 keeps arbitrary trailing prompt bytes
    # one-to-one for line scanning while the raw source remains untouched.
    lines = stream.decode("latin-1").splitlines()
    # A waiting rescue prompt can be adjacent to the first marker when the
    # host opens COM after the prompt was already emitted. Strip only the
    # exact observed prompt prefix on the first line; never alter the raw log.
    if lines and lines[0].startswith("/ # CHUNK_BEGIN "):
        lines[0] = lines[0][4:]
    begins: list[int] = []
    ends: list[Chunk] = []
    end_line_positions: list[int] = []
    complete_positions: list[int] = []

    for line_no, line in enumerate(lines):
        begin = BEGIN_RE.match(line)
        if begin:
            begins.append(int(begin.group(1)))
            continue
        end = END_RE.match(line)
        if end:
            index = int(end.group(1))
            fields = dict(KV_RE.findall(end.group(2)))
            required = ("offset_byte", "length_byte", "sha256")
            absent = [key for key in required if key not in fields]
            if absent:
                raise ManifestError(f"chunk {index:03d}: missing field(s) {','.join(absent)}")
            if not HEX_RE.fullmatch(fields["sha256"]):
                raise ManifestError(f"chunk {index:03d}: SHA-256 must be 64 lowercase hex characters")
            try:
                offset = int(fields["offset_byte"], 10)
                length = int(fields["length_byte"], 10)
            except ValueError as exc:
                raise ManifestError(f"chunk {index:03d}: offset/length is not decimal") from exc
            ends.append(Chunk(index, offset, length, fields["sha256"]))
            end_line_positions.append(line_no)
        if line.strip() == completion_marker or line.startswith(completion_marker + " "):
            complete_positions.append(line_no)

    if profile == "userdata":
        expected_indices = list(range(TOTAL_CHUNKS))
        expected_extents = {i: (i * CHUNK_BYTES, CHUNK_BYTES if i < FULL_CHUNKS else TAIL_BYTES) for i in expected_indices}
        total_bytes = TOTAL_BYTES
    elif profile == "smoke-one-chunk":
        expected_indices = [0]
        expected_extents = {0: (0, CHUNK_BYTES)}
        total_bytes = CHUNK_BYTES
    else:
        raise ManifestError(f"unsupported parser profile: {profile}")
    if begins != expected_indices:
        raise ManifestError(f"CHUNK_BEGIN count/index/order must match profile {profile}")
    end_indices = [chunk.index for chunk in ends]
    if end_indices != expected_indices:
        raise ManifestError(f"CHUNK_END count/index/order must match profile {profile}")
    if len(complete_positions) != 1:
        raise ManifestError(f"expected exactly one {completion_marker} marker")
    if not end_line_positions or complete_positions[0] <= end_line_positions[-1]:
        raise ManifestError(f"{completion_marker} must follow all CHUNK_END records")
    if profile == "smoke-one-chunk":
        required_markers = ("RESCUE_ALIVE", "CAPTURE_TEST_BEGIN", "HASH_PROGRESS 1/1", "CAPTURE_TEST_END")
        exact_line_positions = {}
        for marker in required_markers:
            positions = [i for i, line in enumerate(lines) if line.strip() == marker]
            if len(positions) != 1:
                raise ManifestError(f"smoke transcript requires exactly one {marker!r} line")
            exact_line_positions[marker] = positions[0]
        if not (exact_line_positions["RESCUE_ALIVE"] < exact_line_positions["CAPTURE_TEST_BEGIN"]
                < end_line_positions[0] < complete_positions[0]
                < exact_line_positions["CAPTURE_TEST_END"]):
            raise ManifestError("smoke marker ordering is invalid")
        if ends[0].sha256 != SMOKE_SHA256:
            raise ManifestError("smoke digest does not match the authorized fixed test payload")

    for chunk in ends:
        expected_offset, expected_length = expected_extents[chunk.index]
        if chunk.offset_byte != expected_offset:
            raise ManifestError(f"chunk {chunk.index:03d}: wrong offset {chunk.offset_byte}")
        if chunk.length_byte != expected_length:
            raise ManifestError(f"chunk {chunk.index:03d}: wrong length {chunk.length_byte}")
    if ends[-1].offset_byte + ends[-1].length_byte != total_bytes:
        raise ManifestError(f"final chunk does not end at exact {profile} byte size")
    return ends


def build_manifest_bytes(chunks: list[Chunk]) -> tuple[bytes, bytes, str]:
    sha_lines = [
        f"{c.sha256}  chunk={c.index:03d} offset={c.offset_byte} length={c.length_byte}\n"
        for c in chunks
    ]
    sha_bytes = "".join(sha_lines).encode("ascii")
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(("index", "offset_byte", "length_byte", "sha256"))
    for c in chunks:
        writer.writerow((f"{c.index:03d}", c.offset_byte, c.length_byte, c.sha256))
    csv_bytes = output.getvalue().encode("ascii")
    combined = hashlib.sha256(sha_bytes + b"\0" + csv_bytes).hexdigest()
    return sha_bytes, csv_bytes, combined


def write_new(path: Path, data: bytes) -> None:
    """Create-only output: a parser rerun never silently overwrites evidence."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as handle:
        handle.write(data)
        handle.flush()
        import os

        os.fsync(handle.fileno())


def parse_capture(
    raw_path: Path,
    profile: str = "userdata",
    completion_marker: str = "PRE_MANIFEST_COMPLETE",
) -> list[Chunk]:
    return parse_transcript_bytes(_load_lossless_rx(raw_path), profile, completion_marker)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw_capture", type=Path, help="closed JSONL/base64 raw serial capture")
    parser.add_argument("--out-prefix", type=Path, required=True)
    parser.add_argument("--profile", choices=("userdata", "smoke-one-chunk"), default="userdata")
    parser.add_argument("--completion-marker", choices=("PRE_MANIFEST_COMPLETE", "POST_MANIFEST_COMPLETE"), default="PRE_MANIFEST_COMPLETE")
    parser.add_argument("--decoded-transcript-out", type=Path)
    parser.add_argument("--report-out", type=Path)
    parser.add_argument("--raw-sha256-out", type=Path)
    parser.add_argument("--reparse-check", action="store_true")
    parser.add_argument("--reparse-report-out", type=Path)
    args = parser.parse_args(argv)
    try:
        raw_digest_before = hashlib.sha256(args.raw_capture.read_bytes()).hexdigest()
        received = _load_lossless_rx(args.raw_capture)
        chunks = parse_transcript_bytes(received, args.profile, args.completion_marker)
        sha_bytes, csv_bytes, combined = build_manifest_bytes(chunks)
        sha_path = args.out_prefix.with_suffix(".sha256")
        csv_path = args.out_prefix.with_suffix(".csv")
        write_new(sha_path, sha_bytes)
        write_new(csv_path, csv_bytes)
        if args.decoded_transcript_out is not None:
            write_new(args.decoded_transcript_out, received)
        raw_digest_after = hashlib.sha256(args.raw_capture.read_bytes()).hexdigest()
        if raw_digest_before != raw_digest_after:
            raise ManifestError("raw journal changed while parsing")

        reparse_details = "not requested"
        if args.reparse_check:
            with tempfile.TemporaryDirectory(prefix="m17b-s3h3-reparse-") as tmp:
                tmpdir = Path(tmp)
                temp_sha = tmpdir / "userdata-pre-chunks.sha256"
                temp_csv = tmpdir / "userdata-pre-manifest.csv"
                first = parse_capture(args.raw_capture, args.profile, args.completion_marker)
                first_sha, first_csv, first_combined = build_manifest_bytes(first)
                write_new(temp_sha, first_sha)
                write_new(temp_csv, first_csv)
                first_pair = (hashlib.sha256(temp_sha.read_bytes()).hexdigest(), hashlib.sha256(temp_csv.read_bytes()).hexdigest(), first_combined)
                temp_sha.unlink()
                temp_csv.unlink()
                second = parse_capture(args.raw_capture, args.profile, args.completion_marker)
                second_sha, second_csv, second_combined = build_manifest_bytes(second)
                write_new(temp_sha, second_sha)
                write_new(temp_csv, second_csv)
                second_pair = (hashlib.sha256(temp_sha.read_bytes()).hexdigest(), hashlib.sha256(temp_csv.read_bytes()).hexdigest(), second_combined)
                if first_pair != second_pair:
                    raise ManifestError("raw-only reparse outputs differ")
            if hashlib.sha256(args.raw_capture.read_bytes()).hexdigest() != raw_digest_before:
                raise ManifestError("raw journal changed during reparse test")
            reparse_details = "PASS; temporary manifests deleted and regenerated from raw only; output hashes identical; raw unchanged"

        report_lines = [
            f"parser_profile={args.profile}", f"parsed_chunks={len(chunks)}",
            f"chunk_000_sha256={chunks[0].sha256}",
            f"completion_marker={args.completion_marker}",
            f"completion_marker_present={'present' if args.completion_marker.encode('ascii') in received else 'absent'}",
            f"capture_test_begin={'present' if b'CAPTURE_TEST_BEGIN' in received else 'absent'}",
            f"capture_test_end={'present' if b'CAPTURE_TEST_END' in received else 'absent'}",
            f"raw_journal_sha256_before={raw_digest_before}",
            f"raw_journal_sha256_after={raw_digest_after}",
            f"combined_manifest_sha256={combined}",
            f"raw_only_reparse={reparse_details}",
            "MANIFEST_VALID=YES",
        ]
        if args.report_out is not None:
            write_new(args.report_out, ("\n".join(report_lines) + "\n").encode("utf-8"))
        if args.raw_sha256_out is not None:
            write_new(args.raw_sha256_out, f"{raw_digest_after}  {args.raw_capture.name}\n".encode("ascii"))
        if args.reparse_report_out is not None:
            write_new(args.reparse_report_out, ("# Raw-only reparse check\n\n" + reparse_details + f"\n\nraw_sha256={raw_digest_after}\ncombined_manifest_sha256={combined}\n").encode("utf-8"))
    except (ManifestError, OSError) as exc:
        print(f"MANIFEST_INVALID: {exc}", file=sys.stderr)
        return 2
    print(f"parsed_chunks={len(chunks)}")
    print(f"sha256_manifest={hashlib.sha256(sha_bytes).hexdigest()}")
    print(f"csv_manifest={hashlib.sha256(csv_bytes).hexdigest()}")
    print(f"combined_manifest={combined}")
    print("MANIFEST_VALID=YES")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
