"""Run a finite pilot, appending new listings while leaving the scored cohort fixed."""

import argparse
import os
import subprocess
import sys
from pathlib import Path


def run(binary, manifest, output, seconds):
    # Only the native recorder needs signing credentials. Public discovery gets a clean environment.
    child = subprocess.Popen([binary, manifest, output, str(seconds)])
    public = {k: v for k, v in os.environ.items() if not k.startswith("KALSHI_")}
    iteration = 0
    try:
        while True:
            try:
                return child.wait(timeout=900)
            except subprocess.TimeoutExpired:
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
        if child.poll() is None:
            child.terminate()
            child.wait()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("binary", type=Path)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("seconds", type=int)
    args = parser.parse_args()
    sys.exit(run(**vars(args)))
