# Current project baseline

最新开发计划：[2026-10-30 路线与验收门](PROJECT_ROADMAP_20261030.md)。这是计划更新，不代表新增真机结果；验收状态仍以下列记录为准。

## 2026-11-05 N37：主机空闲单变量实验，USB 第三次同点失联

R12 等价配置仅改「主机空闲（无编译）」一变量：完整 bootstrap 链 PASS（新 boot `00000000-0000-4000-8000-000000000002`，容量51%过门）、10/10 staging sha 过、runtime 解包 PASS。01:30:36 启动 unit，**≈1m48s 后 USB 三接口同死（01:32:24 ping 断，01:33:29 PnP 离站+VID_0000&PID_0002 Code43 幽灵节点）**，与 R10/R12 失联签名一致。**主机负载假设证伪**——共同变量=Gamescope/seatd/GPU 负载本身。用户照片获设备侧实锤：`vblank wait timed out on crtc 0`、`drm_fb_helper_damage_work` 卡死、hung_task 周期倒栈、`nfs server not responding`——**DPU 显示挂起时间可能先于 USB 死亡**，因果方向未定，两症状或同源（时钟/电源域）。设备 RAM 态不可回收（同 N36）；ping 观察器被 Mihomo TUN 0ms 假应答污染（真断点以超时簇为准）；stream-evidence `mkdir` 缺 `-p` 本轮无 NFS 流。Steam UI/正常退出/Proton 仍未验收。详见 [N37 结果](N37_USB_IDLEHOST_R1_RESULT_20261105.md)。下一步方向：备用数据线/口对照 → 设备侧 dwc3/PHY/DPU 时序深挖。

## 2026-11-01 最新默认与USB诊断

用户明确后续未特别说明时，**测试也用原内核温控/动态调频**，不默认套SoC50°C线或限频/绑核。接口和现行CPU测试工具已同步，19项HOST检查与6项monitor fixture通过；旧低温case不重新解释。见[默认策略](DEFAULT_POLICY.md)。

R12默认配置实际进入WebHelper执行，随后USB再次失联，用户反馈控制台；未验收Steam UI/最终退出。29份HOST快照已保存。后续新boot125f8989-85ce-422c-8371-90476fa1c24d仅做USB诊断：四节点本来on/active，32MiB只读direct NFS通过，600秒后按救援设计回到D001/COM3。当前是RAM救援，不是Arch/systemd；`/archroot`仍RO挂载但网络未恢复，不应直接访问。无PM/内核/DT修改。详见[最新交接](N36_DEFAULT_THERMAL_USB_DIAGNOSTIC_20261101.md)。

## 2026-11-01 N36：Steam阻塞继续定位，UI仍未通过

后续恢复：新boot `00000000-0000-4000-8000-000000000003` 复用原冻结镜像，D001/D004/双向网络/一次RO NFS/最小systemd重新通过。R11低频Steam复验在启动校验阶段触发cluster1 50.5°C停止，未验收UI；CPU/权限/firmware恢复、最终failed0，USB仍configured，当前42.1°C/电池36.0°C。38份HOST流及完整包已落盘；一次WSL新session超时独立记录，后来命令恢复但未证明永久修复。见[恢复与R11证据](N36_USB_RECOVERY_20261101.md)。

已关闭本例X11授权、原生GLX、私有session D-Bus与native pressure-vessel逃逸阻塞。`-no-cef-sandbox`仅用于无账号限时诊断，未修复sandbox；用户照片是WebHelper无响应弹窗，不能记Steam大屏PASS。R9 RAM运行环境测试被50.1°C保护停止并恢复0；R10单独降低BIG临时上限至825600，最后采样48.8°C，随后USB串口消失，最终退出/恢复未回读。不得把消失原因猜成温度/内核或WSL退出。当前等待确认手机状态及取回证据；详见[N36执行与中断检查点](N36_STEAM_CLIENT_EXECUTION_20261101.md)。方向/可用UI/正常退出仍待验收，默认原内核策略保持。

## 2026-11-01 N35：新图形入口通过，Steam大屏仍未通过

同boot中新delivery的directDRM Gamescope10秒smoke最终R5完整通过，TurnipA630/DSI-1/1080×2160@60，退出/恢复0，用户确认绿色恢复文字。保留debugfs、sysfs比较、X11目录权限、ANSI日志gate的逐次失败。两次非rootSteam实际启动虽client/Gamescope0，但内部校验9条链接无效、manifest下载http error0，后有X11认证失败；不得记SteamUI PASS。SteamR1/R2最高48.8/49.1°C、电池34.3/34.5°C，无guard触发；临时CPU/权限恢复，固件空值额外规范化为原0a，最终failed0，更新代理已关闭。详见[N35交接](N35_GRAPHICS_STEAM_UI_HANDOFF_20261101.md)。

## 2026-11-01 N34：SRT4/FEX 容器内 i386 执行单启动通过

同一N33 RAM boot中，官方SRT4入口真正通过ARM64 pressure-vessel调度FEX，UID1000执行ELF32 identity，返回pointer32、glibc2.41、steamrt与正确BUILD_ID4.0.20260805.254769，程序/恢复均0。R1服务失败后超时、R2复制超时、R3仅数据目录修正仍255；R4保留独立数据目录并显式共享FEX_SERVERSOCKETPATH后通过，原始失败均保留。R4最高44.4°C/电池34.8°C，CPU原上限恢复、最终failed0。仅reduced emulator manifest单boot短测，完整Steam tool helpers、Steam UI/Steam Input/Proton均未验收。新公开客户端与图形delivery完成HOST准备，未启动手机UI。见[N34交接](N34_STEAM_RUNTIME_FEX_HANDOFF_20261101.md)。

## 2026-11-01 N33：i386 Vulkan设备与真实GPU计算单启动通过

一次原镜像RAM启动恢复N5C基线，初始SOC35%，达到负载门。i386枚举R1因新会话缺SQE固件失败；复用原固件后R2识别Turnip A630/API1.3.354。compute-r1被guard停止但漏记触发值；补齐raw采样后r2记录CPU5热区58.2°C并停止。r3仅临时降低BIG最大频率至902400 kHz，成功提交/等待fence，256项回读全部正确；记录最高44.1°C、电池33.3°C。程序/恢复均0，BIG2649600与原render权限/firmware路径恢复，无残留进程，预期失败状态保存后仅reset本轮unit，最终failed0。单启动短测，不是WSI/Steam/Proton/游戏或正式性能模式。

用户确认默认沿用原温控/性能；只读验收8个CPU热区90/95/110°C、两簇schedutil、原上限1766400/2649600 kHz。独立实验50°C/电池40°C停止门保持；软件停止不是温度硬封顶。见 [N33完整交接](N33_I386_VULKAN_HANDOFF_20261101.md) 与 [默认策略](DEFAULT_POLICY.md)。

## 2026-10-17 N32：恢复成功，低电量HOLD

一次冻结RAM boot与D004/NFS/Arch/systemd全链通过，本次新增Windows实际listener门正常且原NFS挂载在期限内完成。Root只读health零失败unit、原CPU上限。FG一次probe后报告SOC7%、电池33.3°C、最高39.4°C；低于SOC25%门，未运行FEX/GPU/Steam/游戏负载。用户表示可能未充上，充电方式/时长未确认；不归因电池计或充电器。RAM证据已安全导出，建议补电；详见 [N32电量门报告](N32_BATTERY_GATE_RESULT_20261017.md)。
## 2026-10-16 N31 恢复与补电暂停

一次原冻结RAM启动恢复Arch/systemd，零失败unit。NFS原挂载8秒controller超时，Windows同值portproxy缺真实listener；只重建该条映射后原挂载异步RC0，没有第二mount/boot。新增只读转发门。FG一次加载后报告SOC4%、电池35.5°C、最高热区41.1°C，低于SOC25%测试门，未启动手机负载；用户随后要求暂停并补电，当前测试暂停，无定时继续。证据已导出并核验。HOST已完成SRT4新ext4 staging和32位Vulkan枚举probe隔离构建（未执行，现有ARM工具链保留）；FEX固定包缺Steam集成组件，完整容器/游戏仍待验证。见 [N31暂停报告](N31_RESUME_AND_PAUSE_REPORT_20261016.md)。
## 2026-10-07 N30 游戏前置验证

CPU R3结束后，同一RAM启动实际通过UID1000用户/挂载命名空间、FEX x86_64/i386动态libc，以及官方SRT4自带ARM64 srt-bwrap隔离运行true的有限检查。原RO guest恢复为/run/n30-guest，仅RAM部署FEX。完整pressure-vessel/SRT4调度、32位图形、Steam UI、Wine/Proton与游戏仍未运行通过；32位探针构建缺主机multilib依赖，不是设备故障。最后最高热区42.8°C、电池36.5°C，无残留测试进程、零失败unit，频率上限不变。见 [N30前置结果](N30_GAME_PREFLIGHT_RESULT_20261007.md)。
## 2026-10-07 恢复执行（R3）

用户重新进入 Fastboot 后，原冻结镜像完成一次 RAM boot；本次启动 ID 为 `00000000-0000-4000-8000-000000000004`。D001/D004、RO NFS、Arch、systemd 最小基线已通过。Windows 固定地址在接口枚举后正常出现，未进行地址修改。之前的 FG 模块包已找到并重新核验，唯一一次加载成功；23 个 thermal zone、电池遥测和零失败单元已确认。初始观测为最高热区 42.8°C、电池 36.3°C。

BIG4 902.4 MHz / LITTLE 上限 300 MHz 的 900 秒参考测试已完成：平均 3,265,902 units/s，最高热区 47.5°C，电池最高 37.5°C，case/restore 均为 0。见 [R3 参考记录](N29_CPU_R3_BIG902_REFERENCE_20261007.md)。自然冷却后 BIG4 1056 MHz 的 900 秒对照也完整完成，平均 3,823,925 units/s（+17.09%），热区最高 48.5°C、电池最高 38.3°C，约 17.31% 的采样区间达到或超过 48°C，case/restore 均为 0。仅改变 big 频率上限，但初始温度及同 boot 顺序不同，室温未测。1056 未满足低温目标；902 暂作后续低温测试参考，不发布正式游戏性能模式。详见 [R3 对比报告](N29_CPU_R3_BIG1056_COMPARISON_20261007.md)。用户确认手机平放硬桌面且带保护壳，本轮保持该条件。证据在 `artifacts/N29-CPU-RESUME-R3-20261007`。CPU 测试已结束，频率上限恢复 1766400 / 2649600 kHz，负载进程退出，失败单元为 0。性能模式仍禁用，游戏未启动。

