import base64,hashlib,json,pathlib,subprocess
r=pathlib.Path('/home/project-user/mix2s-steamos-build/rootfs/archlinuxarm-aarch64')
o=pathlib.Path('/mnt/c/polaris-project/artifacts/M1.7C-NETWORK-N5B')
payload=o/'payload';payload.mkdir(exist_ok=True)
generators=sorted(p.name for p in (r/'usr/lib/systemd/system-generators').iterdir())
envgens=sorted(p.name for p in (r/'usr/lib/systemd/system-environment-generators').iterdir())
requested='''systemd-fsck-root.service systemd-fsck@.service systemd-remount-fs.service systemd-growfs-root.service systemd-growfs@.service systemd-quotacheck-root.service systemd-quotacheck@.service systemd-repart.service systemd-repart.socket systemd-repart@.service systemd-hibernate-resume.service systemd-udevd.service systemd-udevd-control.socket systemd-udevd-kernel.socket systemd-udevd-varlink.socket systemd-udev-trigger.service systemd-udev-settle.service systemd-machine-id-commit.service systemd-tmpfiles-setup.service systemd-tmpfiles-setup-dev.service systemd-tmpfiles-setup-dev-early.service systemd-sysusers.service systemd-networkd.service systemd-networkd.socket systemd-networkd-wait-online.service systemd-networkd-varlink.socket systemd-networkd-varlink-metrics.socket systemd-networkd-resolve-hook.socket systemd-network-generator.service systemd-resolved.service systemd-resolved-varlink.socket systemd-resolved-monitor.socket systemd-timesyncd.service dhcpcd.service dhcpcd@.service systemd-journald.service systemd-journald.socket systemd-journald-dev-log.socket systemd-journald-audit.socket sysinit.target basic.target multi-user.target graphical.target local-fs.target remote-fs.target swap.target sockets.target timers.target paths.target getty.target'''.split()
masks=[];absent=[]
for n in requested:
    p=r/'usr/lib/systemd/system'/n
    (masks if p.exists() or p.is_symlink() else absent).append(n)
(o/'runtime-manifest.json').write_text(json.dumps(dict(generators=generators,environment_generators=envgens,unit_masks=masks,absent_not_masked=absent),indent=2)+'\n')
target='''[Unit]
Description=N5B minimal serial bring-up
DefaultDependencies=no
Requires=n5b-tty.service
After=n5b-tty.service
'''
service='''[Unit]
Description=N5B shell on existing USB ACM
DefaultDependencies=no

[Service]
Type=exec
ExecStart=/usr/bin/bash --noprofile --norc /run/n5b/console.sh
Environment=HOME=/run/n5b SYSTEMD_COLORS=0 SYSTEMD_PAGER=cat TERM=dumb
WorkingDirectory=/run/n5b
StandardInput=tty-fail
StandardOutput=tty
StandardError=tty
TTYPath=/dev/ttyGS0
TTYReset=no
TTYVHangup=no
TTYVTDisallocate=no
Restart=no
TimeoutStartSec=8s
'''
console='''#!/usr/bin/bash
set -eu
printf '\\nN5B_CONSOLE_STARTED\\n'
test "$(readlink /proc/1/exe)" = /usr/lib/systemd/systemd
printf 'N5B_PID1_SYSTEMD\\n'
awk '$2=="/" || $2=="/run" || $2=="/sys/fs/cgroup" {print}' /proc/mounts
awk '$2=="/" && $3=="nfs4" && $4 ~ /^ro,/ {ok=1} END {exit !ok}' /proc/mounts
awk '$2=="/run" && $3=="tmpfs" && $4 ~ /^rw,/ {ok=1} END {exit !ok}' /proc/mounts
awk '$2=="/sys/fs/cgroup" && $3=="cgroup2" {ok=1} END {exit !ok}' /proc/mounts
printf 'CGROUP_CONTROLLERS='
cat /sys/fs/cgroup/cgroup.controllers
ip -brief -4 addr show dev usb0
ip -brief -4 addr show dev usb0 | grep -E '^usb0[[:space:]]+UP[[:space:]]+192\\.168\\.7\\.2/24'
/usr/bin/bash /run/n5b/block-check.sh
printf 'N5B_SHELL_READY\\n'
export PS1='n5b# '
exec /usr/bin/bash --noprofile --norc -i
'''
block='''#!/usr/bin/bash
set -eu
for d in /sys/block/sd*; do
    test -e "$d/stat" || continue
    printf '%s ' "${d##*/}"
    cat "$d/stat"
done > /run/n5b/block.after
awk 'NR==FNR {for(i=2;i<=NF;i++) base[$1,i]=$i; names[$1]=1; count++;next}
{seen++; if(!($1 in names)){bad=1}; for(i=2;i<=NF;i++) if(i!=5 && i!=9 && i!=11 && i!=12 && i!=16 && i!=18 && $i!=base[$1,i]) bad=1;
printf "%s read_ops_delta=%d read_sectors_delta=%d write_ops_delta=%d write_sectors_delta=%d discard_ops_delta=%d\\n",$1,$2-base[$1,2],$4-base[$1,4],$6-base[$1,6],$8-base[$1,8],$13-base[$1,13]}
END {if(seen!=count || count!=6) bad=1; if(bad){print "N5B_BLOCK_DELTA_FAIL";exit 1} print "N5B_BLOCK_DELTA_ZERO"}' /run/n5b/block.before /run/n5b/block.after
'''
files={'n5b-minimal.target':target,'n5b-tty.service':service,'console.sh':console,'block-check.sh':block}
for name,text in files.items():
    (payload/name).write_text(text)
    if name.endswith('.sh'):subprocess.run(['bash','-n'],input=text,text=True,check=True)
