# 插电保电：控制层与电池保护层的边界

2026-10-05，进行中设计，非部署/验收声明。

## 选择

先保留 PMIC 继承状态进行观测，不直接运行现有 mainline charger 初始化。之后分开验证“只关闭主动充电”与“允许正常充电”。后者必须建立电池温度/电压/电流约束，不能仅凭 charge_behaviour=auto 正常回读验收。

## 需要的层

1. 内核/硬件保护：经过源证据与实测确认的限压、限流、温度停充及监测失效出口；策略服务停止、崩溃或重启时仍不得绕过这些约束。
2. 板级适配：电池 profile、PMIC 寄存器与 ADC 单位、输入类型/能力、实际可用标准 power_supply 接口。未知电池或未知 capability 默认不开放自动充电控制。
3. 通用策略：正常/窗口/保电模式、电量滞回、输入防抖、控制权协调。只提出允许/禁止充电意图，不负责直接写 GPIO/PMIC/raw register。
4. 用户入口：模式、电量窗口、状态、可见性。隐藏入口不关闭保护，不改变策略。

## 当前缺口

mainline qcom_smbx 的原版 probe 会重写 FV/FCC、启充、关 HVDCP/watchdog 等。Polaris OEM 的 sw-JEITA/FCC/FV 分段未由其实现。已有 FG 电池遥测也没有证明电池型号、SOC/电流准确性或完整充电保护。

候选 charge_behaviour patch 仅控制 CHARGING_ENABLE_CMD bit；auto 不是恢复原厂全套保护。默认未部署。通用策略 profile capabilities_verified=false，其实测前不得改为true。

## 下一实验

observe-only DT 与模块候选：只启用charger DT；不写charger config，不注册setter/IRQ/APSD worker，不启充。RRADC probe默认不写测量配置；USB电压转换有短暂测量trigger/log/continuous-mode操作，不能写成所有PMIC寄存器完全只读。先保存单位、raw/scale、input ONLINE、charge STATUS，辨认继承状态。

这之后如果设计 inhibit-only 对照，应保存原charge-enable及所有相关限制状态，不触input_suspend/FV/FCC。恢复条件必须有证据；原为禁止充电时不得自行改为auto。这样的单次对照仍不代表自动窗口策略或安全充电已验收。

温度/电压/电流策略需在真实驱动保护契约确定后再实现；不把桌面服务5秒温度采样当成硬件电池保护替代。服务异常恢复设计应根据已验证driver状态决定，不笼统“失败就auto”。

## 验收分类

- 观测PASS：输入/ADC/状态可读且来源、单位可核对。
- 停止主动充电PASS：独立开关回读和电池电流响应，外部输入仍有效。
- 插电保电SCOPED PASS：指定外部电源、负载、温度、时间窗口及容差下，电池平均电流接近零。
- 安全充电PASS：profile、低/高温、遥测失效、服务异常与恢复约束均验收。

当前四项都不能由HOST编译/模拟测试或DT节点绑定代替。
