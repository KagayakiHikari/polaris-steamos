# N37 Steam 栈内部二分结果（r15/r16）— 2026-11-06

## 实验定义

| 发次 | 单变量（vs R12） | 目的 |
|---|---|---|
| r15 | `steam.sh` → `bash -c "sleep 590"`，setpriv/dbus/FEX/全部 env 保留 | Steam 本体 vs wrapper 栈 |
| r16 | `steamwebhelper.sh` + `steamwebhelper` 替换为 `exec sleep 599`（uid1000 写 NFS，结束后 host 侧已恢复） | steamwebhelper 是否为必要触发 |

## r15 结果：USB_SURVIVED_WRAPPER_ONLY

- client.rc=0 / gamescope.rc=0 / worker.rc=0 干净退出
- ping 1400/1400 全 OK @1ms、watcher 0 transition、UDC configured、guard 全 PASS
- **结论：wrapper 栈无罪**（setpriv-uid1000/dbus-run-session/FEX 启动/PV env/代理 env 均不构成触发）

## r16 结果：USB_SURVIVED_NO_WEBHELPER

- steam.sh 正常启动（STEAM_RUNTIME enabled、runtime up-to-date）
- **全窗口（>8min 观测 + 全 600s 边界）零死亡签名**：ping 仅 2 个单点 FAIL、watcher 0 transition、UDC configured
- 温度证据：SoC zone 持续 ~65-68°C（vs gamescope-only ~46°C）→ FEX/steam 进程群持续活动
- **诚实限制**：steam.log 在 setup 后无新输出，steam 本体活跃状态为推断（温度证据），非直接验证
- 副作用观察：unit 670s 截止后设备进入用户态深饥饿（systemd/ACM 无响应、RNDIS ping 存活）——webhelper stub 下 steam 客户端疑似持续 respawn/重试，测试后残留负载未自行消散

## 收敛结论

签名 A（~2min 枚举死+Code43）的必要条件收敛为：

```
gamescope 会话 + Steam 本体 + steamwebhelper（CEF GPU 开）
```

- 无 Steam 本体 → 不死（r15）
- 无 webhelper → 不死（r16）
- webhelper + CEF GPU 关 → 换死法（签名 B 数据面饿死，r13）
- webhelper + CEF GPU 开 → 签名 A（R10/R12/N37/r14 四连同窗口同形态）

**触发域锁定：steamwebhelper 的 CEF GPU 路径（多进程 Vulkan/ANGLE 经 FEX thunks → Adreno）**

## 证据

- `ping-r15.log`（1400 全 OK）、`ping-r16.log`
- `usb_enum_watch_gfx.jsonl`（两发均 0 transition）
- `n36-usb-recovery-r15-log-stream`（176 文件）、`n36-usb-recovery-r16-log-stream`（54 文件）
- steamwebhelper 原件已 host 侧恢复（`wsl-restore-webhelper.sh`）
