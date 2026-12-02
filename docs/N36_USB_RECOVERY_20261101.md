# N36 USB失联后的恢复与新启动

日期：2026-11-01，Asia/Shanghai。对应 `artifacts/N36-USB-RECOVERY-R1-20261101/`。

用户确认失联时仍是绿色文字/Linux控制台，重插后电脑报USB描述符失败Code43。单独重启Windows失败节点不足以恢复；没有重启USB控制器、卸载驱动或操作手机分区。用户随后手动进入Fastboot，电脑识别序列273fa6ad。只能确认引导程序下链路恢复，不能据此证明旧Linux内核崩溃、温度导致断线、线缆正常或硬件永久故障。

## 本次完成

- 严格核对原冻结镜像14512128字节、SHA256 `127e2413cef6a4a14eea07b306ce579e62116f2a4f2eabf90745917c42d34379`，一次 `fastboot boot` 成功，没有flash/erase/format/EDL/GPT/锁状态修改。
- 新boot ID `00000000-0000-4000-8000-000000000003`。D001 COM3命令与UDC configured通过；原D004转换通过，COM16和RNDIS恢复。Windows192.168.7.1、phone192.168.7.2双向通信通过。
- N33冻结bootstrap控制器逐个按INPUT_SHA256SUMS验证后复用。WSL IP172.24.81.218、NFSD8、NFSv4.1、父fsid0 RO与Windows实际2049监听/映射gate通过；首次RO NFS mount成功。switch_root、Arch、N5C minimal target/systemd PID1、shell与failed0通过。
- 初始UFS block检查read/write/discard delta均0。没有新设备存储操作。
- 原FG模块一次加载，archive/module SHA核对，DT charger保持disabled。采样SOC99%、电池35.5°C、23热区最高41.8°C；后续最高41.1°C。读数不是外部功率校准，也不是旁路供电证明。
- 原CPU最大频率1766400/2649600回读正确。救援至systemd恢复过程USB保持可用。

`health-1.log`、`export.log`、`rescue-check-1.log`、`d004-check-1.log`及bootstrap的逐步capture保留实际结果。恢复证据包SHA256 `1e0b32f1c6a007ea9d476b8f55161dd707a2a2e5974f3af937b415ededbee2b1` 已复制到Windows，6个目录/普通文件通过唯一相对路径/类型检查后解包到`device-evidence/`。

## 不能扩充的结论

重启前R9/R10完整RAM日志未取回，用户进入Fastboot后已丢失，不能补写其最终退出/恢复成功。N36原Windows归档、R9串口恢复0记录、R10最后采样48.8°C与服务端公共启动日志仍保留。

本次内核日志含 `cleanup_irq` / `bad_chained_irq` 的PMIC诊断输出；旧N33证据也有相同类型。保存当前完整日志及interrupts，不把字符串本身当作新Oops或USB失联根因。FG伴随 `Failed to get charger supply: -2` 与禁用charger的既有边界一致，不代表扬声器或充电管理通过。

恢复脚本曾用未设置的PowerShell LASTEXITCODE误挡在NFS发送前：实际JSON gate是passed=true。随后按结构化passed检查才发送首次mount，没有设备NFS失败或挂载重试。

## R11准备与范围

按原始字节恢复FEX最小runtime、N34 R4 data-and-socket manifest、graphics provider、N6三份固件和N36精确X11授权helper；41条目、12953600字节的恢复包SHA256 `3d7d53b6e34e8abc4fc9bf1f4e342c0ac4b8ea1659f224d3735c2389eef3e431`。新RAM路径与原测试契约一致，HOST guest/graphics/Steam HOME导出源不变，native PV prefix不变。

R11保留R10功能配置：UID1000、私有session D-Bus、native PV、同字节RAM Steamrt3c、652800/825600临时cap、50°C/40°C停止门、explicit-sync兼容开关和无账号诊断专用 `-no-cef-sandbox`。后者仍是安全债，不允许据此宣称生产配置安全或要求用户登录。方向保持1080×2160以避免同时修改运行环境与几何。

只增加证据采集：每10秒把脱敏kernel末尾、UDC/频率/温度摘要、launcher末尾写入HOST新建private UID1000目录。无输入、账号、环境或cache采集；与测试同cgroup并有循环上限。采集开销可能影响时序，因此新启动是复现/就绪验证，不是与R10的严格单变量延迟证明。

