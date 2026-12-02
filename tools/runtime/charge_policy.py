#!/usr/bin/env python3
"""Experimental power_supply charge-behaviour policy prototype.

Only writes the standard charge_behaviour attribute, and only values
auto/inhibit-charge. It deliberately has no STATUS, input_suspend, or raw
register access. Production invocation requires a root-owned JSON profile and
root privileges; tests use MemoryBackend and never touch host sysfs.
"""
from __future__ import annotations

import argparse
from dataclasses import replace
import json
import os
import re
import signal
import stat
import sys
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

try:
    import fcntl
except ImportError:  # Windows host-side configuration/tests
    fcntl = None  # type: ignore[assignment]
    import msvcrt


class PolicyError(RuntimeError):
    pass


class ExternalOverride(PolicyError):
    """Another actor changed charge_behaviour; never overwrite that change."""


@dataclass(frozen=True)
class Profile:
    enabled: bool
    experimental: bool
    capabilities_verified: bool
    controls_visible: bool
    fixed_capacity_window: bool
    online_name: str | None
    online_type: str | None
    battery_name: str | None
    lower_capacity: int
    upper_capacity: int
    min_temp_c: int
    max_temp_c: int
    tick_seconds: int
    debounce_samples: int


@dataclass(frozen=True)
class Preflight:
    supported: frozenset[str]
    current: str
    sample: tuple[int, int, int]  # ONLINE, capacity percent, battery temp in 0.1 C


def _no_duplicate_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in pairs:
        if key in out:
            raise PolicyError(f"duplicate JSON key: {key}")
        out[key] = value
    return out


def _reject_json_constant(value: str) -> None:
    raise PolicyError(f"invalid JSON constant: {value}")


def _exact_keys(obj: Any, expected: set[str], where: str) -> dict[str, Any]:
    if type(obj) is not dict or set(obj) != expected:
        raise PolicyError(f"{where}: keys must be exactly {sorted(expected)}")
    return obj


def _bool(value: Any, where: str) -> bool:
    if type(value) is not bool:
        raise PolicyError(f"{where}: expected boolean")
    return value


def _integer(value: Any, where: str, low: int, high: int) -> int:
    if type(value) is not int or not low <= value <= high:
        raise PolicyError(f"{where}: integer must be in [{low}, {high}]")
    return value


def _supply_name(value: Any, where: str) -> str:
    if type(value) is not str or not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", value):
        raise PolicyError(f"{where}: invalid power_supply name")
    return value


