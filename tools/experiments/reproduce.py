"""Run the optional CUDA inference workflow in the extracted scripts directory."""
from pathlib import Path
import hashlib
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
JOBS = (
    "check_motion.py",
    "supplement/run.py",
    "supplement/analyze.py",
    "supplement/review.py",
    "supplement/charts.py",
    "sea_test.py",
    "export_tables.py",
    "supplement/extended_study.py",
    "supplement/middlebury_eval.py",
    "supplement/pack_extended.py",
)


def main():
    for entry in (ROOT / "manifest.txt").read_text().splitlines():
        digest, name = entry.split("  ")
        if not (ROOT / name).is_file():
            sys.exit(f"Missing {name}. See README.md for input locations.")
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest:
            sys.exit(f"Checksum mismatch for {name}")
    for name in ("core/raft.py", "config/eval/spring-S.json", "custom/image1.jpg", "custom/image2.jpg"):
        if not (ROOT / "repos/sea" / name).is_file():
            sys.exit(f"Missing repos/sea/{name}. See README.md for the upstream revision.")
    (ROOT / "results").mkdir(exist_ok=True)
    for job in JOBS:
        print(f"Running {job}", flush=True)
        subprocess.run([sys.executable, "-u", str(ROOT / job)], cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
