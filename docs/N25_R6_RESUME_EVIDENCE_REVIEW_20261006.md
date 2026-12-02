# N25 R6：实际休眠证据与验收程序修正

日期：2026-10-06，Asia/Shanghai。范围为完善1～7、开始8～11；只验收实际证据。

## 冻结输入与取证结果

boot ID：`00000000-0000-4000-8000-000000000023`。冻结RAM镜像、readonly Arch tmpfs root、systemd minimal；无NFS root、无图形应用、无充电控制。FG与RTC各加载一次。R6使用冻结R2休眠脚本；exporter只改独立输出目录，保留已验证的部署路径合同。

真实休眠后证据一次TCP导出保存，67651字节，SHA256 `74d94cebbb17903bb9312ae5ce3704fb89a9b6a2dc958447ec46b8b4048ec153`。header、长度、hash、boot匹配，安全解包46成员。原包、receipt与解包证据位于 `artifacts/N25-LOCAL-RAM-ROOT-R5-20261006/`。原始失败日志未修改。

## 实际结果

- 同一boot，suspend success由0至1，fail保持0。
- RTC alarm=2061714；before epoch2061654，after2061715；RTC alarm IRQ由1至2。
- `/proc/uptime` 852.93→914.40，经过61.47秒。RTC经过61秒，与+60秒alarm相符。
- 内核打印entry853.044849、exit854.179370。这个差值不能作为墙钟休眠时长。
- 电量96%保持；电池温度37.5→37.3°C；电压4302967µV保持。这是软件遥测，不是独立仪器校准。
- 原harness退出1，unit Result=exit-code/ExecMainStatus=1；不改写成运行PASS。

## 第一失败节点：温控比较编码错误

原snapshot把实时温度拼在type里，例如 `thermal.thermal_zone0.type=aoss0-thermal temp=42100`。旧validator比较整个字符串，正常降温被判为类型改变。修正只接受严格历史 `TYPE temp=INTEGER` 格式并比较TYPE；新采集器分别记录type与temp。trip仍严格比较，类型变化与非法格式仍失败。

还有空值缺少换行：空wakealarm与下一条supply.type拼接；无图形进程时graphics_processes与thermal_critical拼接。新采集器保证字段边界，不能补造历史缺失数据。

修正后的通用validator对真实R6继续返回 **HOLD: power-supply online state is missing**。此boot按合同未加载charger/ADC，FG没有online属性。完整验收要求真实输入状态，因此保留门槛。

21项host测试通过（另含缺失trip、缺失alarm、残留alarm与字段拼接拒绝），包括温度变化、拆分字段、类型变化、trip变化、UFS、IRQ、供电、缺失证据和内核fatal；shell语法通过。修正未部署设备；冻结R2及设备内validator未变。

## 更正此前时长推断

冻结N6-B4源码的printk记录 `local_clock()`；sched_clock suspend读函数冻结计数。`fs/proc/uptime.c` 使用 `ktime_get_boottime_ts64()`。Linux[时间接口文档](https://cdn.kernel.org/doc/html/latest/core-api/timekeeping.html)区分暂停于suspend的时间与包含休眠的boottime。

R3/R4照片约1.1秒的printk时间差不能证明提前返回。此前 `EARLY_SUSPEND_RETURN` 分类撤回，改为 **WALL_DURATION_UNDETERMINED / CAPTURE_UNAVAILABLE**。旧boot内部RTC/uptime日志未取回，不能反向补验收。R6的RTC、uptime、IRQ和计数支持一次约60秒RTC唤醒；不证明低功耗深度、所有唤醒源或完整图形会话恢复。

## 下一步与边界

已解决：真实休眠后完整日志取回；温控误判的主机程序修正。完整门槛仍HOLD；实体屏幕恢复待本boot观察，USB tty生命周期未验收。禁止重复休眠掩盖问题。

第6项需区分minimal与full-session能力合同，补齐真实输入供电状态并恢复图形/输入，再审查完整会话试验。原充电方案保留，旁路接口预留、自动策略关闭。

第7项有板级音频源审查，无扬声器PASS。第8项有非root Steam候选，经FEX进入x86 guest env/bash执行steam.sh；未运行，RAM-root与guest/Steam内存闭包未满足。第9～11项按Steam UI→Steam Input→Proton游戏→产品整合推进。


## 本轮后续候选产物

音频probe-only候选已完成离线DT身份核对、TAS-only overlay及新模块构建：模块dc2ab87323f92b4ee03dc84a7f282751802db65d3590ff0f8cc162f1427464ed，精确接受core126388e0253b3f99e49ebe978d47aa3452d6a06b8d43151b714a09e28c51b9d8，32项imports闭包通过；未加载/未播放。reset/供电/firmware合同未闭合，runtime HOLD。见 artifacts/N25-AUDIO-STAGE7-PROBE-R1-20261006/PROBE_CANDIDATE.md。

Steam独立host HOME已复制并哈希，13468文件；未改exports或运行客户端。部署纠正：历史/run/n25-user是RW NFS子挂载，Steam树2.2G不是全部tmpfs占用。候选入口、checksum与NFS根/HOME正负fixture通过；未验收手机当前内存、Steam UI或退出。见 artifacts/N25-STEAM-READINESS-R2-20261006/R6_HOST_PREPARATION.md。

第8～11项已形成具体验收合同和移植接口设计，见 docs/N25_STEAM_GAMING_STAGES_8_TO_11_20261006.md。第9～11项尚无Steam/Proton/Overlay运行证据。手机需人工重新Fastboot后才能进入独立图形/Steam测试；本轮不再次休眠，不执行未知安全的功放probe。
