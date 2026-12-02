# Project evidence index

Updated: 2026-10-04. This index points to captured live-run evidence but does not guarantee that any device/runtime state remains current after the recorded run.

## Current authoritative records

| Record | Path | Role |
| --- | --- | --- |
| N36默认温控与USB分层诊断 | [交接](N36_DEFAULT_THERMAL_USB_DIAGNOSTIC_20261101.md)、R12摘要（本地归档）、USB-only证据（本地归档） | 测试默认kernel规则已落地；R12 WebHelper执行后USB失联≠UI PASS。新boot四PM节点本来on；32MiB direct NFS通过，D004定时回退D001属正常。 |
| N36 USB恢复与R11 | [记录](N36_USB_RECOVERY_20261101.md)、case摘要（本地归档） | 新冻结RAM boot恢复D004/NFS/systemd；R11温度保护停止、恢复0、完整导出与38份HOST快照。未通过Steam UI；不将WSL新session超时混为手机根因。 |
| N36 Steam启动执行与中断检查点 | [记录](N36_STEAM_CLIENT_EXECUTION_20261101.md)、证据目录（本地归档） | X11/GLX/session bus/native PV进展；WebHelper错误弹窗≠UI PASS。R9保护停止恢复0，R10 USB失联后最终状态未确认，等设备状态。 |
| N35 图形入口与Steam实测 | [交接](N35_GRAPHICS_STEAM_UI_HANDOFF_20261101.md)、遥测摘要（本地归档） | 同boot新图形smoke与可见恢复PASS；两次Steam启动不等于UI通过，链接校验/更新访问/X11认证未关闭。 |
| N34 SRT4/FEX容器执行 | [交接](N34_STEAM_RUNTIME_FEX_HANDOFF_20261101.md)、case结果（本地归档）、R4原始包（本地归档） | 单boot reduced manifest：UID1000、i386、glibc2.41、正确steamrt身份，child/restore0；共享socket修正通过。Steam UI及完整Valve helper集成未验收。 |
| Current baseline | [CURRENT_BASELINE.md](CURRENT_BASELINE.md) | N5C remains the authoritative reproducible minimal systemd/rootfs baseline; N8-A-R2 validates it with the proven graphics-capable N7 kernel/initramfs; N6/N7 milestones and limitations |
| N11 Bluetooth pairing / UHID stage record | N11 mainline merge（本地归档）, [progress record](N11_DIRECT_DRM_INPUT_AUDIO_POWER_PROGRESS_20261002.md), [sanitized addendum](N11_CONTROLLER_PAIR_UHID_ADDENDUM_20261003.md) | Historical pairing/UHID attempt accurately records its own missing HOGP node and reconnect failure; those are not the current gamepad status. A later separate input record establishes gamepad evdev and cross-boot scoped application-input results. Private BlueZ namespace visibility remains NOT VERIFIED; cross-boot bond persistence and Steam Input remain unverified. |
| N11 cross-boot input / Gamescope restoration merge | Cross-boot input/Gamescope merge（本地归档）, [resume checkpoint](N11_RESUME_CHECKPOINT_20261003.md), keyboard merge（本地归档） | Gamepad/AULA application-input paths: **CROSS-BOOT SCOPED PASS**; SDL API probe: scoped PASS, not Steam Input; as of the 2026-10-04 addendum, Gamescope normal exit + automatic visible fbcon restore is **CROSS-BOOT SCOPED PASS**. Automatic reconnect, persistent bond, all keys, exceptional teardown paths and Steam Input remain unverified. |
| N11 AULA-F87 keyboard application input — original run | AULA-F87 mainline merge（本地归档）, [retry/final report](N11_AULA_KEYBOARD_RETRY_20261003.md), `KEYBOARD_PASS_MANIFEST_20261003.json`（本地归档） | Original single-RAM-boot scoped result retained as historical evidence; later independent-boot evidence is recorded in the cross-boot merge. R1/R2 sequencing failures and stock RMFB BadFD debt remain preserved |
| N11 input + normal Gamescope teardown closeout | [2026-10-04 closure report](N11_INPUT_TEARDOWN_CLOSURE_20261004.md), append-only mainline closeout（本地归档）, `N11_CLOSURE_MANIFEST_20261004.json`（本地归档）, `artifacts/N11-TEARDOWN-CROSSBOOT-R2/` | **SCOPED CLOSEOUT** for AULA tested application input/reconnect and Gamescope normal exit + automatic visible fbcon restoration. Attempt01 remains NOT PASS; Attempt02 is the valid workload and second independent boot. N11 umbrella remains open; exceptional teardown, default explicit-sync, automatic reconnect, persistent bond, audio/power remain unverified. |
| N9-C mainline merge | N9C_MAINLINE_MERGE_20261002.md（本地归档）, [independent R2 handoff](N9_C_REPRODUCIBLE_NATIVE_CLIENT_HANDOFF_20261002.md), and both run evidence roots | **SCOPED PASS — independently reproduced across two RAM boots** — validated no-debug launcher, Gamescope SDL host → internal Wayland socket → native Wayland Turnip/A630 client → physical DSI; explicit-sync advertisement disabled. Underlying sync failure and native host/direct DRM remain unresolved |
| N8-A-R2 systemd + graphics coexistence | [N8_A_SYSTEMD_GRAPHICS_COEXISTENCE.md](N8_A_SYSTEMD_GRAPHICS_COEXISTENCE.md) and `artifacts/N8-A-SYSTEMD-GRAPHICS/run-r2-20260927-214612/` | Proven N7-A/N7-B graphics-capable kernel/initramfs booted once with authoritative N5C rootfs/systemd; DRM survived handoff; Freedreno FD630 OpenGL pixel readback and Turnip Adreno 630 Vulkan compute passed in the same systemd boot; temporary delivery cleaned up |
| N8-B XR24 physical display presentation | [N8_B_DRM_GBM_SCREEN_PRESENTATION.md](N8_B_DRM_GBM_SCREEN_PRESENTATION.md), N8-B_FINAL_CLOSEOUT.md（本地归档）, and `artifacts/N8-B-DRM-GBM-PRESENTATION/live-xr24-20260929-003236.log` | **PASS** — Mesa Freedreno FD630 generated the XR24 frame, shader/pixel checks passed, DRM FB was created, and atomic KMS commit presented on DSI-1; user confirmed “显示正常”. Final cleanup removed `/run` payload and restored firmware path; built-in KMS restore returned EINVAL, so post-exit framebuffer/resource release is unknown. |
| N6-A display/GPU inventory | [N6_A_DISPLAY_GPU_READONLY_INVENTORY.md](N6_A_DISPLAY_GPU_READONLY_INVENTORY.md) | Live read-only N5C gate passed; MDSS probe fails with `-110`; no DRM card/connector; Adreno platform driver bound but full GPU path unproven |
| N6-A2 MDSS/GMU source audit | [N6_A2_MDSS_110_GMU_DEPENDENCY_AUDIT.md](N6_A2_MDSS_110_GMU_DEPENDENCY_AUDIT.md) | Frozen-source audit localizes the `-110` warning/return path to pre-callback MDSS GenPD attach, most likely `dispcc:MDSS_GDSC`; provider state at timeout remains to be instrumented; no device/build action |
| N6-B1 MDSS GenPD diagnostic experiment | [N6_B1_MDSS_GENPD_DIAGNOSTIC_EXPERIMENT.md](N6_B1_MDSS_GENPD_DIAGNOSTIC_EXPERIMENT.md) | One RAM-only diagnostic boot captured provider deferral then successful DISPCC/GenPD registration and `msm_mdss` probe entry; earlier `-110` not reproduced; bounded serial-redacted logs under `artifacts/N6-B1-LIVE-20260926-150741/` |
| N6-B2A DISPCC timing / DSI PLL audit | [N6_B2A_DISPCC_TIMING_DSI_PLL_AUDIT.md](N6_B2A_DISPCC_TIMING_DSI_PLL_AUDIT.md) | Host-only audit: deferred-timeout race mechanism/timing supported across separate boot-relative logs, but DISPCC upstream delay cause unresolved; identifies exact 10-nm PLL lock poll and separates panel/SQE failures; no live/build/device action |
| N6-B2 DISPCC supplier/probe-gating diagnostic (live result) | [N6_B2_DISPCC_PROBE_GATING_EXPERIMENT.md](N6_B2_DISPCC_PROBE_GATING_EXPERIMENT.md) and [N6_DISPCC_SUPPLIER_GATING_B3_HANDOFF.md](N6_DISPCC_SUPPLIER_GATING_B3_HANDOFF.md) | Initial recorded attempt stopped at Fastboot visibility; subsequent accepted B2 live evidence is in `artifacts/N6-B2-LIVE-20260926-183403/` and identifies QMP Combo PHY `88e8000.phy` supplier gating and deferred-probe timeout relaxation. The earlier stop is retained as attempt history, not the final B2 outcome |
| N6-B3 artifact and acceptance | `artifacts/N6-B3-QMP-COMBO-BUILTIN/` | `acceptance.json`, `SHA256SUMS`, `artifact-review.txt`; boot image SHA-256 `79366b8c25501b583cdff0dd98233b3735a1a9cb1e021aec023a8525db5dd4a8`; config and source-diff hashes in the handoff |
| N6-B3 first live reproduction | `artifacts/N6-B3-LIVE-20260926-184648/` | `bounded-diagnostic.txt`, `pll-stack.txt`, `preflight.txt`, `fastboot-boot.txt`; DISPCC ready 0.298388 s, MDSS probe 0.316446 s; DRM nodes/connector present; PLL, SQE firmware, and panel errors remain |
| N6-B3 second live reproduction | `artifacts/N6-B3-REPEAT-20260926-184837/` | `bounded-diagnostic.txt`, `preflight.txt`, `fastboot-boot.txt`; same artifact reproduces provider ready 0.312980 s and MDSS probe 0.331608 s with the same remaining failure classes |
| N6 supplier-gating milestone handoff | [N6_DISPCC_SUPPLIER_GATING_B3_HANDOFF.md](N6_DISPCC_SUPPLIER_GATING_B3_HANDOFF.md) | Accepted scope, two-run reproduction, causal limits, artifact hashes, blockers, NOT PROVEN boundary, and safety accounting; B3 is a parallel diagnostic branch, not an N5C promotion |
| N6 B4–B6 reviewed source handoff | `docs/N6_DISPLAY_GPU_B4_B6_HANDOFF_20260927.md` | Original main-window-reviewed B4–B6 handoff preserved unchanged |
| N6 B4–B6 merged milestone | [N6_B4_B6_DISPLAY_GPU_HANDOFF.md](N6_B4_B6_DISPLAY_GPU_HANDOFF.md) | Canonical project summary of B4 PLL/panel evidence, B5 ordering fix, B6 firmware, two-run scanout and CP_NOP result, limitations, and safety accounting |
| N6-B4 artifact and live capture | `artifacts/N6-B4-DSI-CCF-DIAG/` and `artifacts/N6-B4-LIVE-20260926-201912/` | B4 image review and `diagnostic.txt`; early 1 GHz orphan-path `-110` is distinguished from later formal PLL success and host power-ready |
| N6-B5 artifact, patch, and live capture | `artifacts/N6-B5-PANEL-PREPARE-ORDER/` and `artifacts/N6-B5-LIVE-20260926-202104/` | `b5-only.patch`, `artifact-review.json`, `display-state.txt`, and diagnostics; records the one-line `prepare_prev_first` change and panel DCS ordering result |
| N6-B6 firmware/test artifact | `artifacts/N6-B6-FIRMWARE-TOOLS/` | `artifact-review.json`, `unpack-review.txt`, `additions.json`, `acceptance.json`, and `handoff-SHA256SUMS`; boot image SHA-256 `847280956d6080f5bfbfe70d0414a101f022e1de813a8621b537de30565db743` |
| N6-B6 verified firmware provenance | `artifacts/N6-GPU-FIRMWARE-STAGING/verified/provenance.json` and initramfs `usr/share/n6-firmware/provenance.json` | Frozen provenance for SQE, GMU, Polaris ZAP, licenses, fixed source revisions, sizes, and hashes; do not treat unchecked staging files as sources |
| N6-B6 first live run | `artifacts/N6-B6-LIVE-20260927-081705/` | `boot-state.txt`, `gpu-test.txt`, `fb-test.txt`, `fastboot-boot.txt`, `preflight.txt`; A630 CP_NOP/fence and CPU framebuffer-pattern result |
| N6-B6 second independent run | `artifacts/N6-B6-REPEAT-20260927-082101/` | `gpu-test.txt`, `fb-test.txt`, `fastboot-boot.txt`, `preflight.txt`; second CP_NOP/fence and framebuffer-pattern result |
| N7-A COMPLETE — two-run Freedreno offscreen rendering | [N7_A_FREEDRENO_OFFSCREEN_RENDERING.md](N7_A_FREEDRENO_OFFSCREEN_RENDERING.md) and `artifacts/N7-A-FREEDRENO-OFFSCREEN/` (`live-r1-20260927-110622/`, `live-r2-20260927-133457/`) | Independent RAM boots both used Mesa 26.2.3/Freedreno on FD630 at `/dev/dri/renderD128`; shader compile/link, draw, GPU completion, and four expected pixel readbacks passed in both. Software fallback was rejected. This completes the defined offscreen N7-A milestone, not screen presentation. |
| N5C second-run report | [M1.7C_NETWORK_N5C_EXECUTION_REPORT.md](M1.7C_NETWORK_N5C_EXECUTION_REPORT.md) | Historical second independent systemd reproduction and five-minute stability result |
| N5C third reproduction | [M1.7C_NETWORK_N5C_R3_R2_EXECUTION_REPORT.md](M1.7C_NETWORK_N5C_R3_R2_EXECUTION_REPORT.md) | Third fresh reviewed-package run; live bounded wait, one systemd exec, 301.911-second dwell |
| N5C evidence manifest | `artifacts/M1.7C-NETWORK-N5C/evidence-SHA256SUMS` | Hashes for N5C captures and report/baseline evidence |
| N5C reviewed package | `artifacts/M1.7C-NETWORK-N5C/n5c-reviewed-runtime-package.zip` | 23-entry reviewed runtime deployment package; SHA-256 `44c001836075b2f35725daa035e328ac0e4097a3672a4c943bfac1efefcba3f1` |
| N5C package manifest | `artifacts/M1.7C-NETWORK-N5C/PACKAGE_SHA256SUMS` | Per-file package integrity list |
| Final stability capture | `artifacts/M1.7C-NETWORK-N5C/stability-20260926-040109/capture.jsonl` | Steps 80–85, all RC=0/content checks passed; final five-minute dwell evidence |
| Third-run stability capture | `artifacts/M1.7C-NETWORK-N5C/stability-20260926-101700/capture.jsonl` | R3-R2 steps 80–85; 301.911-second dwell, active minimal systemd, zero failed units and zero non-time block-stat deltas |
| Execution counters | `artifacts/M1.7C-NETWORK-N5C/execution-summary.json` | 12 sessions, 63 TX/RX, 4 fail-stops, one systemd exec, 320.797-second final dwell |
| Frozen N4B image | `artifacts/M1.7C-NETWORK-N4B-CANDIDATE/boot-m1.7c-network-n4b-pid1-switch-root.img` | Reused unchanged, 14,483,456 bytes; SHA-256 `ff974672ba8b5e66a7fa292ce8e1e38f2407e29c452bc2a0d2df9c6e33543853` |

