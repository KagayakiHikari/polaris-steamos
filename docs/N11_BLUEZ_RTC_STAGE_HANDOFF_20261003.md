# Mi MIX 2S N11 阶段交接：临时 BlueZ 与 RTC 注册

记录日期：2026-10-03，主机 UTC+08:00。此偏移只表示报告时区，不表示设备或用户所在地。
项目目录：`C:\polaris-project`。设备：Xiaomi Mi MIX 2S / polaris / Snapdragon 845 / Adreno 630。

## 1. 本轮结论与验收边界

本轮继续推进输入和电源基础，取得两个窄域真机结果：

| 项目 | 结果 | 实际证明范围 |
| --- | --- | --- |
| 临时 BlueZ 服务 | PASS，单次运行 | 私有挂载命名空间、私有 D-Bus、BlueZ5.87、正确本机 adapter、真实 discovery |
| RTC 驱动注册 | PASS，单次加载 | 精确内核模块加载、rtc0、/dev/rtc0、RTC/pwrkey wakeup 属性 enabled |
| 指定8BitDo手柄 | 未验收 | 首次20秒扫描未发现；没有pair/connect/trust；等待用户重新开启配对 |
| Gamescope退出稳定性 | 未修复 | 单变量源码候选已准备；编译环境重建完成，尚无候选二进制或真机结果 |
| ADSP | 离线候选 | DT、固件、PAS模块与RAM加载脚本已核验；没有候选启动 |
| 手机扬声器 | 未验收 | Polaris功放拓扑找到；板型GPIO和Linux音频路由仍未关闭 |
| suspend/resume | 未测试 | 未设置RTC alarm、未写/sys/power/state；wakeup属性不是唤醒证明 |
| 电池/长期温控/功耗 | 未验收 | 当前没有power_supply节点；既有短时温度测试不能代替长期验收 |

不要把本报告表述为“蓝牙手柄已接入”“音频已完成”“suspend已经修好”。此前真实上屏、五点触摸等结果以既有日志及用户确认记录为准，本轮没有重新验收或修改这些结论。主线权威N5C和冻结启动镜像保持不变；本报告不会自动并入主线开发文档。

## 2. 当前设备与主机状态

手机仍运行先前的N11-BT-R3 RAM启动，串口COM16，RO NFS Arch/systemd最小会话；未进行新fastboot boot，更没有flash/erase/format、GPT、EDL、内部存储安装。

- 实际内核：`7.1.0-rc1-sdm845-g85f1df2a4ec7`。
- 冻结镜像：`artifacts/N7-A-FREEDRENO-OFFSCREEN/candidate-r1/boot-n7a-r1-b6-freedreno-nfs-test.img`。
- 镜像14508032字节，SHA256：`4498a77cc145e1768b08ced9d350480ad90db5a06d1d58033b37536ab387da8f`。
- 精确配置SHA：`26dc4e197b1a5c6939310d4a04988664dfb97049557d19a9e0eda2852434dd27`。
- Image SHA：`654b79cb317c14bd80f2216c31ba131613235ea5f7069b0cdc67a026bc127f71`。
- `/run` tmpfs，新增RTC模块留在RAM直到重启；不执行卸载。
- 最新systemd failed units0，taint4096保持不变，无新Oops/BUG/WARNING/Call trace，温度38.1°C。
- 六个UFS block设备的读、写、discard计数相对既定检查基线全部0。不能据此称所有外设寄存器零写：RTC probe确实初始化PMIC RTC_ENABLE。

长时间间隔后WSL曾停止。本轮恢复Ubuntu-24.04/NFS并保持活动：

- WSL boot ID：`00000000-0000-4000-8000-00000000001f`。
- NFS地址192.0.2.1；Windows192.168.7.1:2049转发保持不变。
- 原权威RO root/export/root_squash保持不变，没有为了配置读取而放宽权限。
- keepalive：`tools/nfs_wsl_keepalive.ps1`；本轮WindowsPID50496、LinuxPID373。PID只用于本次证据，下次必须重新核验。
- 恢复后手机的NFS-backed命令、systemd查询和hci查询均成功；这证明本次会话恢复，不能说历史NFS问题永久关闭。

## 3. 蓝牙前置基础与本轮实验

继承前次已验证的原始BT模块、板级NVM、匹配rampatch及临时地址。本轮没有更换模块、固件、地址或内核。

