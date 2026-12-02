#!/usr/bin/env python3
"""Analyze one CPU case produced by run-case.sh; never reads device sysfs."""
from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
import sys
from pathlib import Path
from typing import Any


class Hold(Exception):
    pass


def require(ok: bool, message: str) -> None:
    if not ok:
        raise Hold(message)


def _number(raw: str, name: str, *, integer: bool = False) -> float | int:
    try:
        value = int(raw, 10) if integer else float(raw)
    except (TypeError, ValueError) as exc:
        raise Hold(f"invalid {name}: {raw!r}") from exc
    if not math.isfinite(float(value)):
        raise Hold(f"non-finite {name}")
    return value


def read_benchmark(path: Path) -> tuple[dict[str, str], list[dict[str, str]], dict[str, str]]:
    metadata: dict[str, str] = {}
    done: dict[str, str] = {}
    header: list[str] | None = None
    rows: list[dict[str, str]] = []
    try:
        lines = path.read_text(encoding="ascii").splitlines()
    except OSError as exc:
        raise Hold(f"benchmark output missing: {exc}") from exc
    for line in lines:
        if line.startswith("#META "):
            for part in line[6:].split():
                if "=" in part:
                    key, value = part.split("=", 1)
                    metadata[key] = value
        elif line.startswith("#DONE "):
            for part in line[6:].split():
                if "=" in part:
                    key, value = part.split("=", 1)
                    done[key] = value
        elif line and not line.startswith("#"):
            if header is None:
                header = next(csv.reader([line]))
                require(header == ["elapsed_s", "interval_s", "worker_index", "cpu",
                                   "work_units", "checksum_hex"],
                        "benchmark CSV header mismatch")
            else:
                values = next(csv.reader([line]))
                require(len(values) == len(header), "benchmark CSV column count mismatch")
                rows.append(dict(zip(header, values)))
    require(bool(metadata), "benchmark metadata missing")
    require(done.get("status") == "complete", "benchmark did not complete")
    require(header is not None and bool(rows), "benchmark samples missing")
    return metadata, rows, done


def read_telemetry(path: Path) -> list[dict[str, float]]:
    """Read run-case.sh telemetry.log: thermal records followed by sample records."""
    try:
        lines = path.read_text(encoding="ascii", errors="strict").splitlines()
    except OSError as exc:
        raise Hold(f"telemetry log missing: {exc}") from exc
    samples: list[dict[str, float]] = []
    pending: list[tuple[str, int]] = []
    pending_cooling: list[tuple[str, int]] = []
    for line in lines:
        fields = line.split(",")
        if fields[0] == "thermal":
            require(len(fields) == 3, "malformed thermal record")
            try:
                temp = int(fields[2], 10)
            except ValueError as exc:
                raise Hold("invalid thermal sample") from exc
            require(0 <= temp <= 200000, "thermal sample outside parser bounds")
            pending.append((fields[1], temp))
        elif fields[0] == "cooling":
            require(len(fields) == 3, "malformed cooling record")
            try:
                state = int(fields[2], 10)
            except ValueError as exc:
                raise Hold("invalid cooling state") from exc
            require(state >= 0, "negative cooling state")
            pending_cooling.append((fields[1], state))
        elif fields[0] == "sample":
            require(len(fields) == 9, "malformed sample record")
            uptime, batt_temp, soc, voltage, current, max_temp, p0_freq, p4_freq = fields[1:]
            require(len(pending) >= 23, "thermal inventory has fewer than 23 zones")
            computed_max = max(value for _, value in pending)
            recorded_max = int(max_temp, 10)
            require(computed_max == recorded_max, "sample max temperature disagrees with zone records")
            samples.append({
                "uptime_s": float(_number(uptime, "uptime")),
                "battery_temp_tenths_c": float(_number(batt_temp, "battery temperature")),
                "battery_capacity_pct": float(_number(soc, "battery capacity")),
                "battery_voltage_uv": float(_number(voltage, "battery voltage")),
                "battery_current_ua": float(_number(current, "battery current")),
                "max_temp_mc": float(recorded_max),
                "policy0_cur_khz": float(_number(p0_freq, "policy0 frequency")),
                "policy4_cur_khz": float(_number(p4_freq, "policy4 frequency")),
                "cooling_device_count": float(len(pending_cooling)),
                "max_cooling_state": float(max((state for _, state in pending_cooling), default=0)),
            })
            pending.clear()
            pending_cooling.clear()
        else:
            raise Hold(f"unknown telemetry record: {fields[0]!r}")
    require(not pending, "trailing thermal records without a sample")
    require(not pending_cooling, "trailing cooling records without a sample")
    require(len(samples) >= 2, "too few telemetry samples")
    # run-case.sh records one cold pre-load sample before launching the benchmark.
    active = samples[1:]
    require(active, "no loaded telemetry samples")
    origin = active[0]["uptime_s"]
    for item in active:
        # Preserve real monotonic timestamps; telemetry reads are not one-second bins.
        item["elapsed_s"] = item["uptime_s"] - origin
    return active


