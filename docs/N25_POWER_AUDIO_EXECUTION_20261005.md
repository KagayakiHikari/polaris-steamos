# N25 电源、插电保电与音频执行记录

日期：2026-10-05，Asia/Shanghai。用户授权：完成规划路线前七项。本文为进行中记录，不是七项完成声明。

## 执行顺序与门槛

1. 当前 Steam 与电源实验证据收尾。
2. PMI8998 charger 基础：最小 DT/模块依赖/初始化审查，RAM-only probe，验证输入和充电状态。
3. 独立充电控制：采用树内标准 charge_behaviour auto/inhibit-charge 能力；不可用 USB input_suspend 代替。
4. 插电保电实测：允许/禁止充电对照，外部输入保留，独立 USB 测量，电池电流与负载变化。
5. 通用保电策略：默认关闭、可配置电量窗口、异常撤销限制，界面可见性与策略分离。
6. 电源收尾：真实负载温控、RTC、RAM root 基础再到完整会话 suspend/resume，唤醒后恢复策略。
7. 音频：ADSP/transport/machine/backend/amp 到物理扬声器。既有 WCD 注册不等于扬声器路线完成。

根代理负责架构与设备执行。两名已获授权 Luna 分别做 host-only charger 和 audio 审查，不操作手机/NFS/串口。不刷写、不碰 UFS；保留冻结历史产物。

## 第1项：当前 checkpoint

boot ID：00000000-0000-4000-8000-00000000000e。沿用冻结 N20 FG+CPU cooling-map RAM image，SHA256 127e2413cef6a4a14eea07b306ce579e62116f2a4f2eabf90745917c42d34379。

证据目录：artifacts/N25-POWER-STEAM-R1-20261005。

- phone-evidence-checkpoint.tar.gz：SHA256 2829152c17034972b93c5957bab7eb30cc342948908359782264513d2aab9af1。设备与主机一致；95 个普通文件均在 run/n25/ 内，无路径穿越、链接或设备条目；验证后解包到 checkpoint-extracted。
- Steam R5 在 10:54:31 UTC 记录 Update complete, launching，bootstrap client RC=42；Gamescope 与 outer RC=0，日志有 FBCON_VISIBLE_RESTORE_RC0。没有 Steam UI、Steam Input、Proton 或游戏 PASS。这里 RC=42 只作为实际观测保留，未凭该值推断完整重启链正常。
- R4 的短时间预算发生 RC124，R5 扩大预算后完成 updater 安装；不能删除 R4 失败或将其写成 GPU 故障。
- R3→R4 的临时 hosts 映射后 manifest/download 开始工作，支持 resolver 为前置阻塞点；proxy URL 格式更改与先前 proxy 过期使旧对照不纯，尚未确认格式根因。
- 热策略真实图形负载：15 次采样，CPU7 达 76.2°C、CPU4 达 74.6°C，cpufreq-cpu4 cooling state 最高1。应用 thermal profile 为70/80，结束后恢复90/95，critical110未修改；graphic client/Gamescope/outer RC均0，monitor RC0。其余策略、长时间温控与功耗未验收。
- 电池采样59–60%、3.808095–3.995595V、37–38.3°C；current_now -625487到323730µA。正负符号及 PMIC 继承充电状态尚未测量校准，不将这些读数直接写成净功耗或旁路效果。
- checkpoint systemd failed units 空。未加载 RTC/未做本 boot suspend。

## 当前保留的临时状态

Steam HOME 在 WSL private writable NFS child fsid733 /opt，UID1000，手机 /run/n25-user；原 N5C 父 rootfs RO。临时 /etc/hosts bind、Valve allowlist CONNECT proxy/Windows18892转发曾用于实验；必须在该实验结束后的收尾逐项撤销并验证，不得影响2049 NFS。软件 UTC 曾设置，硬件RTC未修改。

日志包不包含完整 Steam HOME、账号数据或键盘输入。后续 checkpoint 追加新证据，不能覆盖该包。

收尾复核：/etc/hosts bind 已卸载，与 hosts.before 字节比较成功；WSL18892监听自然超时后已不存在；Windows18892 portproxy及该实验专用防火墙规则已删除，只保留原2049 NFS映射。进程参数/名称复核未见 owned Steam/FEX/Gamescope/seatd；首次 pgrep -x 超15字符警告属于检查脚本限制，随后用 ps 实际复核，不能把首次零匹配当作通过证据。n25-thermal.service active(exited)，ExecStart/ExecReload成功，保留恢复后的 kernel profile。

UFS_CHECKPOINT_VALIDATION.json：sda–sdf 的 read/write/discard/flush 操作数、合并数和扇区数增量均0；不将时间计数纳入该判据。

## 插电保电当前边界

参考 POLARIS_BYPASS_CHARGING_SOURCE_AUDIT_20261005.md。charger DT 当前 disabled，fuel-gauge 可读不等于 charger 控制已经工作。标准 auto/inhibit-charge 接口仅为待实现选择，尚未部署或真机验收。

独立控制 HOST 候选已生成并编译：artifacts/N25-CHARGE-BEHAVIOUR-HOST-R1-20261005。35 imports 与冻结 vmlinux exports 闭包通过，旧源/seed hash 保持；模块 SHA256 4715fdfbaf2742af17310a9d6989eacea03146954fbda64bb7f06c832e6ea327。详见其 ROOT_REVIEW.md。尚未部署；不得混入原版基础 probe。

音频找到 public Polaris-source TAS2559 uCDSP 候选，保存在 artifacts/N25-AUDIO-SPEAKER-PREP-R1-20261005；有固定仓库 commit、blob ID 与文件 SHA256，历史包装版本关系及本机适配尚未确认。继续进行静态格式/程序配置审查，尚未加载固件或开 PCM。

Steam 状态独立保留在 WSL host-candidates/n25-steam-r1，未删除更新包/HOME。手机 /run/n25-user 已卸载，fsid733临时 child export 已撤销，原 N5C rootfs /opt bind 已卸载；现有父RO fsid0与原guestRO fsid732保持。这样结束当前Steam实验拓扑，后续充电/音频实验不继承临时可写子导出。

Polaris OEM 参数补充：原厂三类电池 profile 的最高电压4.4V有来源支持，但温度分段FCC/FV/sw-JEITA并未由mainline probe复现。首轮改用 observe-only 候选，保留未知PMIC状态，避免原版probe启用充电/改变FV/FCC/禁watchdog。观察供电PASS不会被标为安全充电PASS。详细来源与最小候选建议见 artifacts/N25-CHARGER-BASE-R1-20261005/POWER_SOURCE_REVIEW.md。

通用保电策略原型已添加到 tools/runtime/charge_policy.py 与 boards/polaris/charge.profile.json；root最终复核19项host测试成功，Polaris默认disabled/capabilities_verified=false，无设备动作。详见 artifacts/N25-CHARGE-POLICY-HOST-R1-20261005/ROOT_VERIFICATION.md。第5项尚未真机完成，服务模板未部署，实际UI入口留后续产品阶段。

## 本轮主机端候选与真机门槛

充电观测镜像：artifacts/N25-CHARGER-OBSERVE-R1-20261005/root-boot/boot-n25-charger-observe-r1.img，SHA256 884810d3adec932f6a906e3d6f352a70b7cbe7c8b9089a8cfbf3a2704f597fdc，14512128字节。ROOT_BOOT_REVIEW.json 已逐节点/属性验证 DT 仅 charger status disabled→okay，kernel、ramdisk及reserved-memory保持。冻结ramdisk不含charger/RRADC模块，因此首轮必须停留在BusyBox RAM rescue；不得先switch_root而让Arch自动加载原始charger。

