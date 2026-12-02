# N33：i386 Vulkan枚举与A630计算执行交接

日期：2026-11-01。项目：Mi MIX 2S / polaris / SDM845 / A630。

## 结论与验收范围

**本轮新增：单启动下，非root FEX i386程序加载guest Turnip，识别A630，并完成真实Vulkan compute提交、fence等待和256项正确回读。**

compute通过使用临时BIG最大频率902400 kHz；LITTLE维持1766400 kHz。该配置只用于本次实验，完成后BIG恢复2649600 kHz。用户随后明确默认继续原温控/动态调频，见[默认策略](DEFAULT_POLICY.md)。没有发布低温性能模式。

尚未验证：i386窗口/WSI、完整SRT4/FEX交接、Steam UI、Steam Input、Proton/Touhou、游戏声音或长期游戏温控。没有新增跨启动复现。先前x86_64 Vulkan上屏结果仍有效，不能代替本轮i386范围或游戏验收。

## 启动、供电与输入身份

- 一次RAM boot，未flash/erase/format/GPT/EDL/锁状态/持久写手机分区。
- 镜像14512128 bytes，SHA256 `127e2413cef6a4a14eea07b306ce579e62116f2a4f2eabf90745917c42d34379`，沿用thermal/FG冻结镜像；内核 `7.1.0-rc1-sdm845-g85f1df2a4ec7`。
- boot ID `00000000-0000-4000-8000-00000000002c`。D001→D004、RNDIS、一次NFS root mount、switch_root、Arch与最小systemd通过。
- Windows实际listener门先阻止挂载；Root仅重建原192.168.7.1:2049→192.0.2.1:2049条目，复核通过后才发首次挂载。原false与后续true记录保留，没有阻塞挂载重试。
- WSL重启后恢复原源的guest RO子导出732、host HOME RW734；父NFS root保持RO。
- 已验收FG模块一次加载。初始SOC35%、电池32°C、最高38.1°C、23热区，满足25%/45°C/39°C门。结束SOC40%、电池33.3°C，读数未经外部校准，变化不等于充电效率或旁路证明。

FEX复用N20签名来源2609.1-1~n的最小包，SHA256 `ba7a3a89365320c43bf9087a87cb4d68b0c30f7915edcb0b1f275bc738910d29`。新RAM目录 `/run/n33/fex`，只读guest `/run/n33-guest`，空白UID1000 HOME/配置/缓存 `/run/n33/user`。仅为case临时开放render组访问，card0未修改。

## 实验顺序：成功与失败全部保留

| Case | 结果 | 关键证据 |
|---|---|---|
| enum-r1 | RC1，恢复0 | i386 loader/ICD确实加载；GPU ID查询失败，kernel首次报a630_sqe.fw ENOENT |
| enum-r2 | RC0，恢复0 | 只补齐同字节固件可见性；识别Turnip A630、vendor0x5143、device0x6030002、API1.3.354 |
| compute-r1 | RC80，恢复0 | guard终止；旧逻辑提前返回，触发值未记录，不能据最后41.8°C推断实际峰值 |
| compute-r2 | RC80，恢复0 | 仅修复raw记录，捕获CPU5/thermal_zone8=58200m°C；停止原因为SoC温度 |
| compute-r3 | RC0，恢复0 | 同guard/程序，仅降低BIG上限至902400；256项输出全部正确，记录最高44.1°C |

时间跨度按guard样本而非程序准确耗时：enum-r2 0.78秒，compute-r3 3.14秒、11个完整样本。采样不覆盖每个瞬时值，不能描述为硬件绝对峰值限制。

R1固件缺失是新会话运行时闭包缺项，不是本轮证实的32位ioctl兼容故障。RAM固件复用N6已验收文件：SQE SHA `1c21b527d9183487cc550dabbb3f43e555df5a977a461934fc61f0635a9aa90c`，GMU SHA `da8d9b1b1f5c1a0b311f32567093b4828f3c80031dd8435f91ac13c664e173a6`，ZAP SHA `c0a830808c7ae886e5a5b6dec48afb9c9805d0579d9cac498ebc36b8b06bedde`。文件放 `/run/n33/firmware`，仅case期间设置firmware_class.path，退出逐字节恢复原空路径。无驱动卸载/rebind或内核修改。

## i386程序与真实GPU证据

枚举程序SHA `8601316f9aef25f562b92acd9014d6530f8eafe1c9a8216e91fb9100ec8ec77d`。

compute使用原N7b C和SPIR-V字节，编译目标改为i386：

- C SHA `8268eeaf208286a3c525d397d39ed3b69230bb07cc2ec2d44980d1377c0ac76c`。
- SPIR-V SHA `63815d041109736b4d3ccbc97e6be01201f715bd64236c24a95e80a8734e3382`，1052 bytes。
- binary SHA `9eec11fb4dbe918a3c068d73fd9d159ac183917c6d9548a9eae2698777260fae`；ELF32/i386 PIE，解释器/lib/ld-linux.so.2，NEEDED libvulkan.so.1和libc.so.6，GLIBC2.34，无RPATH/RUNPATH。
- 原N31私有sysroot保留；首次缺linux/errno.h的失败保留。重建仅增加现有host Linux UAPI headers的只读fallback，记录linux-libc-dev 6.8.0-147.147和实际header依赖；无包安装/旧sysroot修改/主机probe执行。

