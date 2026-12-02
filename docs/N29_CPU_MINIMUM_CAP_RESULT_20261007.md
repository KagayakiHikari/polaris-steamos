# N29 最低频双簇筛选结果（2026-10-07）

## 结果

最低候选 caps（LITTLE 300000 kHz / BIG 825600 kHz，CPU0–7 八线程）运行请求 900 秒后，在 793.820 秒因电池温度保护停止。`#DONE` 为 `interrupted`、6352 rows；`case.rc=1`，`restore.rc=0`。分析器返回 `HOLD`，因此吞吐、late frequency 与趋势不做排名，最低频候选**尚未通过持续性能资格**。

这次比前一个双簇中断 case 多保留了 `guard-observations.log`。最后完整 `sample` 在 uptime 28327.57 记录热区最高 49.5°C、电池 39.8°C；随后 uptime 28328.64 的 guard 原始记录电池温度为 400 deci°C，即 40.0°C。保留的 runner 先记录 raw 值再检查 `t < 400 && t >= 0`，故这次能确认电池保护的精确触发读数。它没有越过 CPU/SoC 50°C 硬停线：504 个完整 sample 的最高热区读数为 49.5°C，出现在 `cpu5-thermal`。

启动 gate 是热区最大 44.4°C、电池 38.5°C。停止后启动器记为 battery-temperature HOLD；cleanup `restore.rc=0`，独立最终 cap 读回为 policy0=1766400、policy4=2649600 kHz，与实验前值一致。该 case 不允许把 N29 前一个 902400 kHz dual case 的任何缺失触发值补成 40.0°C；精确400读数只属于本次归档。

## 分析与证据

输入归档 r2.tar（本地归档） 大小 3,481,600 bytes，SHA-256 `df88c6cda1b82846c6b0dfda0e309b18b2a94fa676218f0aeef326d33046e36a`。解包先检查 SHA、路径 containment，并拒绝符号链接、硬链接和特殊文件。证据与 case 的运行状态见 r2-verification.json（本地归档），分析器输出为 r2-analysis.json（本地归档），逐时点 review 为 r2-run-review.json（本地归档）。

对比表更新为 frequency-temperature-comparison-v3.csv（本地归档）。v1 与 v2 保持不变；v3 将本次 300/825.6 MHz 结果作为 `HOLD_BATTERY_TEMP_CONFIRMED_UNRANKED` 独立行，记录完成采样内 49.5°C 热峰和明确的 40.0°C guard observation，但不填写不完整 workload 的吞吐或晚段频率。

## 范围与后续候选

这是一个 RAM-only、同 boot 内的低频双簇 CPU 筛选，不是默认模式、跨 boot 复现、GPU/FEX 游戏或游戏帧率验收。短于请求时长的完成样本不能证明 15 分钟或全天稳定。CPU/SoC 45°C、电池39°C启动线及 CPU/SoC 50°C、电池40°C停止线均未提高；这次明确在 40.0°C 电池 guard 停止。

下一候选保持相同 LITTLE 300000 / BIG 825600 kHz 和八线程，只增加 systemd `CPUQuota=600%`（period 100 ms，6 CPU-equivalent budget），并由 `ExecStartPre` 检查 `cpu.max=600000 100000`，guard 还监督 quota/deadline。它是一个不同变量的独立 case；截至本报告时仍在冷却等待阶段，必须等启动条件 ≤45°C/≤39°C，不计入本次结果，也不能预称通过。此次最低频实验本身仍为 HOLD、尚未 qualified。