观测模块的符号闭包通过：qcom_smbx-r3 SHA256 2d22988d5baf8d6cfe3a4ca279e4feb04bedb306a0914eb71475dc66cdc53b5d，RRADC SHA256 03e6b35f82f30386b444e0872cae3be391b5f2771c71c68cedb2e833dac63679。观测charger不调用充电配置写入；RRADC电压转换会短暂修改ADC触发/连续转换寄存器，不能描述为全部寄存器只读。MODVERSIONS=n，静态符号闭包不替代实际加载验证。

root审查还发现执行脚本需纠正两个主机端假设：power_supply的driver/module/name文件通常不存在，应以模块symlink目标识别；冻结init对/run仅mkdir，不能假定其已有独立tmpfs。修改前版本保留，不带问题脚本进入设备。最终payload/脚本联合审查尚未完成，镜像单独审查通过不等于整项可执行或设备PASS。

音频TAS固件候选完成固定来源和容器结构审查，probe-only候选含禁止PCM启用、固件加载后静音回读门禁。TAS模块曾在MODPOST后遇到Kbuild目标规则失败，正在修复构建路径；保留首次失败，未替换音频core，也未进行任何扬声器播放。

当前第1项证据收尾完成；第2至7项仍按各自验收门槛推进。通用保电策略19项host测试通过，仅证明控制逻辑仿真；没有安装到设备，没有证明安全充电、实际旁路、完整会话休眠或扬声器出声。设备Fastboot枚举为空，下一次RAM boot等待人工进入Fastboot。USB功率计与充电器额定输出信息亦待用户提供。
## 充电观测 R1 真机结果与电脑重启后恢复

ROOT_ARTIFACT_REVIEW.json 联合审查通过后，RAM-only 启动镜像884810d3...597fdc，boot ID 00000000-0000-4000-8000-00000000000f。停留BusyBox rootfs，未switch_root。payload与脚本设备哈希一致，RRADC与observer各插入一次且RC0，observer RC0。

实际ONLINE=1、USB type SDP、STATUS=Charging，USB current_now=483471µA、voltage_now=4921875µV。IIO current raw105、scale4604.492187500µA/count，voltage raw252、scale19531.250000000µV/count，与整数换算完全一致。该点输入功率约2.38W，仅为手机ADC推算，不是独立仪表读数。未写充电配置、未改充电开关，原状态显示正在充电；不能据此判定安全充电保护或旁路。

phone-observe-evidence.tar.gz SHA256 5e4825c100c2d5c80f50e0ba51b77539e12d84aeb06a0deb9ce5feb2ee2e924a，设备/主机一致，解包路径安全验证完成。LIVE_VALIDATION.json 证明sda–sdf全部diskstat字段增量0。第2项输入遥测达到单次boot SCOPED PASS；独立停充仍未试验。

用户电脑重启后，WSL停止、USB重新出现COM3；只读复核boot ID未变，PID1=init、rootfs仍RAM，observer与RRADC仍加载，ONLINE1/Charging。未重启手机、未卸载驱动。用户无USB功率计：后续使用手机驱动遥测进行对照；没有主板独立USB端口传感器校准证据，绝对精度保留未验收。

音频host构建已修复：隔离build output缺少scripts/module.lds，使用已prepared N18同源生成脚本后完成Kbuild；冻结源/core/config/vmlinux未更改。TAS probe模块SHA256 adcb4deaaf7827703d01b8d2f0d8eeac7544f789bba1ae68428f6fa809be8f13，29imports静态闭包通过；MODVERSIONS关闭与实际结构ABI限制仍在。模块未部署，未播放。

下一候选N25-CHARGER-INHIBIT-R1-20261005沿用observer probe与DT，只增加标准charge_behaviour读回/停充接口；auto写入返回EPERM，只清CHARGING_ENABLE_CMD bit0，不触input_suspend/FV/FCC/JEITA。当前host KO SHA256 bc5a354027e9cb81ccdb385d9ea37a584a157e39f981074bfa6af5b54f0152ef，17imports闭包通过。该诊断接口不能作为双向控制生产接口，通用策略仍禁止启用；auto枚举仅用于读回既有状态，不意味着允许恢复充电。必须新RAM boot，不能替换当前observer。停充后本候选不恢复充电，退出/重启也不能自行假定PMIC enable复原，需在后续正常启动或独立恢复流程读回验证。
## 重启后继续：停充包审查与音频 gate 复核

停充执行包SHA256 ffe6036e516db4e2afb7c675b1b83f5306280dec1ce9d53049ce04ad83d8545b，script2959d778bb93e85512e92d2bfebe73ccf65026ddb6b3f7ad34f38596dea75bda。使用已验N20 FG测量模块44697a23...bc2e5，不改变FG DT。独立审查发现原脚本只确认即时inhibit回读而未要求后续每样本保持，已补充post-sample gate；旧脚本/包/哈希保存为before-postguard。ROOT_REVIEW.md限定host审查通过、尚未真机执行；WSL /bin/sh语法检查通过，WSL没有/bin/busybox，未伪称host BusyBox测试。设备端将先sh -n再执行。

独立音频审查确认DT旧节点变化仅i2c@894000启用并新增tas2559@4c，GPIO phandle0x6f为TLMM，reset14/25、IRQ24/30结构正确。但fw_ready异步回调在set_program或post-firmware mute失败后只写dev_err，不能用日志代替fail-closed gate。音频R1仍不部署，下一步在独立R2候选审查保持两amp reset及不可接受状态的处理；不改历史已编译R1。

电脑已启动WSL用于host打包，没有重建NFS/2049/keepalive：当前手机RAM rescue不依赖NFS。手机未被重启，COM3只读确认原boot身份。下一次不同充电模块要求人工Fastboot后新RAM启动，不运行rmmod替换observer。该请求仍待完成；七项总任务未完成。
## 新 RAM boot：停充门禁正确停止；继承状态与负载只读对照

boot 00000000-0000-4000-8000-000000000010，沿用已审镜像884810d3...597fdc，D001/D004/ACM/RNDIS通过，test-start日志验证包/脚本哈希及设备BusyBox sh -n。RRADC/inhibit-only charger/N20 FG均加载一次。脚本在INITIAL_NOT_AUTO_NO_WRITE停止RC1：CHARGING_ENABLE_CMD bit回读使charge_behaviour为auto [inhibit-charge]，charger STATUS Full，ONLINE1。未执行任何charge_behaviour写入，不尝试AUTO，不重试停充。

随后独立进行只读采样12次：FG电池电流 -1464至-976µA，平均-1342µA；USB电流313105至331523µA，平均320779µA；电池93%、37°C，电压约4.253V。只有命令bit读回，未证明charge-enable来源为软件控制，因此不能将其等同于完整硬件充电开关状态；下一候选必须读CHGR_CFG2控制来源并加入门禁，不改变其配置。

再单变量20秒单CPU busy loop只读负载对照：USB电流483471–488076µA；电池负电流幅值157714–175781µA（第一即时样本仍为idle），电压最低4200672µV。负载退出后电池-976µA/4248036µV、USB313105µA；电池温度最高37.3°C。timeout子进程RC143属预期到时TERM，外层观测RC0。支持电池随负载补充功率，不能据此验收主动停充或独立仪表精度。

