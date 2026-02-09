#!/usr/bin/env bash
#
# run_benchmark.sh: run fork/exit benchmarks at multiple process counts
#
# Usage: ./run_benchmark.sh <label> [path_to_benchmark]
#

set -euo pipefail

LABEL="${1:?Usage: $0 <label> [path_to_benchmark]}"
BENCH="${2:-./fork_exit_bench}"

RUNS=5
NS=(500 2000 5000 10000 20000)

for N in "${NS[@]}"; do
    "$BENCH" "$N" "$RUNS"
done
