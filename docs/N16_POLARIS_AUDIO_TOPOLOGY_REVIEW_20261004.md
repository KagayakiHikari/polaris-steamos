# N16 — Polaris 音频硬件来源与下一层审查

2026-10-04。**主机源码审查完成，没有新增真机试验或音频播放。** 接续 [N15 声卡前端注册结果](N15_Q6_MM1_PCM_CARD_RESULT_20261004.md)，扬声器仍未验收。

官方 MiCode README 将 polaris-o-oss 对应到 Mi MIX 2S。本次固定下游 commit `c7cb50c18f812629b9620b2b8fa684bc40d82080`，只保存相关音频 DTS 与一份 machine driver；README 另固定其自身版本。来源、SHA、解释边界在 topology review（本地归档），原 8 项 manifest 校验通过。没有下载整个仓库。

官方 Polaris MP DTS 包含其专用音频 overlay；该 overlay 将通用 WSA 数量覆写为零。因此不能把继承的通用 WSA 节点直接认定为本板扬声器。WCD/SLIMbus/reset 描述提供 codec 方向的源码依据，尚不是当前真机枚举结果。[固定版本 Polaris 配置](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/blob/c7cb50c18f812629b9620b2b8fa684bc40d82080/arch/arm64/boot/dts/qcom/polaris-audio-overlay.dtsi)

后续定向驱动审查确认：路由标签对应 hifi amp 软件 widget 及控制事件；两个 P/N 电源名则被 Ultrasound Power 控制消费者使用。**不能由此认定这些电源给手机扬声器供电，也不能直接开启它们作为修复。** 独立 driver follow-up（本地归档） 保留 API 路径发现过程与行号，2 项 manifest 校验通过，原 N16 来源记录不变。[固定版本下游 machine driver](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/blob/c7cb50c18f812629b9620b2b8fa684bc40d82080/techpack/audio/asoc/sdm845.c)

当前冻结配置包含 SLIMbus builtin，NGD controller、REGMAP_SLIMBUS、WCD934x MFD/codec 等为模块；检查位置没有现成 .ko。这里缺的是已准备、已审的工件，不能据此判断驱动不支持。配置读取与根执行者决策见 ROOT_NEXT_PLAN（本地归档）。

下一轮按层推进：隔离构建 SLIMbus controller 依赖 → 核对 runtime provider/设备身份 → 首次 controller 枚举 → 单独 WCD934x 绑定 → 基于实际 codec 与端口设计后端路由 → 最后播放并人工确认声音。codec probe 会启用电源和切换 reset，必须完成源码/DT/模块依赖审查后再执行。先停在第一处失败，不把多个硬件变量一次装入。物理扬声器功放及对应连接仍需 Polaris 专属证据。

N16 没有修改 N15 已验镜像、脚本、归档或 151 项阶段快照。当前手机最后观察为 N15 RAM Linux，会话模块保留；下一轮重新检查设备状态。此阶段也未验证 FEX、Steam、Proton、电源或休眠。
