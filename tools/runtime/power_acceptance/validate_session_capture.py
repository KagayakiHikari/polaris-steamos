#!/usr/bin/env python3
"""Host/device-side mandatory software evidence gates for one N25 capture."""
from __future__ import annotations

import collections
import re
import sys
from pathlib import Path

FATAL = re.compile(
    r"kernel panic|panic - not syncing|\bOops:|\bBUG:|Call Trace:|"
    r"Unable to handle kernel|general protection fault|SError Interrupt",
    re.IGNORECASE,
)
# /proc/diskstats statistic indexes after major, minor, device name.
# Cumulative time fields and instantaneous in-flight I/O are intentionally
# excluded; all cumulative operation/sector/flush counters must remain stable.
DISK_COUNTERS = (0, 1, 2, 4, 5, 6, 11, 12, 13, 15)
DISK_IGNORED = {3, 7, 8, 9, 10, 14, 16}
UFS_DEVICES = tuple(f"sd{letter}" for letter in "abcdef")


class GateError(Exception):
    pass


def need(condition: bool, message: str) -> None:
    if not condition:
        raise GateError(message)


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        raise GateError(f"required evidence unreadable: {path.name}: {exc}") from exc


def state(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in read_text(path).splitlines():
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        if key in values:
            raise GateError(f"duplicate state key in {path.name}: {key}")
        values[key] = value
    for key in ("boot_id", "suspend_success", "suspend_fail", "rtc_epoch"):
        need(key in values and values[key] != "", f"{path.name} missing {key}")
    return values


def integer(values: dict[str, str], key: str, filename: str) -> int:
    try:
        return int(values[key], 10)
    except (KeyError, ValueError) as exc:
        raise GateError(f"{filename} has invalid integer {key}") from exc


def diskstats(path: Path) -> dict[str, tuple[int, ...]]:
    result: dict[str, tuple[int, ...]] = {}
    for line in read_text(path).splitlines():
        fields = line.split()
        if len(fields) < 14:
            continue
        name = fields[2]
        if name not in UFS_DEVICES:
            continue
        try:
            stats = tuple(int(v, 10) for v in fields[3:])
        except ValueError as exc:
            raise GateError(f"{path.name} has nonnumeric counters for {name}") from exc
        result[name] = stats
    missing = sorted(set(UFS_DEVICES) - result.keys())
    need(not missing, f"{path.name} missing required UFS device(s): {','.join(missing)}")
    return result


def check_diskstats(before: Path, after: Path) -> None:
    old, new = diskstats(before), diskstats(after)
    need(old.keys() == new.keys(), "UFS device set changed")
    for name in UFS_DEVICES:
        a, b = old[name], new[name]
        need(len(a) == len(b), f"diskstats field count changed for {name}")
        for index in DISK_COUNTERS:
            need(index < len(a), f"diskstats missing counter index {index} for {name}")
            need(a[index] == b[index], f"UFS non-time counter changed for {name} field {index}")


def irq_total(path: Path) -> int:
    matches = []
    for line in read_text(path).splitlines():
        if "pm8xxx_rtc_alarm" not in line:
            continue
        prefix = line.split("pm8xxx_rtc_alarm", 1)[0]
        if ":" not in prefix:
            continue
        counters = []
        for token in prefix.split(":", 1)[1].split():
            if not token.isdigit():
                break
            counters.append(token)
        need(counters, f"{path.name} RTC IRQ has no numeric CPU counters")
        try:
            matches.append(sum(int(token, 10) for token in counters))
        except ValueError as exc:
            raise GateError(f"{path.name} RTC IRQ counters are malformed") from exc
    need(len(matches) == 1, f"{path.name} must contain exactly one pm8xxx_rtc_alarm line")
    return matches[0]


def thermal(values: dict[str, str], filename: str) -> dict[str, str]:
    found = {k: v for k, v in values.items() if k.startswith("thermal.") and (k.endswith(".type") or re.search(r"\.trip\d+$", k))}
    # Historical captures appended a live reading to the type field. Only this
    # exact legacy encoding is accepted; temperature is not configuration.
    for key, value in list(found.items()):
        if key.endswith(".type") and " temp=" in value:
            match = re.fullmatch(r"([^\s=]+) temp=(-?\d+)", value)
            need(match is not None, f"{filename} malformed legacy thermal type: {key}")
            found[key] = match.group(1)
    zones = [k for k in found if k.endswith(".type")]
    trips = [k for k in found if re.search(r"\.trip\d+$", k)]
    need(zones, f"{filename} contains no thermal zone types")
    need(trips, f"{filename} contains no thermal trips")
    return found


def check_dmesg(before: Path, after: Path) -> None:
    old = collections.Counter(line for line in read_text(before).splitlines() if FATAL.search(line))
    new = collections.Counter(line for line in read_text(after).splitlines() if FATAL.search(line))
    delta = new - old
    need(not delta, "new kernel fatal line(s): " + " | ".join(list(delta.elements())[:5]))


def validate(base: Path) -> None:
    before = state(base / "before.state")
    after = state(base / "after.state")
    need(before["boot_id"] == after["boot_id"], "boot ID changed across capture")
    need(integer(after, "suspend_success", "after.state") == integer(before, "suspend_success", "before.state") + 1,
         "suspend success must advance exactly once")
    need(integer(before, "suspend_fail", "before.state") == 0 and integer(after, "suspend_fail", "after.state") == 0,
         "suspend fail counter must be zero")
    need(integer(after, "suspend_fail", "after.state") == integer(before, "suspend_fail", "before.state"),
         "suspend fail counter changed")
    need(integer(after, "rtc_epoch", "after.state") > integer(before, "rtc_epoch", "before.state"),
         "RTC epoch did not advance")
    check_diskstats(base / "diskstats.before", base / "diskstats.after")
    need(irq_total(base / "interrupts.after") > irq_total(base / "interrupts.before"),
         "RTC alarm IRQ did not advance")
    need(thermal(before, "before.state") == thermal(after, "after.state"),
         "thermal zone types/trips changed across suspend")
    supply_re = re.compile(r"^supply\..+\.(?:online|status|charge_behaviour)$")
    old_supply = {k: v for k, v in before.items() if supply_re.match(k)}
    new_supply = {k: v for k, v in after.items() if supply_re.match(k)}
    need(old_supply, "before.state contains no power-supply online/status/policy values")
    need(old_supply.keys() == new_supply.keys(), "power-supply evidence keys changed across suspend")
    need(old_supply == new_supply, "power-supply online/status/policy changed across suspend")
    need(any(k.endswith(".online") for k in old_supply), "power-supply online state is missing")
    need(any(k.endswith(".status") for k in old_supply), "power-supply status is missing")
    old_policy = {k: v for k, v in before.items() if k.startswith("charger_policy.")}
    new_policy = {k: v for k, v in after.items() if k.startswith("charger_policy.")}
    need(old_policy, "charger policy availability was not captured")
    need(old_policy == new_policy, "charger policy changed across suspend")
    old_attrs = {k: v for k, v in before.items() if k.startswith("supply_attribute.")}
    new_attrs = {k: v for k, v in after.items() if k.startswith("supply_attribute.")}
    need(old_attrs == new_attrs, "power-supply attribute availability changed")
    for filename, values in (("before.state", before), ("after.state", after)):
        need("rtc_alarm" in values, f"{filename} missing RTC alarm readback")
        need(values["rtc_alarm"] in ("", "0"), f"{filename} RTC alarm is armed or malformed")
    check_dmesg(base / "dmesg.before", base / "dmesg.after")


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: validate_session_capture.py CAPTURE_DIR", file=sys.stderr)
        return 2
    try:
        validate(Path(sys.argv[1]))
    except GateError as exc:
        print(f"HOLD: {exc}", file=sys.stderr)
        return 1
    print("SOFTWARE_GATES=PASS; this does not establish physical display, input, or application recovery")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
