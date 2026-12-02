# N6 显示与 GPU 阶段交接：B4–B6

时间：北京时间（UTC+8），2026-09-26 至 2026-09-27。此文独立提交给原项目窗口审核，不覆盖既有 N5C/B3 验收。

## 已证实进展

1. B4 诊断证明：注册时钟提供者时发生的早期 PLL -110，不等于后续显示模式设置失败。正式上电时 PLL 可以锁定。
2. 面板 -22 的具体原因已由同次运行日志确认：panel 发命令时 host power_on=0，host 随后才开始上电。
3. B5 只增加 `pinfo->base.prepare_prev_first = true`，面板 DCS -22 消失。用户确认屏幕有文字或图像。
4. B6 加入核验过的 A630 SQE/GMU 和 Polaris ZAP 固件，真机识别 A630，GEM 分配、映射、CP_NOP 提交、输出 fence 成功。
5. CPU 彩条已通过 fb0 mmap 写入，用户随后明确确认“现在有彩条，也有文字”。因此本次实际 Linux 扫描输出已获人工确认；文字可能来自同时活动的控制台，不应描述为纯净无叠加画面。

**验收边界：已经在两次独立启动中证明 GPU 命令提交路径，尚未证明 shader/3D 渲染、Mesa/Freedreno、Turnip/Vulkan 或游戏。与 N5C Arch/systemd 的集成尚未完成。**

## B4：仅诊断，纠正旧因果判断

保留 B3 配置、DTB、原救援 ramdisk、启动参数。基于 B2 源码建立独立源快照 `.../src/sdm845-mainline-linux-N6-B4`，四个文件新增诊断：clk.c、dsi_phy_10nm.c、dsi_host.c、dsi_manager.c。没有改变原有错误返回、时钟频率或执行顺序。

- 产物：`artifacts/N6-B4-DSI-CCF-DIAG/boot-n6b4.img`，13,971,456 字节。
- SHA256：`bd693b82a487d6de594af13970cffcf388bab3c7c1f94cb5d7f16fca5b7f11eb`。
- patch：同目录 `b4-only.patch`。
- 真机证据：`artifacts/N6-B4-LIVE-20260926-201912/diagnostic.txt`。

关键记录：

| 内核秒数 | 事件 |
|---|---|
| 0.345090 | orphan 为 disp_cc_mdss_pclk0_clk_src；parent=dsi0_phy_pll_out_dsiclk；flags=0x1004；prepare/enable 均为0 |
| 0.345123 | VCO prepare 采用1,000,000,000 Hz，pll_on=0 |
| 0.350296 | VCO 返回 -110，父 clock prepare 返回 -110 |
| 0.915428 | 面板命令被 host 拒绝：msg=1、power_on=0、rc=-22 |
| 0.915460 | 此后才开始 bridge power-on |
| 0.916705 | PHY enable 返回0 |
| 0.917055 | 正式 VCO prepare 使用1,839,575,976 Hz |
| 0.917193 | VCO rc=0、pll_on=1 |
| 0.939410 | host power ready |

因此不能继续把 panel -22 归为 PLL 始终不能锁定。早期 orphan 路径仍有错误和 CCF warning，原因与清理未完成；不能称它无风险，只能说本次正式显示时钟能成功。

## B5：面板顺序修正

正确的驱动是 `drivers/gpu/drm/panel/panel-novatek-nt35596s.c`，匹配 `jdi,fhd-nt35596s`。早期子代理误查过 r63452，后经 DTS 和驱动 compatible 更正；结论依据实际匹配驱动。

在 `nt35596s_panel_add()` 的 drm_panel_init 后、drm_panel_add 前增加一行：`pinfo->base.prepare_prev_first = true;`。

