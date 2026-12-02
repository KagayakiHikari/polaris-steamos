# N11 AULA-F87 键盘配对重试 — 2026-10-03

## 范围与状态

手机保持原 B6 RAM boot、N5C systemd、只读 NFS root；boot ID `00000000-0000-4000-8000-00000000001e`。本次未 flash、未卸载蓝牙驱动、未更换内核。仅重启已审 BlueZ 私有 RAM 服务，恢复手机 RAM 中 bond。

用户确认重新快闪后，扫描发现指定键盘的 AULA-F87 3.0 / 5.0。首次 5.0 随机地址 `02:00:00:00:00:05` 请求没有建立连接，主动取消后返回 AuthenticationCanceled / connect failed 0x0e；这是取消结果，不能据此判定原始根因。重新扫描发现新地址 `02:00:00:00:00:02`，实时 Name、input-keyboard、HID1812 gates 通过后定向配对。

## 已证明：配对 / HID 注册

BlueZ 输出 Pairing successful。独立 info：Paired yes、Bonded yes、Connected yes、Trusted no，Modalias usb:v3554pFA07d6701，电量 78%。内核 hid-generic 注册：

- AULA-F87 5.0 Keyboard：event4，Bus0005、VID3554、PIDfa07。
- 同设备附加输入：event5、Mouse event6。

用户反馈“连接正常”。本次 event4 复用了此前手柄节点，旧 udev 数据仍是 ID_INPUT_JOYSTICK=1。启动有界 udevd并仅触发 event4/5/6 后，event4 更新为 ID_INPUT_KEYBOARD=1。未修改 N5C systemd baseline。

配对状态仅备份于手机 RAM 0700目录/0600文件，不导出密钥，断电不保留。

## 应用测试第一失败与最小修改

R1 viewer 在 surface 尚未创建时立即检查键盘/键位表，退出 RC3：MISSING_WAYLAND_KEYBOARD_OR_KEYMAP。R2 增加一次 protocol roundtrip，仍在创建 surface 前退出 RC3：MISSING_WAYLAND_KEYMAP。均保留失败。stock Gamescope 退出的 RMFB Bad file descriptor 日志属于已有独立退出问题，本轮不更换 Gamescope。

R3 移除 surface 创建前的立即 keymap 拒绝，创建/map surface 后在原有有界事件循环等待异步 keymap及focus；READY 只有 XKB state 和键盘焦点均就绪才启动测量。新增日志仅 keymap格式/大小/就绪，不记录逐键序列或输入文本。ARM64 build -Wall -Wextra -Werror通过，binary SHA256 `4a074e8d11843526a03eb1c1ce2e1b86e7c9520e54385cf38a8059dafe9acd02`。其余 Gamescope、库、显示方向、计时相同。

R3 真机收到 `KEYMAP_EVENT format=1 size=35572` 和 `KEYMAP_READY`。uptime15558.92释放 READY，随后 MEASUREMENT_START。120秒完整结果与用户物理画面确认待追加，当前不能把配对成功写成完整应用输入 PASS。

## 证据

主机：`artifacts/N11-FULL-SESSION-R1/keyboard-r5-*.log`，R2/R3源码和构建审查在 `artifacts/N11-DIRECT-DRM-R1/keyboard-viewer-r2` / `keyboard-viewer-r3`。

手机：`/run/n11-keyboard-r1/keys-r5`、`keys-r5-r2`、`keys-r5-r3`；CLI `/run/n11-keyboard-manual-r5/cli.log`。HCI诊断仅保存命令/事件/地址/连接状态白名单，不保存原始packet、密钥或逐键数据。

## 最终验收：本次启动应用输入 PASS

用户对“按 A、方向键、空格、Enter、Shift，手机按键名称和计数是否随操作变化”回复“正常”。程序完整120秒计划结束：`reason=planned-duration ready=1 presses=162 releases=162`，client RC0，stock Gamescope RC0。因此本次已证明：AULA-F87 5.0 蓝牙 → HID/UHID → keyboard evdev → libinput/Gamescope → wl_keyboard/XKB → 应用画面响应。计数不证明每一种特殊键均正确，不代表跨启动/断线重连/Steam输入已验收。

完整公开证据：`artifacts/N11-FULL-SESSION-R1/keyboard-verified-r5.tar.gz`，手机与主机SHA256一致：`a1be9b841ae7fa916707d83efa2a57215511234f7574de3c52d95cdd71b8e326`。归档包含三次viewer试验、配对CLI、最终identity/input/udev/health/KMS，不含bond密钥和原始HCI packet。

最终uptime15723.19秒：systemd failed units0，taint4608不变，sda–sdf非时间block增量均0，firmware path恢复`/run/n11-bt/firmware`；KMS是fbcon、1080×2160@60 active/enabled。stock Gamescope仍有已知RMFB BadFD退出日志，本轮键盘PASS不等价于关闭该技术债。BlueZ与udevd均有界临时服务；本轮不改变持久启动和安装方案。
