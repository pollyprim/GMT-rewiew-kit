#!/usr/bin/env bash
set -euo pipefail

# Run from the official GMT repository directory after applying patch_sim2sim.py.
# Example:
# bash /path/to/gmt-experiment-kit/run_baseline.sh
mkdir -p ../../results/gmt

python sim2sim.py --robot g1 --motion_file walk_stand.pkl --duration 8 \
  --metrics_csv ../../results/gmt/walk_base.csv

python sim2sim.py --robot g1 --motion_file airkick_stand.pkl --duration 8 \
  --metrics_csv ../../results/gmt/airkick_base.csv

echo "Baseline runs finished. Analyze from project root:"
echo "python scripts/analyze_results.py results/gmt/*.csv --out results/gmt/analysis"
