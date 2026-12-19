#!/usr/bin/env python3
"""Print the duration and basic metadata of an official GMT motion .pkl."""
import argparse
import pickle
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("motion", help="Path to a trusted GMT .pkl motion file")
a = p.parse_args()
path = Path(a.motion)
with path.open("rb") as f:
    data = pickle.load(f)  # Only use trusted motion files from the official GMT repository.
fps = float(data["fps"])
frames = len(data["root_pos"])
duration = (frames - 1) / fps if frames > 1 else 0.0
print(f"file: {path.name}")
print(f"fps: {fps:g}")
print(f"frames: {frames}")
print(f"duration_s: {duration:.6f}")
print(f"dof_pos_shape: {getattr(data.get('dof_pos'), 'shape', None)}")
