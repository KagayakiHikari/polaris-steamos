import hashlib,json,pathlib,stat
r=pathlib.Path('/home/project-user/mix2s-steamos-build/rootfs/archlinuxarm-aarch64')
o=pathlib.Path('/mnt/c/polaris-project/artifacts/M1.7C-NETWORK-N5B')
dirs=['usr/lib/systemd/system-generators','usr/lib/systemd/system-environment-generators','etc/systemd/system-generators','etc/systemd/system-environment-generators','etc/systemd/system','etc/systemd/system.conf.d','usr/lib/systemd/system.conf.d']
result={}
for d in dirs:
    p=r/d
    result[d]=[{'name':f.name,'link':str(f.readlink()) if f.is_symlink() else None,'mode':oct(f.lstat().st_mode & 0o777)} for f in sorted(p.iterdir())] if p.exists() else []
for d in ['etc/systemd/system.conf','etc/fstab','etc/machine-id']:
    p=r/d
    result[d]={'size':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
    if d!='etc/machine-id': result[d]['active_lines']=[s for s in p.read_text().splitlines() if s.strip() and not s.lstrip().startswith(('#',';'))]
for d in ['usr/lib/systemd/system/system.slice','usr/lib/systemd/system/-.slice','usr/lib/systemd/system/init.scope']:
    p=r/d
    if p.exists():result[d]=p.read_text()
(o/'host-inventory.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
