# N25：1–6 项完整验收清单

2026-10-05，进行中。用户要求全部完成；本表以可追溯代码、真机记录和限定条件验收，不用百分比替代。

| 项目 | 当前证据 | 完整完成仍需的证据 |
|---|---|---|
| 1. N25 证据与收尾 | Steam updater/代理清理及历次充电观测归档；本轮 R3 与 CPU 负载完整包/哈希核对 | 后续实验继续归档；最终终态和所有开放项汇总 |
| 2. 充电基础 | 独立 USB ADC、电池遥测；FG 负电流状态修正；USB 在线/SDP；固定充电配置读取 | 电池/充电限值解释、温度与硬件故障保护合同、安全允许充电及失败出口 |
| 3. 独立停充、保留输入 | R3 一次转换 c3→03，CMD00/FV79/FCC28/PRE06 不变；Not charging/USB online | 主动充电→停充响应；安全释放/原控制恢复；独立启动复验 |
| 4. 实用旁路 | 电脑 USB 空闲电池平均 −1.3664 mA；CPU 负载平均 −153.3685 mA | 当前电脑供电负载验收 FAIL；需要明确电源/负载/时长/容差下的测试，功率不足必须报告，不强行提高输入限流 |
| 5. 模式、电量窗口、可见性 | 通用 normal/window/hold 主机原型；可配窗口及 CLI 配置输出显示/隐藏；36 项主机测试通过（含固定 ≥99%、退出与插拔电源生命周期） | 安全驱动支持后真机部署、有效控制、重启与异常处理；实际用户入口，而非只把 metadata 当作界面 |
| 6. 电源/温控/完整会话休眠 | N20 RAM-root RTC/s2idle、N21 温控、N24 图形分别验证；完整会话候选验收矩阵 | 同一 Arch 本地 RAM root 下图形、蓝牙输入、温控与充电策略同时跨 RTC 唤醒恢复，物理显示/输入确认及跨启动复验 |

## 维护和移植边界

通用策略只使用标准 power_supply 接口，不写原始寄存器。板级配置保留供应节点、单位、能力与安全门槛；未知或未验证的设备不开放自动充电。PMI8998 控制来源、寄存器含义和电池保护属于板级/内核适配，不能由通用策略假设。

显示/隐藏可选控制不能关闭保护。遥测错误、超温/低温时不会通过清理路径恢复 AUTO；但用户态处理不是硬件保护替代。Polaris profile 继续 enabled=false、capabilities_verified=false。

## 历史 R3 终态（保留证据，非当前设备状态）

boot `00000000-0000-4000-8000-000000000011`，纯 RAM 救援。软件充电来源、命令关闭，USB 输入保留。原厂硬件控制恢复和安全启充未试；不假设重启复原。单 CPU 测试已正常终止，温度 38.3°C，UFS 六设备全部字段未变。

## 证据入口

- [执行记录](N25_POWER_AUDIO_EXECUTION_20261005.md)
- [安全设计](N25_CHARGING_SAFETY_DESIGN_20261005.md)
- [恢复控制来源审查](N25_CHARGER_RESTORE_SAFETY_AUDIT_20261005.md)
- [通用策略主机修正](N25_CHARGE_POLICY_HOST_R2_20261005.md)
- [完整会话休眠计划](N25_POWER_RESUME_PLAN_20261005.md)
- R3 `LIVE_VALIDATION.json` 与 `LOAD_VALIDATION.json`：`artifacts/N25-CHARGER-INHIBIT-R3-20261005/`

未完成项不会以源码编译、模拟测试、历史不同 boot 的独立成功或未知计量精度来替代实机验收。

N25 R4新boot0635fb4d...只读保护配置scoped PASS，实际CFG2回到c3（不是所有重启恢复保证）；JEITA_EN1f，WD_CFG00。FG阈值读回0/10/45/60°C。没有启充或安全充电验收。终态详见N25_POWER_AUDIO_EXECUTION_20261005.md与R4 LIVE_VALIDATION.json。

N25 BATTID一次ADC观测scoped PASS：按driver整数公式70kΩ，OEM识别容差匹配ATL68k范围（并非电池型号/健康证明）。boot5b27c4fc...、证据685dbeff...78200bf66，未启充。当前1–6仍未全完成，详见执行记录。

最新用户固定策略：真实SOC >=99%停充，表显100%，<=97%恢复（98%保持），真实SOC不改，normal模式不得绕过Polaris上限；仍host开发、capability未开放。R5过压软件解码正常路径scoped PASS，安全启充/自动策略/完整休眠仍未验收。详见执行记录。

R6 update: JEITA four-register observation SCOPED PASS; compensations300mV/50mA decoded from pinned source, OEM initialization discrepancy under review. Safe-enable/restore/automatic99% policy and whole-session resume remain unaccepted; items1–6 not fully complete.

## 最新终态
R6 boot1773de69-09b6-4748-a97e-5d85a58f8cd9；RAM rescue，HW控制c3/CMD00保留，无候选控制写入。JEITA只读scoped PASS；自动策略disabled。最新报告N25_CHARGER_JEITA_R6_RESULT_20261005.md。策略host R5共36测试PASS，不等于设备自动策略验收。

## Latest scope steering
User: reserve bypass interface/use original scheme. Bypass load and automatic99 activation deferred; preserve existing HW ownership without claiming restored OEM safety contract. Default profile disabled/nonfixed, experimental fixed99 separate.37 host testsPASS. See N25_CHARGE_INTERFACE_RESERVED_20261005.md.
