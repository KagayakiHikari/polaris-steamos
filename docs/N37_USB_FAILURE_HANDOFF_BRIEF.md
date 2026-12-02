# USB 链路死亡问题交接简报（给新模型/新人）

**日期**：2026-11-05　**设备**：Xiaomi Mi MIX 2S（codename `polaris`）— Snapdragon 845 / Adreno 630 / ARM64

## 一句话问题

**Gamescope+Steam 工作负载启动后约 1.8–3 分钟，USB gadget 链路整体死亡（RNDIS 网卡 + ACM 串口 + composite 同时消失），Windows 重枚举失败报 Code 43（设备描述符请求失败）。三次独立运行同窗口同签名。**

## 系统架构（全部 RAM-only，无 flash）

```
fastboot boot（镜像 14.5MB, SHA256 127e2413…）
→ Linux 7.1.0-rc1-sdm845 内核 + polaris DTB + initramfs
→ USB gadget: RNDIS(192.168.7.2) + ACM serial(COM16) on UDC a600000.usb
→ NFSv4.1 只读根文件系统 over USB 以太网（经 Windows portproxy→WSL2 nfsd）
→ Arch Linux ARM + systemd
→ gamescope(direct DRM) + seatd → FEX(x86 emu) → Steam Client/WebHelper
```

**关键含义**：USB = 同时承载控制通道（串口）+ 根文件系统（NFS）。USB 死 → NFS 根死 → 设备状态不可回收。

## 已证伪的假设（排除项）

| 假设 | 反证 |
|---|---|
| 主机 CPU 负载/资源竞争 | N37 主机完全空闲，照样死（本次实验） |
| CPU 频率上限 | R10（825600 限频）与 R12/N37（默认 2649600）都死 |
| USB runtime PM autosuspend | 四节点实测 control=on/active、suspended_time=0 |
| 温度守护误触发 | 冷启动 40°C、全程 guard 未触发停止 |
| 纯 USB 流量负载 | 10min idle、32MiB NFS bulk read、完整 bootstrap+staging 都存活 |
| gamescope 本身 | N24 时代 gamescope direct-DRM 立方体曾 PASS（注：当时环境/配置可能有差异，不可直接引用为新证据） |

## 失效时间线（N37，与 R12 同型）

- T+0：systemctl start steam unit（seatd→gamescope→FEX→Steam）
- **T+1m48s：ping 真超时 → 同一秒内 D004 composite/COM16/RNDIS 三件 PnP 离站**
- T+~1min：Windows 端出现 `VID_0000&PID_0002` Code43 幽灵节点（描述符请求失败）
- 之后：无重枚举成功；设备屏幕=内核 hung_task WARN 循环

## 设备侧屏幕证据（失联后唯一通道，照片存档）

```
msm_drm ae60000.display-controller: [drm] vblank wait timed out on crtc 0
Workqueue: events drm_fb_helper_damage_work   ← 卡在 drm_crtc_wait_one_vblank
drm_vblank.c:1329 WARN 循环持续刷屏（uptime 1140→1206s 确认仍在刷）
nfs: server 192.168.7.1 not responding, timed out
Tainted: G W O；内核存活、控制台仍滚动（DPU 降级卡死非硬死）
```

**显示挂起与 USB 死亡同窗口（~2min），先后顺序未定**——可能同源（时钟/电源域）也可能互为触发。

## USB 硬件路径

- UDC `a600000.usb`（dwc3），父节点 `a6f8800.usb`（dwc3-qcom-legacy）
- HS PHY `88e2000.phy` = qcom-qusb2-phy；SS/DP PHY `88e8000.phy` = qcom-qmp-combo-phy（**USB3 与 DisplayPort 共用 PHY**）
- 主机端：D004 composite → ROOT_HUB30 → AMD xHCI；**全程同一根数据线**（无备用线对照）
- 内核源：`src/sdm845-mainline-linux` @ `85f1df2a4ec71d7a91dd95a7a49f889d1595ffa8`

## 约束

- RAM-only；禁 flash/erase/EDL/getvar all；一次只改一个变量
- USB 采集只能元数据（枚举/状态/问题码），禁载荷抓包（隐私白名单）
- 电量门 ≥25%（建议 ≥40%）；fastboot 下不充电，关机态可充
- `-no-cef-sandbox` 仅诊断用，非验收配置

## 下一步候选实验（按性价比排序，供你评估）

1. **gamescope-only 对照**：同 boot 只跑 gamescope+立方体（不起 Steam/FEX）——若 USB 活 → 触发源在 Steam/FEX 侧负载而非显示；若也死 → 显示/GPU 负载本身
2. **线缆/口对照**：换一根已知可靠数据线 + 换主板后置 USB 口——Code43 描述符失败是物理层边缘的典型表征，最便宜的单变量
3. **设备侧时序探针**：修 `stream-evidence` 的 `mkdir -p` bug 后，把 `cat /sys/class/udc/*/state`、dwc3 link state、DPU/PHY debug 节点以 1–2s 周期经 NFS 流出——抓「谁先死」的毫秒级证据（当前只有 10s 周期且本轮没跑成）
4. **kernel trace**：dwc3 event/trace + phy-qcom-qmp-combo 寄存器快照（若能保留到失联前最后一刻写出）

## 证据位置（Windows 侧）

- `C:\polaris-project\docs\N37_USB_IDLEHOST_R1_RESULT_20261105.md` — 完整结果
- `C:\polaris-project\artifacts\N37-USB-IDLEHOST-R1-20261104\` — watcher JSONL、ping 日志、屏幕照片×2、bootstrap 证据、staged 脚本、NEXT_BOOT_RUNBOOK.txt（15 分钟可重放）
- `C:\polaris-project\artifacts\N37-HOST-RESTORE-R1-20261104\HOST_STATE_LOG.md` — 全程记录
- 相关旧档：`docs/N36_*`（R10/R12 前两次失联）

## 当前设备状态

fastboot 模式、电量 ~3889mV（≈45%）、同一根线连 PC；主机侧 WSL NFS exports/portproxy/watcher 均保留。
