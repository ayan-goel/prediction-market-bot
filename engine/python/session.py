"""Run a finite pilot, appending new listings while leaving the scored cohort fixed."""

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path


def run(
    binary, manifest, output, seconds, policy="baseline", fixed=False, references=None
):
    # Only the native recorder needs signing credentials. Public discovery gets a clean environment.
    args = [binary, manifest, output, str(seconds)]
    if references:
        args += ["--references", references]
    child = subprocess.Popen(args + ["--policy", policy])
    public = {k: v for k, v in os.environ.items() if not k.startswith("KALSHI_")}
    iteration = 0
    due = time.monotonic() + 900
    lookup = None
    try:
        while True:
            try:
                return child.wait(timeout=60)
            except subprocess.TimeoutExpired:
                # Resolution checks run independently of slow discovery and never inherit keys.
                if lookup is None or lookup.poll() is not None:
                    lookup = subprocess.Popen(
                        [
                            sys.executable,
                            Path(__file__).with_name("public_results.py"),
                            output,
                            manifest,
                        ],
                        env=public,
                    )
                if fixed or time.monotonic() < due:
                    continue
                due = time.monotonic() + 900
                iteration += 1
                # Re-scan all pages periodically to catch activity changes on older listings.
                cmd = [
                    sys.executable,
                    Path(__file__).with_name("universe.py"),
                    manifest,
                ]
                if iteration % 6:
                    cmd.append("--recent")
                try:
                    subprocess.run(cmd, env=public, check=True, timeout=600)
                except (subprocess.SubprocessError, OSError):
                    print(
                        "Refresh failed, retaining the prior manifest",
                        file=sys.stderr,
                        flush=True,
                    )
    finally:
        if lookup and lookup.poll() is None:
            lookup.terminate()
            lookup.wait()
        if child.poll() is None:
            child.terminate()
            child.wait()


if __name__ == "__main__":
    from forward.deadline import arm
    arm()
    parser = argparse.ArgumentParser()
    parser.add_argument("binary", type=Path)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("seconds", type=int)
    parser.add_argument(
        "--fixed",
        action="store_true",
        help="disable additions to the starting universe",
    )
    parser.add_argument("--references", type=Path)
    parser.add_argument(
        "--policy",
        choices=["baseline", "flow", "protected", "inventory", "selective"],
        default="baseline",
    )
    args = parser.parse_args()
    sys.exit(run(**vars(args)))
