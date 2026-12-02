# M1.7C-N2A-R4C-PC3A-R4 — Live result

Date: 2026-09-23

## Outcome

One RAM-only boot and one ACM-only transition were performed. Windows enumerated a D004 serial port as COM14, status OK, in both V3.1 fast channels and in 20 supplementary PnP snapshots. The device-side supervisor completed the transition and restored D001; COM3 rescue shell, expected kernel, `D001_READY`, and 30-second stability were verified.

Classification: **M1.7C-N2A-R4C-PC3A-R4 INCONCLUSIVE — D004 ACM/COM ENUMERATION OBSERVED, BUT V3.1 REMOVAL EVENTS AND SEPARATE D004 PARENT HIERARCHY NOT CAPTURED**.

## Preconditions and operation counts

- Fastboot: exactly one device; product `polaris`; unlocked `yes`.
- Candidate: `13,918,208` bytes; SHA-256 `8d23f451129dbd1502548da2ed03a3cd50e514c9ac5372639395de86b3a8e304`.
- Observer V3.1 SHA-256: `d9f1b1b552038087b757405b866f12493cdd4dc1f627cbabb3fb42a419988b3c`.
- Exactly one RAM boot: Sending/Booting `OKAY`, exit `0`, host duration `407 ms`.
- Exactly one transition helper invocation: `TRANSITION_ACCEPTED`, gate-to-command `37 ms`.
- One local orchestration attempt stopped before trigger due to a host script function-name typo. It used no extra boot or transition. The typo was corrected and the live procedure resumed on the already-running rescue.

## Host observations

| Event | Evidence | Result |
|---|---|---|
| Initial D001 | `USB\VID_18D1&PID_D001\REDACTED-INSTANCE`, COM3, status OK | Observed |
| D001 removal | Live script flag says removal; raw supplemental timeline has no empty-phone snapshot and both fast event logs lack removal events | Not independently established; evidence conflicts |
| D004 Windows node | `USB\VID_18D1&PID_D004\REDACTED-INSTANCE`, class Ports, `USB Serial Device (COM14)`, status OK | Observed by FAST_A, FAST_B, and 20 supplemental snapshots |
| D004 parent versus ACM child | No distinct composite-parent row or MI-specific child properties recorded | Not separately verified; the COM14 Ports node is evidence of serial/ACM enumeration |
| D004 host-positive-sample span | `22:46:21.0x` to `22:46:30.4x`, 9,507.9 ms between first and last positive supplemental poll | Observed sample span, not exact electrical presence duration |
| D004 removal | No V3.1 removal event; supplemental polls proceed from D004 to D001 | Transition away from D004 observed in snapshots, exact removal event not captured |
| D001 return | COM3, same D001 instance, status OK | Observed in host snapshots and then used to reconnect rescue shell |

## Trigger and device-side sequence

- Trigger-time gate: `TRIGGER_GATE_PASS 2026-09-23T22:46:18.3579531+08:00`.
- Command start: `2026-09-23T22:46:18.3949764+08:00`; measured delay `37 ms`.
- Device response: `TRANSITION_ACCEPTED`.
- `/run/m1.7c-state-supervisor.log` recorded `TRANSITION_REQUESTED`, `D001_UNBINDING`, `D004_BINDING`, `D004_ACM_ACTIVE`, D004 hold heartbeats, `D004_UNBINDING`, `D001_RESTORING`, `D001_RECOVERED`, and `TRANSITION_COMPLETE d001_ready=yes`.
- `/run/m1.7c-transition.log` produced no contents; the state-supervisor log supplied the transition trace.
- Device log timestamps use its boot-relative epoch and are not wall-clock correlated. Host timestamps are retained independently; no exact sub-second cross-clock alignment is claimed.

## Recovery and observer health

- Recovered D001 COM3: `RESCUE_ALIVE`, kernel `7.1.0-rc1-sdm845-g85f1df2a4ec7`, recovery echo marker, state `D001_READY`.
- A fresh prompt read timed out, but subsequent shell commands and markers returned successfully on COM3.
- Post-recovery observation exceeded 30 seconds; stability marker passed and final snapshot showed D001/COM3 status OK.
- FAST_A PID `3432`, FAST_B PID `31184`, Enricher PID `24788` remained active through transition/recovery and each exited with `EXIT_REASON=EXPLICIT_STOP`, `EXIT_CODE=0`.
- Observer error logs were empty.
- V3.1 raw event logs recorded only arrivals. In `Run-Fast`, `$seen` is set to boolean `$true` on arrival, while the removal branch requires a non-boolean stored record; therefore removal events cannot be emitted for those devices. Enricher logged instance IDs only; it did not collect HardwareIds, CompatibleIds, Service, ProblemCode, or INF/provider details.
- This run proves D004 COM14 host enumeration, but it does not meet the requested per-channel removal timeline or separate parent/child property capture.

## Safety

- Device: fastboot boot `1`; transition trigger `1`; flash/erase/format/reboot/EDL `0`; UFS read/write `0`; device filesystem write `0`; persistent device write `0`.
- Other functions: RNDIS/NCM/ECM/watchdog `0`; manual ConfigFS/UDC repair `0`; PC3B `0`.
- Host: project/log writes were made for evidence; driver/network/firewall/portproxy changes `0`.

Evidence files are under `artifacts/M1.7C-N2A-R4C-PC3A-R4/`, `artifacts/M1.7C-N2A-R4C-PC3A-R4-OBSERVER-V31-R1/`, and `logs/m1.7c-n2a-r4c-pc3a-r4-live.log`.

## Retrospective project classification after offline V3.2

The original R4 run classification above remains historically accurate for its requested evidence completeness: the V3.1 observer did not independently capture REMOVE events or a separate parent/interface hierarchy. After offline V3.2 removal and hierarchy fixes, the PC3A project-level classification is:

**PC3A FUNCTIONAL PASS / HISTORICAL OBSERVABILITY PARTIAL**.

Previously observed live facts remain: initial D001 rescue, D001→D004 ACM/COM14 enumeration, device-side automatic D001 return, recovery shell, and ≥30-second stability. V3.2 adds offline observer coverage only; no new phone test was run.
