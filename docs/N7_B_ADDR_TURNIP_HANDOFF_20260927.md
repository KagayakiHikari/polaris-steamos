# N7-B：NFS 参数修复与 Turnip 真机计算交接

日期：2026-09-27，时间戳采用主机时区 UTC+08:00（Asia/Shanghai 仅为时区标识，不表示设备所在地）。

## 本轮结论

**N7-B-R1 PASS — TURNIP/VULKAN HARDWARE COMPUTE EXECUTION，GPU OUTPUT VERIFIED。**

一次全新的 RAM boot 中，原 NFS 地址族错误得到受控复现；只增加 `addr=192.168.7.1` 后挂载成功，完整 runtime 可见。随后 Mesa Turnip 在 A630 上完成 compute shader、pipeline、queue submit、fence 和 256 个元素的正确输出回读。

本轮没有重建内核、DTB、initramfs 或 Vulkan 测试程序，没有修改 N5C rootfs 文件内容，没有安装系统软件包。N5C 仍是权威 systemd baseline。本轮使用 Arch shell PID1 进行隔离验证，没有重新验收 systemd。

这是一次独立启动、一次 Vulkan workload 的通过记录；不是双启动复现、长时稳定性、Vulkan WSI/屏幕呈现或 Gamescope 验收。

## 输入冻结及证据位置

工作区：`C:\polaris-project`。

| 输入 | 已核验值 |
| --- | --- |
| RAM 镜像 | `artifacts/N7-A-FREEDRENO-OFFSCREEN/candidate-r1/boot-n7a-r1-b6-freedreno-nfs-test.img` |
| 镜像大小 / SHA-256 | 14,508,032 bytes / `4498a77cc145e1768b08ced9d350480ad90db5a06d1d58033b37536ab387da8f` |
| 内核 | `7.1.0-rc1-sdm845-g85f1df2a4ec7` |
| runtime WSL 路径 | `/home/project-user/mix2s-steamos-build/staging/n7b-turnip-runtime/root` |
| runtime 指纹，开始及清理后相同 | `f34b66c988e27d2811234531270304d4afa2ef97f025db9b911489993a74c74b` |
| Turnip 库 SHA-256 | `a6c08da5c0abd19638265a8cff53b928a35075cb2eee3f18ed26858390d57973` |
| compute harness SHA-256 | `eb248dcd13a3bdc4c6efec5924cb22ea3ce4048b16c67ada006238638147f047` |
| SPIR-V SHA-256 | `63815d041109736b4d3ccbc97e6be01201f715bd64236c24a95e80a8734e3382` |

本轮所有命令文件、串口记录、清理记录、manifest 和 acceptance 在 `artifacts/N7-B-ADDR-R1/`。RAM boot 记录在 `artifacts/N7-B-ADDR-LIVE-20260927-172809/`。原始离线包签名和源码继续保存在 `artifacts/N7-B-TURNIP-VULKAN/`，其旧 acceptance 是历史失败记录，未覆盖。

## 实验经过与根因边界

1. 审核既有 candidate 的 artifact-review、unpack-review，重新核对完整镜像哈希与 runtime 指纹，检查单个 Fastboot 设备、polaris、unlocked 后，执行一次 `fastboot boot`。Sending、Booting 均 OKAY。复用已测的 14.5 MB 镜像，没有触及更大 ramdisk 的边界。
2. D001/COM3 救援启动成功，card0/renderD128 存在。只发送一次 D004 请求，重新枚举到 COM16。
3. 本次 Windows RNDIS 网卡（接口 17，Remote NDIS Compatible Device #2）只有 APIPA 地址，缺失原链路需要的 `192.168.7.1/24`。首个受限时长的 BusyBox NFS root mount 返回 143；恢复该网卡地址后，相同 root mount 返回 0。现有 portproxy 仍指向 WSL `192.0.2.1:2049`，无需改动。
4. 发送一次 Arch handoff。首次紧接着的 probe 尚在 BusyBox；随后观察到 `/usr/bin/bash` PID1，确认异步切根已完成。未重复 handoff。
5. 主机把冻结 runtime RO bind 到 N5C rootfs 的空 `mnt` 目录，为 `192.0.2.3` 和 `127.0.0.1` 建立临时只读 child export，fsid=731。未使用 crossmnt，未修改父 export。
6. 在同一 Arch 会话、相同服务端状态和相同 `/run/n7b` 挂载点做 A/B：原命令失败，唯一增加 `addr` 的命令成功。完整命令及结果如下。

```sh
# A：CONTROL_RC=32，fsconfig() 报 Server address does not match proto= option
/sbin/timeout -k 2s 12s /sbin/mount -i -t nfs4 \
  -o vers=4.1,proto=tcp,port=2049,ro \
  192.168.7.1:/mnt /run/n7b

# B：ADDR_RC=0，NFSv4.1/TCP/RO，四个目标文件可见
/sbin/timeout -k 2s 12s /sbin/mount -i -t nfs4 \
  -o vers=4.1,proto=tcp,port=2049,ro,addr=192.168.7.1 \
  192.168.7.1:/mnt /run/n7b
```

A/B 证明显式 addr 是当前 util-linux 2.42.2、冻结内核与 NFS 环境下的有效修复。没有增加 clientaddr，没有切换内核或 Turnip，也没有替换 mount 工具。内部 `sa_family` 没有直接采样，因此其字段级解释仍是强支持推断，而非完整源码级最终归因。

