# N23 FEX Vulkan Wayland WSI 交接 — 2026-10-05

## 当前结论

**软件链已通过；1080×2160 实体全屏观察仍待用户确认。** 不把“请求全分辨率/返回0”直接写成“全屏视觉验收通过”。用户第一次反馈为“不是全屏显示”，对应540×1080客户端。后续全尺寸测试的观察问题已发出，但截至本记录尚未收到答复。

成功软件路径：x86_64 vkcube-wayland → FEX2609.1 → guest x86_64 Mesa26.1.6 Turnip/Wayland → ARM64 Weston15/Freedreno FD630/Mesa26.2.3 → DRM/KMS DSI-1，1080×2160@60。

- 540×1080客户端，3600帧上限，正常RC0；用户报告非全屏。
- 1080×2160无协议调试日志客户端R4，同样3600帧上限，正常RC0。
- 同尺寸协议诊断采集到1136次`wp_presentation_feedback.presented`；诊断20秒外部timeout返回124，**不是正常退出PASS**。
- full R4进程maps证明guest x86_64 vkcube、libvulkan_freedreno、libwayland-client被加载；没有native Vulkan host thunk映射。不能宣传成native thunk或Steam已运行。
- 全部在boot `00000000-0000-4000-8000-00000000000d`内，未跨boot复验，未测试Gamescope宿主中的FEX窗口。

## 运行包、代码与复现

设备仍是N21 thermal-only RAM镜像上的Arch N5C RO NFS。没有新kernel/DT、没有flash/erase/format/EDL/UFS持久安装。

使用已验收N8C archive `artifacts/N8-C-WAYLAND-COMPOSITOR/runtime-r1/n8c-weston-runtime-r1.tar.gz`，SHA256 `8bea924478bb1b61d8760634827e7d8eff794301326f170b2292f504cf99e7e4`，1273成员路径/link审查通过。解包至 `/run/n23-wsi/n8c-runtime-root-r1c`，以 `/run/n22-gpu/native`提供N22已审Mesa/EGL/GBM库。未下载/安装新包。子代理只做主机审查，root统一操作设备。

Root源码：`artifacts/N23-FEX-WSI-R1-20261005/launch-compositor-r2.sh`与`launch-client-r4-full.sh`。前者基于已验收N8C live-r2 launcher，仅适配RAM目录/输出路径并加入精确固件恢复和fbcon unblank；继续unset MESA_LOADER_DRIVER_OVERRIDE，EGL/GBM/modules显式限定。seatd仍用默认`/run/seatd.sock`。客户端不继承ARM64 LD_LIBRARY_PATH，不启用native thunk，选择明确guest ICD。

已准备好compositor/socket/guest/runtime时的关键命令：

```sh
export HOME=/run/n22-fex/home XDG_CONFIG_HOME=/run/n22-fex/config
export XDG_DATA_HOME=/run/n22-fex/data
export XDG_RUNTIME_DIR=/run/n23-wsi/xdg WAYLAND_DISPLAY=wayland-n23
export FEX_ROOTFS=/run/n22-guest FEX_HOSTFEATURES=disablesve
export VK_ICD_FILENAMES=/run/n22-guest/usr/share/vulkan/icd.d/freedreno_icd.json
unset LD_LIBRARY_PATH FEX_APP_CONFIG DISPLAY WAYLAND_DEBUG MESA_LOADER_DRIVER_OVERRIDE
/run/n22-fex/runtime-minimal/usr/bin/FEX /usr/bin/vkcube-wayland \
 --width 1080 --height 2160 --c 3600
```

实际launcher有180秒轮询、TERM/KILL上限，并保存pid/maps/rc。不要不加时间上限地照抄命令。也不要直接用`weston --version`缺少LD_LIBRARY_PATH的失败当作缺包：早期辅助probe曾因此失败，完整launcher已正确设置依赖路径。

## 保留失败与当前稳定性边界

1. Root首次适配把客户端seat socket改为`/run/n23-wsi/seatd.sock`，server仍用默认socket，3.2秒检查失败。只改回默认路径后启动成功，失败记录保留。
2. 第一Weston会话中，540窗口结束后的1080×2160尝试触发guest `demo_prepare_buffers cube.c:1225 assert !err`，客户端RC134；随后收集到旧Weston用户态SIGSEGV。不能仅凭这些时间相邻结果判定其因果顺序或把尺寸认定为唯一根因。
3. 一次协议诊断执行时socket已不在，RC1。它是过期compositor会话上的无效诊断，不是Vulkan功能失败。
4. 重启同一Weston配置后，全尺寸协议诊断连续present；之后移除WAYLAND_DEBUG的全尺寸客户端R4正常结束，显式TERM Weston后的owned清理也完成。这反驳“1080×2160一定不支持”，但**没有关闭旧Weston会话复用/崩溃问题**。

guest vulkan-tools包是`1.3.275.0+dfsg1-1`。参考[Khronos v1.3.275源码](https://github.com/KhronosGroup/Vulkan-Tools/blob/v1.3.275/cube/cube.c)中1225并不是失败Vulkan调用，Ubuntu修改后的精确行映射未确认；不能凭行号宣称已定位vkCreateSwapchainKHR。未使用猜测的linear/noubwc开关去掩盖问题，也未改Mesa/Weston源码。

有18条新增unsupported XB4H format/modifier相关内核日志，已保留；不影响本次成功软件路径，但所有格式/修饰符支持仍未验收。没有新增kernel Oops/panic/BUG/Call trace/GPU hang。用户态assert/SIGSEGV单列，不能通过“内核无fatal”将其抹去。

## 收尾与证据

R4客户端结束后，root按pid/exe身份TERM本次Weston，owned seatd和socket清理，firmware_class.path按字节恢复到空字符串，fb0 blank=0/msmdrmfb。手机目前显示测试后的控制台；无图形测试客户端继续运行。N5C/NFS/WSL host依赖保留。没有要求用户再次Fastboot。

canonical phone archive `artifacts/N23-FEX-WSI-R1-20261005/n23-evidence.tar.gz` SHA256 `0b6c6f2ed4d181101249f03295f046492e6e6ef15e63145a3a36cad3cdd7d6ff`；66安全成员。`LIVE_VALIDATION.json`独立检查各RC、进程maps、native renderer/mode、1136 presented回执、固件恢复、failed units0、UFS非时间计数delta0、内核新fatal0。温控仍kernel90/95、critical110，隐藏flag0。

原始N20/N21/N22 frozen artifacts未改。N23所有UART命令/输出、失败、协议诊断、scope review和launcher均留在独立stage。尚未收到最终全屏观察，因此主文档只合并软件结果+visual pending，不合并实体全屏PASS。

## 下一步

先取得本次全尺寸观察答复；若用户错过窗口，使用同一冻结launcher重开有界会话，让用户确认全屏与持续旋转。不要将“不是全屏”忽略为成功。然后做同配置的新会话复验，并单独追踪旧Weston用户态崩溃，必要时精确源码/回溯诊断。跨boot复现、Gamescope下FEX WSI、native thunk性能路线、Steam/Proton仍待后续。

移植时分离board尺寸/固件、compositor runtime、guest ABI/ICD、FEX启动与证据断言。1080×2160为Polaris本板验收参数，不应写死为通用产品分辨率。当前RAM脚本不是持久Gaming Mode或可发布产品UI。