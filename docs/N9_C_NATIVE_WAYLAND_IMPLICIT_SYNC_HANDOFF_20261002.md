# N9-C 阶段交接：Gamescope 原生 Wayland 客户端兼容方案通过

时间：2026-10-02，主机 UTC+08:00。设备：Mi MIX 2S / polaris / SDM845 / A630。

**本轮结果：SCOPED PASS — Gamescope SDL 宿主下，禁用向原生 Wayland 客户端宣告 explicit sync 后，Turnip vkcube 6000 帧自然完成、客户端和 Gamescope 均返回 0，用户确认实体屏幕可见旋转立方体。**

这是新阶段的单次 RAM boot 真机结果，提交给原项目窗口审核；没有替换 N5C 权威基线。原 explicit-sync 路径仍有首帧停滞，底层失效点尚未确认；Gamescope 原生 Wayland 宿主后端的 seat 版本问题及独立 DRM 会话不在此次 PASS 范围。

## 1. 实际完成的两项推进

1. **独立新启动复验 NFS/systemd 恢复方案。** 旧 WSL keepalive 仍运行，boot ID 保持不变。新 RAM boot 后 NFS root 在原控制器 8 秒窗口内成功，实际 receive wait 为 38 ms；Arch probe、stage、setup、systemd handoff 均按原已审控制器通过，没有重新放宽等待或续跑迟延命令。
2. **解决原生 Wayland 客户端的基础呈现兼容性。** 默认同步 control 停在首帧；仅增加 `gamescope_drm_debug_disable_explicit_sync=1` 后，客户端不再绑定 syncobj manager，持续完成帧请求并实际显示。

本轮没有开展 x86 转译、Steam、Proton、输入音频或持久安装。

## 2. 已验证链路

```text
冻结的 graphics-capable RAM image
 → mainline Linux / Polaris DTB / D001 / D004
 → NFSv4.1 RO Arch root / N5C systemd
 → Weston 15 DRM backend / FD630 / DSI-1
 → Gamescope 3.16.31 SDL 宿主，经 Wayland 连接 Weston
 → Gamescope 内部原生 Wayland socket gamescope-0
 → vkcube --wsi wayland / Turnip A630 / 6000 帧
 → Gamescope --force-composition
 → Weston / DRM-KMS / DSI / 实体屏幕
```

与 N9-B 成功路径相比，本次应用使用原生 Wayland WSI，**没有使用 XCB/Xwayland 作为应用呈现通道**。Gamescope 默认仍启动内部 Xwayland；其存在不改变 vkcube 的实际 `--wsi wayland` 和 socket 证据。

## 3. 新启动和基线检查

接手时实际 Fastboot 存在，旧 COM16/RNDIS 会话已经消失。先核对历史 artifact review、冻结镜像 hash、大小、单设备、polaris 和 unlocked，再执行一次 `fastboot boot`。

镜像：`artifacts/N7-A-FREEDRENO-OFFSCREEN/candidate-r1/boot-n7a-r1-b6-freedreno-nfs-test.img`。

```text
size: 14,508,032 bytes
SHA256: 4498a77cc145e1768b08ced9d350480ad90db5a06d1d58033b37536ab387da8f
kernel: 7.1.0-rc1-sdm845-g85f1df2a4ec7
```

Sending/Booting OKAY，Fastboot RC=0。D001/COM3 验证 DRM nodes 后，一次 D004 请求收到 TRANSITION_ACCEPTED；COM16/RNDIS 正常，接口11具有 Windows `.1`，手机 `.2`。

WSL keepalive Windows PID39696/Linux PID470仍在，boot ID `00000000-0000-4000-8000-000000000030`。11:32 前观测 uptime24688.50秒，之后仍增长，说明前轮 keepalive保持期间没有观察到 WSL重启。本轮未停/重启NFS或重配export/portproxy。

NFS根挂载首次通过：step06发送11:32:34.346，接收11:32:34.390，controller记录elapsed38ms。它是该步骤的主机观测时长，不是全系统启动耗时。

