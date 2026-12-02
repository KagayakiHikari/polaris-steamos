# N8-B — DRM/KMS + GBM GPU screen presentation

Status: **N8-B PASS — FREEDRENO GPU-RENDERED XR24 FRAME PRESENTED ON PHYSICAL DISPLAY THROUGH DRM/KMS**  
Last updated: 2026-09-29

## Goal and invariant

Prove the physical presentation chain on the N5C systemd + graphics-capable kernel combination:

```text
Freedreno GPU render → GBM buffer → DRM framebuffer → KMS plane/CRTC → DSI → physical panel
```

An initial 2026-09-28 attempt had an empty NFS runtime mount and did not reach graphics. That attempt is historical and was followed by separate XR30 harness failures and the successful XR24 presentation documented below. The N5C rootfs and frozen N7 runtime remain unchanged.

## Frozen boot/runtime inputs

Graphics-capable candidate (the old N5C boot package is not to be used):

```text
C:\polaris-project\artifacts\N7-A-FREEDRENO-OFFSCREEN\candidate-r1\boot-n7a-r1-b6-freedreno-nfs-test.img
Size: 14,508,032 bytes
SHA-256: 4498a77cc145e1768b08ced9d350480ad90db5a06d1d58033b37536ab387da8f
```

The isolated runtime currently fingerprints to `f34b66c988e27d2811234531270304d4afa2ef97f025db9b911489993a74c74b` (4,461 entries; 4,269 regular files; 192 symlinks; 291,617,098 regular-file bytes). Its Phase-0 manifest is `artifacts/N8-B-DRM-GBM-PRESENTATION/runtime-manifest-phase0.json`.

Static staging inspection found `libgbm.so.1.0.0`, `libdrm.so.2.134.0`, Mesa EGL, GLESv2, `gbm.h`, `xf86drm.h`, `xf86drmMode.h`, EGL headers, and GLES2 headers. The seven direct AArch64 harness dependencies were all found in the frozen runtime or N5C rootfs. No package installation or runtime-tree modification occurred.

## DRM evidence available before N8-B

Historical N6-B5 live evidence records a connected connector and a `1080x2160` mode, and the N8-A-R2 run observed `/sys/class/drm/card0`, `card0-DSI-1`, `/dev/dri/card0`, and `/dev/dri/renderD128` both before and after N5C systemd handoff.

The retained historical records do **not** provide DRM connector/encoder/CRTC/plane object IDs, preferred-mode timing details, plane formats/modifiers, or atomic/universal-plane capability values. These are NOT VERIFIED for the upcoming live session and must come from the new bounded probe. The 1080x2160 historical mode is not evidence that it is currently preferred or even present in the next boot.

## Phase-0 harness

`artifacts/N8-B-DRM-GBM-PRESENTATION/n8b_gbm_kms.c` implements two explicit modes:

- Default probe: enumerate DRM connectors/modes, encoders/CRTCs, planes/formats/modifiers, dumb-buffer and client-cap support; create GBM and GBM-backed EGL/GLES context; report the renderer. It does not modeset.
- `--present <seconds>`: require Freedreno `FD630`, render the four-quadrant + white cross/border pattern, check four GPU readback samples, create a GBM scanout buffer and DRM framebuffer, use atomic modesetting when available (legacy `drmModeSetCrtc` only if atomic is unavailable), keep the pattern visible for a bounded duration, and attempt to restore the saved prior KMS state.

The original XR30-selecting harness was cross-compiled with warnings enabled and inspected as a dynamically linked AArch64 ELF. Its historical artifacts are:

```text
Source SHA-256: 50fd6332381c71c3a283ef005fcd7753ded97c09075721ff3f735fe830dddc39
Binary SHA-256: b635b374465092b4effca871b2f9a5b0b6f374a09cbc8678054e102863e03b10
Runtime manifest SHA-256: 42ddb010ca16c8a84237f98a212d701d70776393a422a6461351fd217f5113c9
```

At the time of this Phase-0 snapshot, the original binary had not run on the device. That time-scoped state was superseded by the later R3/R4 XR30 rejection and the XR24 live result below.

## N8-B live attempt — 2026-09-28

