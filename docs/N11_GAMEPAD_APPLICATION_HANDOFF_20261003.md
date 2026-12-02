# N11 蓝牙手柄 / Gamescope 应用输入阶段交接

日期：2026-10-03，UTC+08:00。本记录汇总本轮继续推进、重新测试手柄及 LS/RS 专项工作。权威基础仍是原 N5C 与已验收的图形栈；本轮只恢复其 RAM 测试条件并补充手柄验收，不更换内核、Mesa 或 Gamescope，也不自动并入主线验收文档。

## 本轮结论

1. **8BitDo Ultimate 2C Wireless 的 BLE 配对、加密、HOGP/UHID/HID/evdev 输入链已实测通过。**
2. 常规按键、方向键、双摇杆和双扳机已取得完整真实事件证据。
3. **LS/RS 摇杆按键已实测通过。** 每个各3次按下、3次松开；现有 HID 驱动已支持，无需新增内核驱动。
4. Gamescope 直接 DRM 下的手柄测试应用 R1 完成180秒限时运行，并接收1288条轴事件、80条按键事件；R2 增加 LS/RS 指示灯并完成180秒限时运行，客户端RC124、Gamescope RC0；本次没有新的按键操作，也未收到实体画面确认，所以界面反馈尚未验收。不能用应用事件计数代替人工显示验收。

## 冻结基础 / 当前运行方式

同一 N11-BT-R3 / B6 RAM-only boot，kernel `7.1.0-rc1-sdm845-g85f1df2a4ec7`，Arch NFS RO root、systemd PID1。未 flash/erase/format、未改 GPT/bootloader、未持久写入手机存储。原 Bluetooth 模块和 rampatch/NVM 保留；本轮未卸载 QCA 驱动。

新增 UHID 是独立精确版本模块，原触摸 RMI4 模块是恢复既有验收前置条件。Graphics 使用原 stock Gamescope（SHA cdc5e10fd84f590c6c37fc89637b8d83d7a700f23aecbb53fba9057dbb86bea7），保持 `gamescope_drm_debug_disable_explicit_sync=1`、`--backend drm --force-orientation normal`，不经过 Weston，不使用 session-active 修复候选。

## 配对与输入证据

目标：02:00:00:00:00:01，名称 `8BitDo Ultimate 2C Wireless`，BLE Public、HID服务1812，input Bus0005 / VID2dc8 / PID301b / version0001。配对会话实际出现 Pairing successful、Paired/Bonded/ServicesResolved=yes，协议摘要显示 BLE连接与Encryption Change成功。

此前只得到配对/服务发现时，BlueZ 明确报 `Unable to create UHID`。加载审查过的 `uhid.ko` 后产生 `/dev/uhid`；用户保持手柄开机后重连，BlueZ报告 `HoG created uHID device`，生成 event3。配置 BT_LE 在该冻结源码中只关联 ISO 等功能，ATT/SMP并未缺失；CMAC算法也实际存在。历史 ENOSYS 准确原因仍未确认，不能将本轮成功归因于没有实施的配置修改。

### 常规输入重新测试 r6

60秒只读采集，RC=0，207条轴事件、32条按键边沿，源日志 SHA256：
`67a4c32fc87569d56951d0c8c644a2749f22a18082a2db070f120d19285512ca`。

| 控件 | Linux事件 | 实测 |
|---|---|---|
| 左摇杆 | ABS0/1 | 两轴0..255，回中127 |
| 右摇杆 | ABS2/5 | 两轴0..255，回中127 |
| 双扳机 | ABS9/10、BTN312/313 | 模拟量0..255且按下/松开 |
| 方向键 | ABS16/17 | -1/0/1，回零 |
| A/B/X/Y | BTN304/305/307/308 | 按下/松开 |
| 肩键 | BTN310/311 | 按下/松开 |

早期r1只采到8条 A/B/X/Y 边沿，r2/r3无事件，不算完整验收。保留失败/不完整日志。用户要求重试时与既有只读窗口存在短暂重叠，采集器无 grab，统计只取单独 r6，未合并重复事件。

### LS/RS 专项

用户分别按左右摇杆3次。60秒采集RC=0，BTN317（BTN_THUMBL/LS）和BTN318（BTN_THUMBR/RS）各3次按下、3次松开；共12条按键边沿与36条伴随轴事件。源日志SHA256：
`72f5d415d394e5678e925b2d12d790b3f72b7e4de5c4917f1988771e5efc0dc9`。

此前未专门指示摇杆按压，界面也没有 LS/RS 指示灯；这不是已证明的内核驱动缺失。R2只在R1绘制代码增加两行LS/RS指示，绑定已证实的317/318，未改事件驱动。

