# N29 BIG902 延长测试：用户暂停记录

日期：2026-10-07。此记录补充 [N29 R1 CPU 筛选报告](N29_CPU_SUSTAINED_PERFORMANCE_REPORT_20261007.md)，不修改该 sealed 报告或原 manifest。本次是 BIG 簇 902.4 MHz、4 个 worker（CPU 4–7）、little 上限 300 MHz 的独立 900 秒延长测试；测试在用户明确要求暂停时中断，不能按完成的 900 秒测试或性能资格结果解读。

## 暂停状态

通过 systemd 有序停止运行中的 `n29-big902-long.service`。冻结前服务状态为 `failed/exit-code`，`ExecMainStatus=143`；benchmark 尾行记录 `status=interrupted elapsed_ms=457070 rows=1832`。因此实际 benchmark 时间为 **457.070 秒**，不是目标 900 秒。测试因用户暂停而中断，**不是温度保护触发**。

runner 清理状态为 `case.rc=143`、`restore.rc=0`。little/big scaling max 已恢复到启动前值 `1766400/2649600 kHz`。停止后 thermal-zone 最高读数为 48.5°C，电池为 39.5°C；没有达到 50°C/40°C 停止门限。CPU benchmark 进程已退出，服务 cgroup 为空。系统中仍见的 `atomic-worker-*`/`gpu-worker` 是 PPID 2、空命令行且位于根 cgroup 的内核任务，不属于已停止服务，未对其发送信号。

归档和导出完成后才清除了该 unit 的 failed 标记。最终 unit 为 `inactive/success`、`NFailedUnits=0`；频率仍为 `1766400/2649600 kHz`，benchmark 进程仍不存在。该清理后的即时采样为 44.8°C / 38.8°C，与暂停时冻结的 48.5°C / 39.5°C 分开记录。

## 部分负载数据

电话归档中的 benchmark 记录了 1,492,755,328 个 work units，即 **3,265,923 units/s**（按实际 457.070 秒计算）。这个数值只表示本次部分 CPU 基准负载，不代表游戏帧率、能效或已完成的 900 秒持续性结果。

telemetry 有 215 个样本，首末配对样本 uptime 为 30020.06–30475.73 秒，跨度 **455.67 秒**。首个配对样本的最大热区为 44.8°C；记录峰值 **48.8°C**，出现在 `cluster1-thermal`、uptime 30300.65 秒；最后配对样本最大值仍为 48.8°C。首末净升幅为 4.0°C，折算平均斜率 **+0.527°C/min**；首样本至记录峰值的斜率为 **+0.855°C/min**。这些斜率描述本次单次、部分运行的传感器采样，不是冷却模型或可移植热性能保证。

guard 原始电池温度从启动时 38.3°C 升到最后记录的 39.5°C，最大值 39.5°C；停止时 sysfs 读数也为 39.5°C。停止快照的热区最高值 48.5°C 与 telemetry 历史样本峰值 48.8°C 分别保留，不能混作同一时刻读数。

## 归档证据

冻结归档为 `artifacts/N29-CPU-SUSTAINED-R1-20261007/big902-long-paused.tar`，大小 **1,218,560 bytes**，SHA-256 `822a37acbc9b5a714cd4a761b9b6c7ed5e979f63693c1d101d98abad481f3b13`。phone/host 哈希一致，导出返回码为 0。归档审计通过：20 个成员，无重复、路径穿越、链接、特殊文件或文件/目录冲突；分析 JSON 为 `artifacts/N29-CPU-SUSTAINED-R1-20261007/big902-long-paused-verification.json`。该归档是暂停时的部分 case 快照。

本次未启动后续 CPU case，也没有游戏测试。N29 的性能模式仍未通过资格验收；本文不宣称 best mode、跨启动重复性或游戏表现。新增证据的哈希列于单独 manifest `artifacts/N29-CPU-SUSTAINED-R1-20261007/N29_BIG902_LONG_PAUSED_SHA256SUMS_20261007.txt`，不改写旧归档 manifest。
