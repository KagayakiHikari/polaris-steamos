# N36：非 root Steam Client 实机执行记录

日期：2026-11-01，Asia/Shanghai。本文为进行中的实验记录，最终状态以末尾更新及对应 artifact 为准。

## 验收边界

后续更新：用户进入Fastboot后，同一冻结镜像的新RAM启动恢复D004/NFS/systemd。R11因温度保护停止、完整恢复0、证据已导出，USB本轮保持可用；详见[USB恢复与R11记录](N36_USB_RECOVERY_20261101.md)。以下R8–R10记录仍保留原历史范围。

目标是 UID1000 的 Steam `-gamepadui` 实际显示可用界面，并在正常退出后恢复可见 fbcon。出现窗口、Steam 主进程退出0、WebHelper 开始执行，均不能单独算 PASS。

当前用户照片明确显示 **Steamwebhelper is not responding** 错误弹窗。因此，此刻 **Steam Client 未完成**。先前“进入了”的口头反馈不再作为成功 UI 的证据。横竖方向问题另行保留，不能把错误弹窗旋转正确当作完成。

所有实验沿用 RAM boot `00000000-0000-4000-8000-00000000002c`；没有新增跨 boot 验收，没有 flash、erase、EDL 或内部存储写入。N34/N35 既有验收范围不扩大。

## 已验证的阻塞与修正

| 实验 | 证据与结论 |
|---|---|
| X11 auth R1 | root Gamescope 启动的 Xwayland 拒绝 UID1000。通过 X11 `ServerInterpreted localuser:#1000` 精确授权：非 root probe 4 → 授权 → probe0 → 撤销 → probe4；全局 access control 始终启用，没有 `xhost +`。 |
| GLX R1/R2 | 仅补 `GBM_BACKENDS_PATH` 后 GLX仍缺失；再补原生 `__EGL_VENDOR_LIBRARY_DIRS` 后 UID1000 检查 GLX=1。两项只用于 ARM64 compositor/Xwayland，不把 ARM64 库注入 x86 客户端。 |
| Steam R1 | X11 授权后可进入真实 Steam 主程序，但 `glXChooseVisual`/GLX 失败。 |
| Steam R2 | 原生 GLX 修复后前进，暴露 session D-Bus 缺失。温度保护触发，不能算 UI PASS。 |
| Steam R3 | UID1000 私有原生 `dbus-run-session` 解决 session bus 启动；仍因 50.1°C 热区采样触发保护。 |
| Steam R4/R5 | 仅将实验 LITTLE 上限825600降到652800，BIG维持902400 kHz，降低持续温度。延长外层观察后发现运行环境 hardlink 跨 NFS export 返回 EXDEV，退化成大规模复制；R5 为定位后主动停止。 |
| Steam R6 | 将 pressure-vessel 可写目录移到与 Steam runtime 同一 NFS export，hardlink 对照成功。后续 emulated pressure-vessel 在 `FEX_ROOTFS=/` 下执行 x86 srt-bwrap 失败，暴露 native escape 缺失。 |
| Steam R7 | 使用 N34 已审官方 ARM64 pressure-vessel tools prefix，保持前端原始 Steamrt3c image。进入 native bwrap/adverb、ldconfig、CEF；随后 zygote `FATAL ... ENOENT`，status133。 |
| Steam R8 | 单变量 `-no-cef-sandbox` 诊断兼容参数：实际 CEF argv 包含 `--no-sandbox`，前述 zygote FATAL 未在本轮复现；但出现 WebHelper 无响应弹窗，仍未验收。客户端超时124，收尾恢复0。结束时 D-Bus disconnected FATAL 与清理同一时刻，不能倒置成首次启动失败原因。 |

R8 的 Steam console 在 UTC06:24:20 报 `Failed creating offscreen shared JS context`；WebHelper 实际 CEF 执行约06:25:52，错误窗口先于 WebHelper 真正就绪。支持“内部等待期限与运行环境准备延迟不匹配”假设，但尚不证明它是唯一根因。累计日志含多轮历史，分析必须按时间边界，不能把 R7 的 zygote 行误算 R8 新故障。

## 安全与恢复

默认仍是原始 schedutil / LITTLE1766400 / BIG2649600 kHz；652800/902400 仅为本轮进程所有权范围内的临时上限，退出恢复。没有修改 CPU trip、充电策略或内核保护。

每轮 cold gate：23个热区均≤45°C、电池≤39°C、电量≥25%、可用内存≥512MiB。运行中任何观测热区≥50°C或电池≥40°C即停止；软件轮询不构成温度绝不瞬时越界的保证。原始保护仍保留。

每轮独立 systemd oneshot/cgroup，bounded timeout，ExecStopPost 恢复 CPU 上限、render node 原权限与 firmware path，调用既有 fbcon 恢复。R8 实测 CPU回读1766400/2649600，render权限恢复，firmware恢复、fbcon恢复程序0。该轮实体绿色文字尚未重新由用户确认，不扩充跨 boot 恢复结论。

