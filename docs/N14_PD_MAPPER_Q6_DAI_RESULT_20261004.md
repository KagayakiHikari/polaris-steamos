# N14：PD mapper / APR / Q6 / DAI 注册结果

2026-10-04（Asia/Shanghai）。本轮由主代理设计、构建、执行并验收；GPT-6 Luna 做离线源码审查和下一 DT 候选构建，未并发控制手机。报告直接进入主项目 docs，不需要等待原对话并入。

## 实际完成

在 N12 R3 的同一健康 RAM boot `00000000-0000-4000-8000-000000000008` 内分两步推进：先单独加载 PD mapper；确认服务出现后，再首次加载已审 Q6/ASoC 依赖闭包。没有重试 PAS、卸载模块或更换固件。

| 层 | 正证据 | 验收 |
|---|---|---|
| PD mapper | insmod=0，真实 auxiliary backlink 指向 `qcom_pd_mapper.qcom-pdm-mapper` | 单 boot SCOPED PASS |
| PDR → APR 服务发布 | 四个唯一 OF compatible/reg 服务出现，实际名称 `aprsvc:service:4:{3,4,7,8}` | 单 boot SCOPED PASS；不是全部 QMI/PDR 功能验收 |
| Q6CORE / AFE / ADM / ASM | 四个实际 APR driver backlink 正确，14 个插入 RC=0 | 单 boot注册 SCOPED PASS |
| AFE DAI / ADM routing / ASM DAI | 三个真实 platform device 绑定；独立 health 检查还要求唯一 OF compatible | 单 boot注册 SCOPED PASS |
| 稳态 | 13 次采样，uptime 3603.50–3663.91，ADSP/mapper/四 Q6 binding 保持 | 60.41 s scoped hold PASS |
| ALSA card / PCM / 扬声器 | `/proc/asound/cards` 为 `--- no soundcards ---`，当前 DT 无 machine card | NOT VERIFIED / 未出声 |

N13 在 QRTR-SMD 成功绑定后仍观察到 APR 为空；本轮只新增 mapper 后四服务立即出现。这支持 mapper readiness 是当前服务注册阻塞点。没有独立第二 boot、反向卸载控制或所有协议交互证据，不推广为所有版本/设备的唯一根因。

“四服务”指本次要求的 OF 3/4/7/8；新增 dmesg 还记录动态 `aprsvc:apr-service:4:{9,a,b}`，它们不在本次四项绑定验收范围。不要把验收表误读为 APR bus 总共只有四个节点。

## 隔离构建与模块审查

N14 output `/home/project-user/mix2s-steamos-build/host-candidates/n14-pd-mapper-r1/out`，模块 source `mod`，实际 `MO=module-output`。复制 prepared output 后先替换绝对 wrapper/source link，再构建；build log 只更新 N14 output Makefile。冻结源码/Makefile、seed Makefile/Module.symvers、config/vmlinux 的 before/after hash 全部通过；N13 旧 UHID Makefile 副作用保留，未再修改也未谎称已恢复。

冻结配置 PD_MAPPER unset，本轮编译的是单独 external module；已启用 QMI/PDR/AUXILIARY 依赖，imports 均来自冻结 vmlinux。AArch64、vermagic、auxiliary alias 及 GPL license 已审，未启用签名/MODVERSIONS，不能写成这两项验证通过。

新 Q6 R3 脚本保留旧 14 模块与加载顺序，加入固定 healthy boot/mapper 门禁、8 s in-flight 插入停止，并修正原 R1 platform symlink 假阳性及 APR 名称假设。若插入超时，含义是仍可能完成，必须保留并停止，不当成未加载。实际本次未发生该超时。

## 工件身份

| 文件 | SHA256 |
|---|---|
| `pd-mapper-r1.tar.gz` | `6e8e6970071bd4b44932a8184c8e95f47b8958ffdcad86f42e0fe79d5272ee36` |
| `qcom_pd_mapper.ko` | `7b60ef730cdf13e018d1ed41b01b08e6d1aa059f677eb6c687929c62cca00944` |
| mapper probe | `bb95f53cda61cc599eee237b3b5056daca99c63f51c1ed7dddba21f7525b50e1` |
| 原 Q6 archive（未改变） | `574d4812bebde753c95cd2aa6acfadc1d7edc8247067d46eb3681f3ca2afad73` |
| 新 Q6 R3 probe | `d186e6c149c9d67abbca3b8111ee047004c630581352790d4388784743c01250` |
| health hold | `806860cff4a2f42c618e2719dd70ff19e8f6854cd0710d02a20a145f3b7a5bc2` |
| phone evidence archive | `91978442bb2e1def44ef81ec9103011de46b6d044574de9f0ea83f922ff7052d` |

目录：N14 artifacts（本地归档）。phone/host archive SHA 匹配，21 个白名单普通文件安全解包。 运行验证（本地归档）、ABI 包审查（本地归档）、源码审查（本地归档）、`mapper-once.log`、`q6-once.log`、`export-evidence.log` 保存结果；before/after dmesg 连续且新增范围无匹配的 Oops/panic/ADSP crash。独立 source review 的 NOT RUN 只代表审查时点，后续实际执行以本报告及日志为准。

## 安全与现场

root 保持 N5C systemd、RO NFS root、`/run` tmpfs。没有 flash/erase/format/EDL、DT runtime 修改、amp/GPIO/I2C 或持久内部存储写操作。最终 taint 4608 与预检相同；firmware path sysfs byte 为 `0a`（参数内容空）；sda–sdf 测量的 read/write/discard 非时间字段 delta 全为 0。这个测量结论不能代替整个历史设备写入审计。

当前模块保留在 RAM，设备无需为已完成层重试。下一门槛是 machine card：准备只新增 CPU-only MultiMedia1 FE 的 DTB 和 RAM boot 镜像，验证声卡/PCM 前端注册。它没有硬件后端、codec/amp route，即使注册也不能称扬声器通过。必须在新 DT boot 先复建已审 ADSP→QRTR-SMD→mapper→Q6 链，再尝试 machine driver，首错停止。

之后才是实际 Polaris Quaternary MI2S/codec/功放的来源、DAI、供电和路由验证；不凭下游 GPIO 数值猜测操作。未验收 PCM workload、真实声音、跨 boot mapper/Q6、长稳、suspend/resume。输入/正常 Gamescope teardown 原有 scoped 验收保留，默认 explicit-sync、异常 teardown、电源/FEX/Steam/Proton 未完成。
