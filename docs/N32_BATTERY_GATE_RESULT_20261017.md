# N32 补电后恢复与低电量门

2026-10-17。用户报告Fastboot连接后，复用已验收冻结镜像一次RAM启动。没有flash/erase/format/GPT/lock/内部存储操作。

## 已完成与限制

D001→D004、RNDIS、Windows Preferred地址、配置与实际TCP listener门均通过；原NFS mount一次且在控制器期限内成功，没有N31异步超时或规则重建。switch_root、Arch、stage/setup/systemd交接通过。Root独立只读health确认boot `00000000-0000-4000-8000-00000000002b`、NFailedUnits=0、RO NFS root、原频率上限1766400/2649600 kHz。基线DRM节点均root:root0600，未改变权限。

已审FG模块包/模块哈希与N31相同，唯一一次加载成功。读取SOC7%、电压3740468uV、电流123535uA、电池33.3°C，23热区最高39.4°C。相对N31的4%只是不同启动的驱动读数，不能作为外部校准或充电效率证明。

温度通过冷启动门，但SOC7%低于25%测试门，因此未部署FEX、未启动32位枚举/GPU/CPU/Steam/游戏负载，也没有修改充电、温度门或性能模式。用户随后表示“可能没冲上”，未确认充电器/时长，原因仍未知：不能宣称Fastboot未充电或断言燃料计错误。

HOST已核验并将N31 probe binary暂存新主机目录，SHA8601316f9aef25f562b92acd9014d6530f8eafe1c9a8216e91fb9100ec8ec77d。未复制到手机或执行。SRT协议HOST审查可独立进行，结果单独存于本轮srt-handoff-review，不提升为device PASS。

## 证据

`artifacts/N32-I386-VULKAN-R1-20261017` 保存RAM审查/启动、全阶段bootstrap、Root health、FG、export等。`evidence.tar` 686080bytes，SHA256 `af729f97aeb5af08c24dec1ba18b35de643e96e9d7eda877849d962771bcf585`，手机原包、UID1000 HOME及Windows副本一致，13成员安全审核，无解包执行。没有记录账户/按键/密码。

新bootstrap实际输入有独立N32_INPUT_SHA256SUMS，不继承N31陈旧handoff清单。N32 bootstrap-result中ROOT_PENDING不代表本轮Root health失败；后续独立health.log/probe-fuel.log是最终健康证据。

## 下一步

手机端负载HOLD，串口关闭、无新工作负载，NFS服务保留直到用户结束会话。证据已保存，可手动切回Fastboot、用可靠墙插补电；后续连接时先读新电量和温度，不凭此前RUN状态判断。SOC至少25%，SoC≤45°C、电池≤39°C才进入有界probe；若明确墙充后读数仍持续低，下一轮优先只读诊断充电与燃料计，不以关闭保护门继续图形测试。