N5C新证据目录位于 `artifacts/M1.7C-NETWORK-N5C/`：

- `nfs-20261002-113233`
- `switchroot-20261002-113241`
- `arch_probe-20261002-113301`
- `stage-20261002-113306`
- `setup-20261002-113311`
- `handoff-20261002-113317`

新boot证据：N6-N9C-NOSYNC-20261002-113203（本地归档）。运行资料根目录：N9C-NOSYNC-20261002（本地归档）。

## 4. 冻结输入和RAM环境

N8-B、N8-C、N9-A、N9-B四层runtime及library/xkbcomp/reaper addendum均沿用上一阶段冻结hash。新传输逐包核对成功，N8-B内部payload清单也核对。N9-B一次初始checksum未匹配，既有受限循环等待接收完成后通过，没有绕过校验。

精确来源和hash继续引用 [N9-B 交接](N9_B_GAMESCOPE_HANDOFF_20260930.md)。本轮没有新增或替换 Mesa/Turnip/Gamescope 二进制、内核、DTB、firmware文件和持久rootfs。

私有 Xwayland namespace helper hash仍为 `e40038569844d21166cc62d82c10f30df6835fb40c0d95443c74ca838daa6701`。主系统 `/usr/bin/xkbcomp`保持不存在。图形runtime、固件搜索路径、日志和临时HOME均位于RAM。

Weston使用既有 `launch-fixed.sh`，保持 `MESA_LOADER_DRIVER_OVERRIDE` unset。启动有界udevd并只触发input；没有顺带验收触摸/手柄。宿主Weston有900秒监督，Gamescope有180秒兜底timeout。

## 5. 单变量实验及因果边界

### Control：默认explicit sync

使用冻结 `launch-sdl-observed.sh` 与 `cube-client.sh`；两组实验均启用 `WAYLAND_DEBUG=1` 观察协议，功能参数保持一致：

```text
Gamescope: --backend sdl --expose-wayland --force-composition
client: vkcube --wsi wayland --gpu_number 0 --present_mode 2
        --width 540 --height 1080 --c 6000
```

默认control的client发现并绑定 `wp_linux_drm_syncobj_manager_v1`，导入timeline，发出acquire/release point；native surface#3仅发出一次frame请求。后续没有推进，受控终止client，RC143；Gamescope自身RC0。此项是阴性control，不能因Gamescope RC0标为通过。

### Experiment：隐藏explicit-sync manager

唯一功能配置变化：

```sh
gamescope_drm_debug_disable_explicit_sync=1
```

Gamescope日志明确记录ConVar覆盖为1。其3.16.31 tagged `wlserver.cpp::filter_global()`使用该变量隐藏 `wp_linux_drm_syncobj_manager_v1`；之前Luna查到的源码更正保留在 只读审查末尾（本地归档）。

本轮实际client部分协议证明：

- registry没有syncobj manager。
- 没有import_timeline、set_acquire_point。
- 同一native surface#3发出**6000条客户端方向的frame请求**；服务端接收打印另有6000条，因此combined log里的12000行不是12000帧。
- 客户端为 `--wsi wayland`，WAYLAND_DISPLAY=gamescope-0，选中Turnip Adreno630。
- 工作负载自然结束，不是SIGTERM或180秒timeout终止。

两组按先control后experiment顺序在同一boot进行，没有随机顺序、多次冷启动或反向A/B。结果支持当前组合的有效兼容方案与同步路径相关；没有单独确认Mesa、wlroots、kernel fence或Gamescope commit queue哪个具体节点有bug。前轮force-wait=1没有修复结果，此轮没有同时设置它。

## 6. 验收结果

