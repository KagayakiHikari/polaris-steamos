# N8-C — Wayland / GBM compositor bring-up

Status: **N8-C PASS — Weston FD630/DRM compositor plus a physical Wayland EGL client verified on 2026-09-29.**

Current result: the loader override was removed after a controlled client comparison; the user confirmed the visible triangle and the client ran for 180 seconds at approximately 60 fps. See [N8_C_N9_A_WAYLAND_WSI_HANDOFF_20260929.md](N8_C_N9_A_WAYLAND_WSI_HANDOFF_20260929.md). The sections below preserve the earlier offline-only preparation and are superseded by this live result.

Later mainline stages: N9-A Vulkan WSI and N9-B scoped nested Gamescope/Xwayland-XCB presentation are separately accepted. They do not expand N8-C's input/session-restoration scope or close the N8-B KMS restore `EINVAL`; see the 2026-10-01 mainline merge（本地归档）.

Last updated: 2026-09-29

## Historical scope and boundary — pre-live preparation

The following Phase 0/R1 sections document the preparation attempts before live validation. Their statements that no device boot/client launch occurred are true for those attempts only and are superseded by the accepted live-r2 evidence below. N8-B remains authoritative and complete; its post-exit KMS restore limitation remains documented in the N8-B closeout.

## Phase 0 — offline runtime audit

The N8-B delivery bundle was inspected at `artifacts/N8-B-DRM-GBM-PRESENTATION/rndis-bundle-r1/bundle/`. Its manifest describes a 58-entry bundle with 34 regular files scoped to the N8-B harness, recursively resolved graphics dependencies, EGL/GBM configuration, and A630 firmware. The bundle contains `libwayland-client.so.0.26.0`, EGL, GBM, DRM and Mesa/Freedreno libraries, but no Weston, Cage, tinywl, wlroots, `libwayland-server`, `wayland-info`, or Weston simple client executable.

The frozen N5C Arch ARM64 rootfs package database was inspected read-only. It contains no installed Weston, Cage, wlroots, Wayland, libinput, libxkbcommon, or seatd package records. A root-owned read-only search of the frozen rootfs found no compositor executable or Wayland server/wlroots/libinput/libseat shared libraries. No package was installed, downloaded, or extracted; no package signature or runtime dependency closure has been verified for N8-C.

The initial catalog observation is superseded by the package verification in Runtime Preparation R1 below.

## Historical live gate — offline preparation attempt

The exact Windows Fastboot executable was queried with both `devices -l` and `devices`; both returned empty output and exit code 0. A read-only present-PnP query instead found:

- D004 composite parent `USB\VID_18D1&PID_D004\REDACTED-INSTANCE`, status OK.
- ACM serial interface `USB\VID_18D1&PID_D004&MI_02\REDACTED-INSTANCE`, COM16, status OK.
- RNDIS interface `USB\VID_18D1&PID_D004&MI_00\REDACTED-INSTANCE`, status OK.

Therefore the device was not in a fresh Fastboot session. No attempt was made to reboot it or reuse this live session. No candidate boot was sent.

## N8-C runtime preparation — R1

**N8-C WESTON RUNTIME READY FOR LIVE TEST.** Official Arch Linux ARM Weston 15.0.1-3 AArch64 plus 12 required signed packages were staged and detached-signature verified. Signer fingerprint `68B3537F39A313B3E574D06777193F152BDBE6A6` matched the publisher's official signing page. The Weston package record is [officially listed for AArch64](https://archlinuxarm.org/packages/aarch64/weston); signatures were independently checked and archive hashes compared, rather than treating the catalog as verification.

The extracted package staging tree is `/home/project-user/mix2s-steamos-build/staging/n8c-weston-runtime`; the curated archive is `artifacts/N8-C-WAYLAND-COMPOSITOR/runtime-r1/n8c-weston-runtime-r1.tar.gz` (2,150,957 bytes, SHA-256 `8bea924478bb1b61d8760634827e7d8eff794301326f170b2292f504cf99e7e4`). Curated payload fingerprint: `17f9a4c0775dea58ff63c6aade625243a25e117beb4208fbf809bc331c68252a`.

