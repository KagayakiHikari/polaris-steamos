# N35：图形入口收尾与 Steam UI 首轮实测

日期：2026-11-01（Asia/Shanghai）。本轮继续执行 Root 接手开发；所有手机实验均为 RAM 会话，无 flash/erase/EDL 或内部存储写入。

## 实际完成与未完成

**完成：新图形 delivery 的 direct DRM Gamescope 短时运行、受控退出与可见 fbcon 恢复。** R5 检查入口完整成功，用户确认看到绿色 `N35 DIRECT DRM IDLE SMOKE RESTORED` 与控制台恢复文字。

**未完成：Steam `-gamepadui` 实际上屏。** 已执行两次非 root Steam 启动，不再只是离线准备；两次 launcher/client/Gamescope 退出码都为0，但内部日志证明没有进入可验收的大屏界面。退出码不能替代界面、输入或游戏验收。

沿用 boot `00000000-0000-4000-8000-00000000002c`，不是跨 boot 复现。N34 的 reduced SRT4/FEX 容器执行 PASS 保持原范围；没有新增完整 Valve emulator tool、Steam Input、Proton 或 Touhou 验收。

## 恢复与前置条件修正

中断后首次串口命令只输出 builtin 标记，随后阻塞于读取。HOST 观察到 WSL uptime 0min，动态挂载/导出只剩静态 fsid0。没有重复发送手机命令或重启手机；建立隐藏 WSL keepalive、确认 NFSD/TCP 转发后，原命令自行完成。手机仍是同一 boot，电量读数65%、电池34.0°C、最高热区40.1°C。

恢复了已审来源的 guest RO fsid732、候选目录 RW fsid734、图形 RO fsid737。图形最初规划路径穿过 mode0700 的 `opt/home`，root_squash 下挂载返回32；改为相同图形源在 NFS pseudo-root 下的新 RO alias `/n35-graphics` 后挂载并校验成功，没有放宽私人 HOME 权限。

图形入口逐次保留第一处失败：

| Case | 结果与后续处理 |
|---|---|
| idle R1 | debugfs 未挂载，未进入 Gamescope；补挂载虚拟诊断文件系统，后续 unit 输出改为 RAM 文件，避免最小系统无 journal 消费者导致错误不可见。 |
| idle R2 | 固件路径回读误判。实际内容相同，普通 cmp=0，cmp -s=1；sysfs stat-size4096、保存文件18字节。按所有权恢复路径后，把判断改为实际读取值比较。 |
| idle R3 | Gamescope 启动后 Xwayland 拒绝 UID1000/mode0755 的 `/tmp/.X11-unix`，退出134；目录当时为空且无 Xwayland，保存元数据后临时改为标准 root:root/1777。 |
| idle R4 | Gamescope 运行10秒、退出0、恢复0；post-check 被 `drm:` 后 ANSI 控制符误导，unit 仍记录失败，不重写原结果。 |
| idle R5 | 仅修正日志 payload 匹配，运行10秒、Gamescope0、完整检查0、恢复0；实体绿色文字由用户确认。 |

R5 日志确认 Turnip Adreno630、DSI-1、物理1080×2160@60；`--nested-refresh 30` 只表示子客户端虚拟刷新率，不是面板30Hz。保留关闭 explicit-sync 宣告的既有兼容配置。

XKB 部分 keysym 警告不致命；PipeWire 缺 client.conf 导致 screen capture 初始化失败仍保留，不把本例解释为音频或屏幕采集通过。

## Steam 两次实际启动

从 N34 已校验公开 HOME 克隆新的 HOST `host-candidates/n35-steam-home-20261101`，保留旧源，导出 fsid738 `/n35-steam-home`，手机挂载到 `/run/n34/steam-home`，使原 pin 链接路径保持有效。没有复制账号、userdata、cookie 或私人配置。

采用既有 N28 direct FEX payload 形状：UID1000、补充组987、taskset0-3，执行 `FEX /usr/bin/env bash ./steam.sh -gamepadui`。这轮没有把整个 Steam 再套入外层 SRT4，以免图形先空转等待约200秒运行库复制；Steam 自己的后续 runtime 调度仍待验收。客户端使用干净环境及 guest ICD，未继承 ARM64 Mesa 的 LD_LIBRARY_PATH/ICD。临时图形与数据目录、服务 cgroup、超时和停止门均独立。

为公开 HTTPS 更新临时将系统 wall clock 校正到主机 UTC；没有调用 hwclock 写RTC。CONNECT proxy 仅允许 `client-update.steamstatic.com`、`client-update.akamai.steamstatic.com` 的443，记录主机名，不记录请求URL/账号内容。