DRM panel bridge 将它转为 pre_enable_prev_first，使上游 DSI bridge 先上电，再让面板发 DCS。参考同类上游修正：[Qualcomm 作者的 prepare_prev_first 补丁](https://lore.gitlab.freedesktop.org/drm-ai-reviews/20260323-panel-fix-v1-1-9f12b09161e8%40oss.qualcomm.com/)。该补丁针对另一面板；Polaris 修改以本地源码和 B4 实测为依据。

- `artifacts/N6-B5-PANEL-PREPARE-ORDER/b5-only.patch` 保存唯一功能修改。
- 镜像13,971,456字节，SHA256 `ff5065fe6afcf553d9d5bf1f0fc123a99fe07f9270fa22075016f7f8e53b2707`。
- 运行证据：`artifacts/N6-B5-LIVE-20260926-202104/diagnostic.txt`、`display-state.txt`。
- 0.515180 host ready；没有再次出现 DCS Init -22；正式 PLL 多次 rc=0。
- 用户在对话中确认“已经有文字或图像”。未收集照片，且当时没有特定测试图案，故不替代彩条验收。
- backlight actual_brightness=2048、max=4095、bl_power=0；fb0=msmdrmfb，1080×2160，32bpp。

为增量构建复用 B4 源码/输出目录，其工作文件现在包含 B5 一行修正。B4 的镜像和 patch 已冻结，没有覆盖。恢复 B4 可从 B2 源码快照应用 b4-only.patch；B5 再应用 b5-only.patch。不要把目录名 B4 理解为当前源码仍只有 B4。

## B6：固件与手动测试工具

镜像：`artifacts/N6-B6-FIRMWARE-TOOLS/boot-n6b6.img`。

- 大小14,589,952字节；SHA256 `847280956d6080f5bfbfe70d0414a101f022e1de813a8621b537de30565db743`。
- B5 kernel+DTB 字节不变；原 initramfs 中所有条目保持不变，只追加固件、许可、来源记录、两个不自动运行的测试工具。
- Android header v1、page4096、kernel0x8000、ramdisk0x01000000、tags0x100、cmdline均保持；解包 payload 比较和 gzip 校验通过；小于16MiB。
- `tools/n6b6_package.py` 构建；`additions.json` 记录新增条目散列；artifact-review.json 与 unpack-review.txt 记录审查。

固件仅使用 `artifacts/N6-GPU-FIRMWARE-STAGING/verified/`，不要使用其父目录早期暂存文件。子代理因额度中断，主代理重新完成来源核验；旧 SQE 与当前选定版本不同，未用旧文件启动。

| 设备内路径（相对 /lib/firmware） | SHA256 |
|---|---|
| qcom/a630_sqe.fw | 1c21b527d9183487cc550dabbb3f43e555df5a977a461934fc61f0635a9aa90c |
| qcom/a630_gmu.bin | da8d9b1b1f5c1a0b311f32567093b4828f3c80031dd8435f91ac13c664e173a6 |
| qcom/sdm845/Xiaomi/polaris/a630_zap.mbn | c0a830808c7ae886e5a5b6dec48afb9c9805d0579d9cac498ebc36b8b06bedde |

SQE/GMU来自 linux-firmware 固定提交 `9b858e5bb58d7bf1fc4d8818cb9100aed6d46f6a`，许可文件在 LICENSES 下。ZAP来自 [Polaris 固件仓库](https://github.com/MollySophia/firmware-xiaomi-polaris/tree/d88ffb2ee182d07567bf280fc4a8493f975ae977) 固定提交；仅将文件放到冻结 DTS 需要的 Xiaomi/polaris 路径，没有使用通用 SDM845 ZAP。旧 postmarketOS recipe 所引用历史提交已不能下载，改为核验此仓库实际固定提交。全部 URL、版本、字节数和散列在 verified/provenance.json。

## B6 真机结果

运行目录：`artifacts/N6-B6-LIVE-20260927-081705/`。

- `boot-state.txt`：SQE/GMU明确 loaded；三份固件在设备 RAM 内 SHA256 与主机一致；正式显示 PLL 成功。
- `gpu-test.txt`：GPU_ID=0x276（630），CHIP_ID=0x6030002，GMEM=1,048,576字节；创建4KiB GEM，提交普通 CP_NOP，输出 fence 成功，GPU_TEST_RC=0。
- 测试没有 MSM_SUBMIT_SUDO、原始 MMIO、UFS 访问；fence poll 上限3秒，CPU_PREP上限1秒。命令结束有唯一 nonce 标记。
- ZAP 没有单独的成功日志，不能伪称采到了 SCM 成功返回值；在对应驱动路径下成功初始化和提交提供了间接支持。SQE/GMU加载有直接日志。
- `fb-test.txt`：FB=msmdrmfb，1080×2160，32bpp，stride=4352、size=9400320；mmap后 CPU 写八条竖向彩条，FB_TEST_RC=0。这是 CPU 填充，不能称 GPU 绘图。
- `tools/n6_gpu_probe.c`、`tools/n6_fb_pattern.c` 为测试源码。GPU helper 的 PKT7/CP_NOP 编码和 UAPI 来自冻结内核；详情见 N6-GPU-TEST-STAGING/README.md。README中早期“host-only”表述是开发期描述，实际可执行文件在本次运行于手机。

## 未完成与下一步

1. 两次彩条人工观察均已确认；保留 B6 作为下一阶段图形用户态测试起点。
2. 补充真正 GPU 数据写回或 shader/渲染测试；NOP fence 不能替代 3D验收。
3. 在独立可回退环境引入 Mesa/Freedreno/Turnip。现有 Arch NFS root 缺相应库和工具；不要宣称已经加速渲染。
4. 将显示修正与固件以可追溯方式集成到 N5C，保持现有 N5C基线产物不变。
5. 继续定位注册期1GHz PLL错误/CCF warning；fbcon还出现 sys_imageblit/sys_fillrect 地址空间 warning。运行时 GMU supplier sync_state pending 也保留，未因为单次提交通过就认定所有电源管理完好。

## 安全与当前状态

本阶段 B4、B5各一次、B6两次，共四次 RAM boot；没有 flash/erase/format/EDL/GPT/锁状态修改，也没有主动挂载或读写手机内部块设备。固件与测试工具写入 initramfs RAM；彩条写入 framebuffer RAM，属于已授权显示测试。内核会枚举 UFS，不能说硬件从未访问存储。

最后观察是 B6 第二次救援系统，COM3可交互，串口句柄已经关闭；当前不是 Fastboot。原 N5C 和 B3产物未替换。此阶段暂无后台构建。不应按“显示/GPU全部完成”并入主文档。

## 第二次独立验证

2026-09-27 08:21:01，用户重新进入 Fastboot 后，对同一 B6 镜像重新校验散列、单设备、产品与解锁状态，再 RAM boot。证据目录 `artifacts/N6-B6-REPEAT-20260927-082101/`。

- GPU_ID=630、CHIP_ID=0x6030002，CP_NOP 提交和 fence 再次成功；GPU_TEST_RC=0。
- fb0布局与首次一致，彩条写入返回0。
- 两次日志内容检查及散列汇总于 `artifacts/N6-B6-FIRMWARE-TOOLS/acceptance.json`。
- 用户对第二次彩条明确回复“是，彩条正常出现”。因此两次独立启动均有实际彩条的人工观察与软件日志配对。

## 本轮限定里程碑

**N6：实际显示扫描输出 + A630 普通命令提交通路，双 RAM 启动验证通过。**

该里程碑不包含 GPU shader/3D 渲染。下一阶段应以 Mesa/Freedreno 离屏绘图并验证像素结果为首个验收目标，再做渲染到屏幕和 Turnip/Vulkan；不能用此次 NOP fence 代替那些测试。早期 PLL/CCF warning、fbcon warning及电源管理问题继续列为已知技术债。主文档合并时请保留这些边界。

## 用户要求暂停：交接冻结

2026-09-27，用户要求“修完这部分功能暂停推进，直接写交接文档”。本轮在上述限定里程碑处停止：面板调用顺序修正、固件接入、两次彩条显示和 GPU 提交均已完成；未继续推进 Mesa、shader、Vulkan 或 N5C集成，未开展新的设备实验。

接手时先确认当前物理状态，不要假定手机仍在 Fastboot。最后实测为 B6 救援运行中，屏幕正常彩条，COM3串口连接已关闭。无需恢复 boot 分区；全部实验为 RAM boot。没有后台构建、串口采集或计划中的自动设备操作。上述“下一步”为交接建议，不是仍在执行的工作。

原项目窗口可直接审核本文、B5单行 patch、B6 artifact-review.json/provenance.json/acceptance.json及两次 live目录，然后按限定里程碑并入主文档。不要将本次修正标为“所有 PLL问题已修复”或“3D加速已验收”。
