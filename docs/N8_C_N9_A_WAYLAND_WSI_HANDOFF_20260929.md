# N8-C / N9-A：Wayland 客户端与 Vulkan WSI 阶段交接

日期：2026-09-29，主机 UTC+08:00。手机没有同步墙上时钟，systemd 将时间推进到内置 epoch，因此串口里的 2026-07-24 不是本次实验日期；关联记录应使用主机文件名、命令、PID 和内核 uptime。

## 范围与基线

**本轮结果：N8-C PASS；N9-A PASS — Vulkan Wayland WSI 实体显示和有限帧数正常退出通过。** 两项均为同一独立 RAM boot 中的阶段验证，不等于双启动复现或日常可用性完成。

本轮从 N8-B 已验收的实体屏幕呈现继续，完成 Wayland 前置链，再测试 Vulkan Wayland WSI。用户中途将范围收敛为先解决当前项及下一个问题，Gamescope 停在离线准备，不做真机启动。

复用 N7-A graphics-capable RAM 镜像：14,508,032 bytes，SHA-256 `4498a77cc145e1768b08ced9d350480ad90db5a06d1d58033b37536ab387da8f`。内核 `7.1.0-rc1-sdm845-g85f1df2a4ec7`。未修改 kernel、DTB、initramfs 或权威 N5C rootfs。

一次新 RAM boot：`artifacts/N8-C-LIVE-20260929-051410/`。D001→D004 一次，BusyBox NFS root mount 成功，复用已审 N5C stage/setup/handoff，systemd PID1、minimal target、tty service 正常；root NFS RO、/run tmpfs。记录位于 `artifacts/M1.7C-NETWORK-N5C/{switchroot-20260929-051449,arch_probe-20260929-051532,stage-20260929-051542,setup-20260929-051547,handoff-20260929-051554}/`。后续图形实验均使用这个启动，未再次 Fastboot boot。

## 已解决：N8-C Wayland compositor 和客户端实体显示

**N8-C PASS（本轮单启动、有限时长验收）。**

- Weston 15.0.1 DRM backend、GL renderer、kiosk shell 实际启动。
- libseat/seatd 成功授予设备控制；使用 `/dev/dri/card0` 和 `/dev/dri/renderD128`。
- compositor：EGL 1.5 Mesa、OpenGL ES 3.2 Mesa 26.2.3、GL_VENDOR=freedreno、GL_RENDERER=FD630。
- DSI-1 enabled；1080×2160@60，XR24/XRGB8888；Wayland socket `/run/n8c-xdg/wayland-n8c`。
- `weston-simple-egl` 真机呈现旋转三角形，用户对明确询问回复 **“能看到”**。
- 客户端 180 秒有界运行，输出连续五秒区间帧率，首段约 59.6 fps，其余大多 60.2 fps；这是 demo 自报计数，不是严格帧延迟或掉帧测量。
- 180 秒到时发送 SIGINT，日志有 `simple-egl exiting`；外层 timeout 返回 124，属于预设时长结束，不伪装为客户端自然返回 0。
- 后续 systemd 为 running、failed units 无条目；sda–sdf 非时间 block-stat 增量均为零。

### 第一处失败与单变量修复

首次带自动 EGL 客户端的 Weston 很快退出。日志已经证明 FD630 和 DSI 初始化成功，不能把退出直接归为 compositor/内核失败。

1. 仅去掉自动客户端启动，Weston 持续存在并建立 socket，定位到客户端。
2. 单独运行客户端，保留 `MESA_LOADER_DRIVER_OVERRIDE=freedreno` 时，出现两条 `DRM_IOCTL_MODE_CREATE_DUMB failed: Permission denied`，客户端 SIGSEGV，RC=139。
3. **只去掉该 override**，其余运行库及路径相同，客户端持续运行。随后 180 秒展示得到用户确认。

修复文件：`artifacts/N8-C-WAYLAND-COMPOSITOR/live-r2/launch-fixed.sh`。它显式 unset 该变量，保留冻结 EGL/GBM 路径、seatd、RAM 环境；compositor 和客户端分开启动。

Mesa 上游说明 override 是驱动二进制名；源码把它用于 `<name>_dri.so` 查找。Gallium 的 Freedreno 名称不等同于此处的加载器名称；完整冻结包有 `msm_dri.so`，没有 `freedreno_dri.so`。这支持名称/加载路径不匹配解释，但没有取得客户端栈或 core，**SIGSEGV 内部具体位置未证明**。不需要为本次修复改内核，也没有把变量改成另一个猜测值。

