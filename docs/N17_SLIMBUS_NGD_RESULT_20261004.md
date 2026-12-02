# N17 — SLIMbus NGD 控制器阶段结果

日期：2026-10-04，主机时区 Asia/Shanghai。本文以已取回的日志和冻结 artifact 为准，不代表当前手机状态。

## 结论与验收边界

**SINGLE-BOOT SCOPED PASS：SLIMbus NGD 控制器 bring-up。** 新 RAM boot 中，首次插入隔离构建的 NGD 模块返回 0，控制器父子设备完成绑定，日志实际收到 SLIM master capability，随后注册 controller。13 个保持样本覆盖 60.34 秒，ADSP 和控制器绑定保持正常。

这不是物理 WCD934x codec 响应、ALSA 数据流或扬声器验收。两个 SLIMbus 对象来自 DT 的静态描述，不能仅凭其存在认定物理器件通信成功。该 boot 没有加载 WCD MFD、ASoC codec、SoundWire 或 machine-card/Q6 模块；N15 的声卡注册结果仍属于另一个 boot。

## 实验身份和唯一新增驱动

- Boot ID：`00000000-0000-4000-8000-000000000001`。
- 复用 N15 CPU-only MM1 DT 镜像，没有修改 kernel、DT 或 ramdisk；镜像大小 14,508,032 字节，SHA-256 `c50ee145ae0630770dd549729b6ad5950a7cb57ae0d9dc26a8a86556cfe55b2a`。
- 先通过 N5C：rescue → D004/ACM/RNDIS → RO NFS → switch_root → Arch/systemd。
- 按顺序恢复已审查的 QRTR core、ADSP、精确 firmware-path 清理、QRTR-SMD、PD mapper。随后只新增 NGD 控制器驱动；未执行 codec/backend/playback。
- 当前 boot 的 ABL cmdline 出现 `androidboot.mode=charger`，属于与 N15 的环境差异记录。没有证明它与本结果存在因果，也不声称两个 boot 所有环境变量完全相同。沿用的 preflight 标记名 `N15_PREFLIGHT_OK` 是脚本历史名称，实际身份以新 boot ID 为准。

## 构建、依赖和执行入口

Artifact 根目录：N17（本地归档）。冻结源码、内核配置和 vmlinux 身份未改变。NGD 在独立 host-candidate 目录通过显式 wrapper/MO 构建；初次 modpost 缺少两个 SSR notifier 导入，保留失败记录后，补充已接受 `qcom_common.ko` 的实际导出符号。没有关闭 undefined 检查或改动内核源码。

主代理通过实际 ELF `__ksymtab_*` 独立检查 81 个导入：79 个由冻结 vmlinux 提供，2 个由已经加载的 qcom_common 提供。MODVERSIONS 关闭，因此没有 CRC 兼容性保证。检查记录：ROOT_ABI_CHECK.json（本地归档）。

| 文件 | SHA-256 |
|---|---|
| `slim-qcom-ngd-ctrl.ko` | `76124977c2b8301525e04fa7ec316d22654e85be24150fdc340a37fd9ebdfdd7` |
| `build/ngd-r1.tar.gz` | `1207f353c1a390ae7c1bb393b27ddd9d6760b974f2dc11215d1e4bad99c6c716` |
| 已执行 `runtime/ngd-stage-probe.sh` | `4127092c7ce8ca0d37947363dba3075fedb900011bfb2aa7ae626fdaf7d0616c` |
| `phone-evidence.tar.gz` | `3810e7e945f0e55ba399e775407f54bfbf211061d50e686968d5b1a884dcd576` |

执行前将 BAM 前置检查的草稿名称 `bam-dma` 修正为冻结源码与运行时实际名称 `bam-dma-engine`。初始 PREBOOT_SELECTED_MANIFEST 的草稿脚本哈希没有被覆盖；EXECUTED_SCRIPT_REVISION.json（本地归档） 和 RUNTIME_GATE_CORRECTION.md 记录继任关系。源码审查中的 `/soc` 静态路径与运行时 `/soc@0` 也不混用，执行门槛使用实际 OF 链接。

执行入口：`baseline-controller/handoff.ps1`、`transfer-ram.ps1`、`runtime/ngd-stage-probe.sh`、`runtime/health-hold.sh`。这些是阶段实验入口，含设备、网络和时点依赖，不是通用生产启动器，也不授权当前运行。超时路径只记录 in-flight 状态，不把未完成插入写成成功，也不卸载/重试。

## 真机证据

| 对象 | 观察结果 |
|---|---|
| `171c0000.slim-ngd` | 父驱动 `qcom,slim-ngd-ctrl` |
| `qcom,slim-ngd.1` | 子驱动 `qcom,slim-ngd` |
| `17184000.dma-controller` | 前置驱动 `bam-dma-engine` |
| `217:250:0:0`、`217:250:1:0` | 两个静态 DT SLIMbus 对象存在，WCD 驱动未加载，均未绑定 |

对比 probe 前后 dmesg，新增两行：

```text
[237.606649] qcom,slim-ngd-ctrl 171c0000.slim-ngd: SLIM SAT: Rcvd master capability
[237.611262] qcom,slim-ngd-ctrl 171c0000.slim-ngd: SLIM controller Registered
```

源码中 runtime-resume 存在错误传播边界，所以 `Registered` 单独不足以验收。本轮同时具有 master capability 正证据、真实父子绑定、首次插入完成、完整新增日志没有相关 timeout/Oops，以及保持样本。没有将未打日志的全部 QMI/DMA 事务认定逐项通过。

保持窗口 uptime 378.63–438.97，13 样本，60.34 秒：ADSP running、父子绑定持续、taint 4608 未变化、firmware-path 恢复精确空值（getter 字节 `0a`）、failed units 为空、所测 sda–sdf 非时间类 block counters 增量为零。零计数是本轮测量范围，不是整个项目从未写过设备的声明。

## 证据完整性和未完成项

日志包在暂停前已取回，手机端和主机端 SHA 一致。主机端 `validate-live.py` 验证 29 个普通白名单文件、无路径逃逸/链接、真实 RC、boot identity、日志差分和保持结果；提取结果在 `phone-evidence/`，摘要在 LIVE_RESULT_VALIDATION.json（本地归档）。该 create-only 脚本不能直接再次覆盖既有提取目录。

未完成：NGD 独立 boot 复现、物理 codec 寄存器读、WCD MFD 子设备、ASoC codec/backend、PCM 数据流、扬声器、电源和 suspend。下一层是 N18 WCD934x MFD，但当前用户需要使用手机，所有设备实验暂停；只完成主机端准备。

移植时保留“基线 → transport → controller → 物理 codec → backend → 输出”的证据门槛，重新核实目标设备供应电源、GPIO、时钟、设备身份和实际符号提供方，不复制 Polaris 的硬件参数作为通用配置。
