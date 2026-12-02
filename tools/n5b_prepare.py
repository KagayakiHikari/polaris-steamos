import hashlib, json, pathlib, subprocess
BASE=pathlib.Path('/mnt/c/polaris-project')
OUT=BASE/'artifacts/M1.7C-NETWORK-N5B'
OUT.mkdir(exist_ok=True)
def step(name,body,required,timeout=5):
    subprocess.run(['bash','-n'],input=body,text=True,check=True)
    return dict(step=name,body=body,timeout=timeout,required=required)
plan=[
step('01',"printf 'N5B_HEALTH_OK\\n'",['(?m)^N5B_HEALTH_OK\r?$'],2),
step('02',"( set -e; readlink /proc/1/exe; ps -p 1 -o pid,sid,pgid,tpgid,tty,stat,comm; ps -t ttyGS0 -o pid,ppid,sid,pgid,tpgid,tty,stat,comm || test $? -eq 1; for n in 0 1 2; do readlink /proc/1/fd/$n; done )",['/usr/bin/bash','ttyGS0','/dev/ttyGS0']),
step('03',"( set -e; awk '$2==\"/\" || $2==\"/run\" || $2==\"/sys/fs/cgroup\" {print}' /proc/mounts; ip -brief -4 addr show dev usb0; test -w /run; test ! -e /run/n5b; printf 'RAM_STAGE_UNUSED\\n' )",[' / nfs4 ro,','tmpfs /run tmpfs rw,','192\\.168\\.7\\.2/24','RAM_STAGE_UNUSED']),
step('04',"( set -e; for d in /sys/block/sd*; do test -e \"$d/stat\" || continue; printf '%s ' \"${d##*/}\"; cat \"$d/stat\"; done; printf 'BLOCK_STATS_END\\n' )",['(?m)^sda +[0-9]+','BLOCK_STATS_END']),
step('05',"printf 'N5B_HEALTH_OK\\n'",['(?m)^N5B_HEALTH_OK\r?$'],2),
]
data=json.dumps(plan,indent=2)+'\n'
(OUT/'preflight.json').write_text(data)
h=hashlib.sha256(data.encode()).hexdigest().upper()
controller=(BASE/'tools/n5a_continue.ps1').read_text()
controller=controller[controller.index("$ErrorActionPreference"):]
controller=controller.replace("'plan.json'","'preflight.json'")
controller=controller.replace("'23F68CD8E25FBF3DE61BB93FFF24E092B7D5D8DFFE3628D94BC6E2C68393E1BF'",repr(h))
controller='''param([string]$ArtifactDir = 'C:\\polaris-project\\artifacts\\M1.7C-NETWORK-N5B')
'''+controller
controller='\n'.join(x for x in controller.splitlines() if not x.startswith('if($StartStep'))
controller=controller.replace('N5A','N5B')
(BASE/'tools/n5b_preflight.ps1').write_text(controller+'\n')
print('Preflight only; 5 shell syntax checks PASS; plan SHA256='+h)
