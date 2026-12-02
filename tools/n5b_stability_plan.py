from n5b_phase import write_phase
def s(n,b,p,t=5):return dict(step=n,body=b,required=p,timeout=t)
write_phase('stability',[
s('80',"printf 'N5B_REOPEN_HEALTH\\n'",['(?m)^N5B_REOPEN_HEALTH\r?$'],2),
s('81',"( set -e; test \"$(readlink /proc/1/exe)\" = /usr/lib/systemd/systemd; /usr/bin/timeout 5s /usr/bin/systemctl is-active n5b-minimal.target n5b-tty.service; /usr/bin/timeout 5s /usr/bin/systemctl --no-pager --no-legend list-units --state=running; printf 'N5B_ACTIVE_CONFIRMED\\n' )",['n5b-tty.service','N5B_ACTIVE_CONFIRMED'],8),
s('82',"( set -e; /usr/bin/bash /run/n5b/block-check.sh; ip -brief -4 addr show dev usb0; awk '$2==\"/\" || $2==\"/run\" || $2==\"/sys/fs/cgroup\" {print}' /proc/mounts )",['N5B_BLOCK_DELTA_ZERO','192\\.168\\.7\\.2/24',' / nfs4 ro,',' /sys/fs/cgroup cgroup2 ']),
s('83',"( set -e; ps -p 1,$$ -o pid,ppid,sid,pgid,tpgid,tty,stat,comm; awk '$2==\"/etc/machine-id\" {printf \"MACHINE_ID_MOUNT type=%s options=%s\\n\",$3,$4}' /proc/mounts; printf 'MACHINE_ID_BYTES='; stat -c %s /etc/machine-id )",['systemd','ttyGS0','MACHINE_ID_BYTES=33']),
s('84',"( set -e; f=$(/usr/bin/timeout 5s /usr/bin/systemctl --failed --no-pager --no-legend); test -z \"$f\"; printf 'N5B_FAILED_UNITS_ZERO\\n' )",['N5B_FAILED_UNITS_ZERO'],8),
s('85',"printf 'N5B_STABILITY_PASS\\n'",['(?m)^N5B_STABILITY_PASS\r?$'],2),
])
