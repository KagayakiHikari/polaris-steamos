# R4 snapshot interpretation and FG follow-up analysis

Date: 2026-10-05
Scope: host-only source review plus parent-supplied readback. No phone, serial, fastboot, or NFS access by this audit. This file is analysis only; frozen R4 source, KO, payload, and review artifacts were not changed.

## R4 device snapshot

Parent reports one successful read-only R4 probe after boot identity `00000000-0000-4000-8000-000000000024`, using the exact same image. Probe RC was 0 and setter parameter `N` was not used. Raw values were CFG2 `c3`, command `00`, FV/FCC/PRE `79/28/06`; WD_CFG `00`, SNARL_BARK_BITE_WD_CFG `0c`, STATUS_1 `46`, STATUS_2 `80`, JEITA_EN `1f`; POWER_PATH `95`, ICL `14`, APSD `11`, APSD result `01`. These are one observed boot only; they do not prove general reboot restoration behavior.

| Readback | Source-defined interpretation | Implication and limit |
|---|---|---|
| CHGR_CFG2 `0xc3` | `CHARGER_INHIBIT` bit 0 is set; charge-enable source bit 7, polarity bit 6, and auto-recharge bit 2 are also set. | The hardware inhibit bit is asserted. The value matches the reported restored original hardware source for this boot. It does not prove that a future boot will restore this state. |
| CHARGING_ENABLE_CMD `0x00` | Enable command bit 0 is clear. | Software command is disabled. Together with CFG2 it remains inhibited. |
| FV `0x79` | With the upstream relation `code = (µV - 3,487,500) / 7,500 + 1`, code 121 corresponds to 4,387,500µV. | This is the programmed charger float ceiling, below the listed OEM profiles’ 4.4V nominal max. It is not a measured battery voltage or proof of selected profile. |
| FCC `0x28` | Upstream PMI8998 scale is 25,000µA/count; 40 counts/A. | 1,000,000µA (1.0A) configured fast-charge current. The shipped mainline init itself caps FCC at 1A. |
| PRE `0x06` | Same 25,000µA/count scale. | 150,000µA (150mA) pre-charge setting. |
| WD_CFG `0x00` | Timer enable (bit 0), enable-on-plugin (bit 1), bark/bite interrupt enables, and watchdog-trigger policy fields are all clear. | Charger watchdog timer is not enabled by this register state. Do not rely on charger watchdog pet/fault shutdown as a fail-safe with this observed configuration. |
| SNARL/BARK/BITE_WD_CFG `0x0c` | Snarl timeout bits 6:4 = 0, bark timeout bits 3:2 = `3`, bite timeout bits 1:0 = 0; bite-disable-charging bit 7 = 0. | Timeout fields alone do not make watchdog protection active while WD_CFG timer enable is clear. Do not infer actual recovery action from this byte. |
| STATUS_1 `0x46` | CC soft-terminate bit 6 set; step status bits 5:3 = `001`; charger state bits 2:0 = `110` (`INHIBIT_CHARGE` in the pinned driver enum). | Runtime status agrees with charge inhibition. The step-state code is reported raw because no active step-charging policy was established. |
| STATUS_2 `0x80` | Input-current-limited bit 7 set; charger errors soft-expire, battery-overvoltage, and termination-missing bits 6:4 clear; battery-temperature status bits 3:0 clear. | The input limit is active and this status sample reports no charger thermal-state bits. It does not show that thermistor telemetry is valid or that thermal cutoffs are configured correctly. |
| JEITA_EN `0x1f` | Hard-limit enable bit 4 and all four hot/cold soft-limit CCC/FV bits 3:0 are set. | All five hardware JEITA enables are present. This is configuration-state evidence only; threshold values, valid thermistor path, and actual cutoff behavior remain unproven. |
| POWER_PATH `0x95` | Input soft-start done bit 7, USB selected bit 4, valid input source bit 0 set; USB suspend bit 6 clear. | USB input is selected and marked valid in this snapshot. Bits 2:1 are power-path code `2`; this audit does not assign an undocumented meaning. |
| ICL `0x14` | Raw value 20 × 25,000µA. | 500,000µA USB input-current limit. STATUS_2 bit 7 independently indicates limiting. |
| APSD `0x11`, result `0x01` | Result bit 0 is SDP charger; APSD status bit 7 is clear in raw `0x11`. | Result register identifies SDP. The status byte’s other bits are not assigned here; do not infer APSD-complete semantics from this sparse snapshot. |

