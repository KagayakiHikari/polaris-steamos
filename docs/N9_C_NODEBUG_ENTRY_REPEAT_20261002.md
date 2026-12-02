# N9-C 无调试日志入口复验交接

日期：2026-10-02，UTC+08。设备 Mi MIX 2S / polaris / A630。

## 本轮结果

**PASS，限定为现有 RAM boot 中的无协议调试日志入口复验。** 冻结的 `launch-native-implicit-sync.sh` 已真正部署执行，而非仅离线生成。用户确认旋转立方体可见，有限 6000 帧 workload 自然结束，客户端 RC=0、Gamescope RC=0。未新增独立启动次数，未验收 Gamescope 原生宿主或 direct DRM。

链路：Weston DRM → Gamescope SDL 宿主（经 Wayland）→ gamescope-0 原生 Wayland client → Turnip A630 → 强制合成 → Weston → 实体 DSI 屏幕。内部 Xwayland 仍按既有配置启动，但客户端是 `--wsi wayland`。

## 改动与冻结输入

前一轮已验证 `gamescope_drm_debug_disable_explicit_sync=1` 隐藏客户端 explicit-sync 协议宣告。本轮执行同一兼容配置的新入口，只取消 `WAYLAND_DEBUG`，没有修改 kernel、DTS、firmware、Mesa/Gamescope 包、rootfs 或 NFS export。

入口 SHA256：`809d29af7eb215d275890bd5ccfd87f753ae592fcdb9a1688d586eb62182faea`。客户端脚本 SHA256：`defa173b98b97c50ef7a0599a4012cd7bc3ce77502ec448132c05f86e7eb40ef`。Weston launcher SHA256：`26797ac7b19902db1103160749c18d5c8ba3da106e92c476628fbd64f59ca2ba`。

开始前重新检查 systemd running、只读 NFS root、无图形进程。WSL boot ID `00000000-0000-4000-8000-000000000030` 未变化，keepalive 和 nfs-server active。未复用旧 RC；本轮清除上一客户端 RAM RC，使用新 Gamescope RC 文件。

## 验证与证据

- workload：原 `vkcube --wsi wayland --gpu_number 0 --present_mode 2 --width 540 --height 1080 --c 6000`。
- 实际客户端 socket：gamescope-0；实际 GPU：Turnip Adreno 630，Mesa 26.2.3。
- Gamescope 日志确认兼容 ConVar 为 1。
- 开始 uptime 1877.76，结束 1978.09，时长 100.33 秒；180 秒 timeout 未触发。
- client 和 Gamescope 均自然 RC=0；用户确认“能看到旋转立方体”。
- 没有开启协议 trace，因此本轮 6000 是固定 workload 完成值，不能声称独立统计了 6000 条协议帧请求；该统计在上一轮已留存。

结构化结果（本地归档）、实际运行日志（本地归档）、人工确认（本地归档）、实验计划（本地归档）。

手机原始归档（本地归档） 包含运行日志、两个 RC、实际入口/客户端及 Weston/seatd 日志；手机/主机 SHA256 匹配：`c3615bad6460fcbf623507a8e984b81e8acaf717c43121fa80e5e17f4266c3ea`。

## 收尾与边界

cleanup.log（本地归档） 记录固件搜索路径逐字节恢复、Weston/seatd/vkcube/Gamescope/Xwayland 无进程、18889 无监听、systemd running 且 failed units 无条目、PID1 systemd、根 NFSv4.1 RO、sda–sdf 六盘非时间 block-stat 增量为零。最终 uptime 2003.44，CLEANUP_COMPLETE。

最后观察手机为 COM16 的 systemd RAM 会话，runtime 保留在 tmpfs；维持 WSL/NFS/keepalive，接手需重新核验。未验收退出后的 fbcon、输入、音频、温控或游戏性能。原 explicit-sync 路径根因仍未确认。

本轮无 fastboot boot、flash、erase、format、EDL、GPT/锁变更或持久 rootfs 修改。已请求用户手动进入 Fastboot，为下一次同镜像独立 RAM 启动做准备；尚未执行该次启动。

## 下一工作

1. 第二次独立 RAM boot，运行同一冻结 no-debug 入口，有限 workload 与人工确认后完整收尾。
2. Gamescope 原生 Wayland 宿主 seat v7/v8 限制已有 Luna 只读候选审查（本地归档）。尚未构建或部署。先审计匹配源码、Meson/Ninja、ARM64 工具链及依赖 sysroot，再决定实验；不把源代码可行性推导成真机 PASS。

本报告提交原窗口审核；N5C 权威基线和既有主线验收范围不变。前轮完整 [N9-C 隐式同步兼容方案报告](N9_C_NATIVE_WAYLAND_IMPLICIT_SYNC_HANDOFF_20261002.md) 保留单变量阴性对照和协议证据。

后续更新：上述 Fastboot 人工请求已完成，同一入口在第二次独立 RAM boot 中通过；最终结果见 [独立复现交接](N9_C_REPRODUCIBLE_NATIVE_CLIENT_HANDOFF_20261002.md)。
