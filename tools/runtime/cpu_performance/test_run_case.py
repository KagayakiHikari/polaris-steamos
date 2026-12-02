"""Host fixtures for fail-closed preconditions and ownership-aware rollback."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).with_name('run-case.sh')

class RunnerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.sys = self.base / 'sys'
        self.state = self.base / 'state'
        self.state.mkdir()
        for ix, old, minimum in [(0, 1766400, 300000), (4, 2649600, 825600)]:
            p = self.sys / f'devices/system/cpu/cpufreq/policy{ix}'
            p.mkdir(parents=True)
            for name, value in {'scaling_max_freq': old, 'scaling_min_freq': minimum,
                                'scaling_cur_freq': minimum,
                                'scaling_available_frequencies': f'{minimum} 1000000 {old}'}.items():
                (p/name).write_text(str(value))
        battery = self.sys / 'class/power_supply/qcom-battery'
        battery.mkdir(parents=True)
        for name, value in {'temp': 370, 'capacity': 80, 'voltage_now': 4000000, 'current_now': -1}.items():
            (battery/name).write_text(str(value))
        for i in range(23):
            zone = self.sys / f'class/thermal/thermal_zone{i}'
            zone.mkdir(parents=True)
            (zone/'type').write_text(f'cpu{i}-thermal')
            (zone/'temp').write_text('39000')
        self.bench = self.state/'cpu-throughput'
        self.set_bench('#!/bin/sh\nexit 1\n')
        # Host has no BusyBox: dispatch to host utilities for sysfs fixture behavior.
        dispatch = self.base/'host-dispatch'
        dispatch.write_text('#!/bin/sh\nexec "$@"\n')
        dispatch.chmod(0o700)
        self.env = os.environ | {'CPU_BENCH_BUSYBOX': shutil.which('busybox') or str(dispatch),
                                'CPU_BENCH_SYSFS': str(self.sys), 'CPU_BENCH_STATE': str(self.state)}

    def set_bench(self, content):
        self.bench.write_text(content)
        self.bench.chmod(0o700)
        (self.state/'benchmark.sha256').write_text(hashlib.sha256(self.bench.read_bytes()).hexdigest()+'  '+str(self.bench)+'\n')

    def run_case(self, cap='1000000'):
        return subprocess.run(['sh', str(SCRIPT), cap, cap, '10', '0,1,2,3', 'test'], env=self.env,
                              capture_output=True, text=True, timeout=15)

    def assert_restored(self):
        for ix, expected in [(0, '1766400'), (4, '2649600')]:
            self.assertEqual((self.sys/f'devices/system/cpu/cpufreq/policy{ix}/scaling_max_freq').read_text().strip(), expected)

    def test_unadvertised_frequency_no_mutation(self):
        self.assertNotEqual(self.run_case('1100000').returncode, 0)
        self.assert_restored()

    def test_warm_start_no_mutation(self):
        (self.sys/'class/thermal/thermal_zone0/temp').write_text('46000')
        self.assertIn('not at baseline', self.run_case().stderr)
        self.assert_restored()

    def test_benchmark_failure_restores(self):
        self.assertNotEqual(self.run_case().returncode, 0)
        self.assert_restored()
        self.assertEqual((self.state/'cases/test/restore.rc').read_text().strip(), '0')

    def test_external_owner_is_preserved(self):
        p = self.sys/'devices/system/cpu/cpufreq/policy4/scaling_max_freq'
        self.set_bench(f'#!/bin/sh\nprintf 900000 > "{p}"\nexit 1\n')
        self.assertNotEqual(self.run_case().returncode, 0)
        self.assertEqual(p.read_text(), '900000')
        self.assertEqual((self.state/'cases/test/restore.rc').read_text().strip(), '1')

    def test_missing_battery_holds(self):
        (self.sys/'class/power_supply/qcom-battery/temp').unlink()
        self.assertNotEqual(self.run_case().returncode, 0)
        self.assert_restored()

    def test_thermal_stop_restores(self):
        self.env['CPU_BENCH_THERMAL_POLICY'] = 'low-temperature'
        p = self.sys/'class/thermal/thermal_zone0/temp'
        self.set_bench(f'#!/bin/sh\nprintf 50000 > "{p}"\nexec sleep 10\n')
        result = self.run_case()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('thermal stop line', result.stderr)
        self.assert_restored()

    def test_default_kernel_does_not_apply_50c_stop(self):
        self.env.pop('CPU_BENCH_THERMAL_POLICY', None)
        p = self.sys/'class/thermal/thermal_zone0/temp'
        self.set_bench(f'#!/bin/sh\nprintf 70000 > "{p}"\nexec sleep 2\n')
        result = self.run_case()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.state/'cases/test/thermal-policy').read_text().strip(), 'kernel')
        self.assert_restored()

    def test_unknown_thermal_policy_no_mutation(self):
        self.env['CPU_BENCH_THERMAL_POLICY'] = 'unknown'
        self.assertIn('unknown thermal policy', self.run_case().stderr)
        self.assert_restored()

    def test_battery_stop_restores(self):
        p = self.sys/'class/power_supply/qcom-battery/temp'
        self.set_bench(f'#!/bin/sh\nprintf 400 > "{p}"\nexec sleep 10\n')
        result = self.run_case()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('battery temperature', result.stderr)
        self.assert_restored()

if __name__ == '__main__':
    unittest.main()
