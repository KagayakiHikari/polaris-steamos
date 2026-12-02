# N20 — 电源、休眠与 x86 用户态兼容推进记录

日期：2026-10-04，Asia/Shanghai。此文是持续工作记录，不能当作全部电源/FEX/Steam/Proton完成声明。

## 已完成：RAM-root RTC alarm + 单次 s2idle

用户提供 Fastboot 和物理恢复配合后，使用原 N15 image `c50ee145ae0630770dd549729b6ad5950a7cb57ae0d9dc26a8a86556cfe55b2a` 新 RAM boot。boot ID `00000000-0000-4000-8000-000000000022`。只切换到 D004 ACM/RNDIS，停留 BusyBox rootfs RAM，没有 NFS 挂载、Arch handoff、ADSP/GPU/蓝牙实验。`/run/n20` 为单独64MiB tmpfs，没有覆盖 `/run` supervisor 状态。

重复核验旧 RTC 模块针对实际冻结 vmlinux 的35个imports，unresolved0、vermagic一致、MODVERSIONS关闭。archive `31e9304fe05c306c1f9035a3fb7a52a5273d3802a0d9ecfec25dbd905a0e5950`；module `2eec8a7d9e9364230f8bf46be95ab42eb3cd077c633785af1f52ecef502bb0d7`。第一次实际插入成功，rtc0/wakeup enabled，pwrkey/wakeup enabled。硬件日期1970-01-23，hctosys随probe改变软件wall-clock。没有硬件RTC设时，实验关联以boot ID/uptime/RTC递增counter为准。

清醒态 RTC 测试：since_epoch1907352→1907354；`+10`目标1907364；IRQ0→1；到1907366时alarm清空。此证据先于睡眠实验。

单次 s2idle：RTC1907462，`+45`目标1907507。wakeup_count握手后一次写mem；返回RC0时RTC1907508，IRQ1→2，suspend_stats success0→1、fail0→0，全部failed阶段计数为0。真实 dmesg 有 `PM: suspend entry (s2idle)` 和 `PM: suspend exit`；睡眠时间不计入该dmesg monotonic序列，不能因日志相差约1秒而否认RTC46秒经过，也不能从它推断精确低功耗驻留时间。taint4608未变，sda–sdf所测非时间块计数增量0。

主机重新观察COM16、ping与串口命令返回；用户确认恢复后控制台文字可见。新日志保留 `dwc3-qcom-legacy ... port-1 HS-PHY not in L2`，不能由成功返回推断USB进入理想低功耗状态。

**验收：SINGLE-BOOT RAMROOT RTC S2IDLE SCOPED PASS。** 不是跨boot稳定性、深睡/功耗测量、图形/ADSP/蓝牙/音频会话resume或完整系统电源PASS。新boot才能复验，未同boot循环睡眠。

证据主目录 `artifacts/N20-POWER-COMPAT-R1-20261004`：`RTC_PROBE_REVIEW.md`、`RTC_ALARM_REVIEW.md`、`SUSPEND_ONCE_REVIEW.md`、`suspend-once.sh`、`alarm-awake.log`、`suspend-result.log`、`POWER_LIVE_VALIDATION.json`。25文件archive `power-evidence-r2.tar.gz` SHA256 `a3ef3b691105b661e14882001db81adef3bae3d98f8794d6916ceebc546e75e5`，手机/主机一致，白名单/路径/普通文件/boot ID/日志/块计数检查通过，解包到 `power-evidence/`。用户屏幕观察为本对话直接反馈。

## 执行工具差异，非设备根因

RAM救援BusyBox没有所有命令快捷名。`ip -br`不支持，修正为addr show；首次probe脚本在sha256sum快捷名缺失停止，第二次在tar快捷名缺失停止，均发生在模块插入前。保留原日志，第三版显式调用BusyBox并使用新目录后完成唯一实际插入。首次export的BusyBox tar -z调用外部gzip失败；以新r2文件保存未压缩tar再显式BusyBox gzip成功。不能将这些记成RTC或suspend故障，也不覆盖原失败产物。

## 温控、电池与兼容层当前边界

