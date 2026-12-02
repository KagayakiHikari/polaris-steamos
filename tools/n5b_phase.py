import hashlib,json,pathlib,subprocess
BASE=pathlib.Path('/mnt/c/polaris-project')
OUT=BASE/'artifacts/M1.7C-NETWORK-N5B'
def write_phase(name,plan):
    for s in plan:
        subprocess.run(['bash','-n'],input=s['body'],text=True,check=True)
        assert len(s['body'])<3000
    data=json.dumps(plan,indent=2)+'\n'
    (OUT/(name+'.json')).write_text(data)
    ctrl=(BASE/'tools/n5b_preflight.ps1').read_text().replace("'preflight.json'",repr(name+'.json')).replace(hashlib.sha256((OUT/'preflight.json').read_bytes()).hexdigest().upper(),hashlib.sha256(data.encode()).hexdigest().upper())
    (BASE/'tools'/('n5b_'+name+'.ps1')).write_text(ctrl)
    print('Phase '+name+' syntax and plan hash PASS')
if __name__=='__main__':
    body=r'''awk '{for(i=1;i<=NF;i++){t=$i;if(t ~ /^(rd\.)?systemd\./){split(t,a,"=");if(a[1] ~ /^[a-z._-]+$/){v=(a[2]=="0" || a[2]=="no" || a[2]=="false")?"DISABLE":((a[2]=="1" || a[2]=="yes" || a[2]=="true")?"ENABLE":"VALUE_WITHHELD");print "OVERRIDE_KEY=" a[1] " CLASS=" v}else print "UNRECOGNIZED_OVERRIDE_KEY"}else if(t ~ /^(single|rescue|emergency|[1-5sS])$/) print "RUNLEVEL=" t}} END{print "OVERRIDE_DIAG_END"}' /proc/cmdline'''
    write_phase('cmdline_diag',[dict(step='46',body=body,timeout=5,required=['OVERRIDE_DIAG_END'])])