## N5C run captures

All listed run captures are under `artifacts/M1.7C-NETWORK-N5C/` and have entries in `evidence-SHA256SUMS`:

- `rescue-20260926-100647/capture.jsonl`
- `nfs-20260926-100845/capture.jsonl`
- `switchroot-20260926-100905/capture.jsonl`
- `arch_probe-20260926-100933/capture.jsonl`
- `stage-20260926-100957/capture.jsonl`
- `setup-20260926-101004/capture.jsonl`
- `handoff-20260926-101118/capture.jsonl`
- `stability-20260926-101700/capture.jsonl`

- `rescue-20260926-035149/capture.jsonl`
- `nfs-20260926-035228/capture.jsonl` and `nfs-20260926-035321/capture.jsonl`
- `switchroot-20260926-035327/capture.jsonl` and `switchroot_diag-20260926-035348/capture.jsonl`
- `arch_probe-20260926-035331/capture.jsonl` and `arch_probe-20260926-035407/capture.jsonl`
- `stage-20260926-035420/capture.jsonl`
- `setup-20260926-035427/capture.jsonl`
- `handoff-20260926-035549/capture.jsonl`
- `stability-20260926-035741/capture.jsonl` and final `stability-20260926-040109/capture.jsonl`

`PACKAGE_SHA256SUMS` is for the reviewed deployable package contents; `evidence-SHA256SUMS` is for run/report evidence. Neither implies a live state check.

## Historical N5B records

| Evidence | Path | Integrity reference |
| --- | --- | --- |
| N5B execution report | `docs/M1.7C_NETWORK_N5B_EXECUTION_REPORT.md` | `artifacts/M1.7C-NETWORK-N5B/evidence-SHA256SUMS` |
| N5B execution plan | `docs/M1.7C_NETWORK_N5B_EXECUTION_PLAN.md` | Same N5B evidence manifest |
| N5A continuation report | `docs/M1.7C_NETWORK_N5A_CONTINUATION_REPORT.md` | Same N5B evidence manifest; historical and superseded where it says systemd was not executed |
| N5B first systemd handoff | `artifacts/M1.7C-NETWORK-N5B/handoff-20260926-031127/capture.jsonl` | N5B evidence manifest |
| N5B post-handoff capture | `artifacts/M1.7C-NETWORK-N5B/run-20260926-031226/capture.jsonl` | N5B evidence manifest |
| Historical N5B pause handoff | `docs/PROJECT_PAUSE_HANDOFF_2026-09-26_0315.md` | N5B history only; not the current baseline |
| N5B controllers/payload builder | `tools/n5b_handoff.ps1`, `tools/n5b_stability.ps1`, `tools/n5b_build_runtime.py` | Historical source/tool evidence; no tool was executed for this N5C documentation update |

## Evidence limits and current stop boundary

- The N5C evidence describes state at the recorded timestamps. It does not prove current availability after later cable, host, device, WSL, or network changes.
- Zero non-time block-stat deltas for sda–sdf are limited evidence; they do not prove absence of every lower-level control request.
- The R3-R2 bounded receive-only handoff wait was live-validated; the prompt arrived after 13.162 seconds, before the 30-second upper bound.
- A 301.911-second dwell passed; longer-duration soak remains unverified.
- N5C is complete only in the defined sense of a reproducible minimal systemd baseline; it is not a full Arch desktop or SteamOS. N6-A completed as a read-only inventory. N6-B1's isolated live diagnostic boot showed the DISPCC provider eventually registered and the MDSS GenPD attach succeeded before `msm_mdss` probe entry; the earlier `-110` was not reproduced in this boot. See the linked experiment record for bounded evidence and limitations.
- N6-B2A is a host-only follow-on audit and does not change N5C completion or the frozen kernel. It supports a possible DISPCC/GenPD deferred-timeout race across separate boot-relative timelines, but does not localize why DISPCC entered probe near 10.725 s. The later DSI PLL lock failure, panel DCS error, and A630 SQE firmware failure remain distinct; see the linked audit.
- N6-B2 live evidence supersedes the earlier Fastboot-blocked attempt as the final B2 outcome: device/driver/probe were present early, while the unbound QMP Combo PHY supplier gate deferred DISPCC until near the deferred-probe timeout boundary. The underlying source mechanism is supported by source and runtime flags/timing, not a dynamic stack trace.
- N6-B3 changes the one logical variable “QMP Combo PHY early availability” (with its Kconfig dependency closure), and the same artifact reproduced the sub-second DISPCC/MDSS path in two RAM-only boots. `/dev/dri` absent in N6-A is historical and is superseded only as a statement about later runs: B2/B3 observed DRM nodes. Neither observation proves scanout or accelerated rendering.
- B4/B5 supersede the earlier B3-era current interpretation of the display errors: early orphan/provider PLL `-110` remains a warning but formal display power-on PLL was observed successful; B4 localized panel DCS `-22` to host `power_on=0`, and B5 ordering removed that failure in its observed run. Preserve B3 records as historical run results.
- B6 added direct runtime-loaded evidence for SQE/GMU. Polaris ZAP was packaged with provenance, but no separate SCM-success log was captured. Do not claim independent SCM success.
- B6 verified actual CPU-written framebuffer scanout and A630 basic CP_NOP submission/fence in two independent RAM boots. This does not prove GPU-computed pixels or rendering. The former “scanout unproven” statement applies to B3-era evidence and is superseded by B6 user-confirmed color bars.
- N6 remaining NOT PROVEN: shader execution, GPU-computed pixel output, 3D rendering, Mesa/Freedreno userspace, Turnip/Vulkan, Wayland, Gamescope, Steam, Proton, long-term GPU stability, and N5C Arch/systemd graphics integration.
- Retained technical debt: early CCF/orphan provider PLL warning cleanup; fbcon `sys_imageblit`/`sys_fillrect` address-space warnings; GMU `supplier sync_state() pending`. CP_NOP fence success does not establish complete power management.
- N5B volatile runtime state and the older N5B pause record remain historical; do not infer current runtime state or restart/cleanup permission from them.

## Inventory result

The N5C artifact root, reviewed ZIP, package/evidence manifests, three-run reports and captures, frozen N4B image, N5B historical records, and N6-A through B6 records are indexed. The N6 B4–B6 branch remains separate from the authoritative N5C baseline. B4–B6 evidence paths, B5 patch, B6 artifact review/provenance/acceptance records, and both B6 live runs are indexed above. Their cumulative safety accounting and claim boundaries are recorded in the B4–B6 handoff.

## N7-B historical runtime-delivery attempt — superseded as current result (2026-09-27)

| Evidence | Path | Result / boundary |
| --- | --- | --- |
| N7-B task report | [N7_B_TURNIP_VULKAN_VALIDATION.md](N7_B_TURNIP_VULKAN_VALIDATION.md) | Offline Turnip packages, signature verification, AArch64 compute harness, SPIR-V validation, and ELF dependency closure passed. Live NFS delivery command returned no completion evidence; no Vulkan API/device/workload/readback was executed. |
| N7-B isolated runtime + test artifacts | `artifacts/N7-B-TURNIP-VULKAN/` | Turnip ICD package and dependencies, explicit ICD JSON, deterministic compute shader/source/binary, merged runtime tree manifest, acceptance record, and checksums. |
| N7-B NFS stop record | `artifacts/N7-B-TURNIP-VULKAN/logs/mount-attempt-timeline.md` | One phone NFSv4.1 RO mount command was sent; return code/marker unknown. Temporary read-only host bind/export remain active pending safe device-session recovery. |

This is preserved as historical evidence, not the latest N7-B outcome. Follow-up recovery confirmed the device shell responsive and `/mnt` mounted from `192.168.7.1:/mnt` as NFSv4.1/TCP/RO, but the mounted directory was empty and the expected runtime/test files were absent. A later bounded client `umount /mnt` returned RC=0 and the mount-table check confirmed removal; the exact temporary export and bind were then removed, while the persistent N5C export remained unchanged. The later N7-B-R1 record below supersedes this delivery blocker for the frozen addr-enabled environment; it does not erase this earlier observation.

## N7-B addr repair and Turnip compute — 2026-09-27

**Current N7-B evidence: R1 and R2 each passed hardware compute in separate fresh RAM boots; R2 overall cleanup remains unverified, so N7-B is not marked COMPLETE yet.** R2 reused the frozen N7-A image (14,508,032 bytes; SHA-256 `4498a77cc145e1768b08ced9d350480ad90db5a06d1d58033b37536ab387da8f`) and the same runtime fingerprint/harness/SPIR-V. Turnip identified Adreno 630 (`0x5143:0x6030002`), device API 1.3.354 (loader 1.4.357), Mesa 26.2.3-arch1.1. Compute submitted and completed with a signaled fence; all 256 outputs matched, mismatch count 0, expected/observed FNV1A32 `dec3c76f`, exit code 0. No software ICD fallback was used.

The causal evidence confirms `addr=192.168.7.1` as the effective fix in this frozen environment. Kernel `nfs_fs_context_validate()` family validation is a strongly supported explanation; the internal `sa_family` value was not directly sampled. Do not generalize this as the unique cause of all earlier empty-directory incidents. Cleanup removed the client runtime mount, child exports, bind and temporary firmware staging; runtime fingerprint and N5C export SHA-256 `97f9dd7d3705d027e55f8bf4ee925000e3908054b08e481b4538221e8cbce751` were preserved. Windows RNDIS, WSL/NFS and the existing portproxy were retained for the live NFS-root session.

R1 evidence: `artifacts/N7-B-ADDR-R1/`; R2 evidence: `artifacts/N7-B-R2-LIVE-20260927-185500/` and `r2-summary.md`. Frozen inputs: runtime fingerprint `f34b66c988e27d2811234531270304d4afa2ef97f025db9b911489993a74c74a`; Turnip library SHA-256 `a6c08da5c0abd19638265a8cff53b928a35075cb2eee3f18ed26858390d57973`; compute harness SHA-256 `eb248dcd13a3bdc4c6efec5924cb22ea3ce4048b16c67ada006238638147f047`; SPIR-V SHA-256 `63815d041109736b4d3ccbc97e6be01201f715bd64236c24a95e80a8734e3382`. R2 phone runtime unmount and firmware-path restoration remain unverified because the device disappeared before post-cleanup state could be read. The targeted child-unexport command returned a syntax error; reloading persistent exports removed the temporary child while retaining the original N5C entries. Host bind and temporary firmware staging were removed; runtime fingerprint and N5C export hash were verified restored. N7-B is not yet classified COMPLETE. Vulkan WSI, screen presentation, long-duration stability and N5C systemd/graphics integration remain untested. N5C and N7-A authorities remain unchanged.

## N8-A-R2 — N5C systemd + graphics coexistence (2026-09-27)

N8-A-R2 used the proven graphics-capable N7-A/N7-B kernel/initramfs candidate with the authoritative N5C rootfs; it did not use the old N5C boot package. DRM `card0`/`renderD128` existed before and after N5C systemd handoff. PID1 remained systemd with the minimal target and tty service active, zero failed units, read-only NFS root, tmpfs `/run`, cgroup2, and `usb0` healthy. Freedreno FD630 OpenGL rendering and four pixel readbacks passed; Turnip Adreno 630 compute/readback passed 256/256 with zero mismatches and FNV1A32 `dec3c76f`, all within the same systemd boot.