CEF sandbox 被关闭仅用于无账号的限时诊断，**不是修复 sandbox，更不是生产安全验收**；外层 pressure-vessel 保持。没有登录、扫码、接受条款、购买、下载游戏或记录按键。不能在此配置下直接要求用户登录。

## R9：正在验证的存储变量

将同一份公共 `steamrt3c_platform_3c.0.20260729.253765` 运行环境与可写工作区放入 UID1000 RAM 目录；原始字节与 image版本不变，native prefix、FEX、显示方向、限温、CPU cap、sandbox诊断参数保持 R8。

归档330373120字节、7459 entries，SHA256 `2101918f5f9761c43e189b314cf2d6323c1b882e3d1c0a68af05358dd030ece1`。审查唯一相对路径、无特殊节点、无 symlink 后代写入、hardlink 不越出归档后，以 UID1000 在全新 RAM 目录解包。整个准备也有温度/内存保护和独立 cgroup timeout，准备后 CPU caps 恢复。

使用上游脚本明确支持的开发者环境覆盖 `STEAM_RUNTIME_STEAMRT=/run/n36-runtime-r9/runtime`；上游将 custom runtime 标为 unsupported。本次不是替换其他版本，而是相同公共 runtime 的 RAM 副本。`PRESSURE_VESSEL_VARIABLE_DIR=/run/n36-runtime-r9/var` 保持与源同 filesystem。准备已 PASS，版本与关键 SHA 已回读。

R9 在 uptime46650.36、cluster1-thermal=50100m°C 触发保护，WebHelper 尚未完成启动，故 RAM 迁移是否改善启动期限仍 **未判定**。CPU、firmware、render、fbcon恢复程序均0。R10 仅把临时 BIG上限902400改为设备所列最低825600 kHz，其余沿用R9；R10结果待日志。没有为通过测试调高温度限制。

## 证据位置与后续门槛

工作证据：`artifacts/N36-STEAM-CLIENT-R1-20261101/`。`pre-ui-evidence.tar`、`steam-r2-evidence.tar` 和 `rounds3-8.tar` 已复制到 Windows，校验 SHA、唯一安全条目后解包；不是只留在手机 RAM。R3–R8归档SHA256 `adf0392385a89658b4f3e3a5c266343a295792680b33c035f1a11ab9eb7d697f`，150条目录/普通文件。只保存测试状态及选定无账号启动日志，不抓取整个 HOME/config/htmlcache。

下一步按第一失败节点推进：R9 启动耗时/CEF 实际错误 → 可用 UI → 单独校正逻辑分辨率与方向 → 正常退出与实体 fbcon。Steam Input、Proton/Touhou、生产安全与持久安装均未因本轮而完成。

## R10 USB 中断检查点（2026-11-01 14:45后）

R10 已回读临时 caps652800/825600；最后成功串口快照 uptime46870.82，最高热区48.8°C、电池36.3°C、SOC99%。公共 WebHelper 日志已进入06:44:21的 capsule-capture-libs；尚没有本轮 CEF 就绪或可用UI的证据。

下一次串口打开失败 `Could not find file COM16`。Windows随后只枚举 COM1，未见手机 ACM/RNDIS/fastboot；WSL keepalive PID45516仍存在、uptime约10小时，不能套用旧的“WSL退出”根因。普通 ping 单独返回成功不代表手机 USB/应用链存活。**中断原因未确定**，不能归为温度、FEX、供电、内核崩溃或用户拔线。

已请求用户先不要重启并提供实际画面/线缆状态。没有重复向消失串口发送命令，没有擅自重启或重新boot。R10 单元设计有670秒上限及 ExecStopPost，但失联后无法回读，**不能宣称本轮收尾实际完成**。R9采集恢复0已保存于 Windows串口记录；R9完整RAM状态尚未导出。

可用的 NFS服务端公共启动日志另外只读复制到 `r10-host-log-snapshot/` 并保存 SHA；这是主机副本，不等于取回手机私有RAM状态。局部行可能写入未完成，分析按实际截止时间。`R10_USB_DISCONNECT_HOST.txt` 保存电脑端观察。照片副本 `USER_STEAMWEBHELPER_NOT_RESPONDING.jpg` 是前一轮R8错误弹窗，不是R10画面。

恢复后先辨认设备/boot ID与服务状态，取回R9/R10证据、核对实际CPU/firmware/render/显示恢复，然后再决定新实验；不要在不知道旧unit状态时启动另一个图形会话。

用户确认USB重插后，Windows出现描述符请求失败设备（ProblemCode43，LastArrivalDate15:00:05，Port_#0003.Hub_#0002），串口仍仅COM1。VID0000不能证明设备身份，仅记录时间相关性；没有重置USB设备或重启手机。等待确认实际屏幕状态，证据USB_REPLUG_CODE43_20261101.txt。

用户确认仍显示绿色文字/Linux控制台。已保存review后仅对Windows中该Code43失败节点执行一次PnP restart，命令成功但等待后仍报同一描述符错误，未恢复串口。没有重启手机或USB控制器。此操作只证明主机节点重启不足以恢复连接；已请求保持开机、同一根线改接另一个电脑USB端口进行单变量物理对照。绿色画面不替代R10完整退出/恢复日志。
