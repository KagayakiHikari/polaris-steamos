# N29 CPU comparison readout

Date: 2026-10-07. This readout separates completed 300-second single-BIG cases from incomplete dual-cluster requests. The 10-second screen rows in the source CSV are not used here. Throughput is reported only where the 300-second case completed and the analyzer produced a rankable measurement.

| Run | Requested caps | Outcome / elapsed | Peak thermal | Battery | Throughput |
|---|---|---|---:|---:|---:|
| BIG 902.4 MHz, 300 s | policy4 902400 kHz | completed, 300 s | 47.8 °C | peak 38.3 °C | 3,265,650 work units/s |
| BIG 1056 MHz, 300 s (r2) | policy4 1056000 kHz | completed, 300 s | 49.1 °C | peak 39.3 °C | 3,823,247 work units/s |
| dual8 902.4 MHz BIG, 300 MHz LITTLE, requested 900 s | policy4 902400 / policy0 300000 kHz | HOLD, interrupted at 791.634 s | observed max 49.8 °C | last complete sample 39.8 °C; exact trigger not retained | unavailable; incomplete |
| dual8 825.6 MHz BIG, 300 MHz LITTLE, requested 900 s | policy4 825600 / policy0 300000 kHz | HOLD, interrupted at 793.820 s | observed max 49.5 °C | raw 40.0 °C guard reading captured; HOLD at `t >= 400` | unavailable; incomplete |

The two completed BIG-only rows are isolated 300-second runs. Within those conditions, 902.4 MHz had lower observed peak temperatures and lower measured throughput than 1056 MHz. Treat 902.4 MHz as the lower-temperature reference candidate for the next bounded CPU case; this is not a universal performance ranking, sustained multi-cluster qualification, or production profile. The dual8 HOLD cases provide thermal/battery boundary observations only; their partial throughput must not be compared to completed cases.

Caps were restored successfully after both dual8 stops (`restore.rc=0`). The 902.4 MHz dual case did not retain its exact battery trigger reading; do not infer it from the last sample. The 825.6 MHz dual case retained the raw 40.0 °C battery stop observation. No 10-second row is included in this comparison.

## Provenance

- CSV: frequency-temperature-comparison-v3.csv（本地归档）
- Completed BIG 902.4 MHz: firstcase-analysis.json（本地归档）
- Completed BIG 1056 MHz r2: big-1056000-sustain300-r2-analysis.json（本地归档）
- Dual8 902.4 MHz HOLD details: dual-first-run-review.json（本地归档）
- Dual8 825.6 MHz HOLD details: r2-run-review.json（本地归档）
