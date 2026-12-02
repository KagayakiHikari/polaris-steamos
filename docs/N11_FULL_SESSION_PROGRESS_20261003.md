# N11 图形退出、应用输入、音频与电源推进记录

状态：进行中。此文档不宣布用户要求的全部功能已完成。

## 新启动基线

2026-10-03，手机确认 Fastboot 后，使用原冻结 B6 镜像进行 RAM-only boot。

- 镜像 SHA256：`4498a77cc145e1768b08ced9d350480ad90db5a06d1d58033b37536ab387da8f`。
- RAM boot 证据：`artifacts/N6-N11-FULL-R1-20261003-150819`。
- N5C 各阶段证据：`artifacts/N11-FULL-SESSION-R1/boot-b6-r1/`。
- D001 → D004 → IPv4 → NFSv4.1 RO → Arch → systemd PID1 全部通过。
- failed units 为 0；sda–sdf 非时间字段读写/丢弃计数增量为 0。
- 未 flash、erase、format，未触碰 bootloader lock/GPT/EDL。

本次启动在约 0.348 秒已发生 DSI PHY clock orphan reparenting 的 disable/unprepare WARN。后续 taint 为 4608，包含 WARN 与外部模块位。该 WARN 早于蓝牙测试，不能归因于蓝牙，也不能称本次内核完全无警告。完整摘录见 `bt-warning.log`。

## Gamescope 退出对照

实验保持原 B6、相同 runtime、seatd、normal orientation、显式同步协议宣告关闭、600 帧 native Wayland Vulkan workload。仅改变 Gamescope 可执行文件。

| 实验 | Vulkan client | Gamescope | 结果 |
| --- | --- | --- | --- |
| Stock R1 | RC0 | RC0 | 退出后 5 条 drmModeRmFB BadFD；无残留图形进程；KMS 恢复 fb86 `[fbcon]` |
| RMFB candidate R1 | RC0 | RC0 | BadFD 为 0；无残留图形进程；KMS 恢复 fb86 `[fbcon]` |
| 同 boot RMFB candidate R2 | RC0 | RC134 | 新的 libseat 消息错误，随后 session active listener 断言；KMS 仍恢复 `[fbcon]` |

候选只修改 `DRMBackend.cpp`：KMS fd 关闭前标记无效，关闭后 framebuffer 析构不再对无效 fd 发 RMFB；仍对有效 fd 的真实 ioctl 失败记录错误。内核关闭 DRM file 本身释放该 file 的 framebuffer IDs。

候选 binary SHA256：`1cae3791b8e305756d4725461526dbb537a2e71be2772e5c548c77d718fffd63`；patch SHA256：`57b3da3ac50a53673410823a4fec4f4edd32045c5530ed62f7d368ca3ff69dfa`。构建和 56-object ELF 闭包审查见 `artifacts/N11-DIRECT-DRM-R1/rmfb-close-r1/BUILD-AND-ARTIFACT-REVIEW.md`。此候选不包含另一份 listener unwind patch。

R2 第一处失败是 child 正常退出之后：

```
Unexpected response: expected background event, got opcode 32772
Could not read and queue events: Bad message
Failed to dispatch libseat: Bad message
Could not poll connection: Broken pipe
wlr_session_destroy: active.listener_list assertion
```

seatd 的退出是测试 harness 收尾结果，不能仅凭最后一行把根因写为 seatd 被外部提前停止。进一步源码分析尚在进行。因此 **完整退出尚未验收**，不能因 R1 一次成功就宣布关闭。

退出恢复的当前技术证据是：fbcon 已绑定，tty1 active，DRM active/enabled，XR24 framebuffer 1080×2160@60。已写入 `N11 DISPLAY RESTORED` 文字等待用户实屏确认，尚不能将寄存器/KMS 状态等同于亲眼确认。