CFS 候选分支的原配置重建已完成，但未匹配冻结镜像哈希，尚无可供真机启动的候选。源码/配置核验通过；修正构建元数据中的 Git 后缀后，原配置对照仍与冻结镜像不同。弱版本字符串、内置 initramfs 时间戳和 VDSO 调试信息已解释部分差异，剩余差异尚未全部逐项闭合。该分支不改变本轮原镜像 CPU 测试，也不构成 CFS 预算验收。

## 2026-10-07 用户暂停（历史检查点）

用户要求暂停后，BIG4 902.4 MHz 的 900 秒扩展测试已被主动停止，并非完整测试通过或温度保护触发。停止结果 `case.rc=143`，恢复结果 `restore.rc=0`；CPU 上限恢复为 1766400 / 2649600 kHz，未发现该 benchmark 进程。停止后读数为最高温度 48.5°C、电池 39.5°C。隔离的原配置对照构建也已中止，尚无通过原镜像哈希对照的新候选，未执行新的 RAM boot。性能模式仍未发布，游戏测试未开始。暂停收尾仅保存证据；保留当前 NFS 会话所需主机服务。

## 2026-10-07 N29 CPU 持续负载验证（R1/R2 历史记录）

尚未发布性能模式。big 簇 902400 和 1056000 kHz 的两次 300 秒测试完成；前者最高 47.8°C，后者 49.1°C，不能据此认定长期游戏最优。八核 little 300000 / big 902400 的 900 秒目标未完成；降低至 big 825600 后仍在约 794 秒被电池 40°C 保护停止。原始证据、恢复结果和各轮边界见 [N29 R1 报告](N29_CPU_SUSTAINED_PERFORMANCE_REPORT_20261007.md) 与 [最低频率 R2 补充](N29_CPU_MINIMUM_CAP_RESULT_20261007.md)。

600% CPU 工作量预算试验在启动检查阶段停止，未运行负载：冻结内核没有启用 `CONFIG_CFS_BANDWIDTH`，因此有效 cgroup 没有 `cpu.max`。仅有 systemd 的 CPUQuota 属性不能证明预算生效。当前正在准备单独开启该配置的 RAM 候选镜像，尚未真机验收。温度停止线仍为 SoC 50°C / 电池 40°C，充电保持原方案。

N28 已完成隔离 Runtime 库准备与日志握手诊断，但 Steam 启动仍触发温度停止，未显示 gamepadui。见 [N28 交接](N28_DIAGNOSTICS_HANDOFF_20261007.md)。GE-Proton 与官方 Steam Runtime 4 候选包已在主机准备和审查，尚未运行游戏；Steam Input、Touhou Fantasia、扬声器出声及产品整合仍未验收。性能配置保持禁用，调参接口预留不等于已发布性能模式。

## 2026-10-07 N27 R2 最新状态

Steam Runtime首次库准备已有隔离主机setup=0/cleanup=0及手机“environment up-to-date”证据；Stage8仍HOLD：后续启动50.1°C安全停止，无gamepadui。强制停止Gamescope再次RC134，CPU/DRM恢复，用户确认绿色“N27 R2 AUTO DISPLAY RESTORED”，原正常退出scoped PASS不扩大。用户指定Touhou Fantasia已只读核验（x86 PE32，379.8MiB）；Proton未固定，Steam Input/实际游戏/Overlay未运行。临时更新代理已清理，NFS保活及RO根继续运行，HOME现为R2 RW fsid734。完整结果、失败采集与可维护接口见 [N27交接](N27_STEAM_EXECUTION_HANDOFF_20261007.md)。


## 2026-10-06 最新执行状态（N26续测 / N27 Steam R1）

N26新增4个big簇10秒短测点，1766400 kHz因低温停线HOLD；没有已认证长时性能模式。见 [N26续测报告](N26_CPU_CONTINUATION_REPORT_20261006.md)。

N27已实际执行一次非root Steam启动，独立预解包Runtime、RO guest/RW HOME正常，进入runtime setup后50.1°C保护停止，gamepadui未上屏。强制停止Gamescope=134，恢复fbcon及CPU/DRM权限成功，用户确认绿色恢复标记。Stage8–12仍按各自证据验收，未完成Steam Input/Proton/游戏/Overlay/持久安装。见 [N27真机结果](N27_STEAM_BOOTSTRAP_R1_RESULT_20261006.md) 和 [N27实施架构](N27_GAMING_MODE_AND_PORTABILITY_PLAN_20261006.md)。充电仍原方案、旁路保留接口、自动保电不启用；speaker尚未实际出声。


## Accepted milestone — 2026-09-26

**Current overall scope (2026-10-05):** the project has reached the native ARM64 Arch/systemd baseline; Freedreno/Turnip rendering and presentation through their separately scoped N7–N9 paths; scoped application input and normal Gamescope exit/fbcon restoration; ADSP, Q6, machine-card and codec registration milestones; and the N21 two-step synthetic CPU4 thermal-QoS check plus a RAM-only Arch/systemd passive-threshold policy test. Speaker output remains unverified. N20 also passed one-boot FEX x86_64/i386 static and dynamic libc probes and explicit FEXBash child execution without binfmt registration. These are bounded results, not a daily-usable SteamOS-like gaming system. N21 does not establish real-heat calibration, a graphical settings control, or persistent policy installation; N20 does not establish guest Vulkan forwarding, Steam, Proton, or a game. See [N21 thermal result](N21_THERMAL_SYSTEM_RESULT_20261005.md), [N20 FEX target result](N20_FEX_TARGET_RESULT_20261004.md), and the [historical documentation audit](HISTORICAL_DOCUMENT_AUDIT_20261005.md).

`N5C COMPLETE — REPRODUCIBLE MINIMAL SYSTEMD BASELINE`

N5C-R3-R2 passed a third independent fresh attempt using the reviewed runtime package: one RAM-only boot, fresh D001 identity, one D004/RNDIS transition, one NFSv4.1 RO mount, one PID1 handoff, the live bounded receive-only Arch prompt wait, one systemd exec, and a 301.911-second conservative stability dwell. This completes the N5C reproducible-minimal-systemd-baseline milestone; it is **not** a full Arch boot, graphical Linux, SteamOS, or overall project completion.

The authoritative third-run record is [M1.7C_NETWORK_N5C_R3_R2_EXECUTION_REPORT.md](M1.7C_NETWORK_N5C_R3_R2_EXECUTION_REPORT.md). The second-run details remain in [M1.7C_NETWORK_N5C_EXECUTION_REPORT.md](M1.7C_NETWORK_N5C_EXECUTION_REPORT.md) as historical evidence. New third-run captures are listed in [PROJECT_EVIDENCE_INDEX.md](PROJECT_EVIDENCE_INDEX.md) and hashed by `artifacts/M1.7C-NETWORK-N5C/evidence-SHA256SUMS`.

## Evidence-backed N5C facts

- Three independent end-to-end systemd reproductions are now recorded; the third used the reviewed ZIP and live-validated the bounded receive-only switch_root wait. R3-R2 critical-action counts were exactly one each for RAM boot, D004 transition, NFS RO mount, handoff and systemd exec.
- R3-R2 final dwell was 301.911 seconds, measured conservatively from handoff verification completion. The final checks passed for PID1 systemd 261, `n5b-minimal.target`, `n5b-tty.service`, NFSv4.1 RO root, `/run` tmpfs RW, cgroup2, usb0, zero failed units, and zero non-time sda–sdf block-stat deltas.
- The R3-R2 run left the live NFS-backed system and its host dependencies running. These are last-observed runtime facts, not a guarantee after host/device state changes.

- The second reproduction was a separate run, not continuation of the first live session. It used exactly one RAM-only Fastboot boot, one D004 transition, one NFSv4.1 RO mount, one PID1 handoff request, and one systemd exec.
- Frozen N4B image was not rebuilt: `artifacts/M1.7C-NETWORK-N4B-CANDIDATE/boot-m1.7c-network-n4b-pid1-switch-root.img`, 14,483,456 bytes, SHA-256 `ff974672ba8b5e66a7fa292ce8e1e38f2407e29c452bc2a0d2df9c6e33543853`.
- Last observed after systemd exec: PID1 `/usr/lib/systemd/systemd`, version `261 (261.2-1-arch)`, `n5b-minimal.target` active, `n5b-tty.service` active/running, and a service-managed ttyGS0 bash. PID/COM values are run-specific and are not current-state guarantees.
- Root was NFSv4.1/TCP read-only; `/run` tmpfs read-write; `usb0` up at `192.168.7.2/24`; Windows temporary RNDIS address `192.168.7.1/24`; bounded bidirectional ping passed after address settlement.
- The final dwell began at `2026-09-26 04:01:09 Asia/Shanghai`, 320.797 seconds after systemd exec. Checks passed for the minimal target/service, PID1, NFS RO, usb0, cgroup2, zero failed units, and unchanged non-time block counters for sda–sdf against a fresh same-boot baseline. This does not prove the absence of every lower-level storage control request and is not a long-duration soak.
- Runtime package: `artifacts/M1.7C-NETWORK-N5C/n5c-reviewed-runtime-package.zip`, SHA-256 `44c001836075b2f35725daa035e328ac0e4097a3672a4c943bfac1efefcba3f1`; it contains 23 entries and excludes run captures/device identifiers. The artifact tree and hash were checked host-side during this documentation update.
- Four fail-stops remain in the history: BusyBox command path; premature Arch identity probe during asynchronous switch_root; old RAM log path after switch_root; stability marker line-start matcher. They were not erased or reclassified as successful. No boot, D004, mount, handoff, or systemd exec was repeated to bypass them.
- Stability was measured for approximately five minutes; long-duration soak remains unverified.
- The final observed runtime was systemd live, serial controller closed, and WSL/NFS/RNDIS/portproxy dependencies preserved. This is a last observation, not a guarantee of present availability.

## Not complete / pending beyond N5C

- Automatic initramfs integration.
- Longer-duration soak testing.
- Cleaning up the early CCF/orphan-provider PLL warning; investigating fbcon address-space warnings and GMU supplier sync; integrating the separately validated graphics stack into N5C; and later display/Steam milestones.

## Next-stage boundary

N5C remains complete at its defined reproducible minimal systemd baseline. N6 is a **parallel display-diagnostic branch** and has not replaced or been integrated into the N5C kernel, image, or Arch/systemd runtime. Do not infer current Fastboot, COM, systemd, NFS, WSL, or RNDIS availability from historical captures. See [PROJECT_EVIDENCE_INDEX.md](PROJECT_EVIDENCE_INDEX.md) for run evidence and limitations.

## N6 display diagnostic branch — supplier-gating fix reproduced (2026-09-26)

