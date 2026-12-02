# 可维护架构与其他设备移植指南

日期：2026-10-04。本文定义维护规则和逐步迁移方式，不宣称当前历史脚本已成为通用平台。首个参考设备为 polaris；其他设备尚未验证。

## 分层与所有权

| 层 | 可复用内容 | 必须单独验证的内容 |
|---|---|---|
| 主机与实验编排 | 哈希校验、串口有界采集、安全归档、结果判定 | Windows/WSL 路径、USB 设备身份、端口、网络拓扑 |
| 启动适配 | RAM boot 审查、initramfs 依赖闭包、救援/交接协议 | boot image 格式、ABL 限制、地址布局、DTB、分区历史 |
| SoC 支持 | SDM845 的时钟/供电/GPU/remoteproc 依赖经验 | 不同 SoC 的驱动、固件 ABI、内存保留区、IOMMU |
| 板级支持 | `boards/<codename>/` 硬件声明、来源和验收记录 | 面板、触控、GPIO、音频 codec/amp、校准及方向 |
| 系统与图形 | systemd 最小目标、Mesa 验收、会话正常退出流程 | GPU/显示能力、格式/modifier、同步、seat/input 路径 |
| 游戏用户态 | 将来的转译/Steam/Proton 分层验证流程 | ISA 支持、运行库、游戏兼容性与性能 |

补丁应标明上游来源、适用层、故障触发条件、对应负/正证据、已知副作用和撤销方式。不要把 Polaris 面板 prepare 顺序、触屏方向、扬声器 routing 或固件路径直接套到另一块 SDM845 板。

## 配置和运行记录分离

`boards/polaris/profile.json` 是可审查的参考声明，尚未接入旧脚本。它不保存管理员权限、主机用户名、COM16、WSL IP、boot ID、蓝牙地址、bond 或密码。主机路径和端口应由每次运行的外部参数给出；boot ID、实际节点、运行期固件与模块哈希必须写到该次实验记录。

设备配置里的期望值不能代替运行期发现：remoteproc 编号、input event 编号、DRM card 编号均可能变化。按 identity/OF compatible/firmware/driver backlink 识别后，验证数量唯一且符合配置。原实验确需固定 boot ID 的防混跑门禁保留在该实验，不升级为板级常量。

## 验收契约

每层需要前置条件、唯一变量、正证据、失败出口、测量时限、收尾和未覆盖范围。退出码 0 只是流程结果；驱动目录存在、模块 insmod=0、服务“已启动”均不等于功能成功。

- Kernel：实际启动日志、匹配 kernel/DTB/config/image 身份，救援和可重复启动。
- 图形：实际硬件 renderer、提交/等待/输出校验、实体屏幕人工确认；枚举 DRM node 不够。
- 输入：目标设备身份、udev 分类生命周期、应用正输入计数与可见反馈；禁止记录密码或按键序列。
- 正常 teardown：实际 client/compositor/launcher RC、DRM/session、fbcon/KD/VT 状态及屏幕确认；不泛化到 SIGKILL、初始化失败和休眠恢复。
- 音频：ADSP running → 通道 → 保护域/服务 → Q6/DAI → machine card → codec/amp routing → 物理声音。上一级 PASS 不表示下一级 PASS。
- 电源：电池/温控读数、RTC 唤醒、suspend/resume 各自验收。NFS/USB 实验链可能影响休眠，必须记录测量条件。
- 游戏：转译器测试程序 → Steam UI → Proton → 实际游戏分别验收；SDL 不等于 Steam Input。

PASS、SCOPED PASS、CROSS-BOOT SCOPED PASS、FAIL、NOT VERIFIED 必须附验收范围。进度百分比不是性能指标，不能替代阶段证据。

## Qualcomm 音频依赖示例

本项目已证明 QRTR core 必须先于当前 PAS 启动流程。下一层另有 QRTR-SMD/IPCRTR；两者不能混为一个“QRTR 已完成”。当前冻结 `apr.c` 对带 `qcom,protection-domain` 的服务等待 PDR UP 回调，再创建 APR child。

```text
主内核/只读 root/救援链
  ├─ QRTR core（AF_QIPCRTR）→ PAS/ADSP running
  └─ GLINK/RPMSG → IPCRTR → QRTR-SMD
                            ↓
                保护域映射与 PDR 通知（待验证）
                            ↓
                  APR child → Q6 → DAI
                            ↓
               machine card → codec/amp → speaker
```