Stock + candidate R1 的完整手机证据已导出：`artifacts/N11-FULL-SESSION-R1/exit-evidence-r1.tar.gz`，手机与主机 SHA256 一致：`742a828875ad7163e3607f44e22aa6211133f9b0e3ac9a2c4c88c4275ebc911c`。R2 完整串口日志：`r2-first-failure.log`；手机 R2 archive 也已导出并核对 SHA256：`52dcedf2f382f6ec92241a59d6af93e38b9f407a7c2e83976ffcab584c5bb9b7`。

进一步源码审查支持退出竞态：wlserver 事件线程执行 libseat dispatch，与 compositor 退出线程的 close_device 共享未加锁的 seatd connection。前者应接收异步事件，却读到了后者同步关闭请求的 reply。

已在 RMFB baseline 上只增加 shutdown ordering 修复：先在现有 Wayland lock 内请求事件循环停止，再释放 lock，等待现有 atomic 的 false/notify_all，最后销毁 DRM backend。关闭设备时事件循环不再 dispatch 同一 libseat connection；没有删除错误检查或 listener 断言。新 binary SHA256：`c309af17e1cd444d20fe3a6839fdda0eae680a08c13ad0bf5e58c741fa5ba546`，增量 patch SHA256：`f2474333418640871e27d9684fe283022564c28d1ab194bf0d745aad28fed1b2`，审查在 `artifacts/N11-DIRECT-DRM-R1/seatd-sync-r1/`。

此新候选已完成三个同 boot 独立进程启动的 600-frame native Wayland Vulkan 测试。三个 client RC 与 Gamescope RC 全为 0；Unexpected response、libseat dispatch/poll/device close errors、assertion、drmModeRmFB failed 均未再出现；seatd/Gamescope 无残留，最终 KMS active fbcon 1080×2160@60。此结论是 **同 boot 的有界 workload 技术通过**，不是跨 RAM boot 的复验，也不是 suspend/任何应用退出路径的全面保证。物理文字恢复再次请求用户确认。

## 手柄与键盘

恢复了原九个蓝牙模块、已验收的 Polaris rampatch/NVM、临时 controller address、UHID 与 BlueZ 私有 RAM namespace。QCA UART setup 完成，BlueZ readiness/controller identity gates 通过。

原手柄目标是 `02:00:00:00:00:01`、VID/PID `2dc8:301b`，前轮已验证 LS/RS 各三次 press/release。本次用户进入配对模式后观察到同名手柄 `02:00:00:00:00:08`。最初扫描模板既受历史固定地址限制，又存在把 DEL 行误当发现记录的问题；已保留失败，并改为新发现/实时 info gates。原 BlueZ 私有 namespace 的 900 秒正常寿命到期后，用同一 runtime 重启。

之后实时 info 确认 `1A` 是准确名字、HID1812/Battery180f 的 LE Public device，定向 pair 成功，Paired/Bonded/Connected 均 yes，Modalias `usb:v2DC8p301Bd0001`，UHID evdev 注册为本次 event4。证据 `current-target-pair.log`、`current-pair-result.log`。仅为本次会话将 bond 状态保存到手机 RAM 0700/0600，未导出密钥、未持久写入手机储存。尚未验证本次实际操作或实屏反馈。

RMI 触屏已恢复为本次 `event3`，故手柄 event node 重新发现为 event4。新 R3 node addendum 接受明确 eventN，C viewer 仍强制核对手柄 VID/PID；不会把 touch/keyboard 当作手柄。R3 viewer SHA256：`008d8a25916817ab1f1a058ff2cfaf58e8e9c9640f797c997f64539f1a8134f3`。计时在独立 trial 的 READY marker 后启动，正常事件循环收尾，最终报告事件/帧计数。

pad-01 因 Root 把 node client stage 到错误文件名而在 child exec 阶段失败，Gamescope RC0 不是应用通过。已校正为 launcher 实际引用 `/run/n11-gamepad-viewer-r3-node.sh`，保留 pad-01。

