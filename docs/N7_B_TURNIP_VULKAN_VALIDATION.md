# N7-B — Turnip / Vulkan hardware validation

## Current result — 2026-09-27

**R1 and R2 independently passed the Turnip/A630 hardware compute workload in separate fresh RAM boots.** Both runs used the frozen candidate/runtime/harness and verified all 256 GPU outputs. R2's compute reproduction is PASS; its overall task remains PARTIAL because the phone-side runtime unmount returned no completion marker and phone cleanup could not be verified after D001/D004/COM disappeared. Host child export, bind, and temporary firmware staging were subsequently removed; the runtime fingerprint and N5C export hash were verified restored. See [N7_B_ADDR_TURNIP_HANDOFF_20260927.md](N7_B_ADDR_TURNIP_HANDOFF_20260927.md), `artifacts/N7-B-ADDR-R1/acceptance.json`, and `artifacts/N7-B-R2-LIVE-20260927-185500/r2-summary.md`.

## Historical attempt — superseded blocker

**Historical attempt: BLOCKED — an NFSv4.1 read-only mount was later confirmed at `/mnt`, but it exposed an empty directory rather than the staged Turnip runtime; the Vulkan workload was not started.** This was neither a Turnip failure nor a software-ICD result. This attempt itself did not pass; the later N7-B-R1 status is recorded above.

The device was already running the existing Arch ARM PID1 session over D004/COM16, so no new Fastboot boot was attempted. A bounded read-only serial probe observed kernel `7.1.0-rc1-sdm845-g85f1df2a4ec7`, PID1 `/bin/sh -i` with `/usr/bin/bash`, `usb0=192.168.7.2/24`, and `/dev/dri/renderD128`. Fastboot CLI listed zero devices.

One phone-side NFSv4.1 RO mount command was sent to provide the isolated runtime. Its original return code and completion marker were not captured. During follow-up recovery, COM16 was present and a unique `echo` nonce returned with a shell prompt. A read-only `/proc/mounts` and `/proc/self/mountinfo` audit confirmed `192.168.7.1:/mnt` mounted on `/mnt` as NFSv4.1/TCP/RO. The `/mnt` listing was empty; expected Turnip library, ICD JSON, compute harness, and SPIR-V paths were all absent. NFSD calls had increased from 7,670 to 7,894; that counter alone was not used as mount proof. A bounded client unmount was attempted after confirming the directory was empty, but no completion marker or post-unmount mount-table evidence was captured. The Vulkan executable was not launched.

## Offline runtime and test preparation

- Reused the N7-A `mesa 1:26.2.3-1` ARM64 runtime and its dependency manifest without modifying the source runtime or authoritative N5C rootfs.
- Staged the official Arch Linux ARM packages `vulkan-freedreno 1:26.2.3-1`, `vulkan-icd-loader 1.4.357.0-1`, `vulkan-headers 1:1.4.357.0-1`, `libdisplay-info 0.3.0-1`, and `xcb-util-keysyms 0.4.1-5`.
- All five package SHA-256 values match the saved Arch repository database. All five detached signatures verify as `Good signature` using the existing Arch Linux ARM build key, fingerprint `68B3537F39A313B3E574D06777193F152BDBE6A6`; exact outputs are in `artifacts/N7-B-TURNIP-VULKAN/logs/package-signature-verification.txt`.
- Turnip ICD JSON is `usr/share/vulkan/icd.d/freedreno_icd.json`, with `library_path=libvulkan_freedreno.so` and ICD API version `1.4.354`. The isolated N7-B overlay contains no software ICD.
- Turnip and loader ELF dependencies resolved across the N7-B overlay, frozen N7-A Mesa runtime, and read-only N5C target root; see `artifacts/N7-B-TURNIP-VULKAN/logs/elf-closure.json`.
- A deterministic Vulkan compute test was authored. It requires the explicit Freedreno ICD, Qualcomm vendor ID `0x5143`, a device name containing `630`, and Vulkan driver properties identifying Turnip. A 256-word storage buffer is transformed by a compute shader (`out[i] = in[i] * 3 + 7`); the harness checks device identity, creates a compute pipeline, submits dispatch work, waits on a fence, invalidates noncoherent memory if needed, and compares every readback element plus fixed samples.
- The harness cross-compiled as AArch64 with `-Wall -Wextra -Werror`. The shader was compiled for Vulkan 1.1 and validated as SPIR-V 1.3. These are offline checks only; they do not prove GPU execution.
- Runtime tree fingerprint: `f34b66c988e27d2811234531270304d4afa2ef97f025db9b911489993a74c74b`; 4,461 entries, 4,269 files, 192 symlinks, 291,617,098 regular-file bytes.
- Mesa/Turnip package signatures are verified. Ubuntu host shader tools were downloaded and locally extracted only; neither was installed into WSL or the phone.

## Frozen N7-A inputs rechecked

