# M0 baseline

## Device identity

- Xiaomi Mi MIX 2S
- codename: `polaris`
- SoC: Qualcomm Snapdragon 845 / SDM845
- architecture: ARM64
- GPU: Adreno 630

## Fastboot facts

Read-only Fastboot results:

- `product=polaris`
- `unlocked=yes`
- `secure=yes`
- `boot=0x4000000` (67108864 bytes / 64 MiB)
- `recovery=0x4000000` (64 MiB)
- `dtbo=0x800000` (8 MiB)
- `vbmeta=0x20000` (128 KiB)
- slot-related getvars unsupported

The layout is strongly supported as traditional non-A/B by the device facts and LineageOS Polaris configuration. It is not based only on unsupported slot getvars.

## Kernel baseline

Binary baseline:

`linux-postmarketos-qcom-sdm845 7.1_rc1-r4`

Source reference:

`https://gitlab.com/sdm845-mainline/linux`

Reproducible source checkout used for M1.0:

- ref: `sdm845-7.1-rc1-r0`
- commit: `85f1df2a4ec71d7a91dd95a7a49f889d1595ffa8`
- local path: `src/sdm845-mainline-linux`

The binary package's exact source/config commit is not recoverable from package metadata alone and is therefore not claimed to be identical to this checkout.

## Polaris DTB

- DTS: `arch/arm64/boot/dts/qcom/sdm845-xiaomi-polaris.dts`
- DTB target: `sdm845-xiaomi-polaris.dtb`
- package path: `/boot/dtbs/qcom/sdm845-xiaomi-polaris.dtb`
- append target from historical deviceinfo: `qcom/sdm845-xiaomi-polaris`

## Preferred boot route

Route A:

```text
Xiaomi ABL
→ Android boot.img
→ gzipped Linux kernel + appended Polaris DTB
→ initramfs
→ shell
```

U-Boot, EDK2, systemd-boot and `linux.efi` are not part of the first M1 route.

## Historical boot parameters

From the historical Polaris deviceinfo:

- `base=0x00000000`
- `kernel_offset=0x00008000`
- `ramdisk_offset=0x01000000`
- `second_offset=0x00000000`
- `tags_offset=0x00000100`
- `pagesize=4096`
- cmdline: `console=null PMOS_NO_OUTPUT_REDIRECT`
- `append_dtb=true`
- `generate_bootimg=true`

Boot image header version: 1 is the accepted M1 baseline, based on the LineageOS Xiaomi SDM845 common BoardConfig. This is not derived from the historical postmarketOS deviceinfo alone.

Build safety limit for the first artifact: `67092480` bytes. The physical partition is `67108864` bytes.

## Main unresolved items

- boot image header version for the M1 artifact
- exact current postmarketOS tooling compatibility
- behavior of `secure=yes` for a test boot image
- DTBO interaction with an appended DTB
- first usable shell/debug channel

## Sources

- Historical Polaris deviceinfo: https://gitlab.com/postmarketOS/pmaports/-/raw/25ae831c683a7ba778e0f56170505da76a1d3e74/device/testing/device-xiaomi-polaris/deviceinfo
- Current kernel package: https://example.invalid/redacted
- Current package contents: https://example.invalid/redacted
- Kernel source: https://gitlab.com/sdm845-mainline/linux
- LineageOS Polaris BoardConfig: https://raw.githubusercontent.com/LineageOS/android_device_xiaomi_polaris/lineage-23.2/BoardConfig.mk
- postmarketOS deviceinfo reference: https://example.invalid/redacted