N8-A detailed report: [N8_A_SYSTEMD_GRAPHICS_COEXISTENCE.md](N8_A_SYSTEMD_GRAPHICS_COEXISTENCE.md). Run captures: `artifacts/N8-A-SYSTEMD-GRAPHICS/run-r2-20260927-214612/`. Temporary phone runtime mount, firmware path/staging, host child export and bind were restored/removed. The runtime fingerprint returned to the frozen `...c74b`; persistent N5C export hash remained unchanged. This supersedes the previous N7-era statement that N5C systemd/graphics integration was untested, without changing the N5C boot package or N7 historical conclusions. Wayland, Vulkan WSI/screen Vulkan presentation, Gamescope, Steam/Proton, and long-duration GPU stability remain untested; package signatures remain not verified.

## N8-B — XR24 physical display presentation and closeout (2026-09-29)

- Authoritative status: **N8-B PASS — FREEDRENO GPU-RENDERED XR24 FRAME PRESENTED ON PHYSICAL DISPLAY THROUGH DRM/KMS**.
- User visual confirmation was exactly: “显示正常”. No other visual details were inferred.
- New harness: `artifacts/N8-B-DRM-GBM-PRESENTATION/n8b_gbm_kms_xr24-aarch64`; 75,152 bytes; SHA-256 `8bf214803aa18552165ac22ab3e07b09e28b40a5745194488758ca0873e224cb`. The old harness SHA `b635b374465092b4effca871b2f9a5b0b6f374a09cbc8678054e102863e03b10` was not used for the successful run.
- Runtime archive SHA-256 `a3032388559545e1e53aec7a24dc779f49ee6946f94a1c9d10cf0796fbe53f2d`; payload checks 34/34 passed; runtime fingerprint `f34b66c988e27d2811234531270304d4afa2ef97f025db9b911489993a74c74b`; all three A630 firmware hashes matched.
- Live topology: DSI-1, connector 36, encoder 35, CRTC 85, primary plane 37, 1080×2160@60, atomic modesetting supported; primary plane accepted XR24. EGL/GBM/DRM framebuffer were XR24; renderer was Freedreno FD630; shader, draw, GPU completion, four pixel readbacks and atomic KMS commit passed.
- Complete combined harness log: `artifacts/N8-B-DRM-GBM-PRESENTATION/live-xr24-20260929-003236.log`, 468 lines / 19,081 bytes; SHA-256 `da7aff8c3de080141636d2c316b79631d9873071f91b0939bf703e9ec71c80c7`.
- Cleanup: N8-B `/run` bundle/runtime/firmware/harness/logs removed after host capture; `firmware_class.path` restored to bytes `0a 0a`; no N8-B listener remained. N5C exports file hash remained `97f9dd7d3705d027e55f8bf4ee925000e3908054b08e481b4538221e8cbce751`; N5C systemd and DRM baseline remained healthy; no persistent phone write or N5C rootfs modification.
- Limitation: after SIGCONT, harness KMS restore returned `EINVAL` and emitted `TEST_FRAMEBUFFER_RETAINED=YES`. No additional modeset or manual FB removal was attempted; whether DRM resources were released after process exit is UNKNOWN. Do not claim display restoration.
- N8-C — Wayland/GBM compositor offline runtime is ready; fresh Fastboot and live compositor/client presentation remain pending.

## N8-C — Wayland / GBM compositor bring-up (historical pre-live preparation)

| Evidence | Path | Result / boundary |
| --- | --- | --- |
| N8-C status at pre-live checkpoint | `docs/N8_C_WAYLAND_GBM_COMPOSITOR.md` | Historical status only; superseded by accepted live-r2 PASS below. |
| Offline package/runtime preparation | `artifacts/N8-C-WAYLAND-COMPOSITOR/RUNTIME_PREP_R1.md` and `artifacts/N8-C-WAYLAND-COMPOSITOR/runtime-r1/` | 13 signed official packages, curated ARM64 Weston/DRM/GL/kiosk + EGL-client payload, dependency closure PASS; no device access. |
| Historical Phase-0 audit | `artifacts/N8-C-WAYLAND-COMPOSITOR/phase0-offline-audit.md` | Accurate earlier package/runtime inventory and Fastboot gate; superseded only for offline preparation status. |

No device was accessed during that runtime-preparation attempt. Its package/signature/dependency facts remain valid; its “live not run” disposition is superseded by the following accepted live evidence. Earlier failed attempts remain preserved in their original run folders.

## N8-C / N9-A Wayland and Vulkan WSI — 2026-09-29

- Report: [N8_C_N9_A_WAYLAND_WSI_HANDOFF_20260929.md](N8_C_N9_A_WAYLAND_WSI_HANDOFF_20260929.md).
- Boot: `artifacts/N8-C-LIVE-20260929-051410/`; N5C stage/setup/handoff locations listed in the report.
- N8-C: `artifacts/N8-C-WAYLAND-COMPOSITOR/live-r2/` (launch-fixed.sh; override A/B logs; user confirmation; acceptance.json; SHA256SUMS).
- N9-A: `artifacts/N9-A-VULKAN-WSI/` (signed package record, delta-review.json, archive, start-cube.txt, vulkaninfo.log, acceptance-final.log, final-state.log, restore-confirm.log, acceptance.json, SHA256SUMS).
- Finite test: `vkcube --wsi wayland --c 6000` exited 0; user confirmed a rotating cube. This is physical WSI, not just offline/compute support. Single-boot evidence and limits apply.

| N8-C launch and compositor | `artifacts/N8-C-WAYLAND-COMPOSITOR/live-r2/launch-fixed.sh`, `weston-probe.log`, `weston-no-client.log` | Weston 15.0.1 DRM/GL/kiosk path; FD630; DSI-1 XR24. Earlier failures are retained alongside the accepted launch. |
| N8-C Wayland client and bounded run | `artifacts/N8-C-WAYLAND-COMPOSITOR/live-r2/client-visible.txt`, `client-visible-start.log`, `acceptance.json` | `weston-simple-egl`, user-visible triangle, bounded 180 s; wrapper RC 124 is the planned timeout/SIGINT, not a natural-success RC. |
| N8-C visual confirmation and override review | `artifacts/N8-C-WAYLAND-COMPOSITOR/live-r2/user-visual-confirmation.txt`, `review/MESA_OVERRIDE_REVIEW.md` | User said “能看到”; removing the Mesa loader override was the single-variable working fix; exact SIGSEGV location remains unproven. |
| N9-A exact run and WSI evidence | `artifacts/N9-A-VULKAN-WSI/start-cube.txt`, `cube-probe.log`, `acceptance-final.log`, `vulkaninfo.log`, `wayland-and-vulkan-progress.log` | Explicit Wayland/FIFO vkcube; 6000 frames, natural RC=0; Turnip A630/device API 1.3.354. |
| N9-A signed package and runtime delta | `artifacts/N9-A-VULKAN-WSI/package-verification.json`, `review.md`, `n9a-wsi-delta.tar.gz`, `SHA256SUMS` | Signed `vulkan-tools 1.4.357.0-1`; package hash and signer recorded; archive 3,444,903 bytes, SHA-256 `17fd1f867dc290a52dab3deea1813d9e5ad39b11b1a4aa749ddcfc06c45670ab`. |
| N9-A final state / visual confirmation | `artifacts/N9-A-VULKAN-WSI/acceptance.json`, `final-state.log`, `restore-confirm.log`, `user-visual-confirmation.txt` | User saw rotating cube; graphics/receiver stopped, temporary firewall removed, firmware parameter bytewise restored; volatile RAM payloads were retained. |
| N8-C/N9-A authoritative merged record | `artifacts/N9-A-VULKAN-WSI/N8C_N9A_MAINLINE_MERGE.md` | Accepted claims, limitations, hashes, cleanup, and N9-B next state. |

Historical status at the 2026-09-29 N8-C/N9-A handoff: Gamescope offline preparation only. Superseded by the 2026-09-30 scoped N9-B live result and 2026-10-01 mainline acceptance below; the historical record is retained.

## N9-B — scoped nested Gamescope physical presentation (accepted 2026-10-01)

- **PASS — scoped single-boot nested Gamescope validation.** Exact success chain: Weston DRM/FD630 → Gamescope 3.16.31 `--backend sdl` connected to host Weston over Wayland → internal Xwayland → `vkcube --wsi xcb --c 6000` on Turnip A630 → `--force-composition` → Weston → physical DSI. Client RC=0; Gamescope RC=0; user confirmed “能看到旋转的立方体”. This does not mean native Wayland client or host backend, direct DRM, production readiness, or Steam Gaming Mode passed.
- Authoritative detailed handoff: [N9_B_GAMESCOPE_HANDOFF_20260930.md](N9_B_GAMESCOPE_HANDOFF_20260930.md); the report's pending-review status was accurate when written and is superseded by this mainline acceptance. Current artifact status: `artifacts/N9-B-GAMESCOPE/STATUS.md`.
- Evidence: `live-r2/acceptance.json`, `xcb-progress.log`, `xcb-live-proof.log`, `user-xcb-visual.txt`, `end-progress.log`, `live-proof.log`, `completion.log`, `observed-progress.log`, `client-protocol-full.log`, and `NATIVE_WAYLAND_LIMITATION.md`. The XCB/client and Gamescope return codes and user visual confirmation are independently recorded. `gamescopereaper` PID 5888 was observed; its own standalone exit code is not separately captured, so do not invent one.
- Fix chain and package evidence: `runtime-r1/archive-file-manifest.json`, package SHA/signature JSON and logs, plus the four frozen archives under `runtime-r1/`, `runtime-r2-addendum/`, `runtime-r2-xkbcomp-addendum/`, and `runtime-reaper-addendum/`. Xwayland/XKB evidence includes `live-r1/xwayland-private-mount.sh`, `protocol-result.log`, `WaylandBackend-upstream.cpp`, and `live-r2/xkbcomp-extract.log`, `live-proof.log`, and `NATIVE_WAYLAND_LIMITATION.md`. The SDL/XCB success inputs are `live-r2/launch-sdl-xcb.sh` and `cube-xcb-client.sh`; reaper/process/exit evidence is `extract-reaper.log`, `completion.log`, `observed-progress.log`, `xcb-progress.log`, and `end-progress.log`. Ordinary `DT_NEEDED` traversal alone missed SDL2-compat's dynamically loaded SDL3 dependency.
- Historical failure paths remain authoritative: the original Gamescope native-host stock path failed against Weston `wl_seat` v7 / Gamescope v8 expectations; a later N9-D seat-v7 candidate A/B is separately recorded as a single-boot scoped result below the current N9-C mainline frontier and is not part of this N9-C merge. The default explicit-sync native Wayland client path stalled after its first frame request and was stopped with client RC=143 while Gamescope RC=0. The later explicit-sync-advertisement-disabled N9-C path is a separate scoped compatibility PASS and does not erase that control failure. XCB success does not overwrite either result. R1/R2 intermediate package failures and earlier attempts remain in their run folders.
- Integrity: `artifacts/N9-B-GAMESCOPE/HANDOFF_SHA256SUMS` contains 222 entries and was verified 222/222 on 2026-10-01. N9-B boot/run evidence: `artifacts/N9-B-LIVE-R2-20260930-005012/` and `artifacts/N9-B-GAMESCOPE/live-r2/`.
- Final state limitations: last observed 2026-09-30 21:43 UTC+08 was exactly one Fastboot device/product `polaris`, COM16 absent. This is last-observed only. Full post-exit systemd/block-stat snapshot, explicit manual Weston/receiver stop, and firmware path restoration were not captured; do not claim complete cleanup. No flash or persistent rootfs install was performed in N9-B.

Current accepted frontier for this merge: **N9-C scoped native Wayland client compatibility independently reproduced across two RAM boots.** The frozen no-debug launcher has been hash-checked and run in the same-boot repeat and fresh independent Boot 2. A later N9-D native-host seat-v7 candidate A/B exists under `artifacts/N9-D-NATIVE-HOST/` and is summarized in `docs/N9_D_N10_CONTINUATION_HANDOFF_20261002.md`; that single-boot result is a separate pending mainline review and does not change N9-C's SDL-host/client-native-Wayland classification. Direct DRM/session remains separate. The original offline seat review is `artifacts/N9C-R2-NODEBUG-20261002/HOST_SEAT_NEXT_REVIEW.md`. N9-B's scoped SDL+Xwayland/XCB result remains accepted but does not establish native-host or direct-DRM behavior. See the N9-C merge record and `artifacts/N9-B-GAMESCOPE/N9B_MAINLINE_MERGE_20261001.md`.

## N9-C — scoped native Wayland client compatibility (accepted 2026-10-02)

