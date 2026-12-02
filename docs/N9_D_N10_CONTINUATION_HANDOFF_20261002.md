# N9-D / N10 续开发交接记录（2026-10-02）

本轮范围是 Gamescope 原生 Wayland **宿主**与触屏输入链。N5C 仍是系统基础权威 baseline；这里的新增结果应提交原窗口审核后再并入主线。所有真机操作使用 RAM-only 与只读 NFS root。

## 已完成且有证据的输入结果

N10 第一启动中，冻结内核已配置 RMI4 模块，但运行环境没有提供 rmi_core/rmi_i2c，I2C 14-0020 未绑定。重新生成模块时保持冻结源码、config、Image、vmlinux 和精确 LOCALVERSION；模块符号和 vermagic 经独立审核后仅加载到 RAM。S3330 注册为 event3。只读 evdev harness 记录 11 次按下/抬起，Weston/libinput 识别为触屏，focused weston-simple-touch 接收 down/motion/up；用户明确确认“能看到触摸反馈”。观察测试 RC124 是计划120秒 timeout，不是自然 RC0。

详细证据与限制见 [N10 交接](N10_R1_TOUCH_INPUT_HANDOFF_20261002.md)。2026-10-02 16:56 新独立 RAM boot 后，相同模块再次注册 S3330/event3，Weston 关联 DSI-1。随后已完成同一触摸 client 的第二次独立启动观察：20 down、4600 motion、20 up，用户再次确认“能看到触摸反馈”，120秒计划 timeout RC124。因此 scoped Weston/Wayland 触摸链有两次独立启动证据。事件中有多个 touch ID，只记录观察，不宣称完成全面多点/手势/校准验收。

## ARM64 Gamescope 源码构建与部署门

Gamescope tag3.16.31 commit6867f509874f9bc52e12d6f4c4596cdf0d5be6b4，递归子模块锁定，隔离 Arch ARM64 构建副本；原 N5C root 未安装构建包。stock 和 candidate 使用相同 Meson 配置与编译工具。候选只将两处 seat>=8 门槛改成>=7，并将两个 bind 上限改为 min(advertised,8)。v7 不提供高精度 axis_value120；本源码宿主没有 wl_touch handler，不能据 N10 结果声称 Gamescope touch 已通过。

两份 ELF 都完成构建；56个启动闭包 ELF、33个直接 DT_NEEDED 的 provider/版本化符号审核通过。这个结果只说明启动闭包满足，运行时 Vulkan/DRI/plugin 与 dmabuf 导入仍必须真机验证。

构建 recipe、源码锁、签名与哈希见 BUILD_REPRODUCTION（本地归档），独立审查见 REVIEW（本地归档）。

## 运行实验状态

旧冻结 stock 原生宿主首次失败为 Couldn't create Wayland input objects / Failed to initialize input thread，RC1；后续 SDL fallback Vulkan extension 错误不是第一失败节点。新 RAM boot 已完成 D001/D004→NFS RO→Arch→systemd、恢复冻结图形 runtime 和固定触屏模块。准备在同一宿主会话分别运行 rebuilt stock 与 seat7 candidate；backend、client、runtime、explicit-sync兼容设置完全相同。运行 A/B 已完成：rebuilt stock RC1，第一失败节点仍为 Wayland input objects/input thread，且没有新 client RC。seat-v7 候选进入 `Post-Initted Wayland backend`；client连接 `gamescope-0`、选定 Turnip Adreno630，按固定 `--c 6000` workload 自然结束。start uptime707.12/end807.48（100.36秒），client RC0、Gamescope RC0；用户确认“能看到旋转立方体”。因此新增结论为 **N9-D native Wayland host scoped PASS，single RAM boot，嵌套 Weston，explicit-sync 宣告关闭的兼容配置**。它不是 direct DRM/session，也不是 explicit-sync 根因修复。

这个受控 A/B 支持 seat>=8 门槛是 stock 在当前 Weston seat v7 环境下的输入初始化 blocker。候选实际呈现也证明此测试使用的 buffer/import 路径兼容；不能扩展为所有格式/modifier。

warning 保留：PipeWire client.conf 缺失使 screen capture 不可用（不是音频测试）；Xwayland glamor fallback，XKB/compose/cursor warning；主子进程结束后的 Xwayland Broken pipe。RC0 与实体图像不抹去这些债务。v7 无 axis_value120，native host 不实现 wl_touch。

## 仍未验收

explicit-sync 默认路径根因、Gamescope 原生宿主触屏、direct DRM/session、键盘/手柄与多点触控、音频、电源/温控、FEX/x86转译、Steam、Proton/真实游戏、持久化启动与恢复均未由本轮关闭。



## 收尾、证据与接手入口

手机仍在此次 RAM systemd 会话，COM16 可用，root NFS RO，RMI模块保留，event3可用；图形进程和18889监听已停止，firmware_class.path已恢复为空并与启动前备份cmp一致。systemd running、failed units0，六个sd盘非时间读写/discard delta0；taint4608。没有flash/erase/format/EDL/GPT/内部持久写入。

