# N15 — Q6 MultiMedia1 PCM 前端验证计划

日期：2026-10-04。状态：主机审查通过，等待新的 RAM 启动；尚未真机验收。

前置结果见 [N14 报告](N14_PD_MAPPER_Q6_DAI_RESULT_20261004.md)：PD mapper、四个 APR/Q6 服务及三个 DAI 平台注册已在一次启动中通过，60 秒保持检查通过。这不代表扬声器已可用。

本轮只加入 CPU-only MultiMedia1 声卡前端。原 DT 的空 `/sound` 节点增加 compatible/model，增加 link/cpu 两个子节点；原 Q6 ASM DAI provider 没有序列化 phandle，为引用它新增唯一值 258。其余原属性值、内存保留项不变。没有 codec/backend、GPIO、功放或扬声器路由。

候选镜像为 `artifacts/N15-Q6-PCM-CARD-R1-20261004/boot/boot-n15-q6-mm1-pcm-r1.img`，14,508,032 字节，SHA256 `c50ee145ae0630770dd549729b6ad5950a7cb57ae0d9dc26a8a86556cfe55b2a`。根执行者另写二进制 FDT/boot 解析器独立核验；详细审查与 JSON 证据在同一 artifact 目录。构建源片段是参考文件，实际候选是修改已冻结 DTB 的产物，应保留这一构建方式说明。

执行：核对 Fastboot → RAM boot → 已验 N5C 基线 → QRTR core/ADSP → 精确恢复 firmware 参数 → QRTR SMD → PD mapper → Q6/DAI → 6 个 machine-card 依赖模块。各层必须有实际绑定证据；首次失败立即停止，不在同 boot 重试或卸载远端驱动。

验收需要 `/sound` 实际绑定 msm-snd-sdm845、ALSA 模型准确、MultiMedia1 PCM 条目与 controlC0 出现。模块加载成功不代替声卡验收。即使本轮 PASS，也只能记为注册通过；下一步需依据 Polaris 的实际 codec/功放与 DAI 证据设计后端，再做受控扬声器测试。

移植原则：保持 generic 验证器、SDM845 Q6 transport 与 Polaris DT/firmware 参数分层；其它设备必须重新确认 provider、DAI ID、machine compatible 和真实 codec，不复制本板 phandle 或硬编码串口。


## 执行结果更新

本计划已执行；[N15 结果报告](N15_Q6_MM1_PCM_CARD_RESULT_20261004.md) 是最新状态。单 boot machine/PCM 前端注册与短时保持通过，未播放音频。上文等待新启动是计划时点，不再是当前 blocker。