FG状态根因：实际dmesg Failed to get charger supply:-2，FG缺power-supplies引用，chip->chg_psy=NULL，使用自身fallback。get_current对PMIC原始signed值取反，注释positive=charging；fallback却negative→Charging、positive→Discharging，内部不一致。charger.status=Full与battery.status=Charging来自两条独立路径，不能混为同一个真实充电状态。本轮没有改DT引用；独立两行fallback符号修正HOST候选正在N25-FG-STATUS-R1中构建，不改电流值/单位、SOC/温度。

phone-evidence.tar.gz SHA256799bfef9a246d5dcb3b982bec0ff09641ca187ad4304f1000a6311fd05fb6784，设备与主机一致、安全解包；LIVE_VALIDATION.json与LOAD_SAMPLE_SUMMARY.json保留失败、12次idle采样及负载逐点数据。两段sda–sdf六设备的全部diskstat字段均相同，无UFS读写。当前手机仍RAM rescue，模块保留，充电开关未由本实验更改。

音频R2静音失败处理进一步发现原async firmware callback与remove缺同步的生命周期风险。改进方向为probe-only同步固件加载、成功才注册codec、只读ready/failed门禁，避免把已bind设备当作固件/静音PASS；R3仍为HOST开发，不部署。
## FG 状态修正的下一轮单变量包已审

N25-FG-STATUS-R1-20261005仅交换STATUS fallback的两处正负比较，host KO SHA2569b49213978019f95e4109adea16457cfc600b061655fea42e84eadd8be982bb4，24imports闭包通过。ROOT_REVIEW.md限定host审查；pack SHA2560a5c7bd608d2d51d7651aa1d9517147f9886feb003e50814ecae7895c5778ded。charger/RRADC模块保持e8d...boot的同一字节，boot image与DT保持。probe脚本不写charger属性，负载脚本要求至少一次current<-10000µA时STATUS=Discharging；10mA仅为测试避开idle噪声的门槛，不是driver新增deadband。

首build脚本CRLF影响其尾部ABI checker调用，模块本身编译已完成；LF规范后独立ABI检查通过，保留首失败。Root另一次PowerShell临时脚本编辑遇引号ParserError、无文件改动，改用apply_patch后syntax及包hash审查通过；不属于设备故障。

当前等待人工Fastboot以验证FG修正，不卸载当前已加载FG。与charger控制源门禁R2和音频同步firmware R3分开，避免同时改多个内核变量。
## FG 状态修正真机验收（负载放电路径限定）

新boot6dd1536b-2087-4d4d-8cc7-e51e5a666e1f，同镜像884810d3...597fdc，仅FG模块变为9b492139...be982bb4。包/脚本设备哈希通过，设备BusyBox sh -n通过，模块probe RC0。相同20秒单CPU负载中9个明确负电流点为-153808至-175781µA，全部STATUS=Discharging，外层RC0；停止负载后电流接近零，STATUS按负号仍Discharging（没有修改deadband）。充电开关未写。

phone-evidence.tar.gz SHA256d671cdd757fdf5bb41c460aff2cf8b0f8f378128f196415b141e75534f16fa15；设备/主机一致、安全解包。LIVE_VALIDATION.json：probe/load RC0，六UFS设备全部stat字段增量0，NEGATIVE_LOAD_STATUS_SCOPED_PASS。正电流Charging、严格零值、charger引用优先路径与跨boot复验尚未验证，不把这次limited PASS写为整个电源或旁路完成。

下一只读候选N25-CHARGER-INHIBIT-R2已由root复核：charger KO064dc23c61d24685b5b10299636a50dc66c3ce0aadb1d722215435f9445de397，18imports闭包通过。保持刚验FG修正与RRADC，probe只读取五个命名配置寄存器并记录完整rawsnapshot；CHGR_CFG2控制源/极性未写，不支持的软件模式必须返回EOPNOTSUPP。pack6989d3fd43263fae2e5895357e1ff44affbb85f2ac9f793b2de10fd12aed192e，ROOT_ARTIFACT_REVIEW.md审查通过，尚未加载。下一轮需人工Fastboot；目标是确定software control而非停充效果。
## CHGR_CFG2 控制来源已测：推翻“command0就是停充”假设

boot5d7ac056-ccaa-4cc5-9d58-b9dc48ab40f9，source gate R2 probe RC0，snapshot CHGR_CFG2=0xc3、CHARGING_ENABLE_CMD=0、FV=0x79、FCC=0x28、PRE=0x06。bit7+6为硬件来源/低有效，不是已验证的软件active-high来源，因此charge_behaviour读返回EOPNOTSUPP（cat RC1）。该错误是正确门禁行为，不是probe失败。ONLINE1/SDP/Full，USB326918µA/4941406µV；全程没有charger写入。

Qualcomm primary source明确clear source+polarity bits配置软件active-high。当前实测推翻R1未检查来源时把command0解释为停充状态的假设：旧getter只读软件命令位，与HW控制实际充电不是等价关系。R1 ROOT_REVIEW追加superseded/no-control-deployment说明；旧失败/数据不删除。R2仅配置来源观测SCOPED PASS，控制转换仍未试验。

完整证据phone-evidence-complete.tar.gz SHAb74b8b4a678f109bb88b643625ba85d352800732084074e513c23deae86c5546，设备/主机一致，安全解包，sda–sdf从probe前到完整收尾的所有diskstat字段增量0。首readback脚本在创建目录之前重定向导致目录不存在；首tar流水线缺pipefail生成不完整archive，日志/包保留，明确不用于完整验收。修正为先mkdir、逐属性记录预期read error、先完整tar文件后gzip，第二包完整；这是采集脚本缺陷，不属于硬件根因。

下一R3 host候选要求默认不修改模式；仅显式诊断参数加INHIBIT调用，并且HW source/polarity=c0、CMDbit0=0时，才能只clearCFG2两个source/polarity位，USB/FV/FCC/PRE及其余CFG位保留。写后必须读回完整五寄存器，失败要保留“可能已经改变状态”而非假称无写入；不启充、不回到HW、不AUTO。当前仍host开发，必须独立review及新RAM启动。通用policy仍禁用。
## R3 单次控制来源转换测试包已冻结（未运行）

Root已完整审查R2→R3源码差异与one-shot脚本。模块39898ac1af02dc5778c8ade1a94e56f5847d713b334efdf7900c7c8d774c2ae8，19 imports闭包通过；FG9b492139...与RRADC03e6b35...保持。显式allow_hw_to_sw_inhibit=1仅允许CMDbit0已清零时从CFG2 c3改为03，写后五寄存器精确核对；AUTO始终禁止。probe无充电配置写。完整包ace1dbabbd6382e7d009430742990b72f6a54b546156d8f4efc4c2953ae6fc4f，ROOT_PAYLOAD_HASHES.json及ROOT_ARTIFACT_REVIEW.md可复核。

脚本要求新RAM rootfs boot、已完成probe、容量20–95%、电池10–40°C/3.0–4.4V、USB SDP在线；仅一次inhibit请求和12秒被动观测，无负载。验收限定控制来源转换/停充命令读回/USB输入保持；Full状态下不能证明主动充电被终止，也不能宣布实用旁路完成。写后配置可能跨RAM重启保留，必须明确记录终态，不把重启当作恢复。通用充电窗口策略继续禁用。

