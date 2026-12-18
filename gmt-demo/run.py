"""Run the official GMT demo from a pinned, separate checkout."""
import argparse
from pathlib import Path
import subprocess
import sys

repo = "https://github.com/zixuan417/humanoid-general-motion-tracking.git"
revision = "2a590de25a1eb08e47491977a738549c22f16e1f"
root = Path(__file__).resolve().parent / ("humanoid-general-motion-tracking-" + revision)
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("mode", choices=["setup", "reference", "policy"])
parser.add_argument("--motion", default="walk_stand.pkl")
args = parser.parse_args()
if args.mode == "setup":
    import tempfile
    import urllib.request
    import zipfile
    if root.exists():
        parser.error("Demo folder already exists. Use reference or policy.")
    with tempfile.TemporaryDirectory(dir=root.parent) as tmp:
        path = Path(tmp) / "gmt.zip"
        urllib.request.urlretrieve(repo[:-4] + "/archive/" + revision + ".zip", path)
        with zipfile.ZipFile(path) as archive:
            archive.extractall(tmp)
        (Path(tmp) / root.name).rename(root)
    sys.exit(0)

policy = args.mode == "policy"
script = "sim2sim.py" if policy else "view_motion.py"
if not (root / script).is_file():
    parser.error("Run python gmt-demo/run.py setup first")
if args.motion not in [p.name for p in (root / "assets/motions").glob("*.pkl")]:
    parser.error("Choose a motion from assets/motions")
cmd = [sys.executable, script]
if policy:
    cmd.extend(["--robot", "g1"])
sys.exit(subprocess.call(cmd + ["--motion", args.motion], cwd=root))

