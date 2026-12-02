# N6-A — Display / DRM / Panel / GPU / Firmware Read-only Inventory

Date: 2026-09-26 (Asia/Shanghai)  
Scope: live N5C state and host-side frozen-source/rootfs inspection only. No repair or graphics initialization was attempted.

## Result

**N6-A COMPLETE — DISPLAY/GPU READ-ONLY INVENTORY; FIRST BLOCKER IDENTIFIED**

The first concrete display-path blocker is the live `msm-mdss` probe failure: deferred-probe timeout followed by `-110` (`ETIMEDOUT`) on `ae00000.display-subsystem`. No DRM card, render node, connector, DSI device, or bound panel is exposed. The exact dependency or internal wait responsible for the timeout is **not identified** by available evidence.

Adreno is not simply “unprobed”: runtime sysfs shows `5000000.gpu` bound to the `adreno` platform driver and attached to an IOMMU group. However, no DRM device/render node or GPU initialization success is demonstrated; the GMU node has no bound driver. Its DT-declared A630 ZAP firmware file is absent, but no kernel log proves that the firmware request was issued or failed.

## Live N5C health gate

The live baseline was checked before the N6 queries:

- D004 composite was present; ACM was `COM16` (`USB\VID_18D1&PID_D004&MI_02...`), and the RNDIS adapter was Up at `192.168.7.1/24`.
- Bounded serial command/response on COM16 returned the unique N6 marker. PID1 resolved to `/usr/lib/systemd/systemd`; `n5b-minimal.target` and `n5b-tty.service` were `active`; failed units were zero.
- `/` was `nfs4`, `ro`, `vers=4.1`; `/run` was `tmpfs`, `rw`; `usb0` was `UP,LOWER_UP` at `192.168.7.2/24`.
- Two bounded pings from Windows to `192.168.7.2` succeeded. TCP/2049 connected at both `192.168.7.1` and current WSL IPv4 `192.0.2.1`; WSL reported `nfs-kernel-server=active`.
- No boot, transition, NFS mount, systemd operation, or host network change was performed for this inventory.

## Kernel identity and configuration

| Item | Observed |
|---|---|
| `uname -a` | `Linux alarm 7.1.0-rc1-sdm845-g85f1df2a4ec7 #1 SMP PREEMPT Thu Sep 17 19:53:15 CST 2026 aarch64 GNU/Linux` |
| Release / architecture | `7.1.0-rc1-sdm845-g85f1df2a4ec7` / `aarch64` |
| Frozen source tree | `/home/project-user/mix2s-steamos-build/src/sdm845-mainline-linux` |
| Source commit / describe | `85f1df2a4ec71d7a91dd95a7a49f889d1595ffa8` / `sdm845-7.1-rc1-r0`; `git status --short` empty |
| Frozen kernel image hash | `Image.gz-dtb`: `48d6c199785bab24ce548e7c9337b5196aba42a1f325c353ea42559d9d65b408` |
| Frozen config hash | `.config`: `e0bf575f0f126cc7362db62477ded7ff5d0024a876791db49a2e94a107add678` |
| Runtime config | `/proc/config.gz` readable; `CONFIG_DRM=y`, `CONFIG_DRM_MSM=y`, `CONFIG_DRM_PANEL=y`, `CONFIG_INTERCONNECT=y`, `CONFIG_FW_LOADER=y` |

The running release suffix matches the frozen tree's short commit (`g85f1df2a4ec7`). This correlates the runtime kernel to the recorded frozen source/config baseline; it is not a fresh kernel rebuild.

## DRM and connector state

- `/sys/class/drm` contains only `version`; `/dev/dri` is absent.
- No `card*`, `renderD*`, or connector entry exists. Thus `card0`, `renderD128`/other render nodes, and connector status/modes are **NOT PRESENT / NOT OBSERVABLE**.
- `CONFIG_DRM_MSM=y` is built-in in the runtime config, but a working MSM DRM device is **not** registered. The MDSS platform device has no `driver` symlink.
- No modeset or display initialization tool was run.

## Panel / display path

- Runtime DT contains `qcom,sdm845-mdss` at `/soc@0/display-subsystem@ae00000`, status `okay`.
- DSI0 (`dsi@ae94000`) is `okay`; DSI1 (`dsi@ae96000`) is `disabled`.
- DSI0 has a panel child compatible `jdi,fhd-nt35596s`; that node has no explicit `status` property (it is not marked disabled).
- Despite the DT descriptions, `/sys/bus/mipi-dsi/devices` is empty; no DSI host device or bound panel driver is exposed. No DRM connector is registered.
- A backlight class entry exists (`type=raw`, brightness/actual 2048 of 4095, `bl_power=0`). These are read-only values, not proof that the physical panel is displaying an image. `/sys/class/graphics` exposed only virtual `fbcon`.
- Kernel log: `msm-mdss ae00000.display-subsystem: deferred probe timeout, ignoring dependency` at `10.725772`, then `probe with driver msm-mdss failed with error -110` at `10.725835`.

## GPU / Adreno state

- Runtime DT GPU node is `qcom,adreno-630.2`, status `okay`.
- `/sys/bus/platform/devices/5000000.gpu` exists and its driver symlink resolves to `/sys/bus/platform/drivers/adreno`; uevent reports `DRIVER=adreno`. This confirms platform-driver binding, not end-to-end DRM/render usability.
- GPU has an IOMMU link/group 11; the `5040000.iommu` device is bound to `arm-smmu` and dmesg records GPU group assignment.
- GMU device `506a000.gmu` exists in the platform bus but has no driver symlink. Its `waiting_for_supplier` read was `0`; this does not prove successful GMU initialization.
- No GPU DRM card/render node or explicit GPU-init success message was observed. Runtime PM reports `unsupported` for the GPU platform device.
- Therefore: Adreno platform binding **PASS**; complete GPU/DRM initialization **NOT PROVEN**; usable render node **NO**.

