#!/usr/bin/env bash
set -euo pipefail
# Run from official GMT repository directory. Run videos separately from metrics.
python sim2sim.py --robot g1 --motion_file walk_stand.pkl --duration 8 --record_video
python sim2sim.py --robot g1 --motion_file airkick_stand.pkl --duration 8 --record_video

echo "Look in mujoco_videos/ for the recorded clips."
