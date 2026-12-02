#!/bin/sh
set -eu
src=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
cc -O2 -std=c11 -Wall -Wextra -Werror -pthread "$src/cpu_int_bench.c" -o "$tmp/cpu-throughput"
cpus=$(python3 -c 'import os; print(",".join(map(str, sorted(os.sched_getaffinity(0))[:4])))')
[ "$(printf '%s' "$cpus" | awk -F, '{print NF}')" = 4 ]
"$tmp/cpu-throughput" 3 "$cpus" > "$tmp/throughput.csv"
python3 - "$tmp/throughput.csv" "$cpus" <<'PY'
import csv
import sys
from pathlib import Path

path = Path(sys.argv[1])
expected_cpus = [int(x) for x in sys.argv[2].split(",")]
metadata = done = None
header = None
rows = []
for line in path.read_text().splitlines():
    if line.startswith("#META "):
        metadata = dict(part.split("=", 1) for part in line[6:].split() if "=" in part)
    elif line.startswith("#DONE "):
        done = dict(part.split("=", 1) for part in line[6:].split() if "=" in part)
    elif line and not line.startswith("#"):
        if header is None:
            header = next(csv.reader([line]))
        else:
            rows.append(dict(zip(header, next(csv.reader([line])))))
assert metadata["requested_seconds"] == "3"
assert metadata["workers"] == "4"
assert done["status"] == "complete"
assert int(done["rows"]) == len(rows) == 12
assert header == ["elapsed_s", "interval_s", "worker_index", "cpu", "work_units", "checksum_hex"]
seconds = sorted({int(row["elapsed_s"]) for row in rows})
assert seconds == [1, 2, 3], seconds
for second in seconds:
    batch = [r for r in rows if int(r["elapsed_s"]) == second]
    assert sorted(int(r["cpu"]) for r in batch) == expected_cpus
    assert all(float(r["interval_s"]) > 0 and int(r["work_units"]) > 0 for r in batch)
    assert all(int(r["checksum_hex"], 16) != 0 for r in batch)
print("CPU_BENCH_HOST_SMOKE_PASS seconds=1,2,3 workers=4")
PY
if "$tmp/cpu-throughput" 901 "$cpus" >/dev/null 2>&1; then
  echo "duration upper bound was not enforced" >&2
  exit 1
fi
if "$tmp/cpu-throughput" 1 "$cpus,$(printf '%s' "$cpus" | cut -d, -f1)" >/dev/null 2>&1; then
  echo "duplicate CPU was not rejected" >&2
  exit 1
fi
echo CPU_BENCH_ARGUMENT_NEGATIVES_PASS
