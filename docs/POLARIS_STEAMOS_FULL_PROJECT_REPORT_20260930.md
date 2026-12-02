# Mi MIX 2S 原生 Linux / SteamOS-like 全项目工作与交接报告

证据截止：2026-09-30；整理完成：2026-10-01（UTC+08:00，跨午夜完成，文件名沿用证据截止日期）。项目：`C:\polaris-project`。设备：Xiaomi Mi MIX 2S / polaris / Snapdragon 845 / Adreno 630。

本报告覆盖此前接手资料、项目磁盘中保留的早期工程记录，以及本轮 Gamescope 开发；不是仅针对最近一次立方体测试的报告。正文归纳各阶段的实际工作，附带的文档快照保留全部历史 Markdown 报告和用户最初提供的两份交接文本。历史文件中的“当前”“下一步”只对其撰写时刻有效。

时间统一按主机 UTC+08:00 理解。Asia/Shanghai 是时区标识，不表示手机或用户位于上海。手机墙上时钟未必同步，实验关联优先使用主机时间、日志目录、PID、唯一标记和内核 uptime。

## 1. 当前工程结论

**项目已经从内核启动推进到：原生 ARM64 Arch/systemd 上，A630 执行 OpenGL ES 与 Vulkan，Wayland 客户端实际显示，并通过 Gamescope 嵌套合成显示 Vulkan 旋转立方体。**

当前成功的 Gamescope 路径是：

```text
Xiaomi ABL → Fastboot RAM boot → mainline Linux / Polaris DTB
  → 小型 initramfs / USB ACM + RNDIS
  → Windows 转发 → WSL NFSv4.1 只读 Arch ARM64 root
  → switch_root → N5C 最小 systemd
  → Weston DRM backend / Freedreno FD630 / DSI-1
  → Gamescope SDL 宿主后端（经 Wayland 连接 Weston）
  → Gamescope 内部 Xwayland → vkcube XCB Vulkan WSI / Turnip A630
  → Gamescope 强制合成 → Weston → 手机实体屏幕
```

**还没有达到可日常使用的 SteamOS-like 游戏系统。** 没有完成 FEX/Box64、x86_64 Steam、Proton 或 PC 游戏验收；也没有完成 Gamescope 独立 DRM 会话、完整触摸/音频/温控/休眠和持久安装。

N5C 仍是权威最小 systemd baseline。图形实验使用另一份冻结的 graphics-capable RAM 镜像配合 N5C rootfs，不能把旧 N5C 镜像与图形镜像互换。本报告编写时 N9-B 有范围的真机 PASS 尚待主线审核；该审核已于 2026-10-01 完成并并入主开发文档，详见 `artifacts/N9-B-GAMESCOPE/N9B_MAINLINE_MERGE_20261001.md`。原报告及随附快照保留当时状态。

| 能力 | 已取得的证据 | 当前边界 |
|---|---|---|
| Kernel / DT / RAM boot | 救援 shell，USB 调试，多次后续启动 | 不是持久开机安装 |
| ACM / RNDIS / IPv4 | Windows 驱动正常，双向网络，串口跨交接保持 | 主机接口号、COM 和 WSL 地址需每次检查 |
| NFS root / Arch ARM64 | RO root，AArch64 程序执行，PID1 switch_root | 仍依赖 Windows/WSL 和 USB 网络 |
| N5C systemd | 最小 target、tty 服务、零 failed units，独立复现 | 不是默认完整 Arch 服务集合 |
| DSI / panel | 面板顺序修正，CPU 彩条双启动可见 | 早期 PLL/CCF 警告仍有技术债 |
| A630 kernel path | GEM、映射、CP_NOP 提交与 fence 双启动通过 | NOP 本身不证明 shader |
| Freedreno GLES | FD630，shader、draw、GPU 完成、RGBA 回读 | N7-A 首次通过，N8-A 新启动再次通过 |
| Turnip compute | 256 项输出全部正确，fence 完成 | N7-B 首次通过，N8-A 共存复验 |
| GBM / DRM / KMS | XR24 GPU 图像、atomic commit、人工确认 | 旧 KMS restore 返回 EINVAL 未关闭 |
| Weston / Wayland EGL | FD630 compositor，实体屏幕旋转三角形 | 有界测试；完整输入和会话恢复未验收 |
| Vulkan Wayland WSI | Weston 下 vkcube 6000 帧自然返回 0，可见 | 单启动阶段验证，非完整性能基准 |
| Gamescope | SDL 宿主 + 内部 Xwayland/XCB，6000 帧，双 RC=0，可见 | 原生 Wayland 客户端黑屏；独立 DRM 未验证 |
| x86 转译 / Steam / Proton | 尚无验收证据 | 未完成 |