当前主机检测COM3、无Fastboot设备，需人工重新进入Fastboot；不卸载上一boot的R2模块。R3尚未部署、尚未发生充电配置写入。
## R3 真机通过：独立停充控制且 USB 输入保留（限定验收）

2026-10-05，新RAM boot 00000000-0000-4000-8000-000000000011，镜像884810d3...597fdc及包ace1dbab...ae6fc4f校验通过，BusyBox语法检查通过，probe RC0。插入参数allow_hw_to_sw_inhibit=1，probe仍无充电配置写；初始CFG2 c3/CMD00/FV79/FCC28/PRE06，容量92%、温度39.3°C、USB SDP在线，满足预先冻结门槛。

仅一次inhibit-charge请求成功（write RC0、script RC0）。完整pre/post snapshot证明CHGR_CFG2 c3→03，其余CFG2位保留；CMD00、FV79、FCC28、PRE06全字节未变。属性读回auto [inhibit-charge]。六次两秒间隔观测USB online均1、charger status均Not charging；USB电流313105–331523µA、电池电流-976至-1464µA，温度始终39.3°C。初始charger status Full，故不能把此轮写成“主动充电被终止”验收。

验收SOURCE_TO_SOFTWARE_INHIBIT_SCOPED_PASS：可以在保留USB输入的情况下选择软件来源并保持充电命令关闭。没有AUTO/启充/恢复/负载测试。实用旁路的高负载维持、绝对电流校准、原硬件来源恢复、安全充电启动、跨boot保持仍NOT VERIFIED，通用自动充电窗口策略继续禁用。

完整证据phone-evidence-complete.tar.gz SHA2563e1566090936d890738796dc0fe1eb6a9ebee17054b93f7b038810117a838be9，设备/主机匹配。validate-live.py安全解包并验证全部门槛，LIVE_VALIDATION.json记录六样本；probe前到最终归档，sda–sdf六设备所有diskstat字段相同。无flash/erase/format、没有UFS写入证据。

终态明确：手机当前为纯RAM救援、充电来源software、充电命令disabled，USB在线。该PMIC配置是否跨重启保留未知，不假设RAM重启自动恢复。后续先独立审查原来源恢复/安全充电合同，再决定低功耗与负载实验、充电窗口策略；音频R3仍host候选，未部署也未实际出声。
## 1–6 完整验收推进：负载揭示电脑 USB 供电不足

用户要求1–6全部完成；技术门槛继续以实测为准，不把已有scoped PASS扩大。Root保留ffbfbd19 boot和R3充电状态，仅改变负载。load-once.sh SHA5805d0f54c0124a3d69ba11a5a6a4facbd8c0c3e85c1424fbf14ea8cfe9d3424经host/device语法及hash审查：5点idle、10点单CPU busy loop、5点recovery，两秒间隔，USB在线/停充状态与温度电压门禁逐点检查，异常与正常结束都终止并回收worker；无charger setter。

实验outer RC0，child RC143为设计的TERM结束。温度始终38.3°C。Idle平均battery -1366.4µA（满足冻结mean<=10mA/allpoints<=30mA的近零软件遥测标准）；load平均-153368.5µA、最低-178710µA，USB平均467815.7µA，近零标准FAIL。Recovery第一点仍-183105µA，随后4点均-1464µA；整段recovery按预先标准仍FAIL，不排除首点以美化结果。当前电脑USB SDP不能在此CPU负载下达到电池不参与供电的目标，不应强行提高输入限流或宣称旁路整体PASS。

完整load-evidence.tar.gz SHA3f9cfc9b3a33a5e15d4ad443532666f9687c6e1fb0dc48b1e19d4fb1a1f012b4，phone/host匹配；validate-load.py安全解包核对20点及UFS全部字段不变，LOAD_VALIDATION.json为POWER_DEFICIT_OBSERVED_CPU_LOAD_BYPASS_NOT_PASS。终态保持inhibit，未尝试启充/恢复。已询问可用充电器标签以设计下一电源条件实验，目前没有切换电源。

并行host准备：充电保护/原来源恢复审查、策略异常时fail-closed与可配置CLI、完整会话RTC/suspend验收矩阵。它们不是实机通过；1–6尚未全部完成。下一先只读补齐JEITA/watchdog保护配置，不能依据AUTO可读直接放行启充或65–70%自动窗口。
## 只读保护配置候选 R4 冻结（实机未运行）

Root完成R4保护/输入固定寄存器读取审查，保持R3控制门禁及原镜像/FG/RRADC，只改变charger模块802b64bab9bd36039a26fc89ded61b303c9177c9e5dc1b9fd63504a810071e5d。19imports闭包及12项scope检查通过。新包2f0e94d5c0c673298b00a5d0cbd832a993d070058624839ee873c92bf84d2a18，参数默认false，probe-only脚本无setter。ROOT_ARTIFACT_REVIEW.md和ROOT_PAYLOAD_HASHES.json可复核。

目标是记录JEITA enable、watchdog、charge status、输入路径/ICL/APSD状态，补安全恢复合同证据；读取配置位不等于故障保护功能已验证。主机首py启动器缺失、source格式匹配脚本失败、CRLF build失败均保留；最终独立host候选构建成功，原输入校验不变。

需要人工新Fastboot以加载下一只读模块，不卸载当前R3。1–6仍进行中；电源条件问题也待用户回答。
## R4 真机保护/输入配置只读观测通过

2026-10-05 boot0635fb4d-3a82-4a25-ae1f-e0c1006f3e53，同镜像884810d3...、R4 charger802b64ba...、FG9b492139...、RRADC03e6b35...。host/device包与模块hash、BusyBox语法、probe全部通过；param allow_hw_to_sw_inhibit=N，本轮无setter/充电配置写入。

完整snapshot：CFG2=c3/CMD00/FV79/FCC28/PRE06；WD_CFG00/SNARL_BARK_BITE0c/STATUS1=46/STATUS2=80/JEITA_EN1f；POWER_PATH_STATUS(base+60b)=95/ICL_STATUS(base+607)=14/APSD_STATUS11/RESULT01。本次新RAM启动实际恢复了HW来源c3；这是一次观察，不可概括所有重启必然恢复。来源非software，charge_behaviour getter正确返回EOPNOTSUPP，USB ONLINE1/SDP/Full。电池92%、38.0°C、current-1464µA。

主证据phone-evidence-complete.tar.gz SHA939ca7ccfcb75d49458ab2a82e96842bdfdb9711a153377edb84ac68d6253032，phone/host匹配、安全解包。validate-live.py验证三组完整唯一日志、probeRC0、来源门禁及UFS sda–sdf全字段不变，LIVE_VALIDATION.json为READ_ONLY_PROTECTION_INPUT_OBSERVATION_SCOPED_PASS。charge_behaviour错误正文在serial日志，properties文件明确记录READ_RC1，未隐去错误。

复用现有FG标准属性、无模块变更/阈值写入：present1、Li-ion、temp380、temp_min0、temp_alert_min100、temp_alert_max450、temp_max600，均READ_RC0（temp及阈值单位0.1°C）。补充fg-thresholds-evidence.tar.gz SHA642083eda440857b7f57128a152099f4b106df288987ba250a26eac24da2ff97，phone/host匹配，标准阈值不代表所有独立SRAM/硬件保护参数已验证。