pad-02 用户回复“开始”后，uptime 1865.52 秒释放 READY，完整 180 秒计划结束，client RC0 / stock Gamescope RC0。最终 `frames=272 abs_events=325 key_events=66`，其中 frames 是 SYN_REPORT 事件帧，不是 GPU fps。LS=317、RS=318 各有两次 press/release。用户对覆盖左右摇杆、按钮、扳机和 LS/RS 画面反馈的问题回复“没问题”“正常识别”。因此 **实际手柄操作 → 本应用的 evdev 读取 → native Wayland 提交 → Gamescope → 物理屏幕响应已通过本次验收**。程序直接读取 evdev；尚不是 SDL/Steam 对手柄识别的验收。

手柄与新退出修复三个测试的完整 phone archive 已导出并核对 SHA256：`51e73a0ccc21dad36ed7848e012b7c33a71ed4cd91e29ec8f243df31ab7b55a5`，位于 `verified-input-exit-r1.tar.gz`。采样 uptime 2815.59，boot ID `00000000-0000-4000-8000-00000000001e`，failed units 0，taint 4608 未新增，sda–sdf 非时间增量全部 0，firmware path 恢复 `/run/n11-bt/firmware`。

指定键盘为 `AULA-F87  3.0`（用户原文）。独立 Wayland/XKB viewer 已构建、审查并 stage，binary SHA256：`bd420a1f327d491111dd01fdebaeb30f63629266d46a2d7257ab70694de10e0f`。程序显示当前 symbolic key、focus、down/up 与累计计数，不保存逐键序列/输入文本。尚未运行，不能标记键盘 PASS。

用户确认最初观察的 AULA-F87 5.0 也是他的键盘。后续扫描同时见到稳定 Classic 3.0 地址 `02:00:00:00:00:09` 和变化的 5.0 广播地址，固定旧 BLE address 不适合继续复用。当前使用有界 retained KeyboardDisplay agent，仅对已指定设备发起配对。Classic 3.0 第一次在 BR/EDR connect 阶段失败 status 0x04 / ConnectionAttemptFailed，未进入 passkey 阶段、未生成 keyboard input node。用户已请求重试，扫描窗口已重新开启；不能把 bluetoothctl 退出码当作配对成功。

## 音频、电源、温控、suspend

ADSP-only 镜像、六模块闭包、Polaris firmware 及 RAM stage 脚本已在主机审查，未在本次 stock B6 启动部署。下一次独立 RAM boot 才测试 ADSP；成功后执行只读 audio inventory。

本机 `androidboot.hwlevel=MP` 强烈对应 pinned Xiaomi MP DTS include 链，缩小 TAS2559 reset 候选为 GPIO14，排除直接套用 p0 GPIO8。但是 Linux machine card、TAS DAI/clock/firmware/calibration 图仍未闭合。未探测 GPIO、未启动 amplifier、未播放声音。证据与限制见 `artifacts/N11-AUDIO-POWER-R1/POLARIS_MP_SPEAKER_TOPOLOGY_REVIEW_R2.md`。

当前 `/sys/class/power_supply` 为空；`/sys/power/mem_sleep` 仅 `[s2idle]`。温度约 35–40°C 是传感器读数，不能视作完整电源/持续游戏热管理验收。燃料计候选与 charger 控制分开；RTC 注册与正确时钟/闹钟/唤醒也分开。真正 suspend 将在 fresh RAM rescue root 测试，不能以当前 NFS root 做首次 suspend。

## 接续顺序

1. 保留 R2 失败证据，定位 libseat 第一个消息错误；单独修改、同 workload 再测，不能单纯删除断言后宣布修复。
2. 指定手柄与 AULA-F87 键盘的本次输入链均已有后续 scoped application-level 结果记录；如需扩大结论，应分别做独立 RAM-boot 复现、特殊键/重连及 SDL/Steam Input 验证，不把现有单次结果当作这些项目的通过。
3. 导出本次新增证据和最终 health 后，人工进入 Fastboot，独立 ADSP-only RAM boot，验证 remoteproc running 与 audio inventory。
4. 在音频图/板型证据闭合后准备实际 speaker candidate；燃料计、RTC wake、RAM-root suspend 分别独立实验。