此前对话的 40%～45%、约 50% 等是当时的主观工程估计，不是统一权重的测量。本报告采用可检查的能力与验收范围，不把“基础显示 PASS”转换为显示子系统全部完成。

## 2. 工程路线与安全历史

长期目标是手机原生运行 Linux，并逐步到 Mesa/Vulkan、Wayland/Gamescope、x86_64 兼容层、Steam/Proton 和游戏模式。当前以 RAM boot、小 bootstrap、主机提供只读 rootfs 和 RAM runtime 降低底层调试变量。

主要原则已落实为：输入冻结、artifact review、单变量对照、有限时长、唯一标记、检查每个关键返回码、保留失败日志和独立人工视觉确认。

**历史上有一次明确的持久操作，不能省略：M1.5C3 执行过一次 `fastboot erase boot`，移除已确认的旧 WOA/EDK2 启动镜像。** 见 [WOA/UEFI 记录](M1_WOA_UEFI_CLEANUP.md)。之后各图形阶段采用 RAM-only，没有据此获得再次擦除或刷写授权。本次整理文档没有操作手机。

早期还做过限定的 UFS 只读取证和分区哈希，并非整个项目“UFS 从未被访问”。后续 systemd/图形报告中的块计数零增量只覆盖相应采样区间，不代表底层硬件绝无任何请求。今后 flash、erase、format、GPT、EDL、锁状态及手机持久安装仍需独立审查和用户确认。

## 3. M0–M1.4：平台、源码、构建与首次启动

确定设备为 polaris、ARM64/SDM845/A630，读取 Fastboot 身份及分区尺寸，建立 ABL → Android boot.img → gzip Linux + appended Polaris DTB → initramfs 的 Route A。首轮路线未引入 U-Boot、EDK2 或 systemd-boot。

源码参考为 `sdm845-mainline/linux`，记录的基准提交 `85f1df2a4ec71d7a91dd95a7a49f889d1595ffa8`，ref `sdm845-7.1-rc1-r0`；DTS 为 `arch/arm64/boot/dts/qcom/sdm845-xiaomi-polaris.dts`。上游二进制包来源与本地源码 checkout 的精确对应不能仅凭包元数据推定。后续 B6 源快照缺少 `.git`，应依靠冻结 patch、config、payload hash 追溯，不能由 uname 推断未修改源码身份。

建立 WSL 构建环境、输入 manifest、Android header v1、4096 页大小、kernel offset `0x8000`、ramdisk offset `0x01000000`、tags offset `0x100` 的打包及解包检查。救援环境提供 BusyBox、USB gadget 模块与 ttyGS0。

2026-09-17 首次 M1.4 验收：13,918,208 字节镜像经一次 Fastboot RAM boot 接受；Windows 枚举 D001/COM3，`usbser` 工作，交互 shell、uname、cmdline、UDC 和模块状态可读。内核识别 UFS LUN 与分区节点。此时屏幕和 GPU 不属于首次启动 PASS 的证明范围。

主要来源：[M0](M0_BASELINE.md)、[首次启动](M1.4_FIRST_BOOT_RESULT.md)、[构建环境](WSL_BUILD_ENV.md)、`M1.0_INPUT_MANIFEST.md`。原始输入清单较长，完整纳入文档快照。

## 4. M1.5：存储地图与旧 WOA/UEFI 清理

通过运行时 sysfs 建立真实分区对应关系，不套用网上分区号。发现六个 UFS LUN。早期检查 logfs、vendor 等限定目标，区分只读挂载与持久写入。

WOA 取证最初只有 boot 前缀 `ANDROID!`，不足以认定是否 EDK2。随后读取并在 RAM 内解压准确的 boot kernel payload，发现 EDK2、edk2-sdm845 构建路径及 UEFI firmware 标识，确认 Android 容器内承载旧 EDK2。M1.5C3 的一次 boot 擦除返回成功；之后重新 RAM boot 救援，读取 boot 前 64 KiB，旧 hash 和相关 magic 不再匹配。这个检查证明旧有效启动前缀消失，不是物理介质安全擦除证明。

未由此开展 GPT 重分区、userdata 格式化或恢复正常 Android boot。后续不能擅自“恢复 boot”而破坏当前开发策略。

来源：[UFS 地图](M1.5A_UFS_MAP.md)、[只读挂载](M1.5B_READONLY_MOUNT_RESULT.md)、[完整 WOA 过程](M1_WOA_UEFI_CLEANUP.md)。