新boot前N19只读inventory取得4KiB page、FP/CRC32 CPU features、约5.2GiB可用RAM；22个thermal zones读数41.2–44.8°C，policy0/4 schedutil，无RTC/power_supply。温度可读不等于散热/调频/限流验收；内存不是磁盘空间。WSL ext4 free约837GiB，Windows D: free约49GiB，guestrootfs优先WSL保存。

电池下一步：以原N15DTB为基底，只启用经审查的PMI8998 fuel gauge与monitored-battery，charger保持原状态；独立新image/DTdiff/模块审查、RAMboot再测遥测。不要拿基于旧B6的整个fuel DT直接替换N15。充电控制、SOC准确性、温控负载与功耗都待实测。

FEX/Steam/Proton由HOST-only子代理准备官方包、实际架构/依赖与x86-64/i386测试程序。FEX官方文档列出ARMv8.0与FP/CRC32门槛，当前硬件读数支持继续试验，但还没有本机FEX运行证据。[FEX官方源码](https://github.com/FEX-Emu/FEX/blob/main/Readme.md)。Steam/Proton最终验收需实际UI与所选Windows测试程序/游戏运行，不能由FEX hello-world推断。原N5C rootfs保持冻结；runtime、guestrootfs与可写用户状态分离。FEX binfmt/guestexec、32bit、Vulkan forwarding及Steam Runtime/pressure-vessel应分别验收。

后续内容以实际新结果追加；本报告没有宣布扬声器、电源全链、Steam或Proton完成。当前设备为本轮RAM救援会话，不能继续沿用N19boot ID/模块存在假设。

## 独立 FG-only RAM 启动与第二次 RTC 唤醒（新增实测）

boot ID `00000000-0000-4000-8000-00000000000c`，镜像 `boot-n15-fg-telemetry-r1.img` SHA256 `a5da139d29f2c2ba53262fc81e884bc20a145e40fb230fa45d9dc8006115b307`。只增加 fuel-gauge enable/monitored-battery/battery phandle，charger DT 保持 disabled，原 kernel/ramdisk 不变。精确模块符号/ABI审查后唯一一次插入成功，13次遥测持续60.25秒：92%、4.266834–4.270008V、38.5°C、电流207519–223144µA。驱动报告 Discharging；未校准 SOC，也未证明继承的 PMIC 充电状态。`Failed to get charger supply: -2` 是保留的可选 charger 缺失警告。

同一新boot完成 RTC awake alarm 后，仅实际请求一次 s2idle：RTC `1909120 → 1909166`，alarm `1909165`，IRQ `1 → 2`，suspend success `0 → 1`、fail保持0。USB串口恢复，恢复后遥测94%、4.287342V、38.3°C可读。第二次屏幕恢复尚无独立用户确认。这是两个独立boot的 RAM-root RTC/s2idle scoped证据，但第二次包含FG DT/driver变量，不是相同镜像复现，也不是图形、蓝牙、音频全会话或功耗验收。

47文件证据包 `fuel-power-evidence.tar.gz` SHA256 `d6a3a0b8e374f2864a32cfb7afacff2f7563f17910e2c4ff63d51814240bd702` 手机/主机一致，白名单、普通文件、安全路径、boot ID、日志、非时间UFS计数均验证；结果 `FUEL_POWER_LIVE_VALIDATION.json`。模块 probe 与休眠前后UFS非时间计数无增量，firmware.path为单个换行。USB HS-PHY not in L2 警告保留。

长串口命令第一次产生空文件、第二次输入未终结，均无实际休眠请求；取消输入后检查 success=0/fail=0，再改为TCP上传短命令启动，才完成唯一实际休眠。原失败命令/日志保留，不能归入设备 suspend 故障。传输监听60秒超时后首次接收被拒绝，重新只启动只读发送端后接收成功，没有重建或改写归档。

## CPU thermal feedback 缺口

CPU thermal zones passive 90/95°C、critical110°C，但无 cooling-map 链接；cpufreq cooling devices存在却未绑定，GPU已有cooling绑定。已构建仅增加CPU cooling-map的候选，尚未真机验收。温度可读不能写成 CPU 热限频完成。计划先验证绑定，再用内核 thermal emulation 的92°C合成值检验 QoS反馈并恢复0；不通过真实过热制造触发。