源码解码：FCC1A、PRE150mA、FV4.3875V、ICL500mA、JEITA五个enable位全开，watchdog配置disabled；这些是编码/配置证据，未证明analog cutoff/故障行为。OEM pack profile、补偿值与thermistor validity仍需补齐。来源和解释见N25_CHARGER_PROTECTION_R4_ANALYSIS_20261005.md，不启充、不部署自动策略。

下一候选只审查RRADC电池ID测量观测，利用现有ADC转换而非猜测FG SRAM地址；每轮只变一个模块。1–6还在推进，没有因配置读取成功而宣布全完成。当前终态HW来源c3、CMD00、USB在线，纯RAM救援。
### R4 补充证据验证与源码缺口

FG_THRESHOLD_VALIDATION.json已核对七属性/十四日志行及probe前至补充归档最终UFS全部字段相同。首host verifier误把七属性预期写为16行，AssertionError后修正为14行；已解包文件逐成员与同一hash归档比对后复用，无证据覆盖。这是host验证脚本计数错误，不是FG/设备失败。

Root阅读R4继承代码时发现smbx_ov_status最后return !!(reg & mask)使用寄存器偏移而非读回val，可能使OV状态软件解码错误；硬件OV保护是否有效不能从该getter推断。此历史缺陷独立记录，未顺手修改冻结R4或在同一实验混入修复。未来控制层应先单变量修正与fixture覆盖，再讨论安全启充。

现有RRADC公开in_resistance0_raw，但raw转换会从5/15/150µA激励范围选择一个；标准sysfs未公布本次选中的激励电流，不能只凭rawcode计算欧姆。下一ADC观测候选只增加成功转换的三个code/选中code/激励电流日志，不改原转换或充电寄存器。ADC转换本身有临时trigger/continuous/log控制写，不能称所有PMIC寄存器只读；同样不做电池隔离。
## 下一电池ID ADC观测包已审查冻结（尚未运行）

Root复核RRADC仅四行成功转换日志差异：三个bias range原码、所选原码和unitless divisor。审查发现旧候选log把legacy *_MA名称直译并乘1000，可能误导电池识别，已保留错误候选并重建。最终KO14c868cb3ea6f2ef4fa303d6a751910ab86df0bea35550877a75c09a0fc9874b，sourcef50c687...d30d57a，20imports闭包/scope全通过，原输入6项未变。

完整包c0dbd89e0c4fb68c48a89b18bd382e05fbe405b2a934d38b15f784700098f391，R4charger/FG/镜像均保留，仅RRADC模块变化。一次现有ADC raw读取，10秒有界；conversion自身的ADC trigger/continuous/log操作与未检查cleanup返回值已披露，不称全部寄存器只读，不调用charger setter。需要人工新Fastboot，不卸载当前R4模块。1–6继续进行中。

策略R2主机代码/板级disabled profile及26项Linux测试log已冻结至N25-CHARGE-POLICY-HOST-R2-20261005。首CLI直接读取Windows挂载profile被uid门禁拒绝（正确行为）；第二host shell变量包装引用错误未创建目录，改为WSL逐条原生调用，root-owned0600私有profile下disabled配置展示成功，不访问power_supply。显示/隐藏仅CLI选项列表，不把它写成交互UI完成。
## 电池ID ADC真机观测通过

boot5b27c4fc-6de2-49c6-b981-4f1d690ee0c2，RRADC14c868cb...fc9874b，R4charger/FG/镜像均保持。只一次raw读取：code_bias_5=138、15=432、150=1023；selected432/divisor15，raw sysfs也432，read/probe/script RC均0。按原driver整数公式先除后乘，识别电阻70000Ω；浮点未取整70312.5Ω仅计算参考，不作仪表校准。OEM15%识别容差只匹配ATL68k，不匹配COS100k或ITECH150k；这不证明真实电池型号/容量/化学/健康，仍未启充。

完整证据phone-evidence-complete.tar.gz SHA685dbeff000ba56f625b3cb9b2f6ce3ff7310869396e50494bdb94a78200bf66，phone/host一致，安全解包。validate-live.py核对一次log、range/raw一致、整数计算、UFS六设备全部字段未变；LIVE_VALIDATION.json为BATTERY_ID_RAW_AND_BIAS_OBSERVATION_SCOPED_PASS。ADC trigger/continuous/log的原转换写入与unchecked cleanup返回值仍限界披露，不称所有寄存器只读。

本轮首次包hash校验发生在nc尚未写完时失败；保护门禁在任何模块插入前停止。只读复核同一文件完整323670 bytes/hash匹配、modules未加载后，才执行唯一probe，保留首失败日志，不是重复probe。已添加通用tools/send_ram_payload.ps1等待receiver EOF，下一传输仍必须设备端hash，不把EOF等同完整文件证明；旧冻结transfer脚本未改。

下一步先单变量修复charger OV软件状态解码，再核对thermistor-valid及JEITA补偿，安全启充/自动窗口/完整会话休眠仍待验收。当前硬件来源状态保留，未调用charger setter。
## 下一OV状态解码候选R5已审查冻结（未部署）

R4的smbx_ov_status用地址reg而非读回val判断OV。Root完整审查R5仅一token reg→val；实际函数提取C fixture旧版SMB2/5 OV置位两例FAIL、修正版全部8例PASS，包括readerror/address/unrelated bits。该函数只影响STATUS软件观察，不建立硬件过压保护。不会制造电池过压。

source0fff9856...3301b60a、KO4e8ab576ebcbbf12f25e9626bcd230de35407bd1fdf571fb31053aee05980527，19imports闭包/原输入6项校验/scope通过；包138c59a42a7f2b8e6374bfc6b1ad3926b2c4e668f96a43aa607f6e975ad50c20，RRADC14c868.../FG9b492.../镜像均保留，只变化charger模块。无setter、默认参数false，新RAM启动加载，不卸载当前驱动。

通用发送工具tools/send_ram_payload.ps1已通过本机loopback fixture：receiver接收25bytes后延迟200ms关闭，sender等待EOF成功；设备端hash仍强制，未改旧冻结artifact脚本。所有验证记录保持host/runtime界限。

FG thermistor-valid直接地址仍审查中：源码相对BATT_INFO+06与当前FG_SOC单节点DT尚未完全对齐，不读取猜测的0x4106，不混入本轮OV修正。1–6仍未全完成。
## R5 过压状态解码修正真机正常路径验收

boote270ba2f-33b3-4852-a3e1-7ea36ce2942d，只有charger变为4e8ab576...5980527，RRADC14c868.../FG9b492.../镜像保持。新版通用发送工具等待receiver EOF后设备hash成功，probeRC0、statusFull/online1，与OVbit未置位的STATUS2=80一致；三组只读snapshot与前boot相同。没有setter/实际过压注入。C fixture旧版遗漏两种OV置位，修正版8例通过；runtime只证明加载和正常路径，不证明硬件OV cutoff。

完整archive23604bdfdb3836f96ee1f88ed0198b4bcab2707496fc975c7d23b50c052ebaba，设备/主机hash匹配，安全解包；LIVE_VALIDATION.json为OV_DECODE_SOURCE_FIX_AND_NORMAL_STATE_RUNTIME_SCOPED_PASS，UFS六设备全部字段相同。终态hardware sourcec3/CMD00/USB在线。

