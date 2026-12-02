# CPU 持续性能控制接口（v1 预留）

接口目标是供 CLI、Quick Settings 与 Overlay 共用同一控制服务，设备合法频率和验收记录由 board profile 提供。当前没有通过验收的 performance 配置，默认 `kernel`，`enabled=false`；不能将这个接口的存在描述为性能模式已完成。

参考设备 profile：`boards/polaris/cpu-performance-interface.json`。实验脚本：`tools/runtime/cpu_performance/run-case.sh`。温控入口显示/隐藏沿用已有 `thermalctl.sh` 的概念，但 CPU 模式与温控阈值不能混为同一操作。

## 方法合同

| 方法 | 参数与返回 | 行为 |
|---|---|---|
| `GetCapabilities()` | schema、board、cluster→CPU集合、当前启动的 OPP、可用模式、保护上限 | 只读；按 related_cpus 匹配策略，不依赖固定 policy 编号移植 |
| `GetStatus()` | requested/effective、实际频率、温度、cooling state、guard 原因、配置版本 | 只读；显示 thermal clamp，不把请求频率当实际频率 |
| `ValidateDraft(draft)` | 字段错误、合法频率、证据状态、是否允许应用 | 不产生设备写入 |
| `SaveDraft(draft, expected_revision)` | 配置版本 | 仅存 RAM 配置；拒绝并发覆盖、未知字段、未公告频点 |
| `SelectMode(name, expected_revision)` | applied/HOLD、原因、旧配置与恢复状态 | 正式模式必须存在跨启动持续验收证据；当前仅 kernel 可选 |
| `RunExperiment(draft, seconds)` | case ID、采样、退出与恢复状态 | 独立有期限任务、全局互斥、安全监测；不自动转为默认模式 |
| `RestoreKernelDefaults()` | 每簇请求恢复/实际读回 | 所有权检查；不覆盖其他管理器的修改 |
| `SetControlsVisible(bool)` | 当前可见性 | 只影响入口，绝不影响热保护或正在运行的 guard |
| `ExportEvidence(case_id)` | boot ID、配置、样本、结果与 hash | 白名单导出，不包含键盘输入或认证内容 |

参数单位固定：频率 kHz、温度 m°C、电池容量百分比、时间秒。电池 sysfs 的 deci°C 在适配层换成 m°C。配置 draft 包含 `little_max_khz`、`big_max_khz`、`cpu_target_mc`、`battery_target_mc`、`controls_visible`；频率为空代表尚未选择，不能自动解释成最高频。

## 调参范围与安全

频率只能选当前设备实际公告的 OPP，并受原有最大值和内核 cooling 限制。不允许此接口写 boost、最小频率、critical trip、thermal emulation、充电寄存器。目标温度必须低于停止线，不能通过隐藏入口取消限制。当前用户要求低温，实验 CPU/SoC 50°C、电池 40°C 即停止；调参只能降低这些实验停止线，不能从普通 UI 提高。

`performance` 是在温度约束下吞吐最高的已验收配置，不能等同于 governor=performance 或最高频。尚未验收的 draft 保持实验状态；15 分钟通过只是有限时段验收，不能声称全天稳定。最终 profile 要附 boot ID、室温/连接/屏幕/负载条件、重复测量和证据路径。

运行时配置在 `/run/steamos-cpu/`；本阶段不写手机内部存储。将来发行版持久配置、非 root UI 授权、系统启动顺序、suspend 后恢复与 GPU 联动需要另行实现和验收。接口服务必须独立于串口会话，失去调试连接不能导致失控负载。

## 错误合同

返回 `UNSUPPORTED_OPP`、`UNVALIDATED_MODE`、`THERMAL_HOLD`、`BATTERY_HOLD`、`TELEMETRY_UNAVAILABLE`、`BUSY`、`REVISION_CONFLICT`、`RESTORE_OWNERSHIP_CHANGED` 时保留原因和证据。发生温度或遥测错误时停止负载并恢复本服务持有的设置；恢复失败保持明确 HOLD，不伪报 kernel 模式恢复成功。