The accepted N6-B2 live diagnostic localized the early DISPCC delay to the unbound QMP Combo PHY supplier `88e8000.phy` (`qcom,sdm845-qmp-usb3-dp-phy`): early `can_match=0` and the supplier gate returned `-EPROBE_DEFER`; near 10.725 s the inferred device link was relaxed, the gate returned 0, and DISPCC/GDSC/provider registration proceeded. The source mechanism `deferred_probe_timeout_work_func() → fw_devlink_drivers_done() → fw_devlink_no_driver() → fw_devlink_relax_link()` is **supported by source + runtime evidence**, not captured as a dynamic call stack. DISPCC device, built-in driver registration, and first probe were already present at about 0.081 s, 0.140 s, and 0.140 s respectively; this is not evidence of a late device or late driver registration.

N6-B3 made one logical engineering change: **QMP Combo PHY early availability**. Its Kconfig closure changed `CONFIG_PHY_QCOM_QMP_COMBO`, `CONFIG_TYPEC`, and `CONFIG_DRM_AUX_BRIDGE` from `m` to `y`; these are not three independent display fixes. The same B3 artifact was RAM-booted twice. In both runs QMP bound, DISPCC provider registration and MDSS probe completed in under one second, and `/dev/dri/card0`, `/dev/dri/renderD128`, and connected `card0-DSI-1` (1080×2160) were observed. The accepted milestone is **N6 DISPCC SUPPLIER-GATING FIX — REPRODUCED IN TWO RAM-ONLY BOOTS**.

This updates the historical DRM timeline, not the old experiment records: N6-A observed `/dev/dri` absent; later B2/B3 successful MDSS paths observed DRM nodes. It is therefore incorrect to claim `/dev/dri` is always absent. A connected connector does **not** prove panel illumination or scanout.

At the B3 stage, the following issues were observed; later B4–B6 results below refine their current status:

- **DSI/CCF:** both B3 boots still reported DSI PLL lock failure (`status=0`). Limited stack evidence includes `__clk_set_parent_after → clk_core_reparent_orphans_nolock → of_clk_add_hw_provider → dsi_phy_driver_probe`; this is the next diagnostic focus, not a proven root cause.
- **Panel:** JDI DCS initialization returned `-22` after the PLL failure; possibly downstream and not independently localized.
- **GPU firmware:** `qcom/a630_sqe.fw` request failed with `-ENOENT`; `a630_zap.mbn` path remains independently unverified. Keep this separate from DSI/PLL.

**Not proven at the B3 stage:** physical screen illumination; actual scanout; GPU command submission or accelerated rendering; Mesa/Freedreno; Turnip/Vulkan; Wayland; Gamescope; Steam; Proton; long-duration B3 stability; or integration of B3 into the N5C Arch/systemd runtime. The later B4–B6 evidence below supersedes the scanout and basic-command-submission items only.

Evidence and immutable artifact identifiers are in [N6_DISPCC_SUPPLIER_GATING_B3_HANDOFF.md](N6_DISPCC_SUPPLIER_GATING_B3_HANDOFF.md) and [PROJECT_EVIDENCE_INDEX.md](PROJECT_EVIDENCE_INDEX.md). N6-B2/B3 used three RAM-only boots in this accepted handoff (B2: 1; B3: 2); no flash, erase, format, EDL, GPT modification, or intentional persistent device write occurred. No active UFS block-device mount/read/write experiment was performed; this does not claim that the kernel never enumerated UFS.

## N6 B4–B6 — scanout and basic A630 submission verified (2026-09-27)

The accepted B4–B6 handoff advances the parallel N6 branch to the limited milestone **N6 — ACTUAL DISPLAY SCANOUT + A630 BASIC COMMAND-SUBMISSION PATH VERIFIED IN TWO RAM-ONLY BOOTS**. This is not `N6 COMPLETE`, and neither B5 nor B6 replaces the N5C kernel, image, or runtime baseline.

- **B4 PLL distinction:** the early CCF/orphan provider-registration path recorded `disp_cc_mdss_pclk0_clk_src` parented to `dsi0_phy_pll_out_dsiclk`, early VCO 1,000,000,000 Hz and `-110`. This is not equivalent to a formal display modeset failure: during formal display power-on, VCO 1,839,575,976 Hz returned `rc=0`, `pll_on=1`, and the host reached power-ready. The early orphan/CCF warning remains technical debt and its root cause is not cleaned up.
- **B4 panel diagnosis / B5 fix:** B4 directly recorded DCS send with host `power_on=0`, returning `-EINVAL (-22)`, before the DSI bridge/host power-on sequence. B5’s single functional source change in `drivers/gpu/drm/panel/panel-novatek-nt35596s.c` for `jdi,fhd-nt35596s` was `pinfo->base.prepare_prev_first = true;` after `drm_panel_init()` and before `drm_panel_add()`. With the upstream DSI bridge prepared first, formal PLL prepare succeeded and DCS init `-22` no longer appeared. This ordering change resolves the observed panel-command failure condition; it does not erase the separate early PLL/CCF warning.
- **B6 firmware:** B6 kept B5 kernel+DTB bytes unchanged and only added reviewed firmware, license/provenance, and manually invoked tests to the RAM initramfs. SQE and GMU have direct runtime-loaded evidence. Polaris ZAP was supplied at the DTS-selected path, but no separate SCM-success log was captured; do not claim its return status was independently verified. Firmware identities and provenance are indexed in the handoff and artifact records.
- **Actual scanout:** in both independent B6 RAM boots, `msmdrmfb` exposed 1080×2160, 32 bpp, stride 4352, size 9,400,320; the CPU mmap framebuffer pattern tool returned `FB_TEST_RC=0`, and the user confirmed the eight vertical color bars were visible. Record **ACTUAL LINUX DISPLAY SCANOUT — VERIFIED; REPRODUCED IN TWO INDEPENDENT RAM BOOTS**. The bars were CPU-written framebuffer pixels; console text may have overlaid them. This is not a clean GPU-generated image.
- **Basic GPU command submission:** both B6 runs identified GPU 630 / CHIP_ID `0x6030002`, GMEM 1,048,576 bytes, successful GEM allocation and mapping, normal CP_NOP submission, and output-fence completion (`GPU_TEST_RC=0`). Record **A630 BASIC COMMAND SUBMISSION PATH — VERIFIED; REPRODUCED IN TWO INDEPENDENT RAM BOOTS**. No `MSM_SUBMIT_SUDO`, raw MMIO, unrestricted wait, or UFS test was used. This proves a kernel DRM/GPU command path, not rendering.

**N6-era NOT PROVEN boundary (superseded by the later N7 records below):** shader execution; GPU-computed pixel output; Mesa; Freedreno userspace; Turnip; and Vulkan. `sys_imageblit` / `sys_fillrect` framebuffer-not-in-virtual-address-space warnings remain, as does GMU `supplier sync_state() pending`; CP_NOP success does not prove complete GPU power management.

The N6 scanout and basic command-submission milestone is a parallel diagnostic branch. Later N7 results establish offscreen Freedreno rendering and a single-run Turnip/Vulkan compute path; they do not promote the N6 artifact or graphics stack into the N5C systemd baseline.

The accepted B4–B6 sequence used four RAM-only boots (B4=1, B5=1, B6=2). There was no flash, erase, format, EDL, GPT or lock-state modification, active internal block-device mount/read/write experiment, or intentional persistent device write. Firmware and test tools were in initramfs RAM; test bars were written to framebuffer RAM. This is not a claim that the kernel never enumerated UFS. Full evidence and exact hashes are in [N6_B4_B6_DISPLAY_GPU_HANDOFF.md](N6_B4_B6_DISPLAY_GPU_HANDOFF.md); the separately reviewed original handoff remains preserved at `docs/N6_DISPLAY_GPU_B4_B6_HANDOFF_20260927.md`.

## N7 graphics validation — current status (2026-09-27)

- **N7-A COMPLETE — FREEDRENO OFFSCREEN HARDWARE RENDERING REPRODUCED IN TWO INDEPENDENT RAM BOOTS.** Mesa/Freedreno on FD630 compiled and linked shaders, drew, completed GPU work, and returned the expected GPU-generated pixels in both runs. This is offscreen validation, not screen presentation.
- **N7-B-R2 COMPUTE REPRODUCTION PASS — TURNIP/VULKAN HARDWARE COMPUTE AND GPU OUTPUT REPRODUCED IN A SECOND INDEPENDENT FRESH RAM BOOT.** The R1 and R2 workloads both identified Turnip on Adreno 630 and validated GPU output. R2 cleanup is not yet verified, so the overall R2 execution remains PARTIAL and temporary runtime delivery state must be treated as active/unknown.
- The N7-B-R1 mount control failed with RC=32 without an explicit server address; adding only `addr=192.168.7.1` yielded RC=0 and exposed the complete runtime. The frozen util-linux/kernel environment therefore experimentally verifies this option as the effective fix. The internal `sa_family` mechanism was not directly sampled and remains a strongly supported explanation, not a proven field-level observation. This result does not establish the unique cause of every earlier empty-directory incident.
- Vulkan identity: loader 1.4.357; Turnip Adreno 630, vendor `0x5143`, device `0x6030002`, device API 1.3.354, Mesa 26.2.3-arch1.1. Do not infer Vulkan 1.4 device support from the loader version.
- Compute workload `out[i] = in[i] * 3 + 7`, 256 elements: logical device, shader module, pipeline, submit and signaled fence passed; readback had zero mismatches and FNV1A32 `dec3c76f` matched expected. Software ICD fallback was excluded for the accepted run. This proves hardware compute output for this run, not long-term stability or display presentation.
- N7-B-R1 used the N7-A candidate (14,508,032 bytes; SHA-256 `4498a77cc145e1768b08ced9d350480ad90db5a06d1d58033b37536ab387da8f`), runtime fingerprint `f34b66c988e27d2811234531270304d4afa2ef97f025db9b911489993a74c74a`, Turnip library SHA-256 `a6c08da5c0abd19638265a8cff53b928a35075cb2eee3f18ed26858390d57973`, harness SHA-256 `eb248dcd13a3bdc4c6efec5924cb22ea3ce4048b16c67ada006238638147f047`, and SPIR-V SHA-256 `63815d041109736b4d3ccbc97e6be01201f715bd64236c24a95e80a8734e3382`.
- R2 post-workload probe confirmed Arch PID1, NFSv4.1 RO root, tmpfs `/run`, `usb0=192.168.7.2/24`, and renderD128. The phone-side runtime-unmount command returned no completion marker; device PnP/COM later disappeared, leaving phone runtime-mount removal, firmware-path restoration, and tmpfs cleanup NOT VERIFIED. The targeted host unexport command returned a syntax error, after which the persistent export configuration was reloaded and only the original N5C exports remained. The exact RO bind was normally unmounted and hash-verified temporary firmware staging removed. Final checks confirmed the runtime fingerprint `f34b66c988e27d2811234531270304d4afa2ef97f025db9b911489993a74c74b` and unchanged N5C export hash. Windows RNDIS `192.168.7.1/24`, WSL/NFS, and portproxy were retained. No persistent phone storage write was performed. Package signature provenance was verified in the offline package audit; this is not a signature check of the boot image.

