# 2026-10-02 阶段报告：NFS 会话恢复与 Gamescope 原生 Wayland 首帧诊断

项目：Mi MIX 2S / polaris / SDM845 / Adreno 630。工作目录：`C:\polaris-project`。时间采用主机 UTC+08:00，Asia/Shanghai 仅为时区标识。

**状态：按用户要求暂停开发，完成诊断收尾。NFS/Arch/systemd 会话已恢复，新增 WSL keepalive 检查入口；Gamescope 原生 Wayland 首帧停滞仍未解决。**

本轮推进了两个未解决问题，但没有把两个都验收为完成。第一次原生 Wayland control 和强制 acquire-wait 对照均未完成配置的 6000 帧；客户端最终由控制器终止，RC=143。现有 N9-B 的 SDL＋Xwayland/XCB 实体显示 PASS 继续有效，本轮没有重新验证这条成功路径，也没有进入 FEX、Steam 或 Proton。

## 1. 接手起点与范围修正

用户提供的进度描述仍将 Gamescope 列为未启动、Xwayland 列为未开始。磁盘最新主文档已经记录：2026-09-30 Gamescope 嵌套 SDL＋内部 Xwayland/XCB 显示成功，2026-10-01 主窗口按限定范围验收并入。

依据：[CURRENT_BASELINE](CURRENT_BASELINE.md)、N9-B 主窗口合并记录（本地归档）、[N9-B 原始交接](N9_B_GAMESCOPE_HANDOFF_20260930.md)。不能回退到“Xwayland 完全未开始”，也不能把 scoped PASS 扩张为原生 Wayland 或独立 DRM 完成。

本輪选择先恢复阻塞中的 NFS/root 会话，再继续原生 Wayland 客户端首帧问题。此前 R2I 的 connect-only 成功只证明 TCP/2049 可达，不能替代 NFS RPC 或文件读取证明。用户所述 R2K 的 90 秒阻塞未在本轮取得该次原始完整 capture，因此没有把本轮采样当作 R2K 的运行时进程取证。

## 2. 设备初始状态及使用的输入

初始 Fastboot 没有返回设备。Windows 实际可见 D001/COM3。只读串口探针确认：

- 内核 `7.1.0-rc1-sdm845-g85f1df2a4ec7`；PID1 是 BusyBox/initramfs；supervisor 为 `D001_READY`。
- 当前 mount 表没有 `/archroot`，进程表没有旧 NFS mount；不能对已消失的 R2K PID 推断 wchan/stack。
- uptime 约 28634 秒，说明本轮复用了已经运行的救援会话，**没有执行新的 Fastboot RAM boot**。
- 首次探针错误使用了未暴露的普通 `head`/`ps` applet，返回 not found；随后明确使用 `/bin/busybox` 完成检查，没有替换 BusyBox 或修改 initramfs。

证据：current-rescue.log（本地归档）、process-probe.log（本地归档）。

随后一次 D004 请求收到 `TRANSITION_ACCEPTED`，重新使用 COM16。Windows RNDIS 当时为接口 11；既有 `.1/.2` 网络、2049 portproxy 与 WSL NFS export 没有被重配。

本轮沿用手机当前的冻结图形内核和 N5C rootfs。已交付的 N8-B/N8-C/N9-A/N9-B runtime、library/xkbcomp/reaper addendum 均使用上一阶段冻结归档 hash；没有重建 kernel、DTB 或 initramfs，没有修改 N5C 持久 rootfs。

## 3. 问题一：NFS mount 与后续文件访问间歇停滞

### 3.1 单次 mount 与协议证据

为保留串口诊断能力，将以下原参数 mount 放在独立后台子进程中，stdout/stderr 和 RC 记录到 `/run/n9c-mount.log`：

```sh
/bin/busybox mount -vvv -t nfs4 \
  -o vers=4.1,proto=tcp,port=2049,ro \
  192.168.7.1:/ /archroot
```

只发起一次 mount，没有改变参数来回试探。PktMon 同步捕获 TCP/2049。早期观测 mount PID 31561 尚存、TCP 已 ESTABLISHED；进一步读取 stack 时该进程已经完成，所以没有采到有效阻塞栈。

最终日志直接记录 `MOUNT_RC=0`，`/proc/mounts` 确认 `/archroot` 为 NFSv4.1/TCP/RO。BusyBox 最终传入内核的选项已包含 `addr=192.168.7.1`；这次不是再次验证 util-linux 的 addr 参数修复。

PktMon 转换得到 2151 个格式化 packet records、零丢弃记录。简单离线 XDR 解码器只解析单 packet 内完整 RPC record，**不具备完整 TCP 重组能力**，因此不是全功能协议分析器。它保存了：

