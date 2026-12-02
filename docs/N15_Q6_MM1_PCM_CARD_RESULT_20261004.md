# N15 — MultiMedia1 声卡与 PCM 前端注册结果

2026-10-04，Asia/Shanghai。主代理负责设计、镜像复核、真机执行和验收；Luna 负责候选构建、离线复核及后续扬声器准备分析。报告直接进入主项目 docs。

## 本轮结果

**单次独立 RAM 启动，machine card / MultiMedia1 PCM 前端注册 SCOPED PASS。未播放音频，扬声器仍 NOT VERIFIED。**

boot ID：`00000000-0000-4000-8000-00000000000a`。Fastboot RAM boot、D001→D004、双向网络、RO NFS root、Arch、systemd PID1、minimal target 均通过。failed units 为空。主机日志时间用于实验日期；手机壁钟仍错误地处于 7 月，运行时因果用 boot ID 与 uptime。tar 的未来时间戳提示不是哈希或加载失败。

| 层 | 实际结果 | 验收边界 |
|---|---|---|
| ADSP | QRTR core 先加载；PAS RC=0；精确 adsp/firmware/state=running | 本轮重新建立前置链 |
| QRTR-SMD | IPCRTR 实际绑定 qcom_smd_qrtr；10 次 APR 观察为空 | mapper 加载前的负证据保留 |
| PD mapper | 实际 auxiliary backlink；四个 OF APR 服务发布 | 本轮通过；与 N14 不同 DT，不冒充同镜像复现 |
| Q6/DAI | 14 次插入 RC=0；四 APR 服务、三个 DAI/routing 平台绑定 | 注册通过，不是音频数据流验收 |
| machine card | 六补充模块首次插入 RC=0；sound 实际绑定 msm-snd-sdm845 | 单 boot SCOPED PASS |
| ALSA | 精确模型 Polaris Q6 MultiMedia1 PCM transport test；00-00 MultiMedia1，playback 1 / capture 1 | PCM 前端注册通过 |
| 节点 | controlC0、pcmC0D0p、pcmC0D0c | 存在且为字符设备；未打开播放/录音 |
| 保持 | 13 次采样，uptime 374.49–435.15，60.66 秒；ADSP/Q6/card、taint 4608 保持 | 短时 scoped hold；不代表长期压力/恢复 |

采样末测得 sda–sdf 的非时间读写/丢弃计数增量为零，firmware search path 与原值逐字节相同。machine 插入后新增 dmesg 只有软件 Headset Jack input 节点；不能据此宣称耳机硬件或插拔检测通过。没有新的 Oops/panic/remoteproc crash 匹配。

## 唯一功能变化与独立审查

候选复用原 ADSP-only 镜像的 kernel gzip 前缀和 ramdisk，只替换 appended DTB。原空 `/sound` 节点增加 compatible/model，加入 mm1-dai-link/cpu 两个子节点。唯一 Q6 ASM DAI provider 原没有序列化 phandle，因此加 max(existing)+1=258，CPU 引用 `(258,0)`。这是前端引用所需元数据；不是“旧属性集合完全不变”。867 个原节点、3544 个原属性值和 memreserve 保留。

主代理使用独立二进制 FDT token parser 与 Android boot offset parser 完成复核；不仅依赖 builder JSON。内核/解压 Image、ramdisk/解压 cpio 一致；header 除 kernel_size 和生成的 boot ID digest 外相同，镜像 14,508,032 字节。Luna 独立复核完成身份/尺寸/记录检查，未完成 token-level 对照，这一限制保留在其报告；根执行者补充核验关闭该静态证据缺口。

本 DT 没有 backend、codec、GPIO、amp、speaker routing。六补充模块中的 RT5663 是 stock machine 模块的链接依赖，不是本板 codec 结论；加载前 runtime DT 搜索拒绝真实 realtek,rt5663 节点。

## 可追溯工件

实验目录：N15 artifacts（本地归档）。

