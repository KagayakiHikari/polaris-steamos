# N36：默认温控生效、Steam R12与USB分层诊断

日期：2026-11-01，Asia/Shanghai。Root负责设计、执行与验收；Luna仅进行只读源码/容量核查，没有操作串口或修改设备。

## 当前结论

后续重要补充：用户说明此前及当前均在电脑上编译大型项目。只读HOST检查确认Ryzen5700X/16逻辑CPU负载100%，17:34采样Windows可用RAM2.46GiB/总31.92GiB，WSL load约19.86且有CPU等待；WSL本身当时仍有约10.5GiB MemAvailable，不能写成已证明总内存耗尽。旧证据中的order7/vmbus连续页分配失败及vsock超时，使**HOST资源竞争成为优先排查的干扰因素**，尤其影响WSL/NFS。当前WSL uptime约36分钟，与此前长运行会话不同，下一次需重新核对动态NFS状态。尚未在编译结束后的同配置下复测，不能把USB Code43唯一归因于编译或宣布手机驱动无问题。记录见 `artifacts/N36-HOST-CONTENTION-AUDIT-20261101/RESOURCE_SNAPSHOT.json`。未停止用户编译或修改主机限制；手机负载验收暂不与其叠加。

1. 用户进一步明确“没特别说时都按默认温控测试”。已作为后续项目规则落地，不只修改文字：普通测试默认原内核温控/动态调频，不自动套用SoC50°C停止线、低频上限或小核绑核。
2. 按默认配置实际运行Steam R12，客户端进入CEF/WebHelper执行，但随后USB再次失联，用户反馈控制台。**Steam Client仍未通过**，最终退出/恢复码未取回。
3. 新RAM启动的USB-only诊断确认控制器与两个PHY本来都是on/active；不存在“直接再写on就算修好”的依据。32MiB只读O_DIRECT NFS传输通过，未启动FEX/图形/Steam。
4. 最终手机是新boot的D001 RAM救援、COM3可用；不是Fastboot，也不是已恢复完整Arch/systemd会话。没有flash或内部存储写入。

## 默认规则、接口和工具

权威策略见 [DEFAULT_POLICY.md](DEFAULT_POLICY.md)。冻结内核CPU passive90/95°C、critical110°C不变；它们不是目标温度或新硬件安全验收。两簇schedutil，原始最大值1766400/2649600 kHz；GPU策略未写入。

仍保留电量≥25%、冷启动SoC≤45°C/电池≤39°C、运行时电池≥40°C停止、传感器有效性/数量和内存下限检查。SoC持续记录，运行中由原内核处理，不额外叠加默认50°C门。没有绕开内核trip、修改critical、超频或关闭保护。

`boards/polaris/cpu-performance-interface.json`升为schema2：保持enabled=false、selected_mode=kernel、controls_visible=false；cpu_target_mc与额外soc_stop_mc为null，记录thermal_policy=kernel。只是HOST侧预留接口，没有安装常驻服务或新产品UI。

当前CPU专项工具同步：

- `run-case.sh`、`sweep.sh`默认 `CPU_BENCH_THERMAL_POLICY=kernel`；显式选择 `low-temperature` 才沿用历史50°C线。用户明确要求的逐频率/线程布局仍可由专项benchmark使用，不代表普通测试默认限频。
- 新case保存 `thermal-policy`。分析器对policy-tagged case输出schema v2；kernel模式额外stopline与crossed字段为null（不适用）。未知策略拒绝执行/分析。
- 没有策略文件的旧case仍按历史低温规则、schema v1解释，不重写旧证据。偏好温度评分不安装温控策略。
- HOST假sysfs：runner9项、analyzer10项通过；会话monitor另有6项fixture通过。覆盖kernel70°C不触发旧50°C线、电池40°C停止、低电量/坏传感器/缺热区失败及历史分析兼容。**这些不是物理热保护验收。** 结果与源码SHA在 `artifacts/N36-STEAM-DEFAULT-R1-20261101/HOST_POLICY_TESTS.json`。

