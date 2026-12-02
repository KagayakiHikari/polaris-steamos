# Next Conversation Handoff — 2026-10-04

## Current entry — 2026-10-05 (N22 documentation refresh)

The latest mainline additions are N21's **scoped** CPU4 two-step synthetic thermal-QoS pass and RAM-only Arch/systemd policy-service test, plus N20's single-boot FEX x86_64/i386 static and dynamic guest-libc probes and explicit FEXBash child-exec pass without binfmt. These do not establish real-load thermal calibration, a physical settings UI, persistent thermal installation, guest Vulkan forwarding, Steam, Proton, or game compatibility. The detailed results are [N21](N21_THERMAL_SYSTEM_RESULT_20261005.md) and [N20 FEX](N20_FEX_TARGET_RESULT_20261004.md); the targeted historical consistency review is [here](HISTORICAL_DOCUMENT_AUDIT_20261005.md).

N22 in this entry is the documentation refresh only. Root owns any live execution. This handoff does not establish the phone's current USB, boot, or runtime state; obtain fresh approved evidence before relying on one.

## Project

Xiaomi Mi MIX 2S (`polaris`) SteamOS/Arch ARM64 bring-up. Follow repository `AGENTS.md`; N5C remains the authoritative reproducible minimal systemd/rootfs baseline. Do not infer current phone, Fastboot, COM, RNDIS, WSL, NFS, or display state from historical logs.

## Current accepted state

The 2026-10-04 documentation merge closed only this bounded scope:

`N11 INPUT + NORMAL GAMESCOPE TEARDOWN — SCOPED CLOSEOUT`

- AULA application input remains a cross-boot scoped pass. Two same-boot, completed-disconnect-gated reconnects using an existing RAM-only bond and available bounded BlueZ/udev classification passed; the final 120-second application run recorded 65 presses and 65 releases, client/Gamescope RC=0, and user-confirmed visible response.
- R3 remains negative evidence: `le-connection-abort-by-local`, a five-second sampling blind spot, and a 120-second application run with 0 presses/0 releases despite RC=0. RC=0 alone is not input acceptance. udev classification lifecycle is a prerequisite/debt, not a proven Bluetooth-abort root cause.
- Gamescope normal exit plus automatic visible fbcon restore is now a **CROSS-BOOT SCOPED PASS** for the tested normal-exit path. The second accepted run used boot ID `00000000-0000-4000-8000-000000000005`, distinct from `00000000-0000-4000-8000-000000000006`; the real 600-frame Turnip/A630 client, Gamescope, and outer launcher returned 0, and the user saw the green restore text.
- Attempt01 remains **NOT PASS** because `gamescopereaper` was missing and the actual client did not start. Its `blank=4` is not valid-workload recovery evidence; Attempt02 started at `blank=0`.
- Explicit-sync disable remains a compatibility workaround; the default first-frame issue/root cause is unresolved. Initialization failure, session-active asynchronous, forced-kill/SIGKILL, and suspend/resume teardown paths remain NOT VERIFIED.
- N11 as a whole is **not complete**. Steam Input, automatic Bluetooth reconnect, persistent bond across boot, audio, power, RTC, suspend/resume, battery/thermal, FEX, Steam/Proton, and product readiness remain open/unverified.

## Mainline records

- [Current baseline](CURRENT_BASELINE.md)
- [Project evidence index](PROJECT_EVIDENCE_INDEX.md)
- [N11 input/audio/power progress timeline](N11_DIRECT_DRM_INPUT_AUDIO_POWER_PROGRESS_20261002.md)
- N11 input + Gamescope mainline merge（本地归档）
- [Detailed 2026-10-04 closeout](N11_INPUT_TEARDOWN_CLOSURE_20261004.md)
- [AULA R3/R4 details](N11_AULA_RECONNECT_R3_R4.md)

The teardown manifest is `artifacts/N11-TEARDOWN-CROSSBOOT-R2/N11_CLOSURE_MANIFEST_20261004.json`; its 9 entries were verified against file size and SHA-256. The evidence archive is `artifacts/N11-TEARDOWN-CROSSBOOT-R2/phone-evidence.tar.gz`, SHA-256 `9643fa9772c93f0fe82f37fab636b3cb6284d2e7fdb3c2173111a5cb09b03950` (phone/host match recorded). Preserve all frozen logs/manifests; do not rewrite history.

Frozen identities referenced by the accepted closeout:

- B6 RAM image: 14,508,032 bytes; SHA-256 `4498a77cc145e1768b08ced9d350480ad90db5a06d1d58033b37536ab387da8f`
- Gamescope candidate: SHA-256 `c309af17e1cd444d20fe3a6839fdda0eae680a08c13ad0bf5e58c741fa5ba546`
- Exit/restore launcher: SHA-256 `6acb957be464d5ea005d69d96ecfd1a869e20b6d4b256c303da9d690ad00d4e6`
- Client wrapper: SHA-256 `4d5d3cb0cf8fb22229669c13de38db30de93db45dffe9653660d2cfbf16c3b7f`
- AULA R3/R4 archive: SHA-256 `03473c670ab7753f0b23b902d3a28b2fd1dd854001979f8a313f64451f55c8fc`

