# Mi MIX 2S SteamOS-like：最新推进计划

制定日期：2026-10-30。依据截至 N32 的项目记录；这是开发计划，不是新增真机验收。本轮不操作手机，不启动测试或自动任务。

执行更新（2026-11-01）：[N33](N33_I386_VULKAN_HANDOFF_20261101.md)已在单启动完成P0达标与P1的i386枚举/短时GPU计算回读。成功case临时BIG902400，随后恢复；用户确认默认继续原内核温控/动态调频，见[默认策略](DEFAULT_POLICY.md)。接下来是独立复现与P2两条支线，不将本次结果推广为游戏模式。

执行更新（2026-11-01 N34）：P2的reduced SRT4/FEX容器执行门已在同一boot通过：UID1000、ELF32、glibc2.41与正确steamrt BUILD_ID，child/restore0。共享socket路径修正关闭本例阻塞，独立boot复现及完整Steam工具集成仍待做。公开Steam HOME/图形依赖已HOST准备，但未验收Steam界面。见[N34结果与下一步](N34_STEAM_RUNTIME_FEX_HANDOFF_20261101.md)。以下旧起点/任务项保留计划历史，不覆盖新执行记录。

执行更新（2026-11-01 N35）：新图形delivery的directDRM短时运行/可见恢复已通过；两次非rootSteam实际启动未达到UI门槛，保留9条链接校验、公开manifest下载失败与X11认证错误。默认策略已恢复，临时更新代理已移除。下一工作优先这些实际失败节点，见[N35交接](N35_GRAPHICS_STEAM_UI_HANDOFF_20261101.md)，不推进Steam Input/Proton验收。

执行更新（2026-11-01 N36）：已推进X11精确授权、原生GLX、session D-Bus、native ARM64 PV链。CEF兼容诊断后用户照片仍是无响应错误弹窗，未通过UI；R9温度保护、R10串口失联结果均保留。先确认设备状态/取回RAM证据，再继续同字节RAM runtime启动延迟验证，随后单变量校正方向及验收正常退出。不得跳到账号登录、Steam Input或Proton。见[N36记录](N36_STEAM_CLIENT_EXECUTION_20261101.md)。

后续N36恢复：用户进入Fastboot后相同冻结镜像的新RAM启动恢复N5C/USB/NFS，旧R9/R10未导出的RAM日志丢失边界保留。R11增加持续HOST日志、但在启动校验时被50.5°C保护停止，完整恢复/导出；没有新增UI PASS。先确认散热条件，下一变量只考虑compositor CPU分布，继续守住原温度门；WSL一次新session超时另记工具链事件。见[恢复与R11](N36_USB_RECOVERY_20261101.md)。

最新用户规则覆盖上述默认低温计划：普通测试按原内核温控/动态调频，低温模式仅显式选择。R12采用该规则进入WebHelper执行后USB再失联；当前先定位USB/连接条件。USB-only新启动已确认PM本来on、32MiB direct NFS通过；留在COM3救援。Steam大屏/方向/正常退出仍是下一验收门，见[最新交接](N36_DEFAULT_THERMAL_USB_DIAGNOSTIC_20261101.md)。不将只读PM或短时bulk通过当作完整USB修复。

## 目标与当前起点

目标是原生 ARM64 Linux 游戏系统：可进入 Steam 大屏、操作手柄、运行指定 Windows 游戏，并逐步具备声音、电源管理、恢复和可移植的系统结构。

保留已验收的 RAM boot、N5C 最小 systemd、显示/GPU、Gamescope 主正常路径、基础输入和 FEX x86_64 Vulkan 上屏链。默认 explicit-sync、异常退出、完整休眠恢复不因这些结果被视为通过。

最近手机记录为 2026-10-17：SOC 7%、电池33.3°C、最高热区39.4°C，低电量门阻止负载。它不是今天的设备状态。32位 Vulkan 枚举探针已编译，尚未执行；完整 SRT4/FEX 容器、Steam UI、Steam Input、Proton/Touhou 均未验收。ADSP/声卡/codec 注册不等于扬声器出声。

后续采用能力门槛，不再使用没有权重模型的整体完成百分比。下面 P0–P8 是计划分组，不是已经执行的阶段编号。

## P0：恢复可信的供电和测试条件——第一优先级

1. 先确认当前 Fastboot/USB 状态、实际充电方式和充电时长；不引用旧 COM、WSL 地址或旧 `/run`。
2. 核验冻结镜像，RAM 启动后检查 D004、RNDIS、实际端口监听、只读 NFS、Arch/systemd。Windows NFS 转发门在发送 mount 前执行。
3. 唯一一次已审 FG probe，记录新 boot ID、电量、温度、电压、电流及传感器有效性。
4. 若 SOC 仍低，优先调查充电/燃料计：固定电源、连接及空闲状态，比较有时限的读数变化，按实际模块源码解释方向和单位。没有证据时，不把低读数归因为充电器、Fastboot 或电量计。
5. 若确认有充电异常，转为独立电源问题处理；先审查既有 N25 保护/JEITA/所有权证据，再决定是否设计单变量驱动实验。禁止用猜测寄存器、关闭保护或启用旁路作为补电办法。

