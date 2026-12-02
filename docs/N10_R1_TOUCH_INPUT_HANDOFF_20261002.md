# N10-R1 触屏链路真机交接（限定 PASS）

2026-10-02 UTC+08；Mi MIX 2S / polaris / S3330 / A630。此阶段仍为 RAM-only，待原窗口审核，不替换 N5C 权威基线。

## 结果

**单次既有 RAM boot 中，触屏 kernel → evdev → udev/libinput → Weston → focused Wayland client → 实体触摸反馈通过。** 缺少 RMI4 模块是该启动中触屏未注册的已证实直接原因；加载同源匹配模块后立即出现 Synaptics S3330 event3，并真实收到用户触摸。

不声称“输入完整链全部完成”：键盘/手柄、Gamescope原生宿主touch、同时多指/掌拒/校准、独立重启复现和长期稳定性未验收。Weston仍有缺少libinput quirks数据的warning，需要后续单独处理。

## 第一失败节点和修复

初始inventory（本地归档） 只有电源/音量键event0–2；I2C14-0020枚举为syna,rmi4-i2c，但无driver symlink或RMI模块。冻结config为RMI4_CORE=m、RMI4_I2C=m、F12=y；原graphics RAM运行时没有提供/加载这两个模块。未修改DTS、kernel、firmware或RMI源码。

在 `/tmp/n10-input-module-r1` 独立普通副本中标准构建所有模块，以获得同源完整Module.symvers；最终仅部署rmi_core和rmi_i2c。前期M=定向构建的modfinal错误以及首次未传LOCALVERSION造成release遗漏均保留为离线失败，未部署。最终命令显式 `ARCH=arm64 LLVM=1 LOCALVERSION=-g85f1df2a4ec7 modules -j8`。

实际构建source是冻结WSL N6-B4副本，不能用Windows源码hash替代。原来源记录误将Windows CRLF参考文件哈希标成实际build source，已纠正，并完成实际WSLfreeze→clone：24个RMI文件、DTS及配置/生成头/Image/vmlinux字节一致。

PROVENANCE（本地归档）、静态核验脚本（本地归档）、独立review（本地归档）。模块为ELF64 AArch64 REL，完整vermagic匹配 `7.1.0-rc1-sdm845-g85f1df2a4ec7`；core依赖为空、i2c依赖core；78+25 imports全部由该次symvers中的vmlinux/core导出。vmlinux与冻结输出SHA256相同 `edb490b5b774aa5501f898f805e3ef28ef2c98d0ba88694a9ba30ff0249a4671`。MODVERSIONS与MODULE_SIG关闭，未force-load。

## 真机执行与证据

通过artifact review和live modules_disabled=0检查后，将哈希冻结 RAM payload（本地归档） 送到/run/n10-input，逐文件SHA核验。payload SHA256 `5114304750a815f75a7d55de61722ac206441c6fa8f24daa4632405becf6e1d8`。依次insmod core/i2c，均RC0。

insert-rmi.log（本地归档） 记录rmi4_i2c绑定14-0020，F01识别Synaptics S3330、fw id2812197，建立event3。内核加载只涉及RAM驱动；配置F34关闭，没有执行触屏固件更新。

evdev只读采样90秒、RC0，真实11次按下/11次抬起与变化坐标。报告轴范围X0..1079、Y0..2159；统计不是预设注入事件。用户按要求实际点击和滑动。

udev属性ID_INPUT_TOUCHSCREEN=1。冻结Weston识别S3330为touch device并关联DSI-1。使用已签名冻结Weston15.0.1-3包中的weston-simple-touch：包SHA256 `2da79ea9f1059b5e068debbf6c5b4f650c59c9b6725d98479c5c99753d878f36`，binarySHA256 `8b10a700355c06f3606f029c0934153a8100b682f854a06c2a7ba12d10661990`，仅依赖libwayland-client.so.0/libc.so.6；原最小runtime没收录该demo，所以提取进独立RAM路径。

客户端 `WAYLAND_DEBUG=1` 记录5down、262motion、5up，用户确认“能看到触摸反馈”。GUI测试由120秒timeout -s INT有界结束，RC124是计划结束，不能写成自然RC0。完整trace保留，不依据注册成功或普通退出码单独判PASS。

原始手机归档（本地归档） SHA256手机/主机一致 `18aab59ba4fa0b9da92fa63bef0e8e329699d59241b3d3db7709da1e16d56a06`；包含evdev/Wayland logs、RC、Weston/seatd、bounded dmesg和final-state。

## 收尾与接手状态

collect-evidence.log（本地归档） 与 stop-transfer.log（本地归档） 记录：客户端/采样器已结束，Weston/seatd停止，firmware_class.path与备份cmp一致，18889监听关闭；systemd running，failed units无条目，根NFSv4.1 RO；六盘非时间读写/discard增量均零。taint为4608，与插入前相同。

**rmi_core/rmi_i2c有意保留在当前RAM会话**，event3仍可用；图形会话已停止。此次没有卸载再加载/冷启动复验，模块不会自动进入下一次RAM boot。任何后续对照需固定或记录这个输入环境，不能把模块变化混入host backend单变量对比。

保持Windows RNDIS/portproxy和WSL/NFS keepalive；接手必须重新核验设备/PID。未改权威rootfs、export、镜像或内部存储，未flash/erase/format/EDL/GPT/bootloader状态修改。

下一步：同冻结payload独立启动复验；补齐libinput quirks后再验校准/多指；分别验收按键与外部键盘/手柄；Gamescope原生host未实现wl_touch处理的限制需单独设计，不由本次Weston触摸PASS推导解决。
## 2026-10-02 后续独立启动复验

新冻结镜像RAM boot记录在N9-D boot-r2。相同N10 payload/module/client重送并经SHA检查，S3330再次注册event3、Weston关联DSI-1。focused Wayland client第二轮观察记录20down/4600motion/20up，用户再次确认“能看到触摸反馈”。120秒计划timeout RC124。原R1 acceptance与SHA清单保留不变；R2证据及结果见 [N9-D/N10交接](N9_D_N10_CONTINUATION_HANDOFF_20261002.md) 与 R2审查（本地归档）。因此 scoped Weston触摸链有两独立boot结果；Gamescope宿主touch、完整多点手势、校准、键盘/手柄仍不包含在PASS中。前述“未冷启动复验”的状态只描述R1结束时。
