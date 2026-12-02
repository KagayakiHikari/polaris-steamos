import tempfile
import unittest
from pathlib import Path

from validate_session_capture import GateError, validate


class SessionCaptureValidatorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.write_valid()

    def tearDown(self):
        self.temp.cleanup()

    def write(self, name, value):
        (self.base / name).write_text(value, encoding="utf-8")

    def state_text(self, boot="boot-a", success=4, fail=0, rtc=100, passive=90000):
        lines = [
            f"phase=test\nboot_id={boot}\nsuspend_success={success}\nsuspend_fail={fail}\nrtc_epoch={rtc}\nrtc_alarm=\n",
            "thermal.zone0.type=cpu temp=38000\n",
            f"thermal.zone0.trip0=passive,{passive}\n",
            "thermal.zone0.trip1=critical,110000\n",
            "supply.battery0.online=0\nsupply.battery0.status=Discharging\nsupply.usb.online=1\n",
            "charger_policy.battery0=unavailable\nsupply_attribute.battery0.charge_behaviour=absent\n",
        ]
        return "".join(lines)

    def disk_line(self, name, delta=0):
        # 17 /proc/diskstats fields after device name; indexes 3,7,8,9,10,14,16 are ignored.
        vals = [1, 2, 3, 4, 5, 6, 7, 8, 0, 10, 11, 12, 13, 14, 15, 16, 17]
        vals[0] += delta
        return f"8 0 {name} " + " ".join(map(str, vals)) + "\n"

    def disk_text(self, changed=None):
        return "".join(self.disk_line(f"sd{x}", 1 if f"sd{x}" == changed else 0) for x in "abcdef")

    def write_valid(self):
        self.write("before.state", self.state_text())
        self.write("after.state", self.state_text(success=5, rtc=160))
        self.write("diskstats.before", self.disk_text())
        self.write("diskstats.after", self.disk_text())
        self.write("interrupts.before", " 55: 1 2 GICv3 51 Level pm8xxx_rtc_alarm\n")
        self.write("interrupts.after", " 55: 2 2 GICv3 51 Level pm8xxx_rtc_alarm\n")
        self.write("dmesg.before", "[1.0] booting\n")
        self.write("dmesg.after", "[1.0] booting\n[61.0] resumed\n")

    def assert_gate_fails(self, mutate, expected):
        mutate()
        with self.assertRaisesRegex(GateError, expected):
            validate(self.base)

    def test_valid_software_evidence_passes(self):
        validate(self.base)

    def test_live_temperature_change_is_not_configuration_change(self):
        self.write("after.state", self.state_text(success=5, rtc=160).replace("temp=38000", "temp=36000"))
        validate(self.base)

    def test_split_temperature_fields_pass(self):
        self.write("after.state", self.state_text(success=5, rtc=160).replace("cpu temp=38000", "cpu\nthermal.zone0.temp=36000"))
        validate(self.base)

    def test_type_change_still_fails(self):
        self.assert_gate_fails(lambda: self.write("after.state", self.state_text(success=5, rtc=160).replace("cpu temp=38000", "gpu temp=36000")), "thermal zone types/trips changed")

    def test_malformed_legacy_temperature_fails(self):
        self.assert_gate_fails(lambda: self.write("after.state", self.state_text(success=5, rtc=160).replace("temp=38000", "temp=unknown")), "malformed legacy thermal")

    def test_missing_thermal_trip_fails(self):
        self.assert_gate_fails(lambda: self.write("after.state", self.state_text(success=5, rtc=160).replace("thermal.zone0.trip0=passive,90000\n", "")), "thermal zone types/trips changed")

    def test_concatenated_empty_alarm_fails(self):
        self.assert_gate_fails(lambda: self.write("after.state", self.state_text(success=5, rtc=160).replace("rtc_alarm=\n", "rtc_alarm=supply.battery0.type=Battery\n")), "RTC alarm is armed or malformed")

    def test_alarm_left_armed_fails(self):
        self.assert_gate_fails(lambda: self.write("after.state", self.state_text(success=5, rtc=160).replace("rtc_alarm=\n", "rtc_alarm=200\n")), "RTC alarm is armed or malformed")

    def test_missing_alarm_readback_fails(self):
        self.assert_gate_fails(lambda: self.write("after.state", self.state_text(success=5, rtc=160).replace("rtc_alarm=\n", "")), "missing RTC alarm readback")

    def test_missing_capture_fails_closed(self):
        (self.base / "dmesg.after").unlink()
        with self.assertRaisesRegex(GateError, "unreadable"):
            validate(self.base)

    def test_boot_id_change_fails(self):
        self.assert_gate_fails(lambda: self.write("after.state", self.state_text(boot="boot-b", success=5, rtc=160)), "boot ID changed")

    def test_suspend_counter_failure_fails(self):
        self.assert_gate_fails(lambda: self.write("after.state", self.state_text(success=4, rtc=160)), "advance exactly once")

    def test_rtc_irq_failure_fails(self):
        self.assert_gate_fails(lambda: self.write("interrupts.after", " 55: 1 2 GICv3 51 Level pm8xxx_rtc_alarm\n"), "IRQ did not advance")

    def test_missing_ufs_device_fails(self):
        self.assert_gate_fails(lambda: self.write("diskstats.after", self.disk_text().replace(self.disk_line("sdf"), "")), "missing required UFS")

    def test_ufs_counter_change_fails(self):
        self.assert_gate_fails(lambda: self.write("diskstats.after", self.disk_text(changed="sdc")), "counter changed")

    def test_new_kernel_fatal_fails(self):
        self.assert_gate_fails(lambda: self.write("dmesg.after", "[1.0] booting\n[61.0] BUG: resume failed\n"), "new kernel fatal")

    def test_thermal_trip_change_fails(self):
        self.assert_gate_fails(lambda: self.write("after.state", self.state_text(success=5, rtc=160, passive=91000)), "thermal zone types/trips changed")

    def test_missing_required_state_fails(self):
        self.assert_gate_fails(lambda: self.write("after.state", "boot_id=boot-a\n"), "missing suspend_success")

    def test_power_supply_change_fails(self):
        self.assert_gate_fails(lambda: self.write("after.state", self.state_text(success=5, rtc=160).replace("supply.usb.online=1", "supply.usb.online=0")), "power-supply online/status/policy changed")

    def test_nonzero_suspend_failure_counter_fails(self):
        self.assert_gate_fails(lambda: self.write("before.state", self.state_text(fail=1)), "fail counter must be zero")

    def test_missing_power_supply_evidence_fails(self):
        self.assert_gate_fails(lambda: self.write("after.state", self.state_text(success=5, rtc=160).replace("supply.battery0.online=0\n", "")), "evidence keys changed")


if __name__ == "__main__":
    unittest.main()
