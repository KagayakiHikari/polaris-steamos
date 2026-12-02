# N23 FEX Vulkan 全屏真机验收与收尾 — 2026-10-05

## 结论

**FEX x86_64 Vulkan → guest Turnip → Weston → 实体屏幕全屏显示，SCOPED PASS。** 本文更新此前N23的“全屏确认待补”，不改写其历史记录，也不将旧Weston崩溃认定为已修复。

用户明确确认：**“全屏，立方体正常旋转”**。同一次测试客户端正常结束RC=0，命令设置3600帧上限，无WAYLAND_DEBUG。当前验收是同boot的新显示会话；不是跨boot复现、性能标定、Steam/Proton或所有WSI功能的验收。

```text
x86_64 vkcube-wayland
→ FEX2609.1，disablesve
→ guest x86_64 Mesa26.1.6 Turnip / Wayland client
→ ARM64 Weston15 / Mesa26.2.3 Freedreno FD630
→ DRM/KMS DSI-1 1080×2160@60
→ 手机实体屏幕，全屏旋转立方体
```

没有native Vulkan host thunk映射，本次依然是guest driver路径。不能把它改称“原生Vulkan thunk已解决”。

## 本轮实际执行

手机维持原boot `00000000-0000-4000-8000-00000000000d`，COM16，N5C Arch RO NFS/systemd。没有Fastboot重启、kernel/DT修改、flash/erase/format/EDL、内部存储部署。新日志与配置放 `/run/n23-visual`，host新stage `artifacts/N23-FEX-WSI-VISUAL-R1-20261005`，此前N20/N21/N22/N23软件阶段归档没有改动。

复用前轮已验证的compositor-r2与full-client-r4源码，只适配独立RAM日志/socket目录；compositor实际程序仍是 `/run/n23-wsi/n8c-runtime-root-r1c/usr/bin/weston`，Mesa仍来自 `/run/n22-gpu/native`，guest root仍 `/run/n22-guest`。没有更换shader/驱动/格式/modifier/同步协议。新launcher archive SHA256 `44af6fe33f2d8f151b7b3d08db9e1ddc2727d3b2aa9fc20f01aa6a6039816d29`，传输前后核对。

compositor socket `/run/n23-visual/xdg/wayland-n23`；客户端请求1080×2160，guest ICD `/run/n22-guest/usr/share/vulkan/icd.d/freedreno_icd.json`。客户端unset LD_LIBRARY_PATH/FEX_APP_CONFIG/DISPLAY/WAYLAND_DEBUG/MESA_LOADER_DRIVER_OVERRIDE。root给native进程设置core size0，测试有超时、TERM/KILL上限。没有采集键盘输入或密码。

## 验收证据

| 证据 | 实际结果 |
|---|---|
| 用户物理观察 | 全屏，立方体正常旋转 |
| guest客户端 | 选中Turnip Adreno630；正常RC0 |
| live maps | x86_64 vkcube-wayland、guest libvulkan_freedreno、libwayland-client |
| compositor | GL renderer FD630，DSI-1 1080×2160@60 |
| 正常退出 | 客户端结束后Weston仍活着；owned TERM后清理完成 |
| 本轮新compositor崩溃 | 无 |
| 固件路径 | before/final逐字节一致 |
| 控制台 | fb0 blank0，显示恢复脚本执行完成 |
| systemd | failed units0 |
| 内部存储 | N5B检查sda–sdf非时间计数delta0 |
| 内核 | 无新增Oops/panic/BUG/Call trace/GPU hang |
| 温控 | kernel90/95°C、critical110、隐藏flag0保留 |

控制台恢复本轮以退出日志和sysfs验收；没有额外询问用户确认恢复文字，不能把它写成新的一次控制台物理观察。此前N11相关物理验收继续有效但不替代本轮事实。

canonical archive `artifacts/N23-FEX-WSI-VISUAL-R1-20261005/phone-evidence.tar.gz` SHA256 `ed0e6497eb7cbf1ceda2f34a3663e1867b8d3e8da50c05e2c98703456c8756a0`，29安全plain-file/directory成员。`LIVE_VALIDATION.json`已独立验证；用户原文单列 `USER_VISUAL_CONFIRMATION.json`。启动/映射/完成/收尾UART日志与两个实际launcher同stage。

## 交接状态与限制

当前手机仍在本Linux boot的控制台，测试客户端、owned Weston/seatd已结束；firmware search path恢复为空，GPU firmware可能仍在本boot缓存。N5C/NFS与临时RO guest mount/host export保留。不要关闭主机NFS后再依赖当前shell；RAM目录不会跨boot保留。

此前N23包含的一次旧Weston SIGSEGV、full clientRC134与格式/modifier warning仍未关闭。本次新会话成功只说明当前入口能够正常全屏显示与退出，不证明旧会话复用故障已消失。所有特殊格式、default explicit sync、跨boot、长时间会话、睡眠恢复和性能均未由本轮测试覆盖。

后续顺序：

1. FEX窗口在Gamescope中实际显示，复用已验收Gamescope配置并保留explicit-sync边界。
2. 同冻结运行包独立boot复现；对旧Weston生命周期崩溃做单独有界诊断，不用改分辨率猜根因。
3. nonroot、private writable HOME和足够host存储准备后，进入Steam bootstrap/gamepadui。
4. Steam之后再验收Proton/真实游戏；音频与完整电源/休眠仍是独立未完成项。

移植时替换board输出尺寸/固件与native/guest运行包，不把1080×2160或Polaris路径写成通用接口。当前是可追溯RAM实验入口，不是持久Gaming Mode安装或最终产品UI。

前轮范围与所有失败详见 [N23软件阶段交接](N23_FEX_VULKAN_WSI_HANDOFF_20261005.md)。