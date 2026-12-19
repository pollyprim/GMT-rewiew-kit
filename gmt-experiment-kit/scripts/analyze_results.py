#!/usr/bin/env python3
"""Summarize GMT CSV logs and generate plots. Dependencies: numpy, matplotlib."""
from pathlib import Path
import argparse
import csv
import math
import statistics

import numpy as np
import matplotlib.pyplot as plt

def load_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise ValueError(f"No data rows in {path}")
    return rows

def f(row, key):
    return float(row[key])

def summarize(path, rows):
    t = np.array([f(r, "time_s") for r in rows], dtype=float)
    jrmse = np.array([f(r, "joint_rmse_rad") for r in rows], dtype=float)
    jmae = np.array([f(r, "joint_mae_rad") for r in rows], dtype=float)
    berr = np.array([f(r, "base_position_error_m") for r in rows], dtype=float)
    z = np.array([f(r, "base_z_m") for r in rows], dtype=float)
    fall = any(int(float(r["fall_flag"])) for r in rows)
    # Integrate the time series, rather than averaging frames blindly if sample
    # spacing ever changes. For uniform sampling this is almost the same as mean.
    duration = float(t[-1] - t[0]) if len(t) > 1 else 0.0
    return {
        "file": path.name,
        "motion": rows[0].get("motion", ""),
        "initial_hip_pitch_perturbation_deg": f(rows[0], "initial_hip_pitch_perturbation_deg"),
        "samples": len(rows),
        "duration_s": duration,
        "joint_rmse_mean_rad": float(np.sqrt(np.mean(jrmse ** 2))),
        "joint_mae_mean_rad": float(np.mean(jmae)),
        "base_position_rmse_m": float(np.sqrt(np.mean(berr ** 2))),
        "base_position_error_max_m": float(np.max(berr)),
        "minimum_base_height_m": float(np.min(z)),
        "fall_detected": int(fall),
    }, t, jrmse, berr

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs", nargs="+", help="CSV files produced by patched sim2sim.py")
    ap.add_argument("--out", default="analysis", help="Directory for summary and plots")
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    summaries = []
    per_joint_rows = []
    plot_data = []
    for item in args.inputs:
        p = Path(item)
        rows = load_csv(p)
        summary, t, jrmse, berr = summarize(p, rows)
        summaries.append(summary)
        error_columns = [k for k in rows[0].keys() if k.startswith("q_error_") and k.endswith("_rad")]
        joint_row = {"file": p.name, "motion": rows[0].get("motion", ""),
                     "initial_hip_pitch_perturbation_deg": rows[0].get("initial_hip_pitch_perturbation_deg", "")}
        for col in error_columns:
            vals = np.array([float(r[col]) for r in rows], dtype=float)
            joint_row[col.replace("q_error_", "rmse_")] = float(np.sqrt(np.mean(vals ** 2)))
        per_joint_rows.append(joint_row)
        plot_data.append((p.stem, t, jrmse, berr))
    fields = list(summaries[0].keys())
    with (out / "summary.csv").open("w", newline="", encoding="utf-8") as fobj:
        writer = csv.DictWriter(fobj, fieldnames=fields)
        writer.writeheader()
        writer.writerows(summaries)

    if per_joint_rows:
        joint_fields = list(per_joint_rows[0].keys())
        with (out / "per_joint_rmse.csv").open("w", newline="", encoding="utf-8") as fobj:
            writer = csv.DictWriter(fobj, fieldnames=joint_fields)
            writer.writeheader()
            writer.writerows(per_joint_rows)

    plt.figure()
    for name, t, jrmse, _ in plot_data:
        plt.plot(t, jrmse, label=name)
    plt.xlabel("Simulation time (s)")
    plt.ylabel("Instantaneous joint RMSE (rad)")
    plt.title("GMT tracking error over time")
    plt.grid(True)
    plt.legend()
    plt.tight_layout()
    plt.savefig(out / "joint_rmse_vs_time.png", dpi=180)
    plt.close()

    plt.figure()
    for name, t, _, berr in plot_data:
        plt.plot(t, berr, label=name)
    plt.xlabel("Simulation time (s)")
    plt.ylabel("Base position error (m)")
    plt.title("Reference-vs-actual root position error")
    plt.grid(True)
    plt.legend()
    plt.tight_layout()
    plt.savefig(out / "base_position_error_vs_time.png", dpi=180)
    plt.close()

    print(f"Saved {out / 'summary.csv'}")
    if per_joint_rows:
        print(f"Saved {out / 'per_joint_rmse.csv'}")
    print(f"Saved plots in {out}")
    for s in summaries:
        print(
            f"{s['file']}: joint RMSE={s['joint_rmse_mean_rad']:.4f} rad, "
            f"base RMSE={s['base_position_rmse_m']:.4f} m, "
            f"fall={bool(s['fall_detected'])}, duration={s['duration_s']:.2f} s"
        )

if __name__ == "__main__":
    main()