setup='''#!/usr/bin/bash
set -eu
test "$(readlink /proc/1/exe)" = /usr/bin/bash
awk '$2=="/run" && $3=="tmpfs" && $4 ~ /^rw,/ {ok=1} END {exit !ok}' /proc/mounts
awk '$2=="/" && $3=="nfs4" && $4 ~ /^ro,/ {ok=1} END {exit !ok}' /proc/mounts
test ! -e /etc/systemd/system/default.target
awk '{for(i=1;i<=NF;i++) if($i ~ /^(rd\\.)?systemd\\./ || $i ~ /^(single|rescue|emergency|[1-5sS])$/) bad=1} END {if(bad) print "CMDLINE_SYSTEMD_OVERRIDE_STOP";exit bad}' /proc/cmdline
for dir in /run/systemd /run/systemd/system /run/systemd/system-generators /run/systemd/system-environment-generators; do
    test ! -L "$dir"
    mkdir -p "$dir"
done
'''
guard=base64.b64encode((o/'cmdline-guard.awk').read_bytes()).decode()
guard_command="awk -v enforce=1 \"$(printf '%s' '"+guard+"' | base64 -d)\" /proc/cmdline"
setup='\n'.join(guard_command if line.startswith("awk '{for(i=1") else line for line in setup.splitlines())+'\n'
for d,names in [('system-generators',generators),('system-environment-generators',envgens),('system',masks)]:
    for name in names:setup+=f'ln -s /dev/null /run/systemd/{d}/{name}\n'
for n in ('n5b-minimal.target','n5b-tty.service'):
    setup+=f'cp /run/n5b/{n} /run/systemd/system/{n}\n'
setup+='ln -s /run/systemd/system/n5b-minimal.target /run/systemd/system/default.target\n'
setup+='''for path in /tmp /var/tmp /var/log; do
    test -d "$path"
    if awk -v p="$path" '$2==p {found=1} END {exit !found}' /proc/mounts; then
        printf 'UNEXPECTED_EXISTING_MOUNT_STOP\\n'; exit 1
    fi
done
mount -t tmpfs -o mode=1777,nosuid,nodev,size=32m tmpfs /tmp
mount -t tmpfs -o mode=1777,nosuid,nodev,size=16m tmpfs /var/tmp
mount -t tmpfs -o mode=0755,nosuid,nodev,size=16m tmpfs /var/log
printf 'N5B_RAM_PREPARED\\n'
'''
(payload/'setup.sh').write_text(setup)
subprocess.run(['bash','-n'],input=setup,text=True,check=True)
print(json.dumps({'generators':len(generators),'env_generators':envgens,'masks':len(masks),'absent':absent,'payloads':list(files)+['setup.sh']}))
