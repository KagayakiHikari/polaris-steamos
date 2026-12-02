#!/bin/bash
set -euo pipefail
base=/home/project-user/mix2s-steamos-build
project='/mnt/c/polaris-project'
src=$base/src/sdm845-mainline-linux-N6-B2
build=$base/build/kernel-7.1-polaris-N6-B3
old=$project/artifacts/N6-B2-DISPCC-PROBE-GATING-DIAG
out=$project/artifacts/N6-B3-QMP-COMBO-BUILTIN
mkdir -p "$out"
test "$(cat "$build/include/config/kernel.release")" = '7.1.0-rc1-sdm845-g85f1df2a4ec7'
git -C "$src" diff --check
git -C "$src" diff > "$out/source-diff.patch"
cp "$build/.config" "$out/kernel.config"
diff -u "$base/build/kernel-7.1-polaris-N6-B2/.config" "$build/.config" > "$out/config-diff.patch" || test $? = 1
cp "$build/arch/arm64/boot/Image.gz" "$out/kernel-Image.gz"
cp "$build/arch/arm64/boot/dts/qcom/sdm845-xiaomi-polaris.dtb" "$out/sdm845-xiaomi-polaris.dtb"
cmp "$out/sdm845-xiaomi-polaris.dtb" "$old/sdm845-xiaomi-polaris.dtb"
cp "$old/rescue-initramfs-m1.3b.cpio.gz" "$out/rescue-initramfs-m1.3b.cpio.gz"
cat "$out/kernel-Image.gz" "$out/sdm845-xiaomi-polaris.dtb" > "$out/Image.gz-dtb"
python3 "$base/bootimg/m1.3a/tools/mkbootimg/mkbootimg.py" \
 --kernel "$out/Image.gz-dtb" --ramdisk "$out/rescue-initramfs-m1.3b.cpio.gz" \
 --header_version 1 --base 0 --kernel_offset 0x8000 --ramdisk_offset 0x01000000 \
 --second_offset 0 --tags_offset 0x100 --pagesize 4096 \
 --cmdline 'rdinit=/init loglevel=8 ignore_loglevel printk.time=1 panic=0 console=tty0' \
 --output "$out/boot-n6b3-qmp-combo-builtin.img"
python3 "$base/bootimg/m1.3a/tools/mkbootimg/unpack_bootimg.py" \
 --boot_img "$out/boot-n6b3-qmp-combo-builtin.img" --out "$out/unpack-review" > "$out/unpack-review.txt"
cmp "$out/unpack-review/kernel" "$out/Image.gz-dtb"
cmp "$out/unpack-review/ramdisk" "$old/rescue-initramfs-m1.3b.cpio.gz"
gzip -t "$out/kernel-Image.gz" "$out/rescue-initramfs-m1.3b.cpio.gz"
test "$(stat -c %s "$out/boot-n6b3-qmp-combo-builtin.img")" -lt 16777216
cd "$out"
sha256sum kernel-Image.gz sdm845-xiaomi-polaris.dtb Image.gz-dtb rescue-initramfs-m1.3b.cpio.gz boot-n6b3-qmp-combo-builtin.img kernel.config source-diff.patch > SHA256SUMS
printf '%s\n' 'PASS: release, diff whitespace, unchanged DTB/rescue, extracted payload comparisons, gzip integrity, size <16MiB. Review config diff and header before RAM boot.' > artifact-review.txt
cat SHA256SUMS