Primary register definitions and upstream behavior are in the pinned Linux source `bfbb96324a4a8dfd44c88f64e4e0ef8ea4ab128b` copied to R4 `references/qcom_pmi8998_charger-bfbb96324a4a8dfd44c88f64e4e0ef8ea4ab128b.c`. The OEM field metadata and JEITA compensation registers are in the pinned LineageOS tree `aa8adfe9bf212c6e93238a86980b4024da4f819a`, copies under R4 `references/`. The hashes are recorded in R4 `SHA256SUMS.references` and `SOURCE_REFERENCES.json`.

## Interpreting JEITA and current temperature properties

R4 reports JEITA_EN `0x1f`; OEM definitions put hot/cold float compensation in CHGR `base+0x91` (`JEITA_FVCOMP_CFG`) and hot/cold current compensation in `base+0x92` (`JEITA_CCCOMP_CFG`). Battery charger status 3 and 4 at `base+0x09/+0x0a` expose post-JEITA FV and current codes. R4 did not snapshot those four fields. A full charger compensation observation would require those named, source-backed read-only registers; it should remain a charger-only follow-up so the FG and charger candidates are not combined into one device boot. Raw enable bits do not say what the currently loaded compensation values are.

Parent reports the same R4 boot already read these standard FG properties successfully (all reads RC 0): `present=1`, `technology=Li-ion`, `temp=380`, `temp_min=0`, `temp_max=600`, `temp_alert_min=100`, `temp_alert_max=450` (power-supply temperature units are tenths of a degree Celsius). Thus current reported temperature is 38.0°C and the reported thresholds are 0°C, 10°C, 45°C, and 60°C. Polaris P0 source instead declares `<0 15 45 60>` for FG JEITA thresholds; because the active boot DT/profile was not proven to be that OEM node and the readback differs at the lower alert threshold, treat the live properties as measurements and do not substitute the OEM values. There is no need for another FG candidate just to read those properties.

Important distinction: the current patched `pmi8998_fg.c` computes temperature from its SRAM BATT_TEMP parameter at `0x150` and exposes threshold properties by reading offsets `0x162..0x165` from its `chip->base`. Its threshold conversion uses integer division (`((5 * raw) / 10 - 30) * 10`), so half-degree raw resolution is rounded down to whole degrees Celsius. Those four property values are not the separate hard/soft JEITA thresholds staged by the OEM FG driver in SRAM address `0x454`, offsets 0–3. The OEM source defaults for those separate values are soft-cold 10°C, soft-hot 40°C, hard-cold 5°C, hard-hot 45°C if no DT override; these are not evidence of the live M1 SRAM contents.

## FG binding/base and read boundaries

The currently used patched file is exactly `artifacts/N25-FG-STATUS-R1-20261005/source/pmi8998_fg.c`. Its probe obtains `chip->base` from the first `reg` cell in the FG node and performs accesses as `chip->base + offset`. The N6-B4 PMI8998 FG binding example uses `reg = <0x4000>` for `fuel-gauge@4000`; the actual running DT value should be recorded from the deployed DT before adding any new direct transaction. With this base, the patched driver's current reported battery temperature read at offset `0x150` is absolute `0x4150`, and its threshold reads are `0x4162..0x4165`.

The pinned OEM register map expresses `BATT_INFO_BATT_TEMP_STS` as `batt_info_base + 0x06`, temperature as `batt_info_base + 0x50/+0x51`, and JEITA thresholds as `batt_info_base + 0x62..0x65`. The OEM BATT_INFO window is distinct from the FG node base. Its exact running base is not emitted in captured R4 evidence; the mainline FG binding and patched driver use FG node base `0x4000`. The OEM BATT_INFO offset scheme matches the patched driver's raw-temp and threshold addresses if `batt_info_base` is `0x4100`; under that conditional mapping, the validity byte is absolute `0x4106` (FG offset `0x106`), raw temperature is `0x4150`, and threshold bytes are `0x4162..0x4165`. Verify the exact deployed PMI8998 variant mapping before any direct access. Do not use `base+0x06` for BATT_INFO status; that would be the wrong window. The OEM status byte defines availability at bit 0, temperature-delta at bit 1, and too-hot/hot/cold/too-cold status at bits 7:4. Its source does not make it a clear-on-read register. Exclude the neighboring JEITA control/clear register at `batt_info_base+0x61` (absolute `0x4161`) from any read.