| 检查 | 结果 |
|---|---|
| 新RAM boot | 1次 |
| nativecontrol frame请求 | 1；client143，Gamescope0 |
| 新配置识别 | ConVar value=1 |
| 实际客户端 | 原生Wayland，gamescope-0，Turnip A630 |
| frame请求 | 6000条客户端方向记录 |
| 独立client RC | 0 |
| Gamescope RC | 0 |
| start/end uptime | 206.14 → 306.43 |
| workload时长 | 100.29秒 |
| 用户视觉确认 | “能看到旋转立方体” |
| 图形后systemd | running，failed-unit输出无条目 |
| 六盘block-stat | 非时间读/写/discard增量均零 |

启动/退出uptime标记与WAYLAND_DEBUG输出发生交错；审计从附近独立数字行206.14/306.43恢复，完整combined log保留，未改写原始文本。100.29秒是有限workload时长，不作为帧延迟、无掉帧或游戏性能基准。6000请求、正常退出和人工画面共同证明该路径工作，不是独立像素一致性测量。

审计脚本：audit_result.py（本地归档）。结构化验收：acceptance.json（本地归档）。

## 7. 证据回收与完整收尾

从手机打包9个RAM日志/RC/脚本文件，经限定18889 socket-activate服务只读发送回Windows。连接由Windows主动建立，不新增主机入站防火墙规则。归档手机端和主机端SHA256一致：

```text
f85f96f7cb234259ab5cf3092bc077bc3e6d6f6dcc50f66c46b04da43b9f4b34
```

phone-evidence.tar.gz（本地归档）包含完整control/success协议日志、独立RC、实际launcher/client及Weston/seatd日志。success原始log为17,651,233bytes；路径：n9c-nosync.log（本地归档）。

完成测试后：按核验过exe的PID停止Weston，launcher结束seatd；证据监听服务停止；Gamescope/vkcube/Xwayland确认不存在。固件搜索路径通过 `printf '\000'`恢复空值，和启动前备份cmp逐字节一致。

最终检查uptime361.91：systemd running、零failed units、PID1 systemd；root完整记录为NFSv4.1 RO；六盘block-stat零增量，18889无listener，`CLEANUP_COMPLETE`。证据：cleanup.log（本地归档）。

手动启动的udevd未单独停止，也没有在最终检查中验证其状态。没有进行退出后的fbcon视觉验收，所以历史KMS restore EINVAL和显示恢复债务仍保留。

手机最后为systemd RAM会话、COM16，runtime继续保留在tmpfs，当前没有运行图形会话。保持Windows RNDIS/portproxy、WSL/NFS及keepalive，避免断开只读根。此为最后观察，后续接手仍需重新核验状态/PID。

## 8. 新交付与下一阶段

新增可复用候选 launch-native-implicit-sync.sh（本地归档），与既有launcher相比只加入该兼容变量；hash：

```text
809d29af7eb215d275890bd5ccfd87f753ae592fcdb9a1688d586eb62182faea
```

该候选**尚未以这个新文件名/无debug组合单独执行**；本次真机执行的是既有launcher加该变量和WAYLAND_DEBUG=1。不要把其离线生成当作已测的最终启动入口。后续应先做不带高量debug的有界复验，再进行第二次独立RAM boot复现。

后续优先顺序：

1. 把本次兼容配置冻结为正式运行入口并独立复现，保留默认explicit-sync阴性记录。
2. 独立解决Gamescope原生Wayland宿主的wl_seat7/8问题，或设计directDRM/session；它与这次nativeclient是不同层。
3. 持续定位explicit-sync失效点；隐藏协议是有效工程兼容方案，不是修复所有同步功能。
4. 再推进输入/音频/温控、x86转译、Steam/Proton。当前不声称可日常游戏或Gaming Mode完成。

本轮新Fastboot boot=1，D004=1，NFSmount=1，switch_root=1，systemdexec=1，native实验=2；flash/erase/format/EDL/GPT/锁变更/持久rootfs修改均0。全过程未改NFSexport、portproxy、firewall。全项目早期boot擦除历史仍见旧报告，不能由本轮零计数抹去。

阶段到限定PASS及完整收尾为止。本报告和证据交由原主窗口审核；不自动提升为完整Gamescope/directDRM/SteamOS验收。
