# N34：Steam Runtime 4 / FEX 容器执行交接

日期：2026-11-01。执行与架构负责人：Root；3 个 Luna 分工完成 HOST 源码、图形依赖及公开客户端 staging 审查，手机串口由 Root 独占。

## 正式结果

**Reduced SRT4 → FEX → i386 程序：单 boot、短时 SCOPED PASS。**

这是完整 pressure-vessel 入口的真实执行结果，比此前仅执行 ARM64 bwrap/true 更进一步，但不是完整 Valve Steam compatibility tool、Steam UI、Steam Input 或 Proton 验收。

成功链路：

```text
已有 N5C / ARM64 systemd / RO NFS root
→ UID 1000
→ 官方 SteamLinuxRuntime_4/_v2-entry-point
→ ARM64 pressure-vessel / 容器准备 / graphics-provider 导入
→ 容器内 FEX
→ i386 identity ELF
→ Steam Runtime 4 glibc 与 OS 身份校验
→ 程序0 / 恢复0
```

原始输出：`POINTER_BITS=32`、`UID=1000`、`GLIBC_VERSION=2.41`、`OS_ID=steamrt`、`OS_BUILD_ID="4.0.20260805.254769"`、`N34_I386_INSIDE_STEAMRT4_PASS`。最终 child 与 ExecStopPost 均为0。日志同时确认 ld.so.cache 已生成，locale 没有缺失。

## 实验状态与边界

沿用 N33 的同一 RAM boot：`00000000-0000-4000-8000-00000000002c`，没有新刷写或独立启动复现。N34 初始电量53%、电池34.3°C、最高热区39.8°C，基线 failed units 为0。

默认仍为原内核温控/动态调频。每个 headless case 仅临时将 BIG 最大频率限到902400 kHz，保存原2649600并由独立 ExecStopPost 回读恢复；LITTLE1766400未改。23个热区先写 raw 再判断，启动门45°C/电池39°C，运行停止门50°C/电池40°C、电量25%、可用内存512MiB。这是采样停止门，不是硬件温度封顶。

| Case | 相对变化 | 实际结果 | SoC采样最高 | 电池采样最高 | 恢复 |
|---|---|---|---|---|---|
| R1 | reduced manifest 基准，180s | 运行库准备155.0s；最终FEX服务连接失败，期限到124 | 44.1°C | 34.5°C | 0 |
| R2 | 只增加 FEX_APP_DATA_LOCATION | 180s期限内未完成NFS运行库复制，124；对该修正效果无结论 | 43.4°C | 34.5°C | 0 |
| R3 | 保留R2配置，只将期限扩为360s、unit380s | 真正执行到容器内FEX，仍服务连接失败，255 | 44.1°C | 34.5°C | 0 |
| R4 | 在R3基础只增加容器内 FEX_SERVERSOCKETPATH | identity通过，程序0，unit success | 44.4°C | 34.8°C | 0 |

R2–R4仍使用 `var-r1` scratch。早期协调消息曾误称 `var-r2`，以已保存脚本与实际日志为准。R3/R4有约48–50秒清理旧临时副本的开销；R4 runtime setup198.6秒，不能把各轮总时间当作受控性能比较。

## 有证据支持的修正

成功 manifest 为 artifact 中的 `manifests/emulator_v0-data-and-socket-candidate.json`：

```json
"environment": {
  "FEX_PORTABLE": "1",
  "FEX_APP_DATA_LOCATION": "/run/n34/user/data/",
  "FEX_ROOTFS": "/run/n33-guest",
  "FEX_HOSTFEATURES": "disablesve"
},
"container_environment": {
  "FEX_ROOTFS": "/",
  "FEX_HOSTFEATURES": "disablesve",
  "FEX_SERVERSOCKETPATH": "/run/n34/user/1000.FEXServer.Socket"
}
```

数据目录是 UID1000 所有的共享 RAM HOME 子目录；末尾斜杠符合该版本直接拼接 `Server/` 的源码。Valve普通 environment 同时用于容器外/内，container_environment 仅覆盖同名项。R3/R4最终环境均已记录，而不是只看准备的JSON。

匹配 FEX 源码表明：服务先建立数据目录/锁，再建立 abstract 与 filesystem sockets。默认 portable 数据目录邻近 emulator 安装；filesystem socket 默认由 XDG_RUNTIME_DIR 等变量决定，绑定时不创建父目录。R1/R3实际尝试 `/run/user/1000/1000.FEXServer.Socket` 并失败；R4换成共享路径后，ldconfig/locales/identity全部成功，服务连接错误消失。

**准确结论：在保留独立数据目录的前提下，显式共享 socket 路径修复了本例容器内 FEX 启动阻塞。** 没有直接抓到 R1/R3 服务端首次失败的 errno，因此不宣称已经证明默认目录究竟缺失、只读，或是哪个上游组件的缺陷；数据目录修正是否单独必要也未做移除对照。不能把问题归因于GPU或NFS网络故障。