## 临时 BlueZ 生命周期

私有BlueZ r4命名空间最多900秒，/etc和/var/lib均私有RAM，N5C父root不写。配对数据库随其tmpfs退出丢失，因此保存到手机 `/run/n11-bond-state-r1/private-state.tar.gz`（父目录0700、文件0600），在同包/同配置的新私有服务启动前恢复。启动新服务前按ready文件PID/starttime核对旧owner，正常终止并等待ready文件清除，避免重叠服务。

衔接脚本SHA256：`66078e95487e07b89a316157af068f86ea5987231cbbc7664f789dbe363dc1e4`。多次同boot服务重启后重连并重新生成event3成功。它不是跨boot配对持久化或自动重连产品方案。配对密钥和原始btsnoop不输出、不导出到主机/NFS/UFS。本报告证据包只包含筛选日志和手柄事件。

## 应用构建与逐项恢复前置条件

最小 Wayland SHM 客户端，显式只读打开event3，拒绝不匹配 VID/PID。不使用 uinput，不 grab，不注入。它自己读取 gamepad evdev；不能描述为通过 wl_seat 转发摇杆，也不能描述为 SDL/Steam 输入验收。画面由 Gamescope 合成到 DSI实体屏幕。

- 交叉构建使用保留的 N5C ARM64 sysroot与原Wayland协议输入；无新包安装。
- 手机loader --list解析Wayland/libc/libffi；LD_BIND_NOW=1对非法路径的安全拒绝测试返回65，确认实时依赖符号可解析且未打开输入。
- R1 binary SHA：`943a5528cc4381375af2cb4af33230c4a209645847a48400069ed31f4a0f6762`。
- R2 binary SHA：`9b5e4ce2e8f7e899533aea4e84a6b4db2f4368bba5439e27a126b7531e94a7f5`。
- 原stock Gamescope/六个runtime压缩包/Xwayland私有wrapper按旧hash恢复到/run，后补原有reaper addendum。

按第一处失败节点逐步恢复，未同时修改多个假设：

1. 初次启动GPU/DSI初始化成功，libinput无设备，客户端未开始，Gamescope断言RC134。此boot只装载蓝牙环境，没有既有触摸前置条件。
2. 只恢复原N10 `rmi_core.ko` → `rmi_i2c.ko`，二者RC0，注册Synaptics S3330 event4；手柄仍event3。但libinput仍无设备。
3. 查询发现 systemd-udevd 原本在N5C中被runtime mask，未运行，触摸缺少ID_INPUT属性。保持mask不变，手动限时运行udevd，等待control socket，再只trigger event3/event4；触摸得到 ID_INPUT_TOUCHSCREEN=1。此后Gamescope通过输入初始化。
4. 下一失败是 `gamescopereaper` 不存在。恢复原已审查addendum SHA `8ebe2e7cb18780c6847c0a53692999cbcf83039fc3bf49343a880d7798cd6e79` 后，原应用R1才成功开始。

`/usr/share/libinput` quirks缺失告警本身未阻止有属性的触摸设备初始化，不将它误认作必须先改的软件根因；未设置 WLR_LIBINPUT_NO_DEVICES=1 掩盖设备缺失。

## R1 技术运行与收尾

- 客户端开始uptime28580.25，fullscreen configure540x1080，Gamescope DSI-1实际模式1080x2160@60。
- 应用1288条轴事件、80条按键事件，SYN_DROPPED=0；这些是应用消费事件的技术证据，不是每个事件均上屏的证明。
- 客户端180秒计划超时RC124，Gamescope退出RC0；没有以timeout当作自然退出RC0。
- 退出仍有 Xwayland Broken pipe 与 `drmModeRmFB failed: Bad file descriptor`，故完整session teardown/fbcon恢复问题未关闭。
- firmware_class.path逐字恢复为 `/run/n11-bt/firmware`，seatd/图形客户端/Gamescope已退出，限时udevd和receiver按身份核对停止；N5C udevd仍masked/inactive。
- 健康证据：taint4096未变，failed units0，sda–sdf全部非时间块统计增量0，所读温度约38.1–40.8°C。只属于这段测试观测，不等于温控策略完成。

R2初次客户端脚本为CRLF，shell在 `set -u` 前置解析失败；保留原文件和manifest以及失败日志。将同逻辑文本只改为LF后重新hash部署：
`31fcf83baf3e9f71c1bd6597fd2dac5b164b4d86ca555434b70dc14ed64a20b4`。
原agent客户端hash e65f... 仅代表保留的失败版本，不能与实际LF版本混用。bash -n对这种CRLF参数问题不足以验证运行。

