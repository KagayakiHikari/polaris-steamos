import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from analyze_case import Hold, analyze_case


class AnalyzeCaseTests(unittest.TestCase):
    duration = 60
    cpus = list(range(8))
    cap0 = 1132800
    cap4 = 1209600

    def make_case(self, root: Path) -> Path:
        root.mkdir()
        (root / "case.rc").write_text("0\n", encoding="ascii")
        (root / "restore.rc").write_text("0\n", encoding="ascii")
        (root / "caps.before").write_text(
            f"/sys/devices/system/cpu/cpufreq/policy0 1766400 {self.cap0}\n"
            f"/sys/devices/system/cpu/cpufreq/policy4 2649600 {self.cap4}\n",
            encoding="ascii",
        )
        cpus = ",".join(str(cpu) for cpu in self.cpus)
        lines = [
            f"#META mode=dual8 requested_seconds={self.duration} workers=8 cpus={cpus} units=64_round_mix_blocks",
            "elapsed_s,interval_s,worker_index,cpu,work_units,checksum_hex",
        ]
        for second in range(1, self.duration + 1):
            for worker, cpu in enumerate(self.cpus):
                lines.append(f"{second},1.000000,{worker},{cpu},100,123456789abcdef0")
        lines.append(f"#DONE status=complete elapsed_ms={self.duration * 1000} rows={self.duration * 8}")
        (root / "throughput.csv").write_text("\n".join(lines) + "\n", encoding="ascii")
        telemetry = []
        all_samples = [(-1, 44000)] + [(sec, 43000) for sec in range(self.duration)]
        for sec, max_temp in all_samples:
            for zone in range(23):
                value = max_temp if zone == 0 else 40000
                telemetry.append(f"thermal,cpu{zone}-thermal,{value}")
            telemetry.append("cooling,cpu-thermal,0")
            uptime = 1000.0 + sec
            telemetry.append(
                f"sample,{uptime:.1f},390,96,4300000,-1000,{max_temp},"
                f"{self.cap0},{self.cap4}"
            )
        (root / "telemetry.log").write_text("\n".join(telemetry) + "\n", encoding="ascii")
        return root

    def test_valid_case_produces_measurement_not_best_claim(self):
        with tempfile.TemporaryDirectory() as temp:
            result = analyze_case(self.make_case(Path(temp) / "valid"))
        self.assertEqual(result["status"], "MEASURED")
        self.assertEqual(result["mode"], "dual8")
        self.assertEqual(result["schema"], "n25-cpu-sustain-analysis-v1")
        self.assertTrue(result["measurement_steady_state_candidate"])
        self.assertTrue(result["temperature_mc"]["preferred_late_ceiling_met"])
        self.assertFalse(result["limits"]["best_mode_claim"])

    def test_kernel_policy_keeps_measurement_above_50c(self):
        with tempfile.TemporaryDirectory() as temp:
            case = self.make_case(Path(temp) / "kernel")
            (case / "thermal-policy").write_text("kernel\n", encoding="ascii")
            path = case / "telemetry.log"
            lines = []
            for line in path.read_text(encoding="ascii").splitlines():
                fields = line.split(",")
                if fields[:2] == ["thermal", "cpu0-thermal"] and fields[2] == "43000":
                    fields[2] = "70000"
                elif fields[0] == "sample" and fields[6] == "43000":
                    fields[6] = "70000"
                lines.append(",".join(fields))
            path.write_text("\n".join(lines) + "\n", encoding="ascii")
            result = analyze_case(case)
        self.assertEqual(result["temperature_mc"]["maximum"], 70000)
        self.assertEqual(result["schema"], "n25-cpu-sustain-analysis-v2")
        self.assertIsNone(result["temperature_mc"]["stopline_mc"])
        self.assertIsNone(result["limits"]["thermal_stopline_crossed"])

    def test_unknown_recorded_thermal_policy_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            case = self.make_case(Path(temp) / "unknown-policy")
            (case / "thermal-policy").write_text("unknown\n", encoding="ascii")
            with self.assertRaisesRegex(Hold, "unknown thermal policy"):
                analyze_case(case)

    def test_irregular_realistic_telemetry_timing_is_analyzed_without_joining_bins(self):
        with tempfile.TemporaryDirectory() as temp:
            case = self.make_case(Path(temp) / "irregular")
            lines = (case / "telemetry.log").read_text(encoding="ascii").splitlines()
            groups, group = [], []
            for line in lines:
                group.append(line)
                if line.startswith("sample,"):
                    groups.append(group)
                    group = []
            self.assertFalse(group)
            cold, active = groups[0], groups[1:]
            # Simulate sysfs reads taking 1.2s, with small scheduling variation
            # represented by alternating 1- and 2-source-sample gaps.
            selected = [active[round(i * (len(active) - 1) / 50)] for i in range(51)]
            rewritten = list(cold)
            for index, block in enumerate(selected):
                for line in block:
                    if line.startswith("sample,"):
                        fields = line.split(",")
                        fields[1] = f"{1000.0 + index * 1.2:.1f}"
                        line = ",".join(fields)
                    rewritten.append(line)
            (case / "telemetry.log").write_text("\n".join(rewritten) + "\n", encoding="ascii")
            result = analyze_case(case)
        self.assertEqual(result["status"], "MEASURED")
        self.assertEqual(result["samples"]["throughput_seconds"], self.duration)
        self.assertEqual(result["samples"]["telemetry_points"], 51)
        self.assertAlmostEqual(result["samples"]["telemetry_max_gap_s"], 1.2)
        self.assertEqual(result["late_window"]["telemetry_count"], 26)

    def test_telemetry_gap_over_three_seconds_holds(self):
        with tempfile.TemporaryDirectory() as temp:
            case = self.make_case(Path(temp) / "telemetry-gap")
            path = case / "telemetry.log"
            lines = path.read_text(encoding="ascii").splitlines()
            sample_index = 0
            output = []
            for line in lines:
                if line.startswith("sample,"):
                    fields = line.split(",")
                    if sample_index == 3:
                        fields[1] = "1006.0"
                        line = ",".join(fields)
                    elif sample_index > 3:
                        fields[1] = f"{float(fields[1]) + 4.0:.1f}"
                        line = ",".join(fields)
                    sample_index += 1
                output.append(line)
            path.write_text("\n".join(output) + "\n", encoding="ascii")
            with self.assertRaisesRegex(Hold, "gap exceeds 3 seconds"):
                analyze_case(case)

    def test_hard_thermal_limit_fails(self):
        with tempfile.TemporaryDirectory() as temp:
            case = self.make_case(Path(temp) / "hot")
            log = (case / "telemetry.log").read_text(encoding="ascii")
            lines = log.splitlines()
            for index, line in enumerate(lines):
                if line.startswith("sample,1010.0,"):
                    fields = line.split(",")
                    fields[6] = "50000"
                    lines[index] = ",".join(fields)
                    lines[index - 24] = "thermal,cpu0-thermal,50000"
                    break
            (case / "telemetry.log").write_text("\n".join(lines) + "\n", encoding="ascii")
            with self.assertRaisesRegex(Hold, "thermal stop line"):
                analyze_case(case)

    def test_nonzero_restore_status_fails(self):
        with tempfile.TemporaryDirectory() as temp:
            case = self.make_case(Path(temp) / "restore")
            (case / "restore.rc").write_text("1\n", encoding="ascii")
            with self.assertRaisesRegex(Hold, "restore.rc"):
                analyze_case(case)

    def test_missing_worker_sample_fails(self):
        with tempfile.TemporaryDirectory() as temp:
            case = self.make_case(Path(temp) / "gap")
            path = case / "throughput.csv"
            lines = path.read_text(encoding="ascii").splitlines()
            lines.remove("30,1.000000,7,7,100,123456789abcdef0")
            path.write_text("\n".join(lines) + "\n", encoding="ascii")
            with self.assertRaisesRegex(Hold, "row count mismatch"):
                analyze_case(case)

    def test_downclock_fraction_uses_requested_cap(self):
        with tempfile.TemporaryDirectory() as temp:
            case = self.make_case(Path(temp) / "downclock")
            path = case / "telemetry.log"
            lines = path.read_text(encoding="ascii").splitlines()
            changed = []
            for line in lines:
                if line.startswith("sample,") and float(line.split(",")[1]) >= 1030.0:
                    fields = line.split(",")
                    fields[7] = str(self.cap0 // 2)
                    line = ",".join(fields)
                changed.append(line)
            path.write_text("\n".join(changed) + "\n", encoding="ascii")
            result = analyze_case(case)
            self.assertGreater(result["below_90pct_requested_cap_fraction"]["0"], 0.0)

    def test_temperature_drift_prevents_steady_candidate(self):
        with tempfile.TemporaryDirectory() as temp:
            case = self.make_case(Path(temp) / "drift")
            path = case / "telemetry.log"
            lines = path.read_text(encoding="ascii").splitlines()
            active_sample = 0
            output = []
            for line in lines:
                if line.startswith("thermal,"):
                    if active_sample >= 30 and line.startswith("thermal,cpu0-thermal,"):
                        temp_mc = 43000 + (active_sample - 30) * 30
                        line = f"thermal,cpu0-thermal,{temp_mc}"
                elif line.startswith("sample,"):
                    if active_sample > 0:
                        fields = line.split(",")
                        if active_sample >= 30:
                            fields[6] = str(43000 + (active_sample - 30) * 30)
                            line = ",".join(fields)
                        active_sample += 1
                    else:
                        active_sample = 1
                output.append(line)
            path.write_text("\n".join(output) + "\n", encoding="ascii")
            result = analyze_case(case)
            self.assertFalse(result["measurement_steady_state_candidate"])


if __name__ == "__main__":
    unittest.main()