The exact candidate was rechecked (14,508,032 bytes; SHA-256 `4498a77cc145e1768b08ced9d350480ad90db5a06d1d58033b37536ab387da8f`), Fastboot saw exactly one device, and identity was `polaris` / `unlocked=yes`. The runtime fingerprint was directly recomputed before and after temporary delivery and remained `f34b66c988e27d2811234531270304d4afa2ef97f025db9b911489993a74c74b`. The three A630 firmware hashes matched the frozen values.

The runtime was hard-link copied into an isolated temporary delivery tree, with the N8-B harness and firmware added without modifying the source runtime. A read-only bind and explicit `fsid=731` child export were activated under the existing N5C pseudo-root; `/etc/exports.d/mix2s-steamos.exports` remained unchanged (SHA-256 `97f9dd7d3705d027e55f8bf4ee925000e3908054b08e481b4538221e8cbce751`).

Exactly one RAM-only boot returned `Sending OKAY`, `Booting OKAY`, exit 0. D001 rescue returned `RESCUE_ALIVE`, kernel `7.1.0-rc1-sdm845-g85f1df2a4ec7`, and `D001_READY`; exactly one D004 request returned `TRANSITION_ACCEPTED`. The N5C NFSv4.1 read-only root mounted, the Arch PID1 handoff succeeded, and systemd PID1, `n5b-minimal.target`, `n5b-tty.service`, zero failed units, read-only NFS root, tmpfs `/run`, cgroup2, and `usb0=192.168.7.2/24` were confirmed.

The single runtime mount command used NFSv4.1/TCP/RO with `addr=192.168.7.1` and returned a mount record for `192.168.7.1:/mnt` at `/run/n8b-runtime`. The immediate required-file check returned rc 1. A subsequent bounded read-only probe showed `/run/n8b-runtime` was empty and all expected runtime paths were absent, despite the WSL bind source being non-empty and read-only immediately before export. Therefore runtime delivery did not pass; the exact live namespace discrepancy remains unresolved. No harness or GPU command was run.

The bounded client unmount was not sent because COM16 disappeared before the serial helper opened it. A subsequent PnP snapshot found no D001/D004/COM/RNDIS device, and Fastboot was also empty. The phone-side `/run/n8b-runtime` unmount is consequently **NOT VERIFIED**; no reboot or reconnect was attempted. The temporary host child export and bind were removed, the persistent N5C export hash returned unchanged, and the frozen runtime fingerprint still matched. The isolated hard-link delivery copy remains on the host for diagnosis; no export/bind is active.

Detailed evidence is in `artifacts/N8-B-DRM-GBM-PRESENTATION/LIVE_ATTEMPT_20260928.md`. N8-B is blocked pending diagnosis of the live NFS child-export namespace discrepancy and a fresh user-established device session. Do not infer a DRM, GBM, Mesa, or KMS failure from this attempt.

## Safety state — initial NFS-delivery attempt (historical)

```yaml
fastboot boot: 1
flash: 0
erase: 0
format: 0
reboot: 0
EDL: 0
UFS access: 0
temporary NFS child export: created then removed
temporary read-only bind: created then unmounted
NFS root mount: 1
NFS runtime mount: 1 (client unmount NOT VERIFIED)
KMS modeset: 0
phone persistent write: 0
N5C rootfs modification: 0
```

The original N8-B acceptance gate required a fresh live probe, N5C systemd gate, DRM topology/mode/plane evidence, Freedreno GBM/EGL renderer confirmation, successful GPU frame/readback, DRM FB and KMS commit, bounded kernel-log review, safe cleanup/restore, and explicit user visual confirmation. The authoritative XR24 result below proves the rendering, commit, and user-confirmation gates; the KMS restore limitation is documented separately and is not represented as successful restoration.

## Second live attempt — 2026-09-28

The fresh RAM session again passed N5C systemd health and confirmed `card0`, `renderD128`, connected `card0-DSI-1`, and a listed `1080x2160` mode. The single NFSv4.1/TCP/RO runtime mount succeeded as a mount operation but exposed an empty `/run/n8b-runtime`; all required runtime, harness, and firmware paths were absent. The client mount was successfully unmounted, the temporary explicit child export and RO bind were removed, the persistent N5C export hash remained unchanged, and the frozen runtime fingerprint remained `f34b66c988e27d2811234531270304d4afa2ef97f025db9b911489993a74c74b`. No N8-B DRM harness or KMS operation was started. Full evidence: `LIVE_ATTEMPT_20260928_R2.md`（本地归档）.

