# AULA 同 boot 重连与输入生命周期复验

状态：AULA 同 boot 完成等待流程下的两次重连、保持窗口及重连后应用输入 **SCOPED PASS**。第二次独立 boot 的自动显示恢复已准备、尚未运行。此文件不替代已有主线 merge 报告。

## 不变条件

同一 B6 RAM-only 镜像、boot ID `00000000-0000-4000-8000-000000000006`。未修改 kernel/DT/固件，不卸载蓝牙模块，不持久写入手机储存，不重启 WSL/NFS。AULA 已有 bond 地址 `02:00:00:00:00:06`，只进行 connect/disconnect，未重新配对。bond 留手机 RAM，mode600，未导出。

## R3：不能按采样脚本的 PASS 接受稳定重连

有界 BlueZ 上轮已到期，恢复原 RAM bond 后初连成功；两次受控断开/连接后的 60 秒保持窗口各有 12 个状态样本，最终连接/HID 都存在。

但是 retained CLI 第一轮记录 `Failed to connect ... le-connection-abort-by-local`，Connected 发生短暂 no/yes 后自行恢复。5 秒状态采样漏掉了中间变化。因此 `SAME_BOOT_TWO_RECONNECTS_60S_EACH_PASS` 只表示采样窗口，不是稳定重连验收。首错及完整 CLI 保留。

随后 Gamescope 应用 keys-reconnect-r3：120 秒，0 presses / 0 releases，client=0、Gamescope=0，用户反馈无响应。旧的 `KEYBOARD_SYNC_FULL_SESSION_PASS` marker 只检查了 RC/退出错误，并未要求输入计数大于零，不能作为应用输入 PASS。

检查发现 udevd 已过期；蓝牙 Connected:yes，重新建立的键盘 event3 没有 ID_INPUT_KEYBOARD 分类。恢复原有界 udevd、对实际 AULA 节点重做分类后，沿用同一 ELF/客户端/参数的 keys-reconnect-r4：完整 120 秒、64 presses / 64 releases，client/GC=0，用户确认正常。支持将这次应用无响应与设备分类生命周期联系起来，和蓝牙瞬时 abort 分别追踪。

## R4：明确完成等待后的有界重连

相对 R3 运行流程，仅把断开后的等待门禁改为：CLI `Disconnection successful`、Connected:no、旧键盘 HID 节点消失全部满足后再 connect。测量额外要求 `Connection successful`，任何 `Failed to connect/disconnect` 拒绝验收，防止后续自动恢复掩盖失败。

为避免在实验中超时，先从同一 RAM bond 刷新有界 BlueZ；因此并非完全无其他时间/服务因素的因果 A/B 对照。成功只能作为完成等待流程的可用性证据，不能证明竞态是唯一根因。

R4 monitor SHA256：`ee468c35e6df0ea63ee74829b4064c7b652f8e67ce0f0850f39bf8730ecf40eb`。初连及两次受控重连均返回 Connection successful，无 Failed；每个连接后保持约 60 秒，每 5 秒检查 same boot/namespace owner starttime/Paired/Bonded/Connected/正确 HID name。monitor=0，`SAME_BOOT_TWO_COMPLETED_RECONNECTS_60S_EACH_PASS`。保留事件头、status/reason/address/handle/interval 的 HCI 白名单诊断，未保存 ACL/ATT/HID 输入 payload。

这不验收长时 RF、键盘关机再唤醒、自动重连全部路径、所有随机地址变更、持久 bond 跨 boot，或所有蓝牙异常。此前配对后首断仍未确定根因。

最终 keys-reconnect-r4-final 同一 Gamescope sync 候选、R3 client/ELF，KEYMAP_READY 后完整运行 120 秒，press/release 各 65，client/GC=0；用户确认画面响应正常。无列出的 seatd/dispatch/assert/RMFB 错误，无候选/seatd 残留，firmware path 恢复。新增验收门禁要求输入计数大于零且 press=release，结果 `POST_RECONNECT_APP_AND_EXIT_PASS`。

CLI 完整计数：3 个 Connection successful、2 个 Disconnection successful、0 个 Failed to connect。HCI 白名单对应两次目标 Disconnect Complete 状态 Success(0x00)，理由 Connection Terminated By Local Host(0x16)；随后两次目标 LE Enhanced Connection Complete 都为 Success(0x00)。同一输出里的 MGMT reason 0x02 与 HCI reason 0x16 属于不同编码，不混用。首个初连有发生在 btmon 开始前的可能，不宣称其完整 HCI 序列已捕获。

这组证据接受的是同 boot、已有 bond、明确完成等待、udevd 存活条件下两次受控重连后的可用性。未接受键盘关机/休眠自动重连、永久稳定性或底层根因已关闭。

## 证据与隐私

`artifacts/N11-INPUT-CROSSBOOT-R1/aula-reconnect-r3-r4-evidence.tar.gz`，SHA256 `03473c670ab7753f0b23b902d3a28b2fd1dd854001979f8a313f64451f55c8fc`。手机/主机一致，20 个显式公共文件，安全路径检查后解压。包括 R3 的中间失败、0 输入失败、分类恢复后的 64/64、R4 完成等待、HCI 状态白名单与最后 65/65 应用结果。不包含 bond/key/passkey、密码、文字或原始输入 payload。

Host-only GPT-6 Luna RCA：`artifacts/N11-INPUT-CROSSBOOT-R1/aula-reconnect-rca-r3.md`，竞态仅为候选解释，未改设备。最终数字以原始 artifact 为准。

## 后续验收顺序

完成并归档最终应用结果后，执行已准备的 `artifacts/N11-TEARDOWN-CROSSBOOT-R2` 同一冻结镜像/自动恢复 R2 入口独立启动。需要用户手动进入 Fastboot。只有两项按上述有限范围稳定后，才收尾 N11 并进入音频 ADSP/machine DAI/扬声器，再电源、FEX、Steam、Proton。

Codex compaction 仅为工具链记录，当前对话恢复可用，不纳入设备根因。KD mode 报告解读勘误见新阶段目录 `KD_MODE_INTERPRETATION_ERRATUM.md`；已有冻结文档/manifest不改写。
