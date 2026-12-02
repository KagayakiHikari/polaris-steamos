#!/usr/bin/env python3
"""Offline validation and report generation for M1.7B-S3H3R evidence."""

from __future__ import annotations

import base64
import csv
import hashlib
import json
import re
import statistics
from datetime import datetime
from pathlib import Path

from m1_7b_s3h3a_manifest import build_manifest_bytes, parse_capture


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "artifacts" / "M1.7B-S3H3R"
RAW = OUT / "userdata-pre-rescan-serial-raw.jsonl"
TOTAL_BYTES = 57_453_555_712
TOTAL_SECTORS = 112_213_976
FULL_BYTES = 536_870_912
TAIL_BYTES = 8_368_128


def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(f"AUDIT_FAIL: {message}")


def load_events(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def rx_bytes(events: list[dict]) -> bytes:
    return b"".join(
        base64.b64decode(event["data_b64"], validate=True)
        for event in events
        if event.get("type") == "rx"
    )


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def stat_values(text: str, label: str) -> list[int]:
    match = re.search(r"^" + re.escape(label) + r":\s*([0-9 ]+)", text, re.M)
    require(match is not None, f"missing block stat {label}")
    return [int(value) for value in match.group(1).split()]


def capture_text(path: Path) -> str:
    return rx_bytes(load_events(path)).decode("latin-1").replace("\r\n", "\n")


def main() -> None:
    raw_hash = digest(RAW)
    events = load_events(RAW)
    require(events[0].get("type") == "session_start", "raw header missing")
    require(events[-1].get("type") == "session_end", "raw footer missing")
    footer = events[-1]
    require(
        footer.get("status") == "complete"
        and footer.get("completion_marker_observed") is True
        and footer.get("prompt_observed") is True,
        "capture footer is incomplete",
    )
    body = events[1:-1]
    require([event.get("seq") for event in body] == list(range(1, len(body) + 1)), "event sequence has a gap")
    rx_events = [event for event in body if event.get("type") == "rx"]
    tx_events = [event for event in body if event.get("type") == "tx"]
    require(len(tx_events) == 1, "expected exactly one scan-command TX")
    cursor = 0
    for event in rx_events:
        payload = base64.b64decode(event["data_b64"], validate=True)
        require(event.get("offset") == cursor and event.get("length") == len(payload), "RX offset/length mismatch")
        cursor += len(payload)
    require(cursor == footer.get("rx_bytes"), "RX total differs from footer")

    transcript = rx_bytes(events).decode("latin-1")
    lines = transcript.splitlines()
    if lines and lines[0].startswith("/ # CHUNK_BEGIN "):
        lines[0] = lines[0][4:]
    begins = [int(m.group(1)) for line in lines if (m := re.match(r"^CHUNK_BEGIN\s+(\d{3})\b", line))]
    ends = [int(m.group(1)) for line in lines if (m := re.match(r"^CHUNK_END\s+(\d{3})\b", line))]
    require(begins == list(range(108)), "CHUNK_BEGIN indexes are not exactly 000..107")
    require(ends == list(range(108)), "CHUNK_END indexes are not exactly 000..107")
    require(sum(line.strip() == "PRE_MANIFEST_COMPLETE" for line in lines) == 1, "completion marker count is not one")
    require(any(line.strip() == "HASH_PROGRESS 108/108" for line in lines), "final progress marker missing")
    require("CHUNK_FAIL" not in transcript, "device emitted CHUNK_FAIL")

    chunks = parse_capture(RAW)
    sha_bytes, csv_bytes, combined_hash = build_manifest_bytes(chunks)
    sha_path = OUT / "userdata-pre-chunks.sha256"
    csv_path = OUT / "userdata-pre-manifest.csv"
    require(sha_path.read_bytes() == sha_bytes, "SHA list differs from raw-only parser output")
    require(csv_path.read_bytes() == csv_bytes, "CSV differs from raw-only parser output")
    with csv_path.open(newline="", encoding="ascii") as handle:
        rows = list(csv.DictReader(handle))
    require(len(rows) == 108, "manifest row count is not 108")
    coverage = 0
    for index, row in enumerate(rows):
        offset, length = int(row["offset_byte"]), int(row["length_byte"])
        expected_length = FULL_BYTES if index < 107 else TAIL_BYTES
        require(row["index"] == f"{index:03d}", f"wrong manifest index at row {index}")
        require(offset == coverage == index * FULL_BYTES, f"gap/overlap or wrong offset at row {index}")
        require(length == expected_length, f"wrong chunk length at row {index}")
        require(re.fullmatch(r"[0-9a-f]{64}", row["sha256"]) is not None, f"invalid digest at row {index}")
        coverage = offset + length
    require(coverage == TOTAL_BYTES, "manifest does not cover exact userdata size")
    parser_report = (OUT / "userdata-pre-manifest-validation.txt").read_text(encoding="utf-8")
    reparse_report = (OUT / "userdata-pre-reparse-validation.txt").read_text(encoding="utf-8")
    require("MANIFEST_VALID=YES" in parser_report and "PASS" in reparse_report, "parser/reparse gate failed")
    sidecar = (OUT / "userdata-pre-rescan-serial-raw.sha256").read_text(encoding="ascii").split()[0]
    require(sidecar == raw_hash and digest(RAW) == raw_hash, "raw SHA sidecar mismatch or journal changed")

    pre_path = OUT / "preflight-serial-raw.jsonl"
    post_path = OUT / "post-counter-serial-raw.jsonl"
    pre_events, post_events = load_events(pre_path), load_events(post_path)
    require(pre_events[-1].get("prompt_observed") is True, "preflight prompt missing")
    require(post_events[-1].get("prompt_observed") is True, "post-scan prompt missing")
    pre_text, post_text = capture_text(pre_path), capture_text(post_path)
    mounts = pre_text.split("PRE_MOUNTS_BEGIN\n", 1)[1].split("PRE_MOUNTS_END", 1)[0]
    swaps = pre_text.split("PRE_SWAPS_BEGIN\n", 1)[1].split("PRE_SWAPS_END", 1)[0]
    require("/dev/sda21" not in mounts, "userdata was mounted at preflight")
    require(not [line for line in swaps.splitlines() if line.strip() and not line.startswith("Filename")], "swap was active")
    require(re.search(r"(?m)^USERDATA_SECTORS:112213976\r?$", pre_text) is not None, "preflight size mismatch")
    require(re.search(r"(?m)^USERDATA_SECTORS_POST:112213976\r?$", post_text) is not None, "post size mismatch")
    read_ahead = re.search(r"(?m)^READ_AHEAD_KB:(\d+)\r?$", pre_text)
    require(read_ahead is not None, "read_ahead_kb not captured")

    idle = {
        (timepoint, device): stat_values(pre_text, f"{timepoint}_{device.upper()}")
        for timepoint in ("T0", "T1", "T2")
        for device in ("sda", "sda21")
    }
    require(
        all(idle[(t, d)][4] == idle[(t, d)][6] == 0 for t in ("T0", "T1", "T2") for d in ("sda", "sda21")),
        "idle write-side counters are nonzero",
    )
    require(
        all(idle[(a, d)][4:7:2] == idle[(b, d)][4:7:2] for a, b in (("T0", "T1"), ("T1", "T2")) for d in ("sda", "sda21")),
        "idle write-side counters changed",
    )
    pre_sda, pre_part = stat_values(pre_text, "PRE_SDA_STAT"), stat_values(pre_text, "PRE_SDA21_STAT")
    post_sda, post_part = stat_values(post_text, "POST_SDA_STAT"), stat_values(post_text, "POST_SDA21_STAT")
    write_deltas = {
        "/dev/sda writes completed": post_sda[4] - pre_sda[4],
        "/dev/sda sectors written": post_sda[6] - pre_sda[6],
        "/dev/sda21 writes completed": post_part[4] - pre_part[4],
        "/dev/sda21 sectors written": post_part[6] - pre_part[6],
    }
    parent_read, part_read = post_sda[2] - pre_sda[2], post_part[2] - pre_part[2]
    require(all(value == 0 for value in write_deltas.values()), "write counter activity observed")

    begin_times: dict[str, datetime] = {}
    end_times: dict[str, datetime] = {}
    pending = ""
    for event in rx_events:
        timestamp = datetime.fromisoformat(event["host_utc"].replace("Z", "+00:00"))
        pending += base64.b64decode(event["data_b64"]).decode("latin-1")
        while "\n" in pending:
            line, pending = pending.split("\n", 1)
            line = line.removesuffix("\r")
            if line.startswith("/ # CHUNK_BEGIN "):
                line = line[4:]
            if match := re.match(r"^CHUNK_BEGIN\s+(\d{3})\b", line):
                begin_times[match.group(1)] = timestamp
            if match := re.match(r"^CHUNK_END\s+(\d{3})\b", line):
                end_times[match.group(1)] = timestamp
    require(len(begin_times) == len(end_times) == 108, "host timing markers incomplete")
    durations = {f"{i:03d}": (end_times[f"{i:03d}"] - begin_times[f"{i:03d}"]).total_seconds() for i in range(108)}
    first_four = [durations[f"{i:03d}"] for i in range(4)]
    median_first_four, max_first_four = statistics.median(first_four), max(first_four)
    total_seconds = (end_times["107"] - begin_times["000"]).total_seconds()
    parent_extra, partition_extra = parent_read - TOTAL_SECTORS, part_read - TOTAL_SECTORS
    extra_pattern = "REPRODUCED" if partition_extra == 219_136 else "NOT REPRODUCED"

    performance = ["chunk_index,begin_utc,end_utc,duration_seconds"]
    for i in range(4):
        key = f"{i:03d}"
        performance.append(
            f"{key},{begin_times[key].isoformat()},{end_times[key].isoformat()},{durations[key]:.6f}"
        )
    performance += [
        "",
        "metric,value_seconds",
        f"median_first4,{median_first_four:.6f}",
        f"max_first4,{max_first_four:.6f}",
        f"total_scan_chunk000_to_107,{total_seconds:.6f}",
    ]

    counter_report = (
        "Idle baseline T0/T1/T2 (two 10-second intervals): write-side counters remained stable at zero.\n\n"
        f"/dev/sda pre: {' '.join(map(str, pre_sda))}\n/dev/sda post: {' '.join(map(str, post_sda))}\n"
        f"/dev/sda21 pre: {' '.join(map(str, pre_part))}\n/dev/sda21 post: {' '.join(map(str, post_part))}\n\n"
        + "\n".join(f"{name} delta: {value}" for name, value in write_deltas.items())
        + f"\n/dev/sda sectors read delta: {parent_read}\n/dev/sda21 sectors read delta: {part_read}\n"
        "No mount, filesystem repair, or write command was issued.\n"
    )
    read_report = (
        f"Runtime read_ahead_kb: {read_ahead.group(1)} KiB (read-only).\n\n"
        f"/dev/sda sectors-read delta: {parent_read}\n/dev/sda21 sectors-read delta: {part_read}\n"
        f"Logical userdata geometry: {TOTAL_SECTORS} sectors.\n"
        f"Extra read-counter pattern: partition {partition_extra} sectors ({extra_pattern}); parent {parent_extra} sectors.\n\n"
        "Block-stat accounting does not establish a logical out-of-range read or physical-media overread.\n"
    )
    geometry_report = (
        f"Raw journal SHA-256: {raw_hash}\nSession footer: complete; completion marker and prompt observed.\n"
        "The first raw transcript line contains the waiting prompt prefix '/ # ' adjacent to CHUNK_BEGIN 000. "
        "The parser removes that prefix only in its decoded analysis; raw journal bytes are unchanged.\n"
        "CHUNK_BEGIN indexes: 108/108, exactly 000..107 once.\n"
        "CHUNK_END indexes: 108/108, exactly 000..107 once.\n"
        "Manifest rows: 108; digest format: 64 lowercase hex.\n"
        f"Chunks 000..106: {FULL_BYTES} bytes each; chunk 107: {TAIL_BYTES} bytes.\n"
        f"Coverage: [0, {coverage}) bytes; gaps: none; overlaps: none; duplicates: none.\n"
        "PRE_MANIFEST_COMPLETE: once; HASH_PROGRESS 108/108 present; CHUNK_FAIL absent.\n"
        "Manifest parser: valid. Raw-only reparse: PASS; raw SHA unchanged.\n"
    )
    audit = {
        "id": "M1.7B-S3H3R",
        "classification": "M1.7B-S3 USERDATA PRE-MANIFEST COMPLETE",
        "rescue": {"vid_pid": "VID_18D1:PID_D001", "com": "COM3", "kernel": "7.1.0-rc1-sdm845-g85f1df2a4ec7", "prompt_returned": True},
        "scan": {"chunks_begun": 108, "chunks_completed": 108, "expected": 108, "userdata_sectors": TOTAL_SECTORS, "userdata_bytes": TOTAL_BYTES, "manifest_valid": True, "coverage_end": coverage, "rx_bytes": footer["rx_bytes"]},
        "raw": {"sha256": raw_hash, "sidecar_matches": sidecar == raw_hash, "unchanged_after_parse": digest(RAW) == raw_hash},
        "manifest": {"chunks_sha256_file_sha256": digest(sha_path), "csv_sha256": digest(csv_path), "combined_sha256": combined_hash, "raw_only_reparse": "PASS"},
        "counters": {"write_deltas": write_deltas, "sda_read_sectors_delta": parent_read, "sda21_read_sectors_delta": part_read, "extra_read_sectors_vs_logical": partition_extra, "read_ahead_kb": int(read_ahead.group(1))},
        "performance": {"first_four_seconds": first_four, "median_first_four_seconds": median_first_four, "max_first_four_seconds": max_first_four, "total_scan_seconds": total_seconds},
        "safety": {"fastboot_boot": 0, "flash": 0, "erase": 0, "format": 0, "reboot": 0, "edl": 0, "ufs_raw_scan": 1, "ufs_mount_ro": 0, "ufs_mount_rw": 0, "ufs_intentional_write": 0, "persistent_write": 0, "sync": 0},
    }
    outputs = {
        "userdata-pre-counter-audit.txt": counter_report,
        "userdata-pre-chunk-performance.csv": "\n".join(performance) + "\n",
        "userdata-pre-read-counter-analysis.md": read_report,
        "userdata-pre-geometry-audit.txt": geometry_report,
        "audit-report.json": json.dumps(audit, indent=2, ensure_ascii=False) + "\n",
    }
    for name, content in outputs.items():
        with (OUT / name).open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(content)
            handle.flush()
            import os
            os.fsync(handle.fileno())
    require(digest(RAW) == raw_hash, "raw journal changed while writing offline reports")
    print(json.dumps({"classification": audit["classification"], "raw_sha256": raw_hash, "write_deltas": list(write_deltas.values()), "read_deltas": [parent_read, part_read], "extra_read": partition_extra, "read_ahead_kb": int(read_ahead.group(1)), "first_four_seconds": first_four, "median_first_four": median_first_four, "max_first_four": max_first_four, "total_scan_seconds": total_seconds}, ensure_ascii=False))


if __name__ == "__main__":
    main()
