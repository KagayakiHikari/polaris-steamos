# N18 — WCD934x MFD 主机端准备与静态校验

日期：2026-10-04。范围：用户暂停手机实验后的 host-only 工作。

**HOST STATIC CHECK PASS / DEVICE NOT RUN。** 两个模块已在隔离目录构建，包内容、AArch64 ELF、冻结内核版本和实际导入/导出闭包均通过独立检查。没有上传手机、加载模块、复位 codec 或进行音频播放；这不是 WCD 真机验收。

## 构建与独立核验

Artifact：N18（本地归档）。冻结 kernel release 为 `7.1.0-rc1-sdm845-g85f1df2a4ec7`，配置 SHA `26dc4e197b1a5c6939310d4a04988664dfb97049557d19a9e0eda2852434dd27`，vmlinux SHA `edb490b5b774aa5501f898f805e3ef28ef2c98d0ba88694a9ba30ff0249a4671`。

| 模块/包 | 大小（字节） | SHA-256 |
|---|---:|---|
| `regmap-slimbus.ko` | 262032 | `8192a1e1f06a4b51696fc516fcc6ea0f3603994c5eaaa29afb4e96e90f9a8f6a` |
| `wcd934x.ko` | 341320 | `2720cfd91392b6ad1ada316e84e8c7aeec1b5309252c92e9b3209a91c159b2fb` |
| `n18-wcd934x-mfd-r1.tar.gz` | 213437 | `8f41ac7ccd56071d291a4ba206a4969383a62b6e0cf573194d7a67971f5f8730` |

依赖顺序为 regmap-slimbus → wcd934x。前者 4 个导入全部由实际 vmlinux 导出；后者 23 个导入中 22 个由实际 vmlinux 提供，`__regmap_init_slimbus` 由同包 regmap-slimbus 的 GPL 导出提供。两模块均为 ELF64 little-endian AArch64，vermagic 匹配。压缩包严格包含两个普通模块文件，其内容哈希与包外一致。

主代理检查使用实际 ELF 的 `__ksymtab_*`，不只依赖 Module.symvers；冻结配置和 vmlinux 也再次核实。ROOT_HOST_CHECK.json（本地归档） 与子代理的 `build/abi-import-review.json` 分开保留。MODVERSIONS 关闭，静态检查不证明运行时 CRC 兼容或硬件成功。`build/inputs-after-check.txt` 的八项检查为 OK；源码与隔离构建输入没有因此改写。

历史带 U+F00D 后缀的 checksum 文件保留为诊断记录，不当作标准执行入口；使用明确的 ASCII 文件名清单和后续 closure。构建脚本、源码副本、日志、import 明细均在 build 下。

## 硬件副作用与未来验收门槛

WCD_MFD_SOURCE_REVIEW.md（本地归档） 已逐层记录：当前 DT 五项 supply 都指向固定 1.8V rail，reset 为 GPIO64，IRQ 为 TLMM54，外部时钟描述为 LN_BB_CLK2 9.6MHz。Polaris 下游线索支持 GPIO64 的存在，但电气行为仍需真机核实。不能把静态 DT 值当成测得电压或时钟。

MFD probe 会开启供应电源、等待，并将 reset 拉低/拉高各约 20ms；它不是无副作用的 inventory。SLIM core 在 logical-address 查询前就可能执行 probe，所以随后 EPROBE_DEFER 不代表复位没有发生。device-status UP 回调才会建立 regmap、读芯片身份、写内部配置、建立 IRQ 和三个子设备。部分内部写入没有检查返回值，core 对回调错误的传播也有限；单独 driver backlink/insmod=0 不足以验收。

恢复设备实验前应重新完成 artifact review，检查实际 SLIM transport、器件身份/地址和资源前置条件；若允许一次 MFD probe，只加载这两个模块，不同时加载 ASoC codec、SoundWire、GPIO 子驱动或增加声卡后端。验收必须有物理 chip-ID/read 证据、真实子设备注册、完整错误日志和有界保持，失败在第一节点停下，不在同 boot 卸载重试。

本阶段没有设计或执行扬声器功放开关。N16 已发现下游通用 WSA 数量被 Polaris 覆盖为 0；LINEOUT1 hifi 路径及 GPIO31/32 Ultrasound Power 不构成手机扬声器路由证据。不应照抄通用 SDM845 WSA 配置。

## 可维护性边界

构建校验逻辑可复用于其它板：实际 provider closure、严格包成员检查、不可覆盖证据、源码/配置身份。board pin、rail、codec 身份和拓扑必须重新审查。当前脚本固定了本轮 artifact 与冻结内核身份，属于可追溯实验工具，尚不是参数化产品构建系统。
