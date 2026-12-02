# N6-B2A — DISPCC Timing / DSI PLL Offline Audit

Date: 2026-09-26 (Asia/Shanghai)  
Scope: host-only review of the saved N6-A/N6-B1 evidence and the frozen Linux source/config. No network research, device access, build, or runtime experiment.

## Result

**N6-B2A COMPLETE — DISPCC / DEFER-TIMEOUT RACE SUPPORTED; UPSTREAM DELAY UNRESOLVED**

The frozen driver-core mechanism can convert an unresolved GenPD provider lookup from `-EPROBE_DEFER` to `-ETIMEDOUT` after the global deferred-probe timeout. N6-B1 shows repeated `dispcc:MDSS_GDSC` lookup deferrals, followed by DISPCC/GDSC readiness only a few milliseconds from the N6-A boot-relative timeout timestamp. This is strong temporal/mechanistic consistency, not proof of one cross-boot race: the two timestamp series are separate boots and are not a shared clock.

N6-B1 also reaches `msm_mdss` and then records a distinct 10-nm DSI PLL lock timeout (`status=0`). The source confirms the exact lock bit and poll path, but the saved evidence does not identify which electrical/resource/configuration prerequisite failed. DISPCC's own late-probe cause is not identified. The missing `a630_sqe.fw` is a separate GPU initialization/render blocker, not an explanation for the earlier MDSS `-110`.

## 1. Timing comparison

Kernel monotonic timestamps copied from the existing N6-A record and bounded N6-B1 capture:

| Run | Timestamp (s) | Event |
|---|---:|---|
| N6-A | 10.725772 | MDSS deferred-probe timeout warning: “ignoring dependency” |
| N6-A | 10.725835 | `msm-mdss` probe reported `-110` |
| N6-B1 | 0.328961 | First `dispcc:MDSS_GDSC` lookup `rc=-2` |
| N6-B1 | 0.328984 | GenPD attach returned `-517` (`-EPROBE_DEFER`) |
| N6-B1 | 0.453334–0.572420 | Eight further recorded lookup failures (`rc=-2`) with attach `-517` |
| N6-B1 | 10.725088 | `disp_cc_sdm845_probe()` entered |
| N6-B1 | 10.725304 | MDSS_GDSC registration attempted |
| N6-B1 | 10.730144 | GDSC registration returned `rc=0` |
| N6-B1 | 10.730178 | DISPCC provider-ready marker |
| N6-B1 | 10.731526 | MDSS GenPD lookup succeeded (`rc=0`) |
| N6-B1 | 10.731586 | GenPD attach succeeded (`rc=0`) |
| N6-B1 | 10.731615 | `msm_mdss` probe entered |
| N6-B1 | 10.744379 | 10-nm DSI PLL lock failure, status `0x00000000` |
| N6-B1 | 10.786510 | `qcom/a630_sqe.fw` request failed `-2` |
| N6-B1 | 11.203400 | JDI panel first DCS init write failed `-22` |

Observed boot-relative arithmetic only:

