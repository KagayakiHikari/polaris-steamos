# N19 — WCD934x codec 注册与音频后端路线交接

日期：2026-10-04，Asia/Shanghai。状态：**SINGLE-BOOT SCOPED PASS**。

本轮在 N18 的同一健康 RAM 启动中，完成 WCD934x codec platform driver 绑定、ASoC component/7 DAI 注册、IFD 逻辑地址取得和 60 秒健康观察。**没有建立使用该 codec 的声卡，没有打开 PCM，没有验证扬声器出声。** 这不是完整音频 PASS，也不是 codec 跨启动复现。

## 1. 实际设备状态与验收证据

| 项目 | 实际结果 |
|---|---|
| boot ID | `00000000-0000-4000-8000-00000000000b`，与 N18 相同 |
| 内核 | `7.1.0-rc1-sdm845-g85f1df2a4ec7` |
| boot image | 沿用 N15 `boot-n15-q6-mm1-pcm-r1.img`，没有重新 boot/修改 DT |
| WCD MFD | `217:250:1:0` → `wcd934x-slim`，N18 已读到芯片 ID major 0x108/minor 0x1 |
| codec child | `wcd934x-codec.0.auto` → `wcd934x-codec` |
| ASoC component | `wcd934x-codec.0.auto` |
| WCD DAIs | rx1/tx1/rx2/tx2/rx3/tx3/rx4 共 7 个，完整名称见验证 JSON |
| IFD | probe 前 DOWN、地址无效；probe 后 UP、有效 `0xce` |
| MFD SLIM client | probe 前后均 UP、有效 `0xcf` |
| MCLK | 新出现 `/sys/kernel/debug/clk/mclk`，证明软件 clock 注册；未测物理波形 |
| 健康观察 | uptime 4779.26 → 4839.92，60.66 秒，13 次采样 |
| ADSP / taint | running / 4608，观察期间保持 |
| firmware_class.path | 精确恢复为单个换行字节 `0a` |
| systemd failed units | 空 |
| sda–sdf | 所测非时间计数的 read/write/discard 增量均为 0 |
| 声卡 | `--- no soundcards ---`；本轮未加载 Q6/machine-card 驱动 |
| MFD 其他 children | GPIO、SoundWire platform child 保持 unbound |

全部 11 个依赖模块首次插入均返回 0，probe `EXIT_RC=0`、`INFLIGHT=0`，健康脚本 `RESULT=WCD_CODEC_REGISTRATION_60S_HOLD_PASS`、`EXIT_RC=0`。没有 unload/retry。N15 的早期声卡验收仍有效，但它发生在另一启动，不代表当前 boot 已有声卡。

新 dmesg 仅有 master capability 和 `missing qcom,mbhc-buttons-vthreshold-microvolt entry` 警告，没有新的 Oops/BUG/timeout/probe failure。MBHC 耳机按键阈值缺失被保留；耳机检测未验收。N18 GPIO/SoundWire child DMA-mask 警告也未因本轮而关闭。

## 2. 可复核的 artifact

主目录：`artifacts/N19-WCD934X-CODEC-R1-20261004/`。

- `ROOT_CODEC_RUNTIME_REVIEW.md`：插入前的 root artifact review 与实验边界。
- `ROOT_RUNTIME_ABI_REVIEW.json`：实际 ELF imports/exports 和逐模块 provider/load order。
- `n19-codec-runtime.tar.gz`：SHA256 `5fb1a51645c4d4e38d5072103f3425f52f50d1f11e693b751e682df2de95ca70`，3,868,775 bytes，13 个普通文件（11 KO + LOAD_ORDER + SHA256SUMS）。
- `runtime/codec-stage-probe.sh`、`runtime/codec-health-hold.sh`：带 boot ID、前置条件、一次插入、失败停止与健康观察的脚本。
- `phone-evidence.tar.gz`：SHA256 `04f6fa4da6d3205b1db0f4be3f7bbf55e036a219f29546e06413008b0e6d11de`，51 个明确白名单普通文件。手机/主机 hash 匹配，检查路径安全后才提取。
- `phone-evidence/`：原始 probe、模块插入、缓存状态、ASoC、clock 文件清单、13 次采样及完整 dmesg。
- `LIVE_RESULT_VALIDATION.json`、`codec-dmesg-new.txt`：主机验收结果与增量日志。
- `recovered-accepted/PROVENANCE.json`：历史模块 hash 差异及原归档恢复来源。
- `build/retry4/`：codec/helper 构建、源码与 ABI 审查；初次与各重试构建日志保留。
- `artifacts/N19-SLIMBUS-STATE-READER-20261004/`：只读诊断模块源码、构建/ABI/hash 记录。

