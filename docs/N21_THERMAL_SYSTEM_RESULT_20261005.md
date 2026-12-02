# N21：大核 thermal QoS 与系统内可配置温控

本轮完成两项 scoped 验收：**CPU4 两级合成 thermal request / 可见频率上限 / 恢复 PASS**；**Arch ARM64 + systemd 运行时阈值配置、显示/隐藏标志、restart/reload PASS**。不代表真实高负载温控、功耗、安全校准、持久化配置或图形设置页面完成。

## 同一镜像、新 boot

用户确认Fastboot并要求收尾后继续。N20收尾完成：22成员thermal归档安全验证、624文件manifest通过，原失败及暂停记录保留。N21使用原已审 `boot-n15-fg-cpu-coolingmaps-r1.img`，SHA256 `127e2413cef6a4a14eea07b306ce579e62116f2a4f2eabf90745917c42d34379`，不修改kernel/DT/ramdisk。RAM boot证据 `artifacts/N6-N21-THERMAL-R1-20261005-032708`。实际boot ID `00000000-0000-4000-8000-00000000000d`。

新冷态：8 CPU zone/16 passive cooling映射、GPU原绑定均存在，CPU coolers0，真实温度37–40°C。大核普通最高2649600kHz，boost列表2803200kHz，boost=0；小核最高1766400kHz。

## CPU4：第一档并不等于一定出现可见下降

N20的单次92°C输入只到state1，policy max2649600不降，旧严格gate确实失败，未篡改旧报告。冻结B4 `gov_step_wise.c` 的已初始化实例在 RAISING 更新时推进`cur_state+1`；有emulation时trend来自合成温度前后差。`cpufreq_cooling.c`包含有效boost表项，状态按频率降序映射。硬件本次实际boost列表进一步支持“第一档落到现有非boost上限”的解释。

本轮仅改变单一区的合成输入波形，90/95/110°C trip不改、boost不改、不直接写cur_state或maxfreq、无真实加热：

| 观察点 | CPU4 cooler | policy4 max | CPU0 |
|---|---:|---:|---|
| 冷态 | 0 | 2649600 kHz | state0 /1766400 kHz |
| 合成92000mC | 1 | 2649600 kHz | 不变 |
| 再升至93000mC | 2 | 2553600 kHz | 不变 |
| 合成值恢复0 | 0 | 2649600 kHz | 不变 |

Harness严格验证92000/93000读回和state1/2；第二级即刻可见cap，恢复即刻通过，RC=0，实际读取温度回到38.1°C。源码与实测共同解释旧neutral-first-step结果，**不需要为此乱改内核驱动**；没有抓取内核私有frequency table，不能扩大为所有LUT/boost配置都已验收。

8成员RAM证据包 `artifacts/N21-THERMAL-SYSTEM-R1-20261005/evidence.tar.gz` SHA256 `2c0fc71dc4ce6202887e376b474d935da62bab1b95eb64fe71a0c6db200d87c7`，手机/主机一致，白名单、安全解包、boot ID、UFS非时间计数、dmesg检查通过，结果 `CPU4_LIVE_VALIDATION.json`。

## 在 Arch/systemd 中应用配置

先导出RAM证据，再按原已审N5C控制器完成 RO NFS root、PID1 bash、RAM stage/setup、systemd minimal target。N21变体是实验DT，不替换N5C权威基础镜像。rootfs仍只读，配置/脚本/unit只在 `/run`。

通用实现 `tools/runtime/thermalctl.sh`，设备profile `boards/polaris/thermal.profile`。脚本按zone/type发现CPU和两级passive trip；critical110°C只核对不写，内核只读hysteresis不开放。界面可见性是独立数据，不关闭thermal core。共享operation.lock在读配置前获取；错误或signal可回滚配置和passive阈值，host10项行为验证在N20已通过。本轮使用相同脚本SHA256 `6b19dc4d52bf527446b669e288d5c832e76f5a64f7370563055dd401c6cfc0fe`，没有修改温控实现。

首次测试unit被N5C屏蔽的 `sysinit.target` 阻止，发生在ExecStart之前。保留R1与失败日志；R2仅在RAM测试unit加入 `DefaultDependencies=no` 适配已验收minimal baseline。没有解除N5C系统mask、没有修改冻结rootfs。产品unit仍需正常启动排序/晚出现zone方案，本轮不把RAM适配直接当成完整发行版启动服务。

实际 service `n21-thermal-policy.service`：active/exited、Result=success、ExecMainStatus=0。测试顺序：show→set70/80→restart→8区读回70/80且controls_visible=1→hide→reload→8区仍70/80且flag0→profile kernel→reload→8区90/95且flag0。Critical始终110°C，结束两个cooler0、policy上限恢复，N5C block-check全零增量，failed units为空。N5C没有journald存储，journal为空属于可见性限制；串口、unit属性与sysfs读回保留。

18成员system证据包 `system-evidence.tar.gz` SHA256 `b73c1c074e162f18e3c379f04b4b6a946ab0b8dbf106eaca598ef113bafae2be`，安全校验解包到 `system-evidence/`，结果 `SYSTEM_POLICY_LIVE_VALIDATION.json`。与早期RAM dmesg规范化比较无新增fatal，UFS非时间计数无变化。

## 当前运行时用法

仅当前RAM会话的路径，非持久安装：

```sh
export THERMAL_BOARD_PROFILE=/run/n21-system/thermal.profile
export THERMAL_STATE_DIR=/run/n21-system/config
sh /run/n21-system/thermalctl.sh status
sh /run/n21-system/thermalctl.sh show
sh /run/n21-system/thermalctl.sh set 70 80
sh /run/n21-system/thermalctl.sh hide
sh /run/n21-system/thermalctl.sh profile kernel
systemctl reload n21-thermal-policy.service
```

`set`/`profile`直接应用；手动编辑同目录的`thermal.conf`后需`apply`或service reload，不是后台自动监听。show/hide只更改未来UI读取的flag，**实际图形控件尚未实现**。服务restart能重用同boot配置，但没有跨boot持久化；不能把手机RAM文件当成已安装到UFS。

默认kernel90/95°C、balanced70/80°C、cool65/75°C；自定义start55–90°C、upper至95°C并至少比start高2°C。范围是当前设备工程护栏，不是用户舒适温度/功耗/性能的标定。移植时需新device profile并重复zone/trip/cooling/反馈验收，而不是直接照抄阈值。

## 结束状态与后续

设备仍在本boot的Arch/systemd，RAM温控unit active/exited，配置kernel、控件flag隐藏、coolers0。没有flash/erase/format/EDL/内部存储持久写入。N20归档及失败结果冻结不动，N21资料在独立目录。

尚未完成：真实负载/温控校准/功耗、GPU热反馈新测试、图形设置控件、非管理员授权接口、持久配置、完整图形/BT/音频suspend，及所有异常路径。FEX双架构CPU与childexec已在N20通过；下一阶段是FEX guest Vulkan→native Turnip→图形输出，再Steam/Proton，均不能由本轮thermal PASS推断。
