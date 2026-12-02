#!/bin/sh
set -eu
src=/home/project-user/mix2s-steamos-build/src/sdm845-mainline-linux-N6-B2
out=/home/project-user/mix2s-steamos-build/build/kernel-7.1-polaris-N6-B3
test ! -e "$out"
mkdir "$out"
cp /home/project-user/mix2s-steamos-build/build/kernel-7.1-polaris-N6-B2/.config "$out/.config"
"$src/scripts/config" --file "$out/.config" -e TYPEC -e PHY_QCOM_QMP_COMBO
make -s -C "$src" O="$out" ARCH=arm64 LLVM=1 olddefconfig
diff -u /home/project-user/mix2s-steamos-build/build/kernel-7.1-polaris-N6-B2/.config "$out/.config" || test $? = 1
