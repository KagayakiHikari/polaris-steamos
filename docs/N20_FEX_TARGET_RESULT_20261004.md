# N20：Polaris FEX 双架构实际执行

本轮运行于 boot `00000000-0000-4000-8000-00000000000c`，N15 FG-only RAM image，Arch ARM64 RO NFS root、systemd PID1、4KiB page。这是 **单 boot CPU 转译 / dynamic loader / guest child exec scoped PASS**，不是 Steam、Proton、Vulkan forwarding 或游戏 PASS。

## 已执行结果

| 测试 | 实际结果 |
|---|---|
| x86_64 static syscall write | 预期 marker，RC=0 |
| i386 static syscall write | 预期 marker，RC=0 |
| x86_64 guest glibc dynamic write | 预期 marker，RC=0 |
| i386 guest glibc dynamic write | 预期 marker，RC=0 |
| FEXBash → `/bin/true` → `/usr/bin/printf` | 预期 marker，RC=0；无 FEX binfmt 注册 |

执行入口为 ARM64 FEX 2609.1-1~n（armv8.0），官方 PPA InRelease→Packages→deb 签名链见 `artifacts/N20-POWER-COMPAT-R1-20261004/fex/package-signature-verification.txt`。所有命令显式 `FEX` / `FEXBash`，`FEX_HOSTFEATURES=disablesve`，每项15秒 timeout、2秒 kill grace；没有修改 binfmt 或冻结 rootfs。

HOME、XDG configuration/data/runtime 都在 `/run/n20-fex`，runtime 也仅解包到该 RAM 目录。static 测试使用 empty-rootfs fixture；dynamic/child 测试使用 `/run/n20-guest` 的只读 Ubuntu 24.04 双架构 guest tree。不要将 empty-rootfs 当成完整 rootfs，也不要将 host ARM64 库混入 guest libc。

## 冻结与追溯

Root 冻结传输包 `fex/root-frozen-transfer-r1.tar.gz` SHA256 `ba7a3a89365320c43bf9087a87cb4d68b0c30f7915edcb0b1f275bc738910d29`，3481726字节、35个普通文件/目录，无链接/路径逃逸；手机解包前哈希一致。子代理在 root 审查后又重建了原同名包，旧哈希 gate 阻止了传输；要求停止覆盖后，root 使用独立冻结副本，重新审查后才传输。未来候选必须新文件名，不能改正在执行的包。

guest SquashFS SHA256 `2854b06d3ff1b8f6e526135bfb6dd5b7b30ab3ab73e79ae933a3d9fed959a178`。官方 feed XXH3 匹配是完整性检查，不是密码学签名。解包树约1.9GiB，来源与模式见 `fex/rootfs/ROOTFS_STAGE_REVIEW.md`，unprivileged extraction UID/GID1000；本轮只读、非 setuid 测试接受此限制，不作为发行 rootfs 制造流程。

主机树 `/home/project-user/mix2s-steamos-build/host-candidates/n20-fex-r1/rootfs/extracted/Ubuntu_24_04_2026-08-11` 被只读 bind 到冻结 Arch root 原有空 `/mnt`；不改目录内容。使用 **临时 explicit child export fsid=732**，父 fsid=0 export 未改、无 crossmnt、无 `/etc/exports.d` 持久修改。before/after 与脚本在 `fex/rootfs/export.*-r1`、`export-child-r1.sh`。手机 `192.168.7.1:/mnt → /run/n20-guest`，vers4.1/tcp/2049/addr=192.168.7.1/ro。清理顺序：手机卸载 guest mount/停止 FEX，再主机 unexport 两个 child client，最后卸载 bind；不能先断正在使用的 NFS。

## 实验后健康与限制

`fex-post-health-r2.log`：systemd PID1、failed units 空、N5B block-check 六个UFS设备读/写/丢弃计数增量0、电池遥测可读，suspend success1/fail0。FEX 后检查首次直接执行无 executable bit 的 block-check 被拒；改为 `/bin/bash` 执行原脚本成功，未改脚本权限或内容。

NFS switch_root 的30秒 prompt gate超时后没有盲目重复 handoff。只读诊断期间随后观察到 Arch prompt，arch_probe 确认 PID1 bash/root RO/run tmpfs，再完整 stage/setup/systemd handoff通过。记录为本次延迟转场，未定位其耗时根因。rescue BusyBox 不存在于 Arch，首次 receiver 在运行 FEX 前失败；改为已验证 systemd-socket-activate/dd 接收，哈希验收后解包。RTC日期1970导致 tar future timestamp警告；systemd后来将软件时间提升到 built-in epoch，并未改RTC。

接续门槛：guest Vulkan→host Turnip thunk、实际图形输出、Steam launcher及32bit client、Steam Runtime/pressure-vessel、所选x86 Proton和Windows workload，均尚未验证。不得由本报告宣布最终游戏系统完成。
