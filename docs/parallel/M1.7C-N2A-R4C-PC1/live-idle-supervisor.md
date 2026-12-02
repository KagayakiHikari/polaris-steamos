# M1.7C-N2A-R4C-PC1 — D001 rescue + idle supervisor live test

Date: 2026-09-22
Scope: one RAM-only live boot; D001/ACM and idle supervisor only

## Result

Classification: **M1.7C-N2A-R4C-PC1 COMPLETE — D001 RESCUE + IDLE SUPERVISOR LIVE PASS**

Core isolation result: **NO** — adding only the idle detached supervisor did not break the proven PC0 D001 rescue path.

## Boot and artifact

- Fastboot device: exactly one, serial redacted in documentation.
- Product: `polaris`.
- Unlocked: `yes`.
- Candidate: `artifacts/M1.7C-N1R3A3-PC1/boot-m1.7c-pc1-idle-supervisor.img`.
- Candidate size: `13,918,208` bytes.
- Candidate SHA-256: `9a333ad6874e8f86d0fbf7ab59e135c6f150e838154295f0da573f801403c19b`.
- RAM-only boot count: `1`.
- Fastboot result: Sending `OKAY`, Booting `OKAY`, exit `0`, measured duration `404 ms`; Fastboot reported total time `0.384 s`.

## D001 rescue

- Windows device: `VID_18D1:PID_D001`.
- COM port: `COM3`, `usbser`, status healthy.
- Initial rescue output contained `RESCUE_ALIVE` and `/ #` prompt.
- Kernel: `7.1.0-rc1-sdm845-g85f1df2a4ec7`.
- `PC1_RESCUE_OK`: captured.
- D001/COM host timeline: present at initial observation and T1, T2, T3, and T30.

## Supervisor

- PID: `162`.
- State: `IDLE`.
- Log start: `IDLE_START pid=162 stdin=/dev/null`.
- Heartbeat samples observed: `00:00`, `00:02`, `00:04`, `00:06`, `00:08`, `00:10`, through at least `00:01:44`.
- Heartbeat advancing: `YES`.
- `PC1_SUPERVISOR_ALIVE`: captured three times while D001/COM remained present.
- `PC1_STABILITY_OK`: captured.
- Total serial observation session: approximately `59.1 s`.

## Prohibitions and notes

- D004/RNDIS/NCM/trigger/watchdog: not executed.
- No ConfigFS transition, UDC teardown/rebind, UFS, NFS, driver change, network change, or persistent write.
- `/run/m1.7c-boot-trace.log` was not present; this was not required for the PC1 acceptance gates. Rescue and supervisor evidence were captured from the live COM session.
