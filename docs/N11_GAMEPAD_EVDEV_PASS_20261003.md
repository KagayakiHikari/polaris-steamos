# N11 — 8BitDo 蓝牙手柄 evdev 实测通过

日期：2026-10-03（UTC+08:00）。本记录覆盖本轮重新测试，补充此前配对/UHID 报告。验收范围为同一 RAM boot 中的 BLE → BlueZ HOGP → UHID → HID → evdev，尚不代表 Gamescope 应用、Steam 或全部手柄功能验收。

## 结果

用户保持手柄开机后，目标 02:00:00:00:00:01 重新连接成功，产生 `8BitDo Ultimate 2C Wireless` 输入节点，Bus 0005 / Vendor 2dc8 / Product 301b / Version 0001，event3。BlueZ 日志确认 `HoG created uHID device`。这是实际输入节点，不是只完成配对或虚拟注入。

同一 60 秒只读采集器测试 r6 返回 RC=0，采到 **207 条轴事件、32 条按键边沿**。用户执行了实际按键与摇杆操作；采集器无注入、无 EVIOCGRAB，过滤掉键盘键码。

| 控件 | Linux 事件 | 实测范围/结果 |
|---|---|---|
| 左摇杆 | ABS_X=0 / ABS_Y=1 | 两轴 0..255，最后均回到127 |
| 右摇杆 | ABS_Z=2 / ABS_RZ=5 | 两轴 0..255，最后均回到127 |
| 两扳机 | ABS_GAS=9 / ABS_BRAKE=10 | 0..255，最后均回到0 |
| 方向键 | ABS_HAT0X=16 / ABS_HAT0Y=17 | -1、0、1，最后归零 |
| A/B/X/Y | BTN 304/305/307/308 | 各有按下及松开 |
| 肩键 | BTN 310/311 | 按下及松开 |
| 扳机按键 | BTN 312/313 | 按下及松开，与模拟轴同时可见 |

没有正式测试摇杆按压、菜单/主页/附加按键、震动、长时间稳定性、跨 RAM boot 重连、低电量、Gamescope/SDL/Steam 映射；上述项目不能由本次基础事件测试推出。

## 两个必要改进

1. 蓝牙扫描/配对使用保留扫描的同一客户端会话，实际取得 Paired/Bonded/ServicesResolved 与成功加密证据。历史 ENOSYS 的准确根因仍未确认，本次没有修改 CONFIG_BT_LE 或 CMAC。
2. 冻结内核原本未提供 UHID。独立构建只增加 CONFIG_UHID=m，加载审查过的同版本模块后 `/dev/uhid` 注册成功。真实手柄重连时，BlueZ HOGP 通过它创建输入节点。

原私有 BlueZ 服务只维持900秒，且配对状态位于私有 tmpfs。为继续人工测试，先把配对数据库保存到手机 RAM 的 0700 目录、0600 文件，再由同包/同配置/同900秒期限的新命名空间恢复。新服务 PID3260、starttime2700591；重连成功并再次生成节点。密钥不输出到报告、不复制到主机或 NFS/UFS。该措施只保证同一 boot 的测试衔接，不等于持久配对。

## 可追溯 artifact

- 详细 UHID 审查：`artifacts/N11-INPUT-R1/UHID_MODULE_R1_REVIEW.md`。
- uhid.ko SHA-256：`2f650c5fafd889cbd2ba903b9523bc13edccfd2d184f7d6c5604beeccbea5d8f`。
- 只读采集器 SHA-256：`bb99b70f7af0a1e1ae78de13b05205253306264dcf0a636e9e06c6c336f36ebb`。
- RAM 配对状态衔接脚本 SHA-256：`66078e95487e07b89a316157af068f86ea5987231cbbc7664f789dbe363dc1e4`；审查见 `live-controller-r2/BOND_RESUME_REVIEW.md`。
- 原始事件 r6 SHA-256：`67a4c32fc87569d56951d0c8c644a2749f22a18082a2db070f120d19285512ca`。
- 主机与手机完全一致的安全证据包：`artifacts/N11-INPUT-R1/live-controller-r2/controller-evidence-r3.tar.gz`，SHA-256 `a3dd0741fce5699d9a22a733408be4463e8e9a90d6f2d0c2b2507817c0265f96`。含输入设备信息、筛选后 HOG 日志、r6 完整事件与 RC，不含配对密钥、原始 btsnoop 或 bond 数据库。
- 解压副本：同目录 `controller-evidence-r3/`。r6 239 条事件与计数一致；按事件轴统计范围如表。
- r1 只采到8条 A/B/X/Y 边沿；早期 r2/r3 没有事件。保留这些未通过/不完整结果，最终验收仅依赖 r6。
- 用户重新测试时，已有只读采集窗口与 r6 部分重叠；二者无 grab，互不消费对方队列。统计只计算 r6，不把重复记录合并。

## 设备与安全状态

同一 N11-BT-R3/B6 RAM boot、kernel 7.1.0-rc1-sdm845-g85f1df2a4ec7。本轮健康检查未见 Oops/BUG/panic；taint 一直4096，没有新增变化。没有卸载 QCA 驱动、刷写/擦除/格式化分区、修改 GPT 或 bootloader。旧 UHID 缺失导致的失败与新成功结果均保留。

## 下一项验收

在正常方向的 stock Gamescope 直接 DRM 会话中运行最小手柄可视化客户端，确认按键和摇杆能让应用画面变化。必须将“底层 evdev 输入通过”和“应用消费输入通过”分别记录；不能用触摸/Wayland seat 测试替代手柄验收。