- `/run/n11-bt/firmware/qca/crbtfw21.tlv`采用匹配blob，SHA：`2410840a5d3e8f29b5d0b36e53da6f7cc3e1e4e5e7bfabe7e7cea908d55eb824`。
- 板级NVM SHA：`12b6244bc3819272c94db4d14beb39edd00b4221638389b9f7da5d902dcb0d1b`，请求路径qca/Xiaomi/polaris/crnv21.bin。
- 地址`02:00:00:00:00:07`是临时RAM地址，不是工厂地址，不宣称持久化MAC已完成。
- firmware_class.path保留`/run/n11-bt/firmware`，下一次power-on的非持久固件初始化依赖该路径。不要随意清空或以仅GPU固件路径替换。

### 3.1 已遇到的失败与单变量修正

1. 打包审核一致性问题：旧r2缺少审核中所称的日志保存逻辑；随后地址门禁修改又遗漏unshare重执行的第二参数。都在主机端被拦截，未当成手机故障。
2. 最终r2（ec09dcb3…）实际运行：递归复制/etc因NFS root_squash无法读取shadow、gshadow、私钥目录等失败。没有启动BlueZ。清理已核验，没有残余挂载/进程，UFS计数0。
3. r3（82c9b46e…）：只准备passwd/group/nsswitch.conf/machine-id及所需私有配置，读取门禁成功；接着D-Bus拒绝同时指定--system和--config-file。没有启动BlueZ。
4. r4：只删除冲突的--system选项；XML本身声明system类型。主机先实际启动私有D-Bus、等待socket、以显式私有地址执行GetId并停止，再上传真机。

所有失败日志均保留；不是“多试几个参数后宣布成功”。

### 3.2 最终r4结果

- Archive：`artifacts/N11-INPUT-R1/private-runtime-r4.tar.gz`。
- SHA256：`1f05ba6c0072023182c51565934551cebe745ce02e9600f4c19a130db190ec5d`。
- 手机目录`/run/n11-bluez-input-r4`；运行时`/run/n11-bluez`为私有tmpfs，/etc与/var/lib只在该命名空间中替换。
- signed BlueZ/bluez-utils5.87-2、alsa-lib1.2.16.1-1包字节保持已审版本；没有安装到N5C根目录。
- ready ownerPID1564/starttime2117610与/proc吻合，mnt namespace4026532611不同于PID1的4026531832。
- `bluetoothctl show`报告预期地址、BlueZ5.87、Powered=yes。
- 20秒discovery RC0，真实附近广播出现，但未发现用户指定的8BitDo Ultimate 2C Wireless；没有配对任何其他设备。

服务默认900秒，已自动退出，marker清除、日志保存。最新adapter已配置但powered off，这是服务退出后的状态。下一次必须重新启动服务并power on，然后才扫描/配对。用户第二次“重新准备好”尚未收到；不能把过去那次配对准备或“继续”当作现在仍快速闪烁。

服务恢复示例（执行前核验不存在live owner，包/脚本与审查一致）：

```sh
unset N11_PRIVATE_NS
nohup /run/n11-bluez-input-r4/bluez-private-namespace.sh \
  /run/n11-bluez-input-r4 02:00:00:00:00:07 \
  >/run/n11-bluez-launch-next.log 2>&1 </dev/null &
```

`/run/bluetoothctl-private.sh`是核验ready PID、starttime和不同mount namespace后才nsenter的包装器，SHA：`765f89588967fc03c0b8f20edf8d687c9ffc7454d97c2604abd87e6e53c7a3f4`。必须看到精确controller后，使用包装器power on/有界scan。没有live ready时不得复用旧PID。

### 3.3 手柄下一次验收标准

只对名字、地址确认为指定8BitDo的设备pair/connect/trust，状态写入私有RAM，不读取或发布bond key内容。先依据UUID判断Classic HID或BLE HOGP，不能凭商品名推断。

当前UserspaceHID=false、HIDP模块可用于Classic；UHID未配置，若实际是BLE HOGP，需要独立UHID候选与ABI/加载验收。

