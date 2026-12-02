# N24 — FEX Vulkan inside direct-DRM Gamescope

日期：2026-10-05（Asia/Shanghai，主机日期；没有修改手机 RTC）

## 当前结论

**软件执行路径 SCOPED PASS；实体屏幕确认待用户回复。**

在既有 N5C RO NFS/systemd 会话上，FEX x86_64 vkcube-wayland 连接 ARM64 Gamescope 的 gamescope-0，选中 Turnip Adreno 630，正常完成 3600 帧设置的运行。client、Gamescope、outer launcher 返回码均为 0。该结论不代表 Steam/Proton、性能、跨启动或输入已完成。

## 设备与运行方式

- Mi MIX 2S / polaris / Snapdragon 845 / Adreno 630。
- Boot ID：00000000-0000-4000-8000-00000000000d，延续 N22/N23 当前启动。
- 不经过 Weston；seatd → /dev/dri/card0 → DSI-1 1080×2160@60。
- Gamescope 内外请求尺寸均 1080×2160，--backend drm --force-orientation normal --expose-wayland --force-composition。
- gamescope_drm_debug_disable_explicit_sync=1；unset WAYLAND_DEBUG。
- 本轮没有加载输入设备，R2 显式使用 WLR_LIBINPUT_NO_DEVICES=1，仅验收图形。
- 全部新增设备文件在 /run；未执行 flash/erase/format、持久安装或分区修改。

## Artifact 审查及依赖

复用 N11 已验收的 Gamescope direct DRM 正常退出补丁二进制，SHA256：
`c309af17e1cd444d20fe3a6839fdda0eae680a08c13ad0bf5e58c741fa5ba546`。

N9-B 原始基础包和 library/xkbcomp/reaper 三个 addendum 哈希均匹配。独立重建主机 staging，N22 原生 Mesa/Vulkan 优先提供 ARM64 库，N23 N8-C runtime 提供 seatd/XKB。89 个递归 ELF 对象的 AArch64/DT_NEEDED 检查无缺失；这不是所有符号/动态插件的静态证明，实际运行提供补充验证。

运行包 SHA256：`3d0acef99df4d19d5a98345f8b0d9b2a2795100b3e958c320b4cdb03bbceadd4`。
入口包 SHA256：`e5b246521655f5fb725fc78d359787b73db9d378f1a7c59c4e2faa12802fcd5d`。

主机 staging：/home/project-user/mix2s-steamos-build/host-candidates/n24-fex-gamescope-r1。
设备 staging：/run/n24-gamescope。
详细来源：artifacts/N24-FEX-GAMESCOPE-R1-20261005/HOST_REVIEW.md、archive-review.json、closure.json。

## 实验与失败证据

### Attempt 01 — 客户端启动前失败

libinput 无输入设备 → Failed to start backend → wlr_backend_finish listener assertion → Gamescope abort。这是输入后端初始化失败，不能归因于 FEX Vulkan；未证明 FEX 客户端运行。保留 attempt01.log/start.log。

### Attempt 02 — 单变量允许无输入设备

只设置 WLR_LIBINPUT_NO_DEVICES=1，其余镜像、runtime、显示尺寸、Gamescope/FEX 二进制、ICD 不变。

- Gamescope 选中 ARM64 Turnip Adreno 630，打开 card0，选中 DSI-1 1080×2160@60。
- 子进程日志：GAMESCOPE_CHILD_WAYLAND=gamescope-0。
- FEX guest 选中 Turnip Adreno 630；maps 为 guest x86_64 libvulkan_freedreno.so、libvulkan.so.1.3.275、libwayland-client.so.0.22.0。
- 并未证明使用 native libvulkan-host thunk；仍是 guest Turnip 直接执行的路径。
- client RC=0；Gamescope RC=0；outer RC=0。
- seatd 正常断开并退出，firmware_class.path 字节比较一致。
- failed units 为空，无新增内核 Oops/panic/BUG/Call trace。

## Teardown 的准确边界

自动显示文字 gate 报 FBCON_VISIBLE_RESTORE_GATE_FAILED，直接原因是 /sys/kernel/debug/dri/0/state 不存在：本会话没有挂载 debugfs。不能把这个检查前置条件缺失写成 kernel KMS restore 失败。

随后只挂载 debugfs 读取状态：allocated by = [fbcon]、active=1、1080×2160@60；fb0 blank=0。人工执行的收尾入口写入绿色 N24 FEX GAMESCOPE FINISHED 文字。**没有证明此次自动写恢复文字成功**。下一次同配置复验应在启动前验证 debugfs 已挂载，再验自动可见恢复。

## 保留限制

- 用户实体画面确认仍 pending；不可记为 physical fullscreen PASS。
- 单 boot，无跨 boot 复验。
- default explicit-sync 未修复；使用已验收兼容设置。
- 无输入设备模式不是输入验收。
- Xwayland glamor 回退 software；本轮使用 native Wayland guest，不验证 X11 加速。
- PipeWire client.conf 缺失导致 screen capture 不可用，不代表扬声器音频验收。
- Immediate flips 不支持，部分格式/modifier 警告保留。
- 强制终止、初始化失败的所有清理路径未完成；Attempt01 仍是异常路径失败证据。

## 证据与继续操作

phone-evidence.tar.gz SHA256：`1a820f31b0f2be729c10422758a2cae3ba2c4cb365ced06673ed44464672999d`；主机与手机一致。提取目录 live-evidence，验证输出 LIVE_VALIDATION.json。

当前手机仍在同一 Arch Linux 会话，FEX/Gamescope 测试结束，seatd 已结束，firmware path 已恢复。保留 NFS 服务；不要无理由重启、重建内核或改旧冻结证据。

下一步：先接收实体画面确认；然后把 debugfs 的只读检查前置条件加入新入口版本，复验图形与自动恢复。完成 scoped graphics closeout 后再设计非 root、独立可写 HOME 的 Steam 用户态试验。不要把临时 RAM root 或 root 运行当作产品持久化方案。

可移植原则：ARM64 compositor runtime、x86 guest runtime、板级显示方向/尺寸配置分别明确；只在 FEX 子进程切换 guest ICD 和清除 native LD_LIBRARY_PATH，保留 compositor 注入的 Wayland socket。新设备必须重新审查驱动、固件、KMS、ICD、输入和退出恢复，不能继承 polaris 的 PASS。
## N24 最终验收 — 2026-10-05：SCOPED PASS

FEX x86_64 Vulkan → gamescope-0 → ARM64 Gamescope direct DRM → DSI-1 1080×2160@60 实体全屏 PASS。R4 用户确认「全屏，立方体正常旋转」，正常退出后确认「能看到绿色恢复文字」。client/Gamescope/outer RC=0，自动 fbcon 可见恢复、固件路径恢复、无残留、failed units 0、UFS 计数差 0。关闭前述 physical confirmation pending。

软件执行跨两个 boot 复现；视觉及此 FEX 入口自动可见恢复仅第二 boot 完成，不扩大为双 boot physical PASS。保留关闭 explicit-sync、无输入设备模式及其他 scope 限制；Steam/Proton 尚未验收。

详见 [N24 完成报告](N24_FEX_GAMESCOPE_CLOSEOUT_20261005.md)。R4 evidence SHA256：510db2d45e2ac5433eb9a95dfb4b08b8e2015cb8e6293f22076eb680215d9bfc。