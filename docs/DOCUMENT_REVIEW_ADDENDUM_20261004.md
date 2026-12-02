# 历史文档审查与细节补充

日期：2026-10-04。本次在 N13 单变量实验结束后审查项目历史文档，补充维护和移植所需细节。原报告、失败记录和冻结 manifest 不覆盖；本页是勘误入口，不是重新认证全部历史实验。

## 阅读顺序与状态优先级

当前状态先看 [CURRENT_BASELINE](CURRENT_BASELINE.md)，具体证据看 [PROJECT_EVIDENCE_INDEX](PROJECT_EVIDENCE_INDEX.md)。日期化 handoff、计划、离线 review 和 live report 各自表示当时状态；“Prepared/下一步/待执行”不能用作现在的结论，也不能自动变成 PASS。

更新后的 [接续入口](NEXT_CONVERSATION_HANDOFF_20261004.md) 已追加 N12/N13 勘误：ADSP 首次 probe 已结束并双启动复现，当前停在 IPCRTR 已绑定、APR 为空。旧的首次 ADSP probe 指令不应重复执行。最新 [N13 检查点](N13_QRTR_TRANSPORT_CHECKPOINT_20261004.md) 解释下一次 mapper 验证，仍未验收扬声器。

## 启动、存储与主机依赖补充

- M1.4 RAM 启动成功仅证明当时启动/shell/USB/UFS 观察，不能代替显示/GPU 验收。
- M1.5C3 曾执行 boot 擦除，是已记录的历史操作，不是当前操作授权。“本轮未写 UFS”不能写成“项目从未写过设备”。
- M1.6 同族 47 MiB 通过、48 MiB 未见目标 USB/COM 是工程边界。实际 ABL 地址/故障执行轨迹仍未知，不把某个物理碰撞地址当已确认根因；不要把手机边界复制到另一台设备。
- M1.7 只读计数/字节哈希仅覆盖指定目标和区间，不代表全部存储永久无变化。userdata 缩容/内部 rootfs 仍需备份与回滚审查，NFS 绕开了该决策。
- N4B 功能切根成功带 telemetry partial；不能用最终 PID1 状态补造缺失过程。N5B 首次成功和 N5C 重复基线有不同范围。
- WSL keepalive、NFS export、Windows portproxy/RNDIS、USB/COM 都是复现条件。旧 IP/COM/PID/主机配置只代表当时观察，新运行必须重新发现并检查。

## USB 网络诊断补充

D002 父节点被 OEM INF 接管不等于“Windows 不支持 NCM”；后续 D003 有 composite/ACM/NCM child，但本次主机 NCM driver 安装失败。RNDIS 候选和 mock fallback 成功不能覆盖 live fallback 失败。

PC3A 后续 R4 实机过渡通过仍有 observer 缺口；V3.2 是离线 observer 修正，没有新增设备复现。PC3B parallel 离线文档不是后续主线 RNDIS 完整 PASS，最终实际 descriptor/property/function order 以 CODE10-RESOLVED 结果及当前基线为准。需要同时看计划、候选、失败和最后实际结果。

## 图形、输入与退出补充

- N6 card/render node、GPU command path；N7 offscreen GLES/compute；N8 KMS 实屏；N9 WSI/Gamescope 各有不同验收范围，不能互相替代。
- Gamescope native Wayland HOST、native Wayland CLIENT、nested backend、direct DRM/session 是不同路径；文档必须同时写 host/backend/client 与同步配置。
- 禁用 explicit-sync 宣告是已复现兼容配置，默认路径首帧问题仍未关闭。Wayland GPU 工作不等于所有 format/modifier 可用。
- N11 键盘输入 0/0 即便各 RC=0 仍失败；正计数、一致性和实际应用反馈是验收条件。udev 热插拔分类生命周期与恢复相关，不把它写成已证实 Bluetooth abort 的唯一原因。
- SDL Joystick 和 GameController 是同一设备的重叠 API 观察，计数不相加，不等于 Steam Input 或完整映射。
- AULA 同 boot 受控重连不等于自动重连、关机恢复、长时间 RF 稳定或 bond 跨 boot 持久化。当前字幕 3.0 与实际设备 5.0 的差异以身份/udev 记录为准。
- 正常 Gamescope teardown/fbcon 可见恢复跨 boot scoped PASS，不推广到 session-active 异步、初始化失败、SIGKILL 或 suspend/resume。`KD_MODE=0` 对应 KD_TEXT，不能再把 KD_GRAPHICS 当作历史根因。
- 输入隐私：只保留白名单汇总、计数与设备身份；不补录用户密码、字符序列、配对密钥或原始 HID/ACL/ATT 内容。

## ADSP、Q6、音频与工具链补充

N12 两次独立成功验证的是 QRTR core 先于 PAS、正确 firmware、ADSP running 和精确 cleanup；旧脚本换行恢复不等价于精确恢复，原 mismatch 和补充修正均保留。N13 另验证 QRTR-SMD/IPCRTR；APR 仍空，下一层 mapper/PDR 需实测。

Q6 新 probe 修正 driver 目录假阳性及 APR 节点名假设，尚未执行。mapper、Q6/DAI、machine card、codec/amp routing、真实扬声器分别验收，ADSP running 不等于音频 PASS。RTC 注册也不等于 alarm/suspend/resume、电池或温控完成。

Codex remote compaction/network/stream 故障保持工具链事件分类，只证明对话恢复可用；不宣称永久修复或把它混入设备根因。主机命令封装和复制构建路径错误同样单独记录。

## 完整性与维护交付

本次复核 N12 closure 13/13、N11 closure 9/9；AULA 历史 manifest 7/8，其 pinned `N11-TEARDOWN-CROSSBOOT-R2/ARTIFACT_REVIEW.md` 不匹配仍公开保留，没有修旧 hash 隐藏差异。路径存在性检查不是完整 hash 验证，也不是历史真机重放。

维护结构、板级隔离、固件来源、运行记录与配置分离、依赖验收、构建路径风险和迁移方法详见 [PORTING_ARCHITECTURE](PORTING_ARCHITECTURE.md)。新 profile 当前仅为参考声明，不能声称旧工具已完全通用化；第二设备、自动化 CI 和完整打包发布仍未验证。

本次历史路径覆盖为 **425 份项目 Markdown：docs 187，artifacts 238**。每份都有审查记录中的精确文件名；检查状态、范围、替代关系和引用，关键依赖及勘误进一步阅读具体正文，不表示逐字复核所有长清单。覆盖范围和当前文件指纹在 CLOSEOUT_VALIDATION.json（本地归档）；脚本还检查新增入口文档 23 个本地链接，并生成 24 项本轮工件/文档身份记录。

| 组 | 文件数 | 详细记录 |
|---|---:|---|
| 早期启动、存储、网络与综合 docs | 93 | 早期文档审查（本地归档） |
| docs/parallel | 53 | 并行诊断审查（本地归档） |
| N6–N12 与三个主线入口 | 41 | 现代阶段文档审查（本地归档） |
| 早期 artifacts | 80 | 早期工件报告审查（本地归档） |
| N6–N10 artifacts | 60 | 图形工件报告审查（本地归档） |
| N11–N12 artifacts | 98 | 输入/音频工件报告审查（本地归档） |

源码依赖里的上游 Rust/sched_ext README、原始敏感清单正文、所有大包/二进制和全部原始日志未重新认证，不以“审查所有文档”包装成全部工程重新验收。`M1.0_INPUT_MANIFEST` 的长清单只核对索引/状态/引用，未展开敏感原文。历史大包未全部重算或重放；逐文件列入审查不是每个技术结果都重新认证。本轮新 N13 证据包与新文档另行完整性检查，未计入 425 份历史文件。
