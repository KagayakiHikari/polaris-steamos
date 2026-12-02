# N9-C 原生 Wayland 兼容方案独立复现交接

日期：2026-10-02，UTC+08。设备：Xiaomi Mi MIX 2S / polaris / Snapdragon 845 / Adreno 630。

**本轮达到限定 PASS：Gamescope SDL 宿主中的原生 Wayland Vulkan 客户端，使用隐藏 explicit-sync 协议宣告的兼容配置，已跨两次独立 RAM 启动真实显示旋转立方体并自然完成。无调试日志入口也已实际运行并独立复现。**

此记录交原项目窗口审核，尚未自动并入主线验收。N5C 权威最小 systemd baseline 不变。Gamescope 原生 Wayland 宿主后端、direct DRM、原 explicit-sync 失效根因、Steam/Proton 均不在 PASS 范围。

## 1. 本轮完成的工作

1. 从清理后的既有 RAM 会话重新检查 systemd、RO NFS、图形进程和 WSL keepalive。
2. 审查并部署先前只离线生成的 `launch-native-implicit-sync.sh`；保留兼容变量，取消 WAYLAND_DEBUG，运行有限 6000 帧工作负载，双 RC=0，用户确认画面。
3. 收回完整日志和实际执行脚本，恢复固件搜索路径、停止图形和传输服务，检查六盘 block-stat 与 systemd。
4. 用户手动进入 Fastboot 后，以同一冻结镜像完成一次新 RAM boot；每个 N5C 控制器独立门禁通过，重新传输并校验所有 runtime，使用新 PID、RC、块计数基线。
5. 无调试日志入口在新启动中再次完成 6000 帧，双 RC=0，用户再次确认实际屏幕。
6. Luna 完成下一阶段 seat v7/v8 源代码只读审查；主代理核验当前 ARM64 编译器存在，但 root PATH 中没有 Meson/Ninja，未开始源码修改或部署。

## 2. 验收链路与范围

```text
冻结 RAM boot image / kernel / DTB / initramfs
 → D001 rescue → D004 ACM/RNDIS
 → NFSv4.1 RO Arch ARM64 → N5C systemd
 → Weston DRM/GBM/EGL / Freedreno FD630
 → Gamescope 3.16.31 --backend sdl，经 Wayland 连接 Weston
 → gamescope-0 原生 Wayland client
 → Turnip A630 vkcube --wsi wayland --c 6000
 → Gamescope --force-composition → Weston → DSI 实体屏幕
```

内部 Xwayland仍启动，但本次应用没有使用 XCB；不得把 client 和 host 两层“原生 Wayland”混为一谈。本轮 host backend 是 SDL，不是 Gamescope 的原生 Wayland backend。

| 执行 | 独立 boot | 调试日志 | workload / RC | 用户画面 | 时长 |
|---|---|---|---|---|---|
| 前轮默认同步 control | boot 1 | WAYLAND_DEBUG=1 | 首帧停滞，client143 / Gamescope0 | 本次对照无新增人工确认 | 未作为性能测试 |
| 前轮兼容配置 | boot 1 | WAYLAND_DEBUG=1 | 6000，client0 / Gamescope0；6000条client方向frame记录 | 旋转立方体 | 100.29 s |
| 本轮入口复验 | 同一 boot 1 | 关闭 | 6000，client0 / Gamescope0 | 旋转立方体 | 100.33 s |
| 本轮独立复现 | boot 2 | 关闭 | 6000，client0 / Gamescope0 | 旋转立方体 | 100.29 s |

两次独立启动均用了相同兼容配置；第一次带协议 trace、第二次无 trace。无 trace 两次执行中，6000是固定 workload 自然完成值，不声称另外统计了协议帧数。时长不是帧延迟、无掉帧或游戏性能基准。

前轮阴性对照、协议计数和根因边界见 [N9-C 初次交接](N9_C_NATIVE_WAYLAND_IMPLICIT_SYNC_HANDOFF_20261002.md)。本轮同 boot 入口复验见 [入口复验记录](N9_C_NODEBUG_ENTRY_REPEAT_20261002.md)。

## 3. 冻结输入与唯一兼容配置

镜像 `artifacts/N7-A-FREEDRENO-OFFSCREEN/candidate-r1/boot-n7a-r1-b6-freedreno-nfs-test.img`，14,508,032 bytes，SHA256 `4498a77cc145e1768b08ced9d350480ad90db5a06d1d58033b37536ab387da8f`；kernel `7.1.0-rc1-sdm845-g85f1df2a4ec7`。

新 boot 已核对唯一设备、product polaris、unlocked yes及镜像 hash/大小；发送/启动均 OKAY，未 flash。boot证据：preflight（本地归档）、Fastboot（本地归档）。

运行层继续使用冻结 N8-B bundle、N8-C Weston、N9-A Vulkan工具、N9-B Gamescope及库/XKB/reaper addendum，各归档在传输前和手机端均校验。没有更新 Mesa、Gamescope、firmware、kernel 或 DTS。哈希和每层传输结果保留在 deliver-runtimes.ps1（本地归档） 及同目录 extract 日志。

