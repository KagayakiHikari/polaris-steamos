# N24 — FEX Vulkan → direct DRM Gamescope 完成报告

日期：2026-10-05，Asia/Shanghai。

## 正式结论

**SCOPED PASS — FEX x86_64 Vulkan 客户端在 direct DRM Gamescope 内全屏实体显示，并正常退出、自动恢复可见 fbcon。**

用户在 R4 运行期间确认「全屏，立方体正常旋转」，正常结束后确认「能看到绿色恢复文字」。因此 R1/R3 文档中的实体确认 pending 已由本报告关闭；历史失败记录和冻结证据不修改。

链路：FEX x86_64 vkcube-wayland → guest Vulkan loader / Turnip → gamescope-0 → ARM64 Gamescope / Turnip → seatd / DRM card0 → DSI-1 → Mi MIX 2S 实体屏幕。

## 实际验证

- 内外尺寸及客户端请求：1080×2160；DRM 输出 DSI-1 1080×2160@60。
- R4 使用 R3 的同一入口逻辑，仅改为独立日志目录 /run/n24-r4，客户端请求运行 3600 帧。
- FEX maps 包含 guest x86_64 libvulkan_freedreno.so、libvulkan.so.1.3.275、libwayland-client.so；不是 native libvulkan-host thunk 验收。
- client RC=0，Gamescope RC=0，outer RC=0。
- 正常退出后 DRM state 确认 fbcon 拥有 framebuffer，blank=0；FBCON_VISIBLE_RESTORE_RC0，实体绿色文字确认。
- firmware_class.path 字节恢复一致；测试进程无残留；systemd failed units 0。
- 无新增 Kernel panic/Oops/BUG/Call trace；UFS 非时间读写/discard/flush 计数差全 0。

## 跨启动结论

软件执行已在两个不同 boot 中通过：

1. 00000000-0000-4000-8000-00000000000d：R2 软件路径 PASS；当时实体确认未完成，debugfs 缺失导致恢复文字 gate 未通过。
2. 00000000-0000-4000-8000-00000000000e：R3 软件执行及自动恢复 PASS；R4 同 boot 再运行，实体全屏与恢复文字均用户确认。

因此「软件执行跨 boot 复现」成立；**不是两个 boot 都有实体视觉确认**，也不是两个 boot 都已验证此 FEX 入口的自动可见恢复。

## 修复与保留限制

启动前检查 debugfs 挂载并确保 DRM state 可读，关闭了上一入口的恢复检查前置条件缺失。保持：

- Gamescope patched ELF c309af17e1cd444d20fe3a6839fdda0eae680a08c13ad0bf5e58c741fa5ba546。
- gamescope_drm_debug_disable_explicit_sync=1；默认 explicit-sync 问题仍 unresolved。
- --force-orientation normal；WLR_LIBINPUT_NO_DEVICES=1。本轮不是输入验收。
- 纯 RAM 临时运行包、Arch RO NFS root、guest RO NFS root；没有刷写或持久安装。

原始 Attempt01 的无输入初始化失败及 listener assertion 保留。异常退出、suspend 图形恢复、长期负载、性能、Xwayland GPU 加速、音频、Steam/Proton 均不在此 PASS 范围。PipeWire screen capture 缺配置及 Xwayland glamor fallback 警告仍保留。

## Evidence / 重现入口

- R1 artifact review 与软件记录：artifacts/N24-FEX-GAMESCOPE-R1-20261005。
- 新启动恢复与自动退出：artifacts/N24-FEX-GAMESCOPE-R3-20261005，R3 入口包 SHA256 8ad9018f7f08ce60e41642510c614c8f248f16df18ad45549826970f381e5eb6。
- 实体验收：artifacts/N24-FEX-GAMESCOPE-VISUAL-R4-20261005。
- R4 入口包 SHA256：1f6d47f079ee7a22d09ed09721f599e5d752955ba0c1db8118c2d37d9c57a014。
- R4 phone-evidence.tar.gz SHA256：510db2d45e2ac5433eb9a95dfb4b08b8e2015cb8e6293f22076eb680215d9bfc，手机/主机一致。
- LIVE_VALIDATION.json、USER_VISUAL_CONFIRMATION.json、USER_RESTORE_CONFIRMATION.json 保存校验结果与用户原话；validate-live.py 可复查。

按 R3 冻结包恢复运行环境，启动前保证 N5C、RO guest mount、无其他 compositor/seatd、固件及二进制 hash 正确；执行 R4 launch.sh。native compositor 和 guest ICD 分开，只在 FEX child 清除 native LD_LIBRARY_PATH 并保留 Gamescope 注入 socket。所有板级尺寸/方向仍是 polaris 实验配置，不能当作其他设备默认值。

## 最终设备状态与下一步

手机保持同一 Arch Linux RAM 会话；图形测试结束，控制台绿色文字可见，固件路径已恢复，NFS keepalive 保留。无需现在重新进入 Fastboot。

下一阶段可以设计独立可写 HOME、非 root 用户及 x86/i386 依赖闭包，再启动 Steam 客户端；此报告不表示 Steam 或 Proton 已可用。