- **SCOPED PASS across two independent RAM boots.** Both used the same frozen image and compatibility configuration. The 6000-workload-frame request completed naturally in both; client and Gamescope RC=0 and user confirmed a rotating cube. The instrumented Boot 1 success measured 6000 client-direction protocol frame requests; Boot 2 explicitly did not measure protocol frame count. Durations 100.33 s and 100.29 s are bounded workload durations, not FPS, latency, dropped-frame, or long-term stability measurements; visual confirmation is not pixel-perfect validation.
- **Boot/NFS/systemd evidence:** new boot is recorded in `artifacts/N6-N9C-NOSYNC-20261002-113203/fastboot-boot.txt`. NFSv4.1 root, switch-root, Arch probe/stage/setup, and systemd handoff records are under `artifacts/M1.7C-NETWORK-N5C/` (`nfs-20261002-113233`, `switchroot-20261002-113241`, `arch_probe-20261002-113301`, `stage-20261002-113306`, `setup-20261002-113311`, `handoff-20261002-113317`).
- **Independent Boot 2 evidence:** fresh Fastboot gates/boot at `artifacts/N6-N9C-INDEPENDENT-R2-20261002-120727/`; fresh NFS, switch-root, Arch probe, stage, setup and systemd handoff at `artifacts/M1.7C-NETWORK-N5C/` (`nfs-20261002-120757`, `switchroot-20261002-120802`, `arch_probe-20261002-120820`, `stage-20261002-120827`, `setup-20261002-120831`, `handoff-20261002-120837`). NFS step06 receive wait was 54 ms, not complete boot time. N5C remains the authoritative minimal-systemd root baseline.
- **Weston/FD630/DSI evidence:** `artifacts/N9C-NOSYNC-20261002/phone-evidence/n8c-weston.log`, `phone-evidence/n8c-seatd.log`, `start-weston.log`, and the archived phone evidence. Weston 15 DRM/GL, FD630, DSI-1 physical output and 1080×2160@60 are documented in the accepted handoff; do not infer direct DRM by Gamescope.
- **Gamescope/control/client evidence:** `phone-evidence/n9c-control.log` and `n9c-control.rc` preserve the default explicit-sync negative control (one native surface frame request, client RC=143 from controlled stop; Gamescope RC=0). `phone-evidence/n9c-nosync.log` and `n9c-nosync.rc`, `nosync-progress.log`, `start-control.log`, `start-nosync.log`, `start-weston.txt`, and `launch-sdl-observed-upload.*` preserve the compatibility run. The client selected `--wsi wayland`; Gamescope used its SDL host and internal socket `gamescope-0`; do not substitute host SDL callback counts for native client frame-request evidence.
- **Workload and visible result:** `user-visual-confirmation.txt` records the user's confirmation; `acceptance.json` records the structured acceptance fields including 6000 client requests, both natural RC=0 results, the 100.29-second bounded duration, and explicitly false fields for full root-cause confirmation, direct DRM and Steam/Proton validation.
- **R2 launcher/runtime and outcome:** `artifacts/N9C-INDEPENDENT-R2-20261002/start-client.txt` unsets `WAYLAND_DEBUG` in the caller and verifies the launcher hash before execution; `phone-evidence/n9c-launch-implicit.sh` is the run copy. R2 `acceptance.json`, `phone-evidence/n9c-r2.log`/`.rc`, `phone-evidence/n9b-cube.rc`, `progress-final.log`, and `user-visual-confirmation.txt` record Turnip A630, `gamescope-0`, natural client/Gamescope RC=0, 6000 workload frames, the visible cube, and a 100.29-second duration. Acceptance marks protocol frame count unmeasured in this boot. Launcher SHA-256 `809d29af7eb215d275890bd5ccfd87f753ae592fcdb9a1688d586eb62182faea`; R2 evidence archive SHA-256 `c0e0c84a99ac7db5b7b70f767290894971095db14a61b4b0bd2c4e3b6c1482f8`.
- **Cleanup:** First-run `cleanup.log` plus R2 `cleanup.log`/`.txt` record firmware search path restoration, systemd running, zero failed-unit output, NFSv4.1 RO root, zero non-time block-stat deltas and `CLEANUP_COMPLETE`. R2 checks Weston, seatd, vkcube, Xwayland, receiver and listener state; Gamescope RC=0 and child shutdown are logged, but the cleanup script did not separately test for a process named `gamescope`. `udevd` was not separately stopped/verified and no post-exit fbcon visual check was made; retain the KMS restoration limitation.
- **Compatibility and limits:** default explicit-sync control remains a failure record. Disabling advertisement is a scoped compatibility workaround; the underlying failure layer is **not confirmed**. N9-C itself used a Gamescope SDL host and does not validate the separate native Wayland host or direct DRM/session; later N9-D host evidence is tracked separately, not merged by this N9-C record. Also not validated: complete SteamOS/Gaming Mode, Steam/Proton, full input/touch/controller, cursor, audio, screen capture, long-term stability, thermal/power, suspend/resume, or pixel-perfect output. R2 logged PipeWire config/screen-capture, XKB, `NO CURSOR IMPL XDG`, Xwayland Broken pipe and Xwayland glamor/software-acceleration warnings; they did not prevent the finite workload, but do not claim all stack components were hardware rendered. Keep the N8-B KMS restore `EINVAL` and N9-B historical host-backend failure in their records.
- **N5C/WSL boundary:** WSL keepalive and boot-ID continuity were observed across the two NFS recoveries; this supports reliability under the observed setup only and does not prove every historical NFS timeout cause fixed. N5C remains the authority.
- **Integrity:** `artifacts/N9C-NOSYNC-20261002/HANDOFF_SHA256SUMS` contains 68 entries and `artifacts/N9C-INDEPENDENT-R2-20261002/HANDOFF_SHA256SUMS` contains 98; both verified 68/68 and 98/98. Immutable run manifests and raw logs were not edited. The mainline merge note remains outside captured-run manifests.
- Authoritative detailed record: [N9-C handoff](N9_C_NATIVE_WAYLAND_IMPLICIT_SYNC_HANDOFF_20261002.md) and mainline merge（本地归档）. Structured evidence: acceptance.json（本地归档）, audit_result.py（本地归档）, phone-evidence.tar.gz（本地归档）, cleanup.log（本地归档）.

## N11 — Bluetooth controller pairing and UHID (2026-10-03)

- **Pairing/connection scope:** `artifacts/N11-INPUT-R1/live-controller-r2/r6-result-first.log` records the specified 8BitDo Ultimate 2C Wireless (`02:00:00:00:00:01`) as pairing successful, Paired/Bonded/ServicesResolved yes, and one successful connection. Filtered protocol evidence is `r6-protocol-summary.log`: LE Enhanced Connection Complete, SMP pairing exchange, and Encryption Change success. The historical `ENOSYS` root cause remains unresolved.
- **UHID and first HOGP failure:** `uhid-load.log` and `uhid-live-gate.log` record RAM-only `insmod` RC=0 and `/dev/uhid` major/minor 10:239. `uhid-namespace-status.log` records the `hog_new() Unable to create UHID` error but does not independently prove private BlueZ namespace visibility, which remains NOT VERIFIED. Package and module SHA-256: `b458d69ac2282bc158ea110317cb9765e1a4b5b5542e4cd1ff4d15647bf68285` and `2f650c5fafd889cbd2ba903b9523bc13edccfd2d184f7d6c5604beeccbea5d8f`.
- **Reconnect/input boundary:** `uhid-reconnect-r2-status.log` records `Connection refused`, Connected=no, and no newly created gamepad input node. Thus gamepad evdev/events, Gamescope consumption, automatic reconnect, and reboot bond persistence remain NOT PASS.
- **Integrity:** the six-entry `r6-evidence-manifest.json` was verified 6/6. The R6 start transcript records scan-script digest `13c5e7735aea5084b2a15543f2b566c186ba94eafb978cc2bea8c737e51c56dd`; the deployed script itself is not retained in that manifest, so this is transcript-recorded rather than independently re-hashed provenance.
- **Sensitive evidence:** raw btsnoop/decoded pairing capture content is deliberately not reproduced or indexed here because it may contain bond-key material. The filtered protocol summary and status logs are the public documentation basis; `Attribute Not Found` is not presented as GATT root cause because service resolution succeeded.
- **Scope boundary:** Bluetooth pairing and UHID capability are separate scoped results. This does not alter the existing RTC, ADSP/audio, suspend, touch, direct-DRM, or Gamescope conclusions. See [N11 progress](N11_DIRECT_DRM_INPUT_AUDIO_POWER_PROGRESS_20261002.md), [pairing/UHID addendum](N11_CONTROLLER_PAIR_UHID_ADDENDUM_20261003.md), and mainline merge（本地归档）.

## N11 — AULA-F87 5.0 Bluetooth keyboard / Gamescope application input (2026-10-03)

- **Target and pairing:** `keyboard-verified-r5/paired-info.txt` identifies AULA-F87 5.0, address `02:00:00:00:00:02`, Bus 0005, VID/PID `3554:FA07`, Modalias `usb:v3554pFA07d6701`, HID service `1812`; Paired/Bonded/Connected=yes, Trusted=no, battery 78%. Pairing state was retained only in RAM.
- **HID/udev:** `keyboard-verified-r5/input-devices.txt` identifies Keyboard event4, additional input event5, Mouse event6. `keyboard-r5-udev-gates.log` records stale `ID_INPUT_JOYSTICK=1`; `keyboard-r5-udev-start.log` and archived `udev.txt` show a bounded temporary udevd, triggers limited to event4/5/6, and corrected event4 `ID_INPUT_KEYBOARD=1`. N5C persistent udev/systemd baseline was not changed.
- **Viewer sequencing evidence:** archived `keys-r5/viewer.log` preserves R1 `MISSING_WAYLAND_KEYBOARD_OR_KEYMAP` and RC=3; `keys-r5-r2/viewer.log` preserves R2 `MISSING_WAYLAND_KEYMAP` and RC=3. R3 creates/maps the surface before waiting in its bounded loop for keyboard/keymap/focus and starts measurement only after XKB state and focus are ready. ARM64 `-Wall -Wextra -Werror` binary SHA-256 `4a074e8d11843526a03eb1c1ce2e1b86e7c9520e54385cf38a8059dafe9acd02`. `keys-r5-r3/viewer.log` records `KEYMAP_EVENT format=1 size=35572`, `KEYMAP_READY`, measurement readiness and `planned-duration ... presses=162 releases=162`; client RC=0 and stock Gamescope RC=0. The user confirmed on-screen key names/counts changed normally while physically testing A, directional keys, Space, Enter and Shift.
- **SCOPED PASS boundary:** one current RAM boot proves the tested AULA-F87 5.0 physical key path through Bluetooth/HID/UHID, keyboard evdev, libinput/Gamescope, Wayland `wl_keyboard`/XKB and visible application feedback. R3's source hard-codes the subtitle `AULA-F87 3.0`; it is not device-identity evidence. Pairing identity is independently established by paired-info and event4. All/special keys, reconnect, cross-boot reproduction, automatic persistence, SDL mapping and Steam Input remain NOT VERIFIED.
- **Gamescope/health limits:** stock Gamescope logged `drmModeRmFB failed: Bad file descriptor`; successful client/Gamescope RCs do not mean clean teardown. Final bounded health record: uptime 15723.19, failed units 0, taint 4608 unchanged, sda–sdf non-time block deltas 0, firmware path restored to `/run/n11-bt/firmware`, KMS fbcon 1080×2160@60 active/enabled. BlueZ and udevd were temporary bounded services, not persistent services or a new N5C policy.
- **Integrity and sensitive data:** `artifacts/N11-FULL-SESSION-R1/KEYBOARD_PASS_MANIFEST_20261003.json` verified 6/6. Archive `keyboard-verified-r5.tar.gz` SHA-256 `a1be9b841ae7fa916707d83efa2a57215511234f7574de3c52d95cdd71b8e326`. It is recorded as containing no bond key or raw HCI packet; raw sensitive material is not reproduced. The archived pairing CLI includes unrelated nearby BLE observations, so do not publish the full archive wholesale. `/run` paths are volatile and not durable artifacts. Full summary: [N11 progress](N11_FULL_SESSION_PROGRESS_20261003.md) and [AULA-F87 retry report](N11_AULA_KEYBOARD_RETRY_20261003.md).

## N11 — Cross-boot input, SDL API, and Gamescope visible restore (2026-10-03)

