#!/bin/bash
set -euo pipefail
out='/mnt/c/polaris-project/artifacts/N6-B3-QMP-COMBO-BUILTIN'
mkdir -p "$out"
make -C /home/project-user/mix2s-steamos-build/src/sdm845-mainline-linux-N6-B2 \
 O=/home/project-user/mix2s-steamos-build/build/kernel-7.1-polaris-N6-B3 \
 ARCH=arm64 LLVM=1 LOCALVERSION=-g85f1df2a4ec7 -j12 Image.gz dtbs > "$out/build.log" 2>&1
printf '%s\n' 'BUILD_PASS'
