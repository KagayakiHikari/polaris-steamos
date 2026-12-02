# N11 输入与 Gamescope 退出恢复阶段交接

日期：2026-10-04（主机 Asia/Shanghai）。状态：**有限范围验收通过，供主线审核合并**。未宣称本报告已并入主文档。

## 本轮交付

1. AULA-F87 5.0：同一启动、已有 RAM bond、保持 udevd 存活并等待断开完成后，两次受控重连及重连后应用输入通过。
2. Gamescope direct DRM：相同冻结镜像、Gamescope ELF、退出入口和 Vulkan 工作负载，在第二次独立启动中正常退出，自动恢复可见 fbcon。用户确认能看到绿色恢复文字。

这两项满足用户指定的 N11 收尾门槛。下一阶段从 ADSP remoteproc 开始；扬声器、电源、FEX、Steam、Proton仍未验收。

## AULA 重连结果与第一处失败

boot ID：`00000000-0000-4000-8000-000000000006`。未更换 kernel、DT、固件，未卸载蓝牙模块，未重新配对。

R3 的五秒采样窗口曾打印 PASS，但完整 CLI 有 `le-connection-abort-by-local`，不能接受为稳定重连。随后应用运行120秒，按压/释放均为0，用户确认无响应；client和Gamescope退出码为0也不能证明输入工作。

检查发现有界 udevd 已到期，新建键盘节点缺少输入分类。恢复 udevd 并分类后，同一应用得到64次按压、64次释放，用户确认响应正常。这支持输入分类生命周期问题，但没有证明蓝牙瞬时 abort 的唯一根因。

R4 等待 CLI断开成功、Connected:no、旧HID消失全部满足后再连接，并拒绝任何 Failed。初连和两次重连均成功；每次连接后保持约60秒。最终应用120秒，65次按压、65次释放，client/GC均为0，用户确认画面响应正常。两次受控重连的HCI事件状态为成功。

验收范围不包含关机/休眠后自动重连、长期RF稳定性、所有随机地址变化、持久bond跨启动、此前首次配对后断开的根因。

详细报告：`docs/N11_AULA_RECONNECT_R3_R4.md`。
证据包：`artifacts/N11-INPUT-CROSSBOOT-R1/aula-reconnect-r3-r4-evidence.tar.gz`，SHA256：`03473c670ab7753f0b23b902d3a28b2fd1dd854001979f8a313f64451f55c8fc`。

## 第二次独立启动：自动显示恢复

新boot ID：`00000000-0000-4000-8000-000000000005`，与前次不同。N5C链路重新通过，systemd为PID1，NFS根只读。

冻结镜像：`artifacts/N7-A-FREEDRENO-OFFSCREEN/candidate-r1/boot-n7a-r1-b6-freedreno-nfs-test.img`，14508032字节，SHA256：`4498a77cc145e1768b08ced9d350480ad90db5a06d1d58033b37536ab387da8f`。

Gamescope候选：`artifacts/N11-DIRECT-DRM-R1/seatd-sync-r1/gamescope-seatd-sync-aarch64`，SHA256：`c309af17e1cd444d20fe3a6839fdda0eae680a08c13ad0bf5e58c741fa5ba546`。

入口：`artifacts/N11-INPUT-CROSSBOOT-R1/launch-exit-sync-visible-r2.sh`，SHA256：`6acb957be464d5ea005d69d96ecfd1a869e20b6d4b256c303da9d690ad00d4e6`。
客户端入口：`exit-sync-visible-cube-client-r2.sh`，SHA256：`4d5d3cb0cf8fb22229669c13de38db30de93db45dffe9653660d2cfbf16c3b7f`。

运行条件：seatd direct DRM、DSI 1080×2160@60、normal方向、关闭客户端explicit-sync协议宣告、原生Wayland vkcube 600帧。退出后恢复firmware search path、检查fbcon并解除blank，写入绿色恢复文字。没有全局禁用console blank策略。

### 保留的失败尝试

Attempt01缺少`gamescopereaper`，客户端未启动。即使GC=0、收尾marker=0，仍判定NOT PASS。完整失败日志保留。只补入历史已审的reaper运行时后，使用完全相同的ELF、入口和工作负载进行Attempt02。

下一工程师应使用本阶段`deliver-runtimes-complete-r3.ps1`：共七个运行时包，包含reaper。旧六包helper会漏依赖；`complete-r2`插入失败，也不能作为完整交付入口。

### 有效尝试结果

Attempt02选择Turnip Adreno630 / Vulkan1.3.354 / Mesa26.2.3。客户端结束uptime=528.11，client=0，Gamescope=0，外层入口=0。无本次门禁列出的dispatch/assert/closed-fd RMFB错误，无Gamescope/seatd残留，firmware path恢复。

恢复后：fbcon active=1、enable=1、1080×2160@60，blank=0，KD_MODE=0即KD_TEXT，VT_ACTIVE=1。用户在测试自动结束后确认：**“能看到绿色恢复文字”**。

Attempt01之前blank=4，但该尝试无有效客户端；Attempt02之前blank=0。因此不能写成“有效工作负载从初始blank=4恢复”的新证据。当前接受的是跨启动的正常工作负载退出及自动可见恢复。

`KD_MODE=0 KD_TEXT=0 KD_GRAPHICS=1`中后两项是常量，不能误读为多个当前状态。历史冻结文档不改写，勘误见阶段目录`KD_MODE_INTERPRETATION_ERRATUM.md`。

证据目录：`artifacts/N11-TEARDOWN-CROSSBOOT-R2`。关键日志：`test-final-attempt02.log`、`health-final.log`；失败Attempt01包含于归档。
证据包：`phone-evidence.tar.gz`，SHA256：`9643fa9772c93f0fe82f37fab636b3cb6284d2e7fdb3c2173111a5cb09b03950`。手机与主机哈希一致，安全路径检查后解压。

## 安全与隐私

全程RAM-only，无flash/erase/format。uptime740.38的只读健康检查：systemd PID1、NFS根只读，sda至sdf非时间字段的读写/丢弃计数增量均0；taint=4608，与基线一致。

键盘只记录按压/释放汇总，不记录文字、密码、按键序列。HCI诊断只保留事件头和状态等白名单字段，不保存ACL/ATT/HID payload。bond/key留手机RAM，不导出。

退出验收不覆盖所有初始化失败、session-active事件、强制杀死或所有休眠恢复路径。默认explicit-sync首帧问题仍未修复，当前兼容配置仍须保留。

Codex remote compaction/transport故障作为工具链事件单独记录；仅证明当前对话恢复可用，未证明永久修复，不作为设备根因。

## 当前设备与下一步

设备处于上述第二次Linux启动，显示绿色恢复文字，无Gamescope/seatd残留。本启动未加载蓝牙或音频实验模块；此前RAM bond随重启丢失。后续实验须重新检查设备实际状态，不把本报告视为实时状态查询。

下一步：审查`artifacts/N11-AUDIO-POWER-R1`的ADSP-only DT候选及精确固件/模块闭包，在用户手动进入Fastboot后进行一次新RAM启动。先通过N5C，再运行一次ADSP探针。仅在remoteproc name/firmware/state满足门禁后做只读音频库存检查。

ADSP running不等于ALSA card或扬声器通过。Q6 transport、machine DAI、物理扬声器必须分开验证；PAS失败或超时不得在同一boot重试或卸载驱动。之后再按用户顺序进入电源、FEX、Steam、Proton。
