"""Host-only: generate and test the exact bounded, read-only serial plan."""
import json
import pathlib
import subprocess

out = pathlib.Path('/mnt/c/polaris-project/artifacts/M1.7C-NETWORK-N5A-CONTINUE')
out.mkdir(exist_ok=True)
awk = r'''{for(i=1;i<=NF;i++){t=$i;if(t ~ /^root=\/dev\/(dm-[0-9]+|nfs)$/ || t=="rdinit=/init" || t ~ /^console=tty[A-Za-z]*[0-9]+(,[0-9]+[neo]?[0-9]?)?$/ || t ~ /^loglevel=[0-9]+$/ || t ~ /^panic=-?[0-9]+$/ || t=="ignore_loglevel"){print t;shown++}else{omitted++}}} END{printf "CMDLINE_ALLOWLIST_END shown=%d omitted=%d\n",shown,omitted}'''
tests = [
    ('root=/dev/dm-0 androidboot.serialno=SECRET imei=SECRET console=ttyMSM0,115200n8 panic=5', ['root=/dev/dm-0','console=ttyMSM0,115200n8','panic=5']),
    ('serialno=SECRET root=/dev/nfs\nrdinit=/init loglevel=7 ignore_loglevel mac=SECRET', ['root=/dev/nfs','rdinit=/init','loglevel=7','ignore_loglevel']),
    ('root=SECRET console=SECRET rdinit=SECRET token=SECRET key=SECRET androidboot.mac=SECRET', []),
    ('xroot=/dev/dm-0 root=/dev/dm-0SECRET panic=1SECRET console=tty0SECRET', []),
]
for data, expected in tests:
    result = subprocess.run(['awk',awk],input=data,text=True,capture_output=True,check=True).stdout
    assert result.splitlines()[:-1] == expected, result
    assert 'SECRET' not in result

def step(s, body, limit, patterns):
    return dict(step=s,body=body,timeout=limit,required=patterns)
health = "printf '__N5A_SERIAL_HEALTH_OK__\\n'"
steps = [
    step('00C',health,2,['(?m)^__N5A_SERIAL_HEALTH_OK__\r?$']),
    step('02C',"( set -e; printf 'pid1-exe='; readlink /proc/1/exe; printf 'pid1-comm='; cat /proc/1/comm )",5,['pid1-exe=/usr/bin/bash','pid1-comm=sh']),
    step('14R',"awk '"+awk+"' /proc/cmdline",5,['(?m)^root=/dev/(dm-[0-9]+|nfs)\r?$','(?m)^CMDLINE_ALLOWLIST_END shown=[0-9]+ omitted=[0-9]+\r?$']),
    step('14H',health,2,['(?m)^__N5A_SERIAL_HEALTH_OK__\r?$']),
    step('15', '/usr/lib/systemd/systemd --version',5,['(?m)^systemd [0-9]+']),
    step('16',health,2,['(?m)^__N5A_SERIAL_HEALTH_OK__\r?$']),
    step('17',"( set -o pipefail; /usr/lib/systemd/systemd --help | sed -n '1,48p' )",8,['--system','systemd']),
    step('18R',"( set -e; awk '$2==\"/\" || $2==\"/run\" {print}' /proc/mounts; test -w /run; printf 'RUN_WRITABLE\\n' )",5,['(?m)^tmpfs /run tmpfs rw,','(?m)^192\\.168\\.7\\.1:\\S* / nfs4 ro,','(?m)^RUN_WRITABLE\r?$']),
    step('19',"( set -e; ip -brief addr show dev usb0; grep ' / nfs' /proc/mounts )",5,['usb0\\s+UP\\s+192\\.168\\.7\\.2/24',' / nfs4 ro,']),
    step('20',"printf '__N5A_SERIAL_HEALTH_OK__\\nN5A_AUDIT_END\\n'",2,['(?m)^__N5A_SERIAL_HEALTH_OK__\r?$','(?m)^N5A_AUDIT_END\r?$']),
]
for s in steps:
    assert len(s['body']) < 1800
    subprocess.run(['bash','-n'],input=s['body'],text=True,check=True)
(out/'plan.json').write_text(json.dumps(steps,indent=2)+'\n')
(out/'offline-validation.txt').write_text('PASS: 4 allowlist privacy cases; 10 bash syntax checks. No device access.\n')
print('PASS: 4 privacy fixtures; 10 shell syntax checks; plan.json generated')
