# Future charger JEITA observation proposal (documentation only)

This is a source-backed proposal for a later read-only SMB2 observation. It is not implemented in R5 and should not be combined with the one-token overvoltage fix in the same source review.

R4 observed `JEITA_EN_CFG=0x1f`, which has hardware hard-limit enable bit 4 and four soft hot/cold current/float compensation enables in bits 3:0 set. That byte alone does not establish active compensation values. The pinned OEM register header defines the following named SMB2 fields relative to the charger CHGR base:

| Register | Offset | Source-defined content |
|---|---:|---|
| `JEITA_EN_CFG` | `+0x90` | Hardware hard-limit enable and four hot/cold soft-limit CCC/FV enable bits. |
| `JEITA_FVCOMP_CFG` | `+0x91` | Full 8-bit FV compensation code. OEM parameter metadata describes 7,500µV/count, range 0–472,500µV. |
| `JEITA_CCCOMP_CFG` | `+0x92` | Full 8-bit charge-current compensation code. OEM metadata describes 25,000µA/count, range 0–3,000,000µA. |
| `BATTERY_CHARGER_STATUS_3` | `+0x09` | Full 8-bit post-JEITA float-voltage code. |
| `BATTERY_CHARGER_STATUS_4` | `+0x0a` | Full 8-bit post-JEITA charge-current code. |
| `BATTERY_CHARGER_STATUS_2` | `+0x07` | Battery hot/cold soft-limit and too-hot/too-cold status in low four bits, plus input-current-limited and charger error flags in upper bits. Already read by R4. |

The exact current source R4 uses SMB2 register definitions without block offset for CHGR registers, so a future read should use `chip->base + offset` for the fields above. Do not use SMB5 or copy OEM `CHGR_BASE` as a literal into this source. Keep reads fixed to these named fields and reject arbitrary register selection. Raw codes and return status should be reported together; interpret converted values only under the pinned OEM parameter metadata, and distinguish programmed compensation from post-JEITA outputs. Preserve error details and do not hide partial snapshots.

This observation would not prove that temperature sensing is valid, that the current pack profile matches Polaris battery curves, or that the analog JEITA/hard cutoff circuitry functions under a fault. It also would not observe FG SRAM hard/soft temperature thresholds. It cannot by itself qualify automatic hardware-control restoration or safe charging. No control writes, JEITA toggles, fault injection, IRQ/clear reads, or enable path belong in this observer.

Source provenance: pinned LineageOS Xiaomi SDM845 kernel commit `aa8adfe9bf212c6e93238a86980b4024da4f819a`, copies of `lineage-smb-reg.h`, `lineage-qpnp-smb2.c`, and `lineage-smb-lib.c` in R4 `references/`, with hashes in R4 `SHA256SUMS.references`; primary register source is pinned Linux commit `bfbb96324a4a8dfd44c88f64e4e0ef8ea4ab128b` in the same reference bundle.