## 用户修改固定充电策略

最新要求覆盖原65–70%窗口示例：真实SOC >=99%时请求停充，界面显示100%，保留外部输入。Root采用<=97%恢复充电的2%滞回，98%保持既有状态；99%和100%均进入停充。真实fuel-gauge/sysfs读数不篡改，display SOC单独派生；电气功率不足必须独立显示，不能把停充等同BATFET隔离或高负载旁路成功。

Polaris阈值将锁定97/99（normal不能绕过99%上限），通用其它板级仍可配置。保护/模式与可见性分离；host-only策略正在补测试，live capability/profile仍禁用，安全启充未验收前不会加载自动窗口。R6只读JEITA补偿/有效限值候选正在host构建，不与本轮OV修正同时变化。
## Root review — fixed >=99 policy

Authoritative user boundary is actual SOC >=99%, not equality alone. Root reran all 33 simulator tests in Ubuntu-24.04: PASS. The first root run rejected the Windows-mounted board file as group/world writable; the board-profile test was corrected to validate an identical-byte private 0600 temporary copy, without weakening production permission checks. The second run passed all 33 tests.

Frozen evidence: artifacts/N25-CHARGE-POLICY-HOST-R3-20261005, including source, disabled board profile, host test log and hashes. Actual SOC remains distinct from displayed SOC; >=99 maps to displayed 100, 98 retains an existing hold, <=97 releases. Fixed thresholds cannot be overridden. This implements host policy/status output only: there is no integrated battery UI or live automatic policy enabled. Driver protection/restore validation and adequate external input power remain gates before device enable. Inhibit-charge does not prove battery electrical isolation or zero battery current under load.

# Root artifact review — JEITA R6

2026-10-05: HOST ARTIFACT REVIEW PASS; R6 DEVICE NOT RUN.

Root reviewed the complete R5-to-R6 diff, ABI closure and scope proof. Exactly four new named regmap reads are added for SMB2 JEITA compensation and post-JEITA limits, before supply registration. No new configuration writes, setter changes, IRQ clears or guessed FG addresses. All 19 imports resolve; six frozen build inputs unchanged, CONFIG_MODVERSIONS=n remains a runtime limitation. Source/module hashes were independently checked against the reviewed manifest.

Single variable: charger module 85eb4d813cb110a3964eedd97967bf79e56ae8e44f93d4e02def37096393aea7. Retain RRADC14c868cb3ea6f2ef4fa303d6a751910ab86df0bea35550877a75c09a0fc9874b, FG9b49213978019f95e4109adea16457cfc600b061655fea42e84eadd8be982bb4 and same reviewed RAM image884810d3adec932f6a906e3d6f352a70b7cbe7c8b9089a8cfbf3a2704f597fdc (14,512,128 bytes). Boot image hash checked again. Payloadca83d51ef8af0cc3dd4f9ae6cd4dac4339cda5e25402521afab4b7fe1e560e58 comprises five flat regular files bound by ROOT_PAYLOAD_HASHES.json. Host shell syntax passed; device hash and BusyBox syntax remain mandatory before unique insertion.

Fresh boot/rootfs/init/once-load gates remain. Default allow_hw_to_sw_inhibit is false. No setter, load stress, injected thermal/electrical fault, charging limit increase or automatic99% policy enable is authorized by this candidate. Readouts do not prove physical cutoff, thermistor validity, restored charge ownership or adequate external input power. On first failure stop without unload/retry. Preserve raw logs and full UFS counter comparison.

Read-only precheck confirms phone is still R5 boot 00000000-0000-4000-8000-000000000025 with all three previous modules loaded; manual fresh Fastboot is necessary. No R6 payload was sent to this boot.

# N25 JEITA R6 runtime closeout — 2026-10-05

Status: FOUR-REGISTER READ-ONLY OBSERVATION SCOPED PASS; AUTOMATIC CHARGING ENABLE BLOCKED.

Fresh RAM boot1773de69-09b6-4748-a97e-5d85a58f8cd9 used unchanged reviewed boot image. R6 charger module loaded once, all payload/module digests and BusyBox syntax passed. allow_hw_to_sw_inhibit=N, no charger setter called; no fault injection or thermal/load stress. USB input remains selected/valid, PC SDP limit500mA. At final snapshot: capacity92%, temperature36.3C, battery4.295155V/current+204589uA, charger Charging, USB4.882812V/current483471uA. These are driver samples, not externally calibrated measurements.

New raw bytes: JEITA_FVCOMP_CFG=0x28, JEITA_CCCOMP_CFG=0x02, STATUS3=0x79, STATUS4=0x28. JEITA_EN_CFG=0x1f. Pinned Lineage qpnp-smb2.c parameter definitions give reductions of40*7500=300000uV and2*25000=50000uA. Its smb2_init_jeita programs300000uV and2225000uA instead; the current reduction differs. This is a source/configuration discrepancy to investigate, not proof of unsafe analog operation or authority to copy the OEM setting. OEM software voting, pack profile, runtime overrides and current normal thermal state must be considered before deciding an effective protection contract. Post-JEITA raw limits currently match nominal raw limits; no thermal threshold was crossed deliberately. Enable bits/readouts do not prove physical cutoff or sensor-valid handling.

Full archive SHA256155374e579ce1fa27852276b6ac40cfa1e30d2664cb5948d826b2473f16d356a matched phone and host; safe extraction and LIVE_VALIDATION.json PASS. Six UFS devices sda–sdf retain all diskstats fields. Raw source, payload, logs and archive live in artifacts/N25-CHARGER-JEITA-OBSERVE-R6-20261005. The phone remains in the RAM rescue session, normal hardware charging ownershipc3/command00 unchanged by this experiment; automatic policy remains disabled.

Next gate: source audit of actual JEITA threshold/sensor-valid path, compensation ownership and safe restore/failure contract. No raw guessed FG read, source restore, AUTO request or >=99% live policy before gate closure. Fixed99% host policy33 tests remains independent host-only evidence. Items1–6 are not all complete.

# N25 JEITA ownership and fixed-policy exit audit — 2026-10-05

Scope: host source audit and simulator correction; no device writes or new boot.

## Source findings

Pinned OEM lineage-qpnp-smb2.c:120–132 defines JEITA compensation scales, 1948–1970 initializes compensation; lineage-smb-lib.c:114–179 reads thermal soft-limit status, obtains BMS temperature and dynamically rewrites compensation for hot/cold ranges. OEM defaults are2975000uA critical-low,1600000uA hot,2225000uA cool, with DT override properties parsed at qpnp-smb2.c:466–482. Polaris p0 DTS enables software JEITA and FG thresholds0/15/45/60. Runtime readout0/10/45/60 is not automatically the same effective threshold configuration.

The deployed R6 SMB2 probe only observes inherited charger configuration, then registers power_supply. It does not implement these OEM dynamic votes, JEITA workers or profile programming. No R6 probe write can account for the observed CCCOMP0x02. The value is inherited from earlier boot/firmware state; the exact earlier writer is not identified. Do not call that writer ABL or assume OEM initialization persists. Copying2225mA reduction into a currently1A nominal-FCC setup would mix two configurations and is prohibited without a complete reviewed charging contract. Current reduction50mA is not proof of effective hot/cold charge current, because no soft thermal limit was active in R6 and no cutoff test occurred.

