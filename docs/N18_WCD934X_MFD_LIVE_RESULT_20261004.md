# N18 — WCD934x MFD 真机阶段结果与交接

日期：2026-10-04，Asia/Shanghai。设备：Mi MIX 2S / Polaris / SDM845。原始手机时钟不准确，实验身份以 boot ID 与 uptime 为准。

## 正式结论

**SINGLE-BOOT SCOPED PASS：WCD934x MFD 初始化及 60 秒保持。** 真实 SLIMbus 芯片寄存器读取返回 `major=0x108, minor=0x1`，三个 MFD 子设备创建成功且保持未绑定。该结果超出静态 DT 枚举/驱动 backlink，但仍不是 ASoC codec、音频 backend、PCM 数据流或扬声器 PASS。

NGD 控制器同时完成第二个独立 boot 的范围内复现：先前 N17 boot `00000000-0000-4000-8000-000000000001` 与本轮 `00000000-0000-4000-8000-00000000000b`，同一镜像/模块、master capability 与 controller 注册正证据、各自约 60 秒保持。WCD MFD 只在本轮加载，尚未跨 boot 复验。

本报告取代 [N18 离线准备](N18_WCD934X_HOST_READINESS_20261004.md) 对“DEVICE NOT RUN”的当前状态表述；旧报告作为其时点记录保留。用户恢复 Fastboot 后才恢复设备实验，先前 host-only 暂停交接也保留，不继续作为当前授权限制。

## 镜像、模块与执行顺序

没有 kernel、DT、ramdisk 变更；复用 N15 镜像 `artifacts/N15-Q6-PCM-CARD-R1-20261004/boot/boot-n15-q6-mm1-pcm-r1.img`，14,508,032 字节，SHA-256 `c50ee145ae0630770dd549729b6ad5950a7cb57ae0d9dc26a8a86556cfe55b2a`，DTB SHA `0318b3c5b5b8f25e8831d8e729817ba5439aa49057c63f298e1ca874aa5c6e0e`。

实际执行：

```text
Fastboot RAM boot → D001 rescue → D004 → RO NFS
→ switch_root → Arch → N5C systemd
→ QRTR core → ADSP → 精确 firmware-path cleanup
→ QRTR-SMD → PD mapper → NGD → 60.33 秒保持
→ 只读 cached-state observer
→ regmap-slimbus → WCD934x MFD → 60.43 秒保持
```

本轮没有加载 Q6/machine-card 模块；N15 声卡注册结果不能推断为本轮已存在。也没有加载 WCD ASoC codec、GPIO 或 SoundWire 功能驱动，没有打开音频 PCM。

| 产物 | SHA-256 |
|---|---|
| `regmap-slimbus.ko` | `8192a1e1f06a4b51696fc516fcc6ea0f3603994c5eaaa29afb4e96e90f9a8f6a` |
| `wcd934x.ko` | `2720cfd91392b6ad1ada316e84e8c7aeec1b5309252c92e9b3209a91c159b2fb` |
| 两模块归档 | `8f41ac7ccd56071d291a4ba206a4969383a62b6e0cf573194d7a67971f5f8730` |
| 只读 observer 模块 | `6658671151d72e3229252c907d337c1e829bdcc8c215b5f161f066e2ea17a598` |
| observer 单模块归档 | `ac8eb262c189268d217d28dab2421d39ad53d26c5ef1a3231c48443134c8fea8` |
| 本轮手机证据归档 | `1d495d68161abdfdbb2fad745199121a04d43c8c6cbe56015becab4ea720fc78` |

执行和原始日志：N18 live artifact（本地归档）。两模块的静态实际导出闭包、版本、ELF 与严格包校验沿用 N18 host 检查，并在传输/解包后再次核实 SHA。observer 由新隔离构建生成，主代理另查五个实际 vmlinux 导出，见 ROOT_OBSERVER_REVIEW.json。

## 先测量，再决定 WCD probe 门槛

冻结内核 `CONFIG_DYNAMIC_DEBUG` 未启用，SLIM core 没有 logical-address sysfs 属性，静态 client 对象不能证明物理响应。因此使用小型只读 observer：查找两个精确设备名、读取公开结构的 cached status/laddr 字段、打印并释放引用；没有调用 SLIM 查询、分配地址、操作 rail/reset 或修改设备状态。字段使用 READ_ONCE，但不是原子总线健康快照。

实际结果两个对象均为 `status=0 / laddr_valid=0`，即 DOWN/无缓存地址。源码追踪说明：NGD 初始 DOWN，经正常 runtime resume 进入 AWAKE；master-capability handler 仅在仍为 DOWN 时调用 notify_slaves。因此正常首次启动并未查询客户端地址。该结果不是一次失败的物理查询。