R2重试前发现退出后残留udev control socket文件但无监听者；核对无活跃Unix监听后只删除该RAM socket，重启限时udevd并只trigger两输入节点，再运行同R2 app。未改N5C runtime masks。

## Evidence / 接手路径

- `docs/N11_GAMEPAD_EVDEV_PASS_20261003.md`：常规evdev专项报告。
- `artifacts/N11-INPUT-R1/live-controller-r2/`：root本轮命令、实时日志、审查与传输记录。
- `controller-evidence-r3.tar.gz`：SHA `a3dd0741fce5699d9a22a733408be4463e8e9a90d6f2d0c2b2507817c0265f96`，phone/host一致，含r6完整事件。
- `gamepad-app-evidence-r1.tar.gz`：SHA `be3399f0cb21f61b046452a3fa1d1e69546e5433a40a920c1ded6458a7434570`，phone/host一致，含应用完整日志、各前置失败、RC与健康证据。
- `artifacts/N11-DIRECT-DRM-R1/gamepad-viewer-r1/`：R1源码/构建/manifest；目录中旧R4复制参考材料明确不作为新输入证据。
- `artifacts/N11-DIRECT-DRM-R1/gamepad-viewer-r2/`：隔离R2源码/构建/manifest，R1未改。实际客户端LF快照在root实验目录 `gamepad-viewer-client-r2-lf.sh`。
- 源码审查、LF补丁与实际部署hash以root证据为准；agent文档是当时的host artifact审查，不自动代表之后的真机验收。

## 剩余验收

R2已收尾，但实体屏幕反馈仍待用户确认/复测；之后需要独立新RAM boot复验，确认模块/运行包/udev/蓝牙/应用顺序可重复。菜单/主页/附加按键、震动、电量、长稳、SDL映射、Steam输入仍未验收。键盘尚需指定型号并单独配对；音频/电源/温控/suspend候选仍未真机关闭；Gamescope session-active修复候选已构建但未部署，本轮没有顺手更换它。

## 最终补充状态

R2证据包 `artifacts/N11-INPUT-R1/live-controller-r2/gamepad-r2-evidence.tar.gz`，phone/host SHA256一致：`92debbe83d1deb2b024dfa6db4cc80dd44538590e34706d00950fa89d668d6fb`。含LS/RS专项完整日志、R2实际LF入口、原CRLF失败、RC和最终健康状态，不含配对密钥。LS/RS原始日志hash与已记录72f5...一致，每个按键的press/release分别为3/3。

R2客户端日志仅有DEVICE_MATCH与VIEWER_START，没有新的事件。它不能支持LS/RS画面已经响应的结论；也不能从未冲刷的stdio缓冲推断未配置surface。现阶段明确保留视觉验收缺口，下一次应先确认用户能立即操作并观察，再开始限时界面测试。

## 2026-10-03 later continuation — cross-boot application input update

The preceding paragraph records the earlier R2 snapshot and remains historical. The later `artifacts/N11-INPUT-CROSSBOOT-R1/crossboot-pad-03` run used the same R3 viewer in independent boot ID `00000000-0000-4000-8000-000000000006` (prior boot `00000000-0000-4000-8000-00000000001e`), lasted the planned 180 seconds, and ended client/Gamescope RC=0 with 2261 `SYN_REPORT`, 5073 ABS and 108 KEY events. The user confirmed normal visible response and LS/RS response on this later run. `SYN_REPORT` counts input reports, not display FPS.

Together with the earlier independent-boot application run this upgrades the **technical gamepad application-input path** to cross-boot scoped PASS. The inspected prior-boot package confirms the prior client/Gamescope run and counters, but does not retain a separate user visual-confirmation record; thus human-confirmed physical feedback is directly evidenced for the later run, not independently demonstrated in both boots. `crossboot-pad-01` (missing touch/udev prerequisite) and `crossboot-pad-02` (wrong early Xwayland wrapper) remain failed attempts; `crossboot-pad-03` restored the reviewed wrapper. This does not change the direct-evdev implementation boundary and does not validate SDL/Steam Input. See cross-boot input mainline merge（本地归档）.

最终手机仍在同一Arch/systemd RAM会话，UHID与RMI模块保留。图形/Gamescope/seatd/限时udevd/BlueZ/receiver已停止，固件搜索路径恢复，N5C的udevd mask保持原状。RAM内仍有审查过的运行包与0700/0600配对状态，重启后丢失。健康检查uptime29573.18、taint4096、failed units0、NFS4.1 RO、sda–sdf块读写/discard增量全部0、无Oops/BUG/panic。DRM退出BadFD、Xwayland Broken pipe继续保留为技术债，不因RC0标成干净session退出。