11 模块顺序：soundcore、snd、snd-timer、snd-pcm、snd-compress、snd-soc-core、soundwire-bus、snd-soc-wcd-common、snd-soc-wcd-classh、snd-soc-wcd-mbhc、snd-soc-wcd934x。SoundWire **bus core** 是 common helper 的 `sdw_write` provider；没有加载 QCOM SoundWire controller，也不意味着物理 SoundWire 通路可用。

## 3. 修改范围与构建审查

codec/helper 使用冻结 B4 源码，没有改 codec 行为。隔离构建树、包、脚本和证据位于本轮 artifact；运行内核、DT、N5C rootfs 未修改。codec source probe 会发起 IFD 地址查询和寄存器操作，因此并非纯只读发现；本轮在既有硬件授权内按标准驱动一次执行，未连接声卡或激活输出。

构建使用 N18 已准备输出，其 config SHA256 为 `80e7832249b6c7422ecd9527784bb949ea26713dbec7c1ab0f324cc29c4c2efa`。它与运行内核冻结 config `26dc4e197b1a5c6939310d4a04988664dfb97049557d19a9e0eda2852434dd27` 的唯一已记录差异是 UHID=m；**没有本轮 config 编辑，不等于两份 config 字节相同**。该选项不参与本轮 SLIMbus/ASoC 结构依赖。复制 vmlinux 与实际冻结 vmlinux 均为 `edb490b5b774aa5501f898f805e3ef28ef2c98d0ba88694a9ba30ff0249a4671`。MODVERSIONS 关闭；实际 export closure/架构/vermagic 验证不提供 CRC 兼容保证，真机插入与观察是额外证据。

只读 `slim_state_reader` 暴露 getter-only `0444` state 参数；源码只取设备引用、READ_ONCE 缓存字段、格式化并释放引用，无总线事务/复位/电源/绑定控制。KO SHA256 `700dcaa1bad4654f1c7f6934ca13eedd2af7ccf22aa1793695678d692c85a35c`，五个 imports 均在实际冻结 vmlinux 导出。读到的是缓存，多字段并非原子快照，不宣称总线瞬时电气测量。

## 4. 本轮发现的故障及处理

1. codec 初次构建遗漏私有头 `wcd9335.h`，后续 modpost 缺 ALSA provider 元数据。补齐源码头并从实际 provider ELF 派生导出，未使用 ignore-undefined，也未改驱动行为。只读 reader 使用直接冻结输出时 final-link 无目标规则；新隔离 prepared seed 重试成功。均为 host 构建问题。
2. 独立打包检查发现历史解包树 `q6-transport-r1/.../snd-soc-core.ko` SHA 为 `b417c119598fe10a4ecedae3ad29d256d3e5609fcfdd1a5a61a4a766ba9c0685`，与原 SHA256SUMS 不符。其他五个 core 模块匹配。停止打包，校验原归档 SHA `574d4812bebde753c95cd2aa6acfadc1d7edc8247067d46eb3681f3ca2afad73`，从中复制原始 core `126388e0253b3f99e49ebe978d47aa3452d6a06b8d43151b714a09e28c51b9d8` 到本轮新 artifact，再审查并加载这份原始模块。历史目录未覆盖；字节差异来源尚未确认。agent 早期将 B417 标为 accepted 的报告保留为 original，补充纠正。两份文件的 215 exports/176 imports 名集合相同，但不能因此认定字节相同或历史 hash 问题已关闭。
3. 首次 TCP 上传拒绝、串口停在 `BOOT=`。检查见 WSL 新 boot ID `00000000-0000-4000-8000-000000000020`、启动时间约 30 秒，sleep-infinity absent。恢复 keepalive 后被动读取收到原命令完成，手机 boot ID 未变，上传成功。支持主机 NFS 生命周期阻塞，与 codec 无关；未证明所有历史 NFS 问题永久解决，也未确认 WSL 停止原因。
4. 首次主机 validator 将 ASoC 的全部 DAI 当作 WCD DAIs，因正常存在 `snd-soc-dummy-dai` 而失败。查看原归档后改为精确验收七个 WCD 名称并单独允许唯一 dummy DAI；未重跑/改变设备实验。
5. 手机时钟仍早于主机，tar 有 future timestamp 警告。使用 boot ID + uptime 关联实验；不把手机 wall-clock 当权威，不在本轮修改时间。

