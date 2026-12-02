# N9-B 阶段交接：Gamescope 嵌套合成与实体显示

日期：2026-09-30。设备：Xiaomi Mi MIX 2S / polaris / SDM845 / Adreno 630。

**本轮验证结论：PASS — SDL/Wayland 宿主后端 + Xwayland Vulkan 客户端 + Gamescope 强制合成 + 实体屏幕。待原项目窗口审核并入主文档。**

该结论有明确范围：一次新的 RAM boot 中，`vkcube --wsi xcb --c 6000` 完成有限帧工作负载，客户端和 Gamescope 均自然返回 0，用户确认“能看到旋转的立方体”。没有完成 Gamescope 原生 DRM 启动、原生 Wayland 客户端呈现、Steam Gaming Mode、FEX/Box64 或 Proton。

## 1. 已验证链路和验收依据

```text
冻结的 mainline graphics RAM image
→ N5C：Arch ARM64 / systemd / RO NFS root
→ Weston 15 / FD630 GL / DSI-1
→ Gamescope 3.16.31：SDL 宿主后端，通过 Wayland 连接 Weston
→ Gamescope 内部 Xwayland :0
→ vkcube：XCB Vulkan WSI / Turnip A630 / Mesa 26.2.3
→ Gamescope --force-composition
→ Weston → 实体屏幕上的旋转立方体
```

| 验收项 | 实际证据 |
|---|---|
| 独立启动 | `artifacts/N9-B-LIVE-R2-20260930-005012/`：Sending/Booting OKAY；本轮仅一次 RAM boot |
| 基线 | N5C switchroot、arch_probe、stage、setup、handoff 顺序通过；PID1 systemd，minimal target 正常，NFS root RO |
| 硬件选择 | 日志识别 Turnip Adreno 630；设备 Vulkan API 1.3.354，Mesa 26.2.3；显式 ICD 路径固定 |
| Gamescope 合成 | 实际进程参数包含 `--backend sdl --expose-wayland --force-composition`；嵌套 swapchain 与内部 compositor 创建成功 |
| 客户端实际路径 | `xcb-live-proof.log`：实际命令为 `--wsi xcb`，`DISPLAY=:0`；连接内部 Xwayland；宿主 Weston socket 为 `wayland-n8c` |
| 实体显示 | `user-xcb-visual.txt`：用户确认“能看到旋转的立方体” |
| 有限工作负载 | 6000 帧配置；开始 uptime 670.36，结束 770.70，约 100.34 秒；没有人工终止此成功运行 |
| 退出 | `end-progress.log`：`CUBE_XCB_RC=0`、`GAMESCOPE_XCB_RC=0`；对应图形子进程已退出 |
| 隔离 | `live-proof.log`：Xwayland 独立 mount namespace；PID1/Gamescope 留在主 namespace；主系统 `/usr/bin/xkbcomp` 仍不存在 |
| 系统和存储采样 | `live-proof.log`：systemd running、无 failed units、sda–sdf 非时间块计数增量均为 0；这是运行中采样，不是完整退出后快照 |

没有采集逐帧 API trace、显示端像素回读或帧时间统计。因此 100.34 秒是这次工作负载耗时，不作为性能基准或逐帧无丢帧证明。

## 2. 修复与实验过程

### 2.1 运行库裁剪遗漏

初始归档在手机上 `gamescope --version` 返回 127，第一处错误是 `libXext.so.6` 缺失。实际手机 `ldd` 进一步发现 Xxf86vm、GL、xcb-render 缺失；GL 的依赖 GLX 也不在手机已交付包中。SDL2-compat 还会动态加载 SDL3，这不出现在普通 DT_NEEDED 递归检查里。

先前离线 `missing_needed=[]` 使用了比手机交付包更完整的暂存图形目录，结论不足以证明设备运行闭包。失败记录保留在 `live-r1/FIRST_FAILURE.md`、`ldd.log`、`ldd-modules.log`。修复采用独立 RAM 补充包，仅新增六组 SONAME/实际文件：GL、GLX、SDL3、Xext、Xxf86vm、xcb-render。没有替换 Mesa、Turnip、内核或 N5C rootfs。补充来源五个包均完成独立签名验证；旧 N7-A 资料没有签名结论，不能把它追认成当时已验签。

初期主机归档还曾存在重复路径、GTK 插件未排除等问题，在发送前被拒绝。历史中间 hash 不可作为可复现输入，以下列出的最终冻结 hash 为准。

### 2.2 Gamescope 原生 Wayland 宿主后端版本不兼容

