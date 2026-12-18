"""Read-only cron check for an active run directory. No app restarts."""
import argparse
from datetime import datetime, timezone
from pathlib import Path
import sys
import time


def check(folder, max_age):
    meta = (folder / "run.txt").read_text(encoding="utf8")
    if "MONITOR_ERROR=" in meta:
        return "ERROR", "observer failure"
    path = folder / "monitor.csv"
    with path.open("rb") as f:
        if b"rss_kib" not in f.readline() or not f.readline().endswith(b"\n"):
            return "ERROR", "no complete sample"
    if "OBSERVATION=" in meta:
        return "FINISHED", "check app outcome in run.txt"
    age = time.time() - path.stat().st_mtime
    return ("OK" if 0 <= age <= max_age else "STALE"), f"sample_age_s={age:.1f}"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--max-age", type=int, default=10)
    args = parser.parse_args()
    if args.max_age <= 0:
        parser.error("--max-age must be positive")
    try:
        status, detail = check(args.folder.resolve(strict=True), args.max_age)
    except OSError as exc:
        status, detail = "ERROR", str(exc)
    print(datetime.now(timezone.utc).isoformat(), args.folder, status, detail)
    sys.exit(int(status in ("ERROR", "STALE")))