The payload contains Weston, `libweston`, DRM backend, GL renderer, kiosk shell, seatd, XKB/libinput runtime data, and `weston-simple-egl`. ELF closure is complete against the staged N8-C files plus the frozen N8-B graphics runtime and frozen N5C rootfs. The N8-B checksum manifest passed completely; the package Wayland client is byte-identical to the N8-B copy and omitted from the curated N8-C archive. No second Mesa/GBM/EGL/DRM stack is included. X11/VNC/RDP/headless/PipeWire/Vulkan renderer modules and a Pixman renderer module are absent; the `pixman` library remains only because libweston requires it.

The prepared helper uses a volatile seatd process under `/run`, `WESTON_MODULE_MAP` for the extracted module locations, and explicit DRM + GL renderer + kiosk shell + EGL demo client. The helper passed shell syntax validation but was **not executed**. GL/EGL renderer identity, display output, touch/input, startup, and stability remain unverified until live testing.

Detailed package signatures, hashes, dependency audit, launch design and boundaries are in RUNTIME_PREP_R1.md（本地归档）.

## Historical N8-C disposition before live R2 (superseded)

N8-C is **not PASS** and no milestone wording was changed to COMPLETE. Offline runtime preparation is complete. Live work requires a newly user-established Fastboot state and a fresh, reviewed single RAM-only boot; no device operation was performed during R1.

At that historical checkpoint, Wayland compositor, GBM/EGL initialization under a compositor, Freedreno renderer identity under Wayland, Wayland socket/client protocol, physical client presentation, user visual confirmation, and bounded compositor stability were **NOT RUN / NOT VERIFIED**. They are now covered by the accepted live-r2 section.

## Authoritative live result — N8-C PASS (2026-09-29)

**N8-C PASS — HARDWARE-ACCELERATED WAYLAND COMPOSITOR PRESENTED A WAYLAND CLIENT ON THE PHYSICAL DSI DISPLAY.** This was one bounded validation in one independent RAM boot using the graphics-capable candidate and authoritative N5C systemd root; it is not a second-boot reproduction or a long-term usability claim.

- Weston 15.0.1 used the DRM backend, GL renderer, kiosk shell, and libseat/seatd device control; `/dev/dri/card0` and `/dev/dri/renderD128` were present.
- DSI-1 was active at 1080×2160@60 with XR24/XRGB8888. EGL 1.5 and OpenGL ES 3.2 (Mesa 26.2.3) reported `GL_VENDOR=freedreno`, `GL_RENDERER=FD630`.
- Wayland socket: `/run/n8c-xdg/wayland-n8c`. `weston-simple-egl` presented on the physical display; the user's exact confirmation was “能看到”. The bounded client run was 180 seconds and reported approximately 60 fps.
- Controlled single-variable client comparison showed that removing `MESA_LOADER_DRIVER_OVERRIDE=freedreno` allowed sustained presentation. A loader-name/path mismatch is the supported explanation (`msm_dri.so` exists; `freedreno_dri.so` does not); the SIGSEGV's exact internal crash location remains unproven.
- After the run, systemd remained running, failed units stayed empty, and no persistent phone storage was written.

Evidence: `artifacts/N8-C-WAYLAND-COMPOSITOR/live-r2/launch-fixed.sh`, `weston-probe.log`, `weston-no-client.log`, `client-visible.txt`, `client-visible-start.log`, `acceptance.json`, `user-visual-confirmation.txt`, and `review/MESA_OVERRIDE_REVIEW.md`. The bounded run and checksum evidence are covered by the live-r2 `SHA256SUMS`. Full timeline, exact qualifications, and cleanup are in [the accepted N8-C/N9-A handoff](N8_C_N9_A_WAYLAND_WSI_HANDOFF_20260929.md).

### N8-C remaining limitations

Only one independent RAM boot was used. Input devices, touch/keyboard/controller acceptance, libinput quirks, full desktop/VT restoration, and long-term stability were not validated. The historical N8-B KMS restore `EINVAL` remains open. Do not infer daily usability from the visible client run.

## Safety accounting — this attempt

```yaml
fastboot boot: 0
flash: 0
erase: 0
format: 0
reboot: 0
EDL: 0
UFS access/write: 0
COM access: 0
D004 transition: 0
RNDIS live transfer: 0
NFS runtime child export/mount: 0
KMS operation: 0
N5C rootfs modification: 0
persistent phone storage write: 0
package install: 0
runtime bundle created: YES (offline host artifact only)
```

