# M1.7C-N2A-R4C-PC3A-R2 — Observer V2 live result

Date: 2026-09-23

## Classification

**M1.7C-N2A-R4C-PC3A-R2 INCONCLUSIVE — OBSERVER V2 COVERAGE FAILED; DEVICE-SIDE TRANSITION AND D001 RECOVERY PASS**

## Boot and initial D001

- Candidate size: `13,918,208` bytes
- Candidate SHA-256: `8d23f451129dbd1502548da2ed03a3cd50e514c9ac5372639395de86b3a8e304`
- Fastboot: `polaris`, `unlocked=yes`
- Sending/Booting: `OKAY`
- Exit code: `0`
- Duration: `413 ms` host-side; `0.390 s` fastboot total
- RAM-only boots: `1`
- Initial device: `VID_18D1:PID_D001`, COM3, `CM_PROB_NONE`
- `RESCUE_ALIVE`: PASS
- `PC3A_R2_INITIAL_D001_OK`: PASS
- Kernel: `7.1.0-rc1-sdm845-g85f1df2a4ec7`
- State: `D001_READY`
- Supervisor PID: `158`

## Observer V2 readiness

Readiness passed before trigger:

- Channel A saw D001/COM3: PASS
- Channel B saw D001/COM3: PASS
- `OBSERVER_ALIVE`: PASS
- raw log writable: PASS
- event log writable: PASS
- timeline log writable: PASS
- error log writable: PASS

## Trigger

- Trigger count: `1`
- `TRANSITION_ACCEPTED`: PASS
- `PC3A_R2_TRIGGER_RC=0`: PASS
- Exact trigger timestamp: **NOT CAPTURED**
- Trigger evidence file timestamp: `2026-09-23T00:54:01`

## Observer V2 coverage result

Observer V2 ran from `00:53:04.419` to `00:56:07.550` and wrote all four
required log classes. It remained alive through the expected transition
window, but its actual sampling was not 200 ms:

- Channel A `Get-PnpDevice` plus property enrichment: `16.6–17.1 s` per query.
- Channel B CIM query: `1.26–1.52 s`.
- Channel A and B were executed serially, not concurrently.
- Effective completed snapshot cycle: approximately `18 s`.
- `OBSERVER_ALIVE` markers appeared approximately every `18 s`, not every
  second.

Only the initial D001/COM3 records were captured. No D001 removal, D004
parent, D004 ACM child, D004 COM, or D001 return event was captured by V2.

Therefore the host timeline remains **NOT VERIFIED**. This run cannot support
the conclusion that Windows failed to enumerate D004.

## Device-side and recovery result

The device-side log did show the complete sequence, using relative device time:

```text
D001_READY
→ TRANSITION_REQUESTED
→ D001_UNBINDING
→ D004_BINDING
→ D004_ACM_ACTIVE
→ D004_HOLD
→ D004_UNBINDING
→ D001_RESTORING
→ D001_RECOVERED
→ D001_READY
```

The D004 hold was approximately 10 seconds by device-local timestamps.
D001 recovery shell, correct kernel, final `D001_READY`, advancing heartbeat,
and `32.7` seconds of post-recovery stability all passed.

## Interpretation

Observed: PC3A device-side transition and D001 recovery succeeded again.

Observed: Observer V2 did not terminate or lose its output files, but its
property-enrichment query blocked the two channels long enough to miss the
transition window.

Not proven: D004 host enumeration, D004 ACM/COM health, or host-visible hold
duration.

Core isolation answer: **UNKNOWN**.

No retry, second trigger, manual repair, or PC3B operation was performed.
