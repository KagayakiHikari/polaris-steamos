# N27：阶段8–12实施架构与验收边界

用户要求正式开始Steam Client、Steam Input、Proton/Touhou Fantasia、Gaming Mode与持久化/移植。主代理负责架构与产品；子代理只审查依赖、实现候选和证据。本阶段仍RAM-only。

## 执行门槛

| 阶段 | 本轮实施入口 | 正式完成门槛 |
|---|---|---|
| 8 Steam Client | 非root UID1000、已验收FEX/Gamescope图形链；独立HOME候选，预解包Valve Runtime | gamepadui实际可见、身份与GPU路径证据、正常退出、可见fbcon恢复 |
| 9 Steam Input | 界面成功后连接指定8BitDo，复用已有evdev/SDL能力 | Steam UI和游戏中映射正确，LS/RS、独立扳机、无卡键重连 |
| 10 Proton/游戏 | 查验用户已有Touhou Fantasia内容与一个固定Proton版本 | 游戏画面、输入、真实声音、持续运行与正常退出分别验收 |
| 11 Gaming Mode | 通用会话/遥测/设置接口，围绕真实Steam UI接入Quick Settings与Overlay | 实际界面、权限与回读、隐藏/显示、退出恢复；旁路仍预留不可执行 |
| 12 持久化/移植 | 主机端安装/更新/恢复设计与可复用board合同 | 写设备前另行具体审查并由用户确认；首次写入不是当前授权 |

当前Steam Input、Proton、游戏与Overlay均未PASS。音频仍存在独立speaker gate，第8项可先验收静音UI，第10项声音不能被图形成功替代。

## 可维护性分层

1. `boards/<device>/`：设备识别、CPU簇/合法OPP、安全边界、传感器单位、显示方向、固件manifest与已验证能力。禁止把Polaris GPIO、PMIC寄存器或路径直接写入通用UI。
2. 通用运行时：会话生命周期、遥测、受限设置、证据导出。状态包括boot ID、采样时刻/age、requested/effective、能力等级与错误原因；缺失数据用null，不填0冒充成功。
3. 兼容运行时：固定FEX、guest rootfs、native Mesa/Turnip、Steam Runtime、Proton清单。分别记录ARM64 host、x86_64/i386 guest，不混淆guest库与host库。
4. 用户会话：Steam与游戏UID1000；调试期DRM管理器可保留已验收root/seatd路径，但这不代表最终产品权限模型已完成。正式发行版应有独立seat授权和非root会话验证。
5. UI：Steam作为主游戏入口；Quick Settings/Overlay消费通用服务，不能直接写sysfs或执行任意root命令。入口可见性与保护状态分开。

CPU调参合同见`CPU_PERFORMANCE_CONTROL_INTERFACE.md`；现有thermalctl管理passive trip，CPU性能温度目标是另一接口，不能误将48°C目标说成已经改了kernel trip。任何写入先校验板级能力和原值，回读失败则HOLD。普通UI不能提高本轮50°C/40°C实验停线。

## 会话与存储合同

会话状态：idle → preflight → starting → running → stopping → restored / HOLD。只在preflight通过后启动；窗口出现与进程存活分别记录。正常退出应释放DRM/seat并恢复blank=0的fbcon，显示唯一阶段恢复标记，不能凭旧屏幕文字判断恢复成功。

当前NFS root为RO；guest在RO NFS child export；Steam HOME为独立RW NFS child export；图形/FEX native runtime在/run tmpfs。不能将这些NFS子挂载算作RAM已复制数据，也不能用此环境宣布完整suspend通过。日志和测试unit在/run；WSL保活是NFS会话前置条件。

Steam本地更新目录不等于完整Ubuntu/SteamOS系统。Stage8先定位Runtime/bootstrap/CEF第一失败节点，不同时换FEX、Mesa、Proton及kernel。预解包只是减少x86模拟下解压开销，不能凭它宣布Steam运行通过。

## 安装、更新与恢复设计（未执行）

先形成可检查的host image和manifest，再决定存储布局。优先继续RAM boot和外部root；如果未来选择内部存储，先只读确认真实分区/加密/可用空间与备份恢复路径。没有布局证据时不提供可执行flash/format命令。

更新方案分开BSP/kernel/firmware、ARM64系统运行时、x86 guest与用户游戏数据。每个版本记录来源、license、hash、兼容矩阵和回滚目标；旧版本可启动性必须验证。恢复入口不能依赖损坏后的Steam UI；保留已验收Fastboot RAM rescue，并单独设计故障日志导出。

移植清单至少包括：boot/DT、USB调试、RO root/systemd、GPU/render/KMS、显示方向、seat/input、音频、battery/charger、thermal、RTC/suspend、FEX与Vulkan桥。未知设备默认只读，任何不可用能力在UI中不可执行；Polaris PASS不自动传播为其他设备PASS。

## 尚需人工的具体节点

Steam登录或条款出现时由用户操作；不记录账号/密码。手柄配对与游戏观察仅在前置就绪时请求。安装/分区写入必须在完整方案与artifact可审后再取得确认；当前只做方案和可逆主机准备。

## Quick Settings / Overlay 接口草案（尚未实现界面）

界面入口可选择显示或隐藏；保护功能独立于入口可见性。默认显示游戏、返回/退出和只读电量温度，调参入口默认隐藏。展开调参后只提供已验收配置；没有长时性能模式时保留“系统默认”，不能把N26短测最高频率列为最佳模式。旁路预留接口默认不可执行，页面注明未验收。

建议通用服务契约如下（这是设计，尚不是可调用服务）：

| 入口 | 返回/修改范围 | 失败处理 |
|---|---|---|
| session.status | state、boot_id、client身份、最近错误与时间 | 无数据unknown，不能报告running |
| session.start / stop | 一个经校验的launcher ID；不接受任意命令 | 未满足温度、依赖或权限时拒绝启动 |
| telemetry.snapshot | 真实SOC、显示SOC、温度、频率、数据age与有效性 | 缺失null，拒绝基于无效数值控制 |
| controls.visibility | 每个入口visible布尔值 | 不影响kernel保护/安全停线 |
| performance.request | kernel或已验证mode ID，requested/effective分开 | 回读失败HOLD，恢复原值 |
| charge.request | capability verified后方可选择策略 | 当前reserved，禁止PMIC写入 |

菜单隐藏后仍应有固定的退出/恢复路径；Overlay失效不能阻止Steam正常关闭。Steam独立非root进程与需要DRM会话权限的服务分开部署。输入快捷键、Overlay渲染与焦点切换分别验收，不能凭Wayland compositor成功宣布Overlay成功。
