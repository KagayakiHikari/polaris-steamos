"""Freeze known-good N5B runtime files and produce fresh-boot deployment plans."""
import base64,hashlib,json,pathlib,shutil,subprocess
B=pathlib.Path('/mnt/c/polaris-project');OLD=B/'artifacts/M1.7C-NETWORK-N5B';O=B/'artifacts/M1.7C-NETWORK-N5C';P=O/'payload'
P.mkdir(parents=True,exist_ok=True)
expected=dict(line.split('  ',1)[::-1] for line in (OLD/'payload-SHA256SUMS').read_text().splitlines())
for n in ['setup.sh','console.sh','block-check.sh','n5b-minimal.target','n5b-tty.service']:
    data=(OLD/'payload'/n).read_bytes();assert hashlib.sha256(data).hexdigest()==expected[n]
    (P/n).write_bytes(data)
assert not (P/'block.before').exists(),'Cross-boot baseline forbidden'
(O/'SHA256SUMS').write_text(''.join(hashlib.sha256(f.read_bytes()).hexdigest()+'  payload/'+f.name+'\n' for f in sorted(P.iterdir())))
template=(B/'tools/n5b_preflight.ps1').read_text()
oldhash=hashlib.sha256((OLD/'preflight.json').read_bytes()).hexdigest().upper()
def phase(name,plan,port='COM16'):
    for s in plan:
        subprocess.run(['bash','-n'],input=s['body'],text=True,check=True)
        assert len(s['body'])<3000
    data=json.dumps(plan,indent=2)+'\n';(O/(name+'.json')).write_text(data)
    c=template.replace('M1.7C-NETWORK-N5B','M1.7C-NETWORK-N5C').replace("'preflight.json'",repr(name+'.json')).replace(oldhash,hashlib.sha256(data.encode()).hexdigest().upper()).replace("'COM16'",repr(port))
    c=c.replace("('run-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))",f"('{name}-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))")
    c=c.replace('$result = $capture.ToString()',r'''$result = [regex]::Replace($capture.ToString(),'(?i)\b((?:androidboot\.)?(?:serialno|imei|meid|cpuid))=[^\s]+','$1=[REDACTED]')''')
    if name=='switchroot':
        wait=r'''    $watch=[Diagnostics.Stopwatch]::StartNew()
    $readyText=[Text.StringBuilder]::new()
    [void]$readyText.Append($result)
    while($watch.Elapsed.TotalSeconds -lt 30) {
        [void]$readyText.Append($port.ReadExisting())
        if($readyText.Length -gt 12288){throw 'ARCH_READY_CAPTURE_LIMIT'}
        if($readyText.ToString() -match 'sh-5\.3#'){break}
        Start-Sleep -Milliseconds 50
    }
    $ready=$readyText.ToString() -match 'sh-5\.3#'
    Record @{event='arch_prompt_wait';time=(Get-Date -Format o);elapsed_ms=$watch.ElapsedMilliseconds;valid=$ready}
    if(-not $ready){throw 'ARCH_PROMPT_TIMEOUT_NO_MORE_TX'}
    Write-Output 'ARCH_PROMPT_OBSERVED_VERIFY_PID1_NEXT'
'''
        c=c.replace("    Record @{event='complete';",wait+"    Record @{event='complete';")
    (O/(name+'.ps1')).write_text(c)