- 手机重复发送同一 RPC NULL xid，并切换 TCP 源端口。
- 首次手机 RPC NULL 到捕获的成功 backend 请求/应答约 15.29 秒。
- 后续可解析 NFSv4 COMPOUND 的 RPC accepted / NFS status 为 0。

这些证明本轮 mount 恢复和部分实际 RPC 成功，不能单独确定所有早期重连的原因。另一份 cold-read 捕获保留一条丢弃记录，不与首份零丢弃结论混写。

证据：mount-observe.log（本地归档）、mount-result.log（本地归档）、rpc-summary.json（本地归档）、`nfs-capture.etl/.pcapng`、`cold-read.etl/.pcapng`。解码程序：decode_rpc.py（本地归档）。

### 3.2 mount 成功后仍有冷文件访问超时

经 N5C 冻结 switch_root 流程进入 Arch bash PID1，health echo 可返回，但首次 readlink/ps/awk 等外部程序访问未在原 5 秒 controller bound 内完成。之后 passive receive 收到与原 nonce 对应的成功 marker，证明先前超时不是该命令已经失败或被取消。

stage step 11 也先超过 5 秒，后来收到六盘基线和 `N5C_FRESH_BASELINE`。它已创建 `/run/n5b`，所以没有重新执行创建步骤；后续只从 step 12 继续，保留原 block baseline。

### 3.3 WSL 服务端重启与 keepalive 缺失

连续主机工具观测中，NFS RPC 计数从数百项回到 2，WSL uptime 仅 29.65 秒，NFS server 的 ActiveEnterTimestamp 为 04:50:42；旧 `sleep infinity` keepalive 不存在。手机本身仍是同一个约八小时 uptime 的 RAM 会话。

这直接支持 **WSL/NFS 服务端发生过重启，缺少持续存活保障**。但本轮没有捕获 WSL 退出事件追踪，不能把退出触发器或“每次延迟都只有同一个原因”写成完全确认。首次 mount 抓包的早期转发迟延也没有独立证明唯一来源。

04:50:54 新建隐藏 Windows `wsl.exe` 进程，保持前台 Linux `/usr/bin/sleep infinity`：Windows PID 39696，Linux PID 470。之后保存的 WSL boot ID 一直为 `00000000-0000-4000-8000-000000000030`，uptime 208.22→328.96→449.41 秒持续增长，NFS active，计数继续增加。

新增 [tools/nfs_wsl_keepalive.ps1](../tools/nfs_wsl_keepalive.ps1)：检查已保存 Windows PID、实际 wsl.exe command line、Linux keepalive、NFS active、boot ID/uptime；使用 `-Ensure` 时启动专用 keepalive。**它是新增加的可调用 gate，尚未自动接入所有旧启动控制器，也没有为未来每种主机故障提供恢复保证。**

该脚本第一次因 PowerShell 文本 CRLF 的 `active` 正则误判而停止；改为接受行末 `\r` 后通过。没有因此重启 NFS 服务或变更 export。

### 3.4 恢复结果与验收范围

keepalive 建立后，使用已审 N5C setup/handoff 顺序恢复：

- RAM payload hash、generator/unit masks 和真机 unit verify 通过。
- PID1 `/usr/lib/systemd/systemd`；minimal target、tty service 正常。
- RO NFS root、tmpfs `/run`、cgroup2、usb0 保持；六盘 block-stat 非时间增量零。
- 七个图形层归档完成传输/核验/提取；其中一次 n9a 首轮 checksum 未匹配，既有受限 retry 等到接收结束后核验成功，没有跳过 hash gate。

结论为 **NFS/Arch/systemd 当前会话恢复 PASS；WSL keepalive 连续运行的工程缓解已验证**。不是新启动的独立 N5C/Gamescope复现，也不是全部 NFS 停滞的最终唯一根因已关闭。

主要 N5C 新证据目录：`switchroot-20261002-044636`、`arch_probe-20261002-044703`（超时）、`arch_probe-20261002-044810`（通过）、`stage-20261002-044817`（晚返回）、`setup-20261002-045105`、`handoff-20261002-045111`。均在 `artifacts/M1.7C-NETWORK-N5C/`。

### 3.5 控制流程中的失误与未用产物

第一次 arch_probe 超时后，父代理没有在组合 shell 调用中阻止后续 stage/setup 调用。它们只发送了各自 health step 并超时；后续 passive capture 收到其对应 marker，未越过 health gate执行 RAM setup。该行为违反了本项目 fail-stop 意图，报告保留此失误。随后停止发送、核对晚返回证据，才继续。

后续也出现 `$LASTEXITCODE` 保留旧值而将成功 PowerShell 脚本误判为失败；没有因此再次执行 handoff。此后各依赖步骤分别调用、逐次查看结果。

