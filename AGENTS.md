# Project

Xiaomi Mi MIX 2S / polaris SteamOS ARM64 port

## Current milestone

M1 Linux bring-up

## Hardware

- Xiaomi Mi MIX 2S
- codename: polaris
- Qualcomm Snapdragon 845
- ARM64
- Adreno 630

## Working directory

`C:\polaris-project`

## Current boot strategy

Route A:

```text
Xiaomi ABL
→ Android boot.img
→ Linux kernel + appended Polaris DTB
→ initramfs
```

## Safety rules

- 不执行无计划的 flash/erase/format
- 不执行 EDL
- 不修改 bootloader lock 状态
- 不修改无关分区
- 不使用 `fastboot getvar all`
- 每次写设备前先完成 artifact review
- 一次只测试一个变量

## Development rules

- 少读
- 少猜
- 最小修改
- 有证据再下结论
- Debug 先找第一处失败节点
- 不顺手解决其他问题
