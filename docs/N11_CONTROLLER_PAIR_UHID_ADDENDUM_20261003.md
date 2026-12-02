# N11 蓝牙手柄配对 / UHID 阶段补充记录

本记录补充此前 N11 阶段交接文档，不覆盖其冻结快照。本轮仍使用同一 N11-BT-R3 / B6 RAM 启动，未刷写手机分区。以下以实验日志为准，不把连接成功等同于输入验收。

## 实际完成

- R6 重新启动已经审查的私有 BlueZ r4 运行环境，并确认控制器上电成功。
- 在保留扫描的同一客户端会话内，对指定手柄 `8BitDo Ultimate 2C Wireless`（02:00:00:00:00:01）完成配对。日志明确显示 `Pairing successful`、`Paired: yes`、`Bonded: yes`、`ServicesResolved: yes` 和 `Connection successful`。
- 蓝牙协议摘要包含 LE Enhanced Connection Complete / Success、SMP 配对交换、Encryption Change / Success。由此确认本次 BLE 配对及加密实际成功，不能再把 CONFIG_BT_LE 或 CMAC 缺失当作本次阻塞原因。
- 成功连接后，BlueZ HOGP 路径明确报告 `hog_new() Unable to create UHID`。当时没有手柄 evdev 输入节点。
- 单变量加入 UHID 模块：独立候选构建只启用 CONFIG_UHID=m，原内核、原蓝牙模块和 input.conf 保持原状态。部署前核对内核版本、当前 taint=4096、没有 Oops/BUG/panic；RAM 中核对包与模块哈希后 insmod 返回 0。
- `/dev/uhid` 已生成（10:239），且私有 BlueZ mount namespace 内也可见。

## Artifact / 证据

- 候选审查：`artifacts/N11-INPUT-R1/UHID_MODULE_R1_REVIEW.md`。
- 包 SHA-256：`b458d69ac2282bc158ea110317cb9765e1a4b5b5542e4cd1ff4d15647bf68285`。
- uhid.ko SHA-256：`2f650c5fafd889cbd2ba903b9523bc13edccfd2d184f7d6c5604beeccbea5d8f`。
- R6 保留扫描脚本 SHA-256：`13c5e7735aea5084b2a15543f2b566c186ba94eafb978cc2bea8c737e51c56dd`。
- 实验日志目录：`artifacts/N11-INPUT-R1/live-controller-r2/`。
- `r6-start.log`：新服务 PID 2684、上电与实验开始。
- `r6-result-first.log`：配对、bond、服务发现及连接成功。
- `r6-protocol-summary.log`：经过筛选的协议状态，不输出密钥材料。
- `uhid-preflight.log`、`uhid-load.log`：加载前健康检查、双重哈希及模块注册。
- `uhid-namespace-status.log`：实际 HOGP 创建 UHID 失败，以及后续连接失败。
- `uhid-live-gate.log`：私有命名空间可访问新 UHID 节点，配对状态仍保留。

原始 btsnoop / 解码日志保存在手机 /run，可能包含配对密钥，权限与保存范围需保持受限，不应直接贴到公开文档。协议摘要中的 Attribute Not Found 不能单独当作 GATT 故障根因，服务发现已经完成。

## 尚未通过

UHID 加载后主动断开并重新连接；第一轮重连未成功，状态为 Paired/Bonded=yes、Connected=no。连接日志出现 Connection refused，尚未生成手柄节点。随后 80 秒限时重连仍未成功，日志保持 Connection refused，未出现新输入节点（uhid-reconnect-r2-status.log）。已请求用户保持手柄开机，等待该物理操作后继续。

因此本轮只能验收“指定 BLE 手柄配对与加密成功”和“UHID 模块注册成功”，不能验收手柄按键/摇杆、Gamescope 应用消费、重启后配对保持或自动连接。历史 ENOSYS 未在这次成功配对中复现，其具体根因仍未确认。

## 下一步

保持同一服务及手柄开机，验证重连成功后 HOGP 创建输入节点；确认节点名称与 VID/PID，再运行只读采集器并让用户操作按键/摇杆。若失败，先检查 BlueZ HOGP/UHID 第一处错误，不改蓝牙配置、不卸载 QCA 驱动。不涉及音频/电源候选部署。
