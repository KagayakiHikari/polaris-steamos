# Polaris 原生 ARM64 Linux 游戏移植

[English](README.md) · 简体中文

以 Xiaomi Mi MIX 2S（polaris / Snapdragon 845）作为首个参考设备，构建原生 Linux 游戏环境。最终目标为 Gamescope、x86_64 转译、Steam 和 Proton。Steam 大屏、Steam Input 和 Proton 游戏仍待真机验收。

## 从哪里开始

- [当前验收基线](docs/CURRENT_BASELINE.md)：查询已验收能力和范围；历史报告中的“下一步”仅代表当时状态。
- [证据索引](docs/PROJECT_EVIDENCE_INDEX.md)：定位实验、失败记录和冻结 artifact。
- [移植架构与维护约定](docs/PORTING_ARCHITECTURE.md)：新增设备、依赖验收、构建与证据管理。
- [Polaris 参考配置](boards/polaris/profile.json)：描述硬件及已知入口，当前仅为声明式参考，旧脚本尚未自动消费它。
- [N37 Steam 启动诊断](docs/N37_STEAM_R15_R16_BISECT_RESULTS_20261106.md)：当前主线的 USB 失联排查。

## 操作边界

遵守 [AGENTS.md](AGENTS.md)。默认 RAM-only、只读 NFS root、临时文件写入 `/run`。先冻结、审查、测量，再只改变一个变量；出现第一处失败就停止向下加载。flash、erase、format、EDL、分区及 bootloader 状态修改不属于默认授权。

历史包含持久化操作，不能把“本轮 RAM-only”推广为“整个项目从未写过设备”。早期实验通过字节快照、差异和 SHA-256 留痕。

阶段报告维护在 `docs/`，原始实验工件保存在本地归档。公开文件的范围和复现所用的源码版本见 [发布说明](PUBLICATION.zh-CN.md)。

## 许可

项目自写内容采用 [MIT](LICENSE)。[Linux 内核差异](kernel/COPYING)和 [Gamescope 差异](gamescope/LICENSE)沿用各自的上游许可。
