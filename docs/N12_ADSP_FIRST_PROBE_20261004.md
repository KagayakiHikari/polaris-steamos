# N12 ADSP 首次探针与下一单变量实验

2026-10-04，状态：**ADSP NOT PASS；首错已归档，后续修正待验证**。

## 实际执行

使用已审ADSP-only候选RAM启动，镜像SHA256 `b1f3083629d6558db1410025300e838c9284a9c289996f51c40b4fd4853bb77c`，未flash。N5C救援、USB、NFS root、Arch、systemd baseline重新通过；boot ID `00000000-0000-4000-8000-000000000009`。

首次COM3检查早于USB枚举，Open失败且未发命令；设备枚举确认D001 COM3后，同一控制器通过。该主机时序问题与后续ADSP失败分别记录。

精确固件与六模块RAM包哈希、脚本哈希及DT门禁通过；探针仅执行一次。PAS insmod=0，但等待8秒后仍无remoteproc，探针真实退出码1。完整日志不能以serial DONE或insmod=0改判PASS。

## 第一处设备失败

新增dmesg：

```
[129.459688] qcom_q6v5_pas remoteproc-adsp: failed to initialize qmi handle
[129.480997] remoteproc remoteproc0: releasing adsp
[129.495345] qcom_q6v5_pas remoteproc-cdsp: failed to initialize qmi handle
[129.497655] remoteproc remoteproc0: releasing cdsp
```

CDSP是原DT中既有节点，PAS模块匹配后也尝试probe，不能把它描述成此次DT新启用。debugfs devices_deferred含remoteproc-adsp及remoteproc-cdsp，remoteproc class为空。

没有运行Q6、声卡或扬声器测试，没有PAS重试或卸载。firmware search path恢复到原空值。只读UFS检查sda至sdf读写/丢弃非时间字段增量均0。

## 证据支持的下一方向

冻结源码`drivers/remoteproc/qcom_sysmon.c:672`调用qmi_handle_init，失败即打印上述首错。`drivers/soc/qcom/qmi_interface.c:591`创建AF_QIPCRTR socket；函数659–667将EAFNOSUPPORT转换成EPROBE_DEFER。

冻结config为CONFIG_QRTR=m、CONFIG_QCOM_QMI_HELPERS=y；实际模块清单没有qrtr。只读NFS根仅有Arch 7.1.6模块目录，没有当前7.1.0-rc1的自动加载路径。六模块包满足符号依赖，但没有覆盖QMI socket协议族的运行时依赖。

因此**缺少QRTR core运行时加载**是强证据支持的解释，不把未直接抓到的内部errno写成已实测。下一实验保持同一ADSP-only镜像、固件及PAS脚本，只在新启动中提前加载已审精确ABI的qrtr core模块。若第一失败消失，再检查remoteproc running；可能仍有后续独立阻塞。

不会在当前boot补加载以触发不可控的deferred reprobe。须先准备QRTR最小包与ABI审查，再请用户进入Fastboot，进行新独立实验。

## 归档与时间

阶段目录：`artifacts/N12-ADSP-R1-20261004`。关键日志adsp-once.log、adsp-first-failure.log、freeze-export.log。

手机证据包phone-first-failure.tar.gz，SHA256 `7b5a1ba23d47742cc7a784df481190901a6b824639e9effaaca7f666c1d66cab`；主机/手机一致，16个成员安全检查后解压，包含before/after dmesg、PAS日志、firmware path、deferred、模块清单和UFS检查。不含蓝牙bond、密码或输入内容。

手机墙钟为2026-07-24，不能用它作为主机实验日期；追踪使用主机2026-10-04与boot ID/monotonic uptime。ADSP、machine DAI及扬声器目前均未验收。
