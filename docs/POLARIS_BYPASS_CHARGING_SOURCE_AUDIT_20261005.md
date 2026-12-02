# Polaris 旁路充电资料核验

核验日期：2026-10-05。范围：用户给出的来源、当前上游代码、项目冻结内核和候选 DTB。仅源码/DT只读审查；未修改 charger、PMIC 寄存器或充电配置，未做旁路实机验收。

## 结论

PMI8998/SMB2 存在独立的电池充电使能和 USB 输入暂停控制，有理由设计“保持外部输入、停止主动充电”的插电保电实验。现有证据不能证明电池完全隔离，也不能保证本设备在指定负载下电池电流接近零。硬件候选能力、Android 接口、当前 mainline 接口和真机验收必须分别记录。

## 核验结果

- 当前上游 Polaris DTS 包含 PM8998、PMI8998、PM8005。用户引用的 `&pmi8998_charger { status = "okay"; monitored-battery = <&battery>; };` 确实出现在 2022 年 PATCH v2 邮件中，但本次读取的 torvalds/linux master Polaris DTS 没有这个启用段；补丁提案不能当作当前已合入配置。
- qcom_smbx 的 POWER_PATH_STATUS 确实有 USB/DC 输入选择、输入暂停和输入有效位；ONLINE getter 同时检查 USE_USBIN 与 VALID_INPUT。它证明驱动能观察输入路径，不构成板级完整原理图或 BATFET 隔离证明。
- LineageOS 提交 8a93d901b11c55be55a46056bf5d2c4031976358 确实加入 CHARGING_ENABLED，setter 通过 USER_VOTER 投票到 chg_disable_votable；INPUT_SUSPEND 使用独立 setter。该接口是 Android downstream 能力，不能直接当作当前 mainline sysfs 已提供。
- 项目冻结 qcom_smbx.c 的 properties 没有 CHARGING_ENABLED；可写属性只有 STATUS、CURRENT_MAX。STATUS setter 写 USBIN_CMD_IL / USBIN_SUSPEND_BIT，不是电池充电使能位，不可作为旁路开关。
- 上游及冻结代码的 smb_get_iio_chan 在状态不为 CHARGING 时直接返回 0。因此关闭充电后 USB CURRENT_NOW/VOLTAGE_NOW 的零读数可能只是驱动逻辑，不能证明 USB 没有供电。CURRENT_MAX 是输入限流值，不是实际输入电流。
- 本项目 N20 thermal 候选 DTB 经 dtc 反编译：charger@1000，compatible=qcom,pmi8998-charger，status=disabled。Fuel-gauge telemetry 已验证不等于 charger bring-up 完成；DT disabled 也不等于硬件/bootloader 已关闭充电。
- 65–70% 是可配置的用户态滞回策略示例，不是硬件固定旁路模式。QC3.0 的 12W/6W 分配是示意，不是项目测量值；当前主线 init 还清除 HVDCP_EN_BIT，不能继承 Android 快充能力结论。
- 所查来源没有证明 BATFET 完全隔离或 MIUI 产品界面是否存在官方旁路功能；后者不能仅从这些驱动推出。

## 项目本地证据

内核源码：`/home/project-user/mix2s-steamos-build/src/sdm845-mainline-linux-N6-B4/drivers/power/supply/qcom_smbx.c`。

候选 DTB：`artifacts/N20-POWER-COMPAT-R1-20261004/power/thermal/sdm845-xiaomi-polaris-n15-fg-cpu-coolingmaps.dtb`。

该候选对应冻结 boot image SHA256：`127e2413cef6a4a14eea07b306ce579e62116f2a4f2eabf90745917c42d34379`。本次仅反编译审查，未重启设备或改变候选。

## 后续实验门槛

先完成 charger 的最小 DT/依赖/初始化审查和基础 probe，再设计独立充电使能 API，保留输入限流、温度保护和恢复策略。不能把 input_suspend 当作 charging_disable；不试 BATFET 隔离。

验收应比较允许充电/禁止充电两种配置：确认外部输入有效、充电控制回读、独立 USB 电压/电流测量、电池电流符号与单位、SOC 趋势；覆盖空闲、持续 CPU/GPU 负载、负载跃迁，最后恢复配置。近零电流需要预先规定时间窗口、容差和仪表误差。只能声明所测电源和负载条件下的 scoped 插电保电 PASS。

## 主要来源

- [当前上游 Polaris DTS](https://raw.githubusercontent.com/torvalds/linux/master/arch/arm64/boot/dts/qcom/sdm845-xiaomi-polaris.dts)
- [当前上游 PMI8998 DTSI](https://raw.githubusercontent.com/torvalds/linux/master/arch/arm64/boot/dts/qcom/pmi8998.dtsi)
- [当前上游 qcom_smbx](https://raw.githubusercontent.com/torvalds/linux/master/drivers/power/supply/qcom_smbx.c)
- [2022 PATCH v2 原始提案邮件](https://example.invalid/redacted)
- [LineageOS 固定提交及 diff](https://github.com/LineageOS/android_kernel_xiaomi_sdm845/commit/8a93d901b11c55be55a46056bf5d2c4031976358)

master 链接是本次读取时的观察，不是固定提交；不能用此报告推断未来版本相同。当前项目行为以冻结本地源码/DTB 为准。