- **Authoritative merge:** N11 cross-boot input/Gamescope merge（本地归档）. It appends a timeline update without editing the original run evidence or rewriting the earlier keyboard manifest.
- **Independent boot identity / frozen baseline:** `docs/N11_RESUME_CHECKPOINT_20261003.md` and `artifacts/N11-INPUT-CROSSBOOT-R1/crossboot-evidence-r1/health.txt` identify the new boot `00000000-0000-4000-8000-000000000006`; prior run health records `00000000-0000-4000-8000-00000000001e`. Both used the frozen B6 image SHA-256 `4498a77cc145e1768b08ced9d350480ad90db5a06d1d58033b37536ab387da8f`. The old `crossboot-evidence-r1.tar.gz` SHA is `669cd88b4e7f03d0265f4ccb613158b740dedd2f74c5bd09bc7b659bc3e1a9d0`; it stops at the older uptime snapshot and does not contain later resumed R2 evidence.
- **Gamepad application feedback:** `crossboot-evidence-r1/gamepad/crossboot-pad-03/{viewer.log,client.rc,gamescope.rc}` and host mirrors `pad03-final-01.log` / `pad03-final.txt` record the same R3 viewer, 180-second planned run, `SYN_REPORT=2261`, ABS=5073, KEY=108, client/Gamescope RC=0. `RUNNING_JOURNAL.md` records the user's visible-response and LS/RS confirmation. Combined with the earlier independent RAM-boot application run, this supports cross-boot scoped application-input feedback. `SYN_REPORT` is an input report count, not display FPS. `crossboot-pad-01` (touch/udev prerequisite) and `crossboot-pad-02` (early Xwayland wrapper) remain negative attempts, followed by restoration of the frozen wrapper for pad-03.
- **SDL API prerequisite:** `sdl-final.log` and the archive's `sdl/sdl-01/probe.log` record one physical VID/PID `2dc8:301b` opened via both Joystick and GameController API views during 180 seconds: JOY axis/button 1843/172; controller axis/button 1843/118; RC=0, no hotplug. The API-view counts are overlapping observations and must not be summed. Full mapping and Steam Input are not verified. `N11-SDL-INPUT-PROBE-r2/RUNTIME_DEPENDENCY_ADDENDUM.md` records sdl2-compat→SDL3 plus live `/usr/lib/libudev.so.1.7.14`; its exact provider package archive hash was unavailable.
- **Keyboard cross-boot sequence:** `resumed-evidence-r2.tar.gz` (SHA-256 `320bdff149c18f42033947e7e2b9366f267ed55c60f71053132ad245fbe09c40`; phone/host match) contains stock resumed run `keys-crossboot-resumed-01` (83/83, client RC=0, Gamescope RC=134 with seatd/dispatch/assert failure) and controlled `keys-crossboot-sync-01` (108/108, client/Gamescope RC=0, `KEYBOARD_SYNC_FULL_SESSION_PASS`). The latter changed only the reviewed Gamescope ELF path/hash. User confirmed normal visible key feedback. The application-input chain is scoped PASS across independent RAM boots; the seatd-sync completion/teardown fix is only demonstrated on the tested path.
- **Bluetooth reconnect boundary:** `aula-livepair-resumed-01` records pairing/HID/UHID setup, disconnect reason 3, one explicit connect CLI `le-connection-abort-by-local`, then later connection recovery and user confirmation. BlueZ reason 3 is not reinterpreted as an HCI reason code; later Connected state does not prove the earlier CLI succeeded. Stable/automatic reconnect and persistent bond across boot remain NOT VERIFIED.
- **Visible restore R2:** `exit-visible-r2-final-resumed.log`, its archived copy and paired RC files record client/Gamescope RC=0, fbcon 1080×2160@60 active/enabled, blank=0, and `AUTO_VISIBLE_RESTORE_TECHNICAL_PASS`; the user confirmed seeing the automatic green `N11 AUTO DISPLAY RESTORED` text. This is a current-boot scoped pass; another independent boot is pending. The same log reports `KD_TEXT=0 KD_GRAPHICS=1`; do not claim VT text mode or infer `KD_GRAPHICS` as root cause. Keep earlier R1 plain marker, manual green-text recovery, and R2 automatic marker distinct.
- **Gamescope candidate:** tested candidate SHA-256 `c309af17e1cd444d20fe3a6839fdda0eae680a08c13ad0bf5e58c741fa5ba546`; it adjusts DRM-fd/RMFB and seatd dispatch/close ordering for the tested completion path. It does not contain the session-active listener source fix or initialization-failure path coverage. Do not generalize to all Gamescope teardown cases.
- **Codex continuity incident:** `codex-compaction-diagnostic-r1.json` is filtered WARN evidence of repeated ContextLimit/remote compaction stream failures (`error decoding response body`) and retries. No user input, credentials or passwords were exported. Current conversation is usable; permanent fix, proxy causality and definitive Codex root cause remain unknown. No proxy/model/threshold/config/history database changes or Codex/WSL/NFS/phone restart were made for this incident. Use the checkpoint and durable artifacts to resume a long blocked conversation; retain history and do not repeat device actions as a tooling workaround.
- **Integrity/privacy:** `RESUMED_MANIFEST_R2_20261003.json` six listed hashes verified 6/6; `resumed-evidence-r2.tar.gz` phone/host hashes match. The archive record excludes bond keys, passwords, typed text and raw HCI input; pairing CLI observations include nearby BLE devices, so keep the archive internal and do not publish it wholesale. No sensitive contents are copied into this index.
- **Unchanged authority and exclusions:** N5C remains the authoritative reproducible minimal systemd baseline; frozen B6 image/kernel remain unchanged; runs were RAM-only with read-only NFS root and no internal-storage write. Steam Input, all SDL mappings, stable reconnect, persistent bond, all keys, audio/ADSP, RTC alarm, suspend/resume, battery/thermal, persistent installation, full Gaming Mode and production readiness remain unverified/incomplete.

## N11 — AULA same-boot controlled reconnect and input lifecycle (2026-10-04)

- **Authoritative detailed record:** [AULA R3/R4 record](N11_AULA_RECONNECT_R3_R4.md) is frozen by `artifacts/N11-INPUT-CROSSBOOT-R1/AULA_RECONNECT_R4_MANIFEST.json`; this index update does not edit that file or its manifest. The timeline/mainline addendum is N11 cross-boot input/Gamescope merge（本地归档）.
- **Direct evidence pointers:** sanitized archive members are under `artifacts/N11-INPUT-CROSSBOOT-R1/aula-reconnect-r3-r4-evidence/{n11-aula-reconnect-r3,n11-aula-reconnect-r4,n11-keyboard-r1}`. Host-side R4 records include `aula-reconnect-monitor-r4.sh`, `reconnect-completion-final-r4.log`, `reconnect-app-final-r4-final.log`, and `reconnect-health-r4b.log`; user visual confirmation is preserved in the contemporaneous running journal. Keep the raw Bluetooth capture/archive restricted; this index does not reproduce non-target device identifiers.
- **R3 retained negative evidence:** the early marker `SAME_BOOT_TWO_RECONNECTS_60S_EACH_PASS` records sampling-window completion only. The retained CLI includes `le-connection-abort-by-local` and transient Connected state changes that a 5-second sampler did not capture. `keys-reconnect-r3` lasted 120 s but recorded 0 presses / 0 releases, client RC=0 and Gamescope RC=0; user reported no response. Classify this application run as **FAIL**, not PASS.
- **Input classification lifecycle:** bounded `udevd` had expired; the recreated AULA keyboard event node lacked `ID_INPUT_KEYBOARD=1` while BlueZ reported Connected=yes. After restoring bounded udev and reclassifying only the actual AULA input nodes, the same app path recorded 64 presses / 64 releases over 120 s with client/Gamescope RC=0 and user-confirmed response. This supports an association between input classification lifecycle and the no-input observation; it does not identify the Bluetooth abort's cause or prove a unique cause.
- **R4 controlled reconnect:** connect was gated on all three completed-disconnect observations (CLI success, Connected=no, old HID node gone); each connect also required `Connection successful`, and any failed connect/disconnect disqualified the round. R4 monitor SHA-256 `ee468c35e6df0ea63ee74829b4064c7b652f8e67ce0f0850f39bf8730ecf40eb`; same B6 boot ID `00000000-0000-4000-8000-000000000006`; 3 successful connections (initial + 2 reconnects), 2 successful disconnects, 0 failed connects, two approximately 60 s post-reconnect holds. Since bounded BlueZ was refreshed before R4, this was not a strict single-variable causal A/B and does not prove the wait gate was the sole fix.
- **HCI scope:** two target Disconnect Complete events had Status Success (0x00), Reason Local Host (0x16), followed by two LE Enhanced Connection Complete successes. MGMT reason 0x02 and HCI reason 0x16 are different namespaces. Initial connection's full HCI sequence may predate capture. Only the whitelist summary is used; no ACL/ATT/HID payload, keys, passkey, password or typed text is reproduced.
- **Final application test:** `keys-reconnect-r4-final` ran 120 s after `KEYMAP_READY`, counted 65 presses / 65 releases, client RC=0, Gamescope RC=0, marker `POST_RECONNECT_APP_AND_EXIT_PASS`; user confirmed visible response (“画面响应正常”). This proves the tested post-reconnect application path and clean tested exit only.
- **Integrity and boundary:** evidence archive `artifacts/N11-INPUT-CROSSBOOT-R1/aula-reconnect-r3-r4-evidence.tar.gz`, SHA-256 `03473c670ab7753f0b23b902d3a28b2fd1dd854001979f8a313f64451f55c8fc`, phone/host MATCH, 20 explicit public files. Seven of eight entries in `AULA_RECONNECT_R4_MANIFEST.json` matched during this audit; the unrelated pinned `N11-TEARDOWN-CROSSBOOT-R2/ARTIFACT_REVIEW.md` entry did not. Neither file was changed or silently rehashed. Automatic reconnect, power-cycle/sleep-wake reconnect, long-term RF stability, persistent bond across boot, all BlueZ failure paths and initial post-pair disconnect root cause remain NOT VERIFIED/UNRESOLVED.
- **Safety and acceptance rule:** this was a documentation-only merge; no phone/rootfs persistent write or device action was performed. Application-input PASS requires positive input counts, event consistency (keyboard presses > 0, releases > 0, equality), plus visible response when required; RC=0 alone is insufficient. N5C/B6 authority remains unchanged. The KD erratum is respected; Codex compaction remains tooling-only. Next mainline task is `artifacts/N11-TEARDOWN-CROSSBOOT-R2` second independent RAM-boot automatic visible restore reproduction.

## N12 — ADSP QRTR dependency correction and independent-boot reproduction (2026-10-04)

This section supersedes earlier ADSP-not-booted/next-probe snapshots without rewriting them. N11 input/normal-teardown closeout is already accepted in CURRENT_BASELINE and the N11 mainline merge addendum.

- **Detailed handoff:** [N12 ADSP reproducible startup](N12_ADSP_REPRODUCIBLE_HANDOFF_20261004.md). Closure manifest（本地归档） rechecked 13/13; second-run final result（本地归档）. Acceptance: CROSS-BOOT SCOPED PASS for the reviewed QRTR-before-PAS + exact-cleanup flow only.
- **Negative evidence:** [first-probe report](N12_ADSP_FIRST_PROBE_20261004.md), `artifacts/N12-ADSP-R1-20261004/{adsp-once.log,adsp-first-failure.log,phone-first-failure.tar.gz}`; archive SHA-256 `7b5a1ba23d47742cc7a784df481190901a6b824639e9effaaca7f666c1d66cab`. QMI handle initialization failed and remoteproc was released; insmod=0 was not accepted as startup success.
- **R2 evidence:** `artifacts/N12-ADSP-QRTR-R2-20261004/{qrtr-once.log,adsp-once.log,firmware-cleanup-exact.log,final-health-export.log,phone-pass-evidence.tar.gz}`; archive SHA-256 `63f93c47e2de44f334258e6504ea3a21822f87db6fae4f32491cc840a1678929`, host/phone matched, 20 safe members. Boot `00000000-0000-4000-8000-000000000007`; ADSP up at uptime126.120694; hold232.58–292.87; final340.08 running.
- **R3 independent evidence:** same-named logs/archive under `artifacts/N12-ADSP-QRTR-CROSSBOOT-R3-20261004/`; archive SHA-256 `97c202ff54e691bd600abda2c8ccbd8d523f792d3b86393929f556a51998b100`, host/phone matched, 20 safe members. Boot `00000000-0000-4000-8000-000000000008`; ADSP up124.847143; hold158.58–218.87; final291.98 running. Both runs verify actual name/firmware/state, genuine script RC, thirteen running samples, final exact firmware-path comparison, and measured block-stat deltas; no ADSP crash/Oops matched the bounded reviewed logs.
- **Artifact identity:** ADSP-only image SHA-256 `b1f3083629d6558db1410025300e838c9284a9c289996f51c40b4fd4853bb77c`; QRTR core bundle `ec95d7d3112b0cf6720e9204c25e0d082b0b0a1707e5e336e26f52fb52bdf81c`; QRTR review（本地归档）; parent ABI audit（本地归档）. Exact artifact and script hashes are in the handoff. Provider audit is not module-signature/MODVERSIONS verification; copied build config's sole UHID difference and generated-file cleanup history remain recorded.
- **Limits / integrity:** old probe cleanup alone is not exact restoration; its newline mismatch and supplemental exact cleanup are both retained. CDSP offline/missing firmware is not accepted. No Q6 service, sound card, DAI, speaker, stress, crash-recovery or suspend/resume PASS. N11 manifest 9/9 and historical AULA 7/8 discrepancy remain; no frozen evidence or prior manifest was changed. Documentation-only synchronization, no device/NFS operation, no credentials or input payload recorded.


## N13 — QRTR-SMD / IPCRTR, APR still absent (2026-10-04)

[N13 checkpoint](N13_QRTR_TRANSPORT_CHECKPOINT_20261004.md) records boot 00000000-0000-4000-8000-000000000008, real insmod RC=0 and exact RPMSG driver binding, ten empty APR samples, final running ADSP, unchanged empty firmware path and measured zero block deltas. Phone archive（本地归档） SHA256 1d5fb0097c7ed51746eecc704bfddabec410f6d94631618a04bc9dd078abaad7 matches host/phone; eight safe regular members. Module review（本地归档） and ABI audit preserve the copied-output build-path caveat. New corrected Q6 script remains unexecuted because APR prerequisite is absent. No mapper/Q6/card/speaker PASS. [Documentation review/addendum](DOCUMENT_REVIEW_ADDENDUM_20261004.md) preserves earlier failures, superseded snapshots and the known AULA manifest mismatch.


## N14 — mapper publishes APR; Q6/DAI registration (2026-10-04)

[N14 result](N14_PD_MAPPER_Q6_DAI_RESULT_20261004.md) preserves the N13 empty-APR precondition and two separately reviewed runtime changes. Validation（本地归档） checks mapper binding, four required service nodes, 14 insertion successes, four real APR bindings, three platform bindings plus exact OF-identity health check, 13 samples/60.41 s, firmware-path empty, unchanged taint and measured zero block deltas. Phone evidence（本地归档）, SHA256 91978442bb2e1def44ef81ec9103011de46b6d044574de9f0ea83f922ff7052d, host/phone MATCH, 21 safe regular members. No Q6 PCM/card/speaker/cross-boot/stress/resume PASS. Explicit build source/output/MO fixes and prior Makefile side effects are disclosed.


## N15 — machine card and PCM frontend registration (2026-10-04)

