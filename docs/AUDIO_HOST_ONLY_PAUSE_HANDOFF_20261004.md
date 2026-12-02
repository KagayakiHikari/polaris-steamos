# 音频推进与手机实验暂停交接

日期：2026-10-04，Asia/Shanghai。

## 当前授权与设备状态

用户先要求暂停，随后要求在其使用手机期间继续不需要 Mi MIX 2S 的测试。本轮后续范围为主机端构建、静态检查、已取回日志验证和文档整理。没有因为 host-only 恢复而自动恢复设备实验。

最后已观察到的设备是 N17 RAM Linux boot `00000000-0000-4000-8000-000000000001`，ADSP 与 SLIMbus NGD 控制器正常。它是时点记录，暂停后未再查询设备，不能认定手机现在仍在该系统。没有自动恢复 Android、刷写 boot 或卸载模块；不要根据用户要用手机推断内部 boot 已恢复。

## 已完成和没有完成

| 层 | 本轮状态 |
|---|---|
| N12 ADSP | 既有跨 boot scoped PASS |
| N13 QRTR-SMD | 既有单 boot scoped PASS |
| N14 mapper/APR/Q6/DAI | 既有单 boot scoped PASS |
| N15 machine card/MM1 frontend | 既有单 boot注册 PASS，未打开 PCM |
| N16 板级音频拓扑 | 下游来源/源码审查，未验收硬件 |
| N17 SLIMbus NGD | 新单 boot scoped PASS，60.34 秒保持；日志包主机复核通过 |
| N18 regmap-slimbus/WCD934x MFD | 主机构建和静态依赖/包检查 PASS；DEVICE NOT RUN |
| 物理 codec / backend / 扬声器 | 尚未验收 |
| 电源、suspend、FEX、Steam、Proton | 尚未在本阶段推进 |

主报告：[N17 结果](N17_SLIMBUS_NGD_RESULT_20261004.md)、[N18 主机准备](N18_WCD934X_HOST_READINESS_20261004.md)。历史细节通过 [证据索引](PROJECT_EVIDENCE_INDEX.md)、[历史文档补充](DOCUMENT_REVIEW_ADDENDUM_20261004.md) 和 [移植维护规范](PORTING_ARCHITECTURE.md) 查阅。历史审查是 425 个 markdown 的清单与关键段落/边界审查，不是逐字审查全部日志，也没有重新验收所有早期 artifact。

## 恢复时的工程顺序

1. 先由用户明确恢复手机实验，再重新观察设备身份/状态；不要直接执行旧序列。
2. 审查同一冻结镜像与新 N18 包，并恢复最小已验证 N5C/ADSP/transport/NGD 前置。新 boot 尚未运行 Q6/machine card，不能沿用 N15 的“当前声卡已在”假设。
3. 按 N18 源码审查补齐物理 codec/资源门槛，然后单独验证 MFD。芯片身份、真实子设备和错误日志先于 ALSA/backend。
4. MFD 真机证据通过后，才设计 ASoC codec/backend/路由及扬声器测试；继续一次一个变量。
5. 保留当前输入/图形正常路径基线，不为音频顺手更改 Gamescope、Bluetooth 或其它子系统。

暂停期间不执行 Fastboot、serial、设备网络探测，不重启 NFS/WSL 网络服务，也不恢复/刷写 boot。没有安排自动恢复或定时设备动作。Codex 远程压缩故障仍作为工具链历史事件，不能混入设备根因。