## 5. M1.6：完整 Arch ramdisk 失败与尺寸边界

先尝试把 Arch ARM64 rootfs 放入 RAM 启动镜像。围绕失败开展了大量受控实验：大 ramdisk 正负对照、压缩与拼接对齐、XZ CRC32、解压输出量、最小动态依赖闭包、overlay/init 交叉、仿 Arch 文件形状、合成熵、压缩输入二分和原始 ramdisk 保留长度。

这些实验的重要成果不是“某个压缩参数终于解决所有问题”，而是缩小到可复现的工程限制：同族输入中 **47 MiB 原始 ramdisk 通过，48 MiB 失败**。H-C 的 47 MiB 日志包含释放 initrd 和执行 `/init`；H-B 的 48 MiB 被 Fastboot 接受但 600 秒内未出现目标 USB/COM，缺少内核执行轨迹。

名义 Android 地址终点跨过 `0x04000000` 与失败相关，但 ABL 的真实物理放置未知；DT 内存起点与名义 header 地址不能直接混为一谈。没有证据把它最终归因为已证实的物理地址碰撞、XZ bug 或解压后 rootfs 太大。

工程处置：关闭大 Arch initramfs 路线，保留小 bootstrap，外接 rootfs。8～16 MiB 是保守设计预算，不是所有镜像都保证可用的通用上限。详细实验保留在快照中 `M1.6D_*` 至 `M1.6H_*`；最终依据为 [内存布局分析](M1.6I_A_BOOT_MEMORY_LAYOUT_ROOT_CAUSE_ANALYSIS.md)。

## 6. M1.7A/B：rootfs 位置选择、只读与回滚审计

设计小 initramfs 验证根文件系统后 switch_root。没有直接把看似空的分区当作可写 Linux 根。

存储调查覆盖 userdata 所属/加密迹象、system/dm-verity、vendor/cust 只读行为和完整 UFS 拓扑。六个 LUN、85 个已枚举分区 extent 没有满足 8 GiB 级目标的已确认空闲间隙。原始尾部范围不是已确认可分配空间；userdata 缩容只是离线候选，需要备份、加密评估和独立授权。

对早先只读检查的写计数异常做受控复核：显式使用冻结 BusyBox，vendor/cust `ro,noload` 挂载前后完整原始 SHA-256 相同，写计数保持零，先前异常未复现。结论是该次未检测到持久字节变化，不是所有只读调用永远没有写请求。

最终采用 NFS 主机根作为当前非破坏性 bring-up 路线，绕开大 ramdisk 和内部空间改动。来源：[完整拓扑](M1.7B_S4A_FULL_UFS_STORAGE_TOPOLOGY.md)、[计数/字节复核](M1.7B_S2_CONTROLLED_RO_COUNTER_BYTE_HASH_VERIFICATION.md)、[回滚设计](M1.7B_S4B_BACKUP_SHRINK_ROLLBACK_DESIGN.md)。

## 7. USB RNDIS、NFS 与真正 switch_root

### 7.1 USB 复合设备和 Windows Code 10

建立 D001 ACM 救援与 D004 RNDIS+ACM 复合配置，开展描述符、Windows 驱动、OS Descriptor、ETW 控制传输和 supervisor 恢复测试。

两个真实问题被分别验证：ConfigFS 的 `%02hhx` 解析使 `0xe0/0x01/0x03` 写法读回为零，修正为 `e0/01/03` 并加绑定前读回检查；但这项单独修复仍 Code 10。随后仅改变功能顺序为 **RNDIS first、ACM second**，Windows 同一驱动正常启动，RNDIS 为 MI_00，ACM 为 MI_02，ETW 出现成功控制交换。

因此最终修复是正确属性格式加 RNDIS-first 拓扑；不能把旧故障写成已经证实的 EP0 STALL，也不能只凭脚本意图当作设备描述符字节证据。离线 51/51 检查和恢复故障注入均有记录。见 [Code 10 结论](M1.7C-PC3B-RNDIS-CODE10-RESOLVED.md) 及相邻 packaged-image live 报告。

### 7.2 网络及 NFS

建立手机 `192.168.7.2/24`、Windows RNDIS `192.168.7.1/24`，双向 ICMP；Windows TCP/2049 portproxy 转发到 WSL NFS server。WSL 实际看到转发侧 peer 和高位源端口，默认 export `secure` 与之不兼容。仅对准确 peer 采用 `ro,root_squash,insecure`，而非开放任意来源或取消 root_squash，完成 NFSv4.1/TCP 只读 Arch root 挂载。

