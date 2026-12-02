# N11 续接检查点与 Codex 压缩故障记录

日期：2026-10-03，Asia/Shanghai。此文件为新增检查点，不替代旧阶段报告及其哈希清单。

## 本次恢复结果

旧对话日志确认多次 `ContextLimit` 触发远程 compaction v2，响应流报 `error decoding response body`，自动重试未成功。已只读检查 Codex 日志数据库并保存筛选后的 WARN 证据：`artifacts/N11-INPUT-CROSSBOOT-R1/codex-compaction-diagnostic-r1.json`。未导出用户输入、认证文件或密码。

当前对话能响应并完成工具调用，工程工作已恢复；这不是远程压缩故障永久修复的证明。Windows 代理已启用，因果关系未确定。本轮未修改代理、模型、压缩阈值、Codex 配置或历史数据库，未重启 Codex、WSL、NFS 或手机。

官方背景：https://example.invalid/redacted 。压缩用于长会话上下文管理；文档并未确定此次桌面应用传输错误的根因。若旧对话再次在压缩前阻塞，使用此文件和实际 artifact 在短上下文对话继续，保留旧对话。不得通过删除历史或重复执行设备操作来“修复”。

## 权威基础与设备状态

N5C 可重复 systemd baseline 保留；已验收显示、Freedreno、Turnip、Wayland WSI、Gamescope 各链路的原始文档继续有效。当前仅 RAM 实验、NFS 只读 root，不刷写内部存储。

冻结 B6 镜像：`artifacts/N7-A-FREEDRENO-OFFSCREEN/candidate-r1/boot-n7a-r1-b6-freedreno-nfs-test.img`。
SHA256：`4498a77cc145e1768b08ced9d350480ad90db5a06d1d58033b37536ab387da8f`。
当前独立 boot ID：`00000000-0000-4000-8000-000000000006`；前次：`00000000-0000-4000-8000-00000000001e`。
COM16；手机 192.168.7.2，Windows 192.168.7.1；WSL Ubuntu-24.04 NFS。不得为 Codex 故障重启 WSL/NFS。

## N11 实际验收

### 手柄跨启动应用画面：PASS

当前 boot 的 crossboot-pad-03：同一 R3 viewer，180 秒，client=0、Gamescope=0，SYN_REPORT 2261、ABS 5073、KEY 108。用户确认“画面响应正常，LS/RS也正常”。与前次独立启动组成跨 boot 复现。SYN_REPORT 数不是显示帧率。

pad-01 缺触屏/udev 前置条件，pad-02 使用了错误的早期 Xwayland wrapper，均未验收。保留失败证据；恢复冻结 private Xwayland wrapper 后 pad-03 通过。

### SDL 输入 API 前置：PASS，Steam Input 未验收

`artifacts/N11-SDL-INPUT-PROBE-r2` 使用 sdl2-compat + SDL3，持有 GameController/Joystick；VID/PID 2dc8:301b。180 秒实际操作：JOY axis=1843、button=172；CONTROLLER axis=1843、button=118；RC=0，无 hotplug。用户已操作。两种 API 事件不相加作为独立输入数，未逐一验收全部 SDL 按键映射。

证据：`artifacts/N11-INPUT-CROSSBOOT-R1/sdl-final.log`。动态依赖包含 SDL3 和基线 `/usr/lib/libudev.so.1.7.14`，不能只按静态 DT_NEEDED 复制闭包。

### 键盘应用输入跨 boot：PASS；稳定重连仍未完成

前次启动 AULA-F87 5.0 已配对、应用按键计数与画面通过；当前启动出现配对成功后 LE.Connectiontimeout，未形成 HID 节点。后续广播地址变化，新的配对未完成，故不能记跨 boot PASS。取消请求的 AuthenticationCanceled 是人为收尾，不是根因。

用户要求不记录密码。后续测试只收集输入总数，不收集文字、按键序列或原始 HCI 输入数据；RAM bond 密钥不得导出。

新 helper：`artifacts/N11-INPUT-CROSSBOOT-R1/aula-livepair-r1/aula-livepair-r1.sh`，SHA256 `a96d678cd517759b388e35d6e8dace4ec9f06ec34417993800ec549a1d2976a0`。本轮 Root 已阅读源码并在 WSL 执行 fixture，通过。只对 fresh NEW 精确名称、精确 MAC 的 info（Paired:no、HID1812）发一次 pair；不自动回答确认，不 trust/connect。

续接 resumed-01 已实际运行：使用 fresh 地址 02:00:00:00:00:06，pair 成功，GATT ready、input-hog connected、uHID 创建、内核生成 AULA Keyboard/Mouse 节点。随后 BlueZ 记录 disconnected reason 3、ATT Connection reset by peer。该 BlueZ reason 值不直接当 HCI reason 解释。Root 对同一已配对地址发一次 connect，CLI 曾报 le-connection-abort-by-local，后来连接恢复，用户确认“连接正常”。实际重新生成键盘 event3、附加 event5、鼠标 event6；ID_INPUT_KEYBOARD=1。不能将后来的 Connected:yes 当先前 connect CLI 成功，或称断开根因已经修好。