日志先出现 `Couldn't create Wayland input objects`。启动有时限的 udevd、仅触发 input 子系统后，Weston 成功发现物理按键，但同一失败仍存在。

协议跟踪明确记录 Weston 宣告 `wl_seat` 版本 **7**。Gamescope 3.16.31 的 `CWaylandInputThread::Wayland_Registry_Global` 只接受版本 **>=8** 并绑定版本 8。这是本次原生 Wayland 宿主后端失败的直接解释，证据见 `live-r1/protocol-result.log` 和保留的 tagged source `WaylandBackend-upstream.cpp`。

单变量对照将 `--backend wayland` 改为 `--backend sdl`，其余图形配置保持不变，成功继续到 Vulkan swapchain、内部 Wayland server 和 Xwayland 初始化。SDL 宿主窗口仍连接 Weston 的 Wayland 会话；这没有修复原生 Wayland 后端的 seat 版本限制。

### 2.3 Xwayland 键盘编译资源和固定路径

先用 `-xkbdir /run/n8c-runtime/usr/share/xkeyboard-config-2` 指向冻结的 XKB 数据；`usr/share/X11/xkb` 是指向该目录的相对链接。随后日志明确暴露 `/usr/bin/xkbcomp` 不存在。Xwayland 的这个编译器目录是编译时固定路径，未发现可用的环境变量覆盖。

从签名验证的包中新增 xkbcomp 1.5.0 和 libxkbfile。没有向只读根目录安装文件。Xwayland wrapper 使用：

```sh
exec /usr/bin/unshare --mount --propagation private \
  /usr/bin/sh /run/n9b-xwayland-private-mount.sh "$@"
```

helper 在自身私有 namespace 中把原始 `/usr` bind 到 `/run` 下，以 RAM 符号链接目录保留原 `/usr/bin` 程序，再增加 xkbcomp 并仅对该 namespace bind 到 `/usr/bin`。最后 exec Xwayland。`--propagation private` 是必要边界，不能省略。该 namespace 随 Xwayland 退出消失，主系统 `/usr/bin` 不发生挂载替换。

R1 最后只保存了启动请求，没有保存结果。R2 新启动重新验证，XKB 编译成功，Xwayland 初始化通过，才建立此修复有效的证据。

### 2.4 子进程监护程序遗漏及假阳性退出码

R2 第一次完整启动随后报 `Failed to start process "gamescopereaper"`，但 Gamescope 自身返回 **0**。这次未启动立方体，明确判为失败。仅凭 Gamescope 的退出码不能验收。

从同一份已验签 Gamescope 包新增 `gamescopereaper`，不增加其他运行库。同时加入只负责记录的客户端 wrapper，保存实际协议环境、开始/结束 uptime、独立 PID 和客户端退出码。以后应沿用这个独立退出检查。

### 2.5 原生 Wayland 客户端黑屏与 XCB 对照

修复依赖后，`vkcube --wsi wayland` 已进入 `gamescope-0` 并选中 Turnip，但用户报告黑屏。跟踪证明客户端完成 xdg configure/ack、创建 dmabuf 与同步对象、提交第一张 buffer 并请求 frame callback，此后没有收到该 callback。运行约 98.61 秒后由本窗口终止客户端，客户端 RC=143；Gamescope 仍返回 0。此项 **FAIL / 未解决**。

缺少 `xdg_toplevel.set_app_id` 不能作为根因：tagged source 接受 XDG surface，并从客户端 PID 推导 appID。客户端发出 commit 也不能证明服务器已实际处理、合成或显示它。当前只能定位为 Gamescope 原生 Wayland 客户端首帧呈现/回调路径停滞，焦点选择与同步等原因均未最终确认。

单变量改成 `vkcube --wsi xcb`，复用同一 GPU、shader、6000 帧配置、Gamescope SDL 宿主后端、强制合成、Weston 和屏幕。该对照得到实际可见画面与双 RC=0。它为当前 Gamescope 基础可用性提供通过证据，不覆盖原生 Wayland 客户端失败。

## 3. 最终输入与哈希

项目目录均相对 `C:\polaris-project`。N9-B 路径下的归档不再重建；文档更正不得改变归档。

