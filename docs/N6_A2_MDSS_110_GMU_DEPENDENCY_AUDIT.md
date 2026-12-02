# N6-A2 — MDSS `-110` / GMU Probe-Dependency Audit

Date: 2026-09-26 (Asia/Shanghai)  
Scope: host-only source, frozen config, DTS, local Git history, and the already-recorded N6-A runtime evidence. No live-device or serial access.

## Result

**N6-A2 COMPLETE — MDSS `-110` ROOT-CAUSE PATH LOCALIZED**

The strongest source-to-log match is the **platform power-domain attach path**, before `msm_mdss`'s own `mdss_probe()` is called:

```text
platform_probe()
  → dev_pm_domain_attach()
  → genpd_dev_pm_attach()
  → __genpd_dev_pm_attach()
  → genpd_get_from_provider() cannot resolve the MDSS domain yet
  → driver_deferred_probe_check_state(base_dev)
  → deferred-probe timeout warning + -ETIMEDOUT (-110)
  → platform_probe returns before drv->probe()
  → driver core prints “probe with driver msm-mdss failed with error -110”
```

Polaris DTS declares `power-domains = <&dispcc MDSS_GDSC>` on the MDSS node. This localizes the error path to attaching that domain/provider. It does **not** prove why the provider lookup remained deferred until timeout (registration/order/state at the exact instant remains unobserved).

This is earlier than MDSS's reset/resource/ICC/clock/IRQ initialization and earlier than MDSS child population, DPU component-master registration, DSI/PHY/panel attachment, GPU component binding, or ZAP firmware request. Thus those later paths do not directly explain this logged `-110`.

## 1. Execution summary

- Confirmed frozen source HEAD: `85f1df2a4ec71d7a91dd95a7a49f889d1595ffa8`; it matches the requested commit. Worktree was clean.
- Read N6-A's existing bounded evidence from `docs/N6_A_DISPLAY_GPU_READONLY_INVENTORY.md`; did not recapture device logs.
- Audited the exact driver-core/platform/GenPD path, MSM component construction, DSI/panel and GPU/GMU/ZAP source, Polaris/SDM845 DTS, frozen `.config`, and local Git history.
- Created this report and updated the project evidence index.
- No kernel/DTS/firmware/rootfs/image changes and no build.

## 2. Exact MDSS driver/probe path

| Item | Frozen-source finding |
|---|---|
| Runtime node | `/soc@0/display-subsystem@ae00000` (`ae00000.display-subsystem`) |
| Compatible | `qcom,sdm845-mdss` |
| DTS | `arch/arm64/boot/dts/qcom/sdm845.dtsi`; Polaris enables `&mdss` in `arch/arm64/boot/dts/qcom/sdm845-xiaomi-polaris.dts` |
| Driver | `drivers/gpu/drm/msm/msm_mdss.c`, platform driver `msm-mdss`, callback `mdss_probe()` |
| Platform pre-probe | `drivers/base/platform.c:1392-1426`; `platform_probe()` first applies clock defaults, then attaches the power domain at lines 1408-1418, and only calls `drv->probe()` if attach succeeded |
| MDSS callback | `drivers/gpu/drm/msm/msm_mdss.c:515-542`; `mdss_probe()` first calls `msm_mdss_init()`, then `of_platform_populate()` to create DPU/DSI children |
| DRM master | DPU child later calls `msm_drv_probe()`; its component master is registered only after the MDSS parent successfully populated children |

Because the GenPD attach occurs before `drv->probe()`, the exact logged failure is not evidence that `msm_mdss_init()` reached reset, interconnect, clock, IRQ, or runtime-PM setup. On the localized path, `mdss_probe()` and child population are not reached for that attempt.

## 3. `-110` return-path analysis

N6-A recorded, in order, `deferred probe timeout, ignoring dependency` on the MDSS device at `10.725772`, then the driver-core `probe with driver msm-mdss failed with error -110` at `10.725835`. The wording is emitted by `drivers/base/dd.c:285-298`: after the deferred-probe timeout expires, `driver_deferred_probe_check_state()` returns `-ETIMEDOUT` and logs that exact warning.

