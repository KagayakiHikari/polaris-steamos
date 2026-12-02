# N29 CPU 持续性能筛选报告

日期：2026-10-07  
状态：筛选报告；尚无性能模式通过资格验收。

本报告的最终状态限定于 N29 R1 的 `final.tar` 快照。其后 root 启动了一个使用 v3 记录字段的独立 825,600 kHz R2 重试；该次运行不包含在本报告所引用的 R1 归档或哈希内。该 R2 运行结果待 root 完成审核后再另行补充；本文不将其描述为设备验证或性能 PASS。

## 结论

本轮按“先完成 CPU 筛选，再测试游戏”的顺序执行。29 项短测只能用于筛选候选，不能证明持续性能。两项 BIG 簇 300 秒负载完成；双簇 900 秒测试在电池温度保护下提前停止；较低频的双簇 825.6 MHz 候选最终在启动冷态检查处 HOLD，实际 CPU 负载没有开始。当前 Steam UI、Proton 和游戏均未验收。

| 测试 | 完成负载与吞吐 | 温度与电池观察 | 结果 |
|---|---|---|---|
| BIG 902,400 kHz，300 秒 | 后半段平均 3.26565 百万 work units/s；后半吞吐 CV 0.00185；共 300 秒，143 个热遥测点 | CPU/SoC 区域峰值 47.8°C；电池峰值 38.3°C；后半温升斜率 +0.244°C/min | 完成筛选；本次满足偏好上限 48°C，但不构成 profile 资格。 |
| BIG 1,056,000 kHz，300 秒，首次尝试 | 未启动负载 | 冷态门检查发现 `cluster0-thermal` 为 45.5°C，高于 45°C 启动上限 | HOLD，case rc 1，restore rc 0；无负载样本。这是启动门 HOLD，不是负载中温控停线。 |
| BIG 1,056,000 kHz，300 秒，重试 | 后半段平均 3.82325 百万 work units/s；后半吞吐 CV 0.00148；共 300 秒，144 个热遥测点 | CPU/SoC 区域峰值 49.1°C；电池峰值 39.3°C；后半温升斜率 +0.156°C/min | 完成筛选，未达到 50°C 硬停线，但超过偏好上限 48°C；不列为偏好候选，也不构成 profile 资格。 |
| 双簇：LITTLE 300,000 + BIG 902,400 kHz，目标 900 秒 | 运行 791.634 秒后中断；产生 6,336 行 benchmark 数据，不能排名 | 完整采样最高热区 49.8°C；最后一条完整样本热区 49.5°C、电池 39.8°C。日志停止原因为电池温度。触发保护时的电池原始读数未保存。 | HOLD，case rc 1，restore rc 0。不能声称已测得 40.0°C 触发值。 |
| 双簇：LITTLE 300,000 + BIG 825,600 kHz，目标 900 秒 | 最终在启动检查处 HOLD；没有开始 CPU 负载 | launcher 的最后一条冷却记录为迭代 104：最高热区 43.6°C、电池 39.0°C；之后 v2 启动门报 `CPU not at baseline`。该次启动门实际读取的最高热区值没有记录。 | HOLD，case rc 1，restore rc 0；未产生 startup-gate.log、telemetry.log 或 throughput.csv。无性能结果。 |

`frequency-temperature-comparison-v2.csv` 里的 29 项短测只是候选筛选。两项完成的 300 秒 BIG 测试满足分析器的后半窗口统计条件；这表示样本质量达到该分析条件，不等同于产品性能模式资格验收。1,056,000 kHz 完成了负载且低于硬停线，但不符合较低温度偏好。中断的双簇测试不能排名；825,600 kHz 案例在负载前被启动门拦截，也不能当作性能测量。

## 启动门、保护线与执行器状态

本轮启动条件为所有可读 CPU/SoC 热区不高于 45°C、电池不高于 39°C；停止条件为任一 CPU/SoC 热区达到 50°C，或电池达到 40°C。启动门低于停止线，两者没有混用或提高。充电方式和充电策略未改。

设备侧运行的 v2 采集流程先做轻量 CPU/SoC 与电池门检查，再把请求的 policy 最大频率降至设备公告的 OPP，随后在新上限下采集完整遥测，最后才启动 benchmark。流程不更改频率下限、governor、boost 或 thermal trip。恢复逻辑会检查频率上限的所有权并写入恢复结果。v2 的手机 hash 与 `sh -n` 检查通过；最初的 7 项 host fixture 结果无效，因为测试脚本的字符串替换未匹配原脚本的单引号路径，实际测试了 `run-case.sh`，不是 `run-case-v2.sh`。修正 fixture 的 SCRIPT 指向后，实验结束后对 v2 重跑 7 项 host-only 测试，结果全部通过。它们是事后 host 验证，不是测试前的 v2 host 验证。手机本轮各已记录案例的实际恢复结果另由设备归档记录，其中本次 825,600 kHz HOLD 的 `restore.rc=0`。修正过程见 ARTIFACT_REVIEW.md（本地归档）。