[N15 result](N15_Q6_MM1_PCM_CARD_RESULT_20261004.md), static execution review（本地归档）, root independent FDT/boot check（本地归档） and live validation（本地归档） support single-boot CPU-only frontend registration. Phone archive（本地归档） SHA256 3082b949414888228c95a27b374143d9e0bfd9796622fcb8f0a0215c6ee7cc3d matches host/phone, 34 safe regular files. Boot 00000000-0000-4000-8000-00000000000a; six machine-addon inserts, exact msm-snd-sdm845 backlink/model/MM1 PCM nodes, 13 samples/60.66 s. Preserve host-tool failures and stale Q6 description corrections in the report. No playback/speaker acceptance; changed-DT transport reproduction is not identical-image cross-boot acceptance.


## 2026-10-04 N17 controller PASS / N18 host-only readiness / device pause

[N17 SLIMbus NGD](N17_SLIMBUS_NGD_RESULT_20261004.md) completed a fresh RAM boot on the unchanged N15 candidate (boot ID `00000000-0000-4000-8000-000000000001`): first NGD insertion settled with RC0, parent/child drivers bound, master capability received and controller registered. Thirteen hold samples over 60.34 seconds retained ADSP/controller readiness, exact firmware-path cleanup and measured zero non-time block-counter deltas. The fetched 29-file evidence archive was independently hash/safety/identity/log-diff checked on the host. **SINGLE-BOOT SCOPED CONTROLLER PASS**, not physical WCD response or speaker PASS. The two SLIMbus entries are static DT objects and remain unbound to WCD. This boot did not load Q6/machine-card modules; N15 card registration is an earlier boot result. The ABL charger-mode cmdline difference and pre-execution BAM guard correction are disclosed in the report.

[N18 WCD934x host readiness](N18_WCD934X_HOST_READINESS_20261004.md): isolated regmap-slimbus/WCD934x MFD modules and two-file package passed ELF/vermagic/import-provider/hash checks, with actual exports independently checked. **HOST STATIC PASS / DEVICE NOT RUN**. No codec function driver, SoundWire function driver, PCM stream or speaker output has been tested. MFD probe has rail/reset/register effects and needs a separate reviewed device experiment; module binding alone is insufficient acceptance.

**Current scope is HOST ONLY.** The user paused device work and wants to use the phone. No phone/serial/Fastboot/network-service operations occurred during the resumed host-only checks. Last device state is a historical observation, not a new availability check; Android was not automatically restored. Resume device testing only after the user restores that scope and the actual state/artifact gates are rechecked. See [pause handoff](AUDIO_HOST_ONLY_PAUSE_HANDOFF_20261004.md). This entry supersedes older next-task/current-state wording without rewriting frozen historical evidence. N5C and prior scoped acceptance remain unchanged; speaker, power, FEX, Steam and Proton remain open.


## 2026-10-04 N18 WCD934x MFD live scoped PASS — device scope resumed

The user restored Fastboot readiness after host-only pause. The unchanged N15 RAM image passed fresh N5C on boot `00000000-0000-4000-8000-00000000000b`. QRTR/ADSP/SMD/mapper/NGD prerequisites and 60.33-second hold passed; together with N17 this supports **two-independent-boot scoped NGD controller reproduction**. No Q6/machine-card was loaded in this boot.

**N18 SINGLE-BOOT SCOPED WCD934x MFD PASS:** first dependency-ordered regmap-slimbus/WCD MFD insertion returned 0, physical chip-ID registers reported major `0x108`, minor `0x1`, and all three MFD children were created and remained unbound over thirteen samples/60.43 seconds. ADSP/controller/MFD health, exact firmware cleanup, no failed units and measured zero non-time block deltas held. Two GPIO/SoundWire child `DMA mask not set` warnings remain disclosed; function drivers/DMA/playback are not accepted. Evidence archive SHA256 `1d495d68161abdfdbb2fad745199121a04d43c8c6cbe56015becab4ea720fc78`, 51 ordinary whitelist files, phone/host hashes matched and host validator passed.

The read-only observer measured both clients DOWN/invalid before MFD. Source tracing showed initial NGD AWAKE flow does not query DT client addresses; standard WCD reset/probe precedes the first query. The original offline recommendation requiring a cached address before probe was revised with a separate root disposition, preserving its rationale and original review. The conditional cached-UP/late-binding callback concern is not demonstrated in this boot and remains unpatched. Host helper errors (image filename, stale LASTEXITCODE, old fixed boot ID and an unfinished hold read) are retained separately from device root cause.

See [N18 complete live report](N18_WCD934X_MFD_LIVE_RESULT_20261004.md). This supersedes older host-only/current-device-not-run statements as the latest completed experiment; those documents remain historical snapshots. WCD cross-boot, codec/backend, actual speaker, power/suspend, FEX/Steam/Proton are still open. Next is offline functional codec/SoundWire and board backend review, then one separately reviewed layer. Retain modules until reboot; no same-boot unload/retry. The latest observed device was this RAM Linux session, not Android restored. N5C authority is unchanged. Earlier closure manifests including mainline files remain dated snapshots; this append has before-bytes/diffs and a new successor closure rather than rehashing their history.


## 2026-10-04 N19 WCD934x codec registration scoped PASS

On the unchanged N15 RAM image, continuing N18 boot `00000000-0000-4000-8000-00000000000b`, first dependency-ordered codec loading registered `wcd934x-codec.0.auto` and seven WCD DAIs. Cached IFD/MFD clients are UP with valid addresses 0xce/0xcf; new software MCLK registration was observed. Thirteen samples over 60.66 seconds retained ADSP/codec readiness, firmware-path newline, no failed units and measured zero non-time block deltas. Evidence archive `04f6fa4da6d3205b1db0f4be3f7bbf55e036a219f29546e06413008b0e6d11de`, 51 ordinary whitelisted files, independently hash/safety/result checked. **SINGLE-BOOT SCOPED REGISTRATION PASS**, not card component initialization, backend/PCM or speaker PASS. Current boot has no sound card/Q6 machine drivers; prior N15 card evidence remains historical, not current presence. GPIO/SoundWire controller children remain unbound; MBHC threshold warning remains.

Historical unpacked ALSA core hash mismatch was preserved, and exact original archived core recovered to a new artifact before loading; original manifests were not rewritten. WSL/NFS lifecycle interruption recovered with keepalive, without codec insertion during the interruption. Prepared build config differs frozen config solely UHID=m, disclosed; runtime kernel unchanged. See [N19 full report](N19_WCD934X_CODEC_RESULT_20261004.md) and `artifacts/N19-WCD934X-CODEC-R1-20261004/LIVE_RESULT_VALIDATION.json`.

Next: offline minimal TAS2559/QUATERNARY_MI2S_RX speaker backend candidate, pinned source/firmware/format/clock/power review, then separately reviewed fresh RAM boot. New fixed upstream source provides DAI0/ASI1 bridge; it supersedes earlier broad no-bridge wording, not local playback acceptance. Do not reuse UltrasoundPower GPIO31/32 for speaker power. Codec cross-boot, physical output, power/suspend, FEX/Steam/Proton remain open. Current phone stays RAM Linux; no Android restore or persistent operation performed.

### N20 2026-10-04 实测增量（保留此前历史）

电池FG-only新RAM boot `00000000-0000-4000-8000-00000000000c`：13次/60.25s遥测 SCOPED PASS；第二独立boot RTC +45s唤醒、success0→1/fail0、USB恢复 SCOPED PASS（DT含FG，非相同镜像复现）。47文件归档验证完成。CPU thermal cooling-map 缺失已定位，修正候选仅HOST完成、尚未实测。完整功耗/充电/图形会话suspend仍未完成。

同boot Arch RO NFS/systemd下，FEX x86_64+i386 static/dynamic libc以及FEXBash guest child exec均实际RC=0，无binfmt注册；单boot CPU转译 SCOPED PASS。Steam/Proton/guest Vulkan仍NOT VERIFIED。详见 `docs/N20_FEX_TARGET_RESULT_20261004.md` 和 `docs/N20_POWER_COMPAT_PROGRESS_20261004.md`。当前下一实验为thermal-onlyRAM镜像；不要引用N19或N11的boot ID作为当前运行时证据。
### N20 thermal runtime 收尾与恢复授权（2026-10-05）

8 CPU区16条cooling绑定已实际出现。CPU0 synthetic92°C QoS上限下降并恢复；CPU4 request被接受但可见上限未降，严格gate失败且恢复，保留未解决。Runtime CLI通过8区90/95→70/80→90/95°C、visibility flag show/hide、隐藏保留策略、越界拒绝；critical110°C不改。实际图形控件未接入、systemd unit仅模板、重启持久配置未实现。Host10项含共享锁/commit后TERM回滚检查通过，不能代替真机异常路径验收。

22文件thermal归档SHA256 `8ab2e914766baec857e5dde801f5ba638cb337b6339fd18fb8fd170bd21048ab` 已安全校验/解包；UFS六设备统计全零增量、new dmesg无fatal。详见 `docs/N20_PAUSE_HANDOFF_20261005.md` 与 `artifacts/N20-POWER-COMPAT-R1-20261004/THERMAL_RUNTIME_LIVE_VALIDATION.json`。用户随后确认Fastboot，要求收尾后继续；下一实验使用新目录，不覆盖N20冻结证据。全历史文档补充审查仍待完成，Steam/Proton仍未运行。
### N21 2026-10-05：CPU4 第二档与 Arch/systemd 温控接口 scoped PASS

同一thermal镜像新boot `00000000-0000-4000-8000-00000000000d`，CPU4合成92→93°C使state1→2、cap2649600→2553600kHz，撤销恢复state0/2649600；CPU0不变。新实测boost2803200、boost关闭，支持旧第一档neutral是boost边界行为，保留N20严格gate失败。无新kernel/DT修改。

Arch RO NFS/systemd下thermal service active/exited success0，set70/80→restart保留选择、show→hide→reload保留70/80，恢复90/95。critical110不改；RAM unit R2仅DefaultDependencies=no适配N5C sysinit被masked，初始失败保留。18文件与8文件归档安全验证、UFS非时间零增量、新dmesg无fatal。详见 `docs/N21_THERMAL_SYSTEM_RESULT_20261005.md`。

仍未完成图形控件、跨boot持久配置、真实热负载/功耗标定、异常退出/完整会话resume。用户已恢复继续开发；下一阶段FEX GPU forwarding，Steam/Proton未运行。不覆盖N20冻结清单。

## N22 — 2026-10-05 FEX GPU compute scoped PASS

See [N22 result](N22_FEX_GPU_COMPUTE_HANDOFF_20261005.md). Same boot FEX x86_64 guest Mesa26.1.6/Turnip→A630 compute produced 256/256 correct outputs and RC0, with explicit guest ICD and mapped x86_64 driver. Native ARM64 Mesa26.2.3 control also passed. This is guest-driver execution, not native Vulkan thunk acceptance. WSI/Steam/Proton remain untested; two compute runs are same boot. Final evidence R3 SHA c8623988f72f26289a2883e1bf18e8c772170450f27e79b984d1c6fba98e454a; exact firmware-path restore and zero UFS non-time delta verified. N21 frozen manifest90files PASS.


## N23 — 2026-10-05 FEX Wayland WSI software result / visual pending

[N23 handoff](N23_FEX_VULKAN_WSI_HANDOFF_20261005.md): FEX x86_64 guest Turnip vkcube-wayland requested 1080×2160, ran without WAYLAND_DEBUG with a 3600-frame limit, and returned 0. Native Weston FD630 drives DSI-1 at 60 Hz. The protocol diagnostic recorded 1136 presented callbacks and intentionally ended with timeout RC124.

The user's 540×1080 feedback was “not fullscreen”; final fullscreen visual confirmation is pending. An older Weston SIGSEGV and full-client RC134 are retained, so session reuse/crash stability remains open. Same boot only; FEX inside Gamescope, Steam and Proton were not tested. Evidence SHA256 `0b6c6f2ed4d181101249f03295f046492e6e6ef15e63145a3a36cad3cdd7d6ff`; UFS non-time delta 0 and firmware search path restored.

## N23 visual closeout — 2026-10-05

Supersedes the earlier N23 fullscreen-visual pending status: user confirmed “全屏，立方体正常旋转” during the new same-boot 1080×2160 no-debug FEX x86_64 Vulkan run. Client RC0, guest Turnip/Wayland maps, native Weston FD630/DSI-1 mode and owned normal teardown are verified. Firmware search path restored; UFS non-time delta0; failed units0; no new kernel fatal or compositor crash in this run. The older Weston SIGSEGV remains unresolved. No cross-boot, FEX-inside-Gamescope, Steam or Proton claim.

See [N23 fullscreen closeout](N23_FEX_FULLSCREEN_CLOSEOUT_20261005.md). Evidence SHA256 `ed0e6497eb7cbf1ceda2f34a3663e1867b8d3e8da50c05e2c98703456c8756a0`.

## N24 增量 — 2026-10-05：FEX Vulkan → direct DRM Gamescope

软件路径 scoped PASS：guest x86_64 Turnip → gamescope-0 → ARM64 Gamescope → card0 → DSI-1 1080×2160@60；client/Gamescope/outer RC=0。实体全屏确认仍 pending，不能替代 N23 已确认的 Weston 全屏结论。本次 WLR_LIBINPUT_NO_DEVICES=1，explicit-sync 宣告关闭，未验输入。自动恢复文字 gate 因 debugfs 未挂载失败；随后读取确认 fbcon active、blank=0，并单独写恢复文字。保留首次无输入初始化 abort。

