# N37 steam-r14 收敛实验结果 — 2026-11-06

## 变量定义
单变量 vs R12：删除全部 4 个 `HTTP_PROXY/HTTPS_PROXY/http_proxy/https_proxy=192.168.7.1:18892` env。
其余同 R12（CEF GPU 保持开、setpriv/dbus/PV env/FEX 不变）。

## 执行
- boot_id `00000000-0000-4000-8000-00000000002f`；47%/27°C；链全恢复
- ~21:18:30 `systemctl start n36-steam-r14.service`

## 判定：SIGNATURE A 第四次复现
- 21:20:48 ping 断（~2min15s，同死亡窗）
- 21:21:05–06 COM16/RNDIS `changed`
- 21:21:06–07 `VID_0000&PID_0002` Code43 幽灵 `arrived`（CM_PROB_FAILED_POST_START）
- watcher 抓全 3 事件；NFS 流未落盘（同 A 特征）

## 结论
**代理 env 不是触发器。** 移除后 USB 仍在 ~2min 同点死亡、同签名。

## 签名 A 复现矩阵（4/4 同窗口同形态）
R10（限频）/ R12（默认）/ N37（空闲主机）/ r14（无代理）

## 剩余未排除域
Steam 本体代码（steam.sh/WebHelper/进程模型）vs wrapper 栈（setpriv-uid1000/dbus-run-session/PV env/FEX 启动方式）。下一发 r15 切割。
