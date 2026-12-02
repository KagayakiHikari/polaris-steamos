# N21 收尾与 N22 FEX GPU 阶段交接 — 2026-10-05

## 有效结论

本轮先完成 N21 温控收尾，再推进 N22。新的正式技术结论为 **FEX x86_64 guest Turnip hardware compute — SCOPED PASS**。不使用整体百分比代替验收。

| 项目 | 本轮结果 |
|---|---|
| CPU4 两步合成温度→频率上限→恢复 | N21 PASS |
| Arch/systemd 温控配置、restart/reload、隐藏标志 | N21 SCOPED PASS |
| 实际图形温控设置控件、持久配置 | 未实现 |
| FEX x86_64 动态 libc | 本 boot RC=0 |
| 原生 ARM64 Turnip compute | RC=0，256 输出全部匹配 |
| FEX x86_64 guest Mesa/Turnip compute | RC=0，256 输出全部匹配；同 boot 两个 ICD 路径对照 |
| FEX→原生 ARM64 Vulkan thunk | 未验收，现有尝试没有证明转发 |
| FEX 图形窗口 / WSI、Steam、Proton、PC 游戏 | 未测试 |

这是可暂停/交接的计算阶段里程碑；不是 Steam 已能运行，也不是图形窗口已上屏。此前 N20 的双架构 CPU/childexec PASS 保留；本轮 GPU 只测 x86_64，不能推广到 i386 Vulkan。

## 设备与安全状态

使用已经审查的 N20 thermal-only RAM 镜像，不改 kernel/DT/ramdisk。boot ID `00000000-0000-4000-8000-00000000000d`，COM16，Arch N5C RO NFS root/systemd。全过程没有 flash/erase/format/EDL、分区修改或内部存储持久部署。

结束时仍是该 Linux boot；N21 RAM thermal unit active/exited，kernel 90/95°C、critical 110°C，controls_visible=0。FEX/GPU测试客户端已结束。firmware_class.path 恢复到实验前空字符串，按读出字节哈希复核。GPU firmware 已在本 boot 被使用并可能缓存，下一 boot 仍需按审核流程临时供给，不能误认为 rootfs 已安装固件。

Guest Ubuntu RO NFS mount `/run/n22-guest` 保留；host 临时 child export fsid=732、WSL keepalive、N5C root export 保留，以维持运行会话。不要关闭 NFS 后再依赖手机 shell；不要认为 RAM 文件跨重启存在。临时导出 socket 有 60 秒 timeout，会自动到期。

## N21 收尾

详见 [N21 report](N21_THERMAL_SYSTEM_RESULT_20261005.md)。`artifacts/N21-THERMAL-SYSTEM-R1-20261005/N21_CLOSEOUT_MANIFEST.json` 冻结 90 文件，复核 90/90 PASS；manifest SHA256 `51864adee38025a6ba64fd9f057ea3806cc49d950010dcfe33e81cb3d0b5dd5b`。

CPU4 92→93°C 合成输入达到 state2 / 2553600 kHz，恢复 state0 / 2649600 kHz。N20 单步 state1 上限不下降的严格失败继续保留。不能由合成输入推断真实热负载、续航、温控标定、完整 suspend 或功耗结果。

## N22 原生对照与构建

依赖从 N7-A 18 个原始包和 N7-B 5 个原始包重建，不采用未经检查的散装目录。包身份、签名范围与固件哈希见 `artifacts/N22-FEX-GPU-R1-20261005/HOST_REVIEW.md`。N7-A 为仓库 DB 哈希验证，不能写成签名全验证；N7-B 五包签名已验证。N9-A 可选工具路径在首次提取脚本里不匹配，未纳入此次有效测试；原生 compute 不依赖它。

Root 在 WSL 独立构建 `/home/project-user/mix2s-steamos-build/host-candidates/n22-root-native-r1`；原生 Vulkan loader/Turnip/compute 递归 ELF 审查 29 objects / 88 edges / 0 errors。新 tar `root-native-transfer-r1.tar.gz` SHA256 `e24a8b3cdca7fca27fcd8e050272f40acaa5127634976835b23a9b928ae3d134`，4739 members，路径/link 检查通过；TCP→RAM 后再次核对哈希。

原生运行：Vulkan loader 1.4.357、Turnip Mesa 26.2.3、Adreno630 vendor 0x5143/device 0x6030002/API 1.3.354，pipeline/device 创建、submit、fence、readback 全通过。期望与输出 FNV1A32 均 `dec3c76f`，256/256匹配。

## FEX 计算实际路径

使用已验签的 FEX 2609.1 armv8.0 和同一 RO Ubuntu guest root，不注册 binfmt。`FEX_HOSTFEATURES=disablesve`。新 x86_64 harness 由现有 WSL GCC13.3 构建，源 C/SPV 与 N7B 不变，链接 guest Vulkan ABI。二进制 SHA256 `8bb0f4d78b17cd8caaa73b0523b8613b223b8018f9a437670816e5ef2608aab8`；guest delta SHA256 `cc953c0d89947fc76ded5d8d0547e9a7fb205a7aec64a2d1e6b3cfe9707db5f5`。

