#!/usr/bin/env python3
"""Host-side shell logic tests using ordinary temporary files and mocked commands.

No real mount, module load, UDC access, TTY, or device operation is performed.
This does not test AArch64 execution or USB enumeration.
"""
import os
from pathlib import Path
import subprocess
import tempfile

project = Path('/mnt/c/polaris-project')
source = (project / 'artifacts/m1.3b/init').read_text()
function = source.split('setup_usb() (', 1)[1].split('\n# USB setup/session', 1)[0]
function = 'setup_usb() (' + function
assert source.index('usb_worker &') < source.rindex('while :; do')
assert 'setsid /bin/sh /init --usb-session' in source
assert 'exec 0</dev/ttyGS0 1>/dev/ttyGS0 2>&1' in source
assert 'exec cttyhack sh -i' in source

for scenario in ('success', 'no_udc', 'ambiguous', 'multiple_select',
                 'module_error', 'bind_error', 'tty_timeout', 'release_error'):
    with tempfile.TemporaryDirectory(prefix='m1.3b-mock-') as temporary:
        root = Path(temporary)
        udcs = root / 'sys/class/udc'
        udcs.mkdir(parents=True)
        (root / 'sys/kernel/config/usb_gadget').mkdir(parents=True)
        (root / 'dev').mkdir()
        if scenario != 'tty_timeout':
            (root / 'dev/ttyGS0').touch()
        if scenario != 'no_udc':
            for name in (('a600000.usb', 'other.usb') if scenario in
                         ('ambiguous', 'multiple_select') else ('a600000.usb',)):
                device = udcs / name / 'device'
                device.mkdir(parents=True)
                node = root / 'of' / ('usb@a600000' if name == 'a600000.usb'
                                      and scenario != 'ambiguous' else name)
                node.mkdir(parents=True, exist_ok=True)
                (device / 'of_node').symlink_to(node)
        body = function
        for path in ('/sys/class/udc', '/sys/kernel/config', '/dev/ttyGS0', '/lib/modules'):
            body = body.replace(path, str(root) + path)
        # Mock the character-device existence check with a regular-file check.
        body = body.replace('[ ! -c ', '[ ! -e ')
        prelude = r'''
sleep() { :; }
uname() {
    if [ "$SCENARIO" = release_error ]; then echo bad-release;
    else echo 7.1.0-rc1-sdm845-g85f1df2a4ec7; fi
}
mount() { echo "mount $*" >> "$TRACE"; }
insmod() {
    echo "insmod $*" >> "$TRACE"
    if [ "$SCENARIO" = module_error ]; then echo 'mock insmod error' >&2; return 7; fi
}
mkdir() {
    command mkdir "$@" || return
    case "$1" in
        */usb_gadget/mix2s_m1)
            command mkdir "$1/strings" "$1/configs" "$1/functions"
            if [ "$SCENARIO" = bind_error ]; then command mkdir "$1/UDC"; fi
            ;;
    esac
}
'''
        env = dict(os.environ, SCENARIO=scenario, TRACE=str(root / 'trace'))
        result = subprocess.run(['/bin/sh', '-c', prelude + body + '\nsetup_usb\n'],
                                env=env, capture_output=True, text=True, timeout=5)
        output = result.stdout + result.stderr
        ok = scenario in ('success', 'multiple_select')
        assert (result.returncode == 0) == ok, (scenario, result.returncode, output)
        expected = {
            'success': 'ttyGS0 ready', 'multiple_select': 'selected UDC: a600000.usb',
            'no_udc': 'no UDC available', 'ambiguous': 'ambiguous UDC identity',
            'module_error': 'insmod failed:', 'bind_error': 'UDC bind failed',
            'tty_timeout': 'ttyGS0 timeout', 'release_error': 'kernel release mismatch',
        }[scenario]
        assert expected in output, (scenario, output)
        trace = (root / 'trace').read_text() if (root / 'trace').exists() else ''
        if scenario in ('no_udc', 'ambiguous', 'release_error'):
            assert 'insmod ' not in trace
        if ok:
            loads = [line.rsplit('/', 1)[-1] for line in trace.splitlines()
                     if line.startswith('insmod ')]
            assert loads == ['libcomposite.ko', 'u_serial.ko', 'usb_f_acm.ko']
            gadget = root / 'sys/kernel/config/usb_gadget/mix2s_m1'
            assert (gadget / 'UDC').read_text().strip() == 'a600000.usb'
            assert sorted(p.name for p in (gadget / 'functions').iterdir()) == ['acm.usb0']
            assert (gadget / 'configs/c.1/acm.usb0').is_symlink()
        print(f'mocked setup_usb {scenario}: PASS')
print('USB session ordering and independent PID1 fallback: PASS (static check)')
