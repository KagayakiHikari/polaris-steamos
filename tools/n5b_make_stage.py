import base64,hashlib,json,pathlib,re,subprocess
b=pathlib.Path('/mnt/c/polaris-project');o=b/'artifacts/M1.7C-NETWORK-N5B';p=o/'payload'
events=[json.loads(s) for s in (o/'run-20260926-025803/capture.jsonl').read_text(encoding='utf-8-sig').splitlines()]
raw=next(e['captured'] for e in events if e.get('event')=='rx' and e.get('step')=='04')
lines=re.findall(r'^sd[a-f] +[0-9 ]+\r?$',raw,re.M)
assert len(lines)==6
(p/'block.before').write_text('\n'.join(s.strip() for s in lines)+'\n')
plan=[]
def add(body,required,timeout=5):
    subprocess.run(['bash','-n'],input=body,text=True,check=True)
    assert len(body)<3000
    plan.append(dict(step=f'{len(plan)+10:02}',body=body,required=required,timeout=timeout))
def health():add("printf 'N5B_STAGE_HEALTH\\n'",['(?m)^N5B_STAGE_HEALTH\r?$'],2)
health()
add("( set -e; test \"$(readlink /proc/1/exe)\" = /usr/bin/bash; awk '$2==\"/run\" && $3==\"tmpfs\" && $4 ~ /^rw,/ {ok=1} END {exit !ok}' /proc/mounts; mkdir -m 0700 /run/n5b; printf 'N5B_STAGE_CREATED\\n' )",['N5B_STAGE_CREATED'])
hashes={}
for f in sorted(p.iterdir()):
    data=f.read_bytes();hashes[f.name]=hashlib.sha256(data).hexdigest()
    enc=base64.b64encode(data).decode()
    for idx,pos in enumerate(range(0,len(enc),1500)):
        chunk=enc[pos:pos+1500]
        redir='>' if idx==0 else '>>'
        add(f"( set -e; umask 077; printf '%s' '{chunk}' {redir} /run/n5b/{f.name}.b64; printf 'CHUNK_STAGED\\n' )",['(?m)^CHUNK_STAGED\r?$'])
        if len(plan)%3==0:health()
    add(f"( set -e; umask 077; base64 -d /run/n5b/{f.name}.b64 > /run/n5b/{f.name}; printf '%s  %s\\n' '{hashes[f.name]}' '/run/n5b/{f.name}' | sha256sum -c - )",[re.escape('/run/n5b/'+f.name)+': OK'])
    health()
(o/'payload-SHA256SUMS').write_text(''.join(f'{h}  {n}\n' for n,h in hashes.items()))
data=json.dumps(plan,indent=2)+'\n';(o/'stage.json').write_text(data)
controller=(b/'tools/n5b_preflight.ps1').read_text()
old=json.loads((o/'preflight.json').read_text())
oldhash=hashlib.sha256((o/'preflight.json').read_bytes()).hexdigest().upper()
newhash=hashlib.sha256(data.encode()).hexdigest().upper()
controller=controller.replace("'preflight.json'","'stage.json'").replace(oldhash,newhash)
(b/'tools/n5b_stage.ps1').write_text(controller)
print(f'Stage plan: {len(plan)} reviewed commands, only /run/n5b writes; {len(hashes)} file hashes; SHA256={newhash}')