进入负载条件：SOC至少25%，必要CPU/SoC热区不高于45°C，电池不高于39°C，遥测有效，系统基线健康。25%是实验门槛，不是电量计已校准的证明。读数可疑时保持HOLD，先解决可信性。

完成门槛：得到一个具有有效遥测、足够电量、可维持调试连接的测试会话，并有原始证据。充电器场景不能由电脑USB场景直接替代。

## P1：32位 Vulkan 最小验证

前置：P0通过。复用已编译探针，SHA256 `8601316f9aef25f562b92acd9014d6530f8eafe1c9a8216e91fb9100ec8ec77d`。

1. 在新RAM目录部署固定FEX与只读guest，复核i386解释器、libc、Vulkan loader、明确选中的Freedreno ICD及递归依赖。
2. 仅为本次普通用户探针授予必要的render节点权限；保存原权限，结束后恢复。内存、日志及缓存限制在明确的RAM/主机候选目录。
3. 以非root、超时和独立保护运行枚举：Vulkan实例 → physical device → A630身份。记录实际加载的32位库和驱动。返回0但设备数为0，或者只发现软件设备，不能验收A630。
4. 枚举通过后，另审一个最小32位compute/readback测试，验证队列、fence和预期输出；不把枚举直接记成GPU执行通过。

完成门槛分开登记：i386 loader/设备枚举PASS；i386 GPU执行/readback PASS。前者不证明绘制、窗口、Proton或游戏。

失败只修第一处：权限、ELF/动态依赖、ICD、firmware、内核返回或GPU提交；不在同一轮同时更换FEX/Mesa/内核。

## P2：并行准备两条用户态支线

### A. Steam Client 上屏——产品主线

复用已通过的 FEX x86_64 Vulkan → direct DRM Gamescope 路径。首先复核更新/解包状态、真实可用内存、写目录、网络需求、权限和无残留进程，避免反复执行已有相同热失败。

先将历史温度停止的日志按 Steam updater、runtime setup、webhelper/FEX、Gamescope 分阶段关联；选择一个有证据支持的改变，再做短时启动。902.4MHz仅为CPU参考候选，应用前单独审查和记录，不预设它能解决整套图形负载。

完成门槛：非root `-gamepadui` 实际上屏，人工确认，可有界运行，正常退出并自动恢复可见控制台。先验收启动/登录界面，不操作账号凭据。之后以新启动复验。

Steam Client UI与Proton的SRT4运行链分别验收；UI诊断不以SRT4通过为默认前提。

### B. SRT4/FEX 显式容器交接——游戏兼容支线

已有补充证据：N32 HOST审查获得真实 `v0.20260805.0` Valve协议源码，先前404是tag缺少`v`前缀；原N31访问失败保留。现用固定FEX PPA包缺少Steam集成组件。

1. 对现用FEX 2609.1 PPA二进制建立准确源码/补丁/构建版本对应，不能凭FEX-2609标签假定内部ABI一致。
2. 优先准备匹配版本的上游Steam支持组件、manifest及真实graphics-provider闭包。缺AArch64 C++工具链时使用独立构建环境，不移除现有BSP交叉编译器。
3. 若无法追溯精确源码，提交一个完整、版本一致的新候选并单独做回归，不将未证实兼容的helpers混入冻结解释器。缩减manifest属于另一候选，必须独立审查，不临场拼接字段。
4. 验证provider root的双架构解释器、ldconfig/cache、库/驱动、相对链接与依赖；runtime只读，变量/配置可写位置明确。
5. 非root、有期限地执行已核验架构的无游戏命令；记录ARM启动器、FEX交接、容器身份、子进程返回和清理。无需持久binfmt注册。

完成门槛：明确的ARM64 → FEX → x86_64/i386容器执行证据，退出无残留。独立srt-bwrap通过不替代这一门。

## P3：Steam Input

前置：Steam UI可用；复用既有evdev/SDL结果。固定8BitDo Ultimate 2C Wireless的实际模式，不按型号猜映射。

依次验收Steam UI中的方向/确认/返回、ABXY、左右摇杆、LS/RS、肩键、扳机；再验证一次受控断开/重连、无卡键或重复事件。游戏内映射在P5补验。

完成门槛：Steam层输入与实际画面响应一致，映射与版本可复现。只保存事件计数、映射和结果，不保存键盘文本或密码。

## P4：音频收尾——在游戏声音验收前完成

可在P2的HOST构建期间做源码准备；真机实验仍单一串口所有者、一次一个变量。

