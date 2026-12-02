# Stage 8～11：Steam、输入、游戏与产品整合合同

日期2026-10-06。正式开始工程准备，以下均不是运行PASS。

续接更正：当前已恢复FG/cooling-map镜像boot `00000000-0000-4000-8000-000000000026`的RO NFS Arch/systemd会话；guest与Steam HOME计划使用独立NFS子挂载，而非复制整个树到RAM。下文早期“当前root为本地RAM”描述只对应当时准备阶段，不能用于当前内存预算。最新阶段8–12架构见`N27_GAMING_MODE_AND_PORTABILITY_PLAN_20261006.md`。Stage8仍未上屏验收。

## 顺序与第8项实验

保持已验证FEX x86 Vulkan→direct DRM Gamescope链，非root UID/GID1000。当前候选仅将客户端从直接执行i386 bootstrap改为 `FEX /usr/bin/env bash ./steam.sh -gamepadui`，让guest x86 Bash执行安装入口。独立日志 `/run/n25/steam-ui-r6`，600秒时限，输入不采集。Steam更新完成与RC42保留原证据；RC42原因未定。

当前root为本地RAM临时系统；host guest约1.9G、Steam树约2.2G，再加Arch root、Mesa、Gamescope和图形内存，当前闭包未验收。不能直接复制大包后试运气。应优先审查此前已验证的NFS图形/FEX环境，用单独boot测试Steam；此环境不能用于宣称NFS-root suspend通过。

运行前核对：镜像/模块hash、当前boot、N5C target、网络与readonly exports、FEX架构/guest解释器、guest动态依赖、Steam更新manifest、非root目录和socket权限、真实可用内存、平台温度/电量、Gamescope兼容配置、退出恢复入口。先验证必要目录与依赖，再启动一个有时限客户端。第一失败节点记录后停止。

第8项门槛：真实 `-gamepadui` 上屏，进程身份非root，渲染链清楚，正常退出并恢复可见fbcon。登录画面只证明UI启动，不证明账号、下载或游戏能力。账号/密码、条款接受和购买不自动操作。

## 第9项 Steam Input

固定已授权8BitDo Ultimate 2C Wireless，记录实际Bluetooth模式/设备能力，不按型号猜测布局。evdev与SDL既有PASS作为前置，不能替代Steam Input。

|功能|Steam UI|游戏|连接恢复|
|---|---|---|---|
|方向键、ABXY|焦点/确认/返回|游戏操作一致|恢复后无重复/卡键|
|左右摇杆、LS/RS|导航/指定测试反馈|轴方向、中心、按键正确|节点变化不失去分类|
|肩键与扳机|对应导航/测试反馈|独立轴/按键范围正确|不残留按下状态|

记录版本、映射、计数与结果，不保存键盘文字或密码。AULA键盘重连的udev分类修正保留；本阶段不把手动重连写成自动连接产品PASS。

## 第10项 Proton / Touhou Fantasia

目标固定用户选择的Touhou Fantasia。先核对本机合法可用的游戏文件/Steam安装与具体Proton版本；不自行购买或下载账号内容。FEX的i386/x86_64与Vulkan demo只作为前置。

需要明确：Steam启动Proton所用进程链、guest架构、Wine/容器依赖、图形驱动转接、游戏实际渲染API、前缀所在RAM/host目录、文件权限及存储预算。先用一个版本与配置，失败时定位首个失败子进程，不并行更换多个Proton版本。

门槛分别记录：启动进入游戏、可持续画面、手柄操作、真实声音、正常退出、显示恢复。音频第7项未通过时游戏声音保持未验收；不因画面正常而整体PASS。不承诺帧率或兼容性。

## 第11项 Gaming Mode / 移植架构

最终UI围绕真实Steam gamepadui设计。此时先定义接口合同，尚未实现Overlay或Quick Settings。

通用层包含会话状态、遥测读取、设置权限与能力发现；设备适配层提供传感器路径/单位/有效性、安全边界与经验证的控制。Polaris信息放在板级能力描述，不硬编码进通用UI。FEX/图形/音频/电源分别报告能力与验证范围，未知设备默认只读。

建议状态结构包含 `schema_version`、`device_id`、`boot_id`、`sample_age_ms`、能力状态（verified/unverified/unavailable）、原始SOC与表显值、电池温度/电压/电流、外部输入状态、热策略状态、会话状态及错误原因。缺失值用null并给出原因，不能填0或伪造成功。原始SOC保留；当前不启用≥99表显/旁路自动行为。

入口可隐藏/显示仅影响可见性，不能关掉硬件保护或授权检查。当前旁路预留能力显示不可用，不暴露可执行按钮。温控设置只开放已经验证的合法范围，硬件critical trip不可被UI绕过。设置失败回读真实状态，不显示应用成功。系统异常保留安全默认值；详细恢复合同待板级验证。

更新/安装/恢复放第12项单独审查；不向内部存储持久写入。各阶段交接必须带版本、hash、boot、原始日志、物理观察和未通过项。