历史 WSL 地址 `192.0.2.1` 和 peer `192.0.2.3` 是当次值，不保证重启后不变。接手时应验证现值、portproxy、服务状态和监听，不复制旧 IP 后直接启动。

### 7.3 Arch 与 PID1 交接

先 chroot 验证 AArch64 ELF、动态链接器、libc 与 bash；再修改 PID1 handoff 架构。普通 rescue shell 只提交固定请求，PID1 验证条件、静止 supervisor、取消旧 D004 自动回退、准备 `/run`、移动伪文件系统后执行 BusyBox switch_root。

最终 `/proc/1/exe=/usr/bin/bash`，根为 NFS RO，`/run` tmpfs，网络/ACM 仍可用，证明真正切根。早期 N4B 过程 marker 捕获不完整，因此结论保留 **FUNCTIONAL PASS / HANDOFF TELEMETRY PARTIAL**，不能用最终成功反填缺失过程日志。

来源：[N3](M1.7C_NETWORK_N3.md)、[N3 live](M1.7C_NETWORK_N3_LIVE_R3.md)、[N4B 离线](M1.7C_NETWORK_N4B_OFFLINE.md)、[N4B 真机](M1.7C_NETWORK_N4B_LIVE.md)。

## 8. N5A/B/C：可重复最小 systemd

### 8.1 N5A 审计及控制器修复

最初读取 `/dev/kmsg` 后控制终端失去响应，未取得足够证据把所有细节归因到唯一进程，但暴露了唯一 PID1 shell 中无界读取的风险。后续采用有界命令、nonce 标记、健康哨兵和 fail-stop。

用户提供的两份最初交接文本记录了 N5A 中途状态：内核未启用 CONFIG_PROC_CHILDREN，`/proc/1/task/1/children` 缺失不应当成设备损坏；Step 06 后续成功命令掩盖了先前 RC；Step 14 整行 cmdline 脱敏遗漏，技术成功却隐私验收失败。这些是历史失败，不是现在仍未完成的 blocker。

后续修复在设备侧只输出允许的 cmdline 字段；完成 Step 14R、15–20；主机去除 ANSI 后重放原 capture 解决版本误判；根挂载改从 `/proc/mounts` 读取，避免 findmnt 终端截断。保留原始失败记录，没有为获得 PASS 绕过检查。见 [N5A 续跑](M1.7C_NETWORK_N5A_CONTINUATION_REPORT.md)。

### 8.2 N5B 首次 systemd PID1

采用 RAM 中的最小 target/tty service、16+1 generator masks、50 unit masks，避免默认服务重新管理 usb0 或受 Android 遗留 cmdline 影响。临时 `/tmp`、`/var/tmp`、`/var/log` 和 machine-id 支持只读根。

唯一一次 exec 后，PID1 为 systemd，cgroup2、target、tty service 正常，串口 reopen 可交互，failed units=0。修复了 cmdline tokenizer 对引号内数字的误识别和旧 marker 假阳性；六盘块计数以新鲜基线对照，不读取标识内容作为报告输出。见 [N5B](M1.7C_NETWORK_N5B_EXECUTION_REPORT.md)。

### 8.3 N5C 冻结与独立复现

将成功脚本与 unit 冻结为已审包，加入逐文件 hash、有限 handoff readiness wait、串口重开与稳定性检查。R3-R2 报告记录第三次端到端复现，readiness 等待约 13.162 秒，最终驻留 301.911 秒；root RO、tmpfs、systemd、target/tty、网络正常、零 failed units、六盘非时间计数增量零。

因此 **N5C COMPLETE — REPRODUCIBLE MINIMAL SYSTEMD BASELINE** 成立。它不是启用完整默认 Arch 启动，也不是开机自动图形系统。来源：[N5C 最终复现](M1.7C_NETWORK_N5C_R3_R2_EXECUTION_REPORT.md)。

## 9. N6：显示/GPU 内核 bring-up

### 9.1 DISPCC supplier-gating

最初 MDSS 等待 MDSS_GDSC，约 10.725 秒的 provider readiness 与 deferred timeout 竞争。后续证据纠正了“DISPCC 驱动本身直到十秒才注册”的推测：设备/driver 早已存在，supplier `88e8000.phy` 的 QMP Combo PHY 未绑定，fw_devlink gating 阻止 probe。

B3 把 QMP COMBO 及其 TYPEC、DRM_AUX_BRIDGE 依赖闭包从模块改为 built-in。两次 RAM boot provider ready 前移至约 0.298/0.313 秒，MDSS 进入 probe，card0/renderD128 和 DSI-1 出现。超时放松 link 的具体调用链由源码和运行证据支持，未捕获动态调用栈。见 [B3 交接](N6_DISPCC_SUPPLIER_GATING_B3_HANDOFF.md)。

