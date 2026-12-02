# N28 diagnostic closeout handoff

Date: 2026-10-07

The closeout evidence archive was verified at 204,800 bytes with SHA-256 `069075d956f26e5b62ce8f75802e1eb59bbe0963a4b91b760c319e814850bbf8`. A pre-extraction member audit found 113 entries totaling 111,282 payload bytes: no duplicate names, absolute or parent-traversal paths, symlinks, hardlinks, or special files. The archive was extracted to the new isolated `artifacts/N28-DIAGNOSTICS-CLOSEOUT-20261007/verified-evidence` directory using exclusive file creation. Machine-readable review is in `verification.json`; computed run summaries are in `analysis.json`.

| Run | Peak device thermal zone | Battery peak | Result and measured duration |
|---|---:|---:|---|
| `runpaths-r1` | 45.1 °C, zone 5 | 37.3 °C | Helper and outer return codes 0; 3.42 s by uptime endpoints. |
| `logger-r1` | 45.8 °C, zone 5 | 37.3 °C | Helper and outer return codes 0; 2.91 s. Static logger output contains both “Log opened” and the diagnostic marker. Logger source status was 0. Helper stderr also reports failure to remove a non-empty temporary `srt-fifo` directory; this did not change the successful return codes. |
| `steam-little-r1` | 50.1 °C, zone 5 | 37.5 °C | Thermal/memory guard wrote `THERMAL_OR_MEMORY_HOLD`; outer return code 1 and Gamescope return code 134. Temperature samples span 13.5 s; process elapsed time is not recorded. Treat the guard stop as the first observed stop condition, not a Steam failure. CPU-cap and render-state restore records both report 0. |
| `idle-r1` | 49.1 °C, zone 6 | 37.5 °C | Outer, Gamescope, and client return codes all 0; client interval 20.01 s. The temperature sample window spans 24.1 s. |

The Steam UI has not been accepted or demonstrated. The `runpaths-r1` and `logger-r1` results are isolated helper checks only. The `idle-r1` 20-second sample is a successful idle control. Its process CPU figures are `ps` lifetime/cumulative percentages, so they do not establish instantaneous CPU use or a busy loop; use the separately captured interval CPU samples for that question.

The archive records normal restoration files for both thermal/idle runs. The parent reports that the temporary port-18892 proxy cleanup ownership file is gone and NFS remains available. Device/service state was not changed as part of this host-side review, and `CURRENT_BASELINE` was not modified. Continue the root-owned CPU-duration tests using the existing stop guards; this closeout is not evidence to start Steam UI or claim stage acceptance.

The exact verified archive, extracted read-only evidence, extraction verifier, analyzer, and JSON records are under `artifacts/N28-DIAGNOSTICS-CLOSEOUT-20261007/`. `CLOSEOUT_SHA256SUMS` records their hashes.
