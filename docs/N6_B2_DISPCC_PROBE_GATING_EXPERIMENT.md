# N6-B2 — DISPCC Supplier / Probe-Gating Instrumentation

Date: 2026-09-26  
Status: **OFFLINE CANDIDATE PASS; LIVE DIAGNOSTIC BOOT BLOCKED AT FASTBOOT VISIBILITY**

## Purpose and boundary

N6-B2 instruments the ordering and gating between Polaris DISPCC platform-device creation, supplier/device-link checks, DISPCC driver registration/probe, GenPD/GDSC registration, clock-provider publication, and the existing MDSS deferred-probe markers. It reuses the N6-B1 diagnostic markers and does not attempt to repair the display path.

No DTS, clock rate, regulator, probe retry, timeout, panel sequence, or functional driver behavior was intentionally changed. The frozen source tree and frozen build output were not modified. All edits and build products are isolated in the N6-B2 worktree/build directory. No phone partition was written.

## Source and build

- Base commit: `85f1df2a4ec71d7a91dd95a7a49f889d1595ffa8`.
- Isolated source: `/home/project-user/mix2s-steamos-build/src/sdm845-mainline-linux-N6-B2`.
- Isolated build: `/home/project-user/mix2s-steamos-build/build/kernel-7.1-polaris-N6-B2`.
- Changed source files: `drivers/base/core.c`, `drivers/base/dd.c`, `drivers/base/platform.c`, `drivers/clk/qcom/common.c`, `drivers/clk/qcom/dispcc-sdm845.c`, `drivers/gpu/drm/msm/msm_mdss.c`, `drivers/of/platform.c`, and `drivers/pmdomain/core.c`.
- No DTS source changed. `git diff --check`: PASS.
- Frozen config SHA-256: `e0bf575f0f126cc7362db62477ded7ff5d0024a876791db49a2e94a107add678`.
- Diagnostic config SHA-256: `c3a03fae31719427378a3e84ab5ac6ad8f91b11ffd83f1cf1acdcdce618bd72d`; config delta is `CONFIG_CC_CAN_LINK=y` from compiler capability detection and `CONFIG_LOCALVERSION_AUTO` disabled for deterministic release naming.
- Kernel release: `7.1.0-rc1-sdm845-g85f1df2a4ec7`.
- `make ARCH=arm64 LLVM=1 -j4 Image.gz dtbs`: PASS. Modified translation units compiled and linked.
- An unrelated existing warning remains in `panel-lg-sw43408.c`: unused function `sw43408_unprepare`.

## Diagnostic markers

N6-B2 markers identify the DISPCC device-added event, driver-registration begin/result, probe attempt and supplier-gate result, fwnode supplier deferral, managed supplier-link state, probe entry/exit and regmap result, GenPD attach result, GDSC registration result, clock-provider registration result, ICC registration result, and `qcom_cc_really_probe()` result. N6-B1 markers remain for the MDSS GenPD lookup/attach path and the MDSS deferred timeout/probe timeline.

The instrumentation is intended to distinguish:

1. DISPCC driver registration occurring late;
2. DISPCC device creation occurring after registration;
3. supplier/device-link gating or `-EPROBE_DEFER` preventing probe;
4. DISPCC probe/provider publication succeeding before MDSS attaches.

Logs can establish event ordering and returned error values; they do not by themselves prove physical clock output or panel operation.

## Candidate and offline review

Artifact directory: `artifacts/N6-B2-DISPCC-PROBE-GATING-DIAG/`.

- `kernel-Image.gz`: 11,990,911 bytes; SHA-256 `323a04bb200ac87c5e17c28f1c8ffd51c924ca50e411b49e20595f3c2b3e861b`.
- `sdm845-xiaomi-polaris.dtb`: 108,513 bytes; SHA-256 `e10e4eeb2c54663c28421c9b7fccbf8a8e74650ace113d0ab67d415134e6a2d0` (matches the previously recorded Polaris DTB).
- `Image.gz-dtb`: 12,099,424 bytes; SHA-256 `6a4fc92400e46287749e47f01ad980eb62a58ec5711e2898718b50d0c3ed038c`.
- Proven M1.3B rescue ramdisk: 1,810,674 bytes; SHA-256 `7cf368584d08d09b93cb89aeac4e9f7304839aaf1edb6da9de1f17cde9801443`.
- Candidate `boot-n6b2-dispcc-probe-gating.img`: 13,918,208 bytes; SHA-256 `70eac9aa05b623943abfac2caff14c7e8ba0c1eb328bb4acf9c68e5cc58caad0`.
- Header review: Android magic valid; header v1; page size 4096; base 0; kernel offset `0x8000`; ramdisk offset `0x01000000`; second offset 0; tags offset `0x100`; cmdline matches the proven M1.3B route.
- Extracted kernel payload and ramdisk compare byte-for-byte with the reviewed inputs. The appended DTB tail hash matches the frozen Polaris DTB. Kernel and rescue gzip integrity checks pass.
- Image size is below the previously demonstrated 16 MiB RAM-boot ceiling.
- Frozen N4B image remains 14,483,456 bytes with SHA-256 `ff974672ba8b5e66a7fa292ce8e1e38f2407e29c452bc2a0d2df9c6e33543853`.

## Live gate and safety

The exact Windows Fastboot CLI was checked once after offline review. It returned exit code 0 with zero devices. Because no device was listed, product/unlocked queries and all device-side actions were skipped.

```text
fastboot boot: 0
flash / erase / format: 0
reboot / EDL: 0
device / COM access: 0
UFS access: 0
persistent device writes: 0
```

No live N6-B2 marker or display result has been captured. The candidate is **not** evidence of a successful live diagnostic. The isolated worktree and candidate remain available for the one authorized RAM-only test after the phone is manually placed in Fastboot and the host lists exactly one device.

## Current interpretation

N6-B2 offline candidate review: **PASS**.  
Fastboot gate: **BLOCKED — zero devices visible**.  
Display diagnosis: **NOT YET OBSERVED**.  
No functional fix was attempted; N6-B3 has not started.