Remaining gates: validated thermistor/peripheral mapping and sensor-invalid behavior; complete effective hard/soft thresholds/profile ownership; independent fault backstop with watchdog currently disabled; bounded inhibit and restoration state machine; service restart/suspend/crash transitions. No live AUTO/source restore/automatic99% enable is approved. Battery ID compatibility does not prove aftermarket pack health or chemistry.

## Fixed-policy exit defect and correction

Host review found that close() checked temperature but not fixed SOC hysteresis before releasing an owned inhibit. A service stop at99/100, or98 after a previous99 stop, could therefore release inhibition. Corrected close() rereads current SOC and retains the owned inhibit whenever fixed-profile actualSOC>97. Existing cold/hot/read-error checks still precede release. At<=97 a release is allowed only after telemetry and ownership checks, and still requires a verified hardware driver contract before live deployment.

35 simulator tests PASS, including exit at98/99/100 retaining inhibit and97 boundary release. Initial test run found two old test expectations that unconditionally closed a high-SOC fixed controller; those expectations were corrected to assert retention. Failure log is preserved as linux-host-tests-attempt1.log. Source/profile/test snapshot and final log frozen at artifacts/N25-CHARGE-POLICY-HOST-R4-20261005. Previously frozen R3 unchanged.

On a retained inhibit the process reports nonzero/error instead of claiming restore success. Current startup refuses to adopt any non-auto state, so automatic restart/adoption is deliberately unimplemented; it cannot silently re-enable charging. This is not a production lifecycle solution. Hard process death, hardware-source independence, stale-but-readable telemetry and fully integrated display UI remain unverified. Board enabled=false/capabilities_verified=false remains unchanged. Nothing in this report proves practical load bypass or battery isolation.

# Fixed99% cable lifecycle host review — 2026-10-05

Root found an offline debounce transition could release an owned fixed-window inhibit at high SOC, allowing a cable reconnection to resume charging before the next confirmed ONLINE sample. Correction retains an already owned fixed-window inhibit while window_blocked, regardless of cable state. Offline startup does not issue a new write. At<=97%, release remains subject to telemetry and ownership checks. Generic profiles and standalone hold behavior are unchanged.

36 host simulator tests PASS, including 99% inhibit, offline99%, reconnect99%, offline98%, then97% release without any intervening AUTO write. Snapshot and full test log in artifacts/N25-CHARGE-POLICY-HOST-R5-20261005. Board remains disabled and capabilities unverified. Service restart adoption, kernel independent failure behavior and physical cutoff are still gates. No phone configuration changed.

User has a supply cable but no simultaneous data/power hub. A future RAM-root autonomous bounded capture can survive data disconnection and collect adapter observations before reconnection; adapter label and safe control contract must be confirmed first. No fast-charge negotiation or raising PC USB current limits is inferred or planned.

# N25 Charging route update — reserve bypass interface

Date:2026-10-05. Latest human direction supersedes automatic fixed99% activation work: reserve the bypass interface and use the original existing hardware-controlled charging path. Phone remains connected to the computer. No new charger control or hardware-source restoration command is issued; current R6 session already has inherited HW sourcec3/CMD00. This preserves current ownership, not a claim that the complete OEM protection policy has been reproduced.

Default boards/polaris/charge.profile.json is disabled, capabilities_verified=false and fixed_capacity_window=false. Its default CLI mode is normal and never constructs a live backend while disabled. Real battery capacity remains unchanged and is not mapped to100 in this default path. Fixed99% threshold/display/exit/cable logic is retained separately in boards/polaris/charge.fixed99.experimental.profile.json, also disabled and unverified. No automatic launch, interface UI toggle or service install was enabled.

Reserved adapter uses standard power_supply telemetry and charge_behaviour requests only; no generic raw-register access, input_suspend changes, BATFET changes, USB current increase or electrical isolation claims. The current candidate kernel is inhibit-only, AUTO returns EPERM and HW-source getter is unsupported; retaining code is not a completed usable bypass API. Future board adapters must provide verified input preservation, bounded inhibit/release ownership, fault protection and lifecycle contract before capability activation. Unknown boards remain closed.

37 host tests PASS, including default profile disabled/normal with no backend access and separate fixed99 candidate still disabled. The first new test attempt incorrectly parsed a prefixed config line as bare JSON; corrected test strips the documented prefix, with failed log preserved. Source/profile snapshot, logs and hashes in artifacts/N25-CHARGE-INTERFACE-RESERVED-R1-20261005. Previous experiment snapshots remain unchanged.

Bypass load testing and automatic99% deployment are deferred by user direction. Continue battery/temperature observation and RTC/local-Arch full-session readiness independently, without using the host policy as hardware protection. Full-session readiness remains HOLD pending demonstrated local Arch RAM root and harness safety gates; see N25_FULLSESSION_READINESS_20261005.md. Correct Gen3 source now maps BATT_INFO4100/subtype11 but non-clearing status read semantics and active variant gate remain unresolved; see N25_FG_THERMISTOR_GEN3_FOLLOWUP_20261005.md.

# N25 Local RAM Arch root candidate — 2026-10-06

Purpose: complete full-session power/resume testing without USB/NFS-root dependency, while retaining original hardware charging and reserving bypass only. Current phone remained rescue boot1773de69-09b6-4748-a97e-5d85a58f8cd9. Read-only COM3 inventory: MemTotal5752488kB, MemAvailable5568860kB, battery capacity97%, temp38.3C, voltage4.313221V, driver statusDischarging. Samples are not calibrated measurements or charge safety acceptance. No charger writes performed.

Host Arch root source /home/project-user/mix2s-steamos-build/rootfs/archlinuxarm-aarch64 measured allocated2207621120B and apparent2113226735B. Build an exact host package with before/after manifests, archive member verification and RAM footprint budget before target staging. Current32MiB transfer helper is not suitable for the full-root package; it must not be silently used with an unreviewed larger limit. Full root loads after the small rescue boot, not inside initramfs.

Root-built candidate image artifacts/N25-LOCAL-ROOT-BOOT-R1-20261006/boot-n25-local-root-r1.img has SHA256c4786131eaad0ceba6c77bcb54539f6e5f72468867405ecb9f30fd4b5b2779ea and14512128bytes; compressed ramdisk2350150bytes below47MiB. Kernel/DT exactly unchanged from current reviewed R6 parent. One cpio file payload changed: sbin/m1.7c-n4b-handoff-lib changes nfs|nfs4 whitelist to nfs|nfs4|tmpfs. Read-only requirement, rw rejection, chroot AArch64 smoke, pseudomount and precommit rollback guards remain. No charging control, module, configuration or startup-policy change.7 host mount fixtures PASS (ro tmpfs/NFS accepted; rw/contradictory/ext4/overlay rejected). Build review is host-only, not runtime PASS.

Do not boot or stage until independent artifact/source review and verified root manifest/footprint complete. First device milestone is RAM-root Arch/bash/systemd with exact kernel/module closure and zero unwanted UFS activity, without graphics or suspend. Only after that should graphics/input/RTC be added and one same-session suspend evaluated. This preserves one-variable experiments and leaves N5C NFS baseline frozen.

## Root preparation update — 2026-10-06

