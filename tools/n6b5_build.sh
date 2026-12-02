#!/bin/bash
set -euo pipefail
out='/mnt/c/polaris-project/artifacts/N6-B5-PANEL-PREPARE-ORDER'
make -C /home/project-user/mix2s-steamos-build/src/sdm845-mainline-linux-N6-B4 \
 O=/home/project-user/mix2s-steamos-build/build/kernel-7.1-polaris-N6-B4 \
 ARCH=arm64 LLVM=1 LOCALVERSION=-g85f1df2a4ec7 -j12 Image.gz dtbs > "$out/build.log" 2>&1
echo BUILD_PASS