已准备只读限时ARM64采集器：`artifacts/N11-INPUT-R1/gamepad-observer-r1/gamepad-observer-aarch64`，SHA：`bb99b70f7af0a1e1ae78de13b05205253306264dcf0a636e9e06c6c336f36ebb`。精确N5C libc/loader的20个动态导入闭包通过，尚未在手机执行。识别真实gamepad event节点后运行30秒，要求实体按钮、摇杆、D-pad事件。它过滤键盘码，不注入事件。

真实evdev事件只是kernel input验收。后续需要Gamescope会话中的实际应用/SDL响应；gamepad不是wl_seat的keyboard/touch，不得用触摸测试替代手柄验证。键盘型号仍未提供，不能配对未知键盘。

## 4. RTC 实验与时钟影响

RTC节点实际存在：`c440000.spmi:pmic@0:rtc@6000`，modalias`of:NrtcT(null)Cqcom,pm8941-rtc`，status缺省okay，本来没有driver。

### 4.1 Artifact与ABI

| 对象 | SHA256 |
| --- | --- |
| rtc-pm8xxx-ram-payload-r1.tar.gz | 31e9304fe05c306c1f9035a3fb7a52a5273d3802a0d9ecfec25dbd905a0e5950 |
| rtc-pm8xxx.ko | 2eec8a7d9e9364230f8bf46be95ab42eb3cd077c633785af1f52ecef502bb0d7 |
| 实测rtc-nfs-probe-inventory.sh | 86723fa61ee6f7f3899bab224f3d446b64d3f88b81ee1e7a8b4e0d35005f0e16 |
| 精确frozen vmlinux | edb490b5b774aa5501f898f805e3ef28ef2c98d0ba88694a9ba30ff0249a4671 |

35 undefined imports全部存在于精确vmlinux导出，unresolved0，vermagic相符、depends为空、CONFIG_MODVERSIONS=n。见rtc-module-abi-audit.json。

只将一个RTC模块加载到现有健康会话；不改DT，不加载其他新驱动，不设置alarm，不睡眠，不卸载。probe会置PMIC RTC_ENABLE并配置IRQ/wakeup，明确不是零寄存器写实验。

### 4.2 真机结果与副作用

- timeout包络15秒内完成，脚本RC0。
- uptime22179.100516：registered as rtc0。
- /sys/class/rtc/rtc0及/dev/rtc0出现，RTC/pwrkey wakeup=enabled。
- hctosys=1，但硬件日期1970-01-21，因此注册触发内核自动将CLOCK_REALTIME回拨到1970。
- 仅以`date -u -s`恢复软件时间到主机UTC2026-10-02 16:46:57；恢复后RTC读取仍1970-01-21/03:46:56，证明没有做硬件RTC校时。
- 完整dmesg没有新增Oops/BUG/WARNING/Call trace，taint4096、failed units0、内部block deltas0。

以后日志顺序必须以主机时间与手机uptime映射为准，不能只看RTC日历。带时钟/uptime记录增强的`rtc-nfs-probe-inventory-r2.sh`单独保存为未测候选，不覆盖实测R1。

后续真正suspend只在新的RAM rescue root实验，避免NFS重连、串口命令和挂载依赖与睡眠因果混杂。相对alarm、唤醒间隔、USB返回、内核日志、人工Fastboot恢复路径都须预先审查。当前没有alarm或suspend通过证据。

## 5. 音频下一次实验

ADSP-only镜像：`artifacts/N11-AUDIO-POWER-R1/boot-r1/boot-n11-adsp-probe-r1.img`，SHA：`b1f3083629d6558db1410025300e838c9284a9c289996f51c40b4fd4853bb77c`。只改ADSP节点status及firmware-name，kernel Image和initramfs不变，未启动。

payload：`adsp-remoteproc-r1.tar.gz`，SHA：`8fac6c7bf513e84707a18d70d3e480dc539339bcfc2ae1fe90824c9d8efb9879`；20个manifest条目一致，6个PAS模块闭包核验通过。Monolithic adsp.mbn SHA：`6dd8d6499ee35665a4049976258ba7334fddd8828996c0b55320a3f7a2c78620`。

新boot后只在/run/n11-adsp解包，以精确绝对路径insmod依赖，设置临时firmware_class.path。不能写RO NFS的/lib目录。PAS最终insmod会auto_boot，因此先核验runtime DT compatible/status/firmware-name、包和模块哈希；有界脚本只在name=adsp、固件路径匹配、state=running时接受观察结果。见adsp-ram-stage-probe.sh。成功也只接受DSP启动，不能直接叫音频PASS。恢复全局firmware search path后，后续DSP重启需要重新明确staging。