The current patched mainline FG module does not expose BATT_TEMP_AVAIL or the FG JEITA state bits, and it does not expose `RESISTANCE_ID`/pack ID. OEM FG source gets pack ID from SRAM address `0x594`, offset 1, one byte, and ID information from address `0x594`, offset 3, one byte; it validates ID status before using the value and uses the ID-bias field to convert it to resistance. Reading those values through FG SRAM is not an ordinary regmap read: the OEM driver uses the FG memory interface/IACS transaction path, with interface-control/address/data accesses. Do not invent a raw address/read or treat a one-byte ID code as ohms.

## Smallest FG-only follow-up candidate

Thresholds and the current temperature are already available from the standard FG power-supply properties, so a candidate devoted only to rereading those is unnecessary. The remaining smallest useful FG-only observation is a fixed-format, read-only snapshot that:

1. Confirms the running power-supply driver identity, DT compatible and FG base/resource before touching registers.
2. Reads the non-clear `BATT_INFO_BATT_TEMP_STS` byte at absolute `0x4106` (conditional on confirming base `0x4000` and the deployed variant) and logs the full byte, availability/error, and hot/cold flags.
3. Reports the already available `temp` and four threshold properties with their read errors, along with the direct status byte, so a stale/unavailable temperature cannot be mistaken for a valid 38°C sample.
4. Adds pack ID only through an explicitly reviewed copy of the existing PMI8998 FG SRAM read sequence for address `0x594` offsets 1 and 3, reports transaction failures and ID-valid state, and applies the exact OEM bias conversion. Because the SRAM reader writes FG_MEMIF interface registers to conduct a memory read, this item needs its own source-level side-effect audit; do not substitute arbitrary regmap access.
5. Does not read `BATT_INFO_JEITA_CTLS` (`+0x61`), IRQ/clear/latch registers, or any unreviewed addresses, and contains no charger or JEITA control writes.

For a charging protection contract, the observation also eventually needs the active FG SRAM JEITA threshold words from address `0x454` offsets 0–3, because the currently reported BATT_INFO threshold properties do not establish those separate hard/soft guardrails. This should be considered only after the limited validity/identity reader and OEM SRAM transaction path receive source review. A successful static or read-only observation still cannot prove analog thermistor accuracy or cutoff behavior.

## Limits

These readings do not show a safe-charge hardware pass. In this boot the charger is inhibited; WD_CFG indicates its charger watchdog timer is disabled; FG thermistor availability was not directly observed; and FG hard/soft SRAM JEITA thresholds, pack ID, and the actual profile selection have not been matched to the current device. The charger JEITA bitmask being fully enabled is encouraging configuration evidence but insufficient to authorize general charging or restoration of automatic hardware control.

## Source provenance

- Primary PMI8998 SMB2 source: Linux commit [`bfbb96324a4a8dfd44c88f64e4e0ef8ea4ab128b`](https://gbmc.googlesource.com/linux/+/bfbb96324a4a8dfd44c88f64e4e0ef8ea4ab128b/drivers/power/supply/qcom_pmi8998_charger.c); source copy hash is in R4 `SHA256SUMS.references`.
- OEM implementation and Polaris config: LineageOS Xiaomi SDM845 kernel commit [`aa8adfe9bf212c6e93238a86980b4024da4f819a`](https://github.com/LineageOS/android_kernel_xiaomi_sdm845/tree/aa8adfe9bf212c6e93238a86980b4024da4f819a); relevant SMB2, shared SMB, FG register/driver, Polaris DTS, and battery profile copies are in R4 `references/` with hashes.
- Patched current FG driver: `artifacts/N25-FG-STATUS-R1-20261005/source/pmi8998_fg.c`; exact source used by the already reported FG module and present under that candidate’s source directory.
- R4 exact device readback and RC0 are parent-provided evidence, not re-collected by this audit.
