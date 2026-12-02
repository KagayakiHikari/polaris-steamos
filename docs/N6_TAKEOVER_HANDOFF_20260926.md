# N6 接手开发阶段交接（2026-09-26）

本文为独立交接记录，供原项目窗口审核并入。时间使用北京时间（UTC+8）；Asia/Shanghai 是时区标识，不代表设备位置。最终状态见末节。

## 基础与边界

- 设备：Xiaomi Mi MIX 2S / polaris / Snapdragon 845 / Adreno 630。
- 已接受基础：N5C COMPLETE — REPRODUCIBLE MINIMAL SYSTEMD BASELINE。本轮未重新执行或替换该基线。
- 本轮目标：定位显示时钟提供者 DISPCC 延迟探测的首个阻塞点，验证最小修正，再确定 DSI/GPU 后续方向。
- 所有设备启动使用 Fastboot RAM boot。未执行 flash、erase、format、EDL、解锁状态修改、GPT 修改或主动持久化写入手机。
- 主代理独占设备和构建；GPT-6 Luna 分别进行只读 supplier 时序审核、DSI PLL/面板源码审核。

## 接手依据

阅读了 AGENTS.md、CURRENT_BASELINE.md、N6-B1、N6-B2A、N6-B2 文档及 B2 artifact review。CURRENT_BASELINE.md 中“未进入 N6”类旧描述不应覆盖较新的 N6 实验与用户交接。本轮保留历史文档，不回写旧实验的原始结论。

B2 诊断镜像已由前一窗口构建并完成离线审查，之前只因 Fastboot 不可见而未运行。本轮首先验证该镜像并实际运行，避免重新制造诊断变量。

## B2 实际实验：完成

- 时间：2026-09-26 18:34:03。
- 镜像：`artifacts/N6-B2-DISPCC-PROBE-GATING-DIAG/boot-n6b2-dispcc-probe-gating.img`。
- SHA256：`70eac9aa05b623943abfac2caff14c7e8ba0c1eb328bb4acf9c68e5cc58caad0`，本轮启动前重新校验。
- 大小：13,918,208 字节。已阅读既有 header/payload/DTB/ramdisk 审查。
- 单一 Fastboot 设备，product=polaris，unlocked=yes；RAM boot 返回成功。
- 救援 ACM 为 COM3，有限串口读取，两次命令均有随机 nonce 完成标记。
- 证据目录：`artifacts/N6-B2-LIVE-20260926-183403/`。
- `preflight.txt`、`fastboot-boot.txt`、`bounded-diagnostic.txt`、`runtime-state.txt`。
- 日志在写盘及展示前过滤 serialno/cpuid 等标识。只采有限 dmesg/sysfs；没有无限日志流。

### 同一次启动中的关键时间线

| 内核时间（秒） | 证据 |
|---|---|
| 0.081001 | DISPCC platform device 已存在 |
| 0.139582 | DISPCC built-in driver 开始注册 |
| 0.139658 | 第一次 probe attempt |
| 0.139689 | supplier=88e8000.phy，unbound，can_match=0，flags=0x164 |
| 0.139713 | supplier gate 返回 -517；重复至约 0.539 |
| 0.305989 | MDSS lookup dispcc GDSC 返回 -2，attach -517 |
| 10.725136 | 同一 supplier 仍 unbound，但 flags 已为 0x1c0 |
| 10.725249 | DISPCC supplier gate 返回 0 |
| 10.730766 | DISPCC provider ready |
| 10.731993 | MDSS attach 返回 0 |
| 10.732020 | 真正进入 msm_mdss probe |
| 10.745517 | DSI PLL(0) lock failed，status=0 |
| 10.782770 | msm DRM 注册 minor 0 |
| 10.782905 | qcom/a630_sqe.fw 缺失，-2 |
| 11.198679 | JDI DCS Init 1st Code 失败，-22 |
| 11.323330 | fb0 注册 |

运行时实际存在 `/dev/dri/card0`、`/dev/dri/renderD128`、`card0-DSI-1`。因此“没有 DRM 节点”并非每次启动都成立；节点存在也不证明扫描输出、GPU 命令提交或硬件加速可用。`88e8000.phy/driver` 不存在，modalias 对应 `qcom,sdm845-qmp-usb3-dp-phy`。挂载列表仅 rootfs/proc/sysfs/devtmpfs/devpts/configfs，没有内部存储挂载；没有进入 NFS/systemd。

