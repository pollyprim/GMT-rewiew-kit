#!/usr/bin/env bash
set -euo pipefail
# Run from the official GMT repository directory after applying the patch.
# First inspect each clip and set --duration no longer than its duration if you
# want to evaluate a single pass rather than the MotionLib looped reference.
mkdir -p ../../results/gmt

python sim2sim.py --robot g1 --motion_file walk_stand.pkl --duration 8 \
  --metrics_csv ../../results/gmt/walk_base.csv
python sim2sim.py --robot g1 --motion_file walk_stand.pkl --duration 8 \
  --initial_hip_pitch_perturbation_deg 3 \
  --metrics_csv ../../results/gmt/walk_plus3.csv
python sim2sim.py --robot g1 --motion_file walk_stand.pkl --duration 8 \
  --initial_hip_pitch_perturbation_deg -3 \
  --metrics_csv ../../results/gmt/walk_minus3.csv
python sim2sim.py --robot g1 --motion_file airkick_stand.pkl --duration 8 \
  --metrics_csv ../../results/gmt/airkick_base.csv

echo "Runs complete. Inspect CSVs, then analyze from the experiment-kit directory:"
echo "python scripts/analyze_results.py /ABSOLUTE/PATH/TO/PROJECT/results/gmt/*.csv --out /ABSOLUTE/PATH/TO/PROJECT/results/gmt/analysis"