| Call path | Source location | Condition | Timeout source / relevance |
|---|---|---|---|
| `platform_probe → dev_pm_domain_attach → genpd_dev_pm_attach → __genpd_dev_pm_attach → driver_deferred_probe_check_state` | `drivers/base/platform.c:1408-1418`; `drivers/base/power/common.c:84-119`; `drivers/pmdomain/core.c:3187-3208`; `drivers/base/dd.c:285-298` | Provider lookup via `genpd_get_from_provider()` returns an error; after the deferred-probe timeout, helper converts the deferral to `-ETIMEDOUT` | **Strong match.** MDSS DTS has `&dispcc MDSS_GDSC`; exact warning and following `-110` match this return propagation. The provider's transient state at timeout is not captured. |
| IOMMU firmware-spec initialization | `drivers/iommu/iommu.c:3044-3052` | IOMMU fwnode has no registered provider when `iommu_fwspec_init()` runs after the global deferred timeout | Same helper can emit the warning, but N6-A recorded MDSS IOMMU group assignment much earlier (`0.166947`), making this less likely for the later MDSS failure. |
| MDSS callback internals | `drivers/gpu/drm/msm/msm_mdss.c:355-378, 411-470` | Reset, ICC path, bulk clocks, IRQ, or IRQ-domain helper returns its own error | These paths are **after** platform power-domain attach. No internal helper is shown returning `-ETIMEDOUT` from the bounded log. The log does not establish that this callback ran. |
| DRM component bind / DPU / DSI / panel / GPU / GMU | `msm_drv.c`, DPU/DSI and Adreno sources | A required component fails or defers during master binding | Downstream of MDSS child population and cannot directly account for the earlier parent probe error. |

The generic `probe with driver ... failed` line is printed by `call_driver_probe()` in `drivers/base/dd.c:624-650` for the error returned by the platform bus probe callback. In this case `platform_probe()` can return the GenPD attach error before invoking the actual MSM MDSS callback. This resolves the earlier ambiguity about whether `msm_mdss_init()` had run: the warning-to-return chain points to pre-callback attach.

## 4. Component dependencies

`drivers/gpu/drm/msm/msm_drv.c:913-955` walks endpoints on the DPU/master node and adds available remote endpoint parents as components. `add_gpu_components()` at `1018-1032` also adds the available Adreno node when MSM GPU components are enabled. The DRM bind path calls `component_bind_all()` (or the GPU-specific bind) at `154-160`, then initializes KMS and only then calls `drm_dev_register()` at `166-174`.

| Expected component / role | DTS relationship | Driver / registration path | Required for master bind? | N6-A live evidence |
|---|---|---|---|---|
| DPU/KMS master | `mdss_mdp` child of MDSS | `drivers/gpu/drm/msm/disp/dpu1/dpu_kms.c`, `dpu_dev_probe()`; calls `msm_drv_probe()` | Master device itself | Not instantiated/bound because MDSS parent failed before `of_platform_populate()` |
| DSI0 interface component | DPU output graph links to `mdss_dsi0` | `drivers/gpu/drm/msm/dsi/dsi.c` platform/DRM component path | Added when available remote endpoint is found in graph | No MIPI-DSI device visible; parent failure explains absence |
| Adreno GPU component | `&gpu`, compatible `qcom,adreno-630.2` | `drivers/gpu/drm/msm/adreno/adreno_gpu.c` and `msm_drv.c:add_gpu_components()` | Included when available and GPU components are enabled; component binding precedes KMS registration | Platform `adreno` driver was bound; DRM/render success not proven |
| Panel | DSI0 child `jdi,fhd-nt35596s`, attached through MIPI-DSI host | `drivers/gpu/drm/panel/panel-novatek-nt35596s.c` | Not separately added by `add_mdp_components()` as a DPU output component; it is discovered/attached on the DSI host path | No DSI host/panel binding observed |
| DP/other display outputs | DPU graph ports in common SDM845 DTS; only available remote parents are added | Corresponding output drivers if enabled/connected | Only graph-connected, available endpoints enter the match | No live evidence of such component binding; not needed to explain pre-probe MDSS timeout |

No inference is made that a component's DT node merely being present means its driver is bound or the DRM master completed binding.

## 5. DSI/panel dependency chain

The intended Polaris path is structurally connected in frozen DTS:

```text
DPU port 1 endpoint
  ↔ DSI0 input endpoint (remote-endpoint)
DSI0 output endpoint
  ↔ JDI panel input endpoint (remote-endpoint)
DSI0 phys → SDM845 10-nm DSI PHY
```

