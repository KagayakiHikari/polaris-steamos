# N20 暂停点：电源、FEX、可配置温控

> 后续状态更新（2026-10-05）：用户确认手机已进入Fastboot，并要求“收尾后继续推进”。以下暂停记录保留为历史。22成员归档的安全解包、boot ID、策略读回、恢复状态及UFS/dmesg校验已通过，详见文末收尾更新；恢复实验必须使用新阶段证据目录，不能覆盖本轮冻结文件。

用户于2026-10-05明确要求立即暂停项目。停止所有测试、构建和设备操作；本文件仅记录暂停状态，不执行新的验收。三个 Luna 子代理均已停止/完成。没有定时继续任务。

## 已完成实测

- 两个独立 RAM boot 的 RTC +45秒 alarm / s2idle 返回、成功计数增1、失败计数不增、USB恢复。第二boot使用FG-only DT，并非相同镜像复现。第一次用户确认控制台恢复；第二次未独立询问屏幕。完整图形/蓝牙/音频会话恢复与功耗未验收。
- FG-only boot `00000000-0000-4000-8000-00000000000c`：13次/60.25秒电池遥测，恢复后仍可读。SOC准确性、继承的PMIC充电状态与充电控制未验收。
- 同boot Arch RO NFS/systemd：FEX x86_64/i386 static、dynamic guest libc、FEXBash guest child exec均RC=0，无binfmt注册。详情 `N20_FEX_TARGET_RESULT_20261004.md`。
- thermal-only boot `00000000-0000-4000-8000-000000000021`：8 CPU热区共16个passive cooling映射出现，GPU原绑定保留。CPU0合成92°C请求使state0→1、上限1766400→1689600kHz，撤销后恢复。CPU4 state0→1，但上限2649600kHz未降，严格frequency gate失败；撤销后state0恢复。不能宣布大核可见限频完成。boost/table解释仅候选，根因待后续。
- 新运行时 `thermalctl` 接口真机读取、show/hide及配置应用通过：8 CPU区90/95°C→70/80°C，隐藏时仍保留70/80°C，91/99°C被拒，再恢复90/95°C。Critical始终110°C；hysteresis在本内核只读，未写入。这里只开放passive温度阈值，并未实现任意风扇/电压/功耗算法。

## 用户态实现与审查

`tools/runtime/thermalctl.sh`，`boards/polaris/thermal.profile`，`tools/runtime/steamos-thermal-policy.service`，`tools/runtime/test_thermalctl.py`。通用代码按热区/trip type定位，设备范围与热区名单分离。CLI：`status`、`show`、`hide`、`profile kernel|balanced|cool`、`set START_C UPPER_C`、`apply`。默认controls_visible=0。

显示/隐藏为后续UI消费的配置状态，**实际Quick Settings/图形控件尚未接入**。修改阈值立即作用于内核thermal core，内核原cooling/critical逻辑独立运行；不直接写cur_state/scaling_max_freq。当前config在RAM `/run/n20/runtime-policy/thermal.conf`，不具备重启持久化。systemd unit仅模板，未部署或启动验收；未来需可写配置层与晚出现热区的启动策略。

Luna静态审查指出配置并发覆盖与commit时信号回滚缺口；root已修正为配置读取前统一operation.lock，异常回滚恢复配置和sysfs并读回。主机10项行为检查通过，包含锁阻止多writer、config rename之后注入TERM并验证完整回滚。不是对真实设备异常路径的验收。真机仅正常apply/restore。

真机R2脚本冻结SHA256 `6b19dc4d52bf527446b669e288d5c832e76f5a64f7370563055dd401c6cfc0fe`，profile SHA256 `7dfc72122b0bbf049088b6a74417bc38a50269c3ae424170d1fb3c2e244e6003`；手机装载前哈希核对成功。早期R1已审查后修订，并保留原副本，不能将R1当最终实现。

## 证据与暂停时设备

主目录 `artifacts/N20-POWER-COMPAT-R1-20261004`。此前power/FG归档已做白名单、路径、boot ID、日志、UFS非时间计数检查，详见 `N20_POWER_COMPAT_PROGRESS_20261004.md`。

最新 `thermal-runtime-evidence.tar.gz` 已收至主机，手机/主机SHA256一致：`8ab2e914766baec857e5dde801f5ba638cb337b6339fd18fb8fd170bd21048ab`。包含thermal日志/快照与runtime配置等22个预期普通文件；**尚未逐成员安全校验、解包、最终UFS/dmesg差分验收和manifest收口**。用户要求立即暂停，因此不继续这些检查，恢复后先做。

串口日志 `thermal-cold-check.log`、`thermal-emul-result.log`、`thermal-cpu4-result.log`、`runtime-visibility-test.log`、`runtime-policy-test.log`已保存。CPU4外层.rc缺失：异步group继承set-e后，失败脚本使echo状态未执行；内部run.log记录exit=1/restore成功，不能把外层缺标记当成功或硬件重启。

最后确认设备仍在thermal-only RAM救援boot，无Arch switch_root；最后主动记录的策略为kernel90/95°C、controls隐藏、critical110°C。没有flash/erase/format/EDL/UFS持久写入。D004会由原监督器超时返回D001；暂停后不得据COM端口推断重启，更不得继续探测设备。

## 主机遗留与恢复顺序

先前FEX guest只读bind仍在WSL冻结Arch root原有 `/mnt` 上，临时child export fsid732；父export保持原值。WSL keepalive可能仍运行。暂停时未改变它们，避免增加操作。恢复后先只读盘点并决定复用/卸载，不能盲目重跑create-only脚本。Steam launcher签名链和bootstrap准备完成，未运行；Proton未运行。禁止单独插入与CONFIG_BINFMT_MISC=n内核布局不匹配的外部binfmt模块。

恢复优先：校验最新thermal归档→核实暂停状态/主机服务→收口本轮文档与manifest→按用户选择复核CPU4热QoS或继续FEX Vulkan/Steam。启动图形会话前仍需原GPU固件/runtime闭包，不可由当前救援boot缺固件日志推断已验收GPU退化。全历史文档补充审查尚未在本次完成；三主线文件已有FG/FEX增量，但尚未合并本文件的最终thermal暂停结果。

## 2026-10-05 主机端收尾更新

`validate-thermal-runtime.py` 在不访问手机的条件下完成22个成员的唯一白名单、普通文件、大小与路径安全检查；安全解包到 `thermal-runtime-evidence/`。结果 `THERMAL_RUNTIME_LIVE_VALIDATION.json`。archive hash、最终boot ID、R2脚本/profile哈希一致。8区balanced/hidden/final读回匹配，critical110°C，最终两个cooler均0，policy上限1766400/2649600kHz。UFS六设备17项统计前后全部相同，新增dmesg无Oops/BUG/Call trace/SError/panic。已保存的CPU4失败仍保留，不改成PASS。

三主线文件追加本轮thermal边界与暂停/恢复记录；完成阶段校验清单。清单冻结本轮成果，不代表全历史文档审查完成，也不代表完整温控/Steam/Proton验收。当前设备状态由用户最新反馈为Fastboot，未由主机重新探测；下一阶段可按授权进行新artifact review与RAM boot。
