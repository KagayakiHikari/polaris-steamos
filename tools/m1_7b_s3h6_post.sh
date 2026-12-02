echo M1_7B_S3H6_POST_BEGIN
read_pair() { set -- $(/bin/busybox cat "$1"); echo "$5 $7"; }
set -- $(read_pair /sys/class/block/sde/stat); sde_post0_w=$1; sde_post0_s=$2
set -- $(read_pair /sys/class/block/sde48/stat); part_post0_w=$1; part_post0_s=$2
echo "POSTHASH_COUNTERS_BEFORE sde_writes=$sde_post0_w sde_sectors_written=$sde_post0_s sde48_writes=$part_post0_w sde48_sectors_written=$part_post0_s"
POSTLINE=$(/bin/busybox sha256sum /dev/sde48 2>&1); POST_RC=$?
echo "SYSTEM_POST_SHA256_OUTPUT=$POSTLINE"
echo "SYSTEM_POST_SHA256_RC=$POST_RC"
set -- $(read_pair /sys/class/block/sde/stat); sde_post1_w=$1; sde_post1_s=$2
set -- $(read_pair /sys/class/block/sde48/stat); part_post1_w=$1; part_post1_s=$2
sde_post_dw=$((sde_post1_w-sde_post0_w)); sde_post_ds=$((sde_post1_s-sde_post0_s))
part_post_dw=$((part_post1_w-part_post0_w)); part_post_ds=$((part_post1_s-part_post0_s))
echo "POSTHASH_DELTA sde_writes=$sde_post_dw sde_sectors_written=$sde_post_ds sde48_writes=$part_post_dw sde48_sectors_written=$part_post_ds"
echo "FINAL_COUNTERS sde_writes=$sde_post1_w sde_sectors_written=$sde_post1_s sde48_writes=$part_post1_w sde48_sectors_written=$part_post1_s"
echo PROC_MOUNTS_POST_BEGIN
/bin/busybox cat /proc/mounts
echo PROC_MOUNTS_POST_END
echo DMESG_AFTER_BEGIN
/bin/busybox dmesg 2>&1 | /bin/busybox grep -iE 'sde48|verity|device.mapper|I/O error|EXT4|EROFS|F2FS|warning|error' || true
echo DMESG_AFTER_END
echo M1_7B_S3H6_POST_COMPLETE