## Authoritative XR24 live presentation and finalization — 2026-09-29

**N8-B PASS — FREEDRENO GPU-RENDERED XR24 FRAME PRESENTED ON PHYSICAL DISPLAY THROUGH DRM/KMS.** The user explicitly confirmed the result with “显示正常”. This is the authoritative milestone result; earlier NFS delivery and XR30-selection failures remain preserved as historical attempts.

The new AArch64 harness `artifacts/N8-B-DRM-GBM-PRESENTATION/n8b_gbm_kms_xr24-aarch64` was used; size 75,152 bytes, SHA-256 `8bf214803aa18552165ac22ab3e07b09e28b40a5745194488758ca0873e224cb`. The original harness SHA-256 `b635b374465092b4effca871b2f9a5b0b6f374a09cbc8678054e102863e03b10` was not executed in this live run. Runtime delivery used the RNDIS/TCP bundle only: archive SHA-256 `a3032388559545e1e53aec7a24dc779f49ee6946f94a1c9d10cf0796fbe53f2d`; all 34 regular payload checks passed; frozen source runtime fingerprint was `f34b66c988e27d2811234531270304d4afa2ef97f025db9b911489993a74c74b`. SQE, GMU, and Polaris ZAP hashes matched the bundle manifest. No NFS runtime delivery was attempted.

The reused live N5C systemd session remained healthy. Fresh DRM enumeration reported DSI-1 connected at 1080×2160@60, connector 36, encoder 35, CRTC 85, primary plane 37, and atomic modesetting support. The primary plane advertised XR24. EGL selected native visual XR24 (`0x34325258`), GBM used XR24, and the created 1080×2160 BO reported stride 4352, offset 0, modifier 0. Mesa identified `GL_VENDOR=freedreno`, `GL_RENDERER=FD630`, OpenGL ES 3.2 Mesa 26.2.3-arch1.1. Vertex/fragment shader compilation, program link, draw, `glFinish`, and all four exact RGBA readbacks passed. DRM framebuffer fourcc XR24 was created as id 88, and `DRM_MODE_ATOMIC_ALLOW_MODESET` committed successfully.

The user visual confirmation is recorded exactly as supplied: **“显示正常”**. No additional visual attributes are inferred.

### Finalization and cleanup boundary

After visual confirmation, SIGCONT resumed harness PID 1819. Its prebuilt KMS restore attempt failed with `EINVAL` (`KMS_RESTORE=FAIL`, exit code 1), and the log warned `TEST_FRAMEBUFFER_RETAINED=YES; do not remove an FB still possibly scanned out`. No second modeset or manual framebuffer removal was attempted. Whether the KMS framebuffer/resource was released after process exit is **UNKNOWN**; do not claim that display state was restored. The initial presentation and user-confirmed N8-B PASS remain valid.

The complete 468-line combined harness stdout/stderr was captured to `artifacts/N8-B-DRM-GBM-PRESENTATION/live-xr24-20260929-003236.log` (19,081 bytes; SHA-256 `da7aff8c3de080141636d2c316b79631d9873071f91b0939bf703e9ec71c80c7`). The N8-B bundle, extracted runtime, firmware, transferred harness, transfer logs, and live log were removed from phone `/run` after host capture. `firmware_class.path` was restored byte-for-byte to `0a 0a`. No N8-B listener remained. Final checks showed PID1 `/usr/lib/systemd/systemd`, system state `running`, `n5b-minimal.target` and `n5b-tty.service` active, zero failed units, DRM nodes present, DSI-1 connected, and `usb0=192.168.7.2/24`. The N5C exports file SHA-256 remained `97f9dd7d3705d027e55f8bf4ee925000e3908054b08e481b4538221e8cbce751`. No N5C rootfs or persistent phone storage write occurred.

### Proven boundary and remaining technical debt

This milestone proves one GPU-rendered XR24 frame and one successful atomic KMS presentation, plus the user’s visual confirmation. It does not prove Wayland, a compositor, Vulkan WSI, Gamescope, vsync/frame pacing, multi-buffer/pageflip operation, input, audio, power management, suspend/resume, Steam, Proton, or long-duration display stability. Mesa package signatures were not verified. The failed KMS restore remains a cleanup limitation to account for before any later live display experiment.

The next milestone is `N8-C — Wayland/GBM compositor bring-up`; it was **not executed** as part of N8-B.