实际guest驱动为 **Mesa26.1.6 kisak-mesa PPA / Turnip**，loader1.3.275，physical API1.3.354；不要与此前ARM64原生Mesa26.2.3混淆。maps含 `/usr/lib/i386-linux-gnu/libvulkan_freedreno.so` 和i386 loader；不是native Vulkan thunk验收。

输出：logical device/pipeline创建、QUEUE_SUBMIT=PASS、fence=SIGNALED、READBACK_COUNT=256、MISMATCHES=0，expected和observed FNV1a32均 `dec3c76f`。算法为 `i*3+7`，不是仅NOP或枚举。没有实际绘图/显示窗口。

## 温控、频率与恢复边界

新负载门25%/45°C/39°C，运行停止50°C/40°C未放宽。C2在一次读取时已到58.2°C，说明软件轮询不是50°C硬封顶；C1记录缺口也不能被后续结果抹去。guard v2先记录raw，再判断，写明读错误/非法值/热区数量变化/阈值原因；主机有效、SoC50000、电池400三项合成检查通过。

C3唯一性能设置变化是BIG最大频率，原始/应用/恢复均有读回：2649600→902400→2649600。没有改LITTLE上限、minfreq、boost、governor或GPU频率。相比C2的顺序/缓存状态也不同，不能把全部温差严格归因一个频率设置，更不能推算长期游戏帧率。

用户本轮反馈“机身一点都不热”。这作为独立触感观察记录；没有外部温度计、环境或表面温度校准。芯片热区/电池/外壳不是同一个量。

全部case使用独立oneshot systemd生命周期，15秒程序超时、35秒unit时限、control-group清理和ExecStopPost恢复。最终renderD128恢复root:root0600，firmware路径逐字节一致；无FEX/GPU客户端残留。三项本轮预期失败unit状态保存后才按名称reset-failed，最终NFailedUnits=0。block-check在本启动相应统计区间的sda–sdf读写/discard增量均0，不代表所有底层控制请求均已测量。

## 主机工具与源码准备

新增 `tools/host/audit_graphics_provider.py`：只读sysroot布局、双架构解释器/loader/驱动、递归DT_NEEDED审查，readelf不执行guest ELF。CLI支持 `--driver-soname`，默认Freedreno，避免把设备驱动名固化成所有设备共用规则。5项测试通过，v1/v2/v3结果分别保留；v3静态ready，0 blockers。lib32/libx32悬空仅warning，不无依据当作强制缺项。cache只确认存在未解码，常规目录闭包不替代实际loader/provider/容器验收。

FEX源码映射另存 `fex-source-mapping/REPORT.md`：Launchpad确认历史source包版本，官方FEX-2609.1 tag对应commit `9fbdc00bd6401aff3b32d79e78ff98b8a13e4dcf`；历史.dsc已404，包→commit对应仍UNKNOWN。不能混配helpers并宣称ABI闭合。匹配版本Valve协议源码已由N32取得，不再将其视作只有候选链接。

## 证据与后续工程师入口

目录 `artifacts/N33-RESUME-R1-20261101`。主证据 `evidence.tar` 1341440 bytes，SHA256 `4ec76e2fe8081f3773bae9562ac569f4e3422142fbb0bab3477a7277f23aded8`；手机原包、UID1000 HOME副本和Windows副本一致。119成员通过路径/类型/重复/文件目录冲突和体积检查，新目录 `device-evidence`安全解包。

`device-analysis.json` 是逐case统计；`evidence-verification.json` 是归档审核。输入、review、传输hash、controller与原始失败日志均保留。大运行库、用户cache和probe/firmware payload未纳入主日志tar，其身份由runtime-inputs.sha256、HOST构建/固件记录追溯。

主日志导出前观察为Linux/systemd会话，SOC40%、电池33.3°C、最高39.1°C。用户要求默认保持原温控后，另做只读验收：8个CPU热区均90/95/110°C，两簇schedutil、原上限1766400/2649600 kHz；该次SOC42%、电池33.5°C，零失败unit。附加证据在host的default-policy-readback.log，未改写已冻结主tar。串口关闭，NFS依赖保留，无自动下一次负载。物理状态变化后需重新确认。

建议下一批次：

1. 以本轮同源包、新启动、临时BIG902400设置独立复现i386compute并恢复；记录单启动范围与原默认配置的区别。
2. HOST为SRT4准备版本一致的FEX Steam候选。若历史PPA源码映射无法恢复，应构建完整一致的新候选并回归，不混入未证实兼容的helpers。
3. Steam UI沿既有x86_64图形链独立诊断，低温实验设置按case审查，不改用户默认。i386窗口/Proton游戏仍需后续独立门。

本轮不提高整体完成百分比；可以更新的能力是“i386 Vulkan枚举/短时GPU计算回读——单启动scoped PASS”。