为 stage 的既有迟延生成了独立 continuation plan/controller：仅从 step 12 开始，并把 host observation bound 放宽到 90 秒，命令内容保持一致。未修改原冻结 N5C 控制器。生成脚本误以为 handoff 也有 JSON plan，产生缺失文件错误及无效候选；目录内的候选 `handoff.json/.ps1`、较长 bound 的 setup copy **未使用、不得作为入口**。实际 setup/handoff 调用的是原已审控制器。

## 4. 问题二：Gamescope 原生 Wayland 客户端首帧停滞

### 4.1 恢复图形环境

复用 N8-C Weston FD630/DRM/DSI、SDL Gamescope 宿主、Xwayland 私有 mount namespace 与签名 addendum。受限启动 udevd 并只触发 input，沿用此前图形条件。未验收输入完整性。

Weston 启动有 900 秒保护，Gamescope launcher 有 180 秒保护。库、helper 和脚本交付均校验 hash，runtime 全部位于 `/run`。原 rootfs 和冻结 archives 未覆盖。

### 4.2 Control

使用此前 `launch-sdl-observed.sh` 和 `cube-client.sh`，原生客户端实际为 `vkcube --wsi wayland --c 6000`，连接 `gamescope-0`，选择 Turnip A630。

从 uptime 29162.68 到 29239.44，约 76.76 秒，没有自然完成的结果。随后只对核验过 exe 的 vkcube PID 发送 SIGTERM：client RC=143、Gamescope RC=0。这是 **未完成／人工结束**，不是通过。新发的视觉询问没有取得本轮用户回答，不能沿用 9 月 30 日的视觉确认。

证据：native-control-probe.log（本地归档）、stop-native-control.log（本地归档）。

### 4.3 强制 acquire wait 对照

Luna 只读分析 Gamescope tag 3.16.31 源码，确认可用 ConVar 覆盖：

```sh
gamescope_drm_debug_syncobj_force_wait_on_commit=1
```

第二次沿用原 launcher/client，只增加这一功能配置；另加 `WAYLAND_DEBUG=1` 作为协议观测，因此这不是诊断输出完全等同的严格 A/B。日志直接确认 ConVar value=1，并确认客户端仍使用 Turnip、`--wsi wayland`、`gamescope-0`。

关键新增证据：客户端发出的首 buffer attach、acquire point、frame/commit，也出现在 Gamescope 服务端接收侧 trace。它把“客户端仅发出、服务器是否收到未知”的旧证据向前推进一层。**协议接收不等于 commit listener 已完成、acquire fence 已就绪、窗口已合成或已上屏。**

客户端首帧为 surface#3 / callback#38。后面没有该次请求对应的 done，也没有第二轮客户端 acquire point。日志大量 callback#46.done 属于外层 SDL/Weston 路径；不能把它算作原生客户端成功。更早其他连接使用 callback#38 的 roundtrip 也不是首帧完成证据，必须结合时间、连接和请求顺序。

Gamescope 线程快照主要为 poll/epoll/futex，未采到显著的同步 ioctl 等待；这只是一时快照，不证明所有 fence 都已完成，也不能断言 force-wait 对应源码分支实际被执行。第二次客户端仍未自然完成，uptime 29391.22 时受控结束，client RC=143、Gamescope RC=0。

完整双侧 trace 已由 gzip/base64 分块从 RAM 回收，解压后 **1,883,108 bytes**，gzip **145,536 bytes**。来源：native-force-wait-full.log（本地归档）、force-wait-client-progress.log（本地归档）、force-wait-thread-state.log（本地归档）、stop-force-wait.log（本地归档）。

**结论：强制 acquire wait 没有使本轮原生客户端首帧/工作负载推进，未形成修复。** 没有新增 kernel/Mesa/Gamescope 二进制修改，也没有把 Gamescope 自身 RC=0 当作 PASS。

### 4.4 下一实验已找出，但因用户暂停未执行

Luna 后续在 tagged `wlserver.cpp::filter_global()` 找到同一变量的另一用途：`drm_debug_disable_explicit_sync` 可以隐藏 `wp_linux_drm_syncobj_manager_v1` global。因此下一轮可单独设置：

```sh
gamescope_drm_debug_disable_explicit_sync=1
```

它**尚未在手机测试**。未来先从协议 registry 确认 manager 不再宣告、没有 timeline/acquire/release 使用，再看首帧、6000 帧和真实画面。不要同时保留 force-wait=1 或改变其他图形参数。

Luna 初稿误把此变量认为仅影响 KMS 输出，后续找到过滤器并明确更正。应以审查文件末尾“后续更正”节为准；原错误没有删除，以保留推理修订。Mesa 源码镜像与冻结 Mesa 26.2.3 的严格对应未独立确认，所以不以该镜像取代实际协议验证。