def read_caps(path: Path) -> dict[int, tuple[int, int]]:
    caps: dict[int, tuple[int, int]] = {}
    try:
        lines = path.read_text(encoding="ascii").splitlines()
    except OSError as exc:
        raise Hold(f"cap ownership record missing: {exc}") from exc
    for line in lines:
        fields = line.split()
        require(len(fields) == 3, "malformed cap ownership record")
        policy_name = Path(fields[0]).name
        require(policy_name.startswith("policy"), "unexpected policy path")
        try:
            policy = int(policy_name[6:], 10)
            old, requested = int(fields[1], 10), int(fields[2], 10)
        except ValueError as exc:
            raise Hold("invalid cap ownership values") from exc
        require(policy in (0, 4) and policy not in caps, "unexpected/duplicate policy")
        require(old > 0 and requested > 0 and requested <= old, "invalid cap bounds")
        caps[policy] = (old, requested)
    require(set(caps) == {0, 4}, "both policy0 and policy4 cap records are required")
    return caps


def _mean(values: list[float]) -> float:
    return statistics.fmean(values)


def _cv(values: list[float]) -> float:
    mean = _mean(values)
    return statistics.pstdev(values) / mean if mean else float("inf")


def _slope_per_minute(times: list[float], values: list[float]) -> float:
    tbar, ybar = _mean(times), _mean(values)
    denom = sum((t - tbar) ** 2 for t in times)
    if denom == 0:
        return 0.0
    slope_per_second = sum((t - tbar) * (y - ybar) for t, y in zip(times, values)) / denom
    return slope_per_second * 60.0


def _case_status(path: Path, filename: str) -> str:
    try:
        value = (path / filename).read_text(encoding="ascii").strip()
    except OSError as exc:
        raise Hold(f"{filename} missing: {exc}") from exc
    require(value == "0", f"{filename} is {value!r}")
    return value


