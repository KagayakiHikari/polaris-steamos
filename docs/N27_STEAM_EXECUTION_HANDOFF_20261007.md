# N27 Steam Runtime 与阶段8–12执行交接

执行时间：2026-10-06 至 2026-10-07（Asia/Shanghai）。本轮仍RAM-only，boot ID `00000000-0000-4000-8000-000000000026`，未刷写、分区或持久安装。用户允许最多3个GPT-6 Luna；主代理负责架构、审查及全部设备实验，Luna协助主机候选和证据审查。

## 完成的实际工作

1. 补齐N26 CPU续测证据：4个big簇短测点完成，1766400 kHz热停止；不启用未经长时验收的性能模式。
2. 恢复WSL保活/N5C RO NFS/systemd；GPU/FEX/Gamescope已有冻结runtime重新部署，哈希和内存前置通过。
3. 创建独立R1 HOME并安全预解包Runtime；真机非root启动到runtime setup，在50.1°C停止。详见R1结果报告。
4. 定位setup源码中的pins准备/库扫描。创建独立R2 HOME，在与手机相同的Ubuntu guest rootfs、相同设备路径、UID1000、断网namespace中真实执行setup；guest只读lower、写入临时overlay与候选HOME，no-new-privs，180秒时限。真实生成done/pins而非伪造标记。
5. R2主机验证setup=0、cleanup=0，17个pin目标与8个系统库记录有效，guest ldconfig/cache前后不变，4232项原Runtime文件SHA通过。源R1、冻结guest及N5C rootfs未被setup改写。
6. R2真机对照接受预处理结果：`Steam runtime environment up-to-date!`。TLS门禁独立保存curl RC=0及HTTP200；修正R1管道掩盖错误码问题。
7. 只读审查用户指定Touhou Fantasia目录：258文件、398206167字节；主exe和UnityPlayer为x86 PE32，主要exe SHA为 `c203745bcf95cc737d5298ca11bd1407b4fb8af0c11a4a9394e0abea4694d5ad`。游戏未运行/复制，Proton版本及目录尚未提供。
8. 补充Gaming Mode会话、受限设置、入口隐藏/显示、移植分层及安装/更新/恢复设计；尚未实现实际Overlay或执行安装。

## R2真机结果与未解决问题

R2实际日志：

```
Running Steam on ubuntu 24.04 64-bit
STEAM_RUNTIME is enabled automatically
Steam runtime environment up-to-date!
```

因此“首次pins重建”已被主机准备和手机接受证据关闭，但Stage8尚未通过。随后thermal_zone5=50100mC触发同一安全停线，最后完整电池采样368deciC。没有Steam/gamepadui上屏证据，不能将主机准备或fastpath视为客户端成功，也未定位后续热量唯一来源。

临时825600/902400 kHz上限恢复1766400/2649600，CPU restore_rc=0，renderD128恢复0600 root:root。保护停止的Gamescope再次出现session listener断言，RC134；outer=1。这是强制退出失败证据，不覆盖已验收正常退出路径。

R2日志显示fbcon blank=0且重新打印唯一标记；用户确认绿色“N27 R2 AUTO DISPLAY RESTORED”可见。后续ps无FEX/Steam/Gamescope/seatd残留。失败状态已保存后reset-failed，NFailedUnits=0。

## 阶段8–12状态

|阶段|本轮实际推进|完成状态|
|---|---|---|
|8 Steam Client|预解包、真实pins、非root两次启动、fastpath、保护及恢复验证|HOLD：无gamepadui|
|9 Steam Input|复核既有evdev/SDL范围及验收矩阵|NOT VERIFIED：未在Steam中测试|
|10 Proton/Touhou Fantasia|用户游戏内容与x86架构/哈希审查|NOT VERIFIED：Proton未选，游戏未执行，speaker尚无出声验收|
|11 Gaming Mode|会话状态/受限设置/隐藏显示接口设计|DESIGN：没有Overlay UI或焦点切换测试|
|12 持久化/移植|通用服务与板级配置分层、安装升级回滚恢复合同|DESIGN ONLY：任何持久写入仍须具体审查与用户确认|

充电继续原硬件方案，旁路接口reserved、自动策略不启用。温控设置可见性不能关闭保护；N26短测结果不得作为“最佳长时模式”。

## 采集与候选审查问题（与设备故障区分）

- R1 TLS检查通过head管道丢失curl失败码，后续独立RC0/HTTP200证明当次可用，R2已改为fail-closed检查。
- host setup草稿发现checksum sibling路径、trap局部变量生命周期、失败卸载后递归删除及错误码风险；执行前已修正，只允许卸载后rmdir，无递归跨挂载删除。
- host execution-r1因未提供/dev/fd失败，setup=1、cleanup=1保留；加入私有PID/proc及dev/fd后execution-r2=0，后者才是有效主机准备结果。未通过前一次失败伪造done。
- R2 NFS挂载后root cmp受root_squash/HOME0700拒绝；改用目标UID1000读取，权限不放宽。
- 首次R2脚本传输缺少目标目录且调用参数不匹配，STAGE_FAILED保留；创建/run候选目录、使用正确Name和独立helper后，全部手机SHA及syntax验证通过。
- Codex远程compaction故障仍属于工具链记录，本轮对话能运行不能证明其已永久修复。

## 可追溯证据

R1设备包143360字节：
`artifacts/N27-STEAM-BOOTSTRAP-R1-20261006/evidence.tar`
SHA256 `daeebae639cc7b3dc0de90d0d87d938daadc103f67d72258e34d3fa25d785e3e`，37成员安全解包核验。

R2设备包153600字节：
`artifacts/N27-STEAM-BOOTSTRAP-R2-20261006/evidence.tar`
SHA256 `d5e64896cff2b1576252ce12e22ca32abefddf3eeecf4c436c1db2eca5cb1b8d`，38成员安全解包及boot ID核验。

R2主机准备：`artifacts/N27-STEAM-RUNTIME-HOST-R2-20261006/HOST_RESULT.md` 与 `HOST_REVIEW_SHA256SUMS`。
游戏内容：`artifacts/N27-TOUHOU-CONTENT-REVIEW-R1-20261006/CONTENT_REVIEW.md`。
架构：`docs/N27_GAMING_MODE_AND_PORTABILITY_PLAN_20261006.md`、`docs/PORTING_ARCHITECTURE.md`。

## 留机状态与下一单变量

手机留在相同Arch RO NFS systemd会话和恢复控制台。guest仍RO子export fsid732；HOME现为独立R2 RW export fsid734（R1 fsid733已卸载/替换），原父fsid0不改；/run为临时runtime。WSL keepalive及2049保留。临时18892代理、对应Windows转发与防火墙规则已按所有权清理，两轮测试日志均在主机。

下一步先设计只读/低开销的后续启动阶段定位（记录程序阶段、有限aggregate资源计数），区分Gamescope常驻、FEX/guest子进程与Steam后续准备热量。可将调度亲和性/受控更低负载作为单独变量审查，但不提高温度上限、不停用热保护、不并改kernel/GPU/FEX。当前不再继续热启动重试。Steam UI门槛通过后才正式做Steam Input；Proton需固定来源/版本与i386图形/依赖闭包审查。