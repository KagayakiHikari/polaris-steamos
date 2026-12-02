# N29 CPU 持续候选 host review（2026-10-07）

## 结论

N26 R1/R2 给出了频点的 10 秒初筛，不足以批准持续 profile：全部 `measurement_steady_state_candidate=false`，分析规则要求后半段至少 30 个吞吐样本，而每个初筛只有 5 个后半段秒样本。N29 应继续 RAM-only CPU 筛选，不能先切游戏/FEX，也不能把任何短测频点写入默认或 `validated_modes`。

低温优先参考线为全部 CPU/SoC 热区后段不超过 48°C；实验保护停线维持 CPU/SoC 任一热区 50°C、电池 40°C，启动条件维持 CPU/SoC 不高于 45°C、电池不高于 39°C。48°C 是候选筛选目标，50/40°C 是强制停止线，两者不可互换。不得提高原 cooling、critical trip 或其他保护。

## N26 证据摘要

数据来自 R1 analysis-results.json（本地归档） 和 R2 analysis-results.json（本地归档），并与 [N26 continuation report](N26_CPU_CONTINUATION_REPORT_20261006.md) 交叉核对。R1 有 25 个完整 10 秒 case，另一个 case 为 HOLD；R2 增加 4 个完整 case 和一个 HOLD。完整测量都是固定 4 线程、仅压一个簇、整数工作负载；吞吐单位为百万 work units/s，不代表游戏帧率或功耗。

| 簇及上限 | 后半吞吐（M units/s） | 采样最高 CPU/SoC 温度 | 温升斜率 | 记录 |
|---|---:|---:|---:|---|
| LITTLE 1.6128 GHz | 5.857 | 46.8°C | +4.7°C/min | 10 秒筛选 |
| LITTLE 1.6896 GHz | 6.135 | 47.5°C | +2.1°C/min | 10 秒筛选 |
| LITTLE 1.7664 GHz | 6.414 | 47.5°C | +8.3°C/min | 10 秒筛选；升温趋势较高 |
| BIG 1.0560 GHz | 3.800 | 46.1°C | 0.0°C/min | 10 秒筛选 |
| BIG 1.2096 GHz | 4.358 | 46.8°C | 0.0°C/min | 10 秒筛选 |
| BIG 1.2864 GHz | 4.638 | 47.5°C | +5.5°C/min | 10 秒筛选 |
| BIG 1.3632 GHz | 4.916 | 48.1°C | +5.5°C/min | 超过 48°C 优先目标 |
| BIG 1.4592 GHz | 5.264 | 46.8°C | +5.5°C/min | R2 完成；R1 同频 case 因用户中断 HOLD，不用于排名 |
| BIG 1.5360 GHz | 5.544 | 47.8°C | +9.6°C/min | 10 秒筛选，升温趋势较高 |
| BIG 1.6128 GHz | 5.821 | 48.1°C | 0.0°C/min | 超过 48°C 优先目标 |
| BIG 1.6896 GHz | 6.101 | 49.1°C | +9.7°C/min | 低于 50°C 停线，但不满足低温目标 |

R2 的 1.7664 GHz BIG case 是 `HOLD`：保护停止先于有效完整样本，不可排名； continuation report 记录停止前最后完整温度采样为 49.8°C。R1 同频案例也因非零 case 返回码 HOLD。R2 实测温度最高 49.1°C；R1 完整 case 最高 48.1°C，另有用户中断 case 采样到 48.8°C。R1 电池最高 37.8°C、R2 电池最高 36.3°C；两轮均未观测到电池 40°C 停线越过。短采样不能证明未采样间隙或长时间运行保持低于阈值。

短测在被测簇上基本跟随请求上限，吞吐前后半比值接近 1；但每项只有约 8–10 个热遥测点，不能由 10 秒温升斜率线性外推到 5/15 分钟。温度受启动温度、负载条件和采样窗口影响。本轮是纯 ACM RAM rescue、无图形/FEX/GPU竞争负载，不能直接预测游戏场景。

## N29 候选排序与筛选边界