详见 [N24 阶段报告](N24_FEX_GAMESCOPE_HANDOFF_20261005.md)，证据 artifacts/N24-FEX-GAMESCOPE-R1-20261005；phone archive SHA256 1a820f31b0f2be729c10422758a2cae3ba2c4cb365ced06673ed44464672999d。下一步接收用户视觉确认，并前置 debugfs 检查后复验自动可见恢复；不宣称 Steam/Proton 已运行。
## N24 R3 独立启动复验 — 2026-10-05

FEX Vulkan → direct DRM Gamescope 软件路径在第二 boot（00000000-0000-4000-8000-00000000000e）PASS，client/Gamescope/outer 均 0；前置 debugfs 检查后自动 blank 4→0、fbcon 恢复 marker 通过。无输入模式、explicit-sync 兼容设置仍保留。用户实体全屏与恢复文字观察 pending，不能提前记为 physical PASS。详见 [R3 复验报告](N24_FEX_GAMESCOPE_R3_REPRODUCTION_20261005.md)。证据 SHA256：7e885b7c5425a957d163d4ee65e34068a1e26b7840b6c3eb1a67506075167820。
## N24 最终验收 — 2026-10-05：SCOPED PASS

FEX x86_64 Vulkan → gamescope-0 → ARM64 Gamescope direct DRM → DSI-1 1080×2160@60 实体全屏 PASS。R4 用户确认「全屏，立方体正常旋转」，正常退出后确认「能看到绿色恢复文字」。client/Gamescope/outer RC=0，自动 fbcon 可见恢复、固件路径恢复、无残留、failed units 0、UFS 计数差 0。关闭前述 physical confirmation pending。

软件执行跨两个 boot 复现；视觉及此 FEX 入口自动可见恢复仅第二 boot 完成，不扩大为双 boot physical PASS。保留关闭 explicit-sync、无输入设备模式及其他 scope 限制；Steam/Proton 尚未验收。

详见 [N24 完成报告](N24_FEX_GAMESCOPE_CLOSEOUT_20261005.md)。R4 evidence SHA256：510db2d45e2ac5433eb9a95dfb4b08b8e2015cb8e6293f22076eb680215d9bfc。
## N25 电源、保电与音频推进 — 2026-10-05（进行中）

当前 Steam updater 安装结束，client=42、Gamescope/outer=0；Steam UI 未验收。真实温控负载记录 CPU 峰值76.2°C及CPU4 cooling state1，范围有限。95文件checkpoint已核对设备/主机SHA256并保存，临时hosts/18892代理已撤销；充电控制仅主机构建候选，旁路和扬声器未PASS。详见 [N25执行记录](N25_POWER_AUDIO_EXECUTION_20261005.md) 和 [旁路资料核验](POLARIS_BYPASS_CHARGING_SOURCE_AUDIT_20261005.md)。

- N25 charger observe R1: artifacts/N25-CHARGER-OBSERVE-R1-20261005/LIVE_VALIDATION.json; phone-observe-evidence.tar.gz SHA5e4825c100c2d5c80f50e0ba51b77539e12d84aeb06a0deb9ce5feb2ee2e924a. Input observation only.
- N25 inhibit R1: artifacts/N25-CHARGER-INHIBIT-R1-20261005/LIVE_VALIDATION.json + LOAD_SAMPLE_SUMMARY.json; phone-evidence.tar.gz SHA799bfef9a246d5dcb3b982bec0ff09641ca187ad4304f1000a6311fd05fb6784. Initial-auto gate FAIL before charge write, plus inherited-state read-only load observation; not active inhibit transition/bypass PASS.
- N25 FG status R1 negative-load scoped PASS: artifacts/N25-FG-STATUS-R1-20261005/LIVE_VALIDATION.json; phone-evidence.tar.gz SHAd671cdd757fdf5bb41c460aff2cf8b0f8f378128f196415b141e75534f16fa15.

## R3 真机通过：独立停充控制且 USB 输入保留（限定验收）

2026-10-05，新RAM boot 00000000-0000-4000-8000-000000000011，镜像884810d3...597fdc及包ace1dbab...ae6fc4f校验通过，BusyBox语法检查通过，probe RC0。插入参数allow_hw_to_sw_inhibit=1，probe仍无充电配置写；初始CFG2 c3/CMD00/FV79/FCC28/PRE06，容量92%、温度39.3°C、USB SDP在线，满足预先冻结门槛。

仅一次inhibit-charge请求成功（write RC0、script RC0）。完整pre/post snapshot证明CHGR_CFG2 c3→03，其余CFG2位保留；CMD00、FV79、FCC28、PRE06全字节未变。属性读回auto [inhibit-charge]。六次两秒间隔观测USB online均1、charger status均Not charging；USB电流313105–331523µA、电池电流-976至-1464µA，温度始终39.3°C。初始charger status Full，故不能把此轮写成“主动充电被终止”验收。

验收SOURCE_TO_SOFTWARE_INHIBIT_SCOPED_PASS：可以在保留USB输入的情况下选择软件来源并保持充电命令关闭。没有AUTO/启充/恢复/负载测试。实用旁路的高负载维持、绝对电流校准、原硬件来源恢复、安全充电启动、跨boot保持仍NOT VERIFIED，通用自动充电窗口策略继续禁用。

完整证据phone-evidence-complete.tar.gz SHA2563e1566090936d890738796dc0fe1eb6a9ebee17054b93f7b038810117a838be9，设备/主机匹配。validate-live.py安全解包并验证全部门槛，LIVE_VALIDATION.json记录六样本；probe前到最终归档，sda–sdf六设备所有diskstat字段相同。无flash/erase/format、没有UFS写入证据。

终态明确：手机当前为纯RAM救援、充电来源software、充电命令disabled，USB在线。该PMIC配置是否跨重启保留未知，不假设RAM重启自动恢复。后续先独立审查原来源恢复/安全充电合同，再决定低功耗与负载实验、充电窗口策略；音频R3仍host候选，未部署也未实际出声。
N25 1–6完整验收推进：参见N25_ITEMS_1_TO_6_ACCEPTANCE_20261005.md。R3停充控制scoped PASS；电脑USB单CPU负载近零电流验收FAIL（电池仍参与供电）。策略26项主机测试通过，Polaris能力未开放；完整会话休眠仍未运行。新证据不可扩大为整体旁路/安全充电完成。

N25 R4新boot0635fb4d...只读保护配置scoped PASS，实际CFG2回到c3（不是所有重启恢复保证）；JEITA_EN1f，WD_CFG00。FG阈值读回0/10/45/60°C。没有启充或安全充电验收。终态详见N25_POWER_AUDIO_EXECUTION_20261005.md与R4 LIVE_VALIDATION.json。

N25 BATTID一次ADC观测scoped PASS：按driver整数公式70kΩ，OEM识别容差匹配ATL68k范围（并非电池型号/健康证明）。boot5b27c4fc...、证据685dbeff...78200bf66，未启充。当前1–6仍未全完成，详见执行记录。

R5 OV normal runtime scoped PASS: artifacts/N25-CHARGER-OV-STATUS-R5-20261005/LIVE_VALIDATION.json, boot 00000000-0000-4000-8000-000000000025, archive23604bdfdb3836f96ee1f88ed0198b4bcab2707496fc975c7d23b50c052ebaba. R6 JEITA read-only candidate reviewed and packaged, live pending; no automatic charging enable.

N25 R6 runtime archive155374e579ce1fa27852276b6ac40cfa1e30d2664cb5948d826b2473f16d356a, LIVE_VALIDATION.json and result docs/N25_CHARGER_JEITA_R6_RESULT_20261005.md; readonly observation only.

N25 fixed-policy lifecycle host R4:35 simulator tests PASS; retains owned inhibit on exit above97%. JEITA ownership audit docs/N25_JEITA_OWNERSHIP_EXIT_SAFETY_AUDIT_20261005.md; live enable blocked.

2026-10-06 localRAM candidate: docs/N25_LOCAL_RAM_ROOT_CANDIDATE_20261006.md; imagec4786131...notrun, exactrootpackage5e0bc93a...hostprepared, sevenmountfixtures and liveBBsmalltarfixturePASS; resumevalidator13testsPASS nothardware. ChargeoriginalHW preserved; bypass/99 automaticdeferred.

## Attempt02 — local RAM root population accepted, handoff pending (2026-10-06)

Boot 00000000-0000-4000-8000-000000000012, same reviewed local-root image. Exact archive transfer/hash PASS; one population RC0, read-only 3GiB tmpfs root, MemAvailable2519680kB. Critical hashes and bounded AArch64 Bash/systemd-version smoke match; PID1 still rescue init. Complete diskstats before/after identical. Complete dmesg device/host hashes match; baseline is exact prefix, no new fatal signature in delta. Early Call trace predates experiment.

D004 600-second window expired during attempted TCP evidence export; that file is empty/FAILED. Same boot recovered through D001/COM3, then paced compressed serial exported both full dmesg files with matching hashes. No new Fastboot required at this point. Root and archive tmpfs retained; no handoff or suspend executed. No charging writes or automatic99% policy enabled. Full result and limitations: artifacts/N25-LOCAL-RAM-ROOT-LIVE-R2-20261006/RESULT.md. Next gate is owned-download cleanup review followed by minimal Arch/systemd RAM-root handoff, before any full-session suspend.
## 2026-10-06: Arch RAM-root minimal systemd and awake RTC PASS (scoped)

Boot 00000000-0000-4000-8000-000000000012 retained. Exact owned download tmpfs normally unmounted, root remained3GiB-capped ro tmpfs. PID1 switched to Arch Bash then systemd using N5C-derived masked minimal runtime; tty service and USB network active, NFailedUnits0, no NFS mounts, six UFS read/write/discard deltas0. Available memory~3.2GiB. ARCH_RAM_ROOT_MINIMAL_SYSTEMD_SCOPED_PASS.

One exact-ABI RTC module insertion RC0; rtc0 wakeup enabled. One +10s awake alarm delivered CPU IRQ0->1 and auto-cleared, RTC counter advanced12s. RTC_REGISTRATION_AWAKE_ALARM_SCOPED_PASS. Initial script incorrectly included hardware IRQ identifier in absolute sum; raw before/after lines independently show0->1, future harness parser corrected. RTC probe hctosys reset system clock to1970; relative counter proven, accurate date not proven.

Full-session suspend remains NOT RUN: restore graphics/input on this local-root session, add reviewed battery telemetry and mandatory validation runtime (python3 currently absent), then establish physical recovery readiness before arming. No charging controls/bypass/99% policy enabled. Full evidence and continuation contract: artifacts/N25-LOCAL-SYSTEMD-R1-20261006/RESULT.md. Frozen N5C/N24 baselines untouched.

## 2026-10-06 R3 最新记录

最新R5：实际结果（本地归档），无休眠导出SCOPED PASS；boot74a5d776...、archive15776B/SHA35bc3c42...36c1c0a、15安全成员、最终unit与listenerRC0。只修采集path，未休眠。正式范围和验收表见[N25 1～12路线](N25_STAGE_1_TO_12_ROUTE_20261006.md)。

最新续接：R4实际结果（本地归档），boot 00000000-0000-4000-8000-000000000014。独立采集smoke scoped PASS；阶段archive31e6c6d3...098a2已完整导出。后续休眠结果HOLD：TCP拒绝、串口无结果，root exporter路径集成错误已明确，不能归为硬件失败。旧R3照片结论仍作为历史证据保留。

R4用户照片及放大图已保存同目录：PM entry→exit约1.11秒，main exit2/INVALIDARGUMENT、control exit25、result exit-code。完整图SHA256089520b0...aa6ca45，放大图affdc662...b03d9ee。纠正“实际是否休眠未知/出口可能未执行”：现在已证明流程进入返回及hook失败；具体失败节点和wake source仍未知。下一候选artifacts/N25-EXPORT-PATH-R5-20261006只有主机路径contract PASS，尚未设备部署。

后续实体照片 `artifacts/N25-LOCAL-RAM-ROOT-R3-20261006/user-console-after-suspend.jpg` 显示 PM suspend entry→exit约1.14秒、n5b-tty.service正常退出；随后主机ping可达。状态更正：提前返回且TTY服务退出，非60秒RTC唤醒PASS；内部capture仍不可用。详见R3 RESULT.md照片增量。

R3阶段结果（本地归档）：boot 00000000-0000-4000-8000-000000000013，Arch RAM-root systemd/FG-only/awake RTC/设备验证器fixture scoped PASS。阶段archive SHA256 88b86316f62da9a678080e27313af0710e727ca0b50fb2ab13089ff8c1289065。Minimal suspend R2后台启动后通信未恢复，HOLD；无设备完成结果，无实际resume PASS。用户观察控制台，不能区分旧画面与成功恢复。R2脚本SHA256 3ed834f6d48c5f4c1f37a3430b4c45d51ebb640152f7166adbda8a4584b08265；主机启动/超时/被动接收证据均在同一R3目录。完整会话suspend未运行。

## 2026-10-06 R6 最新证据与历史结论更正

真实休眠后完整证据已导出并通过长度/hash/boot/安全解包检查。success 0→1、fail 0、RTC IRQ 1→2、RTC经过61秒、uptime经过61.47秒，支持一次约60秒RTC自动唤醒。原harness因将动态温度误当固定type而退出1；修正后的host validator仍HOLD于输入online证据缺失，不宣称完整电源/图形会话PASS。