### 9.2 DSI PLL 与 panel 顺序

B4 增加诊断，观察到 early CCF orphan 重父时 1 GHz PLL prepare 失败；但正式 DSI 上电采用约 1.8396 GHz 后锁定成功。panel DCS -22 发生在 host power_on=0、正式上电之前，所以不能继续归因于“PLL 始终无法锁定”。

B5 在实际匹配的 `panel-novatek-nt35596s.c` 中增加 `pinfo->base.prepare_prev_first = true`，让上游 DSI bridge 先准备，再发面板命令。DCS -22 消失，用户确认文字/图像。早期错误和 CCF warning 未因此被宣布全部修复。

### 9.3 固件、GPU 提交与 CPU 彩条

B6 保持 B5 kernel+DTB，追加已核验 SQE、GMU、Polaris 专用 ZAP、来源许可和两个测试工具。SQE/GMU 有直接 loaded 日志；ZAP 具有正确路径和哈希，但没有独立 SCM 成功返回采样。

`n6_gpu_probe.c` 验证 GPU_ID=630、GEM 分配/映射、普通 CP_NOP 提交和 fence；`n6_fb_pattern.c` 用 CPU 写 framebuffer 八色条。两次独立 B6 启动均提交成功、彩条获用户确认。这是实际扫描输出与基础命令路径，尚不是 GPU shader 画彩条。

完整修改、固件来源、patch、镜像、两次 live 路径见 [B4–B6 总交接](N6_DISPLAY_GPU_B4_B6_HANDOFF_20260927.md)。

## 10. N7-A/B：真实硬件 GLES 与 Vulkan

### 10.1 Mesa/Freedreno 离屏绘图

构建隔离 Mesa runtime 和 AArch64 测试程序，使用 surfaceless EGL、64×64 FBO、vertex/fragment shader、draw、glFinish 和四象限像素读取。拒绝 llvmpipe/softpipe 等软件结果。

第一次执行落到 llvmpipe，被 harness RC=30 拒绝；根因定位到 switch_root 后 firmware 搜索路径不可用。将冻结固件临时提供给 firmware_class 后，Freedreno FD630 成功执行 shader 并输出完全匹配的红绿蓝黄 RGBA，RC=0。

N7-A 自身报告只有一次独立启动中的成功；第二次独立硬件执行来自后续 N8-A 共存测试，不能把 N7-A 当时未做的复现写回原报告。N7-A 当时做了 archive hash 和 TLS 检查，未做 detached GPG 验签；后续新增包的验签不能追认为其早期已验签。来源：[N7-A](N7_A_FREEDRENO_OFFSCREEN_RENDERING.md)。

### 10.2 NFS addr 参数与 Turnip compute

离线准备 Turnip、loader、依赖、AArch64 compute harness 和经 Vulkan 1.1 校验的 SPIR-V。真机 util-linux mount 出现 `Server address does not match proto= option`。

在同一会话、相同 RO child export 下 A/B：原命令 RC=32；仅加入 `addr=192.168.7.1` 后 RC=0，库、ICD、harness、SPIR-V 可见且 hash 一致。这证明当前组合的有效修复；内部 sa_family 没有直接采样，字段级归因仍为强支持推断。后来空目录问题是另一项 namespace/export 问题，不能因 addr 修好便宣布所有 NFS runtime 交付已解决。

Turnip 实际选中 Adreno 630，设备 Vulkan API 1.3.354，loader 1.4.357。compute pipeline、queue submit、fence 通过，`out[i]=in[i]*3+7` 的 256 项全部正确，FNV1A32 expected/observed 同为 `dec3c76f`，RC=0。**Loader 版本不代表设备 Vulkan 1.4 支持。**

来源：[N7-B addr 与计算交接](N7_B_ADDR_TURNIP_HANDOFF_20260927.md)、[离线及历史验证记录](N7_B_TURNIP_VULKAN_VALIDATION.md)。

## 11. N8-A/B：systemd 共存及 GPU 到实体屏幕

N8-A 使用冻结图形镜像、新鲜 RAM boot 和 N5C 权威 rootfs/systemd，在同一启动中再次跑通 GLES 像素回读与 Turnip 256 项计算。之后 systemd running、零 failed units、RO root、DRM、网络保持，临时 runtime/固件路径和主机 child export 收尾有记录。它证明组合共存，不是修改旧 N5C 镜像。见 [N8-A](N8_A_SYSTEMD_GRAPHICS_COEXISTENCE.md)。