## Firmware

| Evidence | Result |
|---|---|
| Runtime DT `gpu/zap-shader/firmware-name` | `qcom/sdm845/Xiaomi/polaris/a630_zap.mbn` |
| Exact file in live `/lib/firmware` and `/usr/lib/firmware` | Absent, including `.xz` and `.zst` variants checked |
| Filtered QCOM/Adreno/A630/GPU/ZAP firmware files in rootfs | None found in the bounded inventory |
| Kernel log explicit request/failure for this firmware | Not observed; **firmware request itself NOT PROVEN** |

Do not report the absent DT-named file as the proven cause of the MDSS timeout or as a confirmed failed runtime firmware request.

## Runtime DT versus frozen source

Source files inspected from the clean frozen tree: `arch/arm64/boot/dts/qcom/sdm845-xiaomi-polaris.dts` and `sdm845.dtsi`.

- Polaris DTS enables `&gpu`, sets `gpu_zap_shader` firmware name to the exact A630 path above, enables `&mdss`, `&mdss_dsi0`, and the DSI0 PHY, and describes the JDI `jdi,fhd-nt35596s` panel plus endpoint links.
- The source disables DSI1; runtime DT agrees. Runtime DT reports the same GPU compatible, enabled MDSS/DSI0, and JDI panel compatible.
- No obvious device-specific `status = "disabled"` blocker exists for the intended GPU/primary DSI0/panel nodes. The disabled secondary DSI1 is not the selected panel path.
- Runtime MDSS supplier links inspected in sysfs reported `status=available`, and `waiting_for_supplier` read `0` after the failure. The deferred-probe debugfs file was not exposed. Consequently the exact supplier/internal condition behind `-110` remains **UNKNOWN**; do not infer one from the timeout text alone.

## Kernel-log classification

**Success evidence**

- ARM SMMU instances probed; GPU was assigned to IOMMU group 11.
- Adreno platform driver is bound to the GPU device.
- Runtime DT contains the intended enabled GPU and primary DSI/panel description.

**Warning / unresolved evidence**

- Kernel logged fixed dependency cycles among DPU/DSI/panel/PHY/clock nodes; these messages alone do not prove failure.
- `sync_state() pending` messages mention MDSS and GMU consumers after the display failure; causal ordering beyond the recorded logs is not proven.
- PMIC `lab`/`ibb` device-link warnings appeared; no direct causal link to the MDSS `-110` was established.

**Hard blocker**

- MDSS display-subsystem probe timed out with `-110`; no DRM card or connector followed.

No explicit `request_firmware` failure, panel-driver probe failure, GPU-init failure, or IOMMU attach failure was present in the bounded filtered log capture. The deferred-probe debugfs interface was unavailable; no streaming log interface was used.

## Arch userspace graphics inventory

Rootfs inspected read-only: `/home/project-user/mix2s-steamos-build/rootfs/archlinuxarm-aarch64`.

- `/usr/bin/bash` is an AArch64 ELF, confirming the inspected rootfs architecture.
- Pacman local package DB had no `libdrm`, `mesa`, `vulkan-icd-loader`, or `wayland` package entry.
- Checked `libdrm`, EGL, GLES, Vulkan loader, GBM, Wayland client, Freedreno DRI, Turnip/Freedreno Vulkan ICD files were absent under the expected Arch `/usr/lib` and Vulkan ICD locations.
- `vulkaninfo`, `glxinfo`, `eglinfo`, and `modetest` were absent.
- This is a userspace graphics-stack gap, distinct from the earlier kernel MDSS/DRM registration failure. No graphics tool was executed.

## First blocker and limits

**First concrete blocker:** `msm-mdss` fails to probe (`-110` after deferred-probe timeout), leaving no DRM card/connector and preventing panel registration. The precise dependency or internal wait is not identified.

The GPU has a bound Adreno platform driver but lacks demonstrated DRM/render exposure; GMU binding/initialization is unconfirmed, and the DT-named ZAP file is absent without an observed request failure. Userspace graphics packages are also absent, but that is downstream of the kernel display/DRM blocker.

### Observed / inferred / not proven

- **Observed:** live N5C baseline passed; no DRM card/node/connector; MDSS `-110`; Adreno driver symlink; GMU without driver symlink; named A630 ZAP file absent; rootfs graphics libs/tools absent.
- **Inferred:** MDSS probe failure is the earliest confirmed barrier to panel/connector exposure; adding userspace Mesa alone cannot create the missing kernel DRM device.
- **Not proven:** exact `-110` cause; whether the kernel actually requested `a630_zap.mbn`; GPU command submission/render; physical panel emission; OpenGL/Vulkan operation.

## Safety accounting

| Operation | Count/result |
|---|---:|
| Fastboot boot / flash / erase / format / reboot / EDL | 0 |
| Device persistent writes / NFS root writes | 0 / 0 |
| NFS mounts/unmounts | 0 / 0 |
| Modules loaded/unloaded | 0 / 0 |
| Sysfs/debugfs/configfs writes or driver bind/unbind | 0 |
| Services/targets started or changed | 0 |
| Display manager / Xorg / Wayland / Gamescope | 0 |
| Firmware/package install or configuration changes | 0 |

## Next experiment

One recommended follow-up only: **N6-A2 — host-only frozen-source/probe-dependency audit for the MDSS `-110` and unbound GMU**, using the exact source commit/config and existing bounded logs/sysfs evidence. No N6-B graphics launch is recommended yet. `Executed: NO`.
