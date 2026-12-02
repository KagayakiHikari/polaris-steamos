import hashlib,json,pathlib,subprocess
b=pathlib.Path('/mnt/c/polaris-project');o=b/'artifacts/M1.7C-NETWORK-N5B'
def h(n):return hashlib.sha256((o/'payload'/n).read_bytes()).hexdigest()
def step(n,s,p,t=5):
    subprocess.run(['bash','-n'],input=s,text=True,check=True)
    return dict(step=n,body=s,required=p,timeout=t)
plan=[
step('40',"printf 'N5B_SETUP_HEALTH\\n'",['(?m)^N5B_SETUP_HEALTH\r?$'],2),
step('41',"/usr/bin/bash /run/n5b/block-check.sh",['N5B_BLOCK_DELTA_ZERO']),
step('42',f"( set -e; printf '%s  %s\\n' '{h('setup.sh')}' '/run/n5b/setup.sh' | sha256sum -c -; /usr/bin/bash /run/n5b/setup.sh )",['/run/n5b/setup.sh: OK','N5B_RAM_PREPARED'],8),
step('43',"( set -e; for d in system-generators system-environment-generators system; do n=0; for f in /run/systemd/$d/*; do case $f in */n5b-minimal.target|*/n5b-tty.service|*/default.target) continue;; esac; test \"$(readlink \"$f\")\" = /dev/null; n=$((n+1)); done; printf 'MASK_COUNT %s %s\\n' \"$d\" \"$n\"; done; test \"$(readlink /run/systemd/system/default.target)\" = /run/systemd/system/n5b-minimal.target; sha256sum /run/systemd/system/n5b-minimal.target /run/systemd/system/n5b-tty.service; awk '$2==\"/tmp\" || $2==\"/var/tmp\" || $2==\"/var/log\" {print}' /proc/mounts )",['MASK_COUNT system-generators 16','MASK_COUNT system-environment-generators 1','MASK_COUNT system 50',h('n5b-minimal.target'),h('n5b-tty.service'),'tmpfs /tmp tmpfs rw,','tmpfs /var/tmp tmpfs rw,','tmpfs /var/log tmpfs rw,']),
step('44',"HOME=/run/n5b SYSTEMD_COLORS=0 SYSTEMD_PAGER=cat /usr/bin/timeout 5s /usr/bin/systemd-analyze --man=no --generators=no verify /run/systemd/system/n5b-minimal.target /run/systemd/system/n5b-tty.service",[],8),
step('45',"( set -e; /usr/bin/bash /run/n5b/block-check.sh; ip -brief -4 addr show dev usb0; printf 'N5B_SETUP_VERIFIED\\n' )",['N5B_BLOCK_DELTA_ZERO','192\\.168\\.7\\.2/24','N5B_SETUP_VERIFIED']),
]
data=json.dumps(plan,indent=2)+'\n';(o/'setup-plan.json').write_text(data)
ctrl=(b/'tools/n5b_preflight.ps1').read_text().replace("'preflight.json'","'setup-plan.json'").replace(hashlib.sha256((o/'preflight.json').read_bytes()).hexdigest().upper(),hashlib.sha256(data.encode()).hexdigest().upper())
(b/'tools/n5b_setup.ps1').write_text(ctrl)
print('Setup plan generated; 6 syntax checks PASS')