def analyze_case(case_dir: Path, *, stopline_mc: int | None = 50000,
                 preferred_temp_mc: int = 48000, battery_stop_tenths_c: int = 400) -> dict[str, Any]:
    policy_file = case_dir / "thermal-policy"
    thermal_policy = "legacy-low-temperature"
    if policy_file.exists():
        thermal_policy = policy_file.read_text(encoding="ascii").strip()
        require(thermal_policy in ("kernel", "low-temperature"), "unknown thermal policy")
        if thermal_policy == "kernel":
            stopline_mc = None
    _case_status(case_dir, "case.rc")
    _case_status(case_dir, "restore.rc")
    metadata, bench_rows, done = read_benchmark(case_dir / "throughput.csv")
    telemetry = read_telemetry(case_dir / "telemetry.log")
    caps = read_caps(case_dir / "caps.before")

    try:
        duration = int(metadata["requested_seconds"], 10)
        workers = int(metadata["workers"], 10)
        cpus = [int(cpu, 10) for cpu in metadata["cpus"].split(",")]
    except (KeyError, ValueError) as exc:
        raise Hold("invalid benchmark metadata values") from exc
    require(1 <= duration <= 900, "benchmark duration outside 1..900 seconds")
    require(workers in (4, 8) and len(cpus) == workers and len(set(cpus)) == workers,
            "benchmark worker/CPU set mismatch")
    require(int(done.get("rows", "-1"), 10) == len(bench_rows), "benchmark row count mismatch")
    require(len(telemetry) >= 2, "too few loaded telemetry samples")
    telemetry_times = [item["elapsed_s"] for item in telemetry]
    gaps = [b - a for a, b in zip(telemetry_times, telemetry_times[1:])]
    require(all(gap > 0 for gap in gaps), "telemetry timestamps are not strictly increasing")
    max_gap = max(gaps)
    require(max_gap <= 3.0, f"telemetry gap exceeds 3 seconds ({max_gap:.3f})")
    require(telemetry_times[0] <= 2.0, "telemetry begins more than 2 seconds after load start")
    require(duration - telemetry_times[-1] <= 2.0,
            "telemetry ends more than 2 seconds before requested benchmark end")
    require(telemetry_times[-1] <= duration + 2.0,
            "telemetry extends more than 2 seconds past requested benchmark end")

    # CPU IDs are from the reviewed Polaris policy grouping used by run-case.sh.
    if cpus == [0, 1, 2, 3]:
        mode, active_policies = "small4", (0,)
    elif cpus == [4, 5, 6, 7]:
        mode, active_policies = "big4", (4,)
    elif cpus == list(range(8)):
        mode, active_policies = "dual8", (0, 4)
    else:
        raise Hold("CPU set is not one of the reviewed 4-thread/8-thread layouts")
    require(int(metadata["workers"], 10) == len(cpus), "worker count mismatch")

    bench_by_second: dict[int, dict[int, dict[str, float]]] = {}
    cpu_by_worker: dict[int, int] = {}
    for row in bench_rows:
        second = int(_number(row["elapsed_s"], "elapsed_s", integer=True))
        worker = int(_number(row["worker_index"], "worker_index", integer=True))
        cpu = int(_number(row["cpu"], "cpu", integer=True))
        interval = float(_number(row["interval_s"], "interval_s"))
        units = int(_number(row["work_units"], "work_units", integer=True))
        checksum = row["checksum_hex"]
        require(1 <= second <= duration, "benchmark second outside requested interval")
        require(0.5 <= interval <= 1.5, "benchmark sample interval outside 0.5..1.5 seconds")
        require(0 <= worker < workers and cpu == cpus[worker], "worker CPU affinity record mismatch")
        require(units > 0 and checksum and int(checksum, 16) != 0, "empty workload/checksum")
        require(worker not in bench_by_second.setdefault(second, {}), "duplicate worker sample")
        bench_by_second[second][worker] = {"rate": units / interval, "cpu": float(cpu)}
        if worker in cpu_by_worker:
            require(cpu_by_worker[worker] == cpu, "worker CPU changed")
        cpu_by_worker[worker] = cpu

    expected_seconds = set(range(1, duration + 1))
    require(set(bench_by_second) == expected_seconds, "benchmark second coverage incomplete")
    throughput: list[float] = []
    temperatures = [item["max_temp_mc"] for item in telemetry]
    freq_rows: dict[int, list[float]] = {policy: [] for policy in active_policies}
    below_cap: dict[int, list[bool]] = {policy: [] for policy in active_policies}
    for sample in telemetry:
        if stopline_mc is not None:
            require(sample["max_temp_mc"] < stopline_mc,
                    f"thermal stop line crossed at elapsed {sample['elapsed_s']:.2f}s")
        require(sample["battery_temp_tenths_c"] < battery_stop_tenths_c,
                f"battery stop line crossed at elapsed {sample['elapsed_s']:.2f}s")
        for policy in active_policies:
            cur = sample[f"policy{policy}_cur_khz"]
            require(cur > 0, f"policy{policy} actual frequency missing")
            freq_rows[policy].append(cur)
            below_cap[policy].append(cur < caps[policy][1] * 0.90)
    for second in range(1, duration + 1):
        by_worker = bench_by_second[second]
        require(set(by_worker) == set(range(workers)), f"worker samples missing at second {second}")
        throughput.append(sum(sample["rate"] for sample in by_worker.values()))

    half = duration // 2
    late_start = max(1, half + 1)
    late_seconds = list(range(late_start, duration + 1))
    late_tput = [throughput[s - 1] for s in late_seconds]
    late_telemetry = [item for item in telemetry if item["elapsed_s"] >= duration / 2.0]
    require(len(late_telemetry) >= 2, "too few telemetry samples in second half")
    late_temp_c = [item["max_temp_mc"] / 1000.0 for item in late_telemetry]
    late_times = [item["elapsed_s"] for item in late_telemetry]
    tput_cv = _cv(late_tput)
    temp_slope = _slope_per_minute(late_times, late_temp_c)
    steady = (len(late_seconds) >= 30 and tput_cv <= 0.10 and abs(temp_slope) <= 0.5)
    result: dict[str, Any] = {
        "schema": "n25-cpu-sustain-analysis-v2" if policy_file.exists() else "n25-cpu-sustain-analysis-v1",
        "status": "MEASURED",
        "mode": mode,
        "thermal_policy": thermal_policy,
        "requested_duration_s": duration,
        "workers": workers,
        "cpus": cpus,
        "active_policies": list(active_policies),
        "policy_caps_khz": {str(p): caps[p][1] for p in active_policies},
        "samples": {"throughput_seconds": duration, "telemetry_points": len(telemetry),
                    "telemetry_max_gap_s": max_gap,
                    "telemetry_coverage_start_s": telemetry_times[0],
                    "telemetry_coverage_end_s": telemetry_times[-1]},
        "late_window": {"throughput_first_second": late_start,
                        "throughput_last_second": duration,
                        "throughput_count": len(late_seconds),
                        "telemetry_start_s": duration / 2.0,
                        "telemetry_count": len(late_telemetry)},
        "throughput_work_units_s": {
            "first_half_mean": _mean(throughput[:half]) if half else None,
            "second_half_mean": _mean(late_tput),
            "second_half_cv": tput_cv,
            "second_over_first_ratio": _mean(late_tput) / _mean(throughput[:half]) if half and _mean(throughput[:half]) else None,
        },
        "temperature_mc": {"maximum": max(temperatures), "late_mean": _mean(late_temp_c) * 1000.0,
                           "late_maximum": max(item["max_temp_mc"] for item in late_telemetry),
                           "late_slope_c_per_min": temp_slope, "stopline_mc": stopline_mc,
                           "preferred_late_ceiling_mc": preferred_temp_mc,
                           "preferred_late_ceiling_met": max(item["max_temp_mc"] for item in late_telemetry) <= preferred_temp_mc},
        "cooling": {"device_count_min": min(item["cooling_device_count"] for item in telemetry),
                    "max_state_observed": max(item["max_cooling_state"] for item in telemetry)},
        "frequency_khz": {},
        "measurement_steady_state_candidate": steady,
        "steady_state_rule": "late-half >=30 samples, throughput CV <=0.10, abs temperature slope <=0.5 C/min",
        "below_90pct_requested_cap_fraction": {},
        "limits": {"thermal_stopline_crossed": None if stopline_mc is None else False,
                   "best_mode_claim": False},
        "battery": {
            "temp_tenths_c_min": min(item["battery_temp_tenths_c"] for item in telemetry),
            "temp_tenths_c_max": max(item["battery_temp_tenths_c"] for item in telemetry),
            "capacity_pct_min": min(item["battery_capacity_pct"] for item in telemetry),
            "voltage_uv_min": min(item["battery_voltage_uv"] for item in telemetry),
            "voltage_uv_max": max(item["battery_voltage_uv"] for item in telemetry),
        },
    }
    for policy in active_policies:
        values = freq_rows[policy]
        result["frequency_khz"][str(policy)] = {
            "mean": _mean(values),
            "late_mean": _mean([item[f"policy{policy}_cur_khz"] for item in late_telemetry]),
            "requested_cap": caps[policy][1],
            "late_below_90pct_cap_fraction": sum(
                item[f"policy{policy}_cur_khz"] < caps[policy][1] * 0.90
                for item in late_telemetry) / len(late_telemetry),
        }
        result["below_90pct_requested_cap_fraction"][str(policy)] = (
            sum(below_cap[policy]) / len(below_cap[policy])
        )
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case_dir", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        result = analyze_case(args.case_dir)
    except Hold as exc:
        result = {"schema": "n25-cpu-sustain-analysis-v1", "status": "HOLD", "reason": str(exc),
                  "best_mode_claim": False}
        print(json.dumps(result, indent=2), file=sys.stderr)
        if args.output:
            args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        return 1
    text = json.dumps(result, indent=2) + "\n"
    if args.output:
        args.output.write_text(text, encoding="utf-8")
    print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