原始归档 phone-evidence.tar.gz（本地归档） 手机/主机哈希一致：`88d4f71cbf64ac4498e2368a214577db443b19ebfc12744379c34eeae29c97c7`。包含stock/candidate日志及RC、native clientRC、Weston/seatd、触摸trace/RC、launchers/client脚本、bounded dmesg、final-state和firmware-path备份。主机nonce captures、boot全流程和用户确认保存在 live-r2（本地归档） 与 boot-r2（本地归档）。

stock binarySHA `cdc5e10fd84f590c6c37fc89637b8d83d7a700f23aecbb53fba9057dbb86bea7`；candidateSHA `ee07beec54f57eed2e4a314599b76d07a2a29e72390d4b7340f06ba97de63c5a`。host payloadSHA `dd1314039be60883ab2b70bae111e54a52a4e1b472589ba4ab3bbdcf44cbd07a`，只含二者及SHA256SUMS，临时解包到/run/n9d-host，未改原冻结runtime。source patch candidate-v7.diff（本地归档）。

下一步先用同一冻结镜像、payload和launchers做 N9-D **第二次独立启动复验**；复验前需要用户手动进入Fastboot。每一步必须重新建立fresh RAM与块设备baseline，不复用当前PID/RC。boot-r2中两处主机控制遗漏失败日志保留在journal，不能直接无审查连跑整个目录。正确顺序：hashreview→RAMboot→rescue/D004→网络NFS→switchroot/Arch→original step11 freshbaseline→reviewedcontinuation stage/setup/handoff→receiver→frozen runtime及reaper→固定RMI模块→udev/Weston→stock/candidate。新boot所有/run文件需重送。

复验后再选择 direct DRM/session 为下一独立任务。输入要单独补齐 libinput quirks/校准、物理键盘/手柄、Gamescope原生宿主touch（当前源码未处理wl_touch）。不在本次seat patch里加入这些改动。

## 状态汇总

| 项目 | 本轮结果 | 实际范围 |
|---|---|---|
| Gamescope ARM64 source build | 完成 | pinned source/toolchain/recipe，stock+incrementalcandidate；非二次bit-for-bit构建验收 |
| Gamescope native Wayland HOST | scoped PASS | 单boot受控stock/candidate，嵌套Weston，implicit-sync兼容，6000帧/双RC0/实体确认 |
| Weston/Wayland触摸链 | 两独立boot PASS | 冻结RMI+实际wl_touch+实体反馈；非完整输入验收 |
| direct DRM/session | 未完成 | 下一独立任务 |
| explicit-sync默认路径根因 | 未解决 | 保留兼容开关 |
| 音频/FEX/Steam/Proton/持久安装 | 未开始或未验收 | 本轮没有扩大范围 |

本记录是实际代码、artifact和真机证据的交接稿，仍需原窗口审核并入主文档，不能替代正式mainline merge report。

### 精确复验入口与安全门

- RAM image：`artifacts/N7-A-FREEDRENO-OFFSCREEN/candidate-r1/boot-n7a-r1-b6-freedreno-nfs-test.img`，14508032bytes，SHA256 `4498a77cc145e1768b08ced9d350480ad90db5a06d1d58033b37536ab387da8f`。使用 `tools/n6_ram_boot.ps1` 的 image/product/unlocked/设备数量门，不刷写。
- NFS/Arch原控制器：`artifacts/M1.7C-NETWORK-N5C/{nfs,switchroot,arch_probe}.ps1`；先原stage.json的step11建立/run/n5b与fresh block.before，再使用`artifacts/N9-CONTINUE-20261002/n5c-reviewed-continuation/{stage,setup}.ps1`及其对应JSON。handoff副本只改主机证据目录。每一步结果通过后才进入下一步。
- 运行包恢复：`artifacts/N9-D-NATIVE-HOST/live-r2/deliver-runtimes.ps1`，另送reaper addendum、launch-fixed、nativecube-client、Xwayland private mount wrapper。新boot重新发送N10 payload；按`extract-input.txt`、`insert-rmi.txt`的哈希/精确release/模块absence门执行。
- stock/candidate：`live-r2/launch-native-host-{stock,seat7}.sh`，均 `--backend wayland --expose-wayland --force-composition -w 540 -h 1080 -W 540 -H 1080`。`gamescope_drm_debug_disable_explicit_sync=1`，`unset WAYLAND_DEBUG`（新调用shell也unset），同一`vkcube --wsi wayland --present_mode 2 --c 6000`。180秒timeout仅为实验上限；本次双RC0为100.36秒自然结束。
- 固定host LD优先级：N9A→N9B（含addenda）→N8C→N8B→N5C/usr/lib。不换库、不修改父root、不将构建副本整套部署到手机。stock/candidate每次启动删除旧clientRC，另用唯一RC文件，不复用旧结果。
- 收尾：`live-r2/cleanup.txt`、`package-evidence.txt`、`stop-transfer.txt`；归档hash一致后，运行`artifacts/N9-D-NATIVE-HOST/audit-final.py`校验15成员与交接本地链接。此轮清理验证进程/固件路径恢复，**不证明 fbcon/原KMS画面完整恢复**，历史KMS restore债务仍保留。

所有日期采用主机UTC+08报告时间，手机未校准时钟只用于原始日志；日志uptime用于同boot顺序与时长，不据手机时钟判断地理位置。