def s(n,body,required,t=5):return dict(step=n,body=body,required=required,timeout=t)
phase('rescue',[s('01',"printf 'N5C_RESCUE_HEALTH\\n'",['N5C_RESCUE_HEALTH'],2),s('02',"( set -e; uname -m; cat /run/m1.7c-state-supervisor.state; test -x /sbin/m1.7c-request-arch-handoff )",['aarch64','D001_READY']),s('03','/sbin/m1.7c-request-d004-rndis-test',['TRANSITION_ACCEPTED'])],port='COM3')
phase('nfs',[s('04',"printf 'N5C_D004_HEALTH\\n'",['N5C_D004_HEALTH'],2),s('05',"( set -e; cat /run/m1.7c-state-supervisor.state; /bin/busybox ip addr show dev usb0; /bin/busybox ping -c 2 -W 1 192.168.7.1 )",['D004_HOLD','192.168.7.2/24','0% packet loss']),s('06',"( set -e; test ! -e /archroot; mkdir /archroot; /bin/busybox mount -t nfs4 -o vers=4.1,proto=tcp,port=2049,ro 192.168.7.1:/ /archroot; /bin/busybox awk '$2==\"/archroot\" {print}' /proc/mounts; test -x /archroot/bin/sh; printf 'N5C_NFS_READY\\n' )",[' /archroot nfs4 ro,','N5C_NFS_READY'],8)])
phase('switchroot',[s('07','/sbin/m1.7c-request-arch-handoff',['HANDOFF_REQUESTED'])])
phase('arch_probe',[s('08',"printf 'N5C_ARCH_HEALTH\\n'",['N5C_ARCH_HEALTH'],2),s('09',"( set -e; test \"$(readlink /proc/1/exe)\" = /usr/bin/bash; readlink /proc/1/exe; ps -p 1 -o pid,sid,tpgid,tty; awk '$2==\"/\" || $2==\"/run\" {print}' /proc/mounts; test ! -e /run/n5b; printf 'N5C_FRESH_RAM\\n' )",['/usr/bin/bash',' / nfs4 ro,','tmpfs /run tmpfs rw,','N5C_FRESH_RAM'])])
plan=[]
def add(body,required,t=5):plan.append(s(f'{len(plan)+10:02}',body,required,t))
add("printf 'N5C_STAGE_HEALTH\\n'",['N5C_STAGE_HEALTH'],2)
add("( set -e; test \"$(readlink /proc/1/exe)\" = /usr/bin/bash; awk '$2==\"/run\" && $3==\"tmpfs\" && $4 ~ /^rw,/ {ok=1} END {exit !ok}' /proc/mounts; mkdir -m 0700 /run/n5b; umask 077; for d in /sys/block/sd*; do test -e \"$d/stat\" || continue; printf '%s ' \"${d##*/}\"; cat \"$d/stat\"; done > /run/n5b/block.before; awk 'NF!=18 || $1 !~ /^sd[a-f]$/ {bad=1} {n++;seen[$1]++} END {for(d in seen) if(seen[d]!=1) bad=1; exit bad || n!=6}' /run/n5b/block.before; cat /run/n5b/block.before; printf 'N5C_FRESH_BASELINE\\n' )",['N5C_FRESH_BASELINE','(?m)^sda +[0-9]+'])
for f in sorted(P.iterdir()):
    encoded=base64.b64encode(f.read_bytes()).decode();h=hashlib.sha256(f.read_bytes()).hexdigest()
    for i,pos in enumerate(range(0,len(encoded),1500)):
        redir='>' if i==0 else '>>'
        add(f"( set -e; umask 077; printf '%s' '{encoded[pos:pos+1500]}' {redir} /run/n5b/{f.name}.b64; printf 'N5C_CHUNK_OK\\n' )",['N5C_CHUNK_OK'])
        if len(plan)%3==0:add("printf 'N5C_STAGE_HEALTH\\n'",['N5C_STAGE_HEALTH'],2)
    add(f"( set -e; umask 077; base64 -d /run/n5b/{f.name}.b64 > /run/n5b/{f.name}; printf '%s  %s\\n' '{h}' '/run/n5b/{f.name}' | sha256sum -c - )",['/run/n5b/'+f.name+': OK'])
phase('stage',plan)
phase('setup',json.loads((OLD/'setup-plan.json').read_text()))
stability=json.loads((OLD/'stability.json').read_text())
for check in stability:
    if check['step'] in ('80','85'):
        check['body']=check['body'].replace("printf '","printf '\\n",1)
phase('stability',stability)
handoff=(B/'tools/n5b_handoff.ps1').read_text().replace('M1.7C-NETWORK-N5B','M1.7C-NETWORK-N5C')
(O/'handoff.ps1').write_text(handoff)
print('N5C package created: five byte-identical runtime files; baseline generated on new boot; phase syntax/hash checks PASS')