SRT4 stock `run` 强制 `PRESSURE_VESSEL_COPY_RUNTIME=1`。仅设置外层0不生效。运行库复制耗时与上述服务路径错误是两件事；绕过官方入口直接 no-copy PV 需要另立实验。

## 固定输入

- FEX ELF SHA256：`d3387879556981473d85fbe0fa0ab9050918854b59ef6c2bc148581ab5269f5c`，复用 N20 minimal 包；没有混入自行构建的 FEX 内部 ABI helper。
- i386 identity ELF SHA256：`7213dbc131ea940a6cd57ad9a3c0604d9702d958d4cb1367211dcc76d0958d89`；源代码、编译脚本、readelf 输出在 artifact 根目录。
- 公共 SRT4：`4.0.20260805.254769`，tools `v0.20260805.0`；平台 OS 元数据在 `files/lib/os-release`，不是 `files/etc/os-release`。
- Guest provider：原只读 Ubuntu24.04，声明 x86_64+i386。native required_architectures 为AArch64，四项 required_libraries覆盖FEX/FEXServer所需依赖。
- 新 SRT clone：WSL `host-candidates/n27-steam-runtime-host-r2-20261006/home/n34-srt-20261101/SteamLinuxRuntime_4`，未修改历史冻结SRT源文件；临时状态在相邻var-r1。

## 本轮其他实际完成的准备

1. 图形 delivery 已实体化为新的 `host-candidates/n34-graphics-delivery-20261101`，397597519字节、5686项 regular-file manifest、273个内部相对链接；接受的依赖顺序 native Mesa → Gamescope runtime → Weston → N5C。113个唯一AArch64 ELF离线闭包无缺失依赖/符号版本。
2. 新公开 Steam HOME `host-candidates/n34-steam-home-20261101/home/steam-client` 从公开 updater/bootstrap 内容重建；未复制账号、userdata、htmlcache或私人配置。公开文件size/CRC与runtime包校验通过，已知9条断开的可选视频库链接未采用。
3. Steam runtime setup.sh 已在 HOST 的只读guest lower+tmpfs overlay、独立mount/net/PID namespace、UID1000下执行，RC0/cleanup0，网络无路由。没有运行 Steam 或 runtime run.sh。17条pin链接针对未来 `/run/n34/steam-home`，guest ldconfig缓存及checksum marker执行前后未变；marker此前由已验证归档在staging阶段建立。
4. HOST 临时图形RO export fsid735、公开HOME RW export fsid736已准备；没有在手机上挂载这两项，没有部署图形或Steam UI。父export未改。下一轮先核对现存mount/export，再使用，不能重复叠加挂载。

图形 compositor-only smoke 仍为未执行 proposal，**不可直接当部署入口**：Root审查发现总12秒期限包住准备+10秒窗口、kill-0可能等待未回收子进程；并且当前空 firmware path 的sysfs读回实际为换行1字节，不能用文件size判断非空。使用前另做最小修订与审查。可移植接口分层详见artifact `ARCHITECTURE.md`。

## 证据与最终状态

完整工作目录：N34 artifacts（本地归档）。四个device tar均使用UID1000导出、电脑校验并安全检查成员路径/类型后解开；每包9个常规文件/目录成员，无路径穿越或symlink。

| 原始包 | SHA256 |
|---|---|
| srt-r1-evidence.tar | fee55628049ef6e39e83e49548376bae52d6b8d6b5eb3e2efc2be950174c63aa |
| srt-r2-evidence.tar | 75858d78943a1d9b44f7053a6b75adc0750b204a32c176cadf0bed97a257b6ba |
| srt-r3-evidence.tar | 25207017fc92cf92b6e9da628fa15a7d00f0ce0c61df8988218af00f833be387 |
| srt-r4-evidence.tar | 7555ea86a261c9a688385e34af6b49b861c6d93a350bb03603abcbe25c73ac65 |

R1–R3失败unit先完整记录，再仅reset这三个本轮unit；最终NFailedUnits=0，无FEX/PV残留进程。两簇schedutil、1766400/2649600上限恢复；renderD128仍600 root:root，firmware path仍空值（sysfs读回0a）。最终SOC57%、电池34.5°C、最高热区40.8°C；同一Linux会话、RO NFS根。没有刷写手机、改默认温控、启动Steam账号或下载游戏。

R4证据首次WSL复制调用返回 `Wsl/Service/WSAETIMEDOUT`，没有因此重启WSL；最小存活检查成功后同一文件复制重试成功，SHA一致。这是HOST调用异常记录，不归入设备或FEX根因，也不代表历史Codex远程压缩故障已修复。

## 下一步

先把接受的 manifest/路径作为显式配置保留，独立启动复现仍待做。随后修订图形 smoke 生命周期并验证新delivery，再接入公开、非root Steam `-gamepadui`；限制公开更新网络、保持温度/内存门，看到真实界面后验输入与正常退出恢复。完整 Valve main/server helper协议未实现，本 reduced manifest不能冒充完整Steam集成。Steam Input、扬声器、完整图形suspend/resume、Proton/Touhou、Gaming Mode整合与持久安装均未因本轮通过而升级。