N8-B 开发 GBM/EGL/DRM 测试程序：先探测 connector/CRTC/plane，再绘制、读回、创建 framebuffer、atomic modeset、尝试恢复。两次早期运行被 NFS runtime 空目录阻挡，未执行图形 workload；随后采用 RNDIS/TCP 传输冻结包。XR30 路径失败后，限定 XR24，使 EGL native visual、GBM、DRM framebuffer 与 plane 格式一致。

最终 1080×2160@60、FD630，四个 GPU 像素读回全部匹配，XR24 FB 与 atomic commit 成功，用户确认“显示正常”。**最终 harness 因 KMS restore EINVAL 返回 1**；这是呈现通过、恢复失败，不能记为全流程 RC=0。保存了完整日志，未强行删除仍可能扫描的 framebuffer。见 [N8-B](N8_B_DRM_GBM_SCREEN_PRESENTATION.md)。

## 12. N8-C / N9-A：Wayland 与 Vulkan WSI

Weston 15.0.1 DRM backend、GL renderer、kiosk shell、seatd 在最小 systemd 环境中启动，EGL/GL 选择 FD630，DSI-1 开启，Wayland socket 建立。

首次 EGL client 因 `MESA_LOADER_DRIVER_OVERRIDE=freedreno` 出现 CREATE_DUMB EPERM 与 SIGSEGV。只移除该变量便成功；冻结包的 DRI alias 为 msm_dri.so，名称/加载路径解释获源码支持，但没有客户端 core/栈，不能宣称崩溃内部位置已证明。后续启动必须保持该 override unset。

`weston-simple-egl` 旋转三角形用户确认“能看到”，持续 180 秒后预设 timeout 结束；外层 RC=124 不是自然返回 0。此前输入未完整识别，允许无输入启动不等于触摸已验收。

N9-A 引入已验签 vulkan-tools，明确 Turnip ICD、`--wsi wayland`、FIFO、6000 帧。用户确认旋转立方体，程序自然 RC=0，未触发 140 秒保护 timeout。系统运行中健康检查通过。XB4H/高位深格式及 modifier 警告仍留存，不能推定 HDR 或所有 scanout 格式可用。

主机 HTTP 超时曾发生，即使添加限定防火墙规则也未解决，不能简单归因于防火墙。转用主机主动 TCP 发送、手机 systemd-socket-activate 有界接收；遗漏 `--accept` 的初次错误修正后传输成功，逐包 SHA-256 验证。临时规则随后移除。

该轮 Weston/seatd/vkcube、接收 listener 收尾和 firmware 参数恢复均有记录；但未视觉验证回到原 fbcon，因此没有关闭 N8-B 恢复债务。完整来源：[N8-C/N9-A 交接](N8_C_N9_A_WAYLAND_WSI_HANDOFF_20260929.md)。

## 13. N9-B：Gamescope 全部工作

最新详细报告为 [N9-B 2026-09-30 交接](N9_B_GAMESCOPE_HANDOFF_20260930.md)，包含完整输入 hash、命令入口、live 证据和收尾限制。本节将其纳入全项目因果链。

| 第一处失败或发现 | 实际处理 | 验证与保留边界 |
|---|---|---|
| 裁剪 runtime 缺 Xext 等库 | 新增 GL、GLX、SDL3、Xext、Xxf86vm、xcb-render 闭包 | 在实际交付包上检查；旧完整 staging 的静态通过不足以代表手机 |
| SDL2-compat 动态加载 SDL3 | 单独纳入动态依赖 | 只递归 DT_NEEDED 会漏项 |
| 中间归档有重复路径、残留 GTK 插件 | 发送前 gate 拒绝并修正 | 保留中间失败；只用最终 hash |
| 原生 Wayland 宿主后端无法创建输入对象 | 跟踪到 Weston wl_seat v7，Gamescope 要求 >=8；仅换 SDL 后端 | SDL 仍以 Wayland 连接 Weston；未修复原后端版本约束 |
| Xwayland XKB 数据与固定 xkbcomp 路径缺失 | 指定冻结 XKB 数据，新增已验签 xkbcomp/libxkbfile | 固定路径通过私有 mount namespace 提供 |
| gamescopereaper 缺失，Gamescope 却 RC=0 | 从同一已验签 Gamescope 包加入 helper | 新增客户端独立 PID/RC/uptime，避免假 PASS |
| 原生 Wayland vkcube 首帧黑屏 | 保存协议 trace，再仅把客户端 WSI 换成 xcb 对照 | 原生 Wayland 客户端仍 FAIL；XCB 成功不覆盖它 |