- `N6-B1 DISPCC_PROBE_ENTER − N6-A DEFER_TIMEOUT = 10.725088 − 10.725772 = −0.000684 s` (B1's event timestamp is 0.684 ms lower).
- `N6-B1 DISPCC_PROVIDER_READY − N6-A DEFER_TIMEOUT = 10.730178 − 10.725772 = +0.004406 s`.
- Within B1, provider-ready to MDSS lookup success is 1.348 ms; lookup success to MDSS callback entry is 0.089 ms.

These are differences between recorded boot-relative numbers, **not synchronized cross-boot chronology or a repeatable 10.725-second wall-clock deadline**. B1 contains no timeout marker and no `-110`; its provider lookup eventually succeeds.

## 2. Deferred-probe timeout mechanics

Frozen source: `drivers/base/dd.c` (`driver_deferred_probe_timeout`, `deferred_probe_timeout_setup()`, `driver_deferred_probe_check_state()`, `deferred_probe_timeout_work_func()`, `deferred_probe_initcall()`). Frozen config is `/home/project-user/mix2s-steamos-build/build/kernel-7.1-polaris/.config`, SHA-256 `e0bf575f0f126cc7362db62477ded7ff5d0024a876791db49a2e94a107add678`.

- `CONFIG_DRIVER_DEFERRED_PROBE_TIMEOUT=10`; `CONFIG_MODULES=y`; `CONFIG_SDM_DISPCC_845=y`.
- `deferred_probe_timeout=` on the kernel command line overrides the configured initial value. The recorded B1 command line has no such override, so the recorded effective configured value is 10 seconds.
- `deferred_probe_initcall()` is a `late_initcall`: it enables deferred probing, triggers/flushed pending work, marks initcalls complete, and schedules timeout work for `driver_deferred_probe_timeout * HZ` when positive.
- Timeout work calls `fw_devlink_drivers_done()`, sets the global timeout to zero, triggers and flushes deferred probes, reports remaining pending devices, and calls `fw_devlink_probing_done()`.
- With modules enabled, `driver_deferred_probe_check_state()` returns `-ETIMEDOUT` only when initcalls are done and the global timeout value is zero. Before that state it returns `-EPROBE_DEFER`. With modules disabled and initcalls done it instead returns `-ENODEV`.
- The helper is opt-in at its call sites; it does not blindly change every driver's return. For this MDSS path, `__genpd_dev_pm_attach()` calls it when `genpd_get_from_provider()` cannot find the DT provider. A still-unresolved MDSS consumer can therefore receive `-110` after timeout processing, while an earlier lookup receives `-517`.
- If the provider registers at the boundary, lookup outcome depends on whether it is visible when the consumer retries/checks. That is a source-supported race window in principle.

**Can N6-A `-110` and B1's ~10.725-second provider probe be explained by a race? `SUPPORTED` as a mechanism and timing-consistent explanation; not established as the exact historical event.** N6-A's warning/return path is localized to pre-callback GenPD attach in N6-A2; B1 directly records unresolved lookup followed by provider registration and successful retry. Separate boots prevent claiming that the N6-A lookup was still unresolved at the same instant as B1's provider callback.

## 3. DISPCC probe/dependency path

| Layer | Frozen-source fact |
|---|---|
| DT provider | `arch/arm64/boot/dts/qcom/sdm845.dtsi:5117`; `/soc@0/clock-controller@af00000`, compatible `qcom,sdm845-dispcc`, MMIO `0x0af00000..0x0af0ffff`, one clock/reset/power-domain cell. |
| Driver | `drivers/clk/qcom/dispcc-sdm845.c`; OF match table and `disp_cc_sdm845_probe()`; built-in config `CONFIG_SDM_DISPCC_845=y`; registered through `module_platform_driver()`. |
| Probe work | `qcom_cc_map()` maps the MMIO resource and initializes an MMIO regmap. Probe configures PLL0, enables the existing DSI/MDP hardware-clock-gating bits, then calls `qcom_cc_really_probe()`. |
| Registration order | `qcom_cc_really_probe()` attaches any declared controller PM domains, registers reset controller, registers the listed MDSS GDSC, registers clock hardware/Regmap clocks, adds the OF clock provider, then calls the common interconnect registration helper. The B1 marker is after the GDSC/provider setup; runtime log records GDSC `rc=0`. |
| GDSC | `mdss_gdsc` at GDSCR `0x3000`, `HW_CTRL | POLL_CFG_GDSCR`, power states OFF/ON; registered as `MDSS_GDSC` by this clock provider. |

The DISPCC node's declared parent clocks are RPMh CXO; GCC display GPLL0 source/divider; DSI0 and DSI1 PHY byte/pixel PLL outputs; and USB QMP PHY DP-link clocks. These are real clock-parent relationships in DTS. The DSI PHY outputs also depend on DISPCC clocks, and B1 records fw_devlink “Fixed dependency cycle(s)” among DISPCC, DSI PHY, DSI, MDSS and panel nodes. Such messages establish cycle handling, not that a particular link held DISPCC until the timeout.

The DISPCC node itself has no DTS regulator supply, `power-domains`, interconnect path, or input reset property. Its reset and GDSC are provider outputs. The probe source does not explicitly acquire a regulator or call `devm_clk_get()` for those DTS parent clocks; they are represented in the clock topology. `qcom_cc_map()`'s concrete direct resource dependency is the node's MMIO mapping/regmap. Do not convert the listed parent clocks into proven runtime deferral causes.

## 4. DISPCC late-probe cause

**DISPCC upstream defer cause = NOT IDENTIFIED.**

B1 records a single DISPCC probe-entry marker at 10.725088 s, then GDSC registration succeeds and provider readiness follows about 5.09 ms later. The bounded trace does not show DISPCC's own `-EPROBE_DEFER`, supplier error, regulator defer, or clock-parent failure. Earlier MDSS retries show the *consumer* could not find the provider; they do not show why the provider callback itself had not run.

Normal-late and deferred-late remain distinct possibilities:

- OF platform population is `arch_initcall_sync(of_platform_default_populate_init)` in `drivers/of/platform.c`; `module_platform_driver()` uses the built-in driver initcall path. This explains that device creation and driver registration have initcall ordering, but does not explain a 10.7-second delay by itself.
- A supplier/device-link delay is plausible given the declared clock graph and recorded fixed dependency cycles, but no DISPCC deferred reason or failed supplier is captured.
- The current evidence cannot decide normal scheduling/registration delay versus deferred supplier gating. The N6-B1 diagnostic patch did not include a DISPCC `-EPROBE_DEFER` return marker; absence of that marker is not proof that no prior defer happened.

## 5. DSI PLL failure path

The logged call path is `dsi_pll_10nm_vco_prepare()` in `drivers/gpu/drm/msm/dsi/phy/dsi_phy_10nm.c` → `dsi_pll_10nm_lock_status()` → `readl_poll_timeout_atomic()`.

- PHY generation: Qualcomm DSI **10-nm** PHY, DT compatible `qcom,dsi-phy-10nm` on SDM845 DSI0 PHY.
- Register: `REG_DSI_10nm_PHY_PLL_COMMON_STATUS_ONE`, offset `0x1a0` in the generated frozen build header `build/kernel-7.1-polaris/drivers/gpu/drm/msm/generated/dsi_phy_10nm.xml.h`.
- Lock condition: `status & BIT(0)` must become nonzero.
- Poll: atomic read/poll at 100 μs intervals, 5,000 μs maximum.
- On timeout, the helper returns the poll error (`-ETIMEDOUT`, numeric `-110`); VCO prepare logs the lock failure and returns that error before setting `pll_on` or enabling the global PLL clock.

`status=0` means the final recorded sample had the lock bit 0 clear. It does **not** identify whether the cause is supply, reference, reset, rate/timing, analog hardware, or register access.

## 6. PLL prerequisites

Only source/DTS-backed preconditions are listed:

1. DSI PHY runtime resume/power path succeeds (`pm_runtime_resume_and_get()`), followed by enabling its declared `vdds` regulator; Polaris connects that PHY supply to `vdda_mipi_dsi0_pll`.
2. DSI0 host's declared supplies include `refgen` and Polaris `vdda`; Polaris PHY uses RPMh CXO as its `ref` clock and DISPCC MDSS AHB as its interface clock. The DSI host itself declares DISPCC byte, byte-interface, pixel, escape, AHB and AXI clocks, with byte/pixel source parents assigned to DSI0 PHY PLL outputs; DSI0 also declares RPMh CX power domain and the PHY phandle.
3. `dsi_10nm_phy_enable()` calculates D-PHY timings (failure returns `-EINVAL`), polls the REFGEN-ready bit in `CMN_PHY_STATUS` at 5 μs intervals up to 1,000 μs (failure also returns `-EINVAL`), deasserts digital/PLL powerdown, asserts PLL core reset by writing `0` to `CMN_PLL_CNTRL`, configures LDO/lanes/timings, removes powerdown, powers lanes and selects full-rate mode.
4. VCO prepare enables PLL bias, programs the VCO rate, writes `1` to `CMN_PLL_CNTRL` to start the PLL, issues a write barrier, then polls the lock bit. Only after lock does it set `pll_on` and enable global clock output.
5. Polaris declares four DSI data lanes (`0,1,2,3`); host/PHY resource mapping and the exact sequence above are in source. DTS does not provide a separate DSI0/PHY reset phandle; the PHY core reset is controlled by the PHY register sequence.

The logs do not show individual rail voltage/current, reference waveform, register readback beyond the lock status, or physical lane state. Therefore no one prerequisite is proven to be the failed one.

**Can late DISPCC/GenPD readiness explain the later PLL lock failure? `UNLIKELY` on current evidence.** The B1 retry resolves the provider lookup, and GenPD attach returns success before `msm_mdss` callback entry; source performs `genpd_power_on()` as part of this attach before the callback. The later PLL error is from the PHY-local lock-bit poll after its own power/runtime/regulator/PHY-enable sequence. No source/log evidence directly links the earlier provider delay to the PLL status bit. An indirect transient hardware/state effect is not fully excluded, but it is not supported by the captures.

## 7. Panel -22 analysis

`drivers/gpu/drm/panel/panel-novatek-nt35596s.c`: `nt35596s_panel_prepare()` powers the panel and calls `nt35596s_send_cmds()` for the first init sequence. That helper calls `mipi_dsi_dcs_write()` and returns its first negative result; `prepare()` logs “failed to send DCS Init 1st Code” and unwinds panel power.

The runtime `-22` is `-EINVAL` propagated from the DCS write/host transfer path; the saved log does not identify the exact lower-level function that generated it. It occurs after the 10.744379-second PLL lock failure (panel error at 11.203400). Therefore it is **more likely a downstream consequence of an unusable DSI host/PHY path**, but the chronology alone does not prove causality or exclude an independent panel/host issue. No panel init sequence was changed.

## 8. A630 SQE firmware analysis

N6-B1 newly observes `Direct firmware load for qcom/a630_sqe.fw failed with error -2`. This is distinct from the earlier DT-named ZAP firmware `qcom/sdm845/Xiaomi/polaris/a630_zap.mbn`; neither file's identity should be substituted for the other.

`drivers/gpu/drm/msm/adreno/a6xx_catalog.c` selects `a630_sqe.fw` for the A630 catalog entry. `adreno_request_fw()` tries `qcom/<name>`, the legacy bare name, then a firmware-helper request; after all fail it returns `-ENOENT`. `adreno_load_fw()` propagates the error, and `adreno_load_gpu()` returns `NULL` before ucode load / GPU hardware initialization. `msm_open()` lazily invokes `load_gpu()` when the DRM device is opened. In contrast, `msm_drm_bind()` calls `drm_dev_register()` before that lazy load. Thus this failure blocks successful GPU initialization/render use, but source does not make it the cause of MDSS's earlier `-110`; it does not by itself prove that DRM card/render-node registration is impossible. Actual node/functional state still requires live evidence.

The `a630_zap.mbn` absence in N6-A is a separate prior inventory fact; N6-B1 did not establish a request/failure for it. No firmware was added in this audit.

## 9. Blocker separation

| Chain | Observed/source-backed finding | What it blocks / does not prove |
|---|---|---|
| A — DISPCC / GenPD timing | MDSS GenPD provider lookup deferred repeatedly; B1 later registers GDSC and MDSS attach succeeds. N6-A separately converted a deferred lookup to `-110`. | Can prevent the MDSS platform callback and consequently DRM master/card creation on a run where the unresolved attach becomes `-110`. Does not localize why DISPCC probe was late. |
| B — DSI PLL | After MDSS callback entry, 10-nm PLL status bit 0 remained clear through a 5-ms poll. | Prevents the PHY PLL from being marked on and global PLL clocks from being enabled; strong blocker for a working DSI display. Does not explain GenPD provider absence. |
| C — Panel DCS | Panel first init write returns `-22` after PLL failure. | Panel cannot complete prepare in this run. Likely downstream symptom; exact source/cause of `-EINVAL` not captured. |
| D — Adreno firmware | `a630_sqe.fw` request returns `-2`; source aborts GPU firmware load and lazy GPU init. | Blocks successful Adreno hardware initialization/render; distinct from ZAP. Not the MDSS timeout or DSI PLL cause; card/render-node registration effect is not proven blocked by this path. |

## 10. Priority ranking

| Priority | Issue | Blocks what | Evidence | Next action |
|---:|---|---|---|---|
| 1 | DISPCC/GenPD late readiness | Can block entry to MDSS callback and DRM master/card path when lookup times out | N6-A pre-callback `-110`; B1 repeated defers then successful GDSC registration/attach; late-probe reason unknown | Capture the DISPCC driver's supplier/device-link and probe-return timeline around the timeout boundary, without altering timeout or topology |
| 2 | DSI 10-nm PLL lock | Functional DSI clock/physical panel path | Direct B1 lock-bit timeout, exact 5-ms source poll | Once provider timing is understood, perform a separate minimal PLL prerequisite/status diagnostic |
| 3 | A630 SQE firmware | Adreno GPU initialization and render use | Runtime `-ENOENT`; source returns before ucode/hardware init | Separate firmware availability/ABI audit before adding anything |
| 4 | Panel DCS `-EINVAL` | Panel prepare/init sequence | Appears after PLL error; first DCS helper returns transfer error | Revisit only after DSI host/PHY is known functional; do not alter panel commands yet |

Ranking is by impact on a usable graphics baseline and ability to block upstream registration, not merely log order. The chains are separately testable.

## 11. Single recommended N6-B2 experiment

**N6-B2 — one instrumentation-only DISPCC supplier/probe-gating capture.** Add narrowly scoped diagnostic points (not behavior changes) to record DISPCC driver registration, supplier/device-link readiness or deferred reason, each DISPCC probe attempt/return, and the MDSS GenPD lookup state at the timeout boundary. One RAM-only diagnostic boot would distinguish normal-late driver/device scheduling from supplier-deferred probing and establish whether provider registration races timeout on the same boot.

Do **not** change the timeout, DISPCC/DTS topology, DSI PLL setup, panel sequence, or firmware in this experiment. In particular, timeout extension is not a root-cause fix and is not recommended here. This is a recommendation only; it was not executed.

## 12. Safety accounting

| Operation | This N6-B2A audit |
|---|---:|
| Fastboot / RAM boot | 0 |
| Phone/device access; COM access | 0 / 0 |
| Kernel build; boot-image build | 0 / 0 |
| Source/DTS/firmware/rootfs/image modification | 0 |
| Flash / erase / format / reboot / EDL | 0 |
| NFS / systemd / handoff / driver or display operation | 0 |
| Persistent device write | 0 |

Read-only host operations were limited to opening the specified records, querying frozen Git/config/source, and comparing saved timestamps. N5C state was not changed.

## 13. Evidence and limits

Inputs:

- `docs/N6_A_DISPLAY_GPU_READONLY_INVENTORY.md`
- `docs/N6_A2_MDSS_110_GMU_DEPENDENCY_AUDIT.md`
- `docs/N6_B1_MDSS_GENPD_DIAGNOSTIC_EXPERIMENT.md`
- `artifacts/N6-B1-LIVE-20260926-150741/bounded-kernel-log-extract.txt`
- `artifacts/N6-B1-LIVE-20260926-150741/bounded-rescue-diagnostic.txt`
- Frozen source `/home/project-user/mix2s-steamos-build/src/sdm845-mainline-linux`, HEAD `85f1df2a4ec71d7a91dd95a7a49f889d1595ffa8`; clean worktree.
- Frozen source clone history contains one commit (`git rev-list --count --all = 1`). Full upstream history and later upstream fixes were **not** examined; no internet was used.

The saved B1 diagnostic patch logs the MDSS GenPD lookup/attach and DISPCC/GDSC success path, but the bounded capture cannot reveal unlogged supplier state or analog DSI behavior. Cross-boot timestamps are not a common timebase. The N6-A `-110` cause remains strongly localized to GenPD attach by N6-A2, while exact DISPCC scheduling/defer cause and DSI lock prerequisite failure remain unresolved.