**At the N7-B stage, still NOT TESTED:** Vulkan WSI; screen Vulkan presentation; Wayland; Gamescope; long-duration GPU stability; N5C systemd/graphics integration (superseded by the N8-A-R2 result below); Steam/Proton. R2 phone-side cleanup/session state remains unverified, so N7-B is not marked COMPLETE. Historical N7-B runtime-delivery failures remain in their records and are superseded only as the latest functional evidence by the later `addr=` A/B control and R1/R2 compute results; no historical evidence was deleted. See [N7_B_TURNIP_VULKAN_VALIDATION.md](N7_B_TURNIP_VULKAN_VALIDATION.md), [N7_B_ADDR_TURNIP_HANDOFF_20260927.md](N7_B_ADDR_TURNIP_HANDOFF_20260927.md), and [PROJECT_EVIDENCE_INDEX.md](PROJECT_EVIDENCE_INDEX.md).

## N8-A-R2 systemd + graphics coexistence (2026-09-27)

**N8-A PASS — GRAPHICS-CAPABLE KERNEL + N5C SYSTEMD BASELINE COEXISTED WITH FREEDRENO OPENGL AND TURNIP VULKAN HARDWARE EXECUTION.** This used the proven N7-A/N7-B graphics-capable boot image (`boot-n7a-r1-b6-freedreno-nfs-test.img`, 14,508,032 bytes, SHA-256 `4498a77cc145e1768b08ced9d350480ad90db5a06d1d58033b37536ab387da8f`) with the authoritative N5C Arch rootfs and systemd configuration. The old N5C reviewed boot package was not used; this does not establish graphics support in that old package.

DRM `card0` and `renderD128` were present both in candidate rescue and after N5C systemd handoff. N5C PID1 remained `/usr/lib/systemd/systemd`; the minimal target and tty service stayed active, failed units were zero, NFS root stayed read-only, `/run` stayed tmpfs, cgroup2 and `usb0` stayed present. In the same boot, Freedreno identified `FD630` and passed shader/draw/GPU completion/four exact pixel readbacks; Turnip identified Adreno 630 and passed the 256-element compute/readback check with zero mismatches and FNV1A32 `dec3c76f`.

The temporary Mesa/firmware delivery was removed after testing. Runtime fingerprint before delivery and after cleanup matched the frozen `f34b66c988e27d2811234531270304d4afa2ef97f025db9b911489993a74c74b`; persistent N5C exports hash remained unchanged. No persistent N5C rootfs or phone storage modification occurred. Detailed evidence and limits are in [N8_A_SYSTEMD_GRAPHICS_COEXISTENCE.md](N8_A_SYSTEMD_GRAPHICS_COEXISTENCE.md). This result supersedes only the prior statement that N5C systemd/graphics integration was untested; it does not promote the graphics kernel to the N5C boot package.

**Historical status as of the N8-B closeout:** Wayland, Vulkan WSI/screen Vulkan presentation, Gamescope, Steam/Proton, and long-duration GPU stability were not yet tested. N8-C/N9-A below supersede the Wayland/Vulkan-WSI items; the later N9-B section supersedes the then-offline-only Gamescope status. Steam/Proton and long-duration GPU stability remain untested. N8-C/N9-A package-signature scope is recorded in their stage evidence, not inferred from this older Mesa-signature note.

## Historical baseline

N5B was the first successful minimal systemd PID1 bring-up. Its reports, pause handoff, and captures remain historical evidence; their older “second reproduction not done” statements are superseded by the N5C evidence above. The old pause record remains in the repository as history and is not the current milestone.

## N8-B — direct Freedreno XR24 physical presentation (2026-09-29)

**N8-B PASS — FREEDRENO GPU-RENDERED XR24 FRAME PRESENTED ON PHYSICAL DISPLAY THROUGH DRM/KMS.** In the reused N5C systemd session, the XR24-only harness selected EGL native visual XR24 (`0x34325258`), used a GBM XR24 BO, rendered on Mesa Freedreno `FD630`, verified four exact GPU-generated RGBA samples, created an XR24 DRM framebuffer, and completed one atomic KMS commit to connected DSI-1 at 1080×2160@60. The user’s exact visual confirmation was “显示正常”.

The live harness is `artifacts/N8-B-DRM-GBM-PRESENTATION/n8b_gbm_kms_xr24-aarch64`, SHA-256 `8bf214803aa18552165ac22ab3e07b09e28b40a5745194488758ca0873e224cb`. Full captured stdout/stderr: `artifacts/N8-B-DRM-GBM-PRESENTATION/live-xr24-20260929-003236.log`, SHA-256 `da7aff8c3de080141636d2c316b79631d9873071f91b0939bf703e9ec71c80c7`.

Finalization resumed harness PID 1819, but its built-in KMS restore returned `EINVAL` (exit 1) and warned that the framebuffer might still be scanned out. No second modeset or manual framebuffer removal was attempted; post-exit KMS framebuffer/resource release is **UNKNOWN**. N8-B’s rendering/presentation PASS and user confirmation remain valid, but display restoration is not claimed. Phone `/run` runtime/firmware/transfer files were removed after log capture, `firmware_class.path` was restored to bytes `0a 0a`, N5C systemd and DRM checks remained healthy, and the persistent N5C exports SHA-256 remained `97f9dd7d3705d027e55f8bf4ee925000e3908054b08e481b4538221e8cbce751`. No persistent phone storage or N5C rootfs write occurred.

**Historical pre-live R1 status (superseded):** Weston 15.0.1-3 offline preparation passed, but the live gate was still pending at that time. This paragraph is retained to preserve the timeline; its “N8-C itself is not PASS” and “presentation not verified” statements are not the current baseline. See [N8_C_WAYLAND_GBM_COMPOSITOR.md](N8_C_WAYLAND_GBM_COMPOSITOR.md), RUNTIME_PREP_R1.md（本地归档）, and the historical `phase0-offline-audit.md`（本地归档）.

## N8-C / N9-A live advancement — 2026-09-29

The N5C systemd baseline remains authoritative. New graphics-stage evidence in the same graphics-capable RAM boot establishes **N8-C PASS** (Weston FD630 compositor, DSI XR24 output, visible Wayland EGL triangle, bounded 180-second client run) and **N9-A PASS** (Turnip Vulkan Wayland vkcube, 6000 frames, natural exit 0, user-confirmed rotating cube). This supersedes earlier statements that Wayland/WSI had not run; it does not promote a new persistent rootfs or imply Gamescope/Steam completion.

Handoff: [N8_C_N9_A_WAYLAND_WSI_HANDOFF_20260929.md](N8_C_N9_A_WAYLAND_WSI_HANDOFF_20260929.md). Both are bounded validations in one independent RAM boot. XB4H format rejection messages, input/quirks, post-exit fbcon restoration and long-term stability remain outside acceptance. Graphics processes and transfer listeners were stopped, firmware search path restored; the phone remains in the N5C systemd RAM session with payloads preserved in tmpfs. No persistent phone storage was written.

## Current graphics milestone state — after N9-C mainline acceptance (2026-10-02)

| Milestone | Current authoritative state |
| --- | --- |
| N8-C | **PASS** — hardware-accelerated Weston/Wayland client was visibly presented on physical DSI-1 in one RAM boot; user confirmed “能看到”. |
| N9-A | **PASS** — Turnip/A630 Vulkan Wayland WSI vkcube completed 6000 frames naturally (RC=0); user confirmed “能看到旋转的立方体”. |
| N9-B | **PASS — scoped single-boot nested Gamescope validation**: Weston DRM/FD630 → Gamescope 3.16.31 SDL host via Wayland → internal Xwayland → `vkcube --wsi xcb --c 6000` on Turnip A630 → forced composition → physical DSI. Client RC=0, Gamescope RC=0, user saw the rotating cube. Native host and direct DRM remain unvalidated; default-explicit-sync native client remains stalled, with a later scoped compatibility PASS recorded under N9-C. |
| N9-C | **SCOPED PASS — independently reproduced across two RAM boots**: Weston DRM/FD630 → Gamescope SDL host → internal Wayland socket → `vkcube --wsi wayland` on Turnip A630 → physical DSI. The frozen explicit-sync-disabled launcher completed its 6000-workload-frame run naturally in both boots (client and Gamescope RC=0); user confirmed the rotating cube in both. Protocol frame requests were measured in the first instrumented pass, not the second boot. This is a compatibility workaround, not a root-cause fix. |

Authoritative merge records: N9B_MAINLINE_MERGE_20261001.md（本地归档） and N9C_MAINLINE_MERGE_20261002.md（本地归档）. N9-C detailed handoff, default-sync negative control, and cleanup evidence remain linked from [PROJECT_EVIDENCE_INDEX.md](PROJECT_EVIDENCE_INDEX.md). The N9-C `HANDOFF_SHA256SUMS` was verified 68/68 during this merge and remains unchanged; the raw run evidence was not edited.

Earlier sequence remains in its evidence-backed scope: N5C is the reproducible minimal systemd baseline; N6 B4–B6 proves the limited display/A630 scanout and basic command-submission milestone; N7-A is two-run GLES offscreen completion; N7-B hardware compute passed but its R2 cleanup caveat remains; N8-A systemd/graphics coexistence and N8-B XR24 presentation retain their documented boundaries. This merge does not silently upgrade the N6/N7 cleanup/completion labels.

## Current project frontier

1. **N9-D Gamescope native Wayland host / `wl_seat` compatibility** is a separate, later single-RAM-boot scoped A/B result recorded below and in `docs/N9_D_N10_CONTINUATION_HANDOFF_20261002.md`; it is not part of this N9-C merge and remains pending its own mainline review/independent-boot reproduction. The earlier offline review found two seat-v8 gates against Weston v7; the candidate A/B evidence must not be rewritten as direct DRM or broad input support.
2. Gamescope direct DRM/session as a separate workstream. The SDL host result does not validate this path.
3. Input, audio, cursor, screen capture, power/thermal, FEX/Box64, Steam, Proton, games, and only then persistent installation/Gaming Mode design.

Last device observation only (not a live guarantee): **2026-09-30 21:43 UTC+08**, COM16 absent, exactly one Fastboot device, product `polaris`. Old volatile RAM PIDs/nonces/RC files are not reusable evidence.

## Safety history correction

