# 项目暂停交接文档

暂停时间：2026-09-26 03:15，Asia/Shanghai。  
项目：Xiaomi Mi MIX 2S / polaris SteamOS ARM64 port。  
工作目录：`C:\polaris-project`。  
暂停原因：用户明确要求“暂停并写一个文档”。

**当前状态：N5B 已成功完成，后续工作已暂停。收到恢复指令前，不再向设备发送命令，不执行新阶段。**

暂停后仅保存主机文档、证据索引和哈希，不访问手机、不清理运行时配置、不停止 WSL/NFS 服务。没有设置后台自动续跑或定时任务。

## 一、最重要的进展

手机已经从 Arch bash PID1 成功交接到 **systemd PID1**。

```text
Xiaomi ABL / 既有 Fastboot RAM boot
  → mainline Linux + initramfs
  → RNDIS + ACM
  → NFSv4.1 RO Arch root
  → PID1 switch_root 到 Arch bash（N4B 已完成）
  → 有界启动前审计（N5A 已完成）
  → exec systemd（N5B 本轮完成）
  → cgroup2 + 最小 target
  → systemd 管理的 ttyGS0 交互 bash
```

这是最小 systemd bring-up 成功。完整桌面、GPU 加速、Steam、SteamOS 均未完成。

## 二、暂停前最后一次真机状态

最后一次设备检查发生在 **2026-09-26 03:12:26 Asia/Shanghai 左右**，暂停后没有再次查询设备。以下是该时刻的实测状态，不代表对暂停期间持续在线的保证。

| 项目 | 最后实测结果 |
| --- | --- |
| PID1 exe | `/usr/lib/systemd/systemd` |
| systemd 版本 | `261 (261.2-1-arch)` |
| `n5b-minimal.target` | loaded / active / active |
| `n5b-tty.service` | loaded / active / running |
| 交互 shell | bash，PID4343，PPID1，控制终端ttyGS0；PID仅本次运行有效 |
| 主机串口 | COM16，115200，8N1；控制器已关闭 |
| 串口重开测试 | PASS |
| 根 `/` | `192.168.7.1:/`，NFSv4.1，TCP，RO |
| `/run` | tmpfs RW |
| cgroup | `/sys/fs/cgroup` 为cgroup2 |
| controllers | cpuset cpu io memory hugetlb pids |
| 手机usb0 | UP，192.168.7.2/24 |
| Windows RNDIS | 192.168.7.1/24 |
| portproxy记录 | 192.168.7.1:2049 → 192.0.2.1:2049；恢复时需重新确认WSL地址 |
| 失败unit数 | 0 |
| machine-id | 手机上为tmpfs只读挂载，33字节；服务端原文件仍0字节，内容未输出 |
| 块设备统计 | 相对本轮基线，sda–sdf相关非时间计数增量均0 |

WSL发行版：`Ubuntu-24.04`。

服务端Arch rootfs：

```text
/home/project-user/mix2s-steamos-build/rootfs/archlinuxarm-aarch64
```

用户已授权使用 WSL root；可用：

```text
wsl -d Ubuntu-24.04 -u root
```

做后续授权范围内的工作。

服务端root权限与手机NFS客户端root权限不同，现有root_squash仍有效。

## 三、本轮到底修改了什么

手机上的改动均为 RAM 运行状态：

1. `/run/n5b`：6个文件、传输中间文件和块计数快照。
2. `/run/systemd/system-generators`：16个同名 `/dev/null` masks。
3. `/run/systemd/system-environment-generators`：`10-arch` mask。
4. `/run/systemd/system`：50个unit masks、最小target、tty service和default.target链接。
5. 手工挂载 `/tmp` 32MiB、`/var/tmp` 16MiB、`/var/log` 16MiB tmpfs。
6. 只执行一次PID1 `exec systemd`；systemd自动建立cgroup2、临时machine-id等运行状态。

没有修改冻结boot image、NFS export、Windows网络/驱动/firewall/portproxy、持久rootfs或手机分区；没有安装软件包。

RAM配置在手机重启后消失。

当前尚未实现自动启动进入这个systemd target。

## 四、保留现场

若希望继续使用现有运行状态，应保持手机与电脑USB连接，并保持电脑、WSL、NFS和RNDIS/portproxy链路可用。

根文件系统依赖该链路，断开或宿主休眠会影响它。

本次暂停没有自动关机、重启、卸载tmpfs、回滚masks或停止NFS。

无需为了暂停清理这些RAM文件。

禁止盲目重跑旧的bash-PID1 handoff：

**PID1现在已经是systemd。**

也不要启动 vendor graphical.target / multi-user.target，或解除网络、udev、存储相关隔离。

## 五、恢复工作时从哪里开始

以下仅为恢复后计划，暂停期间不执行。

1. 先重新查看本文件和N5B执行报告，确认用户已要求恢复。
2. 主机侧只读检查COM/RNDIS/WSL/NFS路径。不要假定WSL地址、串口编号或shell PID未变化。
3. 若COM16仍在，用新的随机完成标记发**唯一有界健康探针**。收到响应再核验PID1 exe、target/service、NFS RO、usb0与cgroup2。
4. 任意超时或标记缺失立即停，不发Ctrl+C、不循环重连、不排队下一条命令。保留NFS支撑。
5. 若仍是当前systemd运行状态，继续 **N5C：可重复部署与稳定性验证**；不要再次exec systemd。
6. 若设备已经重启或状态不明，先确定实际状态与恢复路径，再按既有artifact review、单变量、RAM boot规则重建基线。

如交接后控制链路失效，既有恢复边界是操作者人工重启进入Fastboot，再使用已核验N4B冻结镜像。没有授权暂停期间自动恢复、flash、EDL或分区操作。

## 六、后续阶段建议顺序

| 阶段 | 目标 | 当前状态 |
| --- | --- | --- |
| N5C | 冻结成功配置为可重复部署包；较长驻留；第二次独立systemd启动复现 | 未执行 |
| 启动集成 | 把已复现配置并入initramfs自动流程 | 未执行 |
| 显示/GPU盘点 | 只读检查DRM/panel/固件/驱动，找第一处缺项 | 未执行 |
| 图形与输入 | 每次只引入一个驱动/服务变量 | 未执行 |
| 电源/温控与游戏环境 | 在前述基线稳定后推进 | 未执行 |

不要把全部阶段合并成一次大改动。遵循根AGENTS.md：少读、少猜、最小修改、有证据再下结论。

## 七、关键证据与文件入口

- [当前基线](CURRENT_BASELINE.md)
- [N5B详细执行报告](M1.7C_NETWORK_N5B_EXECUTION_REPORT.md)
- [N5B执行和恢复计划](M1.7C_NETWORK_N5B_EXECUTION_PLAN.md)
- [N5A详细报告](M1.7C_NETWORK_N5A_CONTINUATION_REPORT.md)

工作区相对路径：

```text
artifacts/M1.7C-NETWORK-N5B/payload/
artifacts/M1.7C-NETWORK-N5B/payload-SHA256SUMS
artifacts/M1.7C-NETWORK-N5B/handoff-20260926-031127/capture.jsonl
artifacts/M1.7C-NETWORK-N5B/run-20260926-031226/capture.jsonl
artifacts/M1.7C-NETWORK-N5B/execution-summary.json
artifacts/M1.7C-NETWORK-N5B/evidence-SHA256SUMS
tools/n5b_handoff.ps1
tools/n5b_stability.ps1
tools/n5b_build_runtime.py
```

控制器是阶段专用工具，不是无条件可重复运行的入口。恢复时先核验设备状态和当前计划。

## 八、结论与证据限度

N5B首次功能验证成功：

- 唯一一次exec约1.096秒获得新shell。
- 约一分钟后串口重开和状态复查通过。
- 本轮共64条串口命令、10次会话。
- 2次有记录的前置fail-stop。
- 0次串口响应超时。

读写增量0来自六盘sysfs块统计，不保证不存在所有底层控制请求。

尚未完成：长时间驻留、第二次冷启动复现、完整正常系统启动。

**现在暂停在已成功的最小systemd基线，不存在等待自动继续的设备命令。**
