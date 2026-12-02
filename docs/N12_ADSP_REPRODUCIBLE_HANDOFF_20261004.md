# N12 ADSP 可重复启动阶段交接

日期：2026-10-04，Asia/Shanghai。**N12 ADSP REPRODUCIBLE START — SCOPED PASS**：两次独立RAM启动、固件加载、60秒running保持与精确清理均通过。本文供主线审核合并，不宣称已并入主文档。

## 解决的问题

ADSP-only DT镜像的首次probe在qcom_sysmon的QMI handle初始化失败，remoteproc被释放。原六模块包只覆盖符号依赖，没有覆盖QMI socket的QRTR协议族运行时依赖。

冻结配置CONFIG_QRTR=m，CONFIG_QCOM_QMI_HELPERS=y。源码qmi_sock_create创建AF_QIPCRTR socket，qmi_handle_init把EAFNOSUPPORT转换成EPROBE_DEFER。只读NFS根没有当前内核版本的自动加载目录；原probe时QRTR未加载。

修正为在PAS前显式加载精确版本QRTR core。两次独立RAM启动沿用相同ADSP-only镜像、DT、firmware、六模块及原探针；都实际启动ADSP。QMI初始化阻塞在此受控流程中关闭，不代表所有QMI服务或音频路由完成。

## 启动证据

| 实验 | boot ID | ADSP结果 |
|---|---|---|
| 原失败R1 | 00000000-0000-4000-8000-000000000009 | QMI handle失败，无running remoteproc |
| QRTR修正R2 | 00000000-0000-4000-8000-000000000007 | 探针RC0，ADSP running，内核126.120694确认up |
| 独立复验R3 | 00000000-0000-4000-8000-000000000008 | 探针RC0，ADSP running，内核124.847143确认up |

两次成功均先通过独立N5C rescue→D004→网络→NFS只读根→Arch→systemd PID1。接受的是name=adsp、firmware=qcom/sdm845/Xiaomi/polaris/adsp.mbn、state=running，以及内核启动证据，不以PAS insmod=0代替probe成功。

R2在uptime232.58至292.87的13个五秒间隔样本均running，最终uptime340.08仍running。R3最终保持窗口以归档记录为准。每轮只执行一次PAS探针，无卸载或同boot重试。

## 精确交付物

镜像：artifacts/N11-AUDIO-POWER-R1/boot-r1/boot-n11-adsp-probe-r1.img；14508032字节；SHA256 `b1f3083629d6558db1410025300e838c9284a9c289996f51c40b4fd4853bb77c`。

与B6相比仅启用ADSP节点并指定设备固件，kernel/config/initramfs保持不变。实际DT节点/remoteproc-adsp，已独立FDT解析验证。不要继承旧准备说明中的错误路径/soc/remoteproc@17300000。

QRTR包：artifacts/N12-ADSP-R1-20261004/qrtr-core-r1/qrtr-core-r1.tar.gz；SHA256 `ec95d7d3112b0cf6720e9204c25e0d082b0b0a1707e5e336e26f52fb52bdf81c`。
QRTR preloader：同目录qrtr-core-ram-stage-probe-r1.sh；SHA256 `14a041dd804e90adbe8d7b23d33411dca4cc06b1ec8146b17e892842f14057e9`。
qrtr.ko SHA256 `c93b2d435dc49e9ab96329dbfd9d6b5bb044a67798df324d3ae8fcc8020be244`。

ADSP包：artifacts/N11-AUDIO-POWER-R1/adsp-remoteproc-r1.tar.gz；SHA256 `8fac6c7bf513e84707a18d70d3e480dc539339bcfc2ae1fe90824c9d8efb9879`。
ADSP探针：同目录adsp-ram-stage-probe.sh；SHA256 `87558a580b0460f179f41cd238cbbed1d81165a4edc00bcada67949fd660b432`。
只读后检：post-adsp-audio-readiness-r1.sh；SHA256 `3089f0f9d6eab92849120b0ad79759ec5c251aef7b173cb307d05407d1346066`。
精确ADSP固件SHA256 `6dd8d6499ee35665a4049976258ba7334fddd8828996c0b55320a3f7a2c78620`。

所有模块针对7.1.0-rc1-sdm845-g85f1df2a4ec7。QRTR core的91个导入符号均来自字节一致的冻结vmlinux；提供符号表的历史UHID输出config仅UHID一处差异，已明确记录。无其他模块依赖，不声称MODVERSIONS或签名验证。构建隔离事故及精确生成文件清理记录见QRTR_CORE_R1_REVIEW.md，未修改源码逻辑。

## 可复现操作流程