- DSI0 is `qcom,sdm845-dsi-ctrl` / `qcom,mdss-dsi-ctrl`; its common DTS default is disabled, overridden to `okay` by Polaris.
- DSI0 uses DISP_CC byte/byte-interface/pixel/escape/AHB/AXI clocks, assigns byte/pixel PLL parents from DSI0 PHY, has RPMh CX power domain, `phys = <&mdss_dsi0_phy>`, and `refgen-supply`; Polaris adds `vdda-supply`.
- PHY is `qcom,dsi-phy-10nm`; common DTS default disabled, Polaris sets it `okay`; it uses DISP_CC AHB and RPMh CXO reference clocks, and Polaris supplies its PLL rail.
- Panel compatible `jdi,fhd-nt35596s` matches the built-in Novatek NT35596S driver. It declares reset GPIO TLMM6 (active low), 1.8-V `vddio`, LAB/IBB positive/negative rails, WLED backlight, and active/sleep pinctrl states.
- The source graph has reciprocal DSI0↔panel endpoints and DPU↔DSI0 links; no dangling endpoint was found in the intended primary path. The bounded static inspection found no unresolved referenced phandle. This is structural DTS evidence only, not proof of live electrical sequencing or panel operation.
- DSI1 is disabled in the Polaris route and is not the selected panel path.

The DSI/PHY/panel chain is **structurally complete in DTS**, but not live-bound. It is downstream from MDSS's failed platform attach/probe and is not the source of the current `-110` path.

## 6. GMU relevance

- A630 uses the A6xx GMU implementation in `drivers/gpu/drm/msm/adreno/a6xx_gmu.c`; the GPU node references it with `qcom,gmu`. The relevant GMU compatible is `qcom,adreno-gmu` (from the SDM845 GMU node in `sdm845.dtsi`).
- The GMU is initialized internally by the Adreno GPU code: `a6xx_gpu.c:2637-2688` resolves the phandle and calls `a6xx_gmu_init()`; `a6xx_gmu.c:2232+` obtains the GMU platform device and configures its DMA, clocks, memory, and power-domain association. A separate GMU `driver` symlink is therefore not required evidence of a missing standalone GMU driver.
- There is no separate `CONFIG_ADRENO_GMU` option in this tree. The relevant implementation is built under `CONFIG_DRM_MSM=y` and the A6xx code; `CONFIG_DRM_MSM_GPU_STATE` is unrelated to basic GMU driver selection.
- The GMU setup can affect Adreno GPU component initialization and therefore the later DRM master bind/render route. However, MDSS's platform GenPD attach precedes child population and DRM component binding.

**GMU relevance to current `-110`: UNLIKELY.** No direct source dependency connects GMU initialization to the MDSS GenPD attach error. GMU remains relevant to eventual GPU/DRM completion, not this first parent error.

## 7. A630 firmware relevance

- Polaris DT selects `qcom/sdm845/Xiaomi/polaris/a630_zap.mbn` under the GPU `zap-shader` node.
- `drivers/gpu/drm/msm/adreno/adreno_gpu.c:48-101` reads that property and calls `request_firmware_direct()` at line 78. A request failure propagates its actual firmware error through `adreno_zap_shader_load()`.
- A6xx calls ZAP initialization from GPU hardware initialization (`a6xx_gpu.c:1562-1589`), after the Adreno GPU component has been constructed/bound, not from MDSS's parent power-domain attach.
- A missing file can fail the relevant GPU hardware-init path with the request error (commonly a not-found error), but this source path does not generate the earlier MDSS GenPD `-110`.

**The absent `a630_zap.mbn` does not directly explain the MDSS `-110`: NO.** It remains a separate, unresolved requirement/risk for full GPU initialization. N6-A did not prove the firmware request was issued or failed.

## 8. Frozen config audit

Frozen `.config` SHA-256: `e0bf575f0f126cc7362db62477ded7ff5d0024a876791db49a2e94a107add678`.

| Config | Frozen value | Dependency / risk |
|---|---|---|
| `CONFIG_DRM`, `CONFIG_DRM_MSM`, `CONFIG_DRM_MSM_DPU`, `CONFIG_DRM_MSM_DSI` | `y` | DRM, MSM KMS, DPU, DSI code built in; not disabled |
| `CONFIG_DRM_MSM_DSI_10NM_PHY` | `y` | Required 10-nm SDM845 PHY implementation built in |
| `CONFIG_DRM_PANEL_NOVATEK_NT35596S` | `y` | Intended panel driver built in |
| `CONFIG_COMMON_CLK_QCOM`, `CONFIG_SDM_GCC_845`, `CONFIG_SDM_DISPCC_845` | `y` | Qualcomm GCC and SDM845 display clock provider code enabled |
| `CONFIG_QCOM_GDSC`, `CONFIG_PM_GENERIC_DOMAINS`, `CONFIG_PM_GENERIC_DOMAINS_OF` | `y` | GenPD/GDSC implementation enabled; does not itself prove MDSS domain provider was registered before attach |
| `CONFIG_QCOM_RPMH`, `CONFIG_QCOM_RPMHPD` | `y` | RPMh and RPMh power-domain providers enabled |
| `CONFIG_INTERCONNECT`, `CONFIG_INTERCONNECT_QCOM`, `CONFIG_INTERCONNECT_QCOM_SDM845` | `y` | ICC framework and SDM845 provider enabled |
| `CONFIG_ARM_SMMU` | `y` | Qualcomm IOMMU path enabled; N6-A recorded MDSS IOMMU group assignment before timeout |
| `CONFIG_REGULATOR`, `CONFIG_RESET_CONTROLLER`, `CONFIG_QCOM_SCM`, `CONFIG_FW_LOADER` | `y` | Relevant supply/reset/secure-firmware infrastructure present |
| `CONFIG_DYNAMIC_DEBUG`, `CONFIG_DYNAMIC_DEBUG_CORE` | **not set** | Kernel command-line `dyndbg=` cannot enable the needed compiled-in debug callsites; a simple cmdline-only GenPD trace is not available on this frozen image |