私有 namespace 使用 `unshare --mount --propagation private`，在 RAM 中建立原 `/usr/bin` 的链接视图并加入 xkbcomp，只替换 Xwayland 自己看到的路径。运行中证据确认 PID1/Gamescope namespace 未替换，父系统 `/usr/bin/xkbcomp` 仍不存在；没有向只读根安装程序。

原生 Wayland 客户端 trace 记录 configure/ack、dmabuf、同步对象、首 buffer attach/commit 与 frame callback 请求，但无 callback done，用户报告黑屏。约 98.61 秒后终止，client RC=143、Gamescope RC=0。缺少 set_app_id 不足以解释，因为源码可由 PID 推导 appID；焦点/合成/同步的具体根因未确定。客户端发 commit 也不等于服务器已显示。

成功对照使用 **Gamescope 3.16.31 `--backend sdl --expose-wayland --force-composition` + vkcube `--wsi xcb --c 6000`**，内部 Xwayland DISPLAY=:0，宿主 Weston socket 与内部 gamescope-0 分开验证。实际 argv 决定客户端协议，不能看到 WAYLAND_DISPLAY 环境变量就把 XCB 误判为 Wayland。

新鲜 R2 RAM boot 内，成功 workload uptime 从 670.36 到 770.70，约 100.34 秒。用户确认“能看到旋转的立方体”；客户端和 Gamescope 均自然 RC=0，图形子进程随后退出。没有逐帧 trace 或显示像素回读，不把耗时换算成严格无掉帧性能结论。

新增 runtime 包签名核验、依赖清单、manifest、归档审查、脚本、协议日志、验收 JSON 与限制说明均保存。N9-B `HANDOFF_SHA256SUMS` 在该阶段最终化时核验 222 项全部匹配。原生 Wayland 宿主后端、原生 Wayland 客户端和独立 DRM 是三个不同问题，不能统称“Wayland 已修好”或“Gamescope 已全部完成”。

## 14. 冻结入口与实际接手方式

### 14.1 权威文件与环境

| 项目 | 入口 |
|---|---|
| 当前主文档 | [CURRENT_BASELINE](CURRENT_BASELINE.md) |
| 总证据索引 | [PROJECT_EVIDENCE_INDEX](PROJECT_EVIDENCE_INDEX.md) |
| systemd 冻结复现 | [N5C-R3-R2](M1.7C_NETWORK_N5C_R3_R2_EXECUTION_REPORT.md) |
| 显示修正与固件 | [N6 B4–B6](N6_DISPLAY_GPU_B4_B6_HANDOFF_20260927.md) |
| 最新图形命令/归档/收尾 | [N9-B 最终交接](N9_B_GAMESCOPE_HANDOFF_20260930.md) |
| WSL rootfs | `/home/project-user/mix2s-steamos-build/rootfs/archlinuxarm-aarch64` |
| WSL 环境 | Ubuntu-24.04，历史构建目录 `/home/project-user/mix2s-steamos-build` |
| 图形 RAM boot 镜像 | `artifacts/N7-A-FREEDRENO-OFFSCREEN/candidate-r1/boot-n7a-r1-b6-freedreno-nfs-test.img` |

图形镜像大小 **14,508,032 bytes**，SHA-256：

```text
4498a77cc145e1768b08ced9d350480ad90db5a06d1d58033b37536ab387da8f
```

此镜像不等于旧 N5C boot package，也不等于 N6-B6 救援镜像。图形 runtime 由 N8-B、N8-C、N9-A、N9-B 与 addendum 分层交付；准确文件、顺序和哈希见 N9-B 交接第 3 节，不重新打包冻结归档代替原输入。

### 14.2 最后设备状态与缺失收尾

最后保存的状态：2026-09-30 21:43（UTC+08），COM16 已不存在，Fastboot 检出一个设备，product=polaris。本报告整理期间没有再次探测设备，因此这是**最后观察状态**，不是保证手机此刻仍未变化。

N9-B 完整退出日志确认成功测试双 RC=0 和对应进程消失；运行中 health、只读根和块计数有记录。**完整退出后健康/计数快照、手工停止 Weston/接收端和恢复 firmware 参数未捕获到**，不能把 N9-A 的完整清理记录挪给 N9-B。旧 RAM 文件/PID 已不能作为可直接复用状态。

### 14.3 下一次启动的最短受控路线