| 工件 | SHA256 |
|---|---|
| RAM boot 镜像 | `c50ee145ae0630770dd549729b6ad5950a7cb57ae0d9dc26a8a86556cfe55b2a` |
| DTB | `0318b3c5b5b8f25e8831d8e729817ba5439aa49057c63f298e1ca874aa5c6e0e` |
| addon archive | `fb2ccf436122e29a3dfc35594c7cb83b945c59e8eadcac8eff9f98420f7170dc` |
| card probe | `fa6dc2abbad11212698e2798cebff43af3308ff63059750925d18bed42cbe458` |
| phone evidence archive | `3082b949414888228c95a27b374143d9e0bfd9796622fcb8f0a0215c6ee7cc3d` |

归档有 34 个明确白名单普通文件，host/phone SHA 匹配；安全校验后提取。`LIVE_RESULT_VALIDATION.json`、`ROOT_INDEPENDENT_CHECK.json`、`ROOT_ARTIFACT_REVIEW.md`、`HOST_PREBOOT_MANIFEST.json` 分别对应运行验证、独立静态检查、执行审查与启动前快照。启动前 38/38、builder scoped manifest 9/9；addon 9 条 manifest/6 模块逐一通过。健康脚本、命令、各层 serial logs 及基线 capture 均留存。

## 本轮工具与描述勘误

这些是执行工具问题，不能混进设备 RCA：

- 旧版 Windows PowerShell 找不到 System.IO.Ports；在打开串口前失败。切到当前 PowerShell 后原脚本通过，无设备侧重试。
- 新 transfer helper 最初错误检查 PowerShell sender 不负责设置的 LASTEXITCODE；两次发送已发生但未复制到目标、未加载驱动。移除该无效主机检查，重传后以手机收到文件的实际 SHA 作为门禁。后续源脚本/模块仅首次加载。
- Q6 结果读取命令最初指向不存在的文件；Q6 已 RC=0。只读实际 probe.log 核对，没有再次执行 Q6。
- Q6 clone 日志的旧描述“DT has no sound card node”不适用于本候选。实际是 sound 节点存在、machine module 尚未加载，故当时尚无 ALSA card。保留原日志，不能把它当 DT 身份证据；下一版应改用实际 DT/driver 状态说明。
- 一次健康读取的主机脚本路径少了连字符，执行前失败；纠正后只读日志。
- 根 parser 最初把已有空 sound 当成新增节点，静态断言失败；修正对照断言后通过，候选不变。builder top-level scope 也已明确补入 provider phandle，旧 hash/描述在 correction note 保留。

本轮没有记录键盘字符/密码、蓝牙 bond 或原始输入流，没有 flash/erase/format/EDL。以前项目的持久操作历史仍以原文档为准，不能写成全历史零写入。旧 AULA manifest 7/8 差异保持，不重算掩盖。

## 接续要求

当前手机留在本次 Linux RAM 会话，模块保留，不卸载 PAS/mapper/Q6。若需要新 DT 或从头重复，先归档再手动 Fastboot，不能把本次用户状态当永久状态。

下一步先建立 Polaris 实际 codec、功放、AFE backend 与 machine DAI 路由的证据，再设计最小后端候选。前端 soundcard 不等于 ADSP 数据通路、PCM playback、扬声器出声；不能直接对这个 CPU-only card 做声音验收。独立同镜像再启动、长期稳定、崩溃恢复、suspend/resume 均未验收。电源、FEX、Steam、Proton 状态不因本轮变化。

扬声器前置审查（本地归档） 已确认当前源码描述 WCD9340/SLIMbus 和 QUATERNARY_MI2S_RX，但没有 Polaris 声卡后端或扬声器功放路由。其它 Xiaomi 板的 TAS2559 路径不能作为本板硬件证据。WCD934x probe 会启用电源并切换 reset GPIO，属于单独的硬件运行实验；本轮没有执行。根执行者接下来先查官方 Polaris 下游 DTS 并固定版本身份，在 N16 独立目录记录来源，不对现有会话凭猜测加路由。

移植时参考 [PORTING_ARCHITECTURE](PORTING_ARCHITECTURE.md)：通用验收器与 SoC transport、board DT/firmware 分层。其它设备重新识别 provider/DAI/machine/codec，不复制本机 phandle、COM 或 boot ID。后续新增实验继续独立 artifact 身份和首失败停止；本轮冻结脚本与日志不回写修饰。