**历史更正：此前R3/R4仅凭printk约1.1秒差认定EARLY_SUSPEND_RETURN不成立，撤回该分类。** frozen printk/sched_clock不包含完整休眠时长；旧boot缺少RTC/uptime完整日志，仍未验收。原失败记录保留。

当前续接以 [R6实际证据与验收修正](N25_R6_RESUME_EVIDENCE_REVIEW_20261006.md) 为准。原硬件充电保留，旁路预留、自动策略关闭。Steam、Steam Input、Proton与Gaming Mode正式开始准备，未真实上屏验收。

## 本轮后续候选产物

音频probe-only候选已完成离线DT身份核对、TAS-only overlay及新模块构建：模块dc2ab87323f92b4ee03dc84a7f282751802db65d3590ff0f8cc162f1427464ed，精确接受core126388e0253b3f99e49ebe978d47aa3452d6a06b8d43151b714a09e28c51b9d8，32项imports闭包通过；未加载/未播放。reset/供电/firmware合同未闭合，runtime HOLD。见 artifacts/N25-AUDIO-STAGE7-PROBE-R1-20261006/PROBE_CANDIDATE.md。

Steam独立host HOME已复制并哈希，13468文件；未改exports或运行客户端。部署纠正：历史/run/n25-user是RW NFS子挂载，Steam树2.2G不是全部tmpfs占用。候选入口、checksum与NFS根/HOME正负fixture通过；未验收手机当前内存、Steam UI或退出。见 artifacts/N25-STEAM-READINESS-R2-20261006/R6_HOST_PREPARATION.md。

第8～11项已形成具体验收合同和移植接口设计，见 docs/N25_STEAM_GAMING_STAGES_8_TO_11_20261006.md。第9～11项尚无Steam/Proton/Overlay运行证据。手机需人工重新Fastboot后才能进入独立图形/Steam测试；本轮不再次休眠，不执行未知安全的功放probe。
# 2026-10-06：N26 CPU 低温初筛暂停

用户暂停设备测试后完成收尾：25个完整10秒case（小核18、大核7），1个大核1459.2MHz用户中断case。长期性能模式未验收；接口合同与默认禁用profile已预留。

- 报告：`docs/N26_CPU_PERFORMANCE_PAUSE_REPORT_20261006.md`
- 接口：`docs/CPU_PERFORMANCE_CONTROL_INTERFACE.md`
- 原始归档：`artifacts/N26-CPU-PERFORMANCE-R1-20261006/evidence-final.tar.gz`
- 归档SHA256：`355b66549abe0b8b4082e5d9523385a235387d97b8b6b2ae0c1a0e7282c8d112`
- 验证与分析：同目录`evidence-verification.json`、`analysis-results.json`
- 停止与恢复：同目录`pause-quiescence.log`

## 2026-10-06 N26续测与N27 Steam R1

- N26报告：`docs/N26_CPU_CONTINUATION_REPORT_20261006.md`；R2包10350字节，SHA256 `7d6739638568b0385631030a3e8decbc932b44f2a5d3d820d82219966b1350be`，四个MEASURED、一项thermal HOLD。
- N27报告：`docs/N27_STEAM_BOOTSTRAP_R1_RESULT_20261006.md`；`artifacts/N27-STEAM-BOOTSTRAP-R1-20261006/evidence.tar` 143360字节，SHA256 `daeebae639cc7b3dc0de90d0d87d938daadc103f67d72258e34d3fa25d785e3e`，37成员安全导出核验。
- 非root Steam到达runtime setup，50.1°C停止，无UI PASS。Gamescope forced stop断言134，fbcon恢复用户确认。Stage9/10/11与持久安装未运行。
- 独立Runtime host候选、代理与移植架构详见N27目录和文档；不能将host准备误记为设备完成。

## 2026-10-07 N27 R2

- `docs/N27_STEAM_EXECUTION_HANDOFF_20261007.md`：主机Runtime pins准备、手机fastpath、50.1°C HOLD，Stage8未PASS。
- R2设备证据153600字节，38成员，SHA256 `d5e64896cff2b1576252ce12e22ca32abefddf3eeecf4c436c1db2eca5cb1b8d`；安全导出/解包/boot核验通过。
- 主机 `artifacts/N27-STEAM-RUNTIME-HOST-R2-20261006/HOST_RESULT.md`，setup与cleanup=0；旧失败execution-r1保留。
- 游戏目录仅用户指定路径只读审查，x86 PE32，379.8MiB；Proton、Steam Input、游戏声音/运行仍未验收。
- CPU上限/render权限恢复，NFailedUnits0，用户确认R2绿色恢复标记；18892清理，2049/keepalive保留。

## 2026-10-07 N28 独立诊断冻结

- `docs/N28_DIAGNOSTICS_HANDOFF_20261007.md`；四项真实执行，Steam UI仍未PASS。
- `artifacts/N28-DIAGNOSTICS-CLOSEOUT-20261007/evidence.tar`：204800 bytes，SHA256 `069075d956f26e5b62ce8f75802e1eb59bbe0963a4b91b760c319e814850bbf8`，113成员安全核验。
- 同目录verification/analysis与CLOSEOUT_SHA256SUMS；原日志和失败记录保留。
- `docs/N28_PROTON_SOURCE_READINESS_20261007.md`：来源准备，未下载/运行Proton或游戏。

## 2026-10-07 N29 CPU 持续测试与预算能力检查

- R1 与最低频率 R2 分别见 `docs/N29_CPU_SUSTAINED_PERFORMANCE_REPORT_20261007.md`、`docs/N29_CPU_MINIMUM_CAP_RESULT_20261007.md`；结果不构成已认证游戏性能模式。
- `artifacts/N29-CPU-SUSTAINED-R1-20261007/final.tar`：2426880 bytes，SHA256 `580173a13fa86b7a5a1c928ff2b61ccb4ef0c2079ac67ab9b29bae53c629925c`。R1 归档，不含后续最低频率 R2。
- 同目录 `r2.tar`：3481600 bytes，SHA256 `df88c6cda1b82846c6b0dfda0e309b18b2a94fa676218f0aeef326d33046e36a`。V3 原始保护日志记录电池达到 400 deci°C 后停止，频率恢复。
- 同目录 `quota-gate.tar`：3491840 bytes，SHA256 `473656dae63782fa5ab46fa63ae26c124fb31145dc51ae77356d60860cc55631`，手机与主机一致；预算试验未进入负载。原内核未启用 CFS_BANDWIDTH，缺少 cpu.max。失败状态保存后已 reset-failed。
- `docs/CPU_SUSTAINED_BUDGET_INTERFACE.md` 为工作量预算接口设计；配置与 UI 未发布，隐藏入口不能关闭保护。
- 后续主机准备已下载 GE-Proton 与官方 Steam Runtime 4 候选包，见 `artifacts/N29-PROTON-CANDIDATE-R1-20261007/REVIEW.md` 与 `artifacts/N29-STEAMRT4-CANDIDATES-R1-20261007/REVIEW.md`。这补充 N28 来源准备记录，不表示已安装或运行 Proton、Steam Input 或游戏。

## 2026-10-07 N29 R3 独立启动与 BIG4 902 MHz 参考测试

- 新 boot ID：`00000000-0000-4000-8000-000000000004`；原冻结 RAM 镜像 SHA256 `127e2413cef6a4a14eea07b306ce579e62116f2a4f2eabf90745917c42d34379`，一次 RAM boot、一次 FG probe。未 flash 或修改充电方案。
- 报告：`docs/N29_CPU_R3_BIG902_REFERENCE_20261007.md`。平放硬桌面、有保护壳；BIG4 902400 / LITTLE 300000 kHz，900 秒完整完成，平均 3265902.222 units/s，热区最高 47.5°C、电池最高 37.5°C，case/restore 均 0。仅 CPU 参考负载，不是游戏或正式性能模式。
- `artifacts/N29-CPU-RESUME-R3-20261007/r3.tar`：2304000 bytes，SHA256 `16bef493c653a773fb70fc6f5fbfae71becb6150d93dd9cad40c1675d5c07bf4`。39 成员安全审核；核验见 `r3-verification.json`。
- 该目录 `R3_EVIDENCE_SHA256SUMS.txt` SHA256 `3ce39b1090c0097ad4f75ed36595bfdae669af52262ce820690df3ff4174937d`；第一份冻结报告/归档不包含后续 1056 MHz 对照。
- CFS 候选仍 HOLD：原配置重建在 release 元数据纠正后仍未匹配冻结镜像，见 `artifacts/N29-CFS-BANDWIDTH-CANDIDATE-R1-20261007/build-review/CONTROL-R2-DELTA-MAP.md`。没有新 CFS 真机镜像或预算负载验收。
### R3 BIG4 1056 MHz 对照收尾

- 同一 boot、相同摆放与保护壳、相同四 worker；1056000 kHz / LITTLE 300000 kHz，900 秒完整完成。平均 3823925.476 units/s（相对902提高17.09%），热区最高48.5°C、电池最高38.3°C；低温48°C目标未满足，50°C/40°C停止线未触发。case/restore均0，恢复原上限、无worker、零失败单元。
- `artifacts/N29-CPU-RESUME-R3-20261007/r3-big1056.tar`：3102720 bytes，SHA256 `c179028f621748842396079075effb20c813c676a51fdcdffbe1ec00a76475d1`，53成员安全审核，手机/UID1000 HOME/Windows一致。
- 同目录 `r3-big1056-verification.json`、`r3-big1056-comparison.json` 保存核验和计算。约155.85/900.47秒采样区间达到或超过48°C，此为按相邻采样估算，不是连续硬件温度记录。
- 下一游戏前置路线见 `docs/N29_GAME_NEXT_PROBE_PLAN_20261007.md`。SRT4有原生ARM pressure-vessel和非setuid srt-bwrap；容器与32位图形依赖仍需功能验证。未运行Steam UI、Proton或游戏。

## 2026-10-07 N30 游戏前置

UID1000 user/mount namespace、FEX双架构动态libc、官方ARM64 srt-bwrap独立隔离true均实际RC0。仅有限前置检查，不是完整SRT4、Steam或游戏验收。证据：artifacts/N30-GAME-PREFLIGHT-R1-20261007；报告：docs/N30_GAME_PREFLIGHT_RESULT_20261007.md。初探针与FEX不支持版本查询等失败记录保留。32位图形探针因host multilib缺失HOLD，未运行。


## 2026-10-16 N31 恢复与补电暂停

报告docs/N31_RESUME_AND_PAUSE_REPORT_20261016.md。新boot 00000000-0000-4000-8000-00000000002a，原镜像一次RAM boot、一次原NFS mount（代理恢复后异步成功）、一次systemd handoff与FG probe。SOC4%按低电量门停止，用户暂停。artifacts/N31-SRT-FEX-HANDOFF-R1-20261016/evidence.tar 686080bytes、SHA256 df53b87824db669d0031508c91ebdde0c9e90b4101ba454a7a89d5203505940f，15成员安全核验；无FEX/GPU/Steam/游戏负载。HOST i386枚举probe构建成功但未执行，binary SHA8601316f9aef25f562b92acd9014d6530f8eafe1c9a8216e91fb9100ec8ec77d。完整容器未验收。


## 2026-10-17 N32 电量门

新boot 00000000-0000-4000-8000-00000000002b，单次RAM boot/NFS/FG，systemd健康通过。SOC7%触发min25门，未执行负载。报告docs/N32_BATTERY_GATE_RESULT_20261017.md；evidence.tar 686080bytes SHAaf729f97aeb5af08c24dec1ba18b35de643e96e9d7eda877849d962771bcf585，13成员安全核验。
## 2026-10-30 计划更新（无新增真机验收）

`docs/PROJECT_ROADMAP_20261030.md`：供电门 → i386 Vulkan → Steam UI与SRT4/FEX两条支线 → Steam Input/音频 → Touhou → 真实负载电源与会话 → Gaming Mode → 经确认的持久化。新增计划引用N32已保存的匹配版本Valve协议审查；不改变N32低电量HOLD，不启动设备、下载、构建或自动任务。


## 2026-11-01 N33 i386 Vulkan硬件计算

- 报告：docs/N33_I386_VULKAN_HANDOFF_20261101.md；用户默认策略：docs/DEFAULT_POLICY.md。
- 新boot4a905bfa-ba24-4f96-92cb-9e40d23e3032，单次冻结RAM boot与N5C复现，初始SOC35%。forwarding gate先拦住缺listener，重建同一规则后首次mount通过；不等同N31异步恢复。
- enumR1固件ENOENT失败保留，R2识别A630；computeR1guard触发值缺失保留，R2raw58200mC停止；R3只改BIGmax902400，256项回读匹配、fence完成、程序/恢复0，记录最高44.1°C。单启动短时scoped PASS，无WSI/Steam/游戏验收。
- artifacts/N33-RESUME-R1-20261101/evidence.tar：1341440bytes，SHA256 4ec76e2fe8081f3773bae9562ac569f4e3422142fbb0bab3477a7277f23aded8，119成员安全解包；device-analysis.json/verification记录案例及边界。后加只读默认策略验收日志单独保存。
- HOST i386 compute编译binarySHA9eec11fb4dbe918a3c068d73fd9d159ac183917c6d9548a9eae2698777260fae。原source/SPIRV字节未改、旧sysroot未改。guest实际Mesa26.1.6、非nativeVulkan thunk。
- 新通用只读tools/host/audit_graphics_provider.py支持driver SONAME，5项测试通过、v3静态ready；静态闭包不是PV运行通过。FEX源码映射明确包→commit仍UNKNOWN，不能混配Steamhelpers。