1. 确认实际设备状态和唯一 polaris；核对冻结镜像、runtime、脚本 hash 和 artifact review。
2. 重新验证 Windows RNDIS 地址、WSL 当前地址、NFS、portproxy 与所需服务；不假定旧 COM16/网卡索引存在。
3. RAM boot 图形镜像，走 D001 → D004 → RO NFS → N5C stage/setup/handoff；确认 systemd/DRM/网络和新鲜块计数基线。
4. 按既有已审传输和解包流程交付 RAM runtime，核验手机端 hash，设置并记录临时 firmware 搜索路径；保持 Mesa override unset。
5. 先确认 Weston FD630/DSI/socket，再执行已通过的 Gamescope SDL+XCB 脚本；新建结果文件，要求客户端与 Gamescope 两个结果和人工可见确认。
6. 保存终态，按已核验 PID 顺序清理，恢复参数并验证；不要把旧 PID、旧 nonce、旧 RC 文件当成新证据。

这是一份复现导航，具体命令使用阶段冻结脚本，不是无条件自动执行清单。本次只交付文档，没有开启新的启动或设备实验。

## 15. 未完成项、优先级与验收建议

| 优先级 | 未完成工作 | 推荐下一步与验收 |
|---|---|---|
| 1 | Gamescope 成功路径独立复现与完整收尾 | 相同输入新 RAM boot；可见立方体、双 RC=0、完整前后 health/counter/参数恢复 |
| 2 | Gamescope 原生 Wayland 客户端首帧停滞 | 在已通过 XCB 对照上跟踪服务器端 commit、焦点、合成、同步和 callback；一次改一个变量 |
| 3 | 原生 Wayland 宿主 seat 版本限制 | 独立比较版本兼容方案，不能与客户端黑屏混作一项修复 |
| 4 | Gamescope 独立 DRM/session | 单独设计 seat/input/DRM 权限、启动与退出恢复；现有 nested PASS 不替代 |
| 5 | 显示恢复与内核债务 | KMS restore EINVAL、早期 PLL/CCF、fbcon warning、格式/modifier 不支持分别收敛 |
| 6 | 输入与设备集成 | 触摸、按键、手柄、旋转/缩放、音频；当前少量按键发现不是完整验收 |
| 7 | 长时稳定性与电源 | GPU 压力、帧节奏、温控、耗电、充电、休眠恢复；不能用 100 秒 demo 替代 |
| 8 | x86_64 兼容层 | 先选择并验证 FEX/Box64 等的真实工作负载与图形路径，再进入 Steam |
| 9 | Steam / Proton / PC 游戏 | 客户端启动、登录交互、具体游戏渲染/输入/音频、性能和兼容性逐项验收 |
| 10 | 产品化安装与 Gaming Mode | 存储方案、备份/回滚、自动启动、更新恢复、离开电脑运行；持久操作另行确认 |

下一轮最合理的基础工作是复现当前 Gamescope 成功链并补齐收尾，然后定位原生 Wayland 客户端。是否先处理独立 DRM 或 x86 转译，应依下一轮真实证据决定；本报告不把建议列为已执行。

## 16. 完整交付、历史冲突与追溯规则

随报告交付的 `POLARIS_FULL_HISTORY_20260930.zip` 包含本总报告、整理前 `docs` 下全部 Markdown 文件、用户最初的两份交接文本、N9-B acceptance/状态/限制/哈希清单，以及生成的文件索引和 SHA-256 清单。二进制镜像、包、源码树及全部原始串口日志仍位于项目 `artifacts`/源码目录，不因体积巨大重复塞入文档包；阶段文档提供对应入口。

快照完整保留原文，包括被后续结果取代的“未开始”“blocked”“下一步”和可能含本机标识的旧记录；它是本地工程交接包，不是已经脱敏的公开发布包。原文没有为迎合最新结论而改写。

冲突时按具体实验和证据范围解释：

- N7-A 当时单启动通过，与 N8-A 后来独立执行并不矛盾。
- N8-B 老段落的 NFS blocked 被后段 XR24 呈现 PASS 更新，但空目录根因和恢复失败没有自动消失。
- N8-C/N9-A 报告中 Gamescope 仅离线准备，是当时状态；最新 N9-B 覆盖后续进展。
- Gamescope 程序 RC=0 不单独构成成功；必须有客户端完成和可见输出。
- 首帧请求、connected connector、render node、GPU NOP、计算 readback、屏幕呈现分别证明不同层，不能互相代替。
- 每份历史报告的设备“当前状态”只适用于该次记录，接手必须重新观察。

本次工作停在全量文档交付。没有顺带修改内核、rootfs 或 Gamescope，没有执行新的手机测试，也没有把 N9-B 自动提升为完整 SteamOS/Gaming Mode 验收。