Exact full Arch candidate package: /home/project-user/mix2s-steamos-build/WSLhost-candidates/n25-local-arch-ram-r1-20261006/archlinuxarm-aarch64.tar.gz,832697261bytes SHA2565e0bc93ac48776dca010c7984f84e1f5c5a57d4e551266987279c53e9ecbbd1b.49104 source entries and49105 archive entries including root directory, before/after source manifests identical. No member writes through a symlink ancestor; internal hardlink targets checked. Source placeholders dev/proc/sys/run empty and no default.target. Essential bash/systemd AArch64 headers and direct NEEDED library presence checked, not full recursive ABI or boot success.

Population candidates in artifacts/N25-LOCAL-RAM-ROOT-PLAN-R1-20261006: bounded root-archive receiver into834MiB tmpfs, exact-size/hash sender with1GiB upper bound, population into3GiB-capped tmpfs; before-download memory gate5269630kB, before-extract4456448kB, post-extract1310720kB. Preserve failed captures; no automatic handoff/retry/cleanup. Existing32MiB generic sender remains unchanged. Scripts are host candidates pending independent review and selected-boot device syntax/hash checks.

Live small tar compatibility fixture only, on same currentR6RAM boot: BusyBox tar --strip-components1 with PAX timestamp,750 executable mode and hardlink inode equality PASS; only tiny /tmp files created, no charge writes. This does not prove full archive extraction or available RAM under live allocation. Root independently reran13 resume validator fixtures PASS and bash syntax PASS. No suspend requested. Rootsetup-local candidate changes only N5C setup root filesystem gate nfs4→tmpfs; baseline frozen runtime files unchanged. Newboot module and image review remains separate from resume acceptance.

# Root final preparation review — 2026-10-06

Stage is approved for the first RAM boot/population experiment only, not handoff or suspend. Candidate imagec4786131eaad0ceba6c77bcb54539f6e5f72468867405ecb9f30fd4b5b2779ea retained kernel/DT and charger semantics. Exact rootarchive5e0bc93ac48776dca010c7984f84e1f5c5a57d4e551266987279c53e9ecbbd1b size832697261 has immutable-source manifests and host archive path/link checks. Device must independently verify exact bytes/hash and kernel/boot identity. No charging controls or autostart enabled.

Independent prereview findings addressed: sender now opens one read-only FileShare.Read handle (no write/delete sharing) and hashes/sends the same handle; exact byte count enforced and1GiB maximum.296-byte host loopback fixturePASS with receiver-close signal. Receiver rejects pending handoff, rejects preexisting port, and checks actual TCP18889 LISTEN bounded5seconds before declaring readiness; timeout300 and separate834MiB download quota. Population also checks absent request after extraction and after ro remount. Root retains exclusive device operation; no request helper is invoked during population. Unexpected handoff or any failure stops the experiment, never retries insertion/transfer/population in-place.

Root memory caps:3GiB root,834MiB archive download,1GiB runtime reserve +256MiB margin; start/preextract/postextract gates defined in scripts. Device tar-strip/PAX/mode/hardlink smallfixturePASS. Host syntax checksPASS; actual target BusyBox syntax, current MemAvailable and cap readback remain mandatory. No archive staging or newboot executed yet. Fullsource direct-library checks are not complete ABI closure; actual AArch64 chroot smoke follows only after population milestone.

Download mount remains deliberately intact for evidence; before any PID1 handoff export/copy required evidence and verify exact tmpfs source/cap before a reviewed unmount, never lazy/force cleanup. Until then do not handoff. Population failure leaves evidence inRAM and requires a fresh boot after capture. Original hardware charging ownership is retained; no bypass or99% policy deployed.

## Initial RAM boot/serial staging attempt — 2026-10-06

Reviewed local-root image booted successfully: artifacts/N6-N25-LOCAL-RAM-ROOT-R1-20261006-20261006-030939. Fresh bootd09f72eb-972a-4115-a645-f0b391c031f3, init/rootfs, only USB modules; available memory5561660kB exceeded receive preflight threshold5269630kB. D004/COM16/RNDIS established. Fresh diskstats/dmesg retained in/tmp and read-only fresh-precheck.log onhost.

STOP at script transport before rootarchive transfer: one oversized base64 command led to continuation prompts and MISSING_COMPLETION. Ctrl-C cancel-plus-readonly inventory also received no completion. Rootarchive was never sent; no receiver-ready or candidate-script-complete marker observed. Cannot assert exact execution state or root population success. Host evidence root-receiver-start.log and cancel-incomplete-input.log retained. This is a serial command framing issue, not demonstrated boot/kernel/rootfs/charger failure. Do not keep sending commands or reload modules into this uncertain shell.

Root requests manual fresh Fastboot. Sameimage retained; transport correction stages each script in <=1500-base64-character chunks, each boot-ID guarded and requires explicit completion, then exact SHA256 and BusyBox syntax before any execution. Initial host parser mistake in for-initialization was caught before device use, corrected to while loop; parserPASS. Script helper stage-short-serial-script.ps1 is a new candidate, not device-proven. No charging-control or suspend command was sent.

## Attempt02 — local RAM root population accepted, handoff pending (2026-10-06)

Boot 00000000-0000-4000-8000-000000000012, same reviewed local-root image. Exact archive transfer/hash PASS; one population RC0, read-only 3GiB tmpfs root, MemAvailable2519680kB. Critical hashes and bounded AArch64 Bash/systemd-version smoke match; PID1 still rescue init. Complete diskstats before/after identical. Complete dmesg device/host hashes match; baseline is exact prefix, no new fatal signature in delta. Early Call trace predates experiment.

D004 600-second window expired during attempted TCP evidence export; that file is empty/FAILED. Same boot recovered through D001/COM3, then paced compressed serial exported both full dmesg files with matching hashes. No new Fastboot required at this point. Root and archive tmpfs retained; no handoff or suspend executed. No charging writes or automatic99% policy enabled. Full result and limitations: artifacts/N25-LOCAL-RAM-ROOT-LIVE-R2-20261006/RESULT.md. Next gate is owned-download cleanup review followed by minimal Arch/systemd RAM-root handoff, before any full-session suspend.
## 2026-10-06: Arch RAM-root minimal systemd and awake RTC PASS (scoped)

Boot 00000000-0000-4000-8000-000000000012 retained. Exact owned download tmpfs normally unmounted, root remained3GiB-capped ro tmpfs. PID1 switched to Arch Bash then systemd using N5C-derived masked minimal runtime; tty service and USB network active, NFailedUnits0, no NFS mounts, six UFS read/write/discard deltas0. Available memory~3.2GiB. ARCH_RAM_ROOT_MINIMAL_SYSTEMD_SCOPED_PASS.

One exact-ABI RTC module insertion RC0; rtc0 wakeup enabled. One +10s awake alarm delivered CPU IRQ0->1 and auto-cleared, RTC counter advanced12s. RTC_REGISTRATION_AWAKE_ALARM_SCOPED_PASS. Initial script incorrectly included hardware IRQ identifier in absolute sum; raw before/after lines independently show0->1, future harness parser corrected. RTC probe hctosys reset system clock to1970; relative counter proven, accurate date not proven.

Full-session suspend remains NOT RUN: restore graphics/input on this local-root session, add reviewed battery telemetry and mandatory validation runtime (python3 currently absent), then establish physical recovery readiness before arming. No charging controls/bypass/99% policy enabled. Full evidence and continuation contract: artifacts/N25-LOCAL-SYSTEMD-R1-20261006/RESULT.md. Frozen N5C/N24 baselines untouched.