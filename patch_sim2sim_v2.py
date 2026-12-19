#!/usr/bin/env python3
"""Patch the compact GMT sim2sim.py variant for CSV tracking metrics."""
from pathlib import Path
import sys


def replace_once(text: str, old: str, new: str, label: str) -> str:
    n = text.count(old)
    if n != 1:
        raise RuntimeError(f"Expected exactly one occurrence of {label}, found {n}; no file written")
    return text.replace(old, new, 1)


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python patch_sim2sim_v2.py /path/to/humanoid-general-motion-tracking")
    repo = Path(sys.argv[1]).resolve()
    target = repo / "sim2sim.py"
    if not target.is_file():
        raise SystemExit(f"sim2sim.py not found: {target}")

    text = target.read_text(encoding="utf-8")
    if "GMT_EXPERIMENT_METRICS_V2" in text:
        print("Already patched (GMT_EXPERIMENT_METRICS_V2); no changes made.")
        return

    original = text
    patches = [
        (
            "import argparse, os, time\n",
            "import argparse, os, time, csv\nfrom pathlib import Path\n",
            "imports",
        ),
        (
            '    def __init__(self, policy_path, motion_path, robot_type="g1", device="cuda", record_video=False):\n',
            '    def __init__(self, policy_path, motion_path, robot_type="g1", device="cuda", record_video=False, metrics_csv=None, sim_duration=60.0, initial_hip_pitch_perturbation_deg=0.0, fall_height=0.45):\n',
            "constructor signature",
        ),
        (
            "        self.record_video = record_video\n        self.motion_path = motion_path\n",
            "        self.record_video = record_video\n        self.motion_path = motion_path\n        self.metrics_csv = metrics_csv\n        self.initial_hip_pitch_perturbation_deg = float(initial_hip_pitch_perturbation_deg)\n        self.fall_height = float(fall_height)\n        self.metric_rows = []  # GMT_EXPERIMENT_METRICS_V2\n",
            "metrics configuration",
        ),
        (
            "        self.sim_duration = 60.0\n",
            "        self.sim_duration = float(sim_duration)\n",
            "simulation duration",
        ),
        (
            "        mujoco.mj_resetDataKeyframe(self.model, self.data, 0)\n        mujoco.mj_step(self.model, self.data)\n",
            "        mujoco.mj_resetDataKeyframe(self.model, self.data, 0)\n"
            "        # Controlled initial-state perturbation; zero preserves baseline.\n"
            "        if self.initial_hip_pitch_perturbation_deg != 0.0:\n"
            "            delta = np.deg2rad(self.initial_hip_pitch_perturbation_deg)\n"
            "            # G1 has 23 joint coordinates at the tail of qpos; hip pitches are 0 and 6.\n"
            "            self.data.qpos[-self.num_dofs + 0] += delta\n"
            "            self.data.qpos[-self.num_dofs + 6] += delta\n"
            "            mujoco.mj_forward(self.model, self.data)\n"
            "        mujoco.mj_step(self.model, self.data)\n",
            "initial state reset",
        ),
        (
            "                mimic_obs = self._get_mimic_obs(curr_timestep)\n",
            "                mimic_obs = self._get_mimic_obs(curr_timestep)\n"
            "\n"
            "                # Optional measurement only: does not alter policy observations/actions.\n"
            "                if self.metrics_csv:\n"
            "                    motion_ids = torch.zeros(1, dtype=torch.int, device=self.device)\n"
            "                    motion_times = torch.tensor([curr_timestep * self.control_dt], dtype=torch.float32, device=self.device)\n"
            "                    ref_frame = self._motion_lib.calc_motion_frame(motion_ids, motion_times)\n"
            "                    ref_root_pos = ref_frame[0].detach().cpu().numpy().reshape(-1, 3)[0]\n"
            "                    ref_dof_pos = ref_frame[4].detach().cpu().numpy().reshape(-1, self.num_dofs)[0]\n"
            "                    actual_root_pos = self.data.qpos[:3].astype(np.float64).copy()\n"
            "                    rpy_metrics = quatToEuler(quat)\n"
            "                    joint_error = dof_pos.astype(np.float64) - ref_dof_pos.astype(np.float64)\n"
            "                    base_error = actual_root_pos - ref_root_pos\n"
            "                    row = {\n"
            '                        "time_s": float(curr_timestep * self.control_dt),\n'
            '                        "motion": os.path.basename(self.motion_path),\n'
            '                        "initial_hip_pitch_perturbation_deg": self.initial_hip_pitch_perturbation_deg,\n'
            '                        "base_x_m": float(actual_root_pos[0]), "base_y_m": float(actual_root_pos[1]), "base_z_m": float(actual_root_pos[2]),\n'
            '                        "ref_base_x_m": float(ref_root_pos[0]), "ref_base_y_m": float(ref_root_pos[1]), "ref_base_z_m": float(ref_root_pos[2]),\n'
            '                        "base_position_error_m": float(np.linalg.norm(base_error)),\n'
            '                        "base_roll_rad": float(rpy_metrics[0]), "base_pitch_rad": float(rpy_metrics[1]),\n'
            '                        "joint_rmse_rad": float(np.sqrt(np.mean(joint_error ** 2))),\n'
            '                        "joint_mae_rad": float(np.mean(np.abs(joint_error))),\n'
            '                        "fall_flag": int(actual_root_pos[2] < self.fall_height),\n'
            "                    }\n"
            "                    for j, name in enumerate(self.dof_names):\n"
            '                        row[f"q_ref_{name}_rad"] = float(ref_dof_pos[j])\n'
            '                        row[f"q_actual_{name}_rad"] = float(dof_pos[j])\n'
            '                        row[f"q_error_{name}_rad"] = float(joint_error[j])\n'
            "                    self.metric_rows.append(row)\n"
            "                    if row[\"fall_flag\"]:\n"
            "                        break  # Stop after recording the first fall sample.\n",
            "control-step metrics",
        ),
        (
            "        self.viewer.close()\n        if self.record_video:\n            mp4_writer.close()\n",
            "        self.viewer.close()\n"
            "        if self.record_video:\n"
            "            mp4_writer.close()\n"
            "        if self.metrics_csv and self.metric_rows:\n"
            "            output_path = Path(self.metrics_csv)\n"
            "            output_path.parent.mkdir(parents=True, exist_ok=True)\n"
            "            fieldnames = list(self.metric_rows[0].keys())\n"
            '            with output_path.open("w", newline="", encoding="utf-8") as f:\n'
            "                writer = csv.DictWriter(f, fieldnames=fieldnames)\n"
            "                writer.writeheader()\n"
            "                writer.writerows(self.metric_rows)\n"
            '            print(f"Saved tracking metrics: {output_path} ({len(self.metric_rows)} control samples)")\n',
            "CSV output",
        ),
        (
            "    parser.add_argument('--record_video', action='store_true')\n    parser.add_argument('--motion_file', type=str, default=\"walk_stand.pkl\")\n",
            "    parser.add_argument('--record_video', action='store_true')\n"
            "    parser.add_argument('--metrics_csv', type=str, default=None, help='Optional CSV path for tracking metrics')\n"
            "    parser.add_argument('--duration', type=float, default=60.0, help='Maximum simulation duration in seconds')\n"
            "    parser.add_argument('--initial_hip_pitch_perturbation_deg', type=float, default=0.0, help='Add this angle to both hip-pitch joints at t=0')\n"
            "    parser.add_argument('--fall_height', type=float, default=0.45, help='Flag a fall when base z drops below this height in metres')\n"
            "    parser.add_argument('--motion_file', type=str, default=\"walk_stand.pkl\")\n",
            "CLI arguments",
        ),
        (
            "    env = HumanoidEnv(policy_path=jit_policy_pth, motion_path=motion_file, robot_type=args.robot, device=device, record_video=args.record_video)\n",
            "    env = HumanoidEnv(policy_path=jit_policy_pth, motion_path=motion_file, robot_type=args.robot, device=device, record_video=args.record_video, metrics_csv=args.metrics_csv, sim_duration=args.duration, initial_hip_pitch_perturbation_deg=args.initial_hip_pitch_perturbation_deg, fall_height=args.fall_height)\n",
            "environment constructor call",
        ),
    ]

    try:
        for old, new, label in patches:
            text = replace_once(text, old, new, label)
    except Exception as exc:
        raise SystemExit(f"Patch aborted: {exc}")

    backup = target.with_suffix(".py.gmt-original")
    if not backup.exists():
        backup.write_text(original, encoding="utf-8")
    target.write_text(text, encoding="utf-8")
    print(f"Patched: {target}")
    print(f"Backup:  {backup}")
    print("Next: python3 -m py_compile sim2sim.py && python3 sim2sim.py --help")


if __name__ == "__main__":
    main()