1. 固定镜像SHA，使用tools/n6_ram_boot.ps1执行fastboot boot；禁止flash、erase、getvar all。确认D001 COM3枚举后执行阶段boot/rescue.ps1，再依序nfs、switchroot、arch_probe、stage、setup、handoff；每步读取真实门禁，失败即停。
2. 使用已审有界RAM receiver传QRTR包至/run/n12-qrtr-core-r1.tar.gz，核对SHA，传preloader至/run/n12-qrtr-core-stage.sh并运行一次。要求真实QRTR_STAGE_OUTER_RC=0和QRTR live；不能只看serial DONE。
3. 传ADSP包至/run/n11-adsp-payload-r1.tar.gz，核对SHA，传原探针至/run/n12-adsp-stage-probe.sh并运行一次。PAS最后auto-boot。失败/超时保持证据，不rmmod、重试或加载Q6。
4. ADSP通过后运行只读后检，必须恰好一个匹配ADSP。原DT还有CDSP节点，PAS也会匹配它；因缺其固件offline单独记录，不补CDSP固件。
5. 执行精确firmware path清理，再执行13次/60秒running保持，检查dmesg、UFS非时间增量和健康，导出显式公共证据包，核对手机/主机SHA与安全成员。

具体已审命令文件在artifacts/N12-ADSP-QRTR-R2-20261004：qrtr-payload-verify.txt、run-qrtr-once.txt、post-adsp-inventory.txt、firmware-cleanup-exact.txt、start-running-hold.txt、final-health-export.txt。原ADSP包验证与一次执行文件在artifacts/N12-ADSP-R1-20261004。跨boot主机控制器和日志在N12-ADSP-QRTR-CROSSBOOT-R3-20261004。调用serial时ArtifactDir必须指向当前新阶段，避免覆盖旧日志；sender和receiver间须等待完整SHA确认。

### firmware path清理不可省略

原脚本cat回写sysfs会把getter的换行当作值，空值before为0a、after为0a0a，两轮都保留了该失败cmp。核对原值确为空后，使用已审firmware-cleanup-exact.txt写入一个NUL，使copystring setter保存空字符串；重新读取与before byte cmp通过。

旧脚本及manifest未改写。当前通过的是包含独立精确清理步骤的流程，不宣称旧脚本单独完成精确清理。后续若修改脚本，需要新的artifact review，不用新脚本冒充本次已测文件。

## 边界与设备状态

仅ADSP remoteproc可重复启动及有界running保持通过，不验收长时压力、崩溃重启、suspend/resume、QMI全部服务。

CDSP缺固件offline；sound节点没有compatible/model/status，/proc/asound/cards、/dev/snd不存在，无声卡注册。Q6服务/DAI、machine card、功放路由、扬声器实际出声仍未完成。

全程RAM-only，根NFS只读；UFS非时间读写/丢弃增量0，taint4608与原基线一致。没有输入/密码/bond采集。本轮未运行图形/蓝牙/电源实验。手机RTC墙钟不准，报告使用主机日期与boot ID/monotonic uptime。

本轮结束后手机保持R3 Linux/systemd与ADSP running，模块有意保留在RAM；重启后状态丢失。后续必须只读重新核对实际状态。

## 下一阶段

按用户顺序进入Q6 transport/service/DAI注册，再machine card，再设备专属功放固件/校准/物理路由，最后验收扬声器声音。Q6包和脚本已有离线准备，但加载前必须确认实际APR/RPMSG节点和独立artifact review；不能凭ADSP up假定服务已通。之后再电源、FEX、Steam、Proton。

## 最终归档记录

R2证据包SHA256 `63f93c47e2de44f334258e6504ea3a21822f87db6fae4f32491cc840a1678929`，20个安全成员，见N12-ADSP-QRTR-R2-20261004/FINAL_RESULT.md。

R3证据包：artifacts/N12-ADSP-QRTR-CROSSBOOT-R3-20261004/phone-pass-evidence.tar.gz；SHA256 `97c202ff54e691bd600abda2c8ccbd8d523f792d3b86393929f556a51998b100`。手机/主机一致，20个成员安全检查后解压。

R3在uptime158.58至218.87的13次样本均running，最终uptime291.98的只读库存仍running。归档独立校验：boot ID不同、ADSP状态/固件正确、保持marker、精确path byte cmp均通过；最终dmesg没有watchdog/fatal/Oops/crash/QMI初始化失败匹配项。UFS非时间读写/丢弃增量0，taint4608。

正式结论：本次QMI初始化启动阻塞已修正，显式QRTR-before-PAS流程两次独立启动复现。原探针清理换行问题由已测精确清理步骤补足，不改写原脚本历史。无声卡/声音验收，长期运行与休眠恢复未验收。