历史日志已记录过一次带 addr 的成功但空目录挂载；本轮没有单独重现旧 export 空目录状态，因此不能宣称其唯一根因已经证明。本轮证明的是：明确的 RO bind + child export + 显式 addr 能实际提供正确文件。手机侧 library、harness、SPIR-V 哈希与冻结 manifest 一致。

## 固件与 Vulkan 执行

新启动在 switch_root 后需要再次提供三份已验收 A630 固件。临时把 `N6-GPU-FIRMWARE-STAGING/verified/qcom` 放入 runtime 的新增 `n7b-temp-firmware` 目录，经只读 NFS 复制到手机 tmpfs `/run/n7b-firmware`，逐个校验哈希，然后临时设置 `firmware_class.path=/run/n7b-firmware`。

- SQE：`1c21b527d9183487cc550dabbb3f43e555df5a977a461934fc61f0635a9aa90c`
- GMU：`da8d9b1b1f5c1a0b311f32567093b4828f3c80031dd8435f91ac13c664e173a6`
- Polaris ZAP：`c0a830808c7ae886e5a5b6dec48afb9c9805d0579d9cac498ebc36b8b06bedde`

没有改写原 runtime 文件；临时新增目录最后删除，完整树指纹恢复。没有把 firmware 写入手机内部存储或 N5C rootfs。

实际执行：

```sh
LD_LIBRARY_PATH=/run/n7b/usr/lib \
VK_ICD_FILENAMES=/run/n7b/usr/share/vulkan/icd.d/freedreno_icd.json \
MESA_SHADER_CACHE_DISABLE=true \
/sbin/timeout -k 2s 18s \
  /run/n7b/opt/n7b/bin/n7b-vulkan-compute \
  /run/n7b/opt/n7b/shaders/n7b_compute.spv
```

关键输出（完整记录 `vulkan.log`）：

| 检查 | 结果 |
| --- | --- |
| Loader | 1.4.357 |
| Physical device | Turnip Adreno (TM) 630 |
| Vendor / device | 0x5143 / 0x6030002 |
| 设备 Vulkan API | 1.3.354，不能由 loader 版本宣称设备支持 1.4 |
| Driver | turnip Mesa driver；Mesa 26.2.3-arch1.1；driver ID 18 |
| Logical device / shader module / pipeline | 全部成功 |
| Queue submit / fence | PASS / SIGNALED |
| 输出数量 / 不匹配数 | 256 / 0 |
| Expected / observed FNV1A32 | dec3c76f / dec3c76f |
| 最终标记 / 退出码 | N7B_VULKAN_HARDWARE_COMPUTE_PASS / 0 |

输出为 `out[i] = in[i] * 3 + 7`；抽样 0、1、63、127、255 的 observed 分别为 7、10、196、388、772，且程序核对了所有 256 项。明确指定 Freedreno ICD，设备身份为 Qualcomm/Turnip/A630，排除了本次测试的软件 ICD 回退。

最终保存的内核日志片段未见工作负载引发的 GPU fault、hang 或 reset；SQE/GMU 记录为 loaded from new location。这是本次短计算测试的观察，不是长期可靠性证明。早期固件 ENOENT、fbcon address-space warning、dummy regulator 和 sync_state pending 等原有信息仍保留，未在本轮处理。

## 最终状态和清理

- 手机保持本次 RAM 启动的 Arch shell 会话，PID1 `/usr/bin/bash`，COM16；root 是 NFSv4.1 RO，`/run` 是 tmpfs。
- `/run/n7b` 已普通卸载，RC=0，挂载表确认不存在；固件搜索参数恢复原先空值。RAM 中的 `/run/n7b-firmware` 保留到重启，但已不被该参数引用。
- 临时 fsid=731 的两个 child exports 均移除。主机 bind 普通卸载报 busy；在客户端卸载已确认、child exports 已移除后，对已确认的精确路径执行 lazy detach。当前挂载命名空间恢复，底层 `mnt` 为空；不把 lazy detach 描述为所有内核引用立即释放。
- 临时 firmware staging 已按限定文件列表删除；runtime 最终指纹与开始完全一致。
- 父 export 配置文件 SHA-256 保持 `97f9dd7d3705d027e55f8bf4ee925000e3908054b08e481b4538221e8cbce751`；活动 exports 只剩原 N5C root。
- Windows `192.168.7.1/24`、现有 portproxy、firewall、WSL 和 NFS 保留，以维持手机 NFS root。不要直接停止这些服务。
- 本轮未执行 flash、erase、format、EDL、GPT/锁状态变更或主动访问 UFS 分区的测试。内核照常枚举 UFS；本轮没有建立前后 block-stat 对照，故不额外声称“UFS 零 I/O 已测”。

## 后续接手路线（本轮未执行）

1. 若要提升为可重复 Vulkan baseline，另一次独立 RAM boot 复现本文件中的完整过程；先核对 Fastboot/串口和 Windows 网卡地址，不能假定 COM 和 IP 自动保持。
2. 再把只读 runtime 与固件搜索路径以受控方式整合到 N5C systemd，验证 GPU 与 systemd 共存，避免修改权威 rootfs 后直接替换旧基线。
3. 单独设计 DRM/GBM/Wayland 的 GPU 渲染到实际屏幕测试，再进入 Vulkan WSI 和 Gamescope。当前 compute 成功没有覆盖这一显示呈现路径。
4. 长时 GPU 稳定性、功耗/温控、输入音频、x86 转译、Steam/Proton 仍待后续阶段。

本轮到 N7-B 单启动硬件计算通过为止，收尾暂停；不推进 Wayland/Gamescope。