源码与复核：MESA_OVERRIDE_REVIEW.md（本地归档），引用 [Mesa 环境变量文档](https://docs.mesa3d.org/envvars.html) 和 [Mesa 26.2.3 loader.c](https://gitlab.freedesktop.org/mesa/mesa/-/blob/mesa-26.2.3/src/loader/loader.c)。

### 保留的限制

没有输入设备被识别，启动明确允许无输入；libinput quirks 默认路径仍未找到。触摸/键盘交互未验收。暂停期间 900 秒总计时器结束 compositor 和 seatd，日志有连接 broken pipe；之后重新启动 compositor 成功。不能据此宣称完整桌面退出/VT 恢复已验收。原 N8-B KMS restore EINVAL 历史债务也没有被本轮自动关闭。

## Runtime 交付与主机状态

N8-B 原 archive SHA-256 `a3032388559545e1e53aec7a24dc779f49ee6946f94a1c9d10cf0796fbe53f2d`，N8-C Weston archive `8bea924478bb1b61d8760634827e7d8eff794301326f170b2292f504cf99e7e4`。两者手机端校验后解压到 /run。N8B 内旧 harness 没有执行。

本次 Windows HTTP 入站连接超时；即使正常 UAC 创建了限定手机地址的临时端口规则，仍超时，因此不能断言“唯一原因就是防火墙”。临时规则已经自动移除，`firewall-state.txt=REMOVED`。

采用电脑主动 TCP 发送、手机 systemd-socket-activate 接收的替代方案。限定手机 `192.168.7.2:18889`、接收文件 `/run/n9-incoming`，接收端与子进程有 timeout，传输后核对完整 SHA-256。初次遗漏 --accept，dd 报 socket 未连接，零长度目标被后续正确接收覆盖；加入 --accept 后成功。该修复和图形变量分开验证。没有新增 NFS child export。

## N9-A Vulkan WSI 输入与测试设计

使用官方签名 Arch Linux ARM `vulkan-tools 1.4.357.0-1`，包 SHA-256 `c251a1c0f6883a4092cbae685923b803a10b44ce4cde6f367f8523d4b1e4bfc3`，签名指纹 `68B3537F39A313B3E574D06777193F152BDBE6A6`。HTTP 仅用于传输，真实性依据 detached signature；没有以无签名仓库数据库作为信任依据。

增量包 `artifacts/N9-A-VULKAN-WSI/n9a-wsi-delta.tar.gz`，3,444,903 bytes，SHA-256 `17fd1f867dc290a52dab3deea1813d9e5ad39b11b1a4aa749ddcfc06c45670ab`。含 vkcube、vulkaninfo、冻结 libvulkan/Turnip/ICD 和 libxcb-keysyms，6 个普通文件；31 个 ELF 对象的静态依赖检查完成。其余复用 N8-C/N8-B/N5C；没有覆盖原始 runtime。手机端完整校验通过。

`vulkaninfo --summary` 退出 0：仅选定的 Turnip ICD、A630、vendor 0x5143、device 0x6030002、设备 API 1.3.354、Mesa 26.2.3。Loader 1.4.357 不表示设备支持 Vulkan 1.4。`--summary` 关于 DISPLAY 未设置的信息不能作为 WSI 失败，实际演示明确选择 Wayland。

测试命令：

```sh
XDG_RUNTIME_DIR=/run/n8c-xdg WAYLAND_DISPLAY=wayland-n8c \
LD_LIBRARY_PATH=/run/n9a-runtime/usr/lib:/run/n8c-runtime/usr/lib:/run/n8b-runtime/usr/lib \
VK_ICD_FILENAMES=/run/n9a-runtime/usr/share/vulkan/icd.d/freedreno_icd.json \
MESA_SHADER_CACHE_DISABLE=true \
timeout -k 3s 140s /run/n9a-runtime/usr/bin/vkcube \
  --wsi wayland --gpu_number 0 --present_mode 2 \
  --width 540 --height 1080 --c 6000
```

这使用标准 Khronos demo 的 shader 渲染与 Wayland swapchain/present 路径，不是 N7-B 的离屏 compute 测试。明确选用 FIFO，未启用不存在的 validation layer。上游程序/CLI 语义复核：review.md（本地归档），[Khronos cube.c v1.4.357](https://github.com/KhronosGroup/Vulkan-Tools/blob/v1.4.357/cube/cube.c)。

用户已在运行期间明确确认 **“能看到旋转的立方体”**。运行日志选中 `Turnip Adreno (TM) 630`。最终退出和清理结果见下方追加的本轮验收记录。

## N9-A 最终验收和限制

**PASS — TURNIP WAYLAND WSI ON PHYSICAL DISPLAY。**

- `--wsi wayland` 明确选择 Wayland；A630/Turnip 身份由程序输出及同一会话的 vulkaninfo 双重记录。
- 用户确认旋转立方体真实可见，区别于此前 GLES 三角形。
- 6000 帧有限运行自然结束，`VKCUBE_RC=0`，没有触发 140 秒兜底 timeout，也不是人工 kill 得到的成功。
- 上游循环调用 acquire、render/submit、queue present；此程序的完成语义结合实际画面证明此处的 surface/swapchain/present 路径工作。没有独立 Vulkan API trace，不能宣称逐次 present 都由追踪器计数确认。
- 本轮没有额外 GPU 图像像素 readback；输出正确性的量化 readback 仍引用此前 N7-B/N8-B，不能把肉眼确认写成逐像素一致。
- 运行期间 compositor 保持 FD630/GL + DSI XR24 输出，systemd running、failed units 无条目、sda–sdf block-stat 非时间计数增量为零。
- 本阶段内核日志出现三组 `unsupported fmt: XB4H`、modifier `0x500000000000001` / `unsupported pixel format`。它们未阻止本次可见呈现和正常结束，但相应格式不能声称支持；尚未对具体调用者/API 建立逐条关联。直接 scanout、HDR/高位深格式、所有 modifier 组合均未验收。
- 未发现本次截取后段中的 GPU hang/reset 记录；有限日志观察不是长时稳定性保证。

完整记录：`artifacts/N9-A-VULKAN-WSI/{start-cube.txt,cube-probe.log,acceptance-final.log,vulkaninfo.log,wayland-and-vulkan-progress.log}`。

## 最终清理和接手状态

最后一次 Weston 使用已记录 PID 且核对可执行文件路径后发送 SIGTERM；seatd 记录客户端正常断开后停止，没有出现此前总计时器同时终止两者的 broken-pipe 尾部信息。未额外执行手工 modeset。该过程证明用户态进程退出，但没有验证退出后恢复到原 fbcon 的视觉效果，不关闭历史 KMS restore 技术债。

`restore-confirm.log` 确认：Weston、seatd、vkcube 均不存在；手机接收监听端口 18889 不存在；firmware_class.path 与运行前逐字节 cmp 返回 0，内容为单个换行（空值的 sysfs 展示）。第一次直接回写备份导致多一个换行，随后通过空字符串值纠正并核对，相关记录保留。

Windows 临时 firewall rule 已移除，18888 HTTP listener 不存在。父 NFS exports 配置仍为 SHA-256 `97f9dd7d3705d027e55f8bf4ee925000e3908054b08e481b4538221e8cbce751`。维持 NFS root 所需的 Windows 地址、portproxy、WSL 和 NFS 没有关闭。

手机仍是本次 systemd RAM 会话。`/run/n8b-runtime`、`/run/n8b-firmware`、`/run/n8c-runtime`、`/run/n9a-runtime` 以及日志保留在 tmpfs，便于下一次检查；**当前没有运行图形桌面，也没有配置开机自动图形启动**。后续如复用这些路径，必须先核验进程、hash、固件参数；手机重启后它们全部丢失。

下一工程师在当前会话中恢复测试的最短路线：

1. 读 PID1、/proc/mounts、DRM nodes、systemd 健康状态，确认是本轮仍存活的会话；否则重新走已审 RAM boot 和 N5C 流程。
2. 校验已保存 archive/phone 文件；保存当时 firmware_class.path，临时指向 `/run/n8b-firmware`。
3. 使用 `launch-fixed.sh` 启动 Weston（必须另加有限时长监督），确认 FD630、DSI、socket。
4. 执行本文件的固定帧数 vkcube 命令，读取实际返回码及新日志，不复用旧 RC 文件。
5. 停止已核验 PID，先让 Weston 退出再结束 seatd；恢复固件参数并核对；保存完整证据。

本轮没有 flash、erase、format、EDL、GPT/lock 修改或持久手机文件写入。没有修改 N5C package database。主机新增包仅下载/验签/解压到隔离 staging，未安装进 WSL 系统或手机 rootfs。

## 后续边界

截至本交接写成时，Gamescope 仅完成独立主机 staging：28 个包签名验证，静态 ELF 依赖检查无 missing；未构建最终交付包、未动态插件检查、未启动。此为 2026-09-29 的历史状态，后续 2026-09-30 N9-B scoped live result 已另行记录并于 2026-10-01 并入主线；不得据此改写本次交接的原始时间线。当前权威状态见 `docs/N9_B_GAMESCOPE_HANDOFF_20260930.md` 与 `artifacts/N9-B-GAMESCOPE/N9B_MAINLINE_MERGE_20261001.md`。

之后合理顺序为：保存并复现当前 Wayland/WSI baseline → 单独验证 Gamescope 嵌套路径 → 输入与帧节奏/温控 → x86 转译和 Steam。任何 persistent install 或手机内部存储操作都不属于本轮。
