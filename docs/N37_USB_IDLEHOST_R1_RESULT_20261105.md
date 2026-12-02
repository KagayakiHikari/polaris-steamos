# N37：USB-idle 主机假设单变量实验 R1 结果（2026-11-05）

## 实验设计

- **单变量**：主机负载条件 = **空闲**（对照 N36 R12 期间主机编译大项目）。其余全部沿用已验收的 R12 等价配置：同一冻结镜像（SHA256 `127e2413…34379`，14,512,128B）、默认内核温控（schedutil 1766400/2649600）、UID1000、native PV、RAM steamrt3c、FEX、私有 D-Bus、X11 local 授权、`-no-cef-sandbox` 诊断参数、1080x2160 normal。
- **判定边界**：首次 USB 事件或可用 UI 证据。USB 再断 → host-idle 假设不成立 → 转向设备侧 USB 路径。
- **新增观察手段**：`usb_enumeration_watch.ps1` 元数据 watcher（仅枚举/状态/问题码，不采载荷）+ RNDIS ping 观察器 + 设备侧 stream-evidence（经 NFS）。

## 执行链（全部 PASS，直至启动点）

| 阶段 | 结果 |
|---|---|
| 冻结镜像 SHA | 匹配 `127e2413…` |
| bootstrap 链 | rescue→nfs→switchroot→stage→setup→handoff 全 PASS，`N5B_SYSTEMD_HANDOFF_PASS` |
| env 恢复 | 5 个 NFS 挂载、FEX/x11/gamescope/fuel/pmi8998_fg sha 全 OK，/proc/mounts 实证 |
| 容量门 | **51%**、电池 33.3°C（≥25% 门槛通过；充电至 ~3.89V 后开机） |
| staging | 10/10 文件（5+2+1 steam-r12、prep、restore、2 units）sha+语法验证 |
| runtime 解包 | `PREPARE_RUNTIME_R9_PASS`、`PREP_CAPS_RESTORED 1766400 2649600` |
| steam-r12 启动 | 01:30:36 `systemctl start`，阻塞中=unit 活跃（后失联确认在跑） |

## Step 4 判定：USB_FAILED_UNDER_IDLE_HOST

**时间线（本地时区 +08:00）**：

- 01:30:36 — unit 启动，Steam/Gamescope 负载开始
- 01:32:22 — i=64 最后一次真实 ping OK（~1.3ms）
- **01:32:24–29 — i=65,66 真超时（链路死亡，启动后 ≈1m48s）；之后 0ms「OK」均为 Mihomo TUN 假应答**
- **01:33:29 — D004 composite/COM16/RNDIS 三件同时离站；`USB\VID_0000&PID_0002` Code43「设备描述符请求失败」幽灵节点出现（Error, problem=43）**
- 之后无 VID_18D1 重枚举；phantom 持续 Error；fastboot 无设备

**与 N36 R12 失联签名完全一致**：启动 ~2–3 分钟、三接口同死、Code43 描述符失败、设备 RAM 态不可回收（NFS 根随 USB 死）。

### 设备侧屏幕证据（用户提供照片，唯一观测通道）

失联后屏幕显示**内核 hung_task 转储**（非 gamescope 画面、非恢复绿标），可辨认内容：

- `msm_drm ae60000.display-controller: [drm] vblank wait timed out on crtc 0`
- 栈：`drm_crtc_wait_one_vblank` / `drm_client_modeset_wait_for_vblank` / `dpu_crtc_wait_for_wb_commit_done`
- `Workqueue: events drm_fb_helper_damage_work` — fbcon 刷新 workqueue 卡在 vblank 等待
- 多次 `Call trace:`/`---[ end trace ]---`（hung_task watchdog 周期倒栈，kernel alive）
- `nfs: server 192.168.7.1 not responding, timed out`（USB 死亡后 NFS 根不可达）
- 模块：`pmi8998_fg usb_f_acm usb_f_rndis u_ether usb_f_ecm libcomposite`