低温与吞吐折中，建议把 **BIG 1.2096 GHz** 作为首个持续筛选 draft：短测吞吐 4.358M、最高热区 46.8°C，留下约 1.2°C 的优先目标余量。若其连续曲线保持在 48°C 以内，再将 **BIG 1.2864 GHz** 作为下一档对照（4.638M、47.5°C）。不要从 1.536 GHz 的短测峰值直接跳到长时 profile：虽然 10 秒最高温 47.8°C，斜率已是本次所有频点中较高一档，持续余量未经证明。

LITTLE 侧单独保留 1.6128 GHz 和 1.6896 GHz 两个对照候选（分别 46.8°C/47.5°C）；1.7664 GHz 的短时斜率 +8.3°C/min，低温优先时暂缓。上述 LITTLE/BIG 结果是各自单簇实验，**没有验证任意双簇频率组合**。先完成单簇持续筛选；随后若要用于真实性能档，另做明确的双簇、八线程与图形/FEX 负载组合验收，不能把单簇测试拼成双簇结论。

每个候选按单一实验配置运行；保持同一供电、屏幕、USB 与环境条件，记录启动温度、实际频率、吞吐时间序列、完整热区、电池、cooling state、结束状态和恢复读回。可先做 5 分钟筛选，合格者再做至少 15 分钟持续复验；持续候选需满足吞吐后段稳定、温度全程/后段满足 48°C 目标且无持续上升趋势。任一热区达到 50°C、电池达到 40°C、遥测缺失或恢复所有权改变，立即停止并 HOLD。候选 HOLD 不升级，不通过提高保护阈值继续测试。

`analysis-results.json` 的稳态判据为后半段至少 30 个吞吐样本、CV 不超过 0.10、绝对温度斜率不超过 0.5°C/min；N26 10 秒样本全部达不到数量要求。15 分钟通过只支持报告声明的条件和时段，不代表全天/所有环境稳定。

## 接口合同与合法 draft 字段

[CPU performance interface](CPU_PERFORMANCE_CONTROL_INTERFACE.md) 与 [Polaris profile](../boards/polaris/cpu-performance-interface.json) 当前仍为 `awaiting_sustained_validation`、`enabled=false`、`selected_mode=kernel`、`validated_modes=[]`；默认请求频率为空。接口能力允许 draft 仅表达：

- `little_max_khz`、`big_max_khz`：仅使用本次启动中由 `related_cpus` 识别簇后实际公告的 OPP；当前证据对应 CPU0–3 小核、CPU4–7 大核，但实现移植时不得硬编码 policy 编号。
- `cpu_target_mc`、`battery_target_mc`：目标以 m°C 表示，保持低于现有停止线；对本用户偏好 CPU/SoC 目标最多 48000 m°C、电池目标最多 39000 m°C。实验停止线继续 50000/40000 m°C；draft 不可修改 stopline 或启动阈值。
- `controls_visible`：只控制入口显隐，不改变 guard、限制或活动实验。

频率空值表示未选择，不能解释为最高频。`SaveDraft` 仅保存 RAM 配置；`SelectMode` 在缺少跨启动持续验收证据时必须返回 HOLD，不能写启用状态或将候选设成默认。`RunExperiment` 应沿用期限、全局互斥、温度/电池遥测和拥有权恢复合同；遥测不足、停止或恢复失败保留明确 HOLD。该文档是配置接口合同，不代表产品 daemon、Quick Settings UI、非 root 授权或持久存储已经实现。

## 证据与限制

- R1 原始汇总：`artifacts/N26-CPU-PERFORMANCE-R1-20261006/analysis-results.json`；原报告：[pause report](N26_CPU_PERFORMANCE_PAUSE_REPORT_20261006.md)。
- R2 增量汇总：`artifacts/N26-CPU-PERFORMANCE-R2-20261006/analysis-results.json`；归档 SHA-256 `7d6739638568b0385631030a3e8decbc932b44f2a5d3d820d82219966b1350be`。
- 接口/profile：`docs/CPU_PERFORMANCE_CONTROL_INTERFACE.md`、`boards/polaris/cpu-performance-interface.json`。
- 当前状态：host-only review。本文没有修改设备、频率、热保护、实验代码或接口实现，没有启动测试，也未认证任何性能模式。