所有 PASS 应区分主机 artifact review、一次真机技术通过、同 boot 重复与独立 RAM boot 重复，最终实屏/声音/输入确认单独记录。

## 2026-10-03 — AULA-F87 5.0 keyboard application input final status

This later result supersedes only the earlier keyboard paragraphs above that said pairing/testing was pending. It does not change gamepad, touch, audio, RTC, ADSP, suspend, thermal/power, or Gamescope teardown findings.

The actual target was **AULA-F87 5.0**, address `02:00:00:00:00:02`, Bus 0005, VID/PID `3554:FA07`, Modalias `usb:v3554pFA07d6701`, HID service `1812`. Pairing output and paired-info record `Pairing successful`, Paired/Bonded/Connected=yes, Trusted=no, battery 78%. The kernel registered keyboard event4, additional input event5 and mouse event6. Event4 initially reused the former gamepad event number and stale udev data said `ID_INPUT_JOYSTICK=1`; a bounded temporary `udevd` was started and only event4/5/6 were triggered, after which event4 reported `ID_INPUT_KEYBOARD=1`. N5C's persistent systemd/udev policy was not modified or promoted to a new baseline.

Viewer R1 failed before surface creation with `MISSING_WAYLAND_KEYBOARD_OR_KEYMAP` (client RC=3). R2 added one protocol roundtrip but still checked keymap before surface creation and failed with `MISSING_WAYLAND_KEYMAP` (client RC=3). Both are retained as valid negative evidence. R3's sole core logic correction was asynchronous Wayland keyboard/keymap sequencing: create and map the surface first, then wait in the existing bounded event loop for `wl_keyboard`, keymap and focus; release READY/start measurement only when XKB state and keyboard focus are ready. It is not a Bluetooth, kernel, or Gamescope fix. ARM64 build passed `-Wall -Wextra -Werror`; binary SHA-256 `4a074e8d11843526a03eb1c1ce2e1b86e7c9520e54385cf38a8059dafe9acd02`.

R3 received `KEYMAP_EVENT format=1 size=35572`, then `KEYMAP_READY`; at uptime 15558.92 it began measurement. The user physically tested A, direction keys, Space, Enter and Shift, and confirmed that names/counts changed normally on the phone. The bounded 120-second plan ended naturally with `reason=planned-duration ready=1 presses=162 releases=162`; client RC=0 and stock Gamescope RC=0. This is a **SCOPED PASS in one RAM boot** for the tested physical keyboard → Bluetooth → HID/UHID → keyboard evdev → libinput/Gamescope → `wl_keyboard`/XKB → visible application feedback chain. The viewer's rendered subtitle is hard-coded as `AULA-F87 3.0`; device identity instead comes from paired-info and event4 attributes, which identify AULA-F87 5.0.

Boundaries: all keys/special keys, reconnect, automatic or reboot persistence, cross-boot reproduction, SDL mapping and Steam Input are **NOT VERIFIED**. Stock Gamescope still logged `drmModeRmFB failed: Bad file descriptor`; RC=0 does not establish clean teardown. Final health snapshot at uptime 15723.19 reported systemd failed units 0, taint 4608 unchanged, sda–sdf non-time block deltas 0, firmware path restored to `/run/n11-bt/firmware`, and KMS fbcon at 1080×2160@60 active/enabled. BlueZ and udevd were bounded temporary services; no persistent system policy was added. Pairing/bond state was RAM-only; no persistent phone storage write.

Evidence and hashes are indexed in [PROJECT_EVIDENCE_INDEX](PROJECT_EVIDENCE_INDEX.md) and summarized in N11 AULA-F87 mainline merge（本地归档）. The frozen `KEYBOARD_PASS_MANIFEST_20261003.json` verified 6/6; the evidence archive SHA-256 is `a1be9b841ae7fa916707d83efa2a57215511234f7574de3c52d95cdd71b8e326`. The archive is evidence, not a durable `/run` path or cross-boot state.
