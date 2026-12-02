"""Host-only tests for charge_policy; MemoryBackend never accesses sysfs."""
from __future__ import annotations

import json
import os
import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import charge_policy as cp


BASE = {
    "schema_version": 1,
    "enabled": True,
    "experimental": True,
    "capabilities_verified": True,
    "controls_visible": False,
    "fixed_capacity_window": False,
    "supplies": {"online_name": "usb", "online_type": "USB", "battery_name": "battery"},
    "policy": {"lower_capacity_percent": 65, "upper_capacity_percent": 70,
                "min_battery_temp_c": 10, "max_battery_temp_c": 45,
                "tick_seconds": 5, "online_debounce_samples": 2},
}


def profile(**changes: object) -> cp.Profile:
    values = dict(enabled=True, experimental=True, capabilities_verified=True, controls_visible=False,
                  fixed_capacity_window=False,
                  online_name="usb", online_type="USB", battery_name="battery",
                  lower_capacity=65, upper_capacity=70, min_temp_c=10, max_temp_c=45,
                  tick_seconds=5, debounce_samples=2)
    values.update(changes)
    return cp.Profile(**values)  # type: ignore[arg-type]


class ChargePolicyTests(unittest.TestCase):
    def test_visibility_changes_metadata_only(self) -> None:
        results = []
        for visible in (False, True):
            backend = cp.MemoryBackend(online=1, capacity=75)
            ctl = cp.Controller(profile(controls_visible=visible), "window", backend)
            ctl.tick()
            state = ctl.tick()
            self.assertEqual(state["controls_visible"], visible)
            ctl.close()
            results.append(backend.writes)
        self.assertEqual(results, [["inhibit-charge", "auto"], ["inhibit-charge", "auto"]])

    def test_instance_lock_excludes_second_process(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "policy.lock"
            with cp.InstanceLock(path):
                with self.assertRaisesRegex(cp.PolicyError, "another charge policy"):
                    with cp.InstanceLock(path):
                        self.fail("second lock unexpectedly acquired")

    def test_strict_json_schema_and_non_executable_config(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "profile.json"
            marker = Path(td) / "must-not-exist"
            data = dict(BASE)
            data["command"] = f"touch {marker}"
            path.write_text(json.dumps(data), encoding="utf-8")
            os.chmod(path, 0o600)
            with self.assertRaises(cp.PolicyError):
                cp.load_profile(path, expected_uid=os.stat(path).st_uid)
            self.assertFalse(marker.exists())

    def test_duplicate_json_keys_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "profile.json"
            path.write_text('{"schema_version":1,"schema_version":1}', encoding="utf-8")
            os.chmod(path, 0o600)
            with self.assertRaisesRegex(cp.PolicyError, "duplicate"):
                cp.load_profile(path, expected_uid=os.stat(path).st_uid)

    def test_non_root_profile_owner_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "profile.json"
            path.write_text(json.dumps(BASE), encoding="utf-8")
            os.chmod(path, 0o600)
            uid = os.stat(path).st_uid
            with self.assertRaisesRegex(cp.PolicyError, "owned by uid"):
                cp.load_profile(path, expected_uid=uid + 1)

    def test_disabled_profile_never_constructs_backend(self) -> None:
        disabled = dict(BASE, enabled=False)
        disabled["supplies"] = {"online_name": None, "online_type": None, "battery_name": None}
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "profile.json"
            path.write_text(json.dumps(disabled), encoding="utf-8")
            os.chmod(path, 0o600)
            rc = cp.main(["--config", str(path)], backend_factory=lambda _p: self.fail("backend touched"),
                         profile_owner_uid=os.stat(path).st_uid)
            self.assertEqual(rc, 0)

    def test_disabled_profile_cli_displays_local_overrides_without_backend(self) -> None:
        disabled = dict(BASE, enabled=False)
        disabled["supplies"] = {"online_name": None, "online_type": None, "battery_name": None}
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "profile.json"
            path.write_text(json.dumps(disabled), encoding="utf-8")
            os.chmod(path, 0o600)
            output: list[str] = []
            with mock.patch("builtins.print", side_effect=lambda *a, **_k: output.append(" ".join(map(str, a)))):
                rc = cp.main(["--config", str(path), "--mode", "window",
                              "--lower-capacity-percent", "64", "--upper-capacity-percent", "69",
                              "--controls", "show", "--show-config"],
                             backend_factory=lambda _p: self.fail("backend touched"),
                             profile_owner_uid=os.stat(path).st_uid)
            self.assertEqual(rc, 0)
            self.assertIn('"mode": "window"', output[0])
            self.assertIn('"lower_capacity_percent": 64', output[0])
            self.assertIn('"upper_capacity_percent": 69', output[0])
            self.assertIn('"controls_visible": true', output[0])
            self.assertIn('"available_controls": ["--mode normal|window|hold"', output[0])
            self.assertIn("no power_supply access or write", output[1])

    def test_board_capability_gate_blocks_enabled_live_profile(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "profile.json"
            gated = dict(BASE, capabilities_verified=False)
            path.write_text(json.dumps(gated), encoding="utf-8")
            os.chmod(path, 0o600)
            with self.assertRaisesRegex(cp.PolicyError, "JEITA capabilities are not verified"):
                cp.load_profile(path, expected_uid=os.stat(path).st_uid)

    def test_polaris_profile_is_locked_97_99_but_stays_disabled(self) -> None:
        board_path = Path(__file__).resolve().parents[2] / "boards" / "polaris" / "charge.fixed99.experimental.profile.json"
        # Windows-mounted checkouts may expose broad mode bits under WSL.
        # Test the checked-in bytes through a private deployment-style copy.
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "profile.json"
            path.write_bytes(board_path.read_bytes())
            os.chmod(path, 0o600)
            loaded = cp.load_profile(path, expected_uid=path.stat().st_uid)
        self.assertTrue(loaded.fixed_capacity_window)
        self.assertEqual((loaded.lower_capacity, loaded.upper_capacity), (97, 99))
        self.assertFalse(loaded.enabled)
        self.assertFalse(loaded.capabilities_verified)
        self.assertIsNone(loaded.online_name)
        self.assertIsNone(loaded.battery_name)

    def test_default_polaris_profile_reserves_control_without_enabling_it(self) -> None:
        board_path = Path(__file__).resolve().parents[2] / "boards" / "polaris" / "charge.profile.json"
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "profile.json"
            path.write_bytes(board_path.read_bytes())
            os.chmod(path, 0o600)
            loaded = cp.load_profile(path, expected_uid=path.stat().st_uid)
            self.assertFalse(loaded.enabled)
            self.assertFalse(loaded.capabilities_verified)
            self.assertFalse(loaded.fixed_capacity_window)
            output = []
            with mock.patch("builtins.print", side_effect=lambda *a, **_kw: output.append(" ".join(map(str, a)))):
                rc = cp.main(["--config", str(path), "--show-config"],
                             profile_owner_uid=path.stat().st_uid,
                             backend_factory=lambda _p: self.fail("default touched charger"))
            self.assertEqual(rc, 0)
            self.assertEqual(json.loads(output[0].split("=", 1)[1])["mode"], "normal")

    def test_legacy_profile_defaults_minimum_temperature(self) -> None:
        legacy = json.loads(json.dumps(BASE))
        legacy["policy"].pop("min_battery_temp_c")
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "profile.json"
            path.write_text(json.dumps(legacy), encoding="utf-8")
            os.chmod(path, 0o600)
            loaded = cp.load_profile(path, expected_uid=os.stat(path).st_uid)
            self.assertEqual(loaded.min_temp_c, 10)

    def test_minimum_temperature_must_be_below_maximum(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "profile.json"
            invalid = json.loads(json.dumps(BASE))
            invalid["policy"]["min_battery_temp_c"] = 40
            invalid["policy"]["max_battery_temp_c"] = 40
            path.write_text(json.dumps(invalid), encoding="utf-8")
            os.chmod(path, 0o600)
            with self.assertRaisesRegex(cp.PolicyError, "must be below"):
                cp.load_profile(path, expected_uid=os.stat(path).st_uid)

    def test_unsupported_behavior_and_non_auto_startup_are_read_only(self) -> None:
        p = profile()
        for backend in (cp.MemoryBackend(supported={"auto"}),
                        cp.MemoryBackend(current="inhibit-charge")):
            writes = list(backend.writes)
            with self.assertRaises(cp.PolicyError):
                cp.Controller(p, "hold", backend)
            self.assertEqual(backend.writes, writes)

    def test_sysfs_preflight_reads_required_interfaces_without_mutation(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "power_supply"
            usb, battery = root / "usb", root / "battery"
            usb.mkdir(parents=True)
            battery.mkdir()
            for path, value in ((usb / "type", "USB\n"), (usb / "online", "1\n"),
                                (usb / "charge_behaviour", "[auto] inhibit-charge\n"),
                                (battery / "type", "Battery\n"), (battery / "capacity", "50\n"),
                                (battery / "temp", "250\n")):
                path.write_text(value, encoding="ascii")
            before = {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
                      for p in root.rglob("*") if p.is_file()}
            backend = cp.SysfsBackend(profile(), root=root)
            result = backend.preflight()
            after = {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
                     for p in root.rglob("*") if p.is_file()}
            self.assertEqual(result.current, "auto")
            self.assertEqual(result.sample, (1, 50, 250))
            self.assertEqual(before, after)

    def test_sysfs_preflight_missing_temperature_fails_before_any_write(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "power_supply"
            usb, battery = root / "usb", root / "battery"
            usb.mkdir(parents=True)
            battery.mkdir()
            for path, value in ((usb / "type", "USB\n"), (usb / "online", "1\n"),
                                (usb / "charge_behaviour", "[auto] inhibit-charge\n"),
                                (battery / "type", "Battery\n"), (battery / "capacity", "50\n")):
                path.write_text(value, encoding="ascii")
            before = {str(p.relative_to(root)): p.read_bytes() for p in root.rglob("*") if p.is_file()}
            with self.assertRaisesRegex(cp.PolicyError, "battery temperature"):
                cp.SysfsBackend(profile(), root=root).preflight()
            after = {str(p.relative_to(root)): p.read_bytes() for p in root.rglob("*") if p.is_file()}
            self.assertEqual(before, after)

    def test_window_policy_hysteresis_and_boundary(self) -> None:
        backend = cp.MemoryBackend(online=1, capacity=69)
        ctl = cp.Controller(profile(), "window", backend)
        ctl.tick()  # first ONLINE sample is not stable
        self.assertEqual(backend.writes, [])
        ctl.tick()  # stable online, below upper: charging remains automatic
        self.assertEqual(backend.current, "auto")
        backend.capacity = 70
        ctl.tick()
        ctl.tick()
        self.assertEqual(backend.current, "inhibit-charge")
        self.assertEqual(backend.writes, ["inhibit-charge"])
        backend.capacity = 67  # deadband retains the inhibited state
        ctl.tick()
        self.assertEqual(backend.current, "inhibit-charge")
        backend.capacity = 65
        ctl.tick()
        self.assertEqual(backend.current, "auto")
        self.assertEqual(backend.writes, ["inhibit-charge", "auto"])
        ctl.close()
        self.assertEqual(backend.current, "auto")

    def test_polaris_fixed_window_actual_99_holds_until_97(self) -> None:
        fixed = profile(fixed_capacity_window=True, lower_capacity=97, upper_capacity=99)
        backend = cp.MemoryBackend(online=1, capacity=99)
        ctl = cp.Controller(fixed, "window", backend)
        ctl.tick()
        state = ctl.tick()
        self.assertEqual(backend.current, "inhibit-charge")
        self.assertEqual(state["actual_capacity_percent"], 99)
        self.assertEqual(state["display_capacity_percent"], 100)
        self.assertEqual(state["actual_soc_percent"], 99)
        self.assertEqual(state["display_soc_percent"], 100)
        self.assertTrue(state["hold_requested"])
        self.assertIsNone(state["power_deficit"])
        self.assertFalse(state["power_deficit_measured"])

        backend.capacity = 98
        state = ctl.tick()
        self.assertEqual(backend.current, "inhibit-charge")
        self.assertEqual(state["actual_capacity_percent"], 98)
        self.assertEqual(state["display_capacity_percent"], 98)
        self.assertTrue(state["hold_requested"])

        backend.capacity = 97
        state = ctl.tick()
        self.assertEqual(backend.current, "auto")
        self.assertFalse(state["hold_requested"])
        self.assertEqual(backend.writes, ["inhibit-charge", "auto"])
        ctl.close()

    def test_polaris_display_mapping_preserves_actual_100_and_is_board_specific(self) -> None:
        fixed = profile(fixed_capacity_window=True, lower_capacity=97, upper_capacity=99)
        backend = cp.MemoryBackend(online=1, capacity=100)
        ctl = cp.Controller(fixed, "window", backend)
        ctl.tick()
        fixed_state = ctl.tick()
        self.assertEqual(fixed_state["actual_capacity_percent"], 100)
        self.assertEqual(fixed_state["display_capacity_percent"], 100)
        self.assertEqual(fixed_state["actual_soc_percent"], 100)
        self.assertEqual(fixed_state["display_soc_percent"], 100)
        self.assertTrue(fixed_state["hold_requested"])
        self.assertEqual(backend.current, "inhibit-charge")
        with self.assertRaisesRegex(cp.PolicyError, "SOC release threshold not reached"):
            ctl.close()

        generic = cp.Controller(profile(), "normal", cp.MemoryBackend(online=1, capacity=99))
        generic.tick()
        generic_state = generic.tick()
        self.assertEqual(generic_state["actual_capacity_percent"], 99)
        self.assertEqual(generic_state["display_capacity_percent"], 99)
        generic.close()

    def test_invalid_soc_cannot_be_mapped_to_full_display(self) -> None:
        fixed = profile(fixed_capacity_window=True, lower_capacity=97, upper_capacity=99)
        backend = cp.MemoryBackend(online=1, capacity=99)
        ctl = cp.Controller(fixed, "window", backend)
        ctl.tick()
        ctl.tick()
        backend.capacity = 101
        with self.assertRaisesRegex(cp.PolicyError, "telemetry outside allowed range"):
            ctl.tick()
        self.assertEqual(backend.current, "inhibit-charge")
        with self.assertRaises(cp.PolicyError):
            ctl.close()

    def test_fixed_profile_rejects_threshold_overrides_but_not_mode_selection(self) -> None:
        locked = dict(BASE, enabled=False, fixed_capacity_window=True)
        locked["supplies"] = {"online_name": None, "online_type": None, "battery_name": None}
        locked["policy"] = dict(BASE["policy"], lower_capacity_percent=97, upper_capacity_percent=99)
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "fixed.json"
            path.write_text(json.dumps(locked), encoding="utf-8")
            os.chmod(path, 0o600)
            uid = os.stat(path).st_uid
            for args in (("--lower-capacity-percent", "96"), ("--upper-capacity-percent", "100")):
                with self.subTest(args=args):
                    self.assertEqual(cp.main(["--config", str(path), *args], profile_owner_uid=uid), 1)
            for mode in ("normal", "window", "hold"):
                with self.subTest(mode=mode):
                    self.assertEqual(cp.main(["--config", str(path), "--mode", mode],
                                             profile_owner_uid=uid), 0)

    def test_locked_profile_normal_cannot_bypass_ceiling_and_hold_is_always_requested(self) -> None:
        fixed = profile(fixed_capacity_window=True, lower_capacity=97, upper_capacity=99)
        backend = cp.MemoryBackend(online=1, capacity=99)
        ctl = cp.Controller(fixed, "normal", backend)
        ctl.tick()
        state = ctl.tick()
        self.assertTrue(state["hold_requested"])
        self.assertEqual(backend.current, "inhibit-charge")
        backend.capacity = 97
        ctl.tick()
        self.assertEqual(backend.current, "auto")
        ctl.close()

        below_ceiling = cp.MemoryBackend(online=1, capacity=50)
        hold = cp.Controller(fixed, "hold", below_ceiling)
        hold.tick()
        hold_state = hold.tick()
        self.assertTrue(hold_state["hold_requested"])
        self.assertEqual(below_ceiling.current, "inhibit-charge")
        hold.close()

    def test_controls_visibility_does_not_change_fixed_protection(self) -> None:
        fixed = profile(fixed_capacity_window=True, lower_capacity=97, upper_capacity=99)
        writes = []
        for visible in (False, True):
            backend = cp.MemoryBackend(online=1, capacity=99)
            ctl = cp.Controller(cp.replace(fixed, controls_visible=visible), "window", backend)
            ctl.tick()
            ctl.tick()
            self.assertEqual(backend.current, "inhibit-charge")
            with self.assertRaisesRegex(cp.PolicyError, "SOC release threshold not reached"):
                ctl.close()
            writes.append(backend.writes)
        self.assertEqual(writes[0], writes[1])

    def test_hold_mode_debounces_online_and_offline(self) -> None:
        backend = cp.MemoryBackend(online=1)
        ctl = cp.Controller(profile(), "hold", backend)
        ctl.tick()
        self.assertEqual(backend.writes, [])
        ctl.tick()
        self.assertEqual(backend.current, "inhibit-charge")
        backend.online = 0
        ctl.tick()  # one offline sample: retain prior stable online policy
        self.assertEqual(backend.current, "inhibit-charge")
        ctl.tick()  # second offline sample: restore our limit
        self.assertEqual(backend.current, "auto")
        self.assertEqual(backend.writes, ["inhibit-charge", "auto"])
        ctl.close()

    def test_normal_mode_writes_nothing(self) -> None:
        backend = cp.MemoryBackend(online=1)
        ctl = cp.Controller(profile(), "normal", backend)
        for _ in range(3):
            ctl.tick()
        ctl.close()
        self.assertEqual(backend.writes, [])
        self.assertEqual(backend.current, "auto")

    def test_external_change_relinquishes_ownership_without_overwrite(self) -> None:
        backend = cp.MemoryBackend(online=1)
        ctl = cp.Controller(profile(), "hold", backend)
        ctl.tick()
        ctl.tick()
        self.assertTrue(ctl.owned)
        backend.current = "auto"  # external actor released our inhibit
        before = list(backend.writes)
        with self.assertRaises(cp.ExternalOverride):
            ctl.tick()
        ctl.close()
        self.assertEqual(backend.writes, before)
        self.assertEqual(backend.current, "auto")

    def test_external_behavior_change_is_not_overwritten_on_close(self) -> None:
        backend = cp.MemoryBackend(supported={"auto", "inhibit-charge", "force-discharge"}, online=1)
        ctl = cp.Controller(profile(), "hold", backend)
        ctl.tick()
        ctl.tick()
        backend.current = "force-discharge"
        with self.assertRaises(cp.ExternalOverride):
            ctl.close()
        self.assertEqual(backend.current, "force-discharge")
        self.assertEqual(backend.writes, ["inhibit-charge"])

    def test_readback_failure_after_inhibit_write_is_owned_and_restored(self) -> None:
        class ReadbackFailsOnce(cp.MemoryBackend):
            fail_next_read = False

            def read_behavior(self) -> tuple[frozenset[str], str]:
                if self.fail_next_read:
                    self.fail_next_read = False
                    raise cp.PolicyError("simulated readback failure")
                return super().read_behavior()

            def write_behavior(self, value: str) -> None:
                super().write_behavior(value)
                if value == "inhibit-charge":
                    # Fail the immediate post-write read, but allow the ownership
                    # recovery read so close() can safely restore the original.
                    self.fail_next_read = True

        backend = ReadbackFailsOnce(online=1)
        ctl = cp.Controller(profile(), "hold", backend)
        ctl.tick()
        with self.assertRaisesRegex(cp.PolicyError, "simulated readback failure"):
            ctl.tick()
        self.assertTrue(ctl.owned)
        ctl.close()
        self.assertEqual(backend.current, "auto")
        self.assertEqual(backend.writes, ["inhibit-charge", "auto"])

    def test_bad_or_hot_telemetry_stops_and_retains_owned_limit(self) -> None:
        for field, value in (("fail_sample", "capacity"), ("temp_deci_c", 450)):
            with self.subTest(field=field):
                backend = cp.MemoryBackend(online=1)
                ctl = cp.Controller(profile(), "hold", backend)
                ctl.tick()
                ctl.tick()
                setattr(backend, field, value)
                with self.assertRaises(cp.PolicyError):
                    ctl.tick()
                with self.assertRaisesRegex(cp.PolicyError, "retaining owned inhibit"):
                    ctl.close()
                self.assertEqual(backend.current, "inhibit-charge")
                self.assertEqual(backend.writes, ["inhibit-charge"])

    def test_close_rechecks_hot_temperature_before_release(self) -> None:
        backend = cp.MemoryBackend(online=1)
        ctl = cp.Controller(profile(), "hold", backend)
        ctl.tick()
        ctl.tick()
        backend.temp_deci_c = 450
        with self.assertRaisesRegex(cp.PolicyError, "unsafe; retaining owned inhibit"):
            ctl.close()
        self.assertEqual(backend.current, "inhibit-charge")
        self.assertEqual(backend.writes, ["inhibit-charge"])

    def test_fixed_policy_exit_cannot_release_above_97(self) -> None:
        fixed = profile(fixed_capacity_window=True, lower_capacity=97, upper_capacity=99)
        for capacity in (98, 99, 100):
            with self.subTest(capacity=capacity):
                backend = cp.MemoryBackend(online=1, capacity=99)
                ctl = cp.Controller(fixed, "normal", backend)
                ctl.tick()
                ctl.tick()
                backend.capacity = capacity
                with self.assertRaisesRegex(cp.PolicyError, "SOC release threshold not reached"):
                    ctl.close()
                self.assertEqual(backend.current, "inhibit-charge")
                self.assertEqual(backend.writes, ["inhibit-charge"])
                self.assertTrue(ctl.closed)

    def test_fixed_policy_exit_rechecks_97_release_boundary(self) -> None:
        fixed = profile(fixed_capacity_window=True, lower_capacity=97, upper_capacity=99)
        backend = cp.MemoryBackend(online=1, capacity=99)
        ctl = cp.Controller(fixed, "normal", backend)
        ctl.tick()
        ctl.tick()
        backend.capacity = 97
        ctl.close()
        self.assertEqual(backend.writes, ["inhibit-charge", "auto"])

    def test_fixed_policy_cable_cycle_retains_ceiling_without_auto_gap(self) -> None:
        fixed = profile(fixed_capacity_window=True, lower_capacity=97, upper_capacity=99)
        backend = cp.MemoryBackend(online=1, capacity=99)
        ctl = cp.Controller(fixed, "normal", backend)
        ctl.tick()
        ctl.tick()
        for online, capacity in ((0, 99), (0, 99), (1, 99), (1, 99), (0, 98), (0, 98)):
            backend.online, backend.capacity = online, capacity
            state = ctl.tick()
            self.assertTrue(state["owned_inhibit"])
            self.assertEqual(backend.writes, ["inhibit-charge"])
        backend.capacity = 97
        ctl.tick()
        self.assertEqual(backend.writes, ["inhibit-charge", "auto"])
        ctl.close()

    def test_cold_temperature_blocks_tick_and_cleanup_release(self) -> None:
        backend = cp.MemoryBackend(online=1, temp_deci_c=100)
        ctl = cp.Controller(profile(), "hold", backend)
        ctl.tick()
        ctl.tick()
        backend.temp_deci_c = 99
        with self.assertRaisesRegex(cp.PolicyError, "below configured safety floor"):
            ctl.tick()
        with self.assertRaisesRegex(cp.PolicyError, "retaining owned inhibit"):
            ctl.close()
        self.assertEqual(backend.current, "inhibit-charge")
        self.assertEqual(backend.writes, ["inhibit-charge"])

    def test_close_keeps_inhibit_when_backend_raises_oserror(self) -> None:
        class IoErrorBackend(cp.MemoryBackend):
            fail_reads = False

            def read_sample(self) -> tuple[int, int, int]:
                if self.fail_reads:
                    raise OSError("simulated telemetry I/O failure")
                return super().read_sample()

        backend = IoErrorBackend(online=1)
        ctl = cp.Controller(profile(), "hold", backend)
        ctl.tick()
        ctl.tick()
        backend.fail_reads = True
        with self.assertRaisesRegex(cp.PolicyError, "telemetry unavailable; retaining owned inhibit"):
            ctl.close()
        self.assertEqual(backend.current, "inhibit-charge")
        self.assertTrue(ctl.owned)

    def test_live_cli_rejects_non_root_before_backend_creation(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "profile.json"
            path.write_text(json.dumps(BASE), encoding="utf-8")
            os.chmod(path, 0o600)
            rc = cp.main(["--config", str(path)],
                         backend_factory=lambda _p: self.fail("live backend created before root guard"),
                         geteuid=lambda: 1000, profile_owner_uid=os.stat(path).st_uid)
            self.assertEqual(rc, 1)

    def test_empty_simulated_capability_set_is_rejected(self) -> None:
        backend = cp.MemoryBackend(supported=set())
        with self.assertRaises(cp.PolicyError):
            backend.preflight()
        self.assertEqual(backend.writes, [])

    def test_enum_parser_requires_supported_values_and_current_marker(self) -> None:
        supported, current = cp.parse_behavior("auto [inhibit-charge] force-discharge\n")
        self.assertEqual(supported, {"auto", "inhibit-charge", "force-discharge"})
        self.assertEqual(current, "inhibit-charge")
        with self.assertRaises(cp.PolicyError):
            cp.parse_behavior("auto inhibit-charge\n")
        with self.assertRaises(cp.PolicyError):
            cp.parse_behavior("[auto] [inhibit-charge]\n")


if __name__ == "__main__":
    unittest.main()