以既有ADSP/Q6/ALSA/SLIMbus/WCD934x证据为起点，审查machine DAI、路由、功放/供电与mixer默认状态。先证明PCM可打开并按预期完成，再审查低幅度、短时扬声器输出，用户在旁确认。不盲目启用未知路由或拉高音量。

完成门槛：实际手机扬声器出声、音量可控、停止后无异常，随后验证游戏/会话所用音频路径。只有PCM/codec注册时仍保持声音未验收。

## P5：Proton / Touhou Fantasia

前置：P1实际32位GPU路径、P2容器闭包通过；Steam相关验收要求P2A/P3，完整声音要求P4。

1. 固定一个Proton版本和对应runtime。优先Steam提供的兼容工具；已审GE包是独立第三方备选，切换时说明理由、单独冻结，不多版本并行试错。
2. 先做有期限的无游戏Wine启动检查，再运行用户指定的 `C:\SteamLibrary\steamapps\common\Touhou Fantasia`。
3. 原游戏目录只读保留；使用独立前缀/缓存和明确容量的写层，不触碰其他Steam库或既有存档。
4. 按证据记录实际渲染API、图形驱动、FEX/Proton子进程和首处失败；一次只改变一个兼容选项。
5. 分别验收进入游戏、持续画面、输入、声音、正常退出与显示恢复。先短时，再在温度稳定的前提下延长；不预先承诺FPS或长期时长。

独立Proton运行可以作为中间证据，但不替代Steam启动、Steam Input或授权/账号流程。登录、条款、购买等由用户处理，不记录凭据。

## P6：真实游戏下的电源、温控与会话稳定性

CPU-only结果保留为参考，不继续无目的遍历全部频率。以真实游戏数据选择低温配置，记录帧时间、有效频率、热区/电池温度、降频、内存及外部输入状态。缺外部功率仪时只报告软件遥测，不能宣称完成独立功率校准或旁路负载验收。

先验证正常退出，再分别检查启动失败、客户端崩溃、受控强制退出；每种异常另立实验。完整图形会话休眠需先确定本地RAM根与日志/唤醒恢复方案，不能直接把USB断开导致的NFS阻塞归为suspend失败。

完成门槛：限定场景可重复运行、保护触发可靠、设置可恢复；完整会话resume后显示、输入、音频及策略有效。原50°C SoC/40°C电池停止线不提高。

旁路仍是禁用的预留能力。>=99%显示100%及转保电请求保留为需求；实现前必须独立补齐充电保护、回读、恢复及实际供电能力的证据，不关闭保护、不伪造原始SOC或自动启用。

## P7：Gaming Mode与可维护结构

在Steam UI和游戏能力稳定后实施Quick Settings/Overlay。先只读状态与会话控制，再开放已验收的温控/性能设置；入口隐藏仅改变可见性，保护始终有效。

- 通用层：会话、能力查询、配置版本/并发控制、保护、日志和退出恢复。
- 架构层：FEX、runtime/provider、双架构依赖与候选版本。
- 板级层：CPU拓扑/OPP、传感器角色/单位、显示方向、音频路由、蓝牙firmware与充电能力。
- UI层：消费上述接口，不直接写sysfs/寄存器；未知能力显示不可用，不能假装已应用。

保留schema_version、requested/effective、sample age、原始SOC与显示值、失效原因、恢复结果。路径由发现或board profile提供，不将COM号/policy编号/热区编号硬编码进跨设备逻辑。

完成门槛：UI调用实际服务、权限明确、设置回读与失败反馈有效；新设备缺能力时安全降级，不影响既有保护。

## P8：持久化、更新恢复与移植

先HOST设计：备份/分区证据、安装布局、启动选择、版本manifest、更新回滚、救援镜像与失败恢复演练，以及第二设备适配清单。

手机内部持久写入仍需用户对具体reviewed方案确认。没有授权前不flash/erase/format、改GPT/锁状态或EDL。持久化不作为解决当前图形/容器问题的捷径。

## 本轮开始后的最小执行批次

1. 先P0，获得可信且达标的供电/电量；未达标只做HOST准备。
2. 达标后执行P1的32位枚举；通过后才审查compute/readback。
3. HOST推进P2B匹配版本与provider；手机先执行有证据支持的P2A Steam UI诊断，两个device任务不同时运行。
4. 每个批次结束保存版本、hash、boot ID、首失败、退出码、恢复和人工观察；更新CURRENT_BASELINE和PROJECT_EVIDENCE_INDEX。

下一次有价值的阶段目标是“可信供电 + i386 A630枚举/执行证据 + Steam UI或容器交接的一项明确突破”，不是直接宣称游戏系统完成。若出现新的证据，Root重排依赖并记录原因。

参考：CURRENT_BASELINE.md；N31_RESUME_AND_PAUSE_REPORT_20261016.md；N32_BATTERY_GATE_RESULT_20261017.md；N29_CPU_R3_BIG1056_COMPARISON_20261007.md；N32 srt-handoff-review/N32_SRT_FEX_HANDOFF_REVIEW.md。