The project did not “never perform persistent device writes”: one historical `fastboot erase boot` was executed during M1.5C3 to remove the confirmed WOA/EDK2 boot image. See [M1_WOA_UEFI_CLEANUP.md](M1_WOA_UEFI_CLEANUP.md). Later graphics bring-up used RAM-only boots; no new persistent phone writes were reported in N8-C/N9-A/N9-B. This is historical accounting, not authorization for future writes.


## N9-C scoped native Wayland client compatibility — independently reproduced 2026-10-02

The no-debug compatibility launcher is now the **current validated N9-C test entry** (not a production or final Gaming Mode launcher): SHA-256 `809d29af7eb215d275890bd5ccfd87f753ae592fcdb9a1688d586eb62182faea`. It exports `gamescope_drm_debug_disable_explicit_sync=1` and leaves `MESA_LOADER_DRIVER_OVERRIDE` unset. Each tested invocation explicitly unset `WAYLAND_DEBUG` in its calling shell; the script itself does not establish that unset. The older force-wait setting was not combined with this variable.

The compatibility workload has passed on **two independent fresh RAM boots** with the same frozen image (14,508,032 bytes; SHA-256 `4498a77cc145e1768b08ced9d350480ad90db5a06d1d58033b37536ab387da8f`) and same runtime/harness configuration. Boot 1 preserved the default explicit-sync negative control (one native frame request then stall; client RC=143 from controlled stop, Gamescope RC=0), an instrumented compatibility pass (6000 client-direction protocol frame requests; both RC=0), and a same-boot no-debug launcher pass (6000 workload frames; both RC=0). Boot 2 used a fresh D001/D004 sequence, fresh NFSv4.1 RO mount, fresh N5C stage/setup/systemd handoff, runtime redelivery/hash verification, and new process/state baselines; the same no-debug launcher completed a 6000-workload-frame run naturally (client/Gamescope RC=0). Protocol frame count was not measured in Boot 2. User visually confirmed the rotating cube after the no-debug runs. Durations were 100.33 s (same-boot no-debug run) and 100.29 s (independent Boot 2); these are bounded workload durations, not FPS, latency, dropped-frame, or long-term stability measurements.

The current highest validated chain is: **frozen graphics-capable RAM image → D001 rescue → D004 ACM/RNDIS → NFSv4.1 RO Arch ARM64 → N5C systemd → Weston 15 DRM/GBM/EGL → Freedreno FD630 / physical DSI → Gamescope 3.16.31 SDL host → Gamescope internal native Wayland socket `gamescope-0` → Turnip A630 → `vkcube --wsi wayland --c 6000` → Gamescope composition → Weston/DRM-KMS → physical display**. Gamescope's host backend is SDL; the client's WSI is native Wayland and not XCB. Gamescope also starts an internal Xwayland server, but the tested vkcube did not use X11/XCB. Client-native-Wayland must not be confused with a native Wayland Gamescope host.

Explicit-sync advertisement disable is a tested compatibility workaround; `DEFAULT EXPLICIT-SYNC PATH: FAIL / UNRESOLVED`. The underlying failure is not attributed to Mesa, Turnip, kernel fences, wlroots, or Gamescope's commit queue. The N5C root/systemd remains the authority; the observed WSL keepalive/boot-ID continuity coincided with successful NFS restoration across these runs, but does not prove all historical NFS timeouts are fixed.

Outside N9-C's acceptance: Gamescope native Wayland host (later explored separately under N9-D), direct DRM/session, complete SteamOS/Gaming Mode, Steam/Proton, full input/touch/controller, cursor acceptance, audio, screen capture, thermal/power management, suspend/resume, long-term stability, and pixel-perfect/per-present validation. Boot 2 logged PipeWire `client.conf` missing and screen-capture unavailable, XKB warnings, `NO CURSOR IMPL XDG`, and Xwayland's natural-shutdown Broken pipe; Xwayland also reported glamor GBM setup failure and software acceleration fallback, but the vkcube client used native Wayland WSI and Turnip. These warnings did not prevent this finite workload and do not prove the whole stack is free of software-rendered components. Cleanup passed, but manually started `udevd` was not separately audited/stopped and there was no post-exit fbcon visual check. N8-B's KMS restore `EINVAL` remains technical debt.

Authoritative merge: N9C_MAINLINE_MERGE_20261002.md（本地归档）. First-run evidence remains under `artifacts/N9C-NOSYNC-20261002/` and `artifacts/N9C-R2-NODEBUG-20261002/`; independent Boot 2 evidence is under `artifacts/N9C-INDEPENDENT-R2-20261002/`, with boot gates under `artifacts/N6-N9C-INDEPENDENT-R2-20261002-120727/` and N5C captures under `artifacts/M1.7C-NETWORK-N5C/*20261002-120*`. The Boot 2 evidence manifest was verified 98/98. `N5C` remains the authoritative root/systemd baseline. Cleanup evidence records Weston/seatd/vkcube/Xwayland checks, firmware search path restored by `cmp`, systemd running with failed-unit list empty, NFSv4.1 RO root, and zero non-time block-stat deltas; Gamescope's RC=0 and child-shutdown log are recorded but the cleanup script did not separately verify absence of a process named `gamescope`. Last observed device state was a systemd RAM session; this is not a current-state guarantee.

## N9-C independent reproduction — mainline accepted (2026-10-02)

**N9-C SCOPED PASS — Gamescope SDL-hosted native Wayland Vulkan client compatibility path independently reproduced across two RAM boots.** The earlier “pending mainline review” wording in the handoff is historical and is superseded by this accepted mainline record. The no-debug compatibility launcher completed the 6000-frame workload naturally in the same-boot repeat and a fresh independent RAM boot; both had client/Gamescope RC=0 and user-confirmed physical display. This remains client-native-Wayland under a Gamescope SDL host, not a native-Wayland Gamescope host or direct DRM result.

Authoritative merge and evidence: N9-C mainline merge（本地归档）, [independent reproduction handoff](N9_C_REPRODUCIBLE_NATIVE_CLIENT_HANDOFF_20261002.md), and evidence roots `artifacts/N9C-NOSYNC-20261002/`, `artifacts/N9C-R2-NODEBUG-20261002/`, and `artifacts/N9C-INDEPENDENT-R2-20261002/`. N5C remains the authoritative minimal-systemd baseline. Explicit-sync root cause, Gamescope native host, direct DRM, and Steam remain outside this PASS.

## N11 Bluetooth controller / UHID status — 2026-10-03

- **Bluetooth pairing — SCOPED PASS:** the specified `8BitDo Ultimate 2C Wireless` (`02:00:00:00:00:01`) completed BLE pairing/bonding, service resolution, encryption, and one successful connection in the reviewed private BlueZ runtime. Historical `ENOSYS` cause remains unresolved.
- **UHID kernel capability — PASS (RAM-only):** only `CONFIG_UHID=m` was added in the isolated module candidate; `insmod` returned 0 and `/dev/uhid` registered as `10:239`. Visibility from the private BlueZ namespace is **NOT VERIFIED** by retained status evidence. Frozen boot image/kernel baseline and persistent modules tree were not changed.
- **Historical R6 controller attempt:** BlueZ first reported `hog_new() Unable to create UHID`; after the RAM-only UHID module was loaded, that attempt's later reconnect failed with `Connection refused` and produced no gamepad input node. This is a valid negative result for that attempt, not the latest gamepad status. The subsequent N11 gamepad record reports a separate scoped evdev/application-input PASS; cross-boot bond persistence and Steam Input remain unverified. See the input matrix below and [gamepad evdev record](N11_GAMEPAD_EVDEV_PASS_20261003.md).

See [N11 progress](N11_DIRECT_DRM_INPUT_AUDIO_POWER_PROGRESS_20261002.md), [sanitized pairing/UHID addendum](N11_CONTROLLER_PAIR_UHID_ADDENDUM_20261003.md), and mainline merge record（本地归档）. This update does not change N11 RTC registration scope, ADSP/audio status, suspend/resume status, touch findings, or Gamescope findings. Raw Bluetooth captures that may contain bond keys are intentionally not reproduced here.

## N11 input status — 2026-10-03

| Input path | Current status | Scope / limit |
| --- | --- | --- |
| Physical touchscreen → Weston `wl_touch` | **SCOPED PASS** | Focused Wayland touch client; independently observed on two RAM boots. Does not validate Gamescope touch or complete multitouch/gesture/calibration. |
| Bluetooth gamepad → HID/UHID → evdev | **PASS** | Physical gamepad controls were identified and read through evdev; see the N11 gamepad record. |
| Gamepad LS/RS events | **PASS** | Event checks passed in the documented RAM session. |
| Gamepad app direct-evdev inside Gamescope | **CROSS-BOOT SCOPED PASS** | Technical application-input runs in independent RAM boots. Later `crossboot-pad-03` ran 180 s, client/Gamescope RC=0; user confirmed visible response and LS/RS on this run. The earlier boot archive lacks a separate retained visual-confirmation record, so do not claim human-confirmed visual feedback in both boots. `SYN_REPORT=2261` is not FPS. `crossboot-pad-01/02` failures remain recorded. |
| SDL Joystick API / GameController API | **SCOPED PASS** | Same physical VID:PID `2dc8:301b` exposed through both API views; 180 s RC=0. Counts are overlapping views of the same input and must not be added; complete mapping is not verified. |
| SDL runtime dynamic dependency | **DOCUMENTED** | `sdl2-compat → SDL3`; runtime also loaded base `/usr/lib/libudev.so.1.7.14`, which static `DT_NEEDED` alone did not capture. |
| Steam Input | **NOT VERIFIED** | SDL API probe is not Steam Input validation. |
| AULA-F87 5.0 pairing/HID | **PASS, current RAM session** | `02:00:00:00:00:02`; Paired/Bonded/Connected=yes, Trusted=no. This pairing identity is distinct from the existing RAM bond used by the later controlled reconnect test. |
| AULA-F87 keyboard evdev | **PASS, current RAM session** | HID keyboard registered as event4 and was classified `ID_INPUT_KEYBOARD=1` after a bounded temporary udev trigger. |
| AULA-F87 → Gamescope/Wayland keyboard → XKB → visible application response | **CROSS-BOOT SCOPED PASS** | Application input reproduced across independent RAM boots. The resumed stock-Gamescope run had input but full-session RC=134; the controlled seatd-sync run completed 120 s with 108/108 and client/Gamescope RC=0. A separate same-boot reconnect run later passed; see next row. |
| AULA same-boot controlled reconnect + post-reconnect application input | **SCOPED PASS** | On the same B6 RAM boot with an existing RAM-only bond, bounded BlueZ and udev classification active, two explicit disconnect-completion-gated reconnects each held about 60 s; final 120 s app run recorded 65 presses/65 releases, client/Gamescope RC=0 and user-confirmed visible response. This is not automatic reconnect, cross-boot bond persistence, or long-term RF stability. |
| Keyboard special/all keys | **NOT VERIFIED** | Scope remains tested ordinary keys, modifier and directional interaction only. |
| AULA automatic / power-cycle / sleep-wake reconnect; long-term RF stability | **NOT VERIFIED** | The accepted reconnect scope is only two controlled same-boot cycles with completed-disconnect gates and approximately 60 s holds. The earlier R3 CLI abort remains preserved; BlueZ reason and HCI reason namespaces are not interchangeable. |
| Persistent Bluetooth bond across boot | **NOT VERIFIED** | The reconnect run reused an existing RAM-only bond; no persistent bond or cross-boot bond behavior was tested. |
| Gamescope normal exit + automatic visible fbcon restore | **CROSS-BOOT SCOPED PASS** | Two independent RAM boots; accepted Attempt02 completed the real 600-frame Vulkan client with client/Gamescope/outer launcher RC=0, fbcon visible 1080×2160@60, blank=0, and user-confirmed green restore text. This covers the tested normal-exit path only. |
| Gamescope candidate scope | **LIMITED** | `c309af17…fa5ba546` addresses DRM-fd/RMFB and seatd dispatch/close ordering on the tested completion path; it does not include the session-active listener source fix or initialization-failure coverage. |

