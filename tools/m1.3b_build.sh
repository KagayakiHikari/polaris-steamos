#!/bin/bash
set -euo pipefail
task_base=/home/project-user/mix2s-steamos-build
project='/mnt/c/polaris-project'
stage=$task_base/initramfs/m1.3b-root
out=$task_base/bootimg/m1.3b
build=$task_base/build/kernel-7.1-polaris
release=7.1.0-rc1-sdm845-g85f1df2a4ec7
cmdline='rdinit=/init loglevel=8 ignore_loglevel printk.time=1 panic=0 console=tty0'
test "$(id -u)" = 0
test ! -e "$stage"
mkdir -p "$out/tools" "$out/logs" "$project/artifacts/m1.3b"
cp -a "$task_base/initramfs/root" "$stage"
install -m 0755 "$project/artifacts/m1.3b/init" "$stage/init"
/bin/sh -n "$stage/init"
for applet in insmod modprobe lsmod ln stty; do
    ln -s /bin/busybox "$stage/bin/$applet"
done
for module in drivers/usb/gadget/libcomposite.ko \
              drivers/usb/gadget/function/u_serial.ko \
              drivers/usb/gadget/function/usb_f_acm.ko; do
    install -D -m 0644 "$build/$module" "$stage/lib/modules/$release/kernel/$module"
done
chown -R 0:0 "$stage"
ramdisk=$task_base/initramfs/output/initramfs-m1.3b-debug.cpio.gz
(
    cd "$stage"
    find . -print0 | LC_ALL=C sort -z | cpio --null -o -H newc --owner=0:0 | gzip -n -9 > "$ramdisk"
)
gzip -t "$ramdisk"
gzip -dc "$ramdisk" | cpio -it > "$out/logs/initramfs.contents.txt"
python3 "$task_base/bootimg/m1.3a/tools/mkbootimg/mkbootimg.py" \
    --kernel "$task_base/bootimg/m1.3a/Image.gz-dtb" \
    --ramdisk "$ramdisk" \
    --header_version 1 --base 0x00000000 --kernel_offset 0x00008000 \
    --ramdisk_offset 0x01000000 --second_offset 0x00000000 \
    --tags_offset 0x00000100 --pagesize 4096 --cmdline "$cmdline" \
    --output "$out/boot-m1.3b-firstboot.img"
python3 "$task_base/bootimg/m1.3a/tools/mkbootimg/unpack_bootimg.py" \
    --boot_img "$out/boot-m1.3b-firstboot.img" --out "$out/extracted" \
    > "$out/logs/unpack.txt"
gzip -t "$out/extracted/ramdisk"
cmp "$out/extracted/kernel" "$task_base/bootimg/m1.3a/Image.gz-dtb"
cmp "$out/extracted/ramdisk" "$ramdisk"
cp "$ramdisk" "$project/artifacts/m1.3b/"
cp "$out/boot-m1.3b-firstboot.img" "$project/artifacts/m1.3b/"
printf '%s\n' 'Native staging, archive creation, boot packaging, AOSP extraction: PASS'
