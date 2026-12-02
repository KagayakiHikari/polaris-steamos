# N37 steam-r13 收敛实验结果 — 2026-11-05

## 变量定义

单变量 vs R12：`steam.sh -gamepadui -no-cef-sandbox` → `steam.sh -gamepadui -no-cef-sandbox -cef-disable-gpu`
其余全部同 R12 等价路径（gamescope/seatd/firmware/render/guard/setpriv-uid1000/dbus-run-session/FEX/PV env/代理 env 均不变）。

## 执行链

- boot_id `00000000-0000-4000-8000-00000000002e`；fastboot boot 冻结镜像 SHA `127e2413…`
- rescue → NFSv4.1 → switchroot → N5B_SYSTEMD_HANDOFF_PASS
- env-restore：5 NFS 挂载 + FEX/x11/gamescope/fuel 哈希全 OK；电池 56%、27.8°C
- stage-all-r13.ps1：9/9 + 补 r12 guard 1 件；runtime-r11-prep PASS（caps 恢复 1766400/2649600）
- `systemctl start n36-steam-r13.service` 于 ~14:04:30（host time）发射

## 判定：SIGNATURE B —— 数据面死亡、枚举存活

| 观测通道 | 结果 |
|---|---|
| USB watcher | 全程 **0 transition**（D004 composite/COM16/RNDIS 始终 Status:OK，无 Code43） |
| 接口绑定 ping | 14:05:05 单点抖动；14:08:40–50 首个 ~10s 饿死窗；**14:09:43 起永久 FAIL**（→1400 样本末）；至 14:26+ 手动 ping 稳定 ~50% 丢包 |
| ACM 串口 | 14:16 起多次探测 **0 字节回包**（端口可开，无响应） |
| NFS 证据流 | i=0–9 正常（uptime ~319），其后停滞（同早期 runs 的饿死特征） |
| Steam 进度 | `STEAM_RUNTIME enabled`、`runtime up-to-date`（WebHelper 启动前后失联） |
| guard | i=9 前全 PASS（56%、~30°C 电池、zone ≤50°C） |
| 恢复 | unit 670s 截止（~14:15:20）后 ≥8min 未恢复 |

## 与签名 A 对比

| | 签名 A（R10/R12/N37） | 签名 B（r13） |
|---|---|---|
| 枚举 | ~2min 三接口齐死 + Code43 | 全程存活 |
| 数据面 | 随枚举死 | ~4.5min 起饿死、不恢复 |
| 深度 | 控制器级（dwc3 复位） | 功能级（端点数据饿死） |

## 解读

- `-cef-disable-gpu` → WebHelper 软渲染 → CPU 风暴更重 → 数据面饿死早于枚举失败到达
- **不可判定项**：CEF GPU 是否为签名 A 枚举死亡的必要成分——失败模式变了，不是「活过死亡窗」
- 新知：Steam 栈存在**第二种失败签名**（数据面饿死不恢复），其起点晚于签名 A 的 ~2min

## 证据位置

- `artifacts/N37-USB-IDLEHOST-R1-20261104/ping-r13.log`（1400 样本、含两次 DROP/RECOVER 边界）
- `artifacts/N37-USB-IDLEHOST-R1-20261104/usb_enum_watch_gfx.jsonl`（r13 期间无 transition）
- `n36-usb-recovery-r13-log-stream/`（NFS 流 i=0–9：status/kernel-tail/launcher-tail）
- `serial-runs/run-20261105-141636` 与后续（0 字节探测记录）

## 下一步

- 屏幕目测（内核倒栈 vs 冻结 UI vs RESTORED）→ 判定 wedging 层级
- 电源重启 → r14（去代理）或调整实验设计