Application-input acceptance requires positive evidence: `input count > 0`, expected event balance/consistency (for this keyboard, presses > 0, releases > 0, presses == releases), and visible user feedback when that is part of the test. Client/Gamescope RC=0 alone is not input PASS. The R3 zero-input run remains a failure despite both RCs being zero.

The keyboard viewer subtitle remains hard-coded as `AULA-F87 3.0`; device identity comes from pairing/udev evidence identifying AULA-F87 5.0. Stock Gamescope's earlier keyboard run logged `drmModeRmFB failed: Bad file descriptor`; the later seatd-sync run is a tested-path result, not proof all exit/failure paths are fixed. The cross-boot restore result covers only the accepted normal-exit workload. The KD mode interpretation erratum is authoritative: `KD_MODE=0` equals the `KD_TEXT=0` constant and supports text mode at that sample; it does not establish the historical display failure's cause. Do not promote `KD_GRAPHICS` as a confirmed root cause. Codex remote compaction failures are documented as a tooling/conversation-continuity incident; the current conversation is usable, but permanent resolution and proxy causality are unconfirmed. See N11 cross-boot input/Gamescope merge（本地归档）, [AULA reconnect lifecycle record](N11_AULA_RECONNECT_R3_R4.md), keyboard merge（本地归档）, and [resume checkpoint](N11_RESUME_CHECKPOINT_20261003.md). N5C remains the authoritative systemd/rootfs baseline; these results do not modify its persistent policy or the frozen B6 image/kernel.

**Input-classification lifecycle debt:** the R3 observation linked an expired bounded `udevd` and a recreated AULA HID node missing `ID_INPUT_KEYBOARD=1` with zero application input; restoring bounded udev and reclassifying the actual AULA nodes preceded recovery. This is a supporting association, not proof that udev caused the Bluetooth abort or was the sole cause of zero input. A production session must provide a reliable udev/hotplug classification lifecycle rather than depend on a manually bounded daemon.

## N10-R1 touch candidate — 2026-10-02 (pending mainline review)

Matched RMI4 modules supplied in RAM resolved the missing touchscreen registration: Synaptics S3330/event3, real evdev 11 down/up, then Weston/libinput → focused Wayland touch client 5 down/262 motion/5 up with human-confirmed visible feedback. One existing RAM boot only; planned 120-second GUI timeout RC124. Scoped touch pass does not include keyboard/controller, multitouch, calibration, Gamescope native-host touch or independent boot reproduction. See [touch handoff](N10_R1_TOUCH_INPUT_HANDOFF_20261002.md). RMI pair retained in RAM after graphics/transfer stop, firmware restoration and systemd/RO root/zero-block-delta checks. Native Gamescope host remains unvalidated; its new stock source build is in progress.
## 2026-10-02 N9-D candidate result — pending original-window merge

New independent RAM boot on the frozen N7A/B6 image reached unchanged N5C minimal systemd with NFS root RO. Gamescope 3.16.31 source build stock and seat-v7 candidate passed isolated ARM64 build and independent exact ELF-provider closure review. Single controlled native-host A/B in the same Weston/RMI session: stock RC1 at Wayland input objects/thread initialization; candidate entered native Wayland backend, ran native Wayland vkcube6000 on gamescope-0/Turnip630 with client0 and Gamescope0, and user confirmed rotating cube. Scope: **native Wayland HOST nested under Weston, single boot, explicit-sync advertisement disabled**. Not direct DRM/session; default explicit-sync rootcause remains open. See [combined handoff](N9_D_N10_CONTINUATION_HANDOFF_20261002.md) and live review（本地归档）. This candidate entry does not supersede authoritative N5C or constitute original-window mainline merge.

## 2026-10-02 N10 independent touch repeat — scoped evidence recorded

Same N10 module and focused Wayland touch client payload passed a second independent RAM boot: S3330/event3 re-registration and Weston association, 20 down / 4600 motion / 20 up in protocol trace, user-visible touch feedback again confirmed. RC124 is planned120s observation timeout. This supports a scoped Weston touch-path PASS across two independent RAM boots; complete input, Gamescope native-host touch, calibration and long-term behavior remain open. Original N10 R1 acceptance/manifest remains unchanged; R2 records are in N9-D live-r2 and combined handoff.

## 2026-10-04 N11 input + normal Gamescope teardown scoped closeout

**N11 INPUT + NORMAL GAMESCOPE TEARDOWN — SCOPED CLOSEOUT.** Only these bounded sub-scopes are closed; the N11 umbrella remains open for audio, power, RTC, suspend/resume, battery, thermal and other work.

- **AULA input:** application-input path remains **CROSS-BOOT SCOPED PASS**. The same-boot controlled reconnect is **SCOPED PASS** only for two completed-disconnect-gated reconnects using an existing RAM-only bond with bounded BlueZ/udev classification, followed by a 120-second application run with 65 presses / 65 releases, client/Gamescope RC=0 and user-confirmed response. Automatic reconnect, power-cycle/sleep-wake, long-term RF, random-address coverage, persistent bond across boot and all BlueZ failure paths remain NOT VERIFIED; the first post-pair disconnect root cause is unresolved. R3's `le-connection-abort-by-local`, five-second sampling blind spot, and 0/0 application-input failure remain authoritative negative evidence. A successful RC alone is not an input pass. The udev classification lifecycle is a real prerequisite/debt, but is not established as the Bluetooth abort cause or unique root cause.
- **Gamescope normal exit / visible restore:** accepted Attempt02 on independent RAM boot `00000000-0000-4000-8000-000000000005`, distinct from `00000000-0000-4000-8000-000000000006`, used the frozen B6 image, Gamescope candidate and launch/client wrappers. The real native Wayland Vulkan client ran 600 frames; client, Gamescope and outer launcher returned 0. fbcon was active/enabled at 1080×2160@60 with blank=0, and the user confirmed seeing the automatic green restore text. Together with the prior independent boot this supports **CROSS-BOOT SCOPED PASS for the tested normal-exit path**, not all teardown paths.
- **Attempt01 remains NOT PASS:** `gamescopereaper` was missing and the client never started. Its RC/restore markers do not qualify as a workload pass. Attempt02 used the seven-package `deliver-runtimes-complete-r3.ps1`; the six-package helpers and `complete-r2` are not authoritative. Attempt01's initial blank=4 is not a valid-workload recovery observation; Attempt02 began with blank=0.
- **Explicit-sync and KD boundaries:** the compatibility path disables client explicit-sync advertisement; the default explicit-sync first-frame issue remains UNRESOLVED, not fixed. `KD_MODE=0` is the measured value and equals the `KD_TEXT=0` constant, supporting text mode at that sample; `KD_GRAPHICS=1` is a constant, not an observed mode. Neither this nor the valid Attempt02 result proves the earlier display failure's cause.
- **Frozen authority / evidence:** B6 image SHA-256 `4498a77cc145e1768b08ced9d350480ad90db5a06d1d58033b37536ab387da8f`; Gamescope candidate `c309af17e1cd444d20fe3a6839fdda0eae680a08c13ad0bf5e58c741fa5ba546`; launcher `6acb957be464d5ea005d69d96ecfd1a869e20b6d4b256c303da9d690ad00d4e6`; client wrapper `4d5d3cb0cf8fb22229669c13de38db30de93db45dffe9653660d2cfbf16c3b7f`. The closeout manifest verifies 9/9 listed entries. Detailed handoff and raw evidence are linked from [PROJECT_EVIDENCE_INDEX.md](PROJECT_EVIDENCE_INDEX.md) and the N11 mainline merge（本地归档）. Frozen evidence/manifests and N5C/B6 authority remain unchanged; this was a documentation-only merge.

Remaining Gamescope paths NOT VERIFIED: all initialization failures, session-active asynchronous paths, forced kill/SIGKILL and all suspend/resume teardown paths. Steam Input, automatic keyboard reconnect and persistent bond are NOT VERIFIED. Next stage: offline review of the ADSP-only candidate, exact firmware and module closure under `artifacts/N11-AUDIO-POWER-R1`; only after user-entered Fastboot, a fresh RAM boot and N5C gate is one ADSP probe authorized. ADSP `running` alone is not ALSA, speaker or audio PASS. N11 as a whole is not complete.

## 2026-10-04 N12 ADSP remoteproc — CROSS-BOOT SCOPED PASS

This update supersedes earlier ADSP offline-only/not-booted/next-probe wording. N11 input + normal Gamescope teardown scoped closeout is already documented above; do not repeat its second boot. N5C/B6 authority is unchanged: the ADSP-only image is a separately reviewed RAM-boot candidate, not a replacement baseline.

