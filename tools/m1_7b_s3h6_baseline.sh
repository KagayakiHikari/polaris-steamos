echo M1_7B_S3H6_BASELINE_BEGIN
echo TARGET=/dev/sde48
echo GEOMETRY_BEGIN
cat /sys/class/block/sde48/uevent 2>&1
cat /sys/class/block/sde48/size 2>&1
echo GEOMETRY_END
echo PROC_MOUNTS_BEGIN
cat /proc/mounts
echo PROC_MOUNTS_END
echo PROC_SWAPS_BEGIN
cat /proc/swaps
echo PROC_SWAPS_END
echo CMDLINE_BEGIN
cat /proc/cmdline
echo CMDLINE_END
echo HOLDERS_BEGIN
for h in /sys/class/block/sde48/holders/*; do [ -e "$h" ] && echo "$h"; done
echo HOLDERS_END
echo DMESG_BEFORE_BEGIN
/bin/busybox dmesg 2>&1 | /bin/busybox grep -iE 'sde48|verity|device.mapper|I/O error|EXT4|EROFS|F2FS|warning|error' || true
echo DMESG_BEFORE_END
stat_pair() { set -- $(/bin/busybox cat "$1"); echo "$5 $7"; }
echo IDLE_T0_BEGIN
set -- $(stat_pair /sys/class/block/sde/stat); sde_t0_w=$1; sde_t0_s=$2; echo "sde writes=$sde_t0_w sectors_written=$sde_t0_s"
set -- $(stat_pair /sys/class/block/sde48/stat); part_t0_w=$1; part_t0_s=$2; echo "sde48 writes=$part_t0_w sectors_written=$part_t0_s"
echo IDLE_T0_END
/bin/busybox sleep 10
echo IDLE_T1_BEGIN
set -- $(stat_pair /sys/class/block/sde/stat); sde_t1_w=$1; sde_t1_s=$2; echo "sde writes=$sde_t1_w sectors_written=$sde_t1_s"
set -- $(stat_pair /sys/class/block/sde48/stat); part_t1_w=$1; part_t1_s=$2; echo "sde48 writes=$part_t1_w sectors_written=$part_t1_s"
echo IDLE_T1_END
/bin/busybox sleep 10
echo IDLE_T2_BEGIN
set -- $(stat_pair /sys/class/block/sde/stat); sde_t2_w=$1; sde_t2_s=$2; echo "sde writes=$sde_t2_w sectors_written=$sde_t2_s"
set -- $(stat_pair /sys/class/block/sde48/stat); part_t2_w=$1; part_t2_s=$2; echo "sde48 writes=$part_t2_w sectors_written=$part_t2_s"
echo IDLE_T2_END
sde_dw=$((sde_t2_w - sde_t0_w)); sde_ds=$((sde_t2_s - sde_t0_s))
part_dw=$((part_t2_w - part_t0_w)); part_ds=$((part_t2_s - part_t0_s))
holder_found=0
for h in /sys/class/block/sde48/holders/*; do [ -e "$h" ] && holder_found=1; done
echo "IDLE_DELTA sde_writes=$sde_dw sde_sectors_written=$sde_ds sde48_writes=$part_dw sde48_sectors_written=$part_ds"
if [ "$(/bin/busybox cat /sys/class/block/sde48/size 2>/dev/null)" != "6291456" ]; then echo H6_GATE=FAIL_SIZE; elif /bin/busybox awk '$1 ~ /(^|\/)sde48$/ {found=1} END {exit !found}' /proc/mounts; then echo H6_GATE=FAIL_DIRECTLY_MOUNTED; elif [ "$holder_found" -ne 0 ]; then echo H6_GATE=FAIL_ACTIVE_HOLDER; elif [ "$sde_dw" -ne 0 ] || [ "$sde_ds" -ne 0 ] || [ "$part_dw" -ne 0 ] || [ "$part_ds" -ne 0 ]; then echo H6_GATE=FAIL_BACKGROUND_WRITES; else echo H6_GATE=PASS; fi
echo M1_7B_S3H6_BASELINE_COMPLETE