规范 v3 host-only 候选另增 `guard-observations.log` 与独立启动门原始读数，保存 guard 前的电池、最高热区与热区数量；空值或非数字读数拒绝继续。最新 host-only 源 SHA-256 为 `4bbd543c45a0aa23c1926b8f5f36035817b5d448dc28e948d416df71c5954985`，规范 v3 源的 7 项 host-only tests 通过。N29 R1 final.tar 中的 825,600 kHz 案例实际使用 v2；后续 root 启动的独立 R2 才使用 v3。该 R2 结果不属于本报告 R1 证据，须待审核后另行补充。v3 host 测试不能补回 v2 启动门遗漏的原始热区读数，也不能代表 R2 设备负载通过。

本次 final.tar 保留了 v2 运行与复位前状态。825,600 kHz 案例的记录只有 `caps.before`、`case.rc` 和 `restore.rc`：返回码分别为 1、0，未生成启动门成功记录或负载数据。冷却日志第 104 条记录温度条件达到 launcher 的轻量门后，v2 后续启动门又报 CPU 未达冷态；失败门实际读取的最高温度没有保存，不能将 43.6°C 当成失败门触发值。

复核的最终设备快照显示 policy0/policy4 上限已恢复至 1,766,400/2,649,600 kHz；屏幕 `fb_blank=0`；render 权限记录为 GID 600、UID 0、主组 GID 0；最终电池温度读数为 38.8°C。归档中的进程快照没有 CPU worker、Gamescope、FEX、FEXServer 或 seatd 进程匹配项。恢复码为 0，未发现 benchmark worker 留存。

归档保存的 reset-failed 之前 unit 状态包含 4 个失败项：`n29-big1056.service`、`n29-dual900.service`、`n29-dual900-r2.service` 和 `n29-dual825.service`。随后 root 执行了 `systemctl reset-failed`，并报告最终 `NFailedUnits=0`。复位前失败状态保留在归档的 `final-units-before-reset` 中，不能把清除 systemd 失败标记写成测试通过。

## Profile 与游戏测试边界

检查时的 profile 状态仍是 `enabled: false`、`selected_mode: kernel`、`validated_modes: []`，见 [cpu-performance-interface.json](../boards/polaris/cpu-performance-interface.json)。没有启用或选择性能模式，也没有更改 `CURRENT_BASELINE`。

Proton 的第三方备选为 GE-Proton 11-7 x86_64。该包只在主机上下载并校验了发布哈希；尚未安装、解包到设备或运行。Proton 11+ 需要 Steam Runtime 4（SRT4），当前没有 Steam Client 已取得并启动匹配 SRT4 的证据。因此 GE-Proton 仅是待选备份路线，仍依赖 Steam UI 与 SRT4 验证。没有运行 Steam UI、Proton 或游戏。更多边界见 [Proton 路线审查](N29_PROTON_BINARY_ROUTE_20261007.md) 和 GE 包审计（本地归档）。

## 下一步与证据边界

CPU 负载实验因为启动冷态检查而守住了边界，没有获得 825,600 kHz 的双簇性能数据。下一次应先在稳定、可复现的散热条件下自然冷却，再从最低候选档重测；不要通过绕过启动门或调整停止线来补测。root 已询问使用时是桌面放置、手持还是装保护壳，目前尚未收到回答；该环境条件未知，报告不作假设。

这些数字来自单台手机、单次启动与现有测试环境。环境温度和机身温度未校准；thermal-zone 读数是系统遥测，不是实验室温度计。USB 输入未用功率计测量，所以不能据此推算输入功率、充电状态或能耗；测试没有改动充电方案。CPU benchmark 给出的是 work units，不是游戏 FPS 或响应性，也没有模拟 GPU、Gamescope、FEX、Steam 后台负载、Proton、游戏 I/O、扬声器或手柄输入。环境、初始电池状态、显示负载和系统竞争都可能改变持续表现，不能把结果外推到其他设备或环境。

## 可追溯证据

- N29 筛选归档 `screen.tar`：SHA-256 `bcb158d3eb875338034faa810505ab4eb5a771f5b606ccf705bb5fa39ea902cb`；分析见 screen-analysis.json（本地归档）。
- 双簇 902,400 kHz 首轮归档 `dual-first.tar`：SHA-256 `85f03e1daef4777a00d67978b6e9a492c25fcb02b8561d797599e51719f91eb5`；分析见 dual-first-run-review.json（本地归档）。
- 候选对照表 frequency-temperature-comparison-v2.csv（本地归档）：SHA-256 `0d5cd073822b6fbc6c7607cff674f1251b1618e325265b1766ed63eed41051cf`。其 dual 900 秒条目标注为未排名 HOLD。
- final 归档 `final.tar`：2,426,880 字节，SHA-256 `580173a13fa86b7a5a1c928ff2b61ccb4ef0c2079ac67ab9b29bae53c629925c`。预解包检查审计和成员清单见 final-verification.json（本地归档）；最终复核汇总见 final-analysis.json（本地归档）。
- v3 host-only runner 源文件为 run-case-v3-host-only.sh（本地归档）；最终 hash `4bbd543c45a0aa23c1926b8f5f36035817b5d448dc28e948d416df71c5954985`。这只代表主机侧审查源，不代表归档内设备使用的 v2，也不代表手机验证。
- profile 文件在起草时的 SHA-256 为 `e13bce8544b8ab1ee9a2a27b63fdc414058800c7f1497d97ec96aafd2314d4d6`。

当前轮次的最终记录为启动门 HOLD、无负载。性能模式仍未启用，游戏尚未测试。本报告不更新 `CURRENT_BASELINE`。
