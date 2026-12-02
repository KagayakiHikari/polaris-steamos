# N31 恢复执行与补电暂停报告

日期：2026-10-16。用户要求继续，确认手机为Fastboot；随后因新启动电量遥测4%，用户要求暂停测试并补电。本轮当前状态为测试暂停，未安排自动继续。

## 实际完成

1. 冻结镜像一次RAM boot，SHA256 `127e2413cef6a4a14eea07b306ce579e62116f2a4f2eabf90745917c42d34379`，14512128bytes。无flash/erase/format/GPT/锁状态/手机持久存储操作。
2. D001→D004、COM16、RNDIS、IPv4、ping通过。唯一一次NFS mount的8秒controller超时，保留原失败日志。定位Windows规则存在但192.168.7.1:2049实际listener缺失；重建同一条映射后出现listener，原挂载自然完成并返回原nonce RC0，没有重发mount或重启手机。
3. switch_root→Arch→stage/setup→systemd handoff通过。新boot ID `00000000-0000-4000-8000-00000000002a`，RO NFS root、RW /run、22热区、零失败单元；bootstrap阶段所测块统计差为0，不外推整个项目所有I/O。
4. 已审FG-only模块一次probe成功，包SHA030d01d1773f31424ccd7443978f70307ed5b3bd4fce06be5cc67fbfe515ff7d，模块SHA44697a23d618bdc7e2d141ea842dc047ba49cf8d06d49531db5c1c97631bc2e5。23热区，最高41.1°C；电池present1、SOC4%、35.5°C、3718984uV、current_now235351uA。读数未经外部校准，不能由电流符号推断充电效果。按低于25%测试门槛处理，没有FEX/CPU/GPU/Steam/游戏负载启动，没有改变充电控制。
5. 固定官方SRT4在主机新ext4目录解包，8010成员、关键入口SHA匹配。没有执行其程序或部署到手机RAM。运行库不再重复解包到WSL挂载的Windows目录。
6. FEX完整已签名2609.1包重新清点，确认没有FEXCompatTool/FEXServerManager/emulator.json/provider清单；精确FEX-2609上游tag确实含Steam源码且BUILD_STEAM_SUPPORT默认关闭。源文件/manifest协议仍需审查和组件构建；部分Valve网页链接未读取成功，报告已降为未核验线索。不将文件存在或来源链接当容器运行通过。

## 构建与维护

32位Vulkan枚举probe源代码已准备，仅枚举设备，不是渲染/WSI/游戏。官方multilib普通安装及最小依赖安装的dry-run均计划移除现有ARM交叉编译器，因此未安装。改用独立sysroot下载/解包官方deb，不修改/usr或现有工具链；暂停前第4次构建已成功，静态审查为ELF32/i386 PIE、interpreter /lib/ld-linux.so.2、NEEDED libc.so.6、GLIBC需求2.34；binary SHA256 `8601316f9aef25f562b92acd9014d6530f8eafe1c9a8216e91fb9100ec8ec77d`。未执行binary，也未验证Vulkan加载/设备枚举。四次构建日志、deb哈希与之前HOLD保留；旧SHA256SUMS只覆盖HOLD阶段，新收尾清单另存不覆盖。

新增只读通用脚本 `tools/host/Test-NfsForwarding.ps1`，在发送NFS挂载前分别检查本地Preferred地址、精确映射和真正监听socket。参数化IP/port，loopback listener不算手机接口就绪。实际positive验证通过，未把该检查扩大为后端NFS协议检查。

bootstrap复制包的旧PACKAGE_SHA256SUMS保留，handoff实际SHA984713d4edac088b71f8758e440b65a5f9ec5c07e4196b2f6f8f1c9dceca006b为N29已审PSScriptRoot日志目录修正。此元数据陈旧问题与NFS listener故障分开记录。

## 证据与恢复条件

证据目录 `artifacts/N31-SRT-FEX-HANDOFF-R1-20261016`，包含启动、bootstrap、代理修复、原挂载异步完成、FG及导出日志。`evidence.tar` 686080bytes，SHA256 `df53b87824db669d0031508c91ebdde0c9e90b4101ba454a7a89d5203505940f`；手机原包、UID1000 HOME副本与Windows副本一致，15成员路径/类型审核通过，未解包该证据tar。

手机测试最后观察为Linux/systemd会话，COM16已关闭；用户随后准备充电，当前物理状态未经再次查询。频率没有更改，FG保留不卸载，充电保持原方案；NFS依赖保留，防止仍运行的RO root意外断链。没有定时继续或自动负载。

补电并获用户继续指示后，先重新确认设备状态，再读本次启动电量与温度；至少满足SOC25%、SoC≤45°C、电池≤39°C启动门。若新boot，重新审查RAM输入并部署临时环境，不引用旧/run状态。下一步是完成FEX显式Steam容器交接与32位枚举前置，之后再验证图形与Steam UI。Steam Input、Proton、Touhou、扬声器、完整电源会话仍未因本轮关闭。