#!/bin/bash
set -euo pipefail
base=/home/project-user/mix2s-steamos-build
src=$base/src/sdm845-mainline-linux-N6-B4
out=$base/build/kernel-7.1-polaris-N6-B4
test ! -e "$src"
test ! -e "$out"
mkdir "$src" "$out"
rsync -a --exclude=.git "$base/src/sdm845-mainline-linux-N6-B2/" "$src/"
cp "$base/build/kernel-7.1-polaris-N6-B3/.config" "$out/.config"
printf '%s\n' 'B4 is an isolated source snapshot of B2 plus reviewed diagnostic changes; config frozen at accepted B3.' > "$src/N6_SOURCE_PROVENANCE"