## 已定位的首因与仍未证明的部分

本次已证明 DISPCC 不是注册晚，也不是其 probe 函数耗时十秒：它在 0.14 秒就尝试绑定，但被未绑定的 USB3/DP QMP Combo PHY supplier 阻挡。

冻结源码中，DISPCC 的 clocks 引用 usb_1_qmpphy 的 DP link/VCO 时钟，fw_devlink 据此建立 supplier 关系。该 compatible 的驱动来自 `drivers/phy/qualcomm/phy-qcom-qmp-combo.c`，对应 `CONFIG_PHY_QCOM_QMP_COMBO`，并非已内建的 `CONFIG_PHY_QCOM_QMP_USB`。B2 配置 COMBO=m、TYPEC=m；救援没有加载这个模块，运行时 can_match=0。

`include/linux/device.h` 的位定义：

- 0x164 = MANAGED + AUTOPROBE_CONSUMER + PM_RUNTIME + INFERRED。
- 0x1c0 = MANAGED + SYNC_STATE_ONLY + INFERRED。

源码路径 `deferred_probe_timeout_work_func()` → `fw_devlink_drivers_done()` → `fw_devlink_no_driver()` → `fw_devlink_relax_link()` 会放宽无匹配驱动 supplier 的 inferred link。`device_links_check_suppliers()` 随后跳过 SYNC_STATE_ONLY 的就绪门槛。该路径与同一 boot 的标志变化、时间和返回码吻合。没有直接插入 timeout work 入口标记，故其调用栈是源码推导而不是动态栈采样。

此前不同 boot 的 MDSS -110 与成功路径不能拼接为同一次竞争。本次未复现 MDSS -110；它证明了导致 provider 推迟至超时边界的上游门槛。该门槛修正是否稳定消除历史 -110，需要后续独立启动复现。

