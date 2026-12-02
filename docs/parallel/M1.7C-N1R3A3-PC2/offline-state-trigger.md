# M1.7C-N1R3A3-PC2 — State/trigger infrastructure without hardware transition

Date: 2026-09-22
Scope: offline construction and validation only

## Result

Classification: **M1.7C-N1R3A3-PC2 COMPLETE — D001 + STATE/TRIGGER INFRASTRUCTURE WITHOUT USB TRANSITION READY**

No device, Fastboot, COM, UFS, or persistent operation was performed.

## PC1 → PC2 exact diff

The only `init` addition after the unchanged PC1 idle supervisor launch is:

```sh
# PC2-only addition. State/request processing is detached from the rescue path.
/bin/sh /sbin/m1.7c-state-supervisor </dev/null >> /run/m1.7c-state-supervisor.log 2>&1 &
state_supervisor_pid=$!
pc_trace "STATE_SUPERVISOR_START_RETURNED PID=$state_supervisor_pid"
```

- D001 setup changed: **NO**
- rescue session changed: **NO**
- ttyGS0 logic changed: **NO**
- idle supervisor detach contract changed: **NO**

The PC2 init becomes byte-identical to PC1 after removing this block.

## State machine

```text
initial: D001_READY
request: REQUEST_RECEIVED
success: REQUEST_COMPLETE
failure: REQUEST_FAILED
completion: D001_READY
```

The state supervisor records PID, state, request lifecycle, result, and periodic heartbeats. Request processing is state-only and returns to `D001_READY`.

## Trigger contract

- Path: `/sbin/m1.7c-request-test`
- Request channel: `/run/m1.7c-request`
- Result channel: `/run/m1.7c-request.result`
- Lock: `/run/m1.7c-request.lock`
- Normal result: `REQUEST_COMPLETE`, exit `0`.
- Failure-control result: `REQUEST_FAILED`, exit `1`, followed by `D001_READY`.
- Duplicate result: `TEST_ALREADY_RUNNING`, exit `2`.
- Helper disconnect leaves the supervisor alive and the state returns safely.

## USB isolation

```text
ConfigFS access: NONE
UDC access: NONE
ttyGS0 manipulation: NONE
D004 code: NONE
RNDIS/NCM code: NONE
```

Static scans and runtime mock tests passed. The PC1 idle supervisor remains unchanged and is packaged unchanged.

## Offline tests

All requested gates passed: initial `D001_READY`, heartbeat, normal request acceptance, `REQUEST_RECEIVED`, `REQUEST_COMPLETE`, return to `D001_READY`, duplicate rejection, helper disconnect isolation, failure recovery, heartbeat continuity, PC1 critical-path exact diff, no hardware-control access, no D004/RNDIS/NCM code, shell syntax, newc, gzip, Android boot header, frozen kernel payload/hash, and SHA256SUMS.

## Candidate

| Item | Size | SHA-256 |
|---|---:|---|
| `boot-m1.7c-pc2-state-trigger-no-usb.img` | 13,918,208 | `de0e07c61130d21b957a17a18daf31a4affc4dd6cedfd4de5cb75d15a8eda375` |
| raw initramfs cpio | 3,998,208 | `33d03274c9b6e729b37951ba266a22f7196b90b321b4d88556799d4733da6ffb` |
| gzip initramfs | 1,811,764 | `0701f35437525dc4dbb3b1eddcffdd2dd9f9c7dd7274470a29f1cb8dc6c429f5` |
| PC2 init | 5,704 | `24123792cbc6943d3cca484034ce94541079a24e016ad565fc00603c812bac56` |
| state supervisor | 1,996 | `f0a7dad0a7691d20a861b7fcac2868ad86340da2f4b0dab22aef63854cab66f1` |
| request helper | 1,101 | `2a801eb24dce23149b97ea7e443aade66b082ba6dacc31c7c9d86db928551258` |

Boot header remains Android header v1, page size 4096, kernel size 12,098,320, ramdisk offset `0x01000000`, and the PC1 cmdline. Frozen kernel SHA-256 remains `48d6c199785bab24ce548e7c9337b5196aba42a1f325c353ea42559d9d65b408`; frozen config SHA-256 remains `e0bf575f0f126cc7362db62477ded7ff5d0024a876791db49a2e94a107add678`.