准备脚本适配编号时误将HOST已存在的`runtime-r9.tar`改成不存在的`runtime-r11.tar`，在cp阶段失败，caps恢复正确，Steam尚未启动。失败脚本和状态保留；只改回原归档来源，移走失败state、确认RAM目标为空后rmdir，再重试准备。没有覆盖既有实验数据。

## R11实际结果与最终状态

R11已执行，**温度保护停止，Steam UI未通过**。主机流第一份快照UTC07:19:21（本地15:19:21）、boot uptime796.16；guard共228次采样，最后uptime920.43、thermal_zone6/cluster1=50500m°C、电池36.3°C、SOC99%。临时caps均有回读。默认50°C门没有放宽，软件采样仍有超越门限的可能，不能声称50°C硬封顶。

本轮console新时间段停在UTC07:20:37–38的安装/可执行校验及Show window；WebHelper专用累计日志末尾仍为旧R10的06:44:21，不是新R11 CEF执行证据。本轮不能用于判断RAM运行环境是否已解决WebHelper内部等待期限，也没有新原生UI成功证据。

主进程ExecMainStatus81、failed结果先保存，再核对固件空值、render600:0:0、CPU1766400/2649600、无Gamescope/FEX残留，最后只reset本轮已保存的failed单元。最终failed0、UDC configured、fb0 blank0、vtcon1 bind1、最高热区42.1°C、电池36.0°C。恢复程序0；本次尚未要求用户重新确认实体绿色文字，不扩充正常退出或跨boot恢复的验收。

完整R11证据包SHA256 `82c50b373ddd72d89f1362d1a1bfc503c4e2e0c3849b4b0275d15ee02c1620d1`，46个唯一目录/普通文件安全验证后解包。HOST流38个文件也复制到Windows，覆盖0–12次；采集设计确实工作。详见 `R11_CASE_SUMMARY.json`、`R11_EXPORT_VERIFICATION.json` 与 `final-health.log`。这轮USB保持可用，不能据此写成旧Code43永久修复。

## 独立的HOST WSL通道事件

一次新WSL命令连接返回 `Wsl/Service/WSAETIMEDOUT`；此时手机COM16可用，后端192.0.2.1:2049 TCP仍可连接。随后 `wsl --exec /bin/true`、ls、Python验证与dmesg采集成功，**只证明当前命令入口恢复，不是永久修复**。没有重启WSL、改版本、drop_caches、compaction或改永久内存设置。

WSL内核实证在uptime38073.499报告order7连续页申请失败，调用链含`vmbus_alloc_ring`/`hvs_probe`，随后38103.662出现vsock accept超时。支持“HOST内存碎片/通道分配与此次新连接超时相关”的分类，尚不能宣称最终根因。保存于 `HOST_WSL_RECENT_KERNEL.txt`。微软仓库存在相近的新session失败报告，但他人报告不等于本机根因：[WSL issue42029](https://github.com/microsoft/WSL/issues/42029)。内核的[compact_memory接口](https://docs.kernel.org/admin-guide/sysctl/vm.html#compact-memory)仅作为后续候选参考，本次未执行。

## 下一步

后续用户进一步明确所有普通测试默认原内核温控。下述LITTLE-only实验计划因此取消为默认项，不自动执行；已实际进行默认配置R12及新的USB-only分层测量，当前状态见[后续交接](N36_DEFAULT_THERMAL_USB_DIAGNOSTIC_20261101.md)。

已请求确认手机保护壳/摆放条件，在通风硬桌面上继续；重复触发保护后不无条件重跑同一负载。下一单变量候选为只限制compositor CPU affinity到LITTLE，保持现有频率cap/安全门/图形配置，观察能否减少cluster1持续负载；必须记录实际CPU分布与相同散热条件。不得同时修改屏幕方向、CEF参数或runtime版本。

USB恢复不等于Steam Client完成；WebHelper可用界面、横屏逻辑尺寸、正常退出与可见fbcon仍需验收。待可用界面后才处理后续Steam Input/Proton/Touhou，仍不进行账号操作。
