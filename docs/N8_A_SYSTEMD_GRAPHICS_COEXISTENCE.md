# N8-A-R2 — Graphics-capable kernel + N5C systemd coexistence

Date: 2026-09-27  
Result: **PASS — GRAPHICS-CAPABLE KERNEL + N5C SYSTEMD BASELINE COEXISTED WITH FREEDRENO OPENGL AND TURNIP VULKAN HARDWARE EXECUTION**

## Scope and authoritative components

This run validated the N5C authoritative Arch rootfs and systemd configuration on the already-proven graphics-capable N7-A/N7-B kernel/initramfs candidate. It did **not** validate graphics support in the old N5C boot package or promote/replace that package.

Exact RAM-boot image:

```text
C:\polaris-project\artifacts\N7-A-FREEDRENO-OFFSCREEN\candidate-r1\boot-n7a-r1-b6-freedreno-nfs-test.img
Size: 14,508,032 bytes
SHA-256: 4498a77cc145e1768b08ced9d350480ad90db5a06d1d58033b37536ab387da8f
```

The old N5C reviewed boot package was **not used**. The authoritative N5C rootfs remained `/home/project-user/mix2s-steamos-build/rootfs/archlinuxarm-aarch64` and was not persistently modified.

## Fresh boot and DRM gates

- Fastboot enumerated exactly one device (`273fa6ad`); `product=polaris`, `unlocked=yes`.
- Exactly one RAM-only `fastboot boot` was issued; send/boot returned OKAY, exit code 0.
- In candidate rescue, kernel `7.1.0-rc1-sdm845-g85f1df2a4ec7` exposed `/sys/class/drm/card0` and `renderD128`; `/dev/dri/card0` and `/dev/dri/renderD128` were character devices. Gate 1 passed.
- After the one D004 transition and N5C NFSv4.1 read-only root handoff, PID 1 was `/usr/lib/systemd/systemd`; `n5b-minimal.target` and `n5b-tty.service` were active, `systemctl is-system-running` reported `running`, and failed-unit count was 0.
- Root remained NFSv4.1/TCP read-only; `/run` was tmpfs read-write; cgroup2 was present; `usb0` was up at `192.168.7.2/24`.
- Gate 3 passed: `card0` and `renderD128` remained present after N5C systemd handoff and before graphics runtime delivery.

## Frozen runtime and temporary delivery

Immediately before delivery, the isolated runtime tree fingerprint was recomputed as:

```text
f34b66c988e27d2811234531270304d4afa2ef97f025db9b911489993a74c74b
```

This exactly matched the frozen fingerprint. The runtime was delivered read-only over NFSv4.1/TCP using the previously proven explicit child-export topology and `addr=192.168.7.1`; the N5C parent export was not changed. Firmware was staged only in `/run` and the three SQE/GMU/ZAP hashes matched the reviewed values.

## Freedreno / OpenGL result

The frozen N7-A offscreen harness ran successfully on the same systemd boot:

| Check | Observed |
| --- | --- |
| EGL | 1.5, Mesa Project |
| GL vendor | `freedreno` |
| GL renderer | `FD630` |
| GL version | OpenGL ES 3.2, Mesa 26.2.3-arch1.1 |
| Vertex/fragment shader compile and link | PASS |
| FBO / draw / GPU completion | Complete / no GL error / `glFinish` returned |
| Pixel readback | Four RGBA samples exactly matched expected red, green, blue, yellow values; tolerance 8 |
| Harness | exit 0, `N7A_OFFSCREEN_RENDER_PASS` |

The harness explicitly selected Freedreno. No software-renderer result was accepted. The finite post-workload GPU fault/hang filter contained no matching fault, hang, reset, or recovery evidence; this is a bounded log observation, not a long-duration stability claim.

## Turnip / Vulkan result

The frozen N7-B compute harness then ran in the same systemd boot:

- Device: `Turnip Adreno (TM) 630`, vendor `0x5143`, device `0x6030002`, API 1.3.354; Mesa 26.2.3-arch1.1.
- Logical device, shader module, compute pipeline, and buffer creation passed.
- Queue submission passed and completion fence was signaled.
- 256/256 output elements matched; mismatch count 0; expected and observed FNV1A32 were `dec3c76f`.
- Harness exit code 0 with `N7B_VULKAN_HARDWARE_COMPUTE_PASS`.

The explicit Freedreno ICD was selected; no software ICD was used. This validates compute, not Vulkan WSI or screen presentation.

## Post-graphics health and cleanup

After both workloads, PID 1 remained systemd, system state remained `running`, both N5C target/services remained active, failed-unit count remained 0, root remained NFSv4.1 read-only, `/run` remained tmpfs, cgroup2 and `usb0` remained present, and both DRM nodes remained available. The bounded non-time block-stat check showed no changes.

Cleanup completed:

- Phone runtime mount `/run/n7b` was unmounted (RC 0) and its mountpoint removed.
- Temporary firmware search path was restored to `/lib/firmware`; RAM-only firmware staging was removed.
- Host temporary child export and read-only bind were removed; rootfs `/mnt` returned to its original empty, unmounted state.
- Runtime fingerprint after cleanup again matched `f34b66c988e27d2811234531270304d4afa2ef97f025db9b911489993a74c74b`.
- Persistent N5C exports file SHA-256 remained `97f9dd7d3705d027e55f8bf4ee925000e3908054b08e481b4538221e8cbce751`.
- Device remained in the live N5C systemd/RNDIS/ACM session at last observation; no reboot was performed.

No flash, erase, format, EDL, UFS access, NFS write, or persistent phone storage write occurred. Package signature verification was not part of this run and remains **NOT VERIFIED**. No claim is made about Wayland, GBM/WSI, Gamescope, Steam/Proton, or long-duration GPU stability.

## Evidence

Run evidence is under:

```text
artifacts/N8-A-SYSTEMD-GRAPHICS/run-r2-20260927-214612/
```

Key captures: `GRAPHICS_CANDIDATE_RESCUE_DRM.txt`, `POST_HANDOFF_DRM_N5C.txt`, `RUNTIME_MOUNT_AND_HASH.txt`, `FREEDRENO_OPENGL.txt`, `TURNIP_VULKAN.txt`, `POST_GRAPHICS_SYSTEMD_STATE.txt`, `PHONE_RUNTIME_CLEANUP.txt`, `PHONE_FIRMWARE_CLEANUP.txt`, `runtime-pre-delivery.json`, and `runtime-after-cleanup.json`. N5C handoff/stability captures are under `artifacts/M1.7C-NETWORK-N5C/handoff-20260927-214814/` and the run's `stability-20260927-215140/` directory.

This N8-A result is a coexistence validation for the stated kernel/initramfs + authoritative N5C rootfs/systemd combination. It does not alter the historical N7 or N5C records or make either boot artifact interchangeable.
