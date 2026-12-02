"""Host-only behavioral verification with ordinary-file sysfs fixtures."""
from pathlib import Path
import tempfile, subprocess, os, hashlib, json
root=Path(__file__).resolve().parents[2]
script=root/'tools/runtime/thermalctl.sh'
board=root/'boards/polaris/thermal.profile'
with tempfile.TemporaryDirectory() as td:
    t=Path(td); sys=t/'sys'; sys.mkdir(); state=t/'state'
    for i in range(8):
        z=sys/f'thermal_zone{i+13}'; z.mkdir()
        for name,value in {'type':f'cpu{i}-thermal','temp':'43000',
                           'trip_point_0_type':'passive','trip_point_0_temp':'90000','trip_point_0_hyst':'2000',
                           'trip_point_2_type':'passive','trip_point_2_temp':'95000','trip_point_2_hyst':'2000',
                           'trip_point_1_type':'critical','trip_point_1_temp':'110000'}.items():
            (z/name).write_text(value+'\n')
    env=dict(os.environ, THERMAL_SYSFS_ROOT=str(sys),THERMAL_STATE_DIR=str(state),THERMAL_BOARD_PROFILE=str(board))
    def call(*args,ok=True):
        r=subprocess.run(['sh',str(script),*args],env=env,text=True,capture_output=True)
        assert (r.returncode==0)==ok,(args,r.returncode,r.stdout,r.stderr)
        return r
    def files(): return {str(p.relative_to(sys)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sys.rglob('*') if p.is_file()}
    baseline=files()
    assert 'controls_visible=0' in call('status').stdout
    assert 'controls_visible=1' in call('show').stdout
    assert 'controls_visible=0' in call('hide').stdout
    assert files()==baseline, 'visibility must not mutate policy'
    call('profile','balanced')
    for z in sys.iterdir():
        assert (z/'trip_point_0_temp').read_text().strip()=='70000'
        assert (z/'trip_point_2_temp').read_text().strip()=='80000'
        assert (z/'trip_point_1_temp').read_text().strip()=='110000'
        assert (z/'trip_point_0_hyst').read_text().strip()=='2000'
    selected=files(); cfg=(state/'thermal.conf').read_bytes()
    for a,b in [('91','99'),('54','80'),('75','76'),('-1','80'),('$(touch /tmp/thermal-injection)','80')]:
        call('set',a,b,ok=False)
        assert files()==selected and (state/'thermal.conf').read_bytes()==cfg
    call('hide'); assert files()==selected
    # Failure in a later zone must be detected in preflight before any writes.
    last=sys/'thermal_zone20/trip_point_1_temp'; last.write_text('109000\n')
    guarded=files(); call('set','65','75',ok=False); assert files()==guarded
    last.write_text('110000\n'); call('profile','kernel')
    assert files()==baseline
    conf=state/'thermal.conf'
    saved=conf.read_bytes()
    lock=state/'operation.lock'; lock.mkdir()
    call('show',ok=False); call('profile','cool',ok=False)
    assert conf.read_bytes()==saved and files()==baseline
    lock.rmdir()
    # Force TERM immediately after config rename, while apply still owns rollback.
    # This injects a real process signal through a host-only command dependency.
    assert not Path('/bin/busybox').exists(), 'signal fixture requires native command dispatch'
    shim=t/'shim'; shim.mkdir(); marker=t/'signalled'
    mv=shim/'mv'
    mv.write_text('#!/bin/sh\n/bin/mv "$@" || exit $?\n'
                  'if [ "$2" = "$THERMAL_TEST_CONF" ] && [ ! -e "$THERMAL_TEST_MARKER" ]; then\n'
                  '  : > "$THERMAL_TEST_MARKER"\n  kill -TERM "$PPID"\nfi\n')
    mv.chmod(0o755)
    old_env=env.copy()
    env.update(PATH=str(shim)+':'+os.environ['PATH'],THERMAL_TEST_CONF=str(conf),THERMAL_TEST_MARKER=str(marker))
    r=call('profile','cool',ok=False)
    assert marker.exists() and 'ROLLBACK_VERIFIED=1' in r.stderr
    assert conf.read_bytes()==saved and files()==baseline
    env=old_env
    conf.write_text('controls_visible=0\ncontrols_visible=1\n')
    call('apply',ok=False); assert files()==baseline
    print(json.dumps({'result':'PASS','checks':['indices resolved by type','show/hide policy invariant','8-zone application',
                     'critical+hysteresis unchanged','bounds+injection rejected before writes','later-zone preflight atomicity',
                     'kernel defaults restored','shared lock blocks visibility+policy writers',
                     'TERM after config commit restores config+all thresholds','duplicate settings rejected'], 'target_test':'separate'}))