这是一组先决条件，不能简单认为后加载的模块自动证明整条链。N13 观察到 IPCRTR 绑定、APR 仍为空，PD mapper 配置关闭且 auxiliary device 无对应驱动；下一实验应只验证 mapper。冻结源码包括内核 mapper 的 SDM845 表，映射服务角色可参考 [Linux Kconfig](https://github.com/torvalds/linux/blob/master/drivers/soc/qcom/Kconfig) 和 [上游实现](https://code.googlesource.com/linux/torvalds/linux/+/75f2c0b3690702c90863c2e138cb5520670845ea/drivers/soc/qcom/qcom_pd_mapper.c)，实际 ABI 以本地冻结源码为准。当前未证明 mapper 是唯一根因。

## 可复现构建和包审查

记录 source commit/dirty diff、配置与 vmlinux、编译器、实际 source/output/extmod 目录、Module.symvers 来源、命令、产物和 SHA256。源码相同、vermagic 相同不代表 ABI 已自动证明；还要核对所有未定义符号的真实 provider。禁用 MODVERSIONS 或签名时应如实说明，不能把 provider 审查写成签名验证。

复制 prepared output 之前检查其 Makefile 是否导出绝对 `KBUILD_OUTPUT` 或包含旧 source 路径。N13 的首次 host build 实际输出落在复制目录且更新了旧 UHID output Makefile，随后错误的 modinfo 路径导致 host command RC=1；这不是编译失败。保留该记录。后续必须显式隔离 source/output/extmod 输出、记录最终路径并比较构建前后冻结文件；不要静默修正旧记录。

固件单独管理来源、提取方式、设备/版本适配、SHA256、许可证/分发许可。profile 只引用路径与证据，不默认允许把手机提取固件公开分发。其他设备不能直接复用本机 ADSP/ZAP/蓝牙固件。

## 文档与证据生命周期

1. `CURRENT_BASELINE.md` 是当前验收入口；`PROJECT_EVIDENCE_INDEX.md` 是证据入口，不再建立第三份竞争的状态表。
2. 阶段报告记录当时事实；旧的 pending/下一步保留，通过带日期的勘误和 supersedes 链解释。
3. `artifacts/<experiment>/` 保存审查、命令、日志、运行元数据、manifest。冻结后不覆写、不为消除 mismatch 重算旧 manifest。
4. 主线文档更新保留前后快照与差异；当前尚无 Git/CI。未来纳入 Git 时优先跟踪源码、工具、板级配置、文档和小 manifest；大包、敏感数据和可再生成文件用受控外部存储。
5. 归档显式白名单、校验 host/phone SHA；拒绝绝对路径、越界 `..`、危险链接，敏感输入与 bond 不进入公开审查。

## 新设备最小路线

先建立该设备安全边界与可靠救援手段，再创建新 profile，验证 RAM boot 和串口，逐层建立网络/root/systemd、DRM、GPU、compositor、输入、音频、电源、转译/游戏验收。保留第一失败节点，复用诊断方法而不是复用未经验证的硬件数值。能够独立复现后，再考虑持久安装；持久化仍需用户确认。

维护迁移按独立变更执行：先声明 profile/规范，再把新实验的参数与设备发现提取到工具，最后逐条迁移旧入口并做等价验证。当前稳定基线不因文档整理而重构。

## 2026-10-06 补充：阶段8–12运行库与产品合同

转译运行库准备要使用与真机相同的guest库环境和路径；在WSL原生执行setup不能直接使用WSL宿主库生成pins。维护候选应有独立HOME、来源版本与校验、真实setup返回码、pin目标有效性、guest身份和host/phone路径对照；预处理成功只算构建准备，不算Steam UI PASS。

通用Gaming Mode只应调用受限的会话、遥测和策略服务。隐藏设置入口不改变热保护；旁路功能未验收时必须显示为不可用或隐藏执行入口，不能暴露任意PMIC寄存器写入。设备board profile保存硬件能力，主机IP、COM、boot ID以及游戏用户数据留在当次run/用户目录中。

持久化方案至少须有：安装前只读盘点、具体目标范围、可验证备份、可用救援、安装镜像manifest、模拟或外部介质安装验证、升级回滚与失败恢复。只有这些成为可审查产物后才能请求写入确认。本轮仅设计，未对手机执行安装、分区、flash或format。Steam/Proton更新属于用户运行时；不能把用户游戏数据和板级固件混入BSP镜像公开发布。