- **Accepted scope:** QRTR-before-PAS startup reproduced in two independent RAM boots, `00000000-0000-4000-8000-000000000007` and `00000000-0000-4000-8000-000000000008`. Both passed N5C gates; QRTR and ADSP probe RC=0; exactly one matching `adsp` remoteproc had firmware `qcom/sdm845/Xiaomi/polaris/adsp.mbn` and `state=running`, with kernel firmware-load/up evidence. Both had thirteen five-second-interval running samples over about 60 seconds and final read-only running confirmation.
- **Retained first failure / correction:** boot `00000000-0000-4000-8000-000000000009` failed at QMI handle initialization despite PAS insmod=0. Frozen `CONFIG_QRTR=m`, AF_QIPCRTR socket dependency, absent QRTR runtime, and successful same-image QRTR-before-PAS comparisons support closing this observed startup blocker as missing QRTR core runtime loading. This is not a claim that every QMI service works.
- **Cleanup boundary:** the unchanged original ADSP script left an extra newline in the empty firmware search-path value. Both successful flows preserve that failed byte comparison and perform the reviewed exact-empty-value cleanup; final byte comparison passes. The accepted flow includes this supplemental cleanup, not the old probe script alone. CDSP is an existing DT node; its missing firmware/offline state is separate and unverified.
- **Integrity / safety:** [N12 reproducible handoff](N12_ADSP_REPRODUCIBLE_HANDOFF_20261004.md) and its frozen closure manifest verified 13/13 entries. Tests were RAM-only, root NFS read-only, with zero measured non-time sda–sdf read/write/discard deltas and unchanged taint 4608. No current-device availability or all-storage-path guarantee is implied. Prior N11 closure still verifies 9/9; AULA manifest remains 7/8 with the known ARTIFACT_REVIEW mismatch, preserved without rehashing.

**Next audio gate:** Q6 transport/service/DAI readiness after verifying actual running ADSP and APR/RPMSG topology, then separately machine card and physical speaker routing/output. Q6, ALSA card, machine DAI and speaker are NOT VERIFIED. ADSP running is not audio PASS; long-duration stress, crash recovery and suspend/resume remain NOT VERIFIED. N11/audio/power as a whole is not complete. This mainline synchronization is documentation-only, with no live device action.


## N13 QRTR-SMD transport checkpoint — 2026-10-04

Single-boot SCOPED PASS: first insertion of the reviewed qrtr-smd module bound IPCRTR to qcom_smd_qrtr in the healthy N12 R3 boot. ADSP remained running; ten APR samples and final inventory were empty. QCOM_PD_MAPPER is disabled in the frozen configuration; the auxiliary mapper device exists without a loaded mapper. Missing mapper is a next-test candidate, not a confirmed unique cause. No Q6/DAI/card/speaker acceptance. See [N13 checkpoint](N13_QRTR_TRANSPORT_CHECKPOINT_20261004.md), [porting architecture](PORTING_ARCHITECTURE.md), and [historical documentation addendum](DOCUMENT_REVIEW_ADDENDUM_20261004.md). N5C and previous scoped results remain authoritative.


## N14 mapper / APR / Q6 / DAI — 2026-10-04

Single-boot SCOPED PASS in the healthy N12 R3 boot: loading the isolated PD mapper bound its actual auxiliary driver and published the four required OF APR services; subsequent dependency-ordered Q6 load bound four APR drivers and three specific platform DAI/routing devices. A 13-sample 60.41-second hold retained ADSP/mapper/Q6 readiness. This supersedes N13 APR-empty as the current state, while retaining that negative evidence. No ALSA card exists on the current DT, and no PCM/speaker output is verified. Next: reviewed CPU-only MultiMedia1 machine-card DT candidate/new RAM boot. See [N14 result](N14_PD_MAPPER_Q6_DAI_RESULT_20261004.md). No cross-boot mapper/Q6 or suspend acceptance.


## N15 machine card / MultiMedia1 PCM frontend — 2026-10-04

Single-boot SCOPED PASS in fresh boot `00000000-0000-4000-8000-00000000000a`: reviewed CPU-only DT candidate booted through N5C, rebuilt ADSP/QRTR-SMD/mapper/Q6 prerequisites, then bound sound to msm-snd-sdm845. ALSA exact model, MultiMedia1 playback/capture and control/PCM nodes registered. Thirteen samples over 60.66 seconds retained ADSP/Q6/card readiness, exact empty firmware path and measured zero block deltas. This supersedes N14's current no-card state; it does not replace frozen N5C authority or establish same-image cross-boot audio reproduction. No PCM was opened; no codec/backend/speaker, long stress or suspend acceptance. See [N15 result](N15_Q6_MM1_PCM_CARD_RESULT_20261004.md). Next: prove board hardware/backend wiring before a separate speaker-route candidate.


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

### N25 ongoing update — charger observation and diagnostic gates (2026-10-05)

Phone observation boot 00000000-0000-4000-8000-00000000000f: USB input telemetry/ADC formula SCOPED PASS; no charger configuration writes. Next boot 00000000-0000-4000-8000-000000000010: inhibit test correctly stopped before write because command readback was already inhibit; no active→inhibit transition PASS. Idle battery current magnitude around1.3mA with online USB, CPU20s load changed battery current and voltage; retain as scoped read-only observation, not bypass acceptance. Source revealed FG fallback status sign inconsistent with get_current convention, independent candidate not yet runtime-tested. Charge-control source in CHGR_CFG2 remains to be measured before interpreting command bit as actual charger enable.

Authoritative N5C/N24 remain unchanged. See N25_POWER_AUDIO_EXECUTION_20261005.md and artifacts/N25-CHARGER-INHIBIT-R1-20261005/LIVE_VALIDATION.json. Audio remains not physical playback PASS.
### N25 FG fallback STATUS fix: negative-load SCOPED PASS (2026-10-05)

Boot6dd1536b-2087-4d4d-8cc7-e51e5a666e1f, changed FG KO9b49213978019f95e4109adea16457cfc600b061655fea42e84eadd8be982bb4 only. Nine current<-10mA CPU-load points report Discharging rather than prior Charging; current numerical scaling/sign untouched. Positive-current, zero, charger-reference priority and crossboot not verified. No charge switch write; N5C/N24 authoritative baselines unchanged. Detailed scope: artifacts/N25-FG-STATUS-R1-20261005/LIVE_VALIDATION.json.
## R3 真机通过：独立停充控制且 USB 输入保留（限定验收）

2026-10-05，新RAM boot 00000000-0000-4000-8000-000000000011，镜像884810d3...597fdc及包ace1dbab...ae6fc4f校验通过，BusyBox语法检查通过，probe RC0。插入参数allow_hw_to_sw_inhibit=1，probe仍无充电配置写；初始CFG2 c3/CMD00/FV79/FCC28/PRE06，容量92%、温度39.3°C、USB SDP在线，满足预先冻结门槛。

仅一次inhibit-charge请求成功（write RC0、script RC0）。完整pre/post snapshot证明CHGR_CFG2 c3→03，其余CFG2位保留；CMD00、FV79、FCC28、PRE06全字节未变。属性读回auto [inhibit-charge]。六次两秒间隔观测USB online均1、charger status均Not charging；USB电流313105–331523µA、电池电流-976至-1464µA，温度始终39.3°C。初始charger status Full，故不能把此轮写成“主动充电被终止”验收。

验收SOURCE_TO_SOFTWARE_INHIBIT_SCOPED_PASS：可以在保留USB输入的情况下选择软件来源并保持充电命令关闭。没有AUTO/启充/恢复/负载测试。实用旁路的高负载维持、绝对电流校准、原硬件来源恢复、安全充电启动、跨boot保持仍NOT VERIFIED，通用自动充电窗口策略继续禁用。

完整证据phone-evidence-complete.tar.gz SHA2563e1566090936d890738796dc0fe1eb6a9ebee17054b93f7b038810117a838be9，设备/主机匹配。validate-live.py安全解包并验证全部门槛，LIVE_VALIDATION.json记录六样本；probe前到最终归档，sda–sdf六设备所有diskstat字段相同。无flash/erase/format、没有UFS写入证据。

终态明确：手机当前为纯RAM救援、充电来源software、充电命令disabled，USB在线。该PMIC配置是否跨重启保留未知，不假设RAM重启自动恢复。后续先独立审查原来源恢复/安全充电合同，再决定低功耗与负载实验、充电窗口策略；音频R3仍host候选，未部署也未实际出声。
N25 1–6完整验收推进：参见N25_ITEMS_1_TO_6_ACCEPTANCE_20261005.md。R3停充控制scoped PASS；电脑USB单CPU负载近零电流验收FAIL（电池仍参与供电）。策略26项主机测试通过，Polaris能力未开放；完整会话休眠仍未运行。新证据不可扩大为整体旁路/安全充电完成。

N25 R4新boot0635fb4d...只读保护配置scoped PASS，实际CFG2回到c3（不是所有重启恢复保证）；JEITA_EN1f，WD_CFG00。FG阈值读回0/10/45/60°C。没有启充或安全充电验收。终态详见N25_POWER_AUDIO_EXECUTION_20261005.md与R4 LIVE_VALIDATION.json。

N25 BATTID一次ADC观测scoped PASS：按driver整数公式70kΩ，OEM识别容差匹配ATL68k范围（并非电池型号/健康证明）。boot5b27c4fc...、证据685dbeff...78200bf66，未启充。当前1–6仍未全完成，详见执行记录。

最新用户固定策略：真实SOC >=99%停充，表显100%，<=97%恢复（98%保持），真实SOC不改，normal模式不得绕过Polaris上限；仍host开发、capability未开放。R5过压软件解码正常路径scoped PASS，安全启充/自动策略/完整休眠仍未验收。详见执行记录。

N25 R6 read-only JEITA observation scoped PASS, boot1773de69-09b6-4748-a97e-5d85a58f8cd9. No safe automatic charging PASS: compensation/source protection contract remains open. See N25_CHARGER_JEITA_R6_RESULT_20261005.md.

Latest charging direction: preserve existing hardware-controlled charging; reserve bypass only, defer fixed99 automatic activation. Default profile disabled/nonfixed; fixed99 experimental profile separately disabled.37 host testsPASS. See N25_CHARGE_INTERFACE_RESERVED_20261005.md.

## Attempt02 — local RAM root population accepted, handoff pending (2026-10-06)

Boot 00000000-0000-4000-8000-000000000012, same reviewed local-root image. Exact archive transfer/hash PASS; one population RC0, read-only 3GiB tmpfs root, MemAvailable2519680kB. Critical hashes and bounded AArch64 Bash/systemd-version smoke match; PID1 still rescue init. Complete diskstats before/after identical. Complete dmesg device/host hashes match; baseline is exact prefix, no new fatal signature in delta. Early Call trace predates experiment.

D004 600-second window expired during attempted TCP evidence export; that file is empty/FAILED. Same boot recovered through D001/COM3, then paced compressed serial exported both full dmesg files with matching hashes. No new Fastboot required at this point. Root and archive tmpfs retained; no handoff or suspend executed. No charging writes or automatic99% policy enabled. Full result and limitations: artifacts/N25-LOCAL-RAM-ROOT-LIVE-R2-20261006/RESULT.md. Next gate is owned-download cleanup review followed by minimal Arch/systemd RAM-root handoff, before any full-session suspend.
## 2026-10-06: Arch RAM-root minimal systemd and awake RTC PASS (scoped)

