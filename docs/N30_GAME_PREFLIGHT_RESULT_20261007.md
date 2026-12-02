# N30 游戏前置验证：隔离与FEX双架构

日期：2026-10-07。CPU R3比较结束后继续同一RAM启动，未运行Steam、Proton、Wine或Touhou。本轮关闭三个有限前置检查，不扩大为游戏验收。

## 实际完成

| 检查 | 实际结果 | 边界 |
|---|---|---|
| UID1000用户/挂载命名空间 | 10秒timeout内完成，内部身份标记与外层RC0 | 内部UID0是映射身份，不是系统root |
| FEX x86_64动态libc | `FEX x86_64 dynamic libc smoke OK`，RC0 | 不证明Vulkan或Wine |
| FEX i386动态libc | `FEX i386 dynamic libc smoke OK`，RC0 | 不证明32位图形或PE32游戏 |
| SRT4自带ARM64 srt-bwrap | UID1000，临时隔离根只读，`/usr/bin/true`完成，RC0 | 独立helper用宿主libcap；不是完整pressure-vessel或SRT4平台运行 |

本次boot ID为`00000000-0000-4000-8000-000000000004`。既有FEX 2609.1最小包重验SHA256 `ba7a3a89365320c43bf9087a87cb4d68b0c30f7915edcb0b1f275bc738910d29`，35成员，无链接。只解压到`/run/n30-fex`，Ubuntu guest通过已有NFS子export只读挂载`/run/n30-guest`；不改export、原RO rootfs或内部存储。

SRT4来源是已固定的官方unsuffixed 4.0.20260805.254769。单独srt-bwrap是AArch64 ELF，依赖libcap/libc/loader，SHA256 `1bbb6f4ad68c4f9cb9b1322f97a5551bb3daf70bad2ddd73036bea26e2af55fe`。本轮通过现有HOME export传送已审最小FEX包和该helper；HOME新增文件仅在主机候选树，不写手机UFS。

guest只读清单确认i386 libvulkan.so.1、libvulkan_freedreno.so、libGL.so.1、msm_dri.so及/usr/lib64存在，/tmp不存在。存在不代表依赖完整或GPU执行通过。压力容器自身可创建/tmp，native TMPDIR可放专用/run目录，因此不因缺/tmp先修改guest。

## 保留的失败与未完成项

- 第一只读探针的广泛`find /run`返回1使后续检查提前停止；随后改成已知路径检查。原preflight.log保留，不分类为FEX设备故障。
- FEX启动器`FEX --version`将该参数当客体命令，返回248；随后运行已审双架构测试实际成功。不能将不支持的版本查询误判为启动失败。
- RAM解包时间戳晚于手机当前时钟，tar提示future timestamp；哈希和解包成功。未设置RTC或修改时间。
- 最初主机单行传递脚本失去变量值，mkdir空参数停止；改用已保存的字面脚本后执行成功，未改设备。
- 主机GCC/Vulkan头文件存在，但`gcc -m32`缺少Scrt1.o、crti.o及兼容libgcc；没有生成或运行32位图形探针。此为构建依赖HOLD，不是手机/GPU失败。
- 完整SRT4安全解包和ARM pressure-vessel→x86平台调度尚未验收。STEAM_COMPAT_EMULATOR/GRAPHICS_PROVIDER在入口中要求文件路径，不能手造变量绕过接口。

## 结束状态与下一步

final-state.log记录CPU上限保持1766400/2649600 kHz，NFailedUnits=0，没有FEX/pressure-vessel/srt-bwrap残留进程。最高热区42.8°C、电池36.5°C。没有启动长期负载，也没有改充电和停止线。手机保持Linux会话，COM16已关闭；保留NFS依赖和临时FEX/guest供下轮使用。

下一步先完成SRT4提取树核验和实际ARM容器启动器接口/依赖检查，再做有期限的无游戏容器探针。32位图形探针需补齐可追溯工具链或使用已验证guest库构建；完成这些前置后继续非root Steam gamepadui，再分别验收Steam Input与Touhou。低温CPU候选902.4MHz并非正式游戏模式。

证据目录：`artifacts/N30-GAME-PREFLIGHT-R1-20261007`；关键日志：preflight.log、namespace.log、stage-fex.log、guest-abi.log、graphics-inventory.log、bwrap-smoke.log、final-state.log。既有CPU对比报告与归档不改写。