# N25 thermistor validity and failure backstop follow-up — 2026-10-05

Scope: pinned-source audit only. No device, serial, fastboot, register read, module build/load, or hardware write. Existing frozen artifacts remain unchanged.

## Generation correction and address evidence

The earlier validity audit used `lineage-qpnp-fg.c`, the legacy driver. The pinned Polaris implementation is `qpnp-fg-gen3.c` at Lineage commit `aa8adfe9bf212c6e93238a86980b4024da4f819a`. That source defines `PERPH_SUBTYPE_REG = 0x05`, `FG_BATT_SOC_PMI8998 = 0x10`, `FG_BATT_INFO_PMI8998 = 0x11`, and `FG_MEM_INFO_PMI8998 = 0x0D` (around source lines 2240–2246). This supplies the expected PMI8998 BATT_INFO subtype, correcting the older-driver gap.

The same commit's `pmi8998.dtsi` defines the Gen3 FG node and its `qcom,fg-batt-info@4100` child as enabled with `reg = <0x4100 0x100>` (around lines 2450–2528). The pinned `fg-reg.h` maps `BATT_INFO_BATT_TEMP_STS` to `batt_info_base + 0x06`; it maps temperature bytes to `+0x50/+0x51` and defines availability at bit 0, temperature-delta at bit 1, and JEITA hot/cold status in bits 4–7 (around lines 967–979, 1063–1074). Combined with the DTS, the source-defined candidate address is `0x4106`.

The Gen3 `fg_get_battery_temp()` reads the two temperature bytes and converts them to deci-degrees C, but the function does not check BATT_TEMP_AVAIL. The Gen3 source has no reference to `BATT_INFO_BATT_TEMP_STS`; therefore its presence in the register header does not establish how unavailable/stale sensor data is handled by that driver or hardware.

## Read boundary and decision

The source evidence now connects the PMI8998 Gen3 BATT_INFO child at `0x4100`, expected subtype `0x11`, and the validity bit layout. It still does not document whether reading status offset `+0x06` is side-effect-free/read-to-clear, nor does the driver use that status to gate temperature. Do not read `0x4106` or treat the reported FG temperature as charge-protection-valid until a pinned primary source establishes read semantics and the deployed DT/driver identity is matched. Do not access `0x4161` or perform any JEITA clear/control transaction.

The R6 charger observer `qcom_smbx.c` only reads inherited charger state during probe. It does not implement OEM JEITA votes/workers or dynamically program compensation. The R6 snapshots (`JEITA_EN_CFG=0x1f`, `FVCOMP=0x28`, `CCCOMP=0x02`, `STATUS3=0x79`, `STATUS4=0x28`) remain observations of one boot, not proof of threshold response or thermistor fault response. The prior R4 snapshot has watchdog enable clear (`WD_CFG=0x00`), so the charger watchdog cannot be claimed as an independent failure backstop from current evidence.

## Smallest next steps and remaining gates

1. Keep the FG validity gate closed until a primary register source or implementation documentation resolves status-read side effects; then match the running DTB and loaded FG driver before any proposed status observation. The pinned source set alone does not close this last gate.
2. Keep the existing hardware-controlled charging ownership and reserve/bypass interface unchanged. No automatic 99% policy, ownership transfer, source restore, or hardware write is authorized by this audit.
3. Treat the independent failure contract as open: observed charger watchdog is disabled, process-local close/exit handling cannot cover hard process death, and thermal/fault cutoff response has not been demonstrated. Close it only with a separately reviewed, source-backed hardware failure path and a reviewed lifecycle contract; do not infer independence from JEITA enable bits or the service's normal exit path.

Primary pinned sources: [Gen3 FG driver](https://github.com/LineageOS/android_kernel_xiaomi_sdm845/blob/aa8adfe9bf212c6e93238a86980b4024da4f819a/drivers/power/supply/qcom/qpnp-fg-gen3.c), [FG register definitions](https://github.com/LineageOS/android_kernel_xiaomi_sdm845/blob/aa8adfe9bf212c6e93238a86980b4024da4f819a/drivers/power/supply/qcom/fg-reg.h), and [PMI8998 device tree](https://github.com/LineageOS/android_kernel_xiaomi_sdm845/blob/aa8adfe9bf212c6e93238a86980b4024da4f819a/arch/arm64/boot/dts/qcom/pmi8998.dtsi). These establish the pinned source configuration, not the currently deployed DTB or live driver identity.
