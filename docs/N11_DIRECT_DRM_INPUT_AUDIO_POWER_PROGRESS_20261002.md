# N11 — 独立 Gamescope、输入与音频/电源开发记录

本轮按用户授权继续推进 direct DRM、输入、音频、电源/温控/suspend。结果以实际验收范围为准，不把源码存在或设备注册写成完整功能通过。本记录仍在更新，原N5C权威基线和旧冻结artifact不修改。

## 已验证：独立 Gamescope 直接出图

使用已审ARM64 Gamescope3.16.31 stock，没有混入seat-v7 patch；seatd/non-VT、冻结Turnip/runtime和现有implicit-sync兼容设置。`--backend drm`直接经libseat获取session与`/dev/dri/card0`，选择DSI-1 1080x2160@60，native Wayland client连gamescope-0。没有Weston。

固定vkcube6000帧从uptime2290.63到2391.14，client/Gamescope/launcher均自然RC0；用户确认“能看到旋转立方体”。firmware路径恢复cmp0、图形和seatd停止、内部block delta0。此结果为**单boot direct DRM rendering scoped PASS**，并非完整持久session产品验收。

Immediate flips不支持仅缺少atomic async flip capability，普通atomic继续。退出后`drmModeRmFB Badfiledescriptor`保留为资源清理债务；不能据RC0宣称KMS/fbcon完整恢复。

## 输入：真实触摸已到达，准确性仍在定位

同一stock DRM，`--default-touch-mode4`透传，冻结Weston simple-touch原客户端120秒观察。协议记录32down/534motion/32up与client attach/damage/commit；Gamescope/launcher0、client124是计划超时。用户报告“触摸有反馈，但位置或画面错误”，照片显示中央小白色窗口。该客户端固定600x500，窗口尺寸与坐标误差必须分别验证，不能误判SHM黑屏，也不能直接验收完整触摸。

下一实验是全屏标靶client，接受xdg configure的尺寸、绘制标靶、记录目标位置/实际触摸坐标。先不改Gamescope输入转换或内核，以真实测量确定问题。

## 并行准备：蓝牙与音频、电源

用户外设为蓝牙键盘/手柄。冻结DT有WCN3990 serial子设备，尚未绑定；exact-release蓝牙/HID模块与Polaris特定NVM正在隔离准备。Gamescope keyboard/touch走libinput；手柄由应用/Steam Input通过HID/evdev读取，不等同于Wayland触摸协议。

CPU两个qcom-cpufreq-hw schedutil策略、22thermalzone和psci_idle已可读。尚无实时power_supply/声卡/remoteproc设备。Polaris mainline sound节点未完整描述、ADSP disabled；下游资料指向TI TAS2559/QUAT_MI2S，不套用其他SDM845板的TFA路由。单独准备ADSP启用与正确firmware候选，之后再独立验声卡/扬声器。

suspend只有freeze/mem[s2idle]接口证据，没有真实睡眠恢复验收。当前NFS root和USB调试依赖使直接睡眠难以诊断，准备RAM根与唤醒恢复实验后再执行；不会把接口存在写成PASS。

## 首轮证据

原始归档（本地归档） SHA256 `af3b84867c86b20a5d5b1f5b5350d075bb258697ee46ac40958a35928b4cf6ea` 手机/主机一致。保留stock DRM和touch日志、RC、seatd、固件路径备份、启动脚本和收尾状态。用户照片与异常反馈保留在live-r1。下一实验独立路径，不覆盖首轮失败/异常证据。

## 更新：真实蓝牙与温控、全屏标靶实验
已指定外设8BitDo Ultimate 2C Wireless，尚未配对。exact-release九个蓝牙模块校验后在RAM中加载；QCA UART固件与Polaris板NVM传输完成，hci0注册，但Linux core初始HCI Reset0x0c03超时-110。RO debugfs计数：sent_wakes4501、recv_wake_acks0、tx_state1、rx_state0。说明第一失败边界在IBS唤醒握手；仍未区分固件配置/UART通信原因。firmware搜索路径已恢复cmpPASS，无BlueZ/扫描/配对。
短温控CPU0负载测试最终LF修正版本RC0，计划8秒负载timeout124、峰值45.1C、恢复40.1C，policy0升1766400kHz后降748800kHz。仅短时DVFS/温度可读观察，不验收长期温控、电池、suspend。首轮脚本尾部CR导致总RC127的原始证据保留。
Touchgrid R1通过artifact/hash/目标LD_BIND_NOW gate后运行：stock direct DRM不变，替换fullscreen标靶client。configure0x0/fullscreen_state0，fallback540x1080；用户仍报告画面或触摸位置错误，当前不验收准确性。目标日志/用户说明仍在采集。
ADSP-only DT已离线重建：未修改baseline与B6提取DTB逐字节相同，candidate仅ADSP启用与firmware-name两字段，内核/config/Image不变；exact-release远端处理器模块closure正在独立构建，尚未部署。