- B6/N7 candidate: 14,508,032 bytes, SHA-256 `4498a77cc145e1768b08ced9d350480ad90db5a06d1d58033b37536ab387da8f`.
- N7-A harness SHA-256 `5fc2da462588bda17453316731390f574bdc96243102031d886a47827e1cc227`.
- N7-A runtime manifest SHA-256 `fbfa29c35a006823fcde076a2eb9ccebbc1c75658063b06ae58a0c10ad377cb5`; dependency manifest SHA-256 `4af49f8466a1e7b3933669cee183fa80b47502f1a4b520fce7bb08bcfab522c7`.
- A630 firmware hashes remained the accepted N7-A values: SQE `1c21b527d9183487cc550dabbb3f43e555df5a977a461934fc61f0635a9aa90c`; GMU `da8d9b1b1f5c1a0b311f32567093b4828f3c80031dd8435f91ac13c664e173a6`; Polaris ZAP `c0a830808c7ae886e5a5b6dec48afb9c9805d0579d9cac498ebc36b8b06bedde`.

## Temporary host state and safety boundary

A read-only bind mount temporarily overlaid the previously empty host-side N5C `mnt` mountpoint with the isolated N7-B runtime. An in-memory NFS export with `fsid=731` temporarily permitted only client `192.0.2.3`. The client mount was confirmed as NFSv4.1/TCP/RO but exposed an empty directory. A later bounded client `umount /mnt` returned RC=0 and the completion marker was captured; `/proc/mounts` showed no remaining `/mnt` entry. The exact temporary export was removed, persistent exports were reloaded, and the exact bind mount was detached. The persistent `/etc/exports.d/mix2s-steamos.exports` file remains at baseline SHA-256 `97f9dd7d3705d027e55f8bf4ee925000e3908054b08e481b4538221e8cbce751`. The underlying N5C `mnt` directory was empty before the temporary bind, and no N5C file content was modified.

No fastboot boot, D004 transition, Vulkan workload, NFS write, UFS access, or persistent phone storage write occurred in this N7-B attempt. Shell responsiveness was confirmed by unique echo probes. The `/mnt` NFSv4.1 RO mount was confirmed present and empty, then its removal was confirmed with RC=0 and an absent mount-table entry. The temporary host export and bind are restored/removed; the persistent N5C export remains unchanged.

## N7-B-R2 independent reproduction — 2026-09-27

One Fastboot-visible `polaris` device passed product/unlocked gates. The frozen 14,508,032-byte candidate hash matched and exactly one RAM-only boot succeeded. One D001→D004 transition produced ACM COM16 and RNDIS MI_00 with ProblemCode 0; existing RNDIS addressing and bounded connectivity were verified. Exactly one NFSv4.1/TCP/RO root mount, one Arch PID1 handoff, and one runtime mount were performed.

Turnip identified Adreno 630 (`0x5143:0x6030002`, API 1.3.354; loader 1.4.357; Mesa 26.2.3-arch1.1). The compute pipeline submitted and completed with a signaled fence. All 256 words matched, mismatch count 0, expected/observed FNV1A32 `dec3c76f`, exit 0, and the harness emitted `N7B_VULKAN_HARDWARE_COMPUTE_PASS`. No software ICD fallback was used. Captured post-workload kernel messages showed SQE and GMU firmware loaded after temporary firmware-path setup; no workload-time GPU fault/hang/reset was observed. The earlier N6 DSI PLL message and pre-setup firmware-not-found message are boot-time diagnostics, not attributed to this workload.

Phone cleanup remains unverified: the bounded `/run/n7b` unmount did not return a completion marker, and D001/D004/COM later disappeared before phone mount and firmware-path state could be re-read. No reboot/reconnect was attempted. The targeted host child-unexport command returned a syntax error; reloading the existing persistent export configuration removed the temporary child while retaining the original N5C fsid=0 entries. The exact RO bind was normally unmounted and hash-verified temporary firmware staging removed. Final checks showed an empty ordinary N5C `/mnt`, runtime fingerprint restored to `f34b66c988e27d2811234531270304d4afa2ef97f025db9b911489993a74c74b`, and persistent N5C export file hash `97f9dd7d3705d027e55f8bf4ee925000e3908054b08e481b4538221e8cbce751`. Live RNDIS/WSL/NFS/portproxy dependencies were retained. No persistent phone storage write occurred.

Evidence: `artifacts/N7-B-R2-LIVE-20260927-185500/` including `fastboot-boot.txt`, `d001-probe.txt`, `transition-serial.txt`, `d004-enumeration-observer.txt`, `runtime-mount-validation.txt`, `firmware-phone-setup.txt`, `vulkan-live.txt`, and `postworkload-cleanup-serial.txt`. Functional R2 reproduction is proven. Phone runtime-mount and firmware-path cleanup remain unverified after D001/D004/COM disappeared; host temporary export/bind/staging are restored. N7-B overall is not yet marked complete. WSI, display presentation, long-duration stability and N5C systemd/graphics integration remain untested.

## Artifact map

All N7-B inputs, sources, package signatures, offline audit results, and the stop record are in `artifacts/N7-B-TURNIP-VULKAN/`. `acceptance.json` explicitly leaves all hardware Vulkan claims false/unverified. `SHA256SUMS` covers the finalized artifact set.