成功链为：

```text
x86_64 C harness + x86_64 Vulkan loader1.3.275
→ guest x86_64 Mesa26.1.6 Turnip
→ FEX CPU/syscall execution
→ Linux DRM / A630
→ shader / queue / fence
→ 256-word GPU readback, mismatches=0
```

第二个计算对照只改变 ICD JSON 路径，明确选 `/run/n22-guest/usr/share/vulkan/icd.d/freedreno_icd.json`；maps 抓到 `/run/n22-guest/usr/lib/x86_64-linux-gnu/libvulkan_freedreno.so`。设备仍为 Adreno630、driverID18、Mesa26.1.6，256结果再次正确。没有选 llvmpipe。两次均同 boot，不是独立启动复现。

复验环境及命令（只在固件、runtime、RO guest root 已审核并准备后执行）：

```sh
export HOME=/run/n22-fex/home
export XDG_CONFIG_HOME=/run/n22-fex/config
export XDG_DATA_HOME=/run/n22-fex/data
export XDG_RUNTIME_DIR=/run/n22-fex/xdg-runtime
export FEX_ROOTFS=/run/n22-guest FEX_HOSTFEATURES=disablesve
export VK_ICD_FILENAMES=/run/n22-guest/usr/share/vulkan/icd.d/freedreno_icd.json
unset FEX_APP_CONFIG LD_LIBRARY_PATH
timeout -k 2s 25s /run/n22-fex/runtime-minimal/usr/bin/FEX \
 /run/n22-gpu/guest-compute/n7b-vulkan-compute-x86_64 \
 /run/n22-gpu/guest-compute/n7b_compute.spv
```

## 保留问题与收尾修正

首次 Vulkan summary RC0 同时列 guest Turnip 和 llvmpipe，maps 是 guest loader；不满足原生 thunk gate。R2 只改配置位置、R3 指定 FEX_APP_CONFIG、R4 简化配置/显式环境，均未证明 native thunk。后来选择可实际工作的 guest Turnip 计算路径，保留这些失败门槛记录，不将其标为原生转发成功。

配置根因仍未最终定位。早期“路径错误”推测尚无充分运行证据。当前 [FEX wiki](https://wiki.fex-emu.com/index.php/Config) 写 XDG 下 `.fex-emu`，但审阅的 [pinned Source/Common/Config.cpp](https://github.com/FEX-Emu/FEX/blob/3648ee97e8354bb2e6757da8bdb00c48439a561d/Source/Common/Config.cpp) 使用 `fex-emu/`，且有 legacy/override 分支。schema 的 strarray 也不能直接证明该版本 JSON reader 接受数组形式；不能只凭 wiki 猜运行包。下一次要捕获实际文件打开/有效参数，不继续盲改路径。PPA运行包版本与参考源码 commit 不应声称逐字节构建对应。

第一次固件路径恢复用 `cat` 将空字符串变成了含换行的值，原始导出验证严格失败（读回 0a 0a，原值0a）。随后写 NUL 将参数恢复为空，读回 SHA 与原值相同；保留 first-restore 文件与旧 archive。R2/R3 evidence 为有效收尾。初版 tar validator 未接受顶层目录，属主机校验工具修正，与设备根因无关。

原始 archive、原始脚本均保留。`build_native_payload.py` 是子代理未执行草案，实际 root 构建以 root-extract-native.sh / pack-native.sh / ROOT_NATIVE_ARCHIVE_REVIEW.json 为准。新增脚本为实验 harness，不是已安装的产品接口。

## 证据与下一步

Canonical final evidence：`artifacts/N22-FEX-GPU-R1-20261005/n22-evidence-r3.tar.gz`，SHA256 `c8623988f72f26289a2883e1bf18e8c772170450f27e79b984d1c6fba98e454a`；46安全 members。`LIVE_VALIDATION.json`：输出正确、firmware path精确恢复、无新增 fatal dmesg、failed units0、UFS非时间计数delta0。UART native-gate.log / guest-compute.log / guest-compute-r2.log 均有明确RC0。

主文档入口已更新；历史文档审查见 [audit](HISTORICAL_DOCUMENT_AUDIT_20261005.md)。546 Markdown 路径为清单扫描，不是全部546文件逐字审阅；文档注明实际内容审查范围，不能声称全量审查已全部完成。

下一个最合理 gate 是 **x86_64 Vulkan WSI 经 FEX→Wayland→实际屏幕**，先复用已验收 compositor，再测试 Gamescope。native thunk 作为性能/兼容路线另行定位，不阻止 direct guest Mesa 的受控探索。再做 nonroot/private writable HOME/host存储准备和 Steam bootstrap；凭据交由用户输入，不捕获密码。Steam gamepadui、Proton与真实游戏仍没有证据。移植时分离 board firmware/ICD/显示输入配置、native runtime、guest ABI/FEX配置、测试断言，不将 Polaris device ID 当成通用设备接口。