## 5. 过往文档补充：扬声器候选路线

N11 已有 MP/Lineage TAS2559/TAS2560、0x4c/0x4d、GPIO14/GPIO25 以及 QUAT MI2S 线索。N16 的窄 MiCode overlay 审查没有涵盖全部这些资料；“未找到 amp/Linux DAI bridge”不能再作为全项目结论。

新保存的上游 [SDM845 Linux MR !35 diff](https://gitlab.com/sdm845-mainline/linux/-/merge_requests/35.diff) 与固定 head `12dbd14d7781fbfc2f2be323f7ebc1396c2170ed` DTS 明确给出 QUATERNARY_MI2S_RX → q6routing → TAS2559 DAI ID 0 / ASI1，I2C5@4c、配对地址4d、复位14/25；该 MR 已关闭未合并，作为候选来源。另有 [pmaports !3327](https://gitlab.com/postmarketOS/pmaports/-/merge_requests/3327) 作者报告 speaker working，不能转写成本项目真机 PASS。

详情与固定源码/hash：`SPEAKER_PATH_RECONCILIATION.md`、`SPEAKER_MR35_BRIDGE_ADDENDUM.md`、`FROZEN_DRIVER_IDENTITY_ADDENDUM.md`。实际 B4 `tas2559.c`/`sdm845.c` 已核对；初查 base checkout 的文件与 B4 字节相同，但不宣称全树一致。

下一阶段须解决：当前 machine BE fixup 48k/2ch/S16_LE、IBIT1.536MHz 与 Android S24_LE/config14 的差别；TAS codec 无 set_fmt/set_sysclk，machine 返回值未检查；固件 `tas2559_uCDSP.bin` 来源/config 解析与电源/静音路径。GPIO31/32 是 UltrasoundPower，不能借作 speaker rail。WCD codec 注册并不能代替 TAS speaker backend 验收。

## 6. 下一工程师的执行入口与门槛

手机保持本轮 RAM Linux，模块不卸载，RO NFS/主机 keepalive 应保持；18889 导出进程有 60 秒超时，不能假定仍存在。需要重新构建硬件 DT 的实验应新 RAM boot，不能叠加未审 DT/GPIO 操作。

下一步优先做独立 **TAS speaker backend candidate 离线审查**：固定来源/板变种、最小 TAS 节点与唯一 QUAT backend link、固件与实际驱动 parser、PCM format/clock、上电/静音/退出顺序。审查通过后新 RAM boot，先 probe/card/backend，再做有界低音量物理出声验收。任何第一失败点应停止后续驱动/播放；不要把旧 MR 整块移植，也不要把 WCD/WSA route 和 TAS route 混为一条链。

可移植性要求：标准 codec source 与具体板 I2C/reset/endpoint/firmware 清单分离；每种板都独立确认拓扑和电压，不能复制 Polaris GPIO。验收应分清 controller、MFD、ASoC registration、machine/backend、PCM、物理声音六层，保留 config/source/package/probe/hold/evidence 身份。当前脚本仍含 Polaris 精确设备名，作为 board-specific harness 保存，不宣称已形成所有设备通用运行器。

仍未完成：WCD codec 跨 boot、完整 card component probe、TAS backend/扬声器、耳机/麦克风、完整电源/温控/suspend、FEX/Steam/Proton。Codex compaction 继续只记工具链故障，不混入设备 RCA。本轮无密码/键盘内容记录，无 flash/erase/UFS 写入实验。