原 R3 launcher/client/ELF live hashes 验证通过，重启已过期的有界 udevd（先确认 stale control 无进程/无监听），仅 RAM。keys-crossboot-resumed-01 实际运行 120 秒，press/release 各 83，client=0，用户确认正常；stock Gamescope 收尾首先报 seatd Unexpected response，随后 dispatch/close 错误与 session-active listener 断言，Gamescope=134。这次应用输入通过，完整会话失败，不可混写。

单变量对照 keys-crossboot-sync-01：只将原键盘 launcher 的 Gamescope ELF 路径及对应 hash 改为已审 seatd-sync 候选，其他参数/客户端/键盘不变。完整 120 秒，press/release 各 108，client=0、Gamescope=0；用户再次确认“正常”。没有列出的 dispatch/seatd/assert/RMFB 错误，无候选/seatd 残留，firmware path 恢复。证据 `keyboard-sync-progress-01.log` 实际包含完整最终门禁 `KEYBOARD_SYNC_FULL_SESSION_PASS`。与前次独立 boot 的完整键盘应用结果组成跨 boot 输入复现。

新 launcher SHA256 `9de2c466a4a907f42e3fa87ff2a1b6e156c9b9269f9a69ac4bd9690937baed8b`，`launch-keyboard-viewer-sync-r1.sh`。不含 assert 抑制或 session-active listener 源码补丁；本对照支持关闭/调度竞争修正对此完成路径有效，不证明所有失败路径或反复热插拔稳定。没有文字/按键序列采集。

当前键盘 bond 已保存到手机 RAM 的 mode600 归档，并更新原 RAM resume 归档；未导出密钥或持久写入。稳定自动重连、已有 bond 跨服务/跨 boot 保持（RAM-only 重启会丢 RAM）尚未验收。首次成功配对后断开仍需继续定位。

### Gamescope 正常退出与可见 fbcon 恢复：当前 boot PASS

候选 ELF SHA256 `c309af17e1cd444d20fe3a6839fdda0eae680a08c13ad0bf5e58c741fa5ba546`。修复关闭 DRM fd 后 RMFB 和 seatd dispatch/close 顺序；不包含 session-active listener 修复，初始化失败路径仍未覆盖。

R2 同一候选执行 600-frame client。恢复后补做实际门禁：Gamescope=0、client=0；没有列出的 seatd/dispatch/assert/RMFB 错误；无残留 Gamescope/seatd；fbcon framebuffer 1080×2160@60，active=1、enable=1，blank=0；KD_TEXT、VT1。

新证据：`artifacts/N11-INPUT-CROSSBOOT-R1/exit-visible-r2-final-resumed.log`，含 `AUTO_VISIBLE_RESTORE_TECHNICAL_PASS`。用户随后确认“能看到这行绿色文字”，指 R2 自动恢复的 `N11 AUTO DISPLAY RESTORED`。因此本次正常退出后的可见恢复通过。

早期仅 plain marker 的 R1 技术门禁通过、物理反馈异常，不能追认。手动绿色文字与 R2 自动绿色文字证据需区分。未测得异常期间 KD 模式，不把 KD_GRAPHICS 当已确认根因。R2 自动收尾配置尚待下一次独立 RAM boot 重复验收。

## 临时运行条件与下一步

BlueZ、udevd、上传 receiver 都有时限，旧 ready 文件/FIFO/PID 不能视为仍存活。恢复前检查进程身份与 ready starttime；不得卸载蓝牙驱动（历史卸载 Oops）。RAM bond resume 使用 `/run/bluez-bond-resume-r1.sh`，归档为 bluetooth/ 结构；密钥留手机 RAM。

优先：新鲜扫描窗口 → AULA 当前广播地址匹配 → 配对/HID → 只计数应用测试 → 同 boot 重连；再复验自动可见恢复的跨 boot 行为。音频 ADSP / machine DAI / 扬声器、电源 RTC/suspend/电池/温控、FEX、Steam、Proton 都未完成，不因当前显示成功而标为 PASS。

证据快照 `crossboot-evidence-r1.tar.gz` SHA256 `669cd88b4e7f03d0265f4ccb613158b740dedd2f74c5bd09bc7b659bc3e1a9d0` 截止旧采样 uptime2113.08，不包含之后的 R2 完整收尾。

新增 `artifacts/N11-INPUT-CROSSBOOT-R1/resumed-evidence-r2.tar.gz`：SHA256 `320bdff149c18f42033947e7e2b9366f267ed55c60f71053132ad245fbe09c40`，手机/主机哈希一致；17 个显式公共日志/退出码/DRM state 文件，安全检查 tar 路径后已解压到 resumed-evidence-r2。包含 stock 键盘退出失败、sync 候选键盘通过及绿色可见恢复 R2 证据。不包含 bond 密钥、密码、输入文字或原始 HCI 数据。
