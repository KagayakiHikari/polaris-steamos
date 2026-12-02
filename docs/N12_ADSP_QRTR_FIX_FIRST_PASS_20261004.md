# ADSP：QRTR运行时依赖修正首次通过

2026-10-04，阶段状态：**ADSP首次真机启动PASS，跨boot复验待完成**。扬声器尚未通过。

## 问题与修正

首个ADSP-only启动（boot ID `00000000-0000-4000-8000-000000000009`）的PAS模块插入返回0，却在qcom_sysmon初始化报`failed to initialize qmi handle`，ADSP remoteproc被释放，deferred列表保留ADSP/CDSP。不是remoteproc running。

源码表明QMI依赖AF_QIPCRTR，冻结CONFIG_QRTR=m；原六模块包未包含QRTR core，NFS根也没有当前内核版本的自动加载目录。只检查modinfo符号闭包不足以覆盖协议族运行时依赖。

本轮只改变PAS前加载QRTR core。相同ADSP-only镜像、固件、六模块、原探针保持不变，重新RAM启动，boot ID `00000000-0000-4000-8000-000000000007`。N5C systemd/NFS基线重新通过。

## 真机证据

- QRTR脚本RC=0，内核在uptime104.232458记录`NET: Registered PF_QIPCRTR protocol family`。
- 原ADSP探针RC=0；PAS insmod=0，实际remoteproc0 name=adsp、firmware=qcom/sdm845/Xiaomi/polaris/adsp.mbn、state=running。
- uptime125.976215开始加载13533276字节固件；126.120694记录`remote processor adsp is now up`。
- uptime156.30的独立只读检查仍running，恰好一个匹配ADSP。

这一单变量结果支持把前次QMI初始化阻塞关闭为缺少QRTR core运行时加载。尚未通过跨启动复验，不宣称长期运行或所有恢复路径已解决。

## 收尾发现与处理

原脚本使用cat保存值回写sysfs，初始空路径读取为单字节0a，回写后getter输出0a0a，byte cmp失败。未将该错误隐藏为“清理通过”。冻结kernel/params.c的copystring setter保存传入字符串，getter追加换行。

核对原值确为空后，写入单个NUL使setter存为空字符串；重新读取与原值byte cmp通过，ADSP仍running。原探针和旧manifest不改写；下一复验需沿用精确清理补充步骤，或另行审查新脚本。

CDSP是原DT中既有PAS节点，驱动同时匹配后因缺qcom/sdm845/Xiaomi/polaris/cdsp.mbn保持offline。未补CDSP固件、未启用额外DSP，不能将其算作ADSP失败，也不宣称CDSP工作。

## 音频边界

只读库存：sound节点无compatible/model/status，/proc/asound/cards及/dev/snd不存在，无声卡注册。当前未加载Q6服务/DAI、machine card或功放，未播放声音。

ADSP是音频前置条件。后续仍为Q6服务/DAI→machine card→设备专属扬声器路由/固件/校准→实际出声。不能用ADSP running替代这些验收。

## 交付物

镜像：artifacts/N11-AUDIO-POWER-R1/boot-r1/boot-n11-adsp-probe-r1.img，SHA256 b1f3083629d6558db1410025300e838c9284a9c289996f51c40b4fd4853bb77c。

QRTR包：artifacts/N12-ADSP-R1-20261004/qrtr-core-r1/qrtr-core-r1.tar.gz，SHA256 ec95d7d3112b0cf6720e9204c25e0d082b0b0a1707e5e336e26f52fb52bdf81c。QRTR脚本SHA256 14a041dd804e90adbe8d7b23d33411dca4cc06b1ec8146b17e892842f14057e9。模块SHA256 c93b2d435dc49e9ab96329dbfd9d6b5bb044a67798df324d3ae8fcc8020be244。

父代理ABI审查91个导入符号全部来自字节一致的冻结vmlinux；精确AArch64/vermagic，无其他模块依赖。未声称模块签名或MODVERSIONS验证。构建隔离及生成文件处理记录见QRTR_CORE_R1_REVIEW.md。

本轮阶段目录artifacts/N12-ADSP-QRTR-R2-20261004：qrtr-once.log、adsp-once.log、post-adsp-inventory.log、firmware-cleanup-exact.log。完整最终保持检查、归档哈希以本目录后续FINAL_RESULT.md和manifest为准。

全程RAM-only，不卸载或重试PAS，无flash/erase；已采集的sda至sdf非时间字段增量均0，taint4608与基线一致。手机墙钟不准确，按主机2026-10-04日期和monotonic uptime追踪。

下一复验准备目录artifacts/N12-ADSP-QRTR-CROSSBOOT-R3-20261004。完成本轮归档后需用户手动进入Fastboot；使用完全相同镜像/QRTR/固件/探针及明确清理流程，验证第二次独立启动。