兼容入口：launch-native-implicit-sync.sh（本地归档），SHA256 `809d29af7eb215d275890bd5ccfd87f753ae592fcdb9a1688d586eb62182faea`。实际执行副本也回收并核验一致。

```sh
export gamescope_drm_debug_disable_explicit_sync=1
unset WAYLAND_DEBUG
```

客户端脚本 SHA256 `defa173b98b97c50ef7a0599a4012cd7bc3ce77502ec448132c05f86e7eb40ef`。Weston launcher SHA256 `26797ac7b19902db1103160749c18d5c8ba3da106e92c476628fbd64f59ca2ba`。原 Mesa loader override 保持 unset，前轮 force-wait 变量没有同时设置。

## 4. 新启动的实际阶段证据

每阶段通过后才执行下一阶段；没有修改 controller timeout、重复挂载或恢复迟延命令。

| 阶段 | 本次证据目录，均位于 artifacts/M1.7C-NETWORK-N5C |
|---|---|
| NFS | nfs-20261002-120757 |
| switch_root | switchroot-20261002-120802 |
| Arch PID1/fresh RAM | arch_probe-20261002-120820 |
| stage/新块基线 | stage-20261002-120827 |
| setup | setup-20261002-120831 |
| systemd exec/健康 | handoff-20261002-120837 |

NFS step06 valid=true，receive wait **54ms**，不是整机启动耗时。完整流程重新建立 NFS RO、bash PID1、fresh /run，再现场 stage/systemd exec；原 N5C 包文件不变。

WSL keepalive WindowsPID39696、LinuxPID470；boot ID `00000000-0000-4000-8000-000000000030` 从前轮延续，NFS服务active。本轮 boot前 uptime26906.14，后27182.99。这个结果支持保持 WSL 存活后的成功复现，不单凭它宣称所有 NFS 阻塞根因已修复。

## 5. 第二次启动的原始验收和收尾

acceptance.json（本地归档）、审计脚本（本地归档）、实际客户端日志（本地归档）、人工确认（本地归档）。

实际 socket gamescope-0，Turnip Adreno630 / Mesa26.2.3；ConVar value=1；uptime143.13→243.42；client RC0、Gamescope RC0，180秒保护timeout未触发。

日志仍有 PipeWire client.conf缺失（screen capture不可用）、XKB warning、NO CURSOR IMPL XDG；自然结束后Xwayland有Broken pipe。它们没有使本次workload失败，但不代表截图/音频/输入通过。不得删除这些原始日志或把它们扩展成全功能验收。

完整手机归档（本地归档） 7个文件，手机/Windows SHA256均为 `c0e0c84a99ac7db5b7b70f767290894971095db14a61b4b0bd2c4e3b6c1482f8`。经18889有界只读传出；未新增主机防火墙规则。

cleanup.log（本地归档） 在uptime266.43记录：固件搜索路径与启动前备份cmp一致；Weston、seatd、vkcube、Gamescope、Xwayland无进程；18889无监听；systemd running、failed units无条目；PID1 systemd；根NFSv4.1 RO；sda–sdf读写/discard非时间统计增量全零；CLEANUP_COMPLETE。手动启动udevd未单独停止/终态审计；退出后fbcon未人工验收，历史显示恢复债务保留。

最后状态：COM16上的systemd RAM会话，无活动图形会话，runtime保留tmpfs。维持Windows RNDIS/portproxy、WSL NFS与keepalive；后续必须重新检查设备状态和PID，不能直接复用本报告PID。

## 6. 下一阶段与复现方式

本轮到兼容配置跨启动复现完成为止；候选可作为原项目窗口审查后的后续图形测试入口。

再次复现应按已有门禁依次执行：核对artifact → tools/n6_ram_boot.ps1同冻结镜像 → D001/D004 → 原N5C nfs/switchroot/arch_probe/stage/setup/handoff控制器 → RAM receiver及冻结runtime传输 → private Xwayland wrapper/reaper → 有界udevd与Weston → 同冻结compat入口 → 等自然RC与人工显示确认 → 原始证据回收/hash → cleanup。每次新目录、新nonce、新RAM基线；异常立即停，不无条件串接后续命令。

Luna seat v7/v8审查（本地归档） 找到Gamescope3.16.31两处seat>=8绑定门槛。接受v7候选会失去高分辨率滚轮axis_value120，并需要审计其余输入API，尚未构建/验收。下一合理动作是准备完整匹配源码和可复现ARM64构建链，先构建未改源码对照，再以一个版本协商改动实验。当前只有aarch64-linux-gnu-gcc可见、Meson/Ninja未在root PATH找到，不能据此宣称已具备构建环境。

独立DRM/session、触摸手柄、音频温控、x86转译、Steam/Proton继续待验收。没有进入持久安装。本轮 fastboot boot=1、D004=1、NFS mount=1、switch_root=1、systemdexec=1；RAM图形有限执行=2（旧boot复验和新boot复现）；flash/erase/format/EDL/GPT/锁修改/持久rootfs修改=0。历史早期boot擦除事实仍保留，不由本轮零写入抹去。