| Case | 变化/结果 | SoC采样最高 | 电池采样最高 |
|---|---|---|---|
| Steam R1 | proxy环境为 https://example.invalid/redacted PASS | 48.8°C | 34.3°C |
| Steam R2 | 仅把4个proxy变量改为旧N28的 host:port 形式；仍同样失败，client/Gamescope/恢复均0 | 49.1°C | 34.5°C |

实际日志顺序：

1. `Running Steam on ubuntu 24.04 64-bit`。
2. `Steam runtime environment up-to-date!`。
3. 安装校验报告9条 `steamrt32/video`、`steamrt64/video` 链接无效，随后要求更新。
4. 下载公开 manifest 返回 `http error 0`，没有完成更新。
5. 后续出现 `Authorization required`、`Unable to open X11 display, exiting`。

这9条正是 N34 public staging 未采用的链接，不能继续把“可省略”当成成立结论。原归档 payload/CRC、目标是否在后续解包后可解析及 installed marker 的审查尚未完成；没有执行链接修复或关闭 Steam 文件校验。

直接从手机向同一代理发送有界 CONNECT，实际得到 HTTP200，证明基本转发路径可工作；proxy目的日志仅记录该诊断请求，未证明 Steam 自身使用了代理。R2改变地址格式仍无效，不能把错误归因于格式。当前代理对异常缺少足够分类日志，因此“未记录有效CONNECT”不等于“绝对没有任何TCP尝试”。

X11 是另一条已观察到的故障。干净环境未传 XAUTHORITY，但尚未采集实际 Xwayland argv、会话环境路径及认证机制，不能宣布复制某个猜测路径即可解决。下一轮仅检查路径/权限和认证机制，不记录 cookie 内容，不使用无差别 `xhost +`。

## 温控、恢复与保留状态

默认仍为原内核温控与 schedutil，未提高实验门槛。实验临时 L825600/B902400，启动门45°C/电池39°C，运行50°C/电池40°C、电量25%，23区 raw-first 采样。两次 Steam 都未触发 guard；采样停止门不等于硬件硬封顶，也没有形成新的长期性能模式。

收尾发现：把 sysfs 读回的换行原样写回参数会累积换行。各 case 恢复码0只验证了路径值为空；最终已在值仍为空的所有权条件下用 NUL 写入，重新读回单字节0a，与初始空值一致。**下一轮必须把恢复实现改为写入规范化参数值，不能直接复用旧 case 的 cat-to-sysfs 方式。** 原执行脚本保留不回写。

最后检查：failed units先记录后仅reset本轮4个失败smoke unit，最终0；无FEX/Gamescope/Xwayland/seatd残留；CPU1766400/2649600及schedutil恢复，renderD128为600 root:root，固件参数为空且读回0a，fb0 blank=0。确认空目录且无Xwayland后，`/tmp/.X11-unix` 恢复原755/1000:1000。最终电量读数99%、电池32.5°C、最高热区39.8°C；这不是电量校准或旁路供电验收。

公开更新 proxy 已退出，精确移除本轮18892转发和防火墙规则，原2049转发保留。WSL/NFS keepalive及所需临时导出保留供当前Linux根文件系统使用。没有后台手机负载、自动启动图形unit或账号登录操作。

## 证据与继续位置

目录：N35 artifacts（本地归档）。原始包已核对手机/电脑SHA256、安全检查成员后解开：

| 包 | 成员数 | SHA256 |
|---|---:|---|
| graphics-evidence.tar | 88 | 8ca6fc7880e6aba0bfe890c99733a2fd113e7b57ce15f3b160544dc17672829b |
| steam-r1-evidence.tar | 25 | 59c39166e2bb1ded8f7732d74165055bfb4a953498939818cc136b476f8d6395 |
| steam-r2-evidence.tar | 25 | a7e96113f6c1461ac676d791f4d86ffd056d65451521d59a5032ae1ba6b25764 |

只导出本轮状态、遥测和指定 startup 日志，Steam case排除home/xdg；没有采集键盘输入、密码或账号目录。图形tar明确忽略两个遗留socket，未把它们当普通文件导出。

本轮将可继续变化的主线索引/路线及本报告复制到artifact内的docs-snapshot后再封存，后续编辑主线索引不应覆盖该快照。旧N34 artifact保持原样；其旧seal中曾直接列入可变索引文档，这些主线路径本轮已正常更新，不应因此重写旧seal。

继续顺序：规范化固件参数恢复 → 完成9条原始链接/installed marker离线审查 → 有分类日志的Steam更新链路诊断 → 实测Xwayland认证与UID1000访问 → 再次非root大屏启动与实体确认。保留R1/R2失败，不绕过安装校验，不把更新窗口、进程退出0或图形smoke当成Steam大屏通过。