Boot 00000000-0000-4000-8000-000000000012 retained. Exact owned download tmpfs normally unmounted, root remained3GiB-capped ro tmpfs. PID1 switched to Arch Bash then systemd using N5C-derived masked minimal runtime; tty service and USB network active, NFailedUnits0, no NFS mounts, six UFS read/write/discard deltas0. Available memory~3.2GiB. ARCH_RAM_ROOT_MINIMAL_SYSTEMD_SCOPED_PASS.

One exact-ABI RTC module insertion RC0; rtc0 wakeup enabled. One +10s awake alarm delivered CPU IRQ0->1 and auto-cleared, RTC counter advanced12s. RTC_REGISTRATION_AWAKE_ALARM_SCOPED_PASS. Initial script incorrectly included hardware IRQ identifier in absolute sum; raw before/after lines independently show0->1, future harness parser corrected. RTC probe hctosys reset system clock to1970; relative counter proven, accurate date not proven.

Full-session suspend remains NOT RUN: restore graphics/input on this local-root session, add reviewed battery telemetry and mandatory validation runtime (python3 currently absent), then establish physical recovery readiness before arming. No charging controls/bypass/99% policy enabled. Full evidence and continuation contract: artifacts/N25-LOCAL-SYSTEMD-R1-20261006/RESULT.md. Frozen N5C/N24 baselines untouched.

## 2026-10-06 R3 增量：minimal RAM-root suspend 通信异常 / HOLD

新boot 00000000-0000-4000-8000-000000000013 已独立复现 Arch readonly RAM-root systemd；FG-only遥测、醒着状态RTC alarm、隔离Python验证器设备fixture均通过。休眠前完整证据已导出并核对SHA256。

Minimal suspend R1因无trip thermal zone的glob处理停在预检，未写alarm/state；R2仅修nullglob及独立capture目录。后台启动后超过预定唤醒窗口，没有串口完成标记，被动接收0字节。用户随后报告屏幕为「控制台」，旧画面/新增内容尚待区分。当前是通信未恢复HOLD，不能称RTC失败、内核resume失败或suspend PASS；R2内部capture未导出。停止进一步设备命令与重复实验。完整图形会话休眠仍未运行。原硬件充电保留，旁路/99%自动策略未启用。

当前续接入口：R3阶段记录（本地归档）。此前日期项为历史状态，以本增量作为当前状态。

照片增量：实体屏幕显示 s2idle entry→exit 约1.14秒，之后 n5b-tty.service正常退出；主机ping可达。更新为 EARLY_SUSPEND_RETURN_WITH_TTY_SERVICE_EXIT；60秒RTC唤醒未验收，R2内部capture/统计未导出。临时tty unit Restart=no；TTY hangup与后台manager生命周期为待验证假设，不是最终根因。参见同一R3记录及保存的用户照片。

## 2026-10-06 R4 最新：独立采集smoke PASS，休眠取证HOLD

## 2026-10-06 R5 增量：修正导出路径，完整无休眠导出PASS

boot74a5d776-2c6b-47fb-99af-5e76f71d6212，同一readonly Arch RAM-root systemd启动成功；原exporter按guard正确部署，unit只sleep2后调用hook。实际TCP一次传输15776字节，设备/电脑SHA25635bc3c42a903a381e93a95d8e2db93de6490621aea647d349338ac6ca36c1c0a及boot匹配，15成员安全解包。最终unit Resultsuccess/MainStatus0/listener0，ttyactive/failed0/UFS读写discard差0，休眠计数0/0。**无休眠导出SCOPED PASS；实际休眠/RTC仍未通过。** 本boot健康，当前尚未加载FG/RTC。参见R5结果（本地归档）。用户正式1～12路线及执行范围“完善1～7、正式开始8～11”见[N25路线](N25_STAGE_1_TO_12_ROUTE_20261006.md)。下方R4条目为历史记录。

**后续照片已补齐**：PM entry936.261229→exit937.371851，约1.11秒提前返回；测试主进程status=2/INVALIDARGUMENT，导出control进程status=25，unit result=exit-code。说明独立manager运行到失败退出，export hook确实失败；25与路径guard错误相符。具体测试失败行/wake source/RTC与post计数未取回，仍非RTC自动唤醒PASS。先修采集并做无休眠完整导出smoke。以下“观察待补”为照片前的过程状态。

新boot 00000000-0000-4000-8000-000000000014：同一readonly RAM-root systemd恢复成功。独立PID1采集服务在调用shell结束后完成12秒smoke，PPID1、stdin=/dev/null、专属cgroup、Result=success；无休眠计数变化。FG-only、awake RTC、验证器设备正负fixture再通过。阶段证据31e6c6d3884612cd19da20c71efe864b6fa7fd98bbe953a70c47ec261da098a2设备/主机匹配。

随后单次独立服务休眠启动请求成功，但65秒后TCP证据通道拒绝连接，串口只读检查25秒无完成标记；停止发送命令/重复实验。审查发现root集成exporter路径与其自身guard不一致；若hook执行会在监听前退出25。这是采集错误，不是设备休眠根因。实际harness/mem/RTC/退出结果未知，用户屏幕观察待补。下一步先修路径一致性并做无休眠导出smoke。详见R4实际结果（本地归档）。原充电保留，无旁路/99%自动策略；完整图形会话休眠仍未验收。

## 2026-10-06 R6 最新证据与历史结论更正

真实休眠后完整证据已导出并通过长度/hash/boot/安全解包检查。success 0→1、fail 0、RTC IRQ 1→2、RTC经过61秒、uptime经过61.47秒，支持一次约60秒RTC自动唤醒。原harness因将动态温度误当固定type而退出1；修正后的host validator仍HOLD于输入online证据缺失，不宣称完整电源/图形会话PASS。

**历史更正：此前R3/R4仅凭printk约1.1秒差认定EARLY_SUSPEND_RETURN不成立，撤回该分类。** frozen printk/sched_clock不包含完整休眠时长；旧boot缺少RTC/uptime完整日志，仍未验收。原失败记录保留。

当前续接以 [R6实际证据与验收修正](N25_R6_RESUME_EVIDENCE_REVIEW_20261006.md) 为准。原硬件充电保留，旁路预留、自动策略关闭。Steam、Steam Input、Proton与Gaming Mode正式开始准备，未真实上屏验收。

## 2026-10-06 N26 CPU 低温持续性能实验：用户暂停

N26已完成纯ACM RAM rescue下小核18点、大核7点的10秒初筛，25个完整case；大核1459.2MHz被用户暂停中断，不算PASS。完整case所采最高48.1°C，包含中断case最高48.8°C；电池最高37.8°C。原频率上限已恢复，无本轮负载进程；69109字节完整证据包主机/手机hash一致并安全解包。

**长期性能模式未验收、未启用。** 5/15分钟、双簇、图形/FEX与跨boot验证未做。接口配置与合同已预留，不能当成产品控制服务/UI完成。当前用户要求暂停，仅保存证据和报告；以 [N26暂停交接报告](N26_CPU_PERFORMANCE_PAUSE_REPORT_20261006.md) 续接。

## 2026-11-05 N37-gfx-only R1：USB 存活——显示/GPU 路径排除

不启动 Steam/FEX、同配置 gamescope（identical DRM/seatd/firmware/render/grant 参数）下跑原生 aarch64 vkcube 满 600s：**USB 全程零事件**（watcher 0 transition、接口绑定 ping 900/900 OK、UDC 始终 configured、NFS 证据流连续落盘），dmesg 零 vblank/DPU 错误，峰温 ~45.9°C（R12 Steam 时 76°C）。判定 `USB_SURVIVED_GAMESCOPE_ONLY`：N37 里看到的显示挂死是 Steam/FEX 载荷副作用而非原因；第一嫌疑收窄为 Steam+FEX 载荷特有的内存压力/FEX 路径/WebHelper 活动，待下一个单变量隔离。结果文档：[N37_GAMESCOPE_ONLY_CONTROL_R1_20261105.md](N37_GAMESCOPE_ONLY_CONTROL_R1_20261105.md)。

## 2026-11-05 N37 收敛 R2/R3：内存压力与 FEX 均存活

R2 (gamescope+vkcube+~2.8GB tmpfs 压力+读churn)：跑满 600s，USB 零事件；内存压力假设无支持（旁证：NFS 流 i=0 后停滞=压力真实生效）。R3 (gamescope+FEX+x86 vkcube，FEX_ROOTFS/GuestThunks/freedreno ICD 全真)：x86 cube 经 FEX 选中 Turnip A630 跑满 600s，USB 零事件；FEX 仿真路径排除。剩余差异化：Steam 特有软件路径（PV/WebHelper/proxy 流量）或功率包络（R12 峰 76°C vs 对照 ~46°C）。下一发：包络匹配测试（8x yes CPU burn + vkcube）。

## 2026-11-05 N37 收敛 R4/R5：包络排除、流量回放中断

R4 (gamescope+vkcube+8x taskset yes 满核+GPU)：SoC 峰 ~90°C 持续 ~10min（远超 Steam 76°C），USB 零事件；`GUARD_BATTERY_AT_OR_ABOVE_40C` 安全终止（设计行为），**功率/热包络假设证伪**。R5 (gamescope+vkcube+3x curl 200MB HTTP 拉流 + steam-home NFS RW churn) ~03:34-03:40 运行 ~6min 跨过 2min 死亡窗，USB 零事件 → `USB_SURVIVED_TRAFFIC_SCOPED`，RNDIS 大流量假设无支持。

## 2026-11-05/06 N37 Steam 栈内部二分（r13-r16）：收敛完成

- **r13**（Steam `-cef-disable-gpu`）：新签名 B——枚举全程 OK 但数据面 ~4.5min 永久饿死（WebHelper 软渲染 CPU 爆炸）。CEF GPU 决定死法形态。
- **r14**（Steam 去 4 个 proxy env）：**签名 A 第四次复现** @~2min15s 枚举死+Code43 → 代理假设证伪。
- **r15**（steam.sh→sleep 590，其余全保留）：600s 全绿 → wrapper 栈（setpriv/dbus/FEX/PV env/代理）无罪。
- **r16**（webhelper→sleep stub，其余同 R12）：全窗口零签名 → **steamwebhelper+CEF GPU = 签名 A 必要触发**。

**收敛结论**：签名 A 必要条件 = gamescope 会话 + Steam 本体 + steamwebhelper（CEF GPU 开）。排除项：GPU/显示负载、内存压力、FEX 仿真、功耗包络、RNDIS 流量、代理 env、wrapper 栈。剩余机制层：CEF 多进程 Vulkan/ANGLE 经 FEX thunks 对 Adreno/dwc3 的相互作用（待内核态取证）。详见 `docs/N37_STEAM_R15_R16_BISECT_RESULTS_20261106.md`。