## Steam R12实机边界

继续boot `00000000-0000-4000-8000-000000000003`，用户确认无保护壳，精确摆放未进一步确定。原FEX/公开Steam HOME/native PV/同字节RAM Steamrt3c、X11精确授权、GLX与私有session D-Bus保留。方向仍为1080×2160 normal，没有同时改横屏。`-no-cef-sandbox`只用于无账号诊断，仍是安全债，不是生产配置安全或允许账号操作的验收。

本轮不写CPU控制，launcher/client/Gamescope允许CPU0–7，schedutil及原始上限有回读。启动UTC07:34:37（本地15:34:37），冷启动40.4°C/电池33.5°C；首次串口快照含70.5°C。29份主机快照保留的最高观测76.2°C、电池34.5°C；最后快照UTC07:36:09、uptime1803.53，UDC仍configured，最近采样66.5°C。**这是部分采样峰值，不是整个运行的最高值或安全界限。**

WebHelper新日志中实际执行边界约UTC07:35:51，随后CEF报system bus socket缺失（ERROR，尚不能单凭它判定致命）。相比旧低频case已实际进入新的CEF执行，但没有新可用UI/交互验收，也不能单靠启动时间说offscreen JS问题已关闭。

下一次串口打开阻塞后返回Open canceled，未发送第二条观察命令；没有盲目重复。Windows只剩COM1并出现Code43描述符失败候选节点，LastArrival15:37:28。它是枚举重试后的时间，不是精确断线时刻。用户反馈控制台，之后按请求进入Fastboot；未取回的R12完整RAM日志因此丢失。已保存HOST流、选定公共启动日志、Windows属性与CASE_SUMMARY。

没有R12最终退出/恢复码，不能把设计上的670秒超时当作实际执行结果。此前R10低频配置也发生过失联；因此默认频率或此前50°C软件停止均不能独立解释所有故障。仍需区分连接条件、USB控制/电源/驱动及具体负载触发条件。

## USB R2：新启动与实际电源状态

证据目录 `artifacts/N36-USB-STATE-R2-20261101/`。一次原冻结14512128字节镜像RAM boot，SHA256 `127e2413cef6a4a14eea07b306ce579e62116f2a4f2eabf90745917c42d34379`。新boot `00000000-0000-4000-8000-00000000002d`。D001 COM3、D004 COM16/RNDIS、双向ping及首次RO NFS mount通过。本轮未进入Arch/systemd，未加载FG、未启动GPU/FEX/Steam。

实机D001与D004下四个节点均读到 `control=on`、`runtime_status=active`、`runtime_suspended_time=0`：

| 节点 | 实际driver |
|---|---|
| a6f8800.usb | dwc3-qcom-legacy |
| a6f8800.usb/a600000.usb | dwc3 |
| 88e2000.phy（USB1 HS PHY） | qcom-qusb2-phy |
| 88e8000.phy（USB1 SS/DP） | qcom-qmp-combo-phy |

core的autosuspend_delay_ms=5000，但control=on；不能仅看5000就说会自动休眠。其他节点该可选属性读EIO，按实际unsupported-read记录，不虚构延时。最初采集遇EIO停止、第二版容错并修正HS PHY路径后的有效结果均保留。88e3000是USB2 HS PHY，不是本次USB1；generic qmp-usb源码不是实际Combo driver，已更正只读审查引用。

冻结源码 `src/sdm845-mainline-linux` HEAD `85f1df2a4ec71d7a91dd95a7a49f889d1595ffa8`：

- `drivers/usb/dwc3/dwc3-qcom-legacy.c:822`及 `drivers/usb/dwc3/core.c:2315` 初始化PM后forbid。
- `drivers/phy/qualcomm/phy-qcom-qusb2.c:1102`与 `drivers/phy/qualcomm/phy-qcom-qmp-combo.c:4935`对应实际PHY。
- `arch/arm64/boot/dts/qcom/sdm845.dtsi:4118`/4148定义USB1 HS/Combo；USB wrapper/core在4228/4270附近。