| 输入 | SHA-256 |
|---|---|
| `artifacts/N7-A-FREEDRENO-OFFSCREEN/candidate-r1/boot-n7a-r1-b6-freedreno-nfs-test.img` | `4498a77cc145e1768b08ced9d350480ad90db5a06d1d58033b37536ab387da8f` |
| N8B `rndis-bundle-r1/n8b-rndis-bundle.tar.gz` | `a3032388559545e1e53aec7a24dc779f49ee6946f94a1c9d10cf0796fbe53f2d` |
| N8C `runtime-r1/n8c-weston-runtime-r1.tar.gz` | `8bea924478bb1b61d8760634827e7d8eff794301326f170b2292f504cf99e7e4` |
| N9A `n9a-wsi-delta.tar.gz` | `17fd1f867dc290a52dab3deea1813d9e5ad39b11b1a4aa749ddcfc06c45670ab` |
| N9B `runtime-r1/n9b-gamescope-delta-r1.tar.gz` | `02776a347114e5f73683849dc815915af294b0e9a7fdb5f1160eb097887df2cd` |
| N9B `runtime-r2-addendum/n9b-runtime-r2-addendum.tar.gz` | `7322f4aa0617b6f9f620b5c1e70e7332d72f0173df99550211294bb301827bab` |
| N9B `runtime-r2-xkbcomp-addendum/n9b-xkbcomp-addendum.tar.gz` | `29169380949ad002bb0ea379f186878105c0aec4bd811e65920814a2ef15f613` |
| N9B `runtime-reaper-addendum/n9b-gamescopereaper-addendum.tar.gz` | `8ebe2e7cb18780c6847c0a53692999cbcf83039fc3bf49343a880d7798cd6e79` |
| N9B `live-r1/xwayland-private-mount.sh` | `e40038569844d21166cc62d82c10f30df6835fb40c0d95443c74ca838daa6701` |
| N9B `live-r2/cube-xcb-client.sh` | `a9711d6e759ce703e378d3a29ad95ee561bb57d60ab0280495ca9d10c6ebfa51` |
| N9B `live-r2/launch-sdl-xcb.sh` | `b9417519a3da232c973b720e51844b4de92e4f3e850f954aec028c4f21257f15` |

N9B 基包 14,357,194 字节；库补包 1,471,088 字节；xkbcomp 补包 167,434 字节；reaper 补包 73,382 字节。签名证据及原始包 hash 在各 runtime 目录。Arch ARM Build System 签名指纹：`68B3537F39A313B3E574D06777193F152BDBE6A6`。

## 4. 后续工程师复现步骤

1. 重新只读确认 Fastboot product=polaris 和 boot artifact hash，然后使用 `live-r1/ram-boot.ps1` RAM boot。不得把该脚本当作 flash 脚本，不使用 getvar all。
2. D001 rescue 只发一次 `/sbin/m1.7c-request-d004-rndis-test`；验证 D004_HOLD、ACM/RNDIS 和 IP。复用 BusyBox NFSv4.1/TCP/RO mount。主机当前记录：Windows 192.168.7.1:2049 转发至 WSL 192.0.2.1:2049；地址需每次重查。
3. 顺序执行已审 N5C 的 switchroot、arch_probe、stage、setup、handoff。当前成功启动证据目录时间后缀为 20260930-005157、005215、005220、005225、005231。
4. 启动 `--accept --inetd` 的限时 TCP receiver，绑定手机 `192.168.7.2:18889`，只写 `/run/n9-incoming`。使用 `live-r2/deliver-runtimes.ps1` 发送并检查六个归档，再按 `extract-reaper.txt` 添加 reaper。接收可能尚未结束时第一轮 hash 会不匹配；该脚本只重试有界 hash 检查，**直到 hash 匹配才解包**。
5. 使用冻结 Weston `launch-fixed.sh`，其 hash 为 `26797ac7b19902db1103160749c18d5c8ba3da106e92c476628fbd64f59ca2ba`。先备份 firmware_class path 到 `/run/n8c-fw-path.before`，临时设为 `/run/n8b-firmware`。启动限时 Weston/seatd，验证 FD630、DSI-1 与 `wayland-n8c` socket。不要设置 `MESA_LOADER_DRIVER_OVERRIDE=freedreno`。
6. 若无输入 seat，启动限时 udevd，**先确认 `/run/udev/control` 已就绪**，再只 trigger input 子系统并 settle。R2 第一次 trigger 早于 daemon 就绪，没有建立属性；第二次在控制 socket 就绪后生效。不要把“trigger RC=0”当作设备发现成功。
7. 复制 namespace helper 到 `/run/n9b-xwayland-private-mount.sh`，按 `prepare-candidate.txt` 创建 wrapper。wrapper hash 为 `ba7f9738da21d2d4be0ed2db962081ff49fcf5896bb2c02ba3e2ebba0babddb4`。
8. 将 `cube-xcb-client.sh` 复制为 `/run/n9b-cube-xcb.sh`，`launch-sdl-xcb.sh` 复制为 `/run/n9b-launch-xcb.sh`。保持 launcher 中的显式 ICD、LD_LIBRARY_PATH、RAM HOME/cache、XKB 数据、WLR_XWAYLAND 和模块路径。按 `start-xcb.txt` 设置冻结的 EGL/GBM/DRI 路径并启动，外层 timeout 180 秒、kill grace 5 秒。
9. 检查 `DISPLAY=:0`、实际 `--wsi xcb` 参数、可见画面和 `/run/n9b-cube-xcb.rc`、`/run/n9b-xcb.rc`。成功预期两者为 0；6000 帧测试约 100 秒。不能用同目录的 Wayland 失败脚本替换成功脚本。
10. 完成后采集完整日志、systemd failed units、块计数与 mount namespace；先停 Weston，再停 seatd/自有 receiver/udevd，避免同时杀组导致退出噪声。固件参数空字符串恢复应按字节核验；原始空值备份通常为单 LF，不能直接 cat 该文件写回而意外保留换行。