**故障模型修正**：第二张照片时间戳 uptime≈1204–1206s（≈当时本地时刻），证明 WARN dump 为**持续循环发生**（`drm_vblank.c:1329` 于 kworker/`drm_fb_helper_damage_work`：等 vblank→超时→WARN→重试），显示流水线为**持续降级卡死态**而非硬死；内核存活、控制台可滚动。首张时间戳实为 ≈1140s（非此前误读 140s）。**显示挂起确切起点无法从屏面钉死**（无 dmesg/serial 通道），但与 USB 死亡同属启动后 ~2min 窗口。因果方向未定论：DPU 挂起与 USB 死亡可能同源（时钟/电源域/PMIC）或互为触发，而非「gamescope 直接杀 USB」。无 fbcon 恢复绿标 → gamescope 生命周期未正常收尾（unit 未走完 ExecStopPost 或恢复未触达屏幕）。

## 结论

1. **主机负载/资源竞争假设被证伪**（NOT SUFFICIENT）：主机空闲、无编译，USB 仍在同一时间点死亡。
2. 三次独立运行同一模式：R10（低频）、R12（默认温控+编译主机）、N37（默认温控+空闲主机）→ **共同变量是工作负载本身**（Gamescope/seatd/GPU 激活 + FEX/Steam）。
3. 设备侧未排除方向（按新证据重排）：
   - **DPU/显示流水线挂起（新实锤）**：vblank timeout + fb_helper 卡死，时间可能先于 USB 死亡——与 USB 可能同源（时钟/电源域）或互为触发
   - 线缆/接触（全程同一根线，无备用线对照，Code43 描述符失败是典型物理层表征之一）
   - DWC3 链路稳定性（GPU/内存压力下的 link power state）
   - qmp-combo PHY（USB3 SS + DP 同 PHY，显示活动可能影响）
   - 热-电源耦合（R12 峰 76.2°C）、PMIC 共享轨

## 附带发现（方法学）

- **ping 观察器污染**：Mihomo TUN 网卡（192.0.2.5）UP 时，真 RNDIS 死亡后 ICMP 被隧道本地应答（0ms 假阳）。真断点信号 = 延迟从 ~1.3ms 跳 0ms + 超时簇。观察器需加 adapter-presence 或延迟阈值校验。本次真实断点以超时簇+PnP 为准。
- **stream-evidence-r12.sh 缺陷**：`mkdir -m700` 无 `-p`，dst 目录持久存在时脚本即死 → 本轮无 NFS 流式落地（仅观察层损失，设备侧 /run 证据同样不可达）。修复：加 `-p`。
- `fastboot oem poweroff` 实际行为 = 复位回 fastboot（非关机）；`fastboot reboot` 无 bootable system 自动回 fastboot（证实本机未装系统）；`charger-screen-enabled=0`；fastboot 接 PC 口实测不充电。

## 证据

- `artifacts/N37-USB-IDLEHOST-R1-20261104/`：usb_enum_watch.jsonl（事件时间线）、steam-run-ping.txt（真断点 i=65/66）、bootstrap/*（5 个阶段证据目录）、stage-next/、stage-all-r12.ps1、cmd-*.sh、verify*.txt、steam-unit.txt、NEXT_BOOT_RUNBOOK.txt、wsl-ensure-exports.sh、check-*.sh
- `artifacts/N37-HOST-RESTORE-R1-20261104/`：HOST_STATE_LOG.md（全过程记录）、HOST_RESTORE_REVIEW.md
- 设备侧 RAM 态（/run/n36/steam-r12-state、unit log、steam.log、gamescope.log）：**不可达**（USB 死+NFS 根死），同 N36 情形
- **不可验证项**（USB 死前未回读，不虚构）：n36-steam-r12 最终退出码/恢复 RC、CPU caps 终态、firmware path 恢复、render node 属主恢复、fbcon 恢复 RC、Steam/WebHelper 实际执行进度、UI 是否曾出现。屏幕无恢复绿标 → ExecStopPost 收尾**未确认**完成
- 主机侧无 WSL/文件系统改动超出既有 exports/binds

## 下一步建议（Step 4 之后，不在本次范围）

- 换一根已知可靠的数据线做对照（用户确认有无线材）；或换主机 USB 口/直连后置口
- 设备侧 USB 链路诊断：dwc3 link state、PHY 状态、与 GPU/display 时钟域的时序关系——需要把 UDC/PHY/dwc3 trace 采样也送进 NFS 流（修 mkdir 后）
- 若线缆排除后仍复现 ~2–3min 死亡窗口 → 转 dwc3/PHY/电源域深挖（kernel trace、phy tune、链路层 PM 禁用对照——注意基线已证 control=on 非 autosuspend 根因）
