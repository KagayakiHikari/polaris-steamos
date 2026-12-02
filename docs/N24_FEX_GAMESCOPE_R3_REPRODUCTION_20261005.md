# N24 R3 — FEX Vulkan / direct DRM Gamescope 独立启动复验

日期：2026-10-05，Asia/Shanghai。R1 历史失败与冻结证据保持原样。

## 当前验收状态

软件链已在两个不同 boot ID 中正常执行；本次正常退出及自动 fbcon 收尾通过。实体全屏旋转画面、退出后的恢复文字仍待用户观察确认，不能提前写为 physical PASS。

链路：FEX x86_64 vkcube-wayland → guest Turnip → gamescope-0 → ARM64 Gamescope / Turnip → seatd / card0 → DSI-1 1080×2160@60。

本次 Boot ID：00000000-0000-4000-8000-00000000000e。
上一软件 PASS Boot ID：00000000-0000-4000-8000-00000000000d。

## 改动及前置恢复

用户手机已是 Fastboot，按原 artifact review 启动同一 127e2413... 冻结 RAM 镜像，D001(COM3)→D004(COM16)→NFS→Arch→systemd，N5C 验收通过。没有重新构建 kernel/DT，不执行 flash/erase/format。

只修正入口的 debugfs 前置条件：启动前确认挂载并可读取 DRM state。保留 R2 使用的 WLR_LIBINPUT_NO_DEVICES=1、关闭 explicit-sync 宣告和 force-orientation normal。没有输入设备，因此本次只验收图形。

R3 入口与日志使用新 /run/n24-r3；已有运行包位置按原 /run/n22-fex、/run/n22-gpu、/run/n23-wsi、/run/n24-gamescope 恢复。旧冻结主机文件不修改。

所有源运行包哈希重新匹配，清单见 PAYLOAD_REVIEW.json。复合传输包 SHA256：3443741292d611506b79c2ec56b11e2870ec9a4347b7a8d11c221160e0975b38。R3 入口包 SHA256：8ad9018f7f08ce60e41642510c614c8f248f16df18ad45549826970f381e5eb6。

## 软件结果

- ARM64 Gamescope 选中 Turnip Adreno 630，打开 card0，选择 DSI-1 1080×2160@60。
- FEX 子进程连接 gamescope-0，x86_64 guest Turnip、Vulkan loader、Wayland client 映射保存。
- vkcube-wayland 请求 1080×2160、3600 帧，client RC=0。
- Gamescope RC=0，outer RC=0。
- seatd、Gamescope、FEX vkcube 测试进程均已结束；processes.after 的唯一匹配行是检查用 grep 本身，验证器明确排除观察者并保留原记录。
- firmware_class.path 与保存字节一致。
- 自动恢复检测到 blank=4，切回 0；FBCON_VISIBLE_RESTORE_RC0。
- DRM state：allocated by=[fbcon]，active=1，1080×2160@60；fb0 blank=0。
- systemd failed units 为空，无新增 Kernel panic/Oops/BUG/Call trace。
- sda–sdf 的读取、写入、discard/flush 非时间计数差均为 0。

## 证据

artifacts/N24-FEX-GAMESCOPE-R3-20261005。
phone-evidence.tar.gz SHA256：7e885b7c5425a957d163d4ee65e34068a1e26b7840b6c3eb1a67506075167820，主机/手机一致。
live-evidence/ 为安全路径检查后解包；LIVE_VALIDATION.json 给出逐项结果，validate-live.py 可验证同一 archive 与解包文件一致性。

## 保留边界与下一步

这不是 default explicit-sync 修复、Steam/Proton PASS、X11 加速或输入验收。Xwayland glamor 回退、PipeWire screen capture 缺配置、immediate flip 不支持等原限制保留。完整异常退出、suspend 图形恢复、长期负载仍未完成。

收到用户实体画面和自动恢复文字确认后，补录原话并更新主线状态。当前停留同一 Linux 会话，测试已经结束，NFS 服务保留；无需用户立即重启。若用户错过观察窗口，可再运行相同冻结入口，不改变驱动或协议设置。
## N24 最终验收 — 2026-10-05：SCOPED PASS

FEX x86_64 Vulkan → gamescope-0 → ARM64 Gamescope direct DRM → DSI-1 1080×2160@60 实体全屏 PASS。R4 用户确认「全屏，立方体正常旋转」，正常退出后确认「能看到绿色恢复文字」。client/Gamescope/outer RC=0，自动 fbcon 可见恢复、固件路径恢复、无残留、failed units 0、UFS 计数差 0。关闭前述 physical confirmation pending。

软件执行跨两个 boot 复现；视觉及此 FEX 入口自动可见恢复仅第二 boot 完成，不扩大为双 boot physical PASS。保留关闭 explicit-sync、无输入设备模式及其他 scope 限制；Steam/Proton 尚未验收。

详见 [N24 完成报告](N24_FEX_GAMESCOPE_CLOSEOUT_20261005.md)。R4 evidence SHA256：510db2d45e2ac5433eb9a95dfb4b08b8e2015cb8e6293f22076eb680215d9bfc。