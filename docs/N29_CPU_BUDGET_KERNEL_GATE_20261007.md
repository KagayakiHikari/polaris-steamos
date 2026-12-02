# N29 CPU 预算内核门禁记录

日期：2026-10-07。本文是独立的 quota 门禁补充记录，引用 N29 R1 的 sealed CPU 筛选报告，但不修改该报告、其旧归档或旧 manifest。[R1 报告](N29_CPU_SUSTAINED_PERFORMANCE_REPORT_20261007.md)记录的是 CPU 频率筛选；本次 quota600 预检不是一次 CPU 负载实验。

## 结果

quota600 服务请求 `CPUQuota=600%`、周期 `100ms`，但请求属性不能证明内核实际施加了预算。启动诊断显示系统运行 cgroup v2，控制器列表含 `cpu`，然而内核配置为 `CONFIG_CGROUP_SCHED=y`、`CONFIG_FAIR_GROUP_SCHED=y`、`CONFIG_CFS_BANDWIDTH` 未启用。cgroup 根目录及服务目录都没有可供验证的 `cpu.max`。服务严格的 `ExecStartPre` 读取该文件时收到 `No such file or directory` 并失败；因此没有通过 `600000 100000` readback，也没有进入 cooldown、冷态 gate 或 benchmark worker 阶段。

`start-quota600.log` 中的 `QUOTA_START_RC=0` 只表示启动请求命令返回成功。后续状态采集显示服务 `ActiveState=failed`、`Result=exit-code`。冻结快照中的服务属性仍显示请求值 `CPUQuotaPerSecUSec=6s` 和 `CPUQuotaPeriodUSec=100ms`，同时保留缺失 `cpu.max` 的失败日志；这不构成有效 quota 的证据。归档内未出现 quota 专属 case 目录、`quota600-verification.log` 或该尝试的 `startup-gate.log`。当前归档所载的最终频率值为 little `1766400`、big `2649600` kHz；本次 quota 预检没有改动频率，也没有启动工作线程。

所以本次没有 quota 工作负载、游戏测试或性能模式验收。N29 v1 profile 仍为 `enabled=false`、`selected_mode=kernel`、`validated_modes=[]`。在候选内核启用 CFS bandwidth 后，未来尝试仍须先证明服务实际 `cpu.max` 精确为 `600000 100000`；缺项或不符必须在更改频率或启动 worker 前 HOLD。候选内核构建与后续验证尚未在本文中确认。

## 冻结证据与归档审计

设备导出日志记录 `QUOTA_FREEZE_RC=0`，导出时 phone 与 host SHA-256 相同。主机侧按预期大小和 SHA-256 校验归档，并在新的隔离目录中逐项安全解包：拒绝绝对/点路径、重复名称、文件目录碰撞、链接和特殊文件；所有文件以独占方式创建。共 103 个成员、3,400,470 字节载荷，未发现上述危险成员。审计结果在 `artifacts/N29-CPU-SUSTAINED-R1-20261007/quota-gate-verification.json`。提取目录仅供这份补充记录审阅，不改变原冻结归档。

关键原始证据：

- 内核/cgroup 诊断（本地归档）：cgroup 控制器、挂载、内核配置、systemd 请求属性及诊断返回码。
- 启动请求结果（本地归档）：`QUOTA_START_RC=0`，不代表 quota 预检通过。
- 服务失败状态（本地归档）：服务失败及缺失 `cpu.max` 的 stderr。
- 冻结导出结果（本地归档）：冻结返回码及导出哈希。
- 归档安全审计 JSON（本地归档）：期望归档身份和成员安全检查结果。

单独的新增 SHA-256 manifest 为 `artifacts/N29-CPU-SUSTAINED-R1-20261007/N29_CPU_BUDGET_GATE_SHA256SUMS_20261007.txt`；它不替代或改写 R1 的旧 manifest。