Polaris下游源码确认SE5 I2C TAS2559@0x4c、TAS2560@0x4d及QUAT_MI2S_RX，但P0与P2 reset GPIO不同（TLMM8/TLMM14）。实际板型尚未确认、Linux machine card/DAI wiring未完成；不猜GPIO、不直接开功放播放。相关来源与证据见BSP-AUDIT.md/lineage-device-source。

## 6. Gamescope 会话退出候选

既有stock directDRM真实立方体与normal orientation五点触摸证据保留；本轮没有重跑。wlroots session-active assertion与drmModeRmFB BadFD是分开的技术债。

当前候选仅处理session destroy时active listener的幂等解除，不混合seat7、DRM framebuffer销毁时序修改。源码父commit6867f509874f9bc52e12d6f4c4596cdf0d5be6b4，wlroots d783533，diff SHA：`456e27dd13324795e54b5b73a9103559122fc6bf0540179cc3345c50fab1db11`。

WSL重启删除/tmp构建目录。本轮重建至：`/home/project-user/mix2s-steamos-build/experiments/n11-session-r1`。锁定submodules、194个包及签名已保留并逐一核验完整ArchARM signer fingerprint68B3537F39A313B3E574D06777193F152BDBE6A6；安装后的300包版本清单与原记录吻合。没有主机/权威root包更新。

截至本报告：Meson configure/compile尚无完成结果，没有候选二进制、ELF runtime闭包或真机验收。编译与验证必须继续；源码diff不是修复PASS。还需定位seatd transport为何提前关闭，并单独处理BadFD，不能因为assert不出现就称全部退出稳定。

## 7. 证据与接手路径

本轮收集的关键证据：

1. `artifacts/N11-INPUT-R1/resume-20261002`：会话恢复、NFS/hci/systemd检查、初始化trace archive。phone/host archive SHA：`12211b196789ada62612f1b9aca29b942b6e1d01d01da848525e2feaadded553`。
2. `artifacts/N11-INPUT-R1/live-private-bluez-r1`：root_squash firstfailure与清理。
3. `artifacts/N11-INPUT-R1/live-private-bluez-r3`：传输超时保护和D-Bus参数firstfailure。
4. `artifacts/N11-INPUT-R1/live-private-bluez-r4`：服务ready/PID/namespace/adapter、discovery和扫描后健康。
5. `artifacts/N11-AUDIO-POWER-R1/live-rtc-r1`：模块probe、软件clock恢复、post-health、完整合并archive。
6. `docs/N11_DIRECT_DRM_INPUT_AUDIO_POWER_PROGRESS_20261002.md`：连续工作记录，不等同于主线合并验收。

最终合并手机archive：`live-rtc-r1/phone-continuation-evidence.tar.gz`，phone/host同SHA：`6b1bf71177cf8a5ec07688d8fd7e5d0068393d7f0422bc26496ad88285ba7d77`，相对路径安全检查通过，已解包phone-evidence。包含三次BlueZ cleanup archive（只日志/文件名大小索引，无bond key contents）、RTC probe、完整kernel和block health。

## 8. 下一位工程师执行顺序

1. 先复核WSL keepalive/NFS、COM16、phone uptime、failed units/taint，不沿用旧PID。
2. 用户重新确认8BitDo配对模式后，重启相同r4私有BlueZ、power on、一次有界扫描。只识别和配对指定controller。
3. 根据实际UUID确定Classic/BLE，闭合真实evdev事件，再进行Gamescope应用级消费；键盘需要用户提供型号。
4. 完成Gamescope候选编译/ELF review，独立测试自然退出及受控seat transport失效，不混入BadFD补丁。
5. 需要下一boot时先保存当前证据，再请求用户进入Fastboot，审查ADSP-only镜像后RAM boot，验证PAS/remoteproc。
6. 扬声器routing、fuel telemetry与RAM-root单次suspend分别设计和验收，一次一变量。未知板型与未证明唤醒能力不写成已完成。

手机此刻无需重启；保持当前状态，待用户的配对准备答复。任何持久化安装、flash或高风险存储操作仍须另行明确确认。