用户进一步说明R1异常为横竖分辨率颠倒。源码DRMBackend::UpdateEffectiveOrientation在无panel orientation时内部portrait默认270，drm_set_mode会转置宽高。R1 client124(计划timeout)/Gamescope0/launcher0 FWcmp0。R2仅增加--force-orientation normal，root和Luna artifact review通过，沿用同一binary尺寸和touchmode，独立日志/RC路径。R2已启动，等待真实五点结果；不可提前称方向/触摸修复。

R2正常方向：用户确认方向正确/全屏/五点位置正确，但raw坐标3hit2miss，不能宣称五点quantitativePASS。client0自然退出后Gamescope134，wlroots session销毁active.listener_list断言及close device Transport endpoint not connected；root检查FWcmp0且所有graphics/seatd停止。该退出问题独立保留，不掩盖RC。
R3相同normal配置复验，用户要求重新试。初次TLhit后再次点击TL被工具计为TR，造成目标顺序错位。下一诊断工具修改仅MISS不推进，允许重试目标，不改Gamescope/内核触摸坐标变换。

R3client124计划超时/Gamescope0/launcher0，FWcmp0，全部内部block deltas0、taint4608。当前systemd degraded由两项systemd-rfkill service/socket failed导致：加载BT模块自动触发rfkill状态保存，RO /var/lib禁止STATE_DIRECTORY创建。此为当前实验会话新增限制，未改N5C冻结baseline；不能写failed units0，下一BT私有运行方案应隔离该持久状态保存。

R4真实验收：normal方向、同stockDRM/passthrough、容错五target harness。targets5/hits5/attempts6/miss_attempts1，五hit误差11.26/3.61/17.55/14.73/9.30 clientpixels（threshold32.40），用户确认全部绿且位置正确。client/Gamescope/launcher0。此为同boot directDRM五点触摸mapping scopedPASS，非multitouch/keyboard/controller或跨boot完整验收。R2自然退出134仍独立保留；R4自然退出0说明断言并非每次必现。

蓝牙R2单rampatch候选仅复制到RAM并校验，未真正加载：卸载original hci_uart触发kernelOops pc tty_set_termios，经ttyport_set_baudrate/serdev_device_set_baudrate/qca_power_off/qca_serdev_remove；hci_uart停在Unloading/refcnt-1。脚本139，FW路径已恢复cmp0。此会话停止所有实验，不能把此结果当候选固件失败/成功。完整原始日志归档live-evidence-r2/phone-evidence.tar.gz，手机/主机SHA082d7e1e44ba3c3cd13b630d148344a7d26b014fecb65e59643ba7b27929582d一致。已请求人工Fastboot，下一freshRAMboot用原冻结镜像/原模块，只改rampatch，避免故障后卸载路径。

Fresh R3：同冻结B6镜像/原N5C全stage(含step11)/原9modules，RAM先放rampatch候选2410840...，NVM仍12b6244...。uptime138.32 QCAsetup→139.745 completed；15秒后未观察0c03 timeout，IBS sentwake1/recvACK1/recvwake1/sentACK1，握手恢复。taint4096，无WARN/Oops，blockdelta0，failedunits0。蓝牙firstbind故障与rampatch版本差异强相关，HCI完整能力/readadapter/pair/HID尚待用户态验证，不能把无timeout当完整输入PASS。FWsearch暂指RAM候选以允许后续poweron请求固件，需试验结束恢复。FreshR3未加载RMI/graphics/ADSP，前轮不健康会话不再用于实验。

