# N25 fuel-gauge thermistor validity source audit

Date: 2026-10-05. Host source review only. No phone, serial, fastboot, SRAM read, FG register access, module build/load, or firmware write was performed.

## Decision

**HOLD: the sources do not establish enough to read `0x4106` as a safe, non-clearing validity status on the active PMI8998 implementation. Do not use temperature values as valid for charge protection until this is resolved.**

The vendor register header gives a plausible BATT_INFO-relative status map, but the exact FG source reviewed does not establish that BATT_INFO is based at `0x4100`, does not identify that peripheral by type and subtype, and does not document whether reading its status byte has read side effects. A relative register name is not proof of an absolute SPMI target.

## Confirmed source facts

The frozen N25 status-fix driver is pmi8998_fg.c（本地归档）, SHA-256 `cc99e14a6025d30ecc6ea99209349fcd1bdabc90ea7cf2dd9ee49c55bd67ca23`. Its source defines battery temperature parameter offset `0x150` and JEITA threshold offsets `0x162` through `0x165`. The driver obtains its one base from the device-tree `reg` and its property readers add those offsets to that base. With the task-provided node base `0x4000`, these imply the relative accesses `0x4150` and `0x4162`–`0x4165`; this does **not** establish an additional BATT_INFO base.

The current mainline binding [qcom,pmi8998-fg.yaml](https://gitlab.com/sdm845-mainline/linux/-/blob/85f1df2a4ec71d7a91dd95a7a49f889d1595ffa8/Documentation/devicetree/bindings/power/supply/qcom%2Cpmi8998-fg.yaml) allows one `reg` item and does not describe a BATT_INFO child or second resource. The generic [pmi8998.dtsi](https://gitlab.com/sdm845-mainline/linux/-/blob/85f1df2a4ec71d7a91dd95a7a49f889d1595ffa8/arch/arm64/boot/dts/qcom/pmi8998.dtsi) has a `fuel-gauge@4000` node with `reg = <0x4000>` and default `status = "disabled"`; the checked Polaris DTS has no override for this FG node. This is source-tree state only, not a claim about the device's currently booted DTB.

The pinned Lineage source set identifies commit `aa8adfe9bf212c6e93238a86980b4024da4f819a` (`lineage-22.2`); hashes are recorded in `artifacts/N25-CHARGER-PROTECTION-R4-20261005/SHA256SUMS.references`. In lineage-fg-reg.h（本地归档）, `BATT_INFO_BATT_TEMP_STS(chip)` is `batt_info_base + 0x06`. The byte is defined with bit 0 `BATT_TEMP_AVAIL_BIT`, bit 1 `BATT_TEMP_DELTA_BIT`, and bits 4–7 for JEITA hot/cold state. The same header places `BATT_INFO_JEITA_CTLS` at `batt_info_base + 0x61` and defines bit 0 there as `JEITA_STS_CLEAR_BIT`.

These definitions suggest a distinct status byte and a separate clear control, but they do not themselves state the status byte is not read-to-clear. The reviewed lineage-qpnp-fg.c（本地归档） defines peripheral subtype offset `0x05` and values `FG_SOC=0x09`, `FG_BATT=0x0a`, `FG_MEMIF=0x0c`. Its child scan reads the subtype at `base + 0x05` and maps only those three subtypes. No `batt_info_base` assignment or use was found in this source. It does not define or read a FG peripheral type at `base + 0x04`. The `+0x04` type / `+0x05` subtype macros found in the pinned `lineage-smb-reg.h` belong to SMB charger register definitions; they cannot be silently treated as proof of the FG BATT_INFO identity.

The lineage source's revision checks do not close this gap: its FG memory-interface path validates the digital major revision after reading the MEMIF base, while this reviewed source does not first identify a separate BATT_INFO peripheral at `0x4100` and then validate its type/subtype/revision/variant. The currently frozen mainline driver also performs IMA/DMA setup writes during probe, so module insertion is not a read-only way to obtain extra status evidence.

## What is still needed before a status read

An exact pinned primary source or binding must connect the active PMI8998 implementation to a BATT_INFO peripheral at `0x4100`, define the expected type and subtype values at offsets `+0x04/+0x05`, and document the supported revision/variant checks. A primary source must also establish that reading `+0x06` is non-clearing (or describe the clearing behavior and a safe read protocol). The active DTB and loaded-driver identity must match that source. Until then, do not issue `0x4106`, any SRAM/FG_MEMIF access, or `0x4161`/JEITA clear operations.

If the next source-only step is insufficient, the narrow future device observation would be a separately reviewed read-only peripheral-ID snapshot at `0x4104/0x4105` only after source evidence specifies their expected values. It must stop on any read error or mismatch and must not proceed to `0x4106` unless the status byte's non-clearing behavior is documented. This is a proposal boundary, not an executable payload or permission request.

## Result

No code patch or candidate module is proposed because exact absolute mapping and read semantics are not yet sufficient. The N25 temperature/charge-protection path remains blocked at the validity-source gate; the independent OV-only work can continue without enabling FG-based protection.