因此本轮没有写任何PM knob。这里只排除“基线下已经开启runtime autosuspend”的简单假设，不能排除后续运行/系统休眠、链路低功耗或其他USB驱动问题。

Windows枚举父链为D004 composite→USB ROOT_HUB30→AMD149C xHCI，未见中间外置USB集线器；透明延长线/接触质量不能从该链证明。用户是否有另一根已知可传数据的线仍待答复，未假定已经换线。

## 单独NFS传输与正常定时回退

PID1/命令均保持静态BusyBox RAM环境；NFS只挂 `/archroot`，不作为根。输入是RO公共Arch `usr/lib/libc.so.6`，输出 `/dev/null`，32次各1MiB O_DIRECT绕过客户端数据页缓存。worker有35+2秒超时，RAM监督40次上限；没有CPU/GPU专项压测、文件内容输出或输入记录。

实际uptime584.56→586.62，32MiB通过、worker0、UDC保持configured、四节点始终on/active/零suspend。只能证明该短时bulk-read case通过，不等于所有NFS元数据/FEX并发或USB稳定性通过。

随后COM16消失、COM3出现。日志明确 `D004_HOLD_TIMEOUT elapsed_seconds=600` → `D004_UNBINDING` → `STATE_RETURN D001_READY`，**是救援模式设计的定时回退，不是新Code43故障**。第一次导出尚尝试COM16而未发送；改用COM3成功。BusyBox `tar -z`因无gzip PATH别名失败，修正为显式tar与BusyBox gzip调用，原始IO日志未丢失。

最终压缩包28770字节、SHA256 `7e232c4560ac568e339879b9c516cc529721618b176d96da1e70f366012dbab3`，通过COM3有界base64导出，Windows SHA匹配、11条唯一安全目录/普通文件验证后解包。此导出不依赖可写NFS，适合保留救援阶段的证据。

## 可直接接手的当前状态与下一步

- 当前手机boot125f...，D001_READY、COM3、PID1 BusyBox、UDC configured；默认schedutil1766400/2649600未改。不是完整Arch会话。
- `/archroot`仍保留RO NFS挂载，但D001已无RNDIS；不要直接访问其文件或重跑要求`/archroot`不存在的首次mount计划。下一次先恢复D004/网络，再复核/处理既有挂载。
- R2数据及默认测试HOST流已在Windows，不只留在手机RAM。当前没有需要用户输入账号或密码的步骤。
- WSL keepalive已新建隐藏PID13908、43200秒，元数据位于R2目录；没有重启WSL。此前PID45516为旧keepalive，不依赖它继续存活。
- 下一步优先已知良好数据线/连接条件对照，并在重跑前完善仅USB元数据的主机采集。旧 `m1.7c-rndis-usb-etw.ps1`包含FullDataBusTrace，本轮没有执行，不应在未审查载荷/其他USB输入隐私前直接套用。
- 若连接条件对照仍失败，做分层的元数据/图形/FEX组合实验，以首次USB事件为界；不凭Code43直接改DT或盲写PM=on。
- 完整RAM debug fixture只是备选：已验收Steam HOME、Ubuntu guest、graphics源的HOST hardlink-aware du合计4879405056字节（约4.54GiB），尚不含匿名内存、页对齐和复制开销。6GB设备不能据此断言全量可装入RAM；没有盲目执行全量复制或推倒N5C。需要依赖闭包与内存预算后才能尝试。

Steam UI、横屏逻辑分辨率、正常退出与实体恢复仍未完成；Steam Input/Proton/Touhou均未因本轮新增验收。已建立的N5C、GPU/FEX/Vulkan历史能力范围保持。