只读审查：NATIVE_WAYLAND_REVIEW.md（本地归档）。本轮子代理没有访问设备串口或修改网络服务。

## 5. 收尾、异常与最后观察状态

用户要求暂停后，没有执行新对照或新启动。已按实际 PID/exec 核验停止 Weston，由 launcher 清理 seatd；停止接收端；Gamescope、Xwayland、vkcube 已不存在。

固件搜索参数恢复经历两次内容比较失败：空长度 printf 不会向 sysfs 写入有效内容；写 newline 则产生两个 newline，而备份是一个。随后使用既有 N9-A 已验证的 `printf '\000'` 恢复空字符串，`cmp` 与备份逐字节一致。失败收尾日志保留，最终以 `cleanup-final.log` 为准。

最后手机检查，uptime **29499.20**：

- `FIRMWARE_PATH_RESTORED`，`CLEANUP_COMPLETE`。
- systemd 状态 running，failed-unit 输出无条目，PID1 `/usr/lib/systemd/systemd`。
- sda–sdf 六盘读/写/discard 非时间增量均为零。
- `pgrep` 检查确认 Weston、seatd、vkcube、gamescope-wl、Xwayland 不存在；18889 listener 检查无结果。
- findmnt 格式化 root 输出仍被终端截断；RO NFS 的完整记录来自本轮 mount/handoff，而不把截断字段当作完整最终 mount record。

证据：cleanup-final.log（本地归档）。这次退出没有做 fbcon 视觉恢复验收，不能关闭历史 N8-B KMS restore EINVAL。

**最后记录的手机状态为 N5C systemd RAM 会话，COM16，不是 Fastboot。** runtime 和日志仍保留在 tmpfs；重启即丢失。写报告时没有再次探测手机，不保证用户此后未改变状态。

为避免切断 RO NFS root，保留 Windows RNDIS 地址、portproxy、WSL/NFS 和 Windows PID39696 对应 keepalive。不要在手机仍用这个 root 时关闭它。最后 WSL 观测 uptime449.41、boot ID未变、NFS active；这是最后观测，不是永久状态保证。

本轮手动启动的 udevd 未单独执行终止或最终身份检查；其先前配置的 600 秒退出行为不能作为已经退出证据。后续接手应先检查它，不直接重复启动。

## 6. 操作统计和验收结论

| 项目 | 本轮记录 |
|---|---|
| 新 Fastboot RAM boot | 0，复用已启动 rescue |
| D004 请求 | 1 |
| NFS root mount | 1，最终 RC=0 |
| switch_root / systemd exec | 各 1 |
| 新 Gamescope 原生客户端测试 | 2，两次 client143 / Gamescope0 |
| 新 XCB 成功路径复现 | 0 |
| flash / erase / format / EDL / GPT / lock 修改 | 0 |
| N5C 持久 rootfs 修改 / 手机持久安装 | 0 |
| NFS export / portproxy / firewall 变更 | 0 |
| PktMon | 两次 capture 已停止；本轮添加 filter 已移除 |
| 收尾 | 图形/接收进程停止，固件参数 cmp通过；保留 NFS依赖 |

本项目历史上 M1.5C3 曾擦除 boot 一次；上述零计数只描述本轮，不能扩写为整个项目从未持久操作。

当前可交付结果：**一个恢复通过的 NFS/systemd 会话、一个 WSL 持续存活检查工具、一份更加具体的原生 Wayland 阴性实验及双侧协议证据、已完成的图形收尾。** 原生 Wayland、独立 DRM、输入/音频、电源、x86 转译、Steam/Proton均未新增 PASS。

## 7. 接手顺序

1. 先确认手机状态、串口、PID1、root 和 WSL keepalive；若用户重启，不复用旧 PID/RC/nonce。
2. 运行 `tools/nfs_wsl_keepalive.ps1` 检查；必要时 `-Ensure`。该 gate 尚未自动整合旧 controller。
3. 查看本轮 late markers 和 continuation，不能重跑已经创建 `/run/n5b` 的 stage11；无效候选 handoff 文件禁止使用。
4. 如恢复当前 RAM 图形测试，核验保存 runtime hash、备份 firmware 参数，按上一阶段 launcher 启动。先确认 Weston和systemd健康。
5. 下一原生 Wayland单变量实验只隐藏 syncobj manager，验证 protocol变化，再要求client自然完成、真实可见确认与完整收尾。
6. 原生 Wayland成功前，不把它代替既有XCB baseline；未来还需独立新 RAM boot复现成功路径。

开发已暂停。以上是交接建议，不是后台仍在执行的测试。冻结输入和本轮证据的 SHA-256 清单位于 `artifacts/N9-CONTINUE-20261002/REPORT_SHA256SUMS`；验证结果位于同目录 `REPORT_VERIFICATION.json`。
