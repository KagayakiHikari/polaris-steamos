import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

p = Path(__file__).parents[1] / 'audit_graphics_provider.py'
spec = importlib.util.spec_from_file_location('auditor', p)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

class GuestResolveTests(unittest.TestCase):
    def test_absolute_link_is_guest_root_relative(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / 'usr/lib').mkdir(parents=True)
            (root / 'usr/lib/x').touch()
            (root / 'lib').symlink_to('/usr/lib', target_is_directory=True)
            self.assertEqual(m.guest_resolve(root, '/lib/x'), root / 'usr/lib/x')

    def test_parent_escape_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / 'lib').symlink_to('../../outside')
            self.assertIsNone(m.guest_resolve(root, '/lib/file'))

class PreflightGateTests(unittest.TestCase):
    def make_root(self):
        temp = tempfile.TemporaryDirectory()
        root = Path(temp.name)
        for rel in ('etc/ld.so.cache', 'usr/sbin/ldconfig'):
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()
        for _, (_, _, interp, dirs) in m.ARCHES.items():
            for rel in [interp, dirs[0] + '/libvulkan.so.1', dirs[0] + '/libvulkan_freedreno.so']:
                path = root / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.touch()
        return temp, root

    def test_missing_required_loader_target_blocks(self):
        temp, root = self.make_root()
        self.addCleanup(temp.cleanup)
        (root / 'usr/lib/i386-linux-gnu/libvulkan.so.1').unlink()
        with patch.object(m, 'elf_info', return_value=(('ELF32', 'Intel 80386'), [], None)):
            report = m.audit(root)
        self.assertEqual(report['preflight_status'], 'blocked')
        self.assertTrue(any(b['kind'] == 'required_elf_missing' and b['path'].endswith('/libvulkan.so.1') for b in report['blockers']))

    def test_wrong_target_arch_blocks(self):
        temp, root = self.make_root()
        self.addCleanup(temp.cleanup)
        def fake_elf(path, _readelf):
            if str(path).endswith('/usr/lib/x86_64-linux-gnu/libvulkan.so.1'):
                return ('ELF32', 'Intel 80386'), [], None
            if '/i386-linux-gnu/' in str(path):
                return ('ELF32', 'Intel 80386'), [], None
            return ('ELF64', 'Advanced Micro Devices X86-64'), [], None
        with patch.object(m, 'elf_info', side_effect=fake_elf):
            report = m.audit(root)
        self.assertEqual(report['preflight_status'], 'blocked')
        self.assertTrue(any(b['kind'] == 'required_elf_invalid' and b['path'].endswith('/libvulkan.so.1') for b in report['blockers']))

    def test_custom_driver_soname_is_checked_and_missing_blocks(self):
        temp, root = self.make_root()
        self.addCleanup(temp.cleanup)
        def fake_elf(path, _readelf):
            if '/i386-linux-gnu/' in str(path):
                return ('ELF32', 'Intel 80386'), [], None
            return ('ELF64', 'Advanced Micro Devices X86-64'), [], None
        with patch.object(m, 'elf_info', side_effect=fake_elf):
            report = m.audit(root, driver_soname='libvulkan_custom.so')
        self.assertEqual(report['driver_soname'], 'libvulkan_custom.so')
        self.assertEqual(report['preflight_status'], 'blocked')
        self.assertEqual(sum(b['kind'] == 'required_elf_missing' and b['path'].endswith('/libvulkan_custom.so') for b in report['blockers']), 2)
        self.assertFalse(any(b.get('path', '').endswith('/libvulkan_freedreno.so') for b in report['blockers']))

if __name__ == '__main__':
    unittest.main()