上游机制参考：[Saravana Kannan，LPC 2024 fw_devlink](https://example.invalid/redacted)，说明缺少 supplier driver 时 timeout 后放行 consumer 的设计。外部资料仅佐证机制，不替代本机日志。

## B3 单变量实验设计

变量是“QMP Combo PHY 在内核早期可用”。保留 B2 的源码诊断、DTS、救援 initramfs、启动参数和 timeout。

配置闭包只包含三项 m→y：

1. PHY_QCOM_QMP_COMBO。
2. TYPEC：COMBO 的 `depends on TYPEC || TYPEC=n` 要求解除模块上限。
3. DRM_AUX_BRIDGE：COMBO 在 DRM_BRIDGE=y 时自动 select 的必要依赖。

这不是同时尝试三种显示修正，而是一项驱动可用性改变及其 Kconfig 必要闭包。TYPEC switch/mux 注册属于驱动正常 probe 路径，若因此出现新错误，应把它作为首处失败节点记录。

- 源码复用只读 B2 工作树：`/home/project-user/mix2s-steamos-build/src/sdm845-mainline-linux-N6-B2`。
- 独立输出：`/home/project-user/mix2s-steamos-build/build/kernel-7.1-polaris-N6-B3`。
- WSL distro：Ubuntu-24.04；构建/源码 git 操作用 project-user 用户。root 下 git 最初返回 not-a-repository；改用仓库拥有者后 status/diff --check 正常，没有修改全局 Git 安全设置。
- `tools/n6b3_prepare.sh` 创建独立配置，`tools/n6b3_package.sh` 打包和核对，`tools/n6_serial_capture.ps1` 提供有界串口读取。
- 构建命令：`make -C <B2源码> O=<B3输出> ARCH=arm64 LLVM=1 LOCALVERSION=-g85f1df2a4ec7 -j12 Image.gz dtbs`。
- 构建过程记录：初次 -j4 构建受控中断后提高并行度；随后因执行中编辑包装脚本导致脚本尾部 `tbs: command not found`，且初次命令遗漏显式 LOCALVERSION。没有使用这些中间产物启动设备。脚本修正后重新执行，最终 exit=0、BUILD_PASS，最终版本与救援模块一致。`initial-wrapper-error.txt` 保留包装错误，`build.log` 是最终成功的增量构建日志；不是从零开始的全部编译记录。

成功判据：PHY 真正绑定；DISPCC/GDSC/MDSS 在 timeout 前完成，不能仅因 can_match 从 0 变 1 就认定成功。之后单独记录 PLL、panel、DRM、firmware 结果；这些问题不能预先归为同一根因。

### B3 离线审查与第一次真机验证：通过限定判据

产物目录：`artifacts/N6-B3-QMP-COMBO-BUILTIN/`。

| 项目 | 结果 |
|---|---|
| boot 镜像 | boot-n6b3-qmp-combo-builtin.img，13,971,456 字节 |
| 镜像 SHA256 | 79366b8c25501b583cdff0dd98233b3735a1a9cb1e021aec023a8525db5dd4a8 |
| 内核版本 | 7.1.0-rc1-sdm845-g85f1df2a4ec7 |
| source-diff SHA256 | 318da1e3a2fee2cc66a83f26ec4d00670e26b75ebabad3a824ef6a0a003c10e1，与 B2 完全相同 |
| 配置 SHA256 | 26dc4e197b1a5c6939310d4a04988664dfb97049557d19a9e0eda2852434dd27 |
| 配置差异 | 仅上述三项 m→y |
| DTB/ramdisk | 与 B2 字节比较一致 |
| Header | v1/page4096/kernel0x8000/ramdisk0x01000000/tags0x100，cmdline 不变 |
| Payload | 解包后 kernel/ramdisk 逐字节一致，gzip 完整，镜像小于 16MiB |

完整散列见 SHA256SUMS。启动前再次校验镜像 SHA256、单设备、polaris、unlocked=yes。

第一次 B3 启动时间 18:46:48；证据 `artifacts/N6-B3-LIVE-20260926-184648/`：

- 0.141088：PHY can_match=1，但尚未就绪，DISPCC 仍合理 defer。
- 0.295906：PHY driver=qcom-qmp-combo-phy，status=1，flags=0x164；正常 supplier gate 放行，不需要 timeout 放宽。
- 0.298388：DISPCC provider ready。
- 0.316431：MDSS attach=0；0.316446 真正 probe。
- 0.326096：PLL lock failed，status=0。
- 0.469739：DRM minor 0 注册；0.469841 SQE firmware -2。
- 0.883437：panel 首条 DCS 初始化 -22。
- `/dev/dri/card0`、`renderD128` 存在；PHY driver symlink 存在。
- DSI connector 报告 connected，模式 1080x2160；这只是内核 connector/mode 信息，不能充当屏幕实际点亮证据。

限定验收结论：使 QMP Combo PHY 在内核早期可用，已在本次对照启动中消除了 DISPCC 等待十秒的门槛。PLL/面板错误在早期探测时仍复现，因此不能把它们仅归咎于十秒延迟。本次新增 fb0 sys_imageblit/sys_fillrect 的地址空间警告，保留在日志中；没有顺手修改 fbdev。

`pll-stack.txt` 保存两条 CCF warning 的完整栈，明确包含 `__clk_set_parent_after` → `clk_core_reparent_orphans_nolock` → `of_clk_add_hw_provider` → `dsi_phy_driver_probe`。该有限截取随后因 180 行上限停止，完整警告已在上限之前捕获；它不是完整 kernel log。下一阶段优先围绕 orphan reparent 的 prepare 返回码、父节点和计数迁移增加目标限定诊断。

### B3 第二次独立启动：复现

用户手动重新进入 Fastboot 后，18:48:37 用完全相同的镜像再次 RAM boot。重新通过散列、产品、解锁和单设备门禁。证据：`artifacts/N6-B3-REPEAT-20260926-184837/`。

| 判据 | B2 对照 | B3 第一次 | B3 第二次 |
|---|---:|---:|---:|
| QMP Combo PHY 绑定 | 无 | 有 | 有 |
| DISPCC provider ready（秒） | 10.730766 | 0.298388 | 0.312980 |
| MDSS probe enter（秒） | 10.732020 | 0.316446 | 0.331608 |
| card0/renderD128 | 有 | 有 | 有 |
| PLL lock failure | 有 | 有 | 有 |
| panel DCS -22 | 有 | 有 | 有 |
| SQE firmware -2 | 有 | 有 | 有 |

第二次 PHY 正常 available、flags=0x164；连接器同样 connected/1080x2160。两次日志均通过完成标记、目标驱动绑定、DISPCC/MDSS <1秒和 DRM 节点检查，结果与日志散列写入 `artifacts/N6-B3-QMP-COMBO-BUILTIN/acceptance.json`。这证明本实验条件下的两次重复，不等于所有启动路径和长期稳定性已经验收。

## 后续顺序

源码审核提示：B2 的 `dsi_phy_driver_probe` warning 栈定位到 `devm_of_clk_add_hw_provider()`；注册提供者会触发 orphan clock reparent 和软件 prepare/enable 计数迁移。因此当前 PLL timeout 不能直接认定为正常 modeset 阶段错误，也不能仅凭软件计数 warning 断言 bootloader 硬件状态。`dsi_host.c:1777` 对 `!msg || !msm_host->power_on` 返回 -EINVAL，但下层 transfer 也会传播错误；没有采到 power_on 实值前，该路径只是 panel -22 的候选解释，尚未排他定位。

1. 把本轮 B3 作为 N6 显示诊断分支的已复现起点，经原窗口审核后合并三项必要配置；不要直接替换 N5C 的 kernel/module/artifact。
2. 下一次只增加 DSI/CCF 诊断，不改 clock rate、DTS 或 panel 时序：记录目标 orphan 名称、父 clock、prepare/enable 计数和 `clk_core_prepare_enable()` 返回码；在 10nm VCO prepare 入口记录当前 rate/pll_on，并定位 panel transfer 的 host power_on 与返回值。
3. 源码 `drivers/clk/clk.c:2095` 的 `__clk_set_parent_before()` 调用 `clk_core_prepare_enable()` 没有检查返回值，之后仍更新树；`:3829` 的 orphan reparent 再调用 after 平衡计数。它与现有 warning 链吻合，但尚未证明具体哪个 orphan/prepare 分支失败。不能仅为消除 warning 就跳过父时钟启用或修改通用 CCF。
4. 独立处理 GPU SQE/ZAP 固件来源、路径和实际加载证据；不与 PLL/DTS 修正混在同次实验。
5. 显示扫描输出、GPU 提交/渲染验收后，再集成回 N5C Arch/systemd 环境和 Mesa/Wayland。Steam/Proton 不属于本轮已完成内容。

下一工程师的最短路径：先读本文和 `acceptance.json`，然后只读 B3 `pll-stack.txt`、冻结源码 clk.c 上述函数、`dsi_phy.c:703`、`dsi_host.c:1771`。B2 源码与 B3 输出都保留在 WSL；更改源码前另作可追溯隔离，不覆盖已审 B2 patch。若重新跑 B3，先做 artifact review 和 Fastboot 门禁，再 boot；ACM 出现后以 `tools/n6_serial_capture.ps1 -ArtifactDir <新证据目录> -CommandFile tools/n6_diagnostic_command.txt` 获取有限证据。完成标记仅证明命令结束，不代表其中每条 sysfs 查询都成功；应检查实际输出和验收值。切勿把诊断镜像 flash 到分区。

## 最终状态

**N6 DISPCC supplier-gating 修正：两次 RAM boot 复现通过；N6 显示/GPU 整体仍未完成。**

- 手机最后状态：B3 第二次 RAM 救援启动，COM3 可交互；串口读取句柄已关闭。并非当前仍在 Fastboot。
- 当前主要阻塞：DSI PLL 注册期失败及 CCF 计数 warning、panel DCS -22；另有 SQE firmware 缺失及未验证的 ZAP 路径。
- 未验收：屏幕实际点亮、GPU 渲染、Vulkan、Wayland/Gamescope、Steam。用户只确认重新进入 Fastboot，没有提供屏幕观感，因此不能记录为“已亮屏”或确定“黑屏”。
- 本轮手机操作：RAM boot 共 3 次（B2 对照 1，B3 2）；有限串口诊断 5 次；没有通过工具执行重启（两次重新进入 Fastboot 由用户操作）；没有执行持久化写命令。内核自身会枚举 UFS，不能称“UFS 从未被访问”，但本轮没有主动读写 UFS 块设备或挂载分区。
- 构建已退出成功，无后台编译待完成；两个 Luna 子任务仅做只读分析。
- N5C 基线、主项目旧文档与既有源文件未替换；没有提交 Git commit/PR，也没有自动并入原窗口主文档。
- 新增工具：n6b3_prepare.sh、n6b3_build.sh、n6b3_package.sh、n6_serial_capture.ps1、n6_diagnostic_command.txt、n6_stack_command.txt。prepare 脚本刻意拒绝覆盖已存在输出目录；build/package 可用于重建，但重建产物必须重新审查，不能沿用旧 SHA256。
- 交接入口：本文件；实验产物与日志目录均如上，全部保留以便原窗口审核。