def load_profile(path: Path, expected_uid: int = 0) -> Profile:
    """Load strict, non-executable JSON and enforce trusted ownership."""
    try:
        st = path.lstat()
    except OSError as exc:
        raise PolicyError(f"cannot stat profile: {exc.strerror}") from exc
    if not stat.S_ISREG(st.st_mode) or stat.S_ISLNK(st.st_mode):
        raise PolicyError("profile must be a regular non-symlink file")
    if st.st_uid != expected_uid:
        raise PolicyError(f"profile must be owned by uid {expected_uid}")
    if os.name != "nt" and stat.S_IMODE(st.st_mode) & 0o022:
        raise PolicyError("profile must not be group/world writable")
    try:
        raw = path.read_text(encoding="utf-8")
        data = json.loads(raw, object_pairs_hook=_no_duplicate_pairs,
                          parse_constant=_reject_json_constant)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise PolicyError(f"cannot parse profile JSON: {exc}") from exc
    profile_keys = {"schema_version", "enabled", "experimental", "capabilities_verified",
                    "controls_visible", "supplies", "policy"}
    if type(data) is dict and "fixed_capacity_window" in data:
        profile_keys.add("fixed_capacity_window")
    top = _exact_keys(data, profile_keys, "profile")
    if type(top["schema_version"]) is not int or top["schema_version"] != 1:
        raise PolicyError("unsupported schema_version")
    enabled = _bool(top["enabled"], "enabled")
    experimental = _bool(top["experimental"], "experimental")
    if not experimental:
        raise PolicyError("this prototype requires experimental=true")
    capabilities_verified = _bool(top["capabilities_verified"], "capabilities_verified")
    if enabled and not capabilities_verified:
        raise PolicyError("live policy blocked: board charging/JEITA capabilities are not verified")
    visible = _bool(top["controls_visible"], "controls_visible")
    fixed_window = _bool(top.get("fixed_capacity_window", False), "fixed_capacity_window")
    supplies = _exact_keys(top["supplies"], {"online_name", "online_type", "battery_name"}, "supplies")
    if type(top["policy"]) is not dict:
        raise PolicyError("policy: expected object")
    policy_keys = {"lower_capacity_percent", "upper_capacity_percent",
                   "max_battery_temp_c", "tick_seconds", "online_debounce_samples"}
    policy = _exact_keys(top["policy"], policy_keys | ({"min_battery_temp_c"} if
                                                        "min_battery_temp_c" in top["policy"] else set()),
                         "policy")
    lower = _integer(policy["lower_capacity_percent"], "lower_capacity_percent", 0, 98)
    upper = _integer(policy["upper_capacity_percent"], "upper_capacity_percent", 2, 100)
    if upper - lower < 2:
        raise PolicyError("capacity window must be at least 2 percentage points")
    if fixed_window and (lower, upper) != (97, 99):
        raise PolicyError("fixed_capacity_window requires lower=97 and upper=99")
    max_temp = _integer(policy["max_battery_temp_c"], "max_battery_temp_c", 25, 60)
    min_temp = _integer(policy.get("min_battery_temp_c", 10), "min_battery_temp_c", -20, 40)
    if min_temp >= max_temp:
        raise PolicyError("min_battery_temp_c must be below max_battery_temp_c")
    if policy["tick_seconds"] != 5 or type(policy["tick_seconds"]) is not int:
        raise PolicyError("tick_seconds is fixed at 5")
    if policy["online_debounce_samples"] != 2 or type(policy["online_debounce_samples"]) is not int:
        raise PolicyError("online_debounce_samples is fixed at 2")

    online_name = supplies["online_name"]
    online_type = supplies["online_type"]
    battery_name = supplies["battery_name"]
    if enabled:
        online_name = _supply_name(online_name, "online_name")
        battery_name = _supply_name(battery_name, "battery_name")
        if online_name == battery_name:
            raise PolicyError("online and battery supply names must differ")
        if type(online_type) is not str or not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", online_type):
            raise PolicyError("enabled profile needs an exact online_type from read-only inventory")
    else:
        for name, value in (("online_name", online_name), ("battery_name", battery_name)):
            if value is not None:
                _supply_name(value, name)
        if online_type is not None and (type(online_type) is not str or
                                        not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", online_type)):
            raise PolicyError("invalid online_type")
    return Profile(enabled, experimental, capabilities_verified, visible, fixed_window,
                   online_name, online_type, battery_name,
                   lower, upper, min_temp, max_temp, 5, 2)


def parse_behavior(text: str) -> tuple[frozenset[str], str]:
    """Parse standard sysfs enum output, requiring exactly one bracketed current value."""
    words = re.findall(r"\[([A-Za-z0-9-]+)\]|(?<!\[)(?<![A-Za-z0-9-])([A-Za-z0-9-]+)", text.strip())
    values = [bracket or plain for bracket, plain in words]
    current_values = re.findall(r"\[([A-Za-z0-9-]+)\]", text)
    if len(current_values) != 1 or not values:
        raise PolicyError("charge_behaviour must list supported values and exactly one bracketed current value")
    return frozenset(values), current_values[0]


def _read_int(path: Path, label: str, low: int, high: int) -> int:
    try:
        text = path.read_text(encoding="ascii").strip()
    except OSError as exc:
        raise PolicyError(f"cannot read {label}: {exc.strerror}") from exc
    if not re.fullmatch(r"-?[0-9]+", text):
        raise PolicyError(f"invalid {label} telemetry")
    value = int(text, 10)
    if not low <= value <= high:
        raise PolicyError(f"{label} telemetry outside allowed range")
    return value


class SysfsBackend:
    """Live backend with a fixed sysfs root and one permitted writable attribute."""
    def __init__(self, profile: Profile, root: Path = Path("/sys/class/power_supply")) -> None:
        if not profile.enabled or not profile.online_name or not profile.battery_name:
            raise PolicyError("live backend requires an enabled profile with exact supply names")
        self.online_dir = root / profile.online_name
        self.battery_dir = root / profile.battery_name
        self.online_path = self.online_dir / "online"
        self.behavior_path = self.online_dir / "charge_behaviour"
        self.battery_type_path = self.battery_dir / "type"
        self.capacity_path = self.battery_dir / "capacity"
        self.temperature_path = self.battery_dir / "temp"
        self.expected_online_type = profile.online_type

    def preflight(self) -> Preflight:
        for p, label in ((self.online_path, "ONLINE"), (self.behavior_path, "charge_behaviour"),
                         (self.battery_type_path, "battery type"), (self.capacity_path, "capacity"),
                         (self.temperature_path, "battery temperature")):
            if not p.is_file():
                raise PolicyError(f"required standard power_supply interface missing: {label}")
        try:
            online_type = self.online_dir.joinpath("type").read_text(encoding="ascii").strip()
            battery_type = self.battery_type_path.read_text(encoding="ascii").strip()
            behavior_text = self.behavior_path.read_text(encoding="ascii")
        except OSError as exc:
            raise PolicyError(f"cannot read power_supply interfaces: {exc.strerror}") from exc
        if online_type != self.expected_online_type or battery_type != "Battery":
            raise PolicyError("power_supply type does not match reviewed profile")
        if stat.S_IMODE(self.behavior_path.stat().st_mode) & 0o222 == 0:
            raise PolicyError("charge_behaviour does not advertise write permission")
        supported, current = parse_behavior(behavior_text)
        if not {"auto", "inhibit-charge"}.issubset(supported):
            raise PolicyError("charger does not support both auto and inhibit-charge")
        if current != "auto":
            raise PolicyError("startup behavior is not auto; refusing to claim or remove an external restriction")
        return Preflight(supported, current, self.read_sample())

    def read_behavior(self) -> tuple[frozenset[str], str]:
        try:
            return parse_behavior(self.behavior_path.read_text(encoding="ascii"))
        except OSError as exc:
            raise PolicyError(f"cannot read charge_behaviour: {exc.strerror}") from exc

    def read_sample(self) -> tuple[int, int, int]:
        online = _read_int(self.online_path, "ONLINE", 0, 1)
        capacity = _read_int(self.capacity_path, "capacity", 0, 100)
        # power_supply temp is conventionally reported in tenths of a degree C.
        temp_deci_c = _read_int(self.temperature_path, "battery temperature", -400, 1000)
        return online, capacity, temp_deci_c

    def write_behavior(self, value: str) -> None:
        if value not in {"auto", "inhibit-charge"}:
            raise PolicyError("internal guard rejected non-allowlisted behavior")
        try:
            fd = os.open(self.behavior_path, os.O_WRONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
            try:
                data = (value + "\n").encode("ascii")
                count = os.write(fd, data)
                if count != len(data):
                    raise PolicyError("short write to charge_behaviour")
            finally:
                os.close(fd)
        except OSError as exc:
            raise PolicyError(f"charge_behaviour write failed: {exc.strerror}") from exc


class MemoryBackend:
    """Deterministic simulator for tests; it is never selected by the live CLI."""
    def __init__(self, *, supported: set[str] | None = None, current: str = "auto",
                 online: int = 1, capacity: int = 50, temp_deci_c: int = 250) -> None:
        self.supported = frozenset({"auto", "inhibit-charge"} if supported is None else supported)
        self.current = current
        self.online = online
        self.capacity = capacity
        self.temp_deci_c = temp_deci_c
        self.writes: list[str] = []
        self.read_count = 0
        self.fail_sample: str | None = None

    def preflight(self) -> Preflight:
        if not {"auto", "inhibit-charge"}.issubset(self.supported):
            raise PolicyError("charger does not support both auto and inhibit-charge")
        if self.current != "auto":
            raise PolicyError("startup behavior is not auto")
        return Preflight(self.supported, self.current, self.read_sample())

    def read_behavior(self) -> tuple[frozenset[str], str]:
        return self.supported, self.current

    def read_sample(self) -> tuple[int, int, int]:
        self.read_count += 1
        if self.fail_sample:
            raise PolicyError(f"simulated missing/invalid {self.fail_sample} telemetry")
        if self.online not in (0, 1) or not 0 <= self.capacity <= 100 or not -400 <= self.temp_deci_c <= 1000:
            raise PolicyError("simulated telemetry outside allowed range")
        return self.online, self.capacity, self.temp_deci_c

    def write_behavior(self, value: str) -> None:
        if value not in {"auto", "inhibit-charge"}:
            raise PolicyError("internal guard rejected non-allowlisted behavior")
        self.writes.append(value)
        self.current = value


class Controller:
    def __init__(self, profile: Profile, mode: str, backend: Any) -> None:
        if mode not in {"normal", "window", "hold"}:
            raise PolicyError("mode must be normal, window, or hold")
        self.profile = profile
        self.mode = mode
        self.backend = backend
        self.preflight = backend.preflight()  # Must be entirely read-only.
        self.original = self.preflight.current
        if self.original != "auto":
            raise PolicyError("only an auto startup behavior can be adopted safely")
        self.owned = False
        self.effective_online: int | None = None
        self.online_candidate: int | None = None
        self.online_count = 0
        self.window_blocked = False
        self.closed = False
        self.release_blocked = False

    def _debounce_online(self, online: int) -> int | None:
        if online == self.online_candidate:
            self.online_count += 1
        else:
            self.online_candidate, self.online_count = online, 1
        if self.online_count >= self.profile.debounce_samples:
            self.effective_online = online
        return self.effective_online

    def _set_inhibit(self) -> None:
        supported, current = self.backend.read_behavior()
        if not {"auto", "inhibit-charge"}.issubset(supported):
            raise ExternalOverride("supported behavior set changed; stopping without write")
        if current != self.original:
            raise ExternalOverride("charge_behaviour changed externally; stopping without overwrite")
        try:
            self.backend.write_behavior("inhibit-charge")
            _, after = self.backend.read_behavior()
        except Exception:
            # A failed close/write can leave sysfs changed despite raising. Adopt
            # only an observed value from our just-issued request for cleanup.
            try:
                _, after = self.backend.read_behavior()
                self.owned = after == "inhibit-charge"
            except Exception:
                pass
            raise
        if after != "inhibit-charge":
            self.owned = after == "inhibit-charge"
            raise PolicyError("inhibit-charge readback mismatch")
        self.owned = True

    def _release_owned(self) -> None:
        if not self.owned:
            return
        _, current = self.backend.read_behavior()
        if current != "inhibit-charge":
            self.owned = False
            raise ExternalOverride("owned behavior changed externally; did not restore over it")
        self.backend.write_behavior(self.original)
        _, after = self.backend.read_behavior()
        if after != self.original:
            raise PolicyError("restore readback mismatch")
        self.owned = False

    def tick(self) -> dict[str, Any]:
        if self.closed:
            raise PolicyError("controller already closed")
        try:
            online, capacity, temp_deci_c = self.backend.read_sample()
        except Exception as exc:
            # Once safety telemetry is unavailable, retain an inhibit we own.
            self.release_blocked = True
            raise PolicyError(f"safety telemetry read failed: {exc}") from exc
        if temp_deci_c < self.profile.min_temp_c * 10:
            self.release_blocked = True
            raise PolicyError("battery temperature below configured safety floor")
        if temp_deci_c >= self.profile.max_temp_c * 10:
            self.release_blocked = True
            raise PolicyError("battery temperature reached configured safety ceiling")
        stable_online = self._debounce_online(online)
        if self.mode == "window" or self.profile.fixed_capacity_window:
            if capacity >= self.profile.upper_capacity:
                self.window_blocked = True
            elif capacity <= self.profile.lower_capacity:
                self.window_blocked = False
        want_inhibit = bool(stable_online == 1 and
                            (self.mode == "hold" or
                             ((self.mode == "window" or self.profile.fixed_capacity_window) and
                              self.window_blocked)))
        # A cable disconnect must not release the fixed ceiling: reconnecting
        # could otherwise enable charging before ONLINE debounce completes.
        if self.owned and self.profile.fixed_capacity_window and self.window_blocked:
            want_inhibit = True
        if self.owned:
            _, current = self.backend.read_behavior()
            if current != "inhibit-charge":
                self.owned = False
                raise ExternalOverride("charge_behaviour changed externally; ownership relinquished")
            if not want_inhibit:
                self._release_owned()
        elif want_inhibit:
            self._set_inhibit()
        display_capacity = 100 if self.profile.fixed_capacity_window and capacity >= 99 else capacity
        return {"mode": self.mode, "online": online, "stable_online": stable_online,
                "capacity": capacity, "actual_capacity_percent": capacity,
                "display_capacity_percent": display_capacity,
                "actual_soc_percent": capacity, "display_soc_percent": display_capacity,
                "hold_requested": want_inhibit,
                "power_deficit": None,
                "power_deficit_measured": False,
                "temp_deci_c": temp_deci_c,
                "window_blocked": self.window_blocked, "owned_inhibit": self.owned,
                "controls_visible": self.profile.controls_visible}

    def close(self) -> None:
        if self.closed:
            return
        try:
            if self.owned and not self.release_blocked:
                try:
                    _, capacity, temp_deci_c = self.backend.read_sample()
                except Exception as exc:
                    self.release_blocked = True
                    raise PolicyError(f"safety telemetry unavailable; retaining owned inhibit: {exc}") from exc
                if temp_deci_c < self.profile.min_temp_c * 10:
                    self.release_blocked = True
                    raise PolicyError("battery temperature too cold; retaining owned inhibit")
                if temp_deci_c >= self.profile.max_temp_c * 10:
                    self.release_blocked = True
                    raise PolicyError("battery temperature unsafe; retaining owned inhibit")
                if self.profile.fixed_capacity_window and capacity > self.profile.lower_capacity:
                    self.release_blocked = True
                    raise PolicyError("fixed SOC release threshold not reached; retaining owned inhibit")
            if self.release_blocked:
                raise PolicyError("safety fault latched; retaining owned inhibit")
            else:
                self._release_owned()
        finally:
            self.closed = True


class InstanceLock:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.fd: int | None = None

    def __enter__(self) -> "InstanceLock":
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        try:
            flags = os.O_CREAT | os.O_RDWR | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
            self.fd = os.open(self.path, flags, 0o600)
            if fcntl is not None:
                fcntl.flock(self.fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            else:
                if os.fstat(self.fd).st_size == 0:
                    os.write(self.fd, b"\0")
                    os.lseek(self.fd, 0, os.SEEK_SET)
                msvcrt.locking(self.fd, msvcrt.LK_NBLCK, 1)
        except (OSError, BlockingIOError) as exc:
            if self.fd is not None:
                os.close(self.fd)
                self.fd = None
            raise PolicyError("another charge policy process is active or lock unavailable") from exc
        return self

    def __exit__(self, *_: object) -> None:
        if self.fd is not None:
            if fcntl is not None:
                fcntl.flock(self.fd, fcntl.LOCK_UN)
            else:
                os.lseek(self.fd, 0, os.SEEK_SET)
                msvcrt.locking(self.fd, msvcrt.LK_UNLCK, 1)
            os.close(self.fd)
            self.fd = None


def _format_behavior(value: str) -> str:
    if value not in {"auto", "inhibit-charge"}:
        raise PolicyError("unexpected behavior value")
    return value


def _effective_uid() -> int:
    getter = getattr(os, "geteuid", None)
    return getter() if getter is not None else -1


def main(argv: list[str] | None = None, *, backend_factory: Callable[[Profile], Any] | None = None,
         geteuid: Callable[[], int] = _effective_uid, profile_owner_uid: int = 0) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("/etc/steamos/charge.profile.json"))
    parser.add_argument("--mode", choices=("normal", "window", "hold"))
    parser.add_argument("--lower-capacity-percent", type=int, help="window release threshold (0-98)")
    parser.add_argument("--upper-capacity-percent", type=int, help="window inhibit threshold (2-100)")
    parser.add_argument("--controls", choices=("show", "hide"), help="show or hide optional CLI controls")
    parser.add_argument("--show-config", action="store_true", help="print the selected local policy settings")
    parser.add_argument("--check", action="store_true", help="read-only config/sysfs preflight; never writes")
    parser.add_argument("--lock-file", type=Path, default=Path("/run/steamos-charge-policy/policy.lock"))
    args = parser.parse_args(argv)
    try:
        profile = load_profile(args.config, expected_uid=profile_owner_uid)
        if profile.fixed_capacity_window and (
                args.lower_capacity_percent is not None or args.upper_capacity_percent is not None):
            raise PolicyError("capacity thresholds are locked by this board profile")
        mode = args.mode or ("window" if profile.fixed_capacity_window else "normal")
        lower = profile.lower_capacity if args.lower_capacity_percent is None else args.lower_capacity_percent
        upper = profile.upper_capacity if args.upper_capacity_percent is None else args.upper_capacity_percent
        if type(lower) is not int or not 0 <= lower <= 98:
            raise PolicyError("lower capacity must be an integer in [0, 98]")
        if type(upper) is not int or not 2 <= upper <= 100:
            raise PolicyError("upper capacity must be an integer in [2, 100]")
        if upper - lower < 2:
            raise PolicyError("capacity window must be at least 2 percentage points")
        visible = profile.controls_visible if args.controls is None else args.controls == "show"
        profile = replace(profile, lower_capacity=lower, upper_capacity=upper, controls_visible=visible)
        if args.show_config:
            print("CHARGE_POLICY_CONFIG=" + json.dumps({
                "enabled": profile.enabled, "mode": mode,
                "lower_capacity_percent": lower, "upper_capacity_percent": upper,
                "max_battery_temp_c": profile.max_temp_c,
                "controls_visible": visible,
                "available_controls": ((["--mode normal|window|hold (fixed 97/99 ceiling)",
                                         "--controls show|hide"] if profile.fixed_capacity_window else
                                        ["--mode normal|window|hold",
                                         "--lower-capacity-percent N",
                                         "--upper-capacity-percent N",
                                         "--controls show|hide"]) if visible else []),
            }, sort_keys=True))
        if not profile.enabled:
            print("CHARGE_POLICY=disabled; no power_supply access or write")
            return 0
        if not args.check and geteuid() != 0:
            raise PolicyError("root is required for live sysfs policy writes")
        factory = backend_factory or (lambda p: SysfsBackend(p))
        if args.check:
            backend = factory(profile)
            pre = backend.preflight()
            online, capacity, temp_deci_c = pre.sample
            print(f"PREFLIGHT=PASS supported={','.join(sorted(pre.supported))} current={pre.current} "
                  f"online={online} capacity={capacity} temp_deci_c={temp_deci_c} "
                  f"controls_visible={int(profile.controls_visible)} writes=0")
            return 0
        with InstanceLock(args.lock_file):
            backend = factory(profile)
            controller = Controller(profile, mode, backend)
            stop = threading.Event()
            def request_stop(_signum: int, _frame: Any) -> None:
                stop.set()
            old_term = signal.signal(signal.SIGTERM, request_stop)
            old_int = signal.signal(signal.SIGINT, request_stop)
            rc = 0
            try:
                while not stop.is_set():
                    result = controller.tick()
                    print("CHARGE_POLICY=" + json.dumps(result, sort_keys=True), flush=True)
                    stop.wait(profile.tick_seconds)
            except PolicyError as exc:
                print(f"CHARGE_POLICY_ERROR={exc}", file=sys.stderr, flush=True)
                rc = 1
            finally:
                signal.signal(signal.SIGTERM, old_term)
                signal.signal(signal.SIGINT, old_int)
                try:
                    controller.close()
                    print(f"CHARGE_POLICY_RESTORED={int(not controller.owned)}", flush=True)
                except PolicyError as exc:
                    print(f"CHARGE_POLICY_RESTORE_ERROR={exc}", file=sys.stderr, flush=True)
                    rc = 1
            return rc
    except PolicyError as exc:
        print(f"CHARGE_POLICY_ERROR={exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