## 5. 收尾状态、边界和已知问题

最后成功运行于设备 uptime 770.70 自然结束；875.45 时保存了双 RC=0、图形子进程退出以及限时 udevd 退出记录。Xwayland 在主 compositor 退出后打印 Broken pipe，发生在子工作负载完成之后；不把它写成干净无告警退出。

本窗口之后发生长时间交互中断。2026-09-30 21:43 重新检查：COM16 不存在，Fastboot 中一台设备，product=polaris。**当前为 Fastboot；不要假定旧 `/run` payload 或 PID 仍存在。** 未为了补日志再次启动手机。完整退出后 systemd/块计数快照、手工停止 Weston/receiver 及 firmware path 字节恢复没有被保存，因此不声称这些收尾步骤已执行。主机 NFS/portproxy 未被本轮关闭或改写。

本轮没有 flash、erase、format、EDL、GPT、bootloader lock 或持久内部存储操作。采样时内部块写计数为零；这不等价于证明所有可能的底层控制请求均未发生。

仍未完成：

- Gamescope 原生 Wayland 宿主后端的 wl_seat 7/8 兼容。
- Gamescope 原生 Wayland 客户端首帧回调停滞，尚无最终 RCA。
- PipeWire client.conf 缺失，屏幕采集不可用；音频未验证。
- Compose/keysym、libinput quirks 等非致命警告；没有做完整输入/触摸验证。
- 原生 Gamescope DRM backend、HDR、VRR、所有格式/modifier、长时间稳定性和再次独立冷启动复现。
- FEX/Box64、x86_64 Steam、Proton、PC 游戏及 Gaming Mode 整合。

## 6. 建议下一步

先由主窗口审阅此候选里程碑，将 **“Gamescope SDL/Wayland 嵌套 + Xwayland Vulkan 客户端基础显示 PASS”** 与上述未完成项分别登记。保留成功的 XCB 路径作为后续 x86 游戏接入的图形基线。

若继续处理同阶段问题，下一次应在冻结成功包上增加服务端 XDG commit/focus/fence/present 观测，定位原生 Wayland 首帧停滞；不要把客户端没有 app_id、PipeWire 警告或启动过 Vulkan 单独当作根因。若推进下一功能，可单独立项最小 ARM64 上的 x86_64 转译执行验证，再接入已经可见的 Gamescope Xwayland 路径。本轮未开始该工作。

主要证据集中在 `artifacts/N9-B-GAMESCOPE/live-r1/` 和 `live-r2/`；验收索引为 `live-r2/acceptance.json`，完整证据清单为 `artifacts/N9-B-GAMESCOPE/HANDOFF_SHA256SUMS`。早期 `docs/N9_B_GAMESCOPE_HANDOFF_20260929.md` 是过程稿，由本文作为本阶段交接结果取代。

上游代码参考：[Gamescope 3.16.31 WaylandBackend](https://github.com/ValveSoftware/gamescope/blob/3.16.31/src/Backends/WaylandBackend.cpp)、[SDLBackend](https://github.com/ValveSoftware/gamescope/blob/3.16.31/src/Backends/SDLBackend.cpp)、[wlserver](https://github.com/ValveSoftware/gamescope/blob/3.16.31/src/wlserver.cpp)。本轮原生 Wayland 结论边界另见 `live-r2/NATIVE_WAYLAND_LIMITATION.md`。
