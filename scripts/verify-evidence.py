import argparse
import csv
from pathlib import Path
import re


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify_boot(directory):
    reasons = {
        "no-home": "Critical Env 'AGENT_HOME' is missing",
        "wrong-port": "Port mismatch (Expected 15034, Got 15035)",
        "no-upload": "Directory not found:",
        "no-key-dir": "File not found:",
        "wrong-key": "Invalid Content in secret.key",
        "no-log-write": "cannot write to",
        "low-mem": "MEMORY_LIMIT too low (49MB)",
        "high-cpu": "CPU_MAX_OCCUPY invalid (101%)",
        "bad-bool": "Invalid MULTI_THREAD_ENABLE: 'maybe'",
    }
    for name, reason in reasons.items():
        log = (directory / f"{name}.log").read_text(encoding="utf-8")
        first = re.search(r"^\s*>>> (.+)$", log[log.index("[FAIL]"):], re.M) if "[FAIL]" in log else None
        require(first and reason in first[1] and "System Boot Failed" in log
                and log.rstrip().endswith("WAIT_STATUS=1"), f"Unexpected boot failure: {name}")
    for value in ("yes", "no", "1", "0"):
        log = (directory / f"{value}.log").read_text(encoding="utf-8")
        require("All Boot Checks Passed!" in log, f"Boot alias: {value}")
    print("Boot checks passed (9 rejection reasons, 4 accepted aliases).")


def load_run(root, name):
    directory = root / name
    read = lambda file: (directory / file).read_text(encoding="utf-8")
    meta = read("run.txt")
    log = read("stdout.log")
    tools = read("system.log")
    require("All Boot Checks Passed!" in log, f"{name}: boot checks")
    require(not read("monitor.stderr").strip(), f"{name}: monitor emitted errors")
    settings = re.search(r"MEMORY_LIMIT=(\d+) CPU_MAX_OCCUPY=(\d+) MULTI_THREAD_ENABLE=(\w+)", meta)
    result = re.search(r"OBSERVATION=(\w+) ELAPSED_S=([\d.]+) WAIT_STATUS=(\d+)", meta)
    require(settings is not None and result is not None, f"{name}: incomplete run metadata")
    launcher = re.search(r"LAUNCHER_PID=(\d+)", meta)[1]
    samples = list(csv.DictReader(read("monitor.csv").splitlines()))
    candidates = {row["pid"] for row in samples if row["ppid"] == launcher}
    require(candidates, f"{name}: application child PID missing")
    # Baseline evidence describes a single application worker. Never guess by RSS.
    identities = {(r["pid"], r.get("start_ticks")) for r in samples if r["pid"] != launcher}
    require(len(identities) == 1, f"{name}: ambiguous workers {identities}, inspect per-PID results")
    child = next(iter(candidates))
    rows = [row for row in samples if row["pid"] == child]
    observation, seconds, status = result.groups()
    return {
        "settings": settings.groups(), "log": log, "tools": tools, "seconds": float(seconds),
        "observed": observation, "status": int(status), "pid": child, "rows": rows,
        "rss": max(int(r["rss_kib"]) for r in rows),
    }


def compare(root):
    runs = {name: load_run(root, name)
            for name in ("oom-before", "oom-after", "cpu-before", "cpu-after", "deadlock-before", "deadlock-after")}
    for name, pair, expected in [
        ("oom", ("50", "200"), ("40", "false")),
        ("cpu", ("100", "40"), ("512", "false")),
        ("deadlock", ("true", "false"), ("512", "40")),
    ]:
        before, after = runs[name + "-before"], runs[name + "-after"]
        axis = ("oom", "cpu", "deadlock").index(name)
        for run, value in zip((before, after), pair):
            settings = run["settings"]
            require(settings[axis] == value and settings[:axis] + settings[axis + 1:] == expected,
                    f"{name}: settings differ from comparison design")

    before, after = runs["oom-before"], runs["oom-after"]
    for run in (before, after):
        require(run["observed"] == "exited_during_window" and run["status"] == 137, "OOM: termination status")
        require("Memory limit exceeded" in run["log"] and "Self-terminating process" in run["log"], "OOM: guard log")
        require(run["rss"] > 2 * int(run["rows"][0]["rss_kib"]), "OOM: RSS did not grow")
    require(after["seconds"] > before["seconds"] and after["rss"] > before["rss"], "OOM: comparison")

    before, after = runs["cpu-before"], runs["cpu-after"]
    require(before["status"] == 143 and before["observed"] == "exited_during_window", "CPU: baseline missed exit")
    require("CPU Threshold Violated!" in before["log"], "CPU: threshold log")
    require(after["observed"] == "alive_at_deadline" and after["seconds"] > before["seconds"], "CPU: survival comparison")
    require("CPU Threshold Violated!" not in after["log"], "CPU: mitigation logged a violation")
    require(any(float(r["elapsed_s"]) > 5 and r["process_cpu_pct"] not in ("0.0", "NA") for r in before["rows"]),
            "CPU: busy samples missing after boot")

    before, after = runs["deadlock-before"], runs["deadlock-after"]
    require(before["observed"] == after["observed"] == "alive_at_deadline", "Deadlock: process exited during observation")
    for worker, owned, requested in (("1", "Shared_Memory_A", "Socket_Pool_B"),
                                     ("2", "Socket_Pool_B", "Shared_Memory_A")):
        prefix = f"[Worker-Thread-{worker}] "
        held = before["log"].find(f"{prefix}LOCK ACQUIRED: [{owned}]")
        waited = before["log"].find(f"{prefix}WAITING for [{requested}]")
        require(0 <= held < waited, f"Deadlock: worker {worker} ownership and wait order")
    plateau = [r for r in before["rows"] if float(r["elapsed_s"]) >= 15]
    require(len(plateau) >= 2 and len({(r["rss_kib"], r["cpu_ticks"]) for r in plateau}) == 1,
            "Deadlock: RSS and CPU ticks did not plateau")
    require("futex_wait_queue" in before["tools"], "Deadlock: wait channel")
    require("All tasks completed." in after["log"] and "Status: BLOCKED" not in after["log"], "Deadlock: progress after mitigation")

    for name, run in runs.items():
        print(f'{name:16} PID={run["pid"]:>5} RSS_max={run["rss"]:>7} KiB   '
              f'{run["seconds"]:>6.2f}s  {run["observed"]}  wait={run["status"]}')

    if (root / "console").is_dir():
        require("SELF-TERMINATED (Memory Limit Exceeded)" in (root / "console/oom.log").read_text(), "PTY OOM message")
        require("WATCHDOG: INITIATING EMERGENCY ABORT (SIGTERM)" in (root / "console/cpu.log").read_text(), "PTY CPU message")
        require("oom_kill 0" in (root / "kernel-oom.txt").read_text(), "Kernel OOM counter")
        normal = load_run(root, "scheduling-app")
        sequence = re.findall(r"\[Thread-([ABC])\] Task (Started|Completed)", normal["log"])
        require(sequence == [(task, event) for task in "ABC" for event in ("Started", "Completed")], "Scheduling log order")
        require("SCHED_OTHER" in normal["tools"], "Application scheduler policy")
        require((root / "rr-verified/rr-meta.txt").read_text().count("SCHED_RR") == 3, "RR control policies")
        verify_boot(root / "boot-checks")
    print("Evidence verification passed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("--boot-only", action="store_true")
    args = parser.parse_args()
    if args.boot_only:
        verify_boot(args.root)
    else:
        compare(args.root)
