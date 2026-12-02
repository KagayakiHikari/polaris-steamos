echo M1_7B_S3H6_SIGNATURES_BEGIN
read_pair() { set -- $(/bin/busybox cat "$1"); echo "$5 $7"; }
snapshot() { set -- $(read_pair /sys/class/block/sde/stat); echo "sde writes=$1 sectors_written=$2"; set -- $(read_pair /sys/class/block/sde48/stat); echo "sde48 writes=$1 sectors_written=$2"; }
delta_zero() { [ "$1" -eq 0 ] && [ "$2" -eq 0 ] && [ "$3" -eq 0 ] && [ "$4" -eq 0 ]; }
echo PREHASH_COUNTERS_BEFORE_BEGIN
snapshot
echo PREHASH_COUNTERS_BEFORE_END
set -- $(read_pair /sys/class/block/sde/stat); sde_pre0_w=$1; sde_pre0_s=$2
set -- $(read_pair /sys/class/block/sde48/stat); part_pre0_w=$1; part_pre0_s=$2
PRELINE=$(/bin/busybox sha256sum /dev/sde48 2>&1); PRE_RC=$?
echo "SYSTEM_PRE_SHA256_OUTPUT=$PRELINE"
echo "SYSTEM_PRE_SHA256_RC=$PRE_RC"
set -- $(read_pair /sys/class/block/sde/stat); sde_pre1_w=$1; sde_pre1_s=$2
set -- $(read_pair /sys/class/block/sde48/stat); part_pre1_w=$1; part_pre1_s=$2
sde_pre_dw=$((sde_pre1_w-sde_pre0_w)); sde_pre_ds=$((sde_pre1_s-sde_pre0_s))
part_pre_dw=$((part_pre1_w-part_pre0_w)); part_pre_ds=$((part_pre1_s-part_pre0_s))
echo "PREHASH_DELTA sde_writes=$sde_pre_dw sde_sectors_written=$sde_pre_ds sde48_writes=$part_pre_dw sde48_sectors_written=$part_pre_ds"
stage_stop=0
if [ "$PRE_RC" -ne 0 ] || [ "$sde_pre_dw" -ne 0 ] || [ "$sde_pre_ds" -ne 0 ] || [ "$part_pre_dw" -ne 0 ] || [ "$part_pre_ds" -ne 0 ]; then stage_stop=1; echo H6_STAGE_STOP=PREHASH_FAILED_OR_WRITE_ACTIVITY; fi
if [ "$stage_stop" -eq 0 ]; then
  echo BLKID_COUNTERS_BEFORE_BEGIN; snapshot; echo BLKID_COUNTERS_BEFORE_END
  set -- $(read_pair /sys/class/block/sde/stat); sde_b0_w=$1; sde_b0_s=$2
  set -- $(read_pair /sys/class/block/sde48/stat); part_b0_w=$1; part_b0_s=$2
  echo BLKID_BEGIN; /bin/busybox blkid /dev/sde48 2>&1; echo "BLKID_RC=$?"; echo BLKID_END
  set -- $(read_pair /sys/class/block/sde/stat); sde_b1_w=$1; sde_b1_s=$2
  set -- $(read_pair /sys/class/block/sde48/stat); part_b1_w=$1; part_b1_s=$2
  sde_b_dw=$((sde_b1_w-sde_b0_w)); sde_b_ds=$((sde_b1_s-sde_b0_s))
  part_b_dw=$((part_b1_w-part_b0_w)); part_b_ds=$((part_b1_s-part_b0_s))
  echo "BLKID_DELTA sde_writes=$sde_b_dw sde_sectors_written=$sde_b_ds sde48_writes=$part_b_dw sde48_sectors_written=$part_b_ds"
  if [ "$sde_b_dw" -ne 0 ] || [ "$sde_b_ds" -ne 0 ] || [ "$part_b_dw" -ne 0 ] || [ "$part_b_ds" -ne 0 ]; then stage_stop=1; echo H6_STAGE_STOP=WRITE_ACTIVITY_AFTER_BLKID; fi
fi
hex_bytes() { label=$1; off=$2; n=$3; echo "HEX $label offset=$off bytes=$n"; /bin/busybox dd if=/dev/sde48 bs=1 skip="$off" count="$n" 2>/dev/null | /bin/busybox od -An -v -tx1; }
range_hash() { label=$1; block=$2; count=$3; echo "RANGE_SHA256 $label block_size=4096 start_block=$block count_blocks=$count"; /bin/busybox dd if=/dev/sde48 bs=4096 skip="$block" count="$count" 2>/dev/null | /bin/busybox sha256sum; }
if [ "$stage_stop" -eq 0 ]; then
  echo SIGNATURE_COUNTERS_BEFORE_BEGIN; snapshot; echo SIGNATURE_COUNTERS_BEFORE_END
  set -- $(read_pair /sys/class/block/sde/stat); sde_s0_w=$1; sde_s0_s=$2
  set -- $(read_pair /sys/class/block/sde48/stat); part_s0_w=$1; part_s0_s=$2
  echo SIGNATURE_MAP_BEGIN
  hex_bytes offset_0 0 64
  hex_bytes offset_1024_canonical_superblock 1024 4096
  hex_bytes offset_4096 4096 64
  hex_bytes offset_65536 65536 64
  hex_bytes offset_1MiB 1048576 64
  hex_bytes offset_2MiB 2097152 64
  hex_bytes offset_4MiB 4194304 64
  range_hash tail_last_4KiB 786431 1
  hex_bytes tail_4KiB_head 3221221376 64
  hex_bytes tail_4KiB_last64 3221225408 64
  range_hash tail_last_64KiB 786416 16
  hex_bytes tail_64KiB_head 3221159936 64
  hex_bytes tail_64KiB_last64 3221225408 64
  echo SIGNATURE_MAP_END
  set -- $(read_pair /sys/class/block/sde/stat); sde_s1_w=$1; sde_s1_s=$2
  set -- $(read_pair /sys/class/block/sde48/stat); part_s1_w=$1; part_s1_s=$2
  sde_s_dw=$((sde_s1_w-sde_s0_w)); sde_s_ds=$((sde_s1_s-sde_s0_s))
  part_s_dw=$((part_s1_w-part_s0_w)); part_s_ds=$((part_s1_s-part_s0_s))
  echo "SIGNATURE_DELTA sde_writes=$sde_s_dw sde_sectors_written=$sde_s_ds sde48_writes=$part_s_dw sde48_sectors_written=$part_s_ds"
  if [ "$sde_s_dw" -ne 0 ] || [ "$sde_s_ds" -ne 0 ] || [ "$part_s_dw" -ne 0 ] || [ "$part_s_ds" -ne 0 ]; then stage_stop=1; echo H6_STAGE_STOP=WRITE_ACTIVITY_AFTER_SIGNATURES; fi
fi
if [ "$stage_stop" -eq 0 ]; then echo H6_STAGE=PASS; else echo H6_STAGE=STOPPED; fi
echo M1_7B_S3H6_SIGNATURES_COMPLETE
