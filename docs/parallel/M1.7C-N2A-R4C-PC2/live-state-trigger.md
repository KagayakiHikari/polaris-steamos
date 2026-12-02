# M1.7C-N2A-R4C-PC2 — D001 rescue + state/trigger live test

Date: 2026-09-22
Scope: one RAM-only boot; state/trigger infrastructure only

## Result

Classification: **M1.7C-N2A-R4C-PC2 COMPLETE — D001 RESCUE + STATE/TRIGGER LIVE PASS**

Core isolation result: **NO** — state/trigger infrastructure without hardware transition did not break the proven PC1 D001 rescue path.

## Boot

- Exactly one Fastboot device; product `polaris`; unlocked `yes`.
- Candidate: `artifacts/M1.7C-N1R3A3-PC2/boot-m1.7c-pc2-state-trigger-no-usb.img`.
- Size: `13,918,208` bytes.
- SHA-256: `de0e07c61130d21b957a17a18daf31a4affc4dd6cedfd4de5cb75d15a8eda375`.
- Fastboot Sending/Booting: `OKAY`.
- Exit code: `0`.
- Fastboot reported total time: `0.390 s`; host measured duration: `416 ms`.
- RAM-only boot count: `1`.

## D001 rescue

- D001: `VID_18D1:PID_D001`.
- COM: `COM3`, `usbser`, status `OK`, `CM_PROB_NONE`.
- `RESCUE_ALIVE`: captured.
- Prompt: `/ #`.
- `PC2_RESCUE_OK`: captured.
- Kernel: `7.1.0-rc1-sdm845-g85f1df2a4ec7`.

## State and trigger lifecycle

- State supervisor PID: `166`.
- Initial state: `D001_READY`.
- Normal trigger: `REQUEST_COMPLETE`, exit `0`.
- Normal lifecycle log: `REQUEST_RECEIVED → REQUEST_COMPLETE → STATE_RETURN D001_READY`.
- Duplicate trigger: `TEST_ALREADY_RUNNING`, exit `2`.
- Duplicate first request completed normally; no second worker was created by the state supervisor.
- Failure trigger: `/sbin/m1.7c-request-test --fail`.
- Failure result: `REQUEST_FAILED`, exit `1`.
- Failure lifecycle returned to `D001_READY`.
- Heartbeat lines were observed before, during, and after requests, including `HEARTBEAT ... state=REQUEST_RECEIVED`.

## Stability and limitations

- `PC2_NORMAL_TRIGGER_OK`: captured.
- `PC2_FAILURE_RECOVERY_OK`: captured.
- `PC2_STABILITY_OK`: captured.
- Kernel remained unchanged through all shell checks.
- Serial session remained responsive through normal, duplicate, failure, and three stability samples.
- Total serial observation: approximately `55.5 s`.
- Initial and final Windows PnP snapshots both showed D001/COM3 present and healthy. Intermediate host PnP snapshots were not captured due an observer formatting error; serial continuity and the final PnP snapshot were retained.

## Prohibitions

- D004/RNDIS/NCM/watchdog: not executed.
- No ConfigFS transition, UDC unbind/rebind, D001 teardown, UFS/NFS, driver/network change, or persistent write.
