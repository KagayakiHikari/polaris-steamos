# N27 Steam 非root启动 R1 真机结果（2026-10-06）

本轮开始阶段8–12，但只进行了阶段8的一次受控真机启动；未进行Steam登录、条款确认、游戏下载或账户输入采集。仍RAM-only，不写手机内部存储。

## 结果与第一停止节点

新的独立Steam HOME从已保存R6复制，主机端安全预解包已校验的Valve Runtime，未在主机执行setup.sh。手机成功挂载RO guest、RW HOME，UID1000可以访问，checksum标记字节一致，N5C failed units=0。手机时间只在系统内校正，不写RTC。

非root启动经过direct DRM Gamescope/Xwayland，Steam日志实际到达：

```
Running Steam on ubuntu 24.04 64-bit
STEAM_RUNTIME is enabled automatically
Updating Steam runtime environment...
```

没有Steam UI或gamepadui成功证据。临时CPU上限825600/902400 kHz下，thermal_zone6采样50100mC触发保护；最后完整电池采样365deciC。保护停止，不提高50°C/40°C门槛。setup尚未完成，不能判断为Steam二进制本身失败，也不能断言setup是全部热量的唯一来源。

温度保护退出不是正常退出：Gamescope `wlr_session_destroy` session listener断言，Gamescope=134、outer=1。日志显示seat事件等待失败、reaper杀子进程；不能把这条路径写成teardown PASS。正常退出的历史scoped PASS保留，强制停止技术债新增本轮证据。

## 恢复与证据

CPU上限恢复1766400/2649600 kHz，restore_rc=0；renderD128恢复0600 root:root。测试进程在后续完整ps筛选中没有残留。fbcon blank由4恢复0，内核state显示fbcon占用；用户确认绿色“N27 AUTO DISPLAY RESTORED”可见。无core文件生成（ulimit -c 0）。

完整/run测试目录与dmesg已通过UID1000的RW子挂载导出，随后拷到电脑并安全解包、核对boot ID。

- `artifacts/N27-STEAM-BOOTSTRAP-R1-20261006/evidence.tar`
- 143360字节，SHA256 `daeebae639cc7b3dc0de90d0d87d938daadc103f67d72258e34d3fa25d785e3e`
- 37个tar成员，`evidence-verification.json`为VERIFIED。
- boot ID `00000000-0000-4000-8000-000000000026`。
- 镜像仍N20 FG/coolingmaps候选，hash `127e2413cef6a4a14eea07b306ce579e62116f2a4f2eabf90745917c42d34379`。

## 主机与网络边界

WSL保活恢复后原先阻塞的NFS root mount完成；未改变mount参数再次试错。当前子export分别guest RO fsid732、独立HOME RW fsid733，父RO fsid0未改。

临时HTTPS CONNECT代理仅允许Valve三个域的443，Windows入站只接受手机192.168.7.2。本次首次curl有TLS unexpected EOF；启动检查使用管道head，导致curl失败被尾端掩盖，是采集/门禁缺陷，不等于TLS通过。后续独立curl保存真实RC=0、HTTP200，主机直连与代理HEAD也返回200；单次通过不证明长期网络稳定。下轮门禁必须保留curl返回码后再打印日志，禁止用末端head退出码替代TLS结果。

## 阶段8–12当前边界

8：运行包预解包完成，非root Steam进入runtime setup，gamepadui未验收。
9：已有手柄/SDL scoped证据；Steam Input未运行。
10：指定Touhou Fantasia，已知候选树无游戏文件/Proton。扬声器未验收，不能宣布完整游戏音频通过。
11：会话、设置权限、入口隐藏/显示架构已写入N27计划；没有实际Quick Settings/Overlay运行证据。
12：已写通用层/board适配、安装更新恢复设计；未执行持久安装，仍需具体方案审核后用户确认。

下一单变量工作为审查runtime setup/pinning热路径是否可在匹配guest环境以主机原生x86准备。保留R1树与证据，生成独立候选；不伪造setup完成标记，不反复在高温状态启动UI。