All directly relevant display/controller/panel options inspected are built in; no obvious config-disabled explanation was found. The failed power-domain lookup remains a runtime/provider-order question, not an absent GenPD config option.

## 9. DTS audit

| Node | Frozen DTS state / properties relevant here | Assessment |
|---|---|---|
| MDSS `ae00000` | Common node defaults disabled; Polaris override `status = "okay"`; `power-domains = <&dispcc MDSS_GDSC>`; DISP_CC clocks; `mdp0-mem`/`mdp1-mem` ICC; Apps SMMU streams | Enabled; explicit GenPD dependency is the leading path |
| DISP_CC | SDM845 provider in `dispcc-sdm845.c`, exports `MDSS_GDSC`; provider driver/config present | DTS phandle resolves statically; runtime registration timing is unknown |
| DPU | Child of MDSS; common node includes clocks, RPMh CX domain, IOMMU and output graph | Cannot be created until MDSS populates children |
| DSI0 | Common disabled; Polaris enables; DISP_CC clocks, assigned PHY PLL parents, RPMh CX domain, PHY/refgen and Polaris VDDA supplies | Enabled and supplied in source |
| DSI0 PHY | Common disabled; Polaris enables; 10-nm compatible, clocks and Polaris PLL supply | Enabled and supplied in source |
| Panel | JDI NT35596S, implicit enabled status; reciprocal DSI0 endpoint; reset/power/backlight/pinctrl references | Structural graph/supplies present; actual panel bind not observed |
| GPU | `qcom,adreno-630.2`, Polaris `status = "okay"`, Apps SMMU; `qcom,gmu` reference; Polaris ZAP firmware-name | Enabled; firmware availability separately unresolved |
| GMU | SDM845 A630 GMU node and compatible referenced by GPU; N6-A node exists without a standalone driver symlink | Integrated initialization path; a separate symlink is not the pass/fail criterion |
| IOMMU/SMMU | Apps SMMU provider in common DTS; runtime GPU and MDSS IOMMU group evidence in N6-A | Not a currently demonstrated missing supplier |
| Panel supplies | VDDA, VDDIO, LAB, IBB, PMIC WLED and TLMM pinctrl references | References present; live regulator/panel sequence not demonstrated |

No key node in the intended Polaris display chain is left disabled by the final device DTS. Provider readiness at the exact failing attach time is not represented by static `status` alone.

## 10. Local Git-history findings

The local clone contains **one commit** (`git rev-list --count HEAD = 1`), the frozen commit `85f1df2a4ec71d7a91dd95a7a49f889d1595ffa8`. Path-limited history and local message search found only the frozen config commit, with no older/newer local commits to compare for Polaris, MDSS, DSI, NT35596, GMU, A630, timeout, or deferred-probe fixes.

**NO RELEVANT FIX IDENTIFIED** in the available local history. This is a statement about the one-commit local clone only; no network search was performed and no upstream-fix absence is claimed.

## 11. Ranked root-cause candidates

| Rank | Candidate | Evidence for | Evidence against / limit | Confidence |
|---:|---|---|---|---|
| 1 | MDSS GenPD lookup/attach for `dispcc:MDSS_GDSC` remains deferred until the global timeout | Exact warning text originates in `driver_deferred_probe_check_state`; platform bus attaches GenPD before invoking `msm_mdss` callback; DTS explicitly names this domain; ordered N6-A log matches `-ETIMEDOUT` propagation | Does not identify why the GDSC provider lookup stays deferred; no lookup-error trace at timeout | **HIGH** for return path; cause within provider readiness **MEDIUM** |
| 2 | DISP_CC/GDSC provider registration/order or provider state prevents GenPD lookup at MDSS attach | SDM845 DISP_CC is the declared provider and registers GDSC via its clock-controller probe; relevant provider/config exists | Static DTS/config show enabled support; no timestamped provider-registration failure evidence | **MEDIUM** |
| 3 | MDSS IOMMU fwspec provider lookup hits the same deferred-timeout helper | IOMMU code is another caller of the exact helper | MDSS was added to IOMMU group well before the 10.7-second timeout; weak fit to this ordered warning and explicit power-domain dependency | **LOW** |
| 4 | An internal MDSS reset/ICC/clock/IRQ helper returns timeout | These are error-returning stages in `msm_mdss_init()` | Platform GenPD attach precedes the driver callback; no evidence this function ran, and no corresponding internal error text | **LOW** |
| 5 | DSI/PHY/panel, GMU, or ZAP firmware blocks the current MDSS probe | These can block later display output or GPU component initialization | All are downstream of parent attach/child population; source path does not connect them to the present `-110` | **LOW / not supported as direct cause** |

## 12. Recommended single N6-B1 experiment

**One-variable diagnostic: instrument only the MDSS GenPD provider lookup/timeout path.** Do not change the provider, DTS, clocks, firmware, or runtime system behavior in this diagnostic.

- **Hypothesis:** `genpd_get_from_provider()` for the MDSS node's `dispcc:MDSS_GDSC` lookup returns a deferred/error result until the global deferred-probe timeout converts it to `-ETIMEDOUT`.
- **Exact observable:** early boot serial log records, only for `ae00000.display-subsystem`, the parsed provider node/phandle and index, each `genpd_get_from_provider()` error, the `driver_deferred_probe_check_state()` result, and whether `platform_probe()` reached the actual `msm_mdss` `drv->probe()` callback. A final `-110` preceded by unresolved MDSS_GDSC lookup localizes the runtime trigger; successful lookup followed by `msm_mdss` callback entry falsifies this hypothesis and redirects investigation.
- **Read/write scope:** host-side temporary source instrumentation in `drivers/pmdomain/core.c` and a separate diagnostic build/image artifact only. No target partition writes. Do not alter the N5C reviewed runtime package or the frozen baseline artifact.
- **Rebuild:** **kernel rebuild required** for reliable instrumentation. `CONFIG_DYNAMIC_DEBUG` and `_CORE` are disabled, so adding only a `dyndbg=` command-line token cannot activate the relevant `dev_dbg()` callsites. Repack a separately named RAM-boot image after the diagnostic build; preserve kernel/DTS/rootfs otherwise.
- **Firmware:** not required; do not add ZAP firmware in this experiment.
- **Reboot/live action:** exactly one RAM-only Fastboot boot for N6-B1, only after separate artifact review and explicit authorization. No flash. Because N5C currently depends on live NFS/RNDIS state, host dependencies must remain available and the interruption/restore route must be prepared first.
- **Pass:** trace shows MDSS_GDSC provider lookup remains unresolved and timeout helper returns `-110` before `msm_mdss` callback entry.
- **Fail/falsify:** provider lookup succeeds before timeout, or MDSS reaches `msm_mdss` callback and a later distinct return produces `-110`; do not change multiple variables to rescue the test.
- **Rollback:** diagnostic image is RAM-only and never flashed; stop at the resulting rescue/boot state without further transitions. If restoration is needed, use the separately reviewed, frozen N5C/N4B recovery procedure with host NFS/RNDIS dependencies preserved. No automatic reboot, second test boot, or cleanup is authorized by this audit.

This is a diagnostic proposal only. **N6-B1 was not executed.**

## 13. Safety accounting

| Operation | Count |
|---|---:|
| Phone/device access; COM; serial bytes; Fastboot | 0; 0; 0; 0 |
| Reboot; D004; phone NFS mount | 0; 0; 0 |
| Source/DTS/config/firmware/rootfs/image modification or build | 0 |
| Driver bind/unbind, module load, sysfs/debugfs/configfs write | 0 |
| N5C live system change | 0 |

## 14. Artifacts

- `docs/N6_A2_MDSS_110_GMU_DEPENDENCY_AUDIT.md` — this audit.
- `docs/PROJECT_EVIDENCE_INDEX.md` — added N6-A2 record.
- Frozen source: `/home/project-user/mix2s-steamos-build/src/sdm845-mainline-linux`, commit `85f1df2a4ec71d7a91dd95a7a49f889d1595ffa8`.
- Frozen kernel/config hashes are recorded in the N6-A inventory; neither was modified or rebuilt in this task.