标准 WCD 驱动 `.probe()` 先准备供应电源和 SYS_RST_N，再由 SLIM core 查询地址。先前离线审查建议的“probe 前必须取得正地址”在本轮正常流程不可达，除非额外主动查询。主代理保留原审查，另写 ROOT_MFD_RUNTIME_DISPOSITION.md（本地归档），记录修订理由与一次标准驱动 bring-up 的执行决定。

板级审查找到 frozen Polaris 与固定 MiCode 下游描述一致的 PM8998 S4/五项 1.8V 供应、LN_BB_CLK2 和 TLMM64 线索；没有明确电压矛盾。Vendor reset 元数据与标准 API 不同，未测量实际电气波形。没有人工改变电压、reset polarity、时钟，也没有操作 GPIO31/32 Ultrasound Power 或复制通用 WSA 路由。

另有条件性源码隐患：若地址先被其它路径缓存为 UP，晚绑定 WCD 时 core 的 same-status early-return 可能跳过初始化回调。本轮 observer 为 DOWN/invalid，且后续真实 chip ID/children 均成立，该条件不是本轮已发生的 blocker。没有修复该源码条件，也不声称 restart/late binding 一概正常。

## 原始结果与保持

两次首次模块插入均 RC0、无 in-flight。WCD driver 为 `wcd934x-slim`，绑定 `217:250:1:0`。完整新增 dmesg 四行：

```text
[655.667734] qcom,slim-ngd-ctrl 171c0000.slim-ngd: SLIM SAT: Rcvd master capability
[655.720606] wcd934x-slim 217:250:1:0: WCD934x chip id major 0x108, minor 0x1
[655.729915] platform wcd934x-gpio.1.auto: DMA mask not set
[655.733987] platform wcd934x-soundwire.2.auto: DMA mask not set
```

三个真实子设备位于 codec 父路径下：`wcd934x-codec.0.auto`、`wcd934x-gpio.1.auto`、`wcd934x-soundwire.2.auto`，每类恰好一个，driver backlink 均不存在。两条 DMA-mask 警告保留，不能用 MFD 通过推断子功能 DMA 正常；后续 SoundWire/功能驱动阶段需重新评估。

保持 13 样本，uptime 707.73–768.16，即 **60.43 秒**：ADSP running、NGD/WCD 绑定与三个 unbound 子设备持续、taint 4608 不变；firmware-path 精确空值恢复，failed units 为空，所测 sda–sdf 非时间类读/写/discard 增量为零。NGD 前置保持为 397.26–457.59，60.33 秒。

没有相关新增 timeout/Oops、regmap/IRQ/child-add failure。部分驱动内部 regmap 写返回值未检查，core 回调错误传播也有限；本结论不涵盖全部内部写操作逐项确认、实际中断触发、完整硬件功能、长时间稳定性、crash recovery 或 suspend。

## 保留的执行辅助错误

- 最初主机镜像文件名填写错误，哈希读取阶段停止，没有发送镜像；改用已有真实路径后才 boot。
- 主机将 PowerShell helper 的陈旧 LASTEXITCODE 当成 NFS 门槛，产生假停止。真实 NFS step 04–06 均 PASS；未重做 mount，直接按实际 marker/RC 继续 switch_root。
- 首个保持脚本沿用旧固定 boot ID，在采样前 RC1。未改写旧脚本/日志；继任 `health-hold-r2.sh` 改为显式 boot-ID 参数并使用独立 RAM 日志目录。旧失败不是 ADSP/NGD 故障。
- 在保持尚未结束时读取到 11/12 样本，主机门槛阻止后续动作；等待完成后才验收，未把中间快照写为 PASS。

这些记录提示：通用可维护入口应接收 expected boot ID、阶段目录和 artifact identity，不能把实验 boot ID 固定在脚本中。COPY_REVIEW 记录原字节复制，后继脚本及修订理由独立保留。此次没有伪造旧清单或覆盖历史失败。

## 证据与下一阶段

51 个普通白名单日志文件在暂停/收尾前成功取回，手机/主机 SHA 一致；主代理验证 member 完整性、无路径逃逸/链接、boot ID、真实 RC、两保持窗口、精确 firmware 字节、错误差分和未加载功能驱动。结果：LIVE_RESULT_VALIDATION.json（本地归档），提取目录 `phone-evidence/`，create-only validator 不支持覆盖重跑。

下一阶段先离线审查 WCD934x ASoC codec / SoundWire / board machine backend 依赖及真实路由，再单独增加功能层。MFD running/children 存在不等于 speaker PASS。扬声器、电源/suspend、FEX/Steam/Proton仍未完成。不得同 boot 卸载/重试 remoteproc、NGD 或 WCD；当前模块保持加载至 reboot，最后已观察状态为本轮 RAM Linux，依赖 USB/NFS。

移植保留测量层次：静态对象 → controller → 地址/芯片读 → MFD → 功能 codec → machine backend → 实际输出。各板重新核实 reset/电源/时钟/功放路由，不以 Polaris 参数代替通用配置。