## Next task — N11-AUDIO-POWER-R1 (offline review first)

Start with **host/offline-only review** of `artifacts/N11-AUDIO-POWER-R1`:

1. Locate and inspect the ADSP-only DT candidate and its review/manifest.
2. Verify exact firmware and module dependency closure, hashes, kernel/config/DT provenance, and that the candidate changes only the intended ADSP scope.
3. Review the bounded probe procedure and the predeclared stop/rollback behavior. Do not deploy or run it during the offline review.
4. Report any missing evidence or mismatch before proposing live work.

If offline review passes, the later live stage requires the user to manually enter Fastboot and confirm visibility. Then use one fresh RAM-only boot, re-establish the N5C baseline gates, and perform **one bounded ADSP probe** only. No automatic reboot or retry. If the PAS probe fails, crashes, or times out, stop; do not retry in the same boot and do not unload ADSP/Bluetooth-related drivers to recover.

An ADSP remoteproc name/firmware match with `state=running` proves only remoteproc readiness. It does **not** prove Q6 transport, machine DAI, ALSA card, speaker route, or physical audio output. Keep these as separate later gates:

`ADSP remoteproc → Q6 transport → machine DAI → ALSA card → speaker route → physical speaker output`

Do not run an audio test unless its next step is explicitly authorized and the preceding gate passes.

## Safety and scope boundaries

- No Fastboot/phone/COM/RNDIS/NFS/BlueZ/udev/Gamescope/DRM/KMS/GPU/ADSP operation is authorized by this handoff document itself.
- Do not flash, erase, format, enter EDL, modify bootloader lock state, or write persistent phone storage.
- Do not modify kernel, DT, firmware, N5C rootfs, frozen artifacts, or manifests as part of documentation review.
- Do not restart WSL/NFS or alter host networking unless a separately approved task explicitly requires it.
- Use multi-agent only for independent offline read-only review; the main agent retains all live operations and document integration.
- Preserve narrow evidence-based claims. No full SteamOS, Gaming Mode, input-product readiness, or full N11 completion claim.

## Handoff instruction for the next conversation

Read `AGENTS.md`, this handoff, and the linked baseline/evidence records first. Continue with the **offline ADSP candidate/closure review only**. Do not resume an old Gamescope, NFS, Bluetooth, or live-device task, and do not claim the phone is currently in any particular USB or Linux state without a fresh, explicitly authorized observation.


## 接续入口勘误 — 2026-10-04 N13

上文 ADSP offline review/首次 probe next task 是历史交接状态，已由 [N12 双启动验收](N12_ADSP_REPRODUCIBLE_HANDOFF_20261004.md) 取代。随后 [N13](N13_QRTR_TRANSPORT_CHECKPOINT_20261004.md) 已证明 QRTR-SMD/IPCRTR 单 boot 绑定，但 APR 仍为空；下一次先单变量验证 PD mapper，不能跳过 APR readiness 直接加载 Q6。当前音频尚未出声，电源/FEX/Steam/Proton 未验收。[移植维护规范](PORTING_ARCHITECTURE.md) 与 [历史文档补充](DOCUMENT_REVIEW_ADDENDUM_20261004.md) 是新的维护入口；本文其余旧结论保留为时点记录。


## 接续更新 — N14 实际结果

[N14 mapper/APR/Q6/DAI](N14_PD_MAPPER_Q6_DAI_RESULT_20261004.md) 已在同一健康RAM boot单独验证mapper，再验证Q6依赖层及60秒保持。当前APR不再为空、四Q6/三DAI-routing绑定通过；先前“下一次验证mapper”已完成。下一层是machine card的单独DT候选和新boot，尚无ALSA声卡/PCM workload/扬声器出声。后续报告直接进入docs，不需要默认交回旧对话并入。


## 接续更新 — N15 已真机完成

[N15](N15_Q6_MM1_PCM_CARD_RESULT_20261004.md) 已完成新 RAM boot、N5C、ADSP/mapper/Q6 前置与 CPU-only machine card/MM1 PCM 注册及 60.66 秒保持。不是 pending/offline-only；扬声器和 PCM 数据流仍未测试。当前 boot ID 00000000-0000-4000-8000-00000000000a 是时点记录，接续先重新观察设备。保留模块，不在同 boot 卸载/重试 remoteproc。下一步先核实 Polaris 实际 codec/功放/AFE backend，再安排独立路由候选；不把 RT5663 链接依赖当本机 codec。所有执行入口/命令/报告在 N15 artifact 与 docs，旧文档限制是其历史任务范围，当前操作授权以用户本会话要求为准。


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