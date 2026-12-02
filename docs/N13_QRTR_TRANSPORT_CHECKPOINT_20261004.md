# N13：QRTR-SMD 传输层检查点与维护交接

日期：2026-10-04，主机时区 Asia/Shanghai。手机日期落后，不以设备日期关联实验。

## 已执行与实际结果

延续 N12 第二次成功 ADSP 启动，boot ID `00000000-0000-4000-8000-000000000008`。没有重新启动 PAS、卸载 remoteproc 或刷写设备。N5C systemd/只读 NFS root 和冻结内核保持不变。

预检发现 QRTR core 已在、IPCRTR 未绑定、APR bus 为空，故不运行原 Q6 加载脚本。本轮仅首次加载匹配冻结内核的 `qrtr-smd.ko`：

- uptime 1870.17 开始；实际 insmod RC=0。
- IPCRTR driver backlink 指向 `/sys/bus/rpmsg/drivers/qcom_smd_qrtr`；不是仅检查模块或 driver 目录存在。
- 十次约 1 s 采样，ADSP 仍 running，APR 服务始终为空。
- 最终 uptime 2030.21：ADSP running；APR 仍空；辅助设备 `qcom_common.pd-mapper.0` 存在。冻结配置 `CONFIG_QCOM_PD_MAPPER` 关闭；对应 mapper 尚未加载。
- firmware_class path 的 sysfs 读取仍为单字节 `0a`，即参数内容为空；测量的 sda–sdf 非时间字段 delta 均为 0。

验收：**QRTR-SMD → IPCRTR 单 boot SCOPED PASS**。不是跨 boot 复现，不是 Q6、ALSA、speaker PASS。当前手机保留本轮模块与健康 ADSP，未卸载。

## 证据身份与完整性

目录：N13 artifacts（本地归档）。

| 工件 | SHA256 |
|---|---|
| `qrtr-smd-r1.tar.gz` | `841b4ed98a074ca1af5b266d10b480212878b585bdac52296d09a3875521ec97` |
| `qrtr-smd-r1/qrtr-smd.ko` | `bca514c3d337399df9b2e670cc346807d5d2a5ac67596899f6cb47b206d84e45` |
| `qrtr-smd-stage-probe.sh` | `76c5f3a5d38d6d74dc10797bd9b36e9fc215392fcb1a3e6163b0aa577516eba5` |
| `phone-qrtr-smd-evidence.tar.gz` | `1d5fb0097c7ed51746eecc704bfddabec410f6d94631618a04bc9dd078abaad7` |

archive phone/host SHA 匹配。内含显式白名单的前后/最终 dmesg、模块表、boot ID、uptime、insmod 与 probe log；安全成员校验另见本轮 manifest。主机 `smd-probe-once.log` 和 `final-observe-export-r2.log` 保存实际运行及最终状态。归档 command 首次因末尾后台 `&` 与串口封装生成语法冲突而未执行；修订为子 shell 后导出成功，失败日志保留。这是命令封装问题，不是设备/ADSP 故障。

## 第一处尚未满足的依赖

冻结源码 `drivers/soc/qcom/apr.c` 在 probe 时跳过带 protection-domain 的服务，只有对应 PDR UP 才注册。当前 3/4/7/8 服务都在保护域下。IPCRTR 绑定后仍为空说明 QRTR core/transport 的存在并不足以完成这一步。

本地 `drivers/soc/qcom/qcom_pd_mapper.c` 含 SDM845 映射和 `avs/audio → msm/adsp/audio_pd`，匹配 `qcom_common.pd-mapper` auxiliary device。结合配置关闭及未绑定设备，缺少 mapper 是下一实验的强候选；**本轮没有加载 mapper、捕获完整 QMI 服务交互或证明唯一根因**。

下一次：先构建/审查独立 mapper 模块（冻结 source、真实输出路径、所有符号 provider、kernel config 条件、package/hash），只改变 mapper readiness，检查真正 auxiliary driver 绑定、PDR/四个 APR child。失败时保留原状，不向下加载、不重试 PAS。成功后才能另一次实验加载 Q6。

## Q6 脚本准备与审查问题

原 `q6-transport-r1.tar.gz` 的 14 模块不变，新 probe `q6-transport-ram-stage-probe-r2.sh` SHA `1c09c0ea54505216f5bd4b60dcebd283cab1e0f56ca758c10328fedd09384243` 已离线语法审查，**没有上传/执行 Q6**。

原脚本存在两项验收漏洞：平台 driver 下任意 symlink（含 `module`）可能误判绑定；APR name glob 假定带 `@3`，与实际名称生成规则不符。新版本按 OF compatible/reg 发现服务、检查真实设备 driver backlink，并增加 IPCRTR 绑定前置门禁。它仍需根据运行时 APR child 核对，并为可能阻塞的 insmod 增加有界观测；离线语法通过不能代替真机 PASS。

## 构建审计与复现注意

外部模块 source 与冻结 `smd.c` 匹配；ELF AArch64 REL、vermagic 匹配、depends=qrtr、alias=rpmsg:IPCRTR，所有 imports 在冻结 vmlinux 或已审 QRTR core 找到 provider。详见 `QRTR_SMD_ABI_PACKAGE_AUDIT.json` 和 `QRTR_SMD_ARTIFACT_REVIEW.md`，这不是签名/MODVERSIONS 验证。

首次 host 构建使用复制 prepared output；其 Makefile 仍引用旧 UHID 路径，产物实际落在 `/tmp/n12-qrtr-core-r1/out/qrtr-smd.ko`，而预期新 source 目录路径的 modinfo 失败使 host command RC=1。核对真实产物并完成审查后才上机。原 UHID Module.symvers 保持，冻结源码/配置/vmlinux hash 检查通过；生成 Makefile 路径副作用不能省略。后续隔离构建要显式处理 `KBUILD_OUTPUT`/source/extmod output，不能盲目复制准备目录。

收尾只读复核：`host-candidates/uhid-r1/out/Makefile` 当前 SHA `3654faae65fac63a1e9bd04ec99f360e6c9f1aca421564ff94c32b6ed0b75344`，含 N13 KBUILD_EXTMOD 和 `/tmp/n12-qrtr-core-r1/out` 的 EXTMod output；本轮没有恢复该生成文件，不能称整个 prepared output 未变化。`/tmp/n12-qrtr-core-r1/out/Makefile` SHA `f86233bd9fdf378c4de7897b0f8d29273c73ae58097c8ec2dd6231100bc29cfc` 仍含绝对旧 KBUILD_OUTPUT。UHID output `Module.symvers` 当前 SHA `27f4aa4641ae7ab2a1ea739e5471e359876e61f4da63e43113b1ce60a72c90d7`。这些目录不能直接作为下一次隔离构建入口；需先另建清洁 output 并审查真实路径，不修改既有冻结记录来掩盖副作用。

## 维护与交接

[移植架构](PORTING_ARCHITECTURE.md)、[参考 profile](../boards/polaris/profile.json)、[README](../README.md) 新增但没有改造旧启动入口。历史文档审查与勘误见 [补充审查](DOCUMENT_REVIEW_ADDENDUM_20261004.md)。N5C 与 N11 scoped 验收不被本轮覆写；默认 explicit-sync、异常 teardown、音频输出、电源/休眠、FEX/Steam/Proton 仍未完成。