BlueZ5.87 btmgmt readonlygate：signedutils package/7ELFclosure后target运行info，status0x11 InvalidIndex（工具自身RC0不代表command成功）。进一步config明确Unconfigured controller、missing public-address，extinfo同0x11；配置输出index前缀hci62528显示异常，不能据此前缀判断kernel实际id。真实/sys/class/bluetooth/hci0存在。当前blocker为缺少public BDADDR，配对尚未尝试。
Kernelmgmt SET_PUBLIC_ADDRESS分配hdev->public_addr并排队HCI_CONFIG；WCN3990 qca_setup选qca_set_bdaddr，发送0xFC14。待核volatile边界和btmon实际event再做RAM地址配置。上游 [BDADDR property quirk](https://example.invalid/redacted)说明WCN3990每次HCI up非持久setup；另有 [2026年FC14等待事件修复](https://example.invalid/redacted)，其提供WCN7850证据，不能直接视作3990已证明bug。

临时地址oneshot：MGMT SET_PUBLIC_ADDRESS成功，重新info得到hci0 Primarycontroller/version9manufacturer29、BR/EDR+LE等features、missingoptions空；后续完整HCIinit/readfeatures正常。btmon真实FC14两次均CommandComplete0x0e/status0，无timeout；不把WCN7850上游patch当本机必需修复。taint4096、failed0、blockdelta0。地址为host随机生成02前缀临时实验identity，未读取OEMidentity/写UFS，蓝牙bondstate后续仅RAM。完整monitor/btsnoop尚待归档。当前尚未pair/HIDinput。

## 2026-10-03 continuation: long-gap recovery

- User requested continuation; controller pairing mode explicitly confirmed ready.
- WSL had stopped after a multi-hour gap. Recovered NFS on boot ID `00000000-0000-4000-8000-00000000001f`; keepalive Windows PID50496, LinuxPID373. Existing server IP/RO export/portproxy unchanged.
- COM16 live check: frozen kernel `7.1.0-rc1-sdm845-g85f1df2a4ec7`, systemd failed units0, taint4096, thermal_zone0 39800mC. hci0 remains powered, temporary RAM address02:00:00:00:00:07, missing configuration optionsnone. This is healthy continuation, not a fresh boot.
- Archived address btmon/btsnoop, full current dmesg, module/state/block checks and saved firmware-path baseline. Host/phone archive SHA256 both `12211b196789ada62612f1b9aca29b942b6e1d01d01da848525e2feaadded553`; five safe relative members. Evidence: `artifacts/N11-INPUT-R1/resume-20261002`.
- Private BlueZ deployment remains gated: old r2 payload hash7e4ec1... does not include the evidence-preserving cleanup claimed by its review. Agent tasked with synchronized rebuild and review before root deploys.
- WSL `/tmp` source/build directories were lost. Gamescope session-listener candidate must be reconstructed in persistent experiments storage; no candidate binary is claimed yet.

### Private BlueZ first live launch: failed before daemon start

Final corrected address-forwarding bundle SHA `ec09dcb3030440ab7b4209aca5c2005f4c5a0f806aaa636edf7fff6bcb7d6e3c` passed phone package/manifest gates and launch, but readiness failed. `cp -a /etc/.` returned permission errors for root-private files under NFS root_squash. No readiness marker and no Bluetooth daemon trial/scan/pairing yet. Cleanup preserved log/index archive `/run/n11-bluez-namespace-evidence-1395.tar.gz`. Taint remained4096. Evidence `artifacts/N11-INPUT-R1/live-private-bluez-r1/{stage-start,readiness}.log`.

Next change limited to private /etc population (minimal public NSS/config prerequisites rather than copying root-private files); export root_squash stays unchanged. Old candidate is not claimed runtimePASS.

Readonly power/audio gate confirms `freeze mem`, `[s2idle]`, no registered RTC, no power_supply, no `/proc/asound/cards`. No audio/suspend acceptance inferred.

### Minimal public /etc retry (r3)

- Live prerequisites PASS: passwd/group/nsswitch.conf readable0644; machine-id readable0444,33bytes. r3 archive SHA `82c9b46ee3c13a7074684c9487d594e211c43420dbb1617bde0df89731256457`.
- Initial upload was refused because the bounded receiver expired; target SHA gate rejected stale `/run/n9-incoming`, so no old archive was executed. Receiver restarted, archive hash and embedded manifest verified, then launch.
- /etc population passed. Next first failure: D-Bus daemon rejects `--system --config-file=...` as two configuration selections. No bus socket, no BlueZ daemon/readiness/pairing. Cleanup archive `/run/n11-bluez-namespace-evidence-1479.tar.gz`; taint4096.
- Next candidate changes only removal of `--system`; private config already declares system bus type. Require actual bounded host private daemon start in addition to config parsing before deployment.

### Private BlueZ r4: live service PASS (not controller input PASS)

Archive SHA `1f05ba6c0072023182c51565934551cebe745ce02e9600f4c19a130db190ec5d`, signed package bytes unchanged. Single functional change from r3: remove `--system`, retain custom system-bus XML. Actual host private daemon/GetId/cleanup test passed first.

Phone manifest and launch succeeded. OwnerPID1564/starttime2117610 verified against live `/proc`; mountnamespace4026532611 differs from PID1's4026531832. Private `bluetoothctl show` reports expected temporary adapter02:00:00:00:00:07, BlueZ5.87, poweredyes, no new taint (4096). This closes userspace daemon bootstrap only. Initial adapter Pairable=no. Discovery now bounded20s; only user-named controller may be paired. Evidence `live-private-bluez-r4/readiness.log`.

### First controller discovery measurement

Private BlueZ discovery ran20s, toolRC0, discovery-start and real nearby advertising events observed. No named8BitDo controller observed, so **no pair/connect/trust operation executed**. User was asked to renew physical pairing mode after preparation delay. `bluetoothctl show` after discovery RC0/poweredyes/discoveringno, taint4096/no new HCI initialization failure. Nearby-device identifiers are diagnostic log data only; not project hardware inventory or pairing authorization. Evidence `live-private-bluez-r4/{scan-start,scan-result,radio-health}.log`.

ADSP archive re-review confirms20 manifest items and 6 PAS closure modules; archive SHA `8fac6c7bf513e84707a18d70d3e480dc539339bcfc2ae1fe90824c9d8efb9879`. Corrected deployment plan uses `/run/n11-adsp`, absolute insmod and temporary firmware-class search path; no `/lib` or RO NFS base writes. ADSP-onlyboot not yet executed.

### RTC single-variable runtime registration PASS — 2026-10-03

- Exact frozen module imports35/35 resolve (vmlinux/config provenance recorded in `rtc-module-abi-audit.json`); no dependencies, exact vermagic. Archive31e9304f…0e5950; module2eec8a7d…2bb0d7. Script86723fa6…5f0e16.
- On the same healthy B6 NFS session, changed only one loaded driver: `rtc-pm8xxx.ko`, staged in `/run`. No DT/boot change, no alarm, no suspend, no rmmod. Probe legitimately sets PMIC RTC enable register; it is not a zero-register-write operation.
- ProbeRC0, uptime22179.100516 `registered as rtc0`; `/dev/rtc0`, RTC wakeup enabled and PM8941 pwrkey wakeup enabled. Taint4096 unchanged, no Oops/BUG/WARNING/Call trace in final full kernel log, systemd failures0, all six UFS block deltas0, temperature38.1C.
- **Clock side effect**: registration's kernel hctosys automatically set software time from RTC to1970-01-21; RTC calendar is not valid current time. Restored only software CLOCK_REALTIME with `date -u -s` using hostUTC2026-10-02 16:46:57. RTC readback remained1970-01-21/03:46:56. No RTC set-time or `hwclock -w` operation. Log causality uses phone uptime plus host timestamps.
- This closes RTC driver enumeration/registration only; does NOT accept correct RTC wallclock, alarm wake, powerkey wake from sleep, suspend/resume, or low power draw.
- Private BlueZ900s bounded trial has ended, marker absent, logs automatically preserved; controller is currently configured but powered off (expected after daemon cleanup). No controller paired. Re-launch/power-on is required after user renews pairing readiness.
- New full archive phone/host SHA256 `6b1bf71177cf8a5ec07688d8fd7e5d0068393d7f0422bc26496ad88285ba7d77`. Path `artifacts/N11-AUDIO-POWER-R1/live-rtc-r1/phone-continuation-evidence.tar.gz`; safely extracted under `phone-evidence/`. Includes all three BlueZ failure/success cleanup archives, discovery, RTC probe and final kernel/health. No Bluetooth bond-key file contents.

## 2026-10-03 supplemental update — Bluetooth pairing and UHID

This update supersedes only the earlier Bluetooth status snapshots above that said pairing had not yet been attempted. It does not change the N11 audio, RTC, ADSP, suspend, thermal/power, touch, or Gamescope findings.

### Controller pairing — scoped PASS

The specified `8BitDo Ultimate 2C Wireless` (`02:00:00:00:00:01`) was discovered, paired, bonded, service-resolved, encrypted, and connected once in the reviewed private BlueZ runtime. `r6-result-first.log` records `Pairing successful`, `Paired: yes`, `Bonded: yes`, `ServicesResolved: yes`, and `Connection successful`. The filtered `r6-protocol-summary.log` records LE Enhanced Connection Complete/Success, SMP pairing exchange, and Encryption Change/Success. This proves this BLE pairing/encryption transaction; it does not explain the historical `ENOSYS`, whose specific cause remains unresolved.

### UHID kernel capability — PASS; gamepad input — NOT PASS

After the first connection, BlueZ HOGP logged `hog_new() Unable to create UHID`; no gamepad evdev node was present. A single-variable candidate changed only `CONFIG_UHID=m`; the frozen kernel/image, original Bluetooth modules, and BlueZ `input.conf` were unchanged. The exact-release module was loaded RAM-only after version/taint/Oops checks: `insmod` returned 0 and `/dev/uhid` appeared as character device `10:239`. The retained namespace-status log does not independently establish `/dev/uhid` visibility from the private BlueZ namespace, so that subclaim remains **NOT VERIFIED**. Package SHA-256 is `b458d69ac2282bc158ea110317cb9765e1a4b5b5542e4cd1ff4d15647bf68285`; `uhid.ko` SHA-256 is `2f650c5fafd889cbd2ba903b9523bc13edccfd2d184f7d6c5604beeccbea5d8f`.

Loading UHID did not establish a working HOGP input path. The controller was deliberately disconnected; subsequent connection attempts failed (`Connection refused`), and no new input node appeared. Current statuses: HOGP input-device creation **NOT PASS**, reconnect **FAIL / UNRESOLVED**, gamepad evdev/button/stick/D-pad **NOT PASS**, Gamescope input **NOT PASS**, reboot bond persistence **NOT PASS**. Do not equate successful pairing or `/dev/uhid` visibility with controller input.

### Evidence and handling

The detailed sanitized record is [N11 Bluetooth pairing / UHID addendum](N11_CONTROLLER_PAIR_UHID_ADDENDUM_20261003.md); mainline merge: `N11_BLUETOOTH_UHID_MAINLINE_MERGE_20261003.md`（本地归档）. R6 evidence is under `artifacts/N11-INPUT-R1/live-controller-r2/`. The R6 start transcript records the deployed scan script SHA-256 `13c5e7735aea5084b2a15543f2b566c186ba94eafb978cc2bea8c737e51c56dd`; the deployed script bytes are not in the six-entry R6 evidence manifest, so that recorded digest is not independently re-hashed from a retained script file.

Original btsnoop / decoded pairing captures may contain bond-key material. Keep those raw captures in their existing restricted scope; do not copy key material into documentation. The public-facing protocol summary is sufficient for the recorded protocol conclusions. `Attribute Not Found` is not treated as a standalone GATT root cause because `ServicesResolved=yes` was observed.

### Next Bluetooth input frontier

Keep the same reviewed private BlueZ runtime and have the user put the target controller into pairing/connection-ready state; reconnect it and first capture the earliest BlueZ HOGP/UHID error. Only after `Connected=yes` and a real gamepad input node exists should the node name/VID/PID be recorded and a read-only observer used for button, stick, and D-pad checks, followed by application-level Gamescope input validation. If reconnect still fails, diagnose that first error before changing any configuration. Do not blindly modify BlueZ config, rebuild the Bluetooth stack, or unload the QCA driver.

## 2026-10-03 supplemental mainline status — cross-boot input and visible restore

This is a later timeline update; earlier snapshots in this progress file remain historical and are not rewritten. Authoritative merge: N11 cross-boot input/Gamescope mainline merge（本地归档）.

- **Independent RAM sessions:** frozen B6 image SHA-256 remains `4498a77cc145e1768b08ced9d350480ad90db5a06d1d58033b37536ab387da8f`. Prior boot ID `00000000-0000-4000-8000-00000000001e`; subsequent boot ID `00000000-0000-4000-8000-000000000006`. N5C stays the authoritative reproducible minimal systemd baseline. Both were RAM-only experiments over read-only NFS root; no internal-storage write was reported.
- **Gamepad:** `crossboot-pad-03` used the same R3 viewer on the later independent boot for a planned 180 seconds; client/Gamescope RC=0, 2261 `SYN_REPORT`, ABS=5073 and KEY=108 events. User confirmed visible response and normal LS/RS response on this run. Together with the earlier independent-boot application run, this supports a cross-boot scoped application-input result. `SYN_REPORT` is an input synchronization count, not FPS. The earlier successful boot's log confirms the client run/exit, but the separate prior-boot physical visual confirmation is not retained in the inspected archive; therefore the cross-boot technical input path is accepted, while independently human-confirmed visual feedback is specifically evidenced on the later run. `crossboot-pad-01` prerequisite failure and `crossboot-pad-02` wrong Xwayland-wrapper failure are retained; pad-03 restored the reviewed wrapper.
- **SDL:** `sdl-final.log` records the same physical controller simultaneously open through SDL Joystick and GameController API views for 180 seconds: JOY axis/button 1843/172; controller axis/button 1843/118; RC=0, no hotplug. These overlapping API counts must not be summed; complete mappings and Steam Input remain unverified. Runtime dependency path is SDL2-compat→SDL3 and dynamically loaded `/usr/lib/libudev.so.1.7.14`; static `DT_NEEDED` alone did not describe the entire observed closure.
- **AULA-F87 keyboard:** later independent-boot application input is scoped PASS. The resumed stock Gamescope run had 83 presses/83 releases and client RC=0, but Gamescope RC=134 with seatd/dispatch/assert teardown failure: application input PASS, full session FAIL. The single-variable `keys-crossboot-sync-01` changed only the reviewed Gamescope ELF path/hash and completed 120 seconds with 108/108, client/Gamescope RC=0 and `KEYBOARD_SYNC_FULL_SESSION_PASS`; user confirmed normal visible response. Cross-boot scope applies to the tested application-input path; the seatd-sync full-session result is limited to its tested completion path. It does not prove stable reconnect, persistent bond, all keys, or all Gamescope failure paths.
- **Reconnect ambiguity:** AULA pairing/HID/UHID setup succeeded, then BlueZ logged disconnect reason 3 and an explicit connect CLI reported `le-connection-abort-by-local`; later state recovered and user said connection was normal. BlueZ reason 3 is not an HCI reason-code claim, and later Connected state does not retroactively make the CLI succeed. Stable/automatic reconnect and persistent bond across boot remain NOT VERIFIED; bond state was RAM-only and key material was not exported.
- **Gamescope automatic visible restore:** R2 with candidate SHA-256 `c309af17e1cd444d20fe3a6839fdda0eae680a08c13ad0bf5e58c741fa5ba546` completed with client/Gamescope RC=0, visible fbcon 1080×2160@60 active/enabled and blank=0, marker `AUTO_VISIBLE_RESTORE_TECHNICAL_PASS`, and user confirmation of the automatic green text. This is CURRENT-BOOT SCOPED PASS; another independent boot remains pending. The final log says `KD_TEXT=0 KD_GRAPHICS=1`; do not claim VT text mode. No effective KD-mode evidence establishes an abnormal-session root cause. Keep early R1 marker, manual green text, and R2 automatic green text distinct.
- **Candidate scope:** the seatd-sync candidate adjusts DRM-fd/RMFB and seatd dispatch/close ordering for the tested completion path. It does not contain the session-active listener source fix and does not cover initialization-failure paths. Earlier stock `drmModeRmFB failed: Bad file descriptor`, stock resumed RC=134, and earlier attempts remain historical evidence.
- **Codex continuity incident:** filtered WARN records show ContextLimit-triggered remote compaction v2 streams failing with `error decoding response body` and exhausted retries. This is a tooling/conversation continuity incident, not a device/kernel/NFS/Windows-network diagnosis. Current conversation recovered and is usable; permanent resolution and proxy causality are unknown. No proxy/model/threshold/Codex config/history database changes or Codex/WSL/NFS/phone restart were made. For future long conversations blocked around compaction, resume from a checkpoint plus durable artifacts; retain history and do not repeat device operations as a workaround.
- **Evidence/privacy:** `crossboot-evidence-r1.tar.gz` SHA-256 `669cd88b4e7f03d0265f4ccb613158b740dedd2f74c5bd09bc7b659bc3e1a9d0` is an earlier snapshot and excludes later R2 files. `resumed-evidence-r2.tar.gz` SHA-256 `320bdff149c18f42033947e7e2b9366f267ed55c60f71053132ad245fbe09c40` matches phone/host; its six manifest entries verify, and it contains 17 listed logs/status files but no standalone boot-ID file. Boot identity is supported by separate health captures/checkpoint. Keep archives restricted: the older Bluetooth CLI includes nearby-device MAC observations and detailed controller-event timing; Codex diagnostics contain internal thread/submission identifiers. No bond key, password, typed text or raw HCI input is reproduced here.

Current next priority is separately authorized AULA same-boot reconnect/stability work; then a second independent RAM-boot reproduction of Gamescope automatic visible restore. Steam Input, audio/ADSP, RTC alarm, suspend/resume, battery/thermal, FEX, Proton and persistent installation remain outside PASS.

## 2026-10-04 supplemental update — AULA same-boot reconnect and input lifecycle

This is an append-only timeline addendum. The frozen detailed record is [AULA reconnect R3/R4](N11_AULA_RECONNECT_R3_R4.md); mainline status is also recorded in N11 cross-boot input/Gamescope merge（本地归档）. The earlier next-priority statement above is superseded by this update.

- **SCOPED PASS:** same B6 RAM boot (`00000000-0000-4000-8000-000000000006`), existing RAM-only bond, bounded BlueZ and active udev classification; two explicit completed-disconnect-gated reconnects, each held about 60 seconds. Final 120-second app run: 65 presses / 65 releases, client/Gamescope RC=0, `POST_RECONNECT_APP_AND_EXIT_PASS`, user confirmed visible response.
- **R3 failure preserved:** `SAME_BOOT_TWO_RECONNECTS_60S_EACH_PASS` is sampling-window completion only. R3 CLI includes `le-connection-abort-by-local` and state changes between 5-second samples. Its 120-second app run had 0/0 input despite RC=0/0; user reported no response. This is APPLICATION INPUT FAIL.
- **Input lifecycle:** bounded udevd had expired and the recreated keyboard node lacked `ID_INPUT_KEYBOARD=1`; after bounded udev recovery and actual-node reclassification, the same app path yielded 64/64. This is supporting association only, not the Bluetooth abort root cause or a proven unique cause.
- **R4 bounds:** each reconnect required successful disconnect, Connected=no and disappearance of the old HID node before connect; connect required `Connection successful`; failures disqualify the round. Monitor SHA-256 `ee468c35e6df0ea63ee74829b4064c7b652f8e67ce0f0850f39bf8730ecf40eb`. Totals: 3 successful connections including initial, 2 successful disconnects, 0 failed connects. BlueZ was refreshed from the same RAM bond, so the wait gate is not proven as the unique cause/fix.
- **HCI/privacy:** two successful local-host Disconnect Complete events (HCI reason `0x16`) and two successful LE Enhanced Connection Complete events. MGMT reason `0x02` is a different namespace. Initial full HCI sequence may not have been captured. No sensitive ACL/ATT/HID payload, bond key, passkey, password or typed text is documented.
- **Remaining NOT VERIFIED/UNRESOLVED:** automatic reconnect, power-cycle/sleep-wake reconnect, long-term RF stability, random-address coverage, persistent bond across boot, all BlueZ failure paths; initial post-pair disconnect root cause remains unresolved. Production input classification/hotplug lifecycle must not depend on manually bounded udevd.
- **Acceptance rule:** RC=0 is insufficient; require input count > 0, expected event consistency (keyboard presses > 0, releases > 0, equal totals), and visible response where required.
- **Integrity and next step:** archive SHA-256 `03473c670ab7753f0b23b902d3a28b2fd1dd854001979f8a313f64451f55c8fc` matches phone/host. Frozen R3/R4 record/manifest/evidence, N5C/B6 artifacts and KD erratum remain untouched. The KD erratum does not support elevating KD_GRAPHICS as a confirmed cause; Codex compaction remains tooling-only. Next priority: second independent RAM-boot automatic visible restore reproduction under `artifacts/N11-TEARDOWN-CROSSBOOT-R2`.

## 2026-10-04 scoped closeout — input + normal Gamescope teardown

This append-only update supersedes the preceding “second independent restore pending” statement; it does not rewrite historical attempt records or frozen manifests. The detailed, manifest-covered handoff is [N11 input/teardown closure](N11_INPUT_TEARDOWN_CLOSURE_20261004.md); evidence is under `artifacts/N11-TEARDOWN-CROSSBOOT-R2/`.

- **AULA:** application input remains cross-boot scoped PASS; same-B6-boot controlled reconnect is scoped PASS only for two completed-disconnect-gated reconnects using an existing RAM-only bond and active bounded BlueZ/udev classification. The post-reconnect 120-second app run recorded 65 presses / 65 releases, client/Gamescope RC=0, and user-confirmed response. R3's CLI abort, five-second sampling gap, and 0/0 application-input failure remain negative evidence; RC=0 alone is not input PASS. Automatic/power-cycle/sleep-wake reconnect, long-term RF, random-address coverage, persistent bond, and all BlueZ paths remain NOT VERIFIED. udev classification is a real prerequisite/debt, not a proven Bluetooth-abort cause.
- **Gamescope normal exit / visible restore:** second independent RAM boot `00000000-0000-4000-8000-000000000005` differs from `00000000-0000-4000-8000-000000000006`. The frozen B6 image, Gamescope candidate, launcher and client wrapper were reused. Attempt02 ran the real 600-frame Turnip/A630 Wayland Vulkan workload; client, Gamescope and outer launcher returned 0. fbcon was active/enabled at 1080×2160@60, blank=0, and the user confirmed the automatic green restore text. This upgrades only **normal exit + automatic visible fbcon restore** to **CROSS-BOOT SCOPED PASS**.
- **Attempt01 remains NOT PASS:** missing `gamescopereaper` prevented the client workload from starting. The seven-package `deliver-runtimes-complete-r3.ps1` is authoritative. Attempt01 blank=4 is not a valid-workload recovery observation; Attempt02 began at blank=0.
- **Limits:** all initialization failures, session-active asynchronous paths, forced kill/SIGKILL and all suspend/resume teardown paths remain NOT VERIFIED. The explicit-sync disable is a compatibility workaround; the default first-frame issue/root cause remains UNRESOLVED. KD erratum: measured `KD_MODE=0` equals `KD_TEXT=0` constant and supports text mode at that sample; it does not prove the historical display-failure cause.
- **Integrity/safety:** the teardown closure manifest verified 9/9 entries. Frozen B6 image SHA-256 `4498a77cc145e1768b08ced9d350480ad90db5a06d1d58033b37536ab387da8f`; Gamescope candidate `c309af17e1cd444d20fe3a6839fdda0eae680a08c13ad0bf5e58c741fa5ba546`; launcher `6acb957be464d5ea005d69d96ecfd1a869e20b6d4b256c303da9d690ad00d4e6`; client `4d5d3cb0cf8fb22229669c13de38db30de93db45dffe9653660d2cfbf16c3b7f`. Documentation-only merge; no device operation or persistent write occurred.

Next: offline review of the ADSP-only candidate and exact firmware/module closure in `artifacts/N11-AUDIO-POWER-R1`. Any live step requires user-entered Fastboot, a fresh RAM-only boot, N5C baseline gates, and one bounded ADSP probe. A PAS failure/crash/timeout is not retried in the same boot; `state=running` proves only remoteproc readiness, not ALSA/speaker/audio PASS. Only input + normal teardown is closed; N11 remains open.

## 2026-10-04 ADSP update — supersedes offline-only/next-probe status

N11 input + normal Gamescope teardown remains SCOPED CLOSEOUT. The subsequent N12 ADSP remoteproc stage has now achieved **CROSS-BOOT SCOPED PASS**, not audio PASS. Detailed record: [N12 reproducible handoff](N12_ADSP_REPRODUCIBLE_HANDOFF_20261004.md).

The first ADSP-only boot failed at QMI handle initialization despite PAS insmod=0. Frozen QRTR was modular and missing from runtime; QMI requires AF_QIPCRTR. Two new independent boots using the same ADSP-only image, firmware, original six-module probe and explicit QRTR-before-PAS loading both produced correct ADSP identity/firmware/running state and kernel up evidence. Boot IDs: `00000000-0000-4000-8000-000000000007` and `00000000-0000-4000-8000-000000000008`. Both completed thirteen samples over about60 seconds and final running checks. This closes the observed startup blocker within that flow.

The original probe's empty firmware-path restoration leaves an extra newline; both runs retain the mismatch and apply separately reviewed exact-empty cleanup, followed by successful byte comparison. CDSP remains offline because its firmware is absent; no CDSP work was added. Measured non-time UFS deltas remained zero, root NFS was read-only, taint4608 unchanged; runs were RAM-only with no PAS retry/unload.

Next: verify actual APR/RPMSG topology, review the separately prepared Q6 transport/service/DAI probe, then machine card and speaker routing as independent gates. ADSP running does not validate any of these. Sound card/speaker, RTC alarm, suspend/resume, power/thermal, FEX, Steam and Proton remain unverified. N5C/B6 authority remains unchanged. This update is documentation-only; old records/manifests and the known AULA hash discrepancy remain untouched.
