"""Terminal demonstration of recorded or live agent-leak-app experiments."""
import argparse
import csv
from datetime import datetime
import math
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile
import time
import zipfile

HERE = Path(__file__).resolve().parent
CASES = {
    "oom-before": (50, 40, "false", 55),
    "oom-after": (200, 40, "false", 48),
    "cpu-before": (512, 100, "false", 46),
    "cpu-after": (512, 40, "false", 46),
    "deadlock-before": (512, 40, "true", 32),
    "deadlock-after": (512, 40, "false", 32),
    "scheduling-app": (512, 40, "false", 21),
}
MENU = {
    "oom": "OOM  | 메모리 한도 50 → 200 MB",
    "cpu": "CPU  | 부하 설정 100 → 40%",
    "deadlock": "교착 | 병렬 → 직렬 실행",
    "monitor": "추가 구현 · 관제 | RSS 40 MiB 연속 3회 경보",
    "schedule": "과제 보너스 · 스케줄링 | A·B·C 작업 순서",
    "all": "전체 | 세 장애 비교 · 관제 · 보너스",
}
EVENTS = {
    "oom": r"Current Heap|Memory limit exceeded|Self-terminating",
    "cpu": r"Current Load|Threshold Violated|Starting cooldown",
    "deadlock": r"LOCK ACQUIRED|WAITING for|All tasks completed",
    "schedule": r"Task Started|Task Completed|All tasks completed",
    "monitor": r"Current Heap|Memory limit exceeded",
}


LESSONS = {
    "oom": ("MEMORY_LIMIT", "50 → 200 MB", "CPU 40% · 동시 실행 끔",
            "한도 도달과 자체 종료가 늦어지는지 확인합니다. 앱 힙과 리눅스 RSS의 범위는 다릅니다."),
    "cpu": ("CPU_MAX_OCCUPY", "100 → 40%", "메모리 512 MB · 동시 실행 끔",
            "앱 부하 설정을 낮춥니다. Current Load는 앱 지표, CPU 열은 리눅스가 측정한 한 코어 기준 사용률입니다."),
    "deadlock": ("MULTI_THREAD_ENABLE", "true(켬) → false(끔)", "메모리 512 MB · CPU 40%",
                 "두 워커가 서로 기다리는지 봅니다. 프로세스가 살아 있어도 작업은 멈출 수 있습니다."),
}


def explain_exit(meta, log, observed, status):
    if observed == "alive_at_deadline":
        if "LAB_CLEANUP=" in meta:
            print("[종료 주체] 실험기(run-case.sh) · 관찰 기한까지 생존 → 정리 요청. wait 값만으로 장애로 판정하지 않습니다.")
        else:
            print("[종료 주체] 관찰 기한까지 생존 · 정리 기록 미확인")
    elif "Self-terminating process" in log and "Memory limit exceeded" in log:
        print("[종료 주체] 앱 자체 종료 · MemoryGuard가 한도 도달과 Self-terminating을 직접 기록했습니다.")
    elif "CPU Threshold Violated" in log and status == "143":
        print("[종료 주체] 앱의 CPU 보호 종료로 추정 · 위반 직후 관찰 중 종료(143). 이 로그만으로 신호 발신자는 확정할 수 없습니다.")
    else:
        print("[종료 주체] 미확인 · stdout.log와 run.txt의 마지막 기록을 대조하세요.")


def read_file(folder, filename):
    path = folder / filename
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8", errors="replace")


def samples(folder, meta):
    launcher = re.search(r"LAUNCHER_PID=(\d+)", meta)
    if not launcher:
        return []
    lines = read_file(folder, "monitor.csv").splitlines(keepends=True)
    rows = csv.DictReader(line for line in lines if line.endswith("\n"))
    return [row for row in rows if row["pid"] != launcher[1]]


def show_row(row, limit):
    rss = int(row["rss_kib"]) / 1024
    bar = "#" * min(24, round(24 * rss / limit))
    cpu = row["process_cpu_pct"]
    cpu_text = "N/A" if cpu == "NA" else cpu + "%"
    print(f'[리눅스 측정] {row["elapsed_s"]:>6}s  PID {row["pid"]:>5}  CPU {cpu_text:>6}'
          f'  RSS {rss:6.1f} MiB  |{bar:<24}|', flush=True)


def replay(folder, topic, limit, speed):
    meta = read_file(folder, "run.txt")
    rows = samples(folder, meta)
    start = datetime.fromisoformat(meta.splitlines()[0]).replace(tzinfo=None)
    timeline = []
    for line in read_file(folder, "stdout.log").splitlines():
        if re.search(EVENTS[topic], line):
            stamp = datetime.strptime(line[:23], "%Y-%m-%d %H:%M:%S,%f")
            timeline.append(((stamp - start).total_seconds(), "[앱 자체 로그] " + line))
    counts = {}
    fired = False
    last = -3
    for row in rows:
        elapsed = float(row["elapsed_s"])
        if topic == "monitor" or elapsed - last >= 2 or row is rows[-1]:
            timeline.append((elapsed, row))
            last = elapsed
        if topic == "monitor":
            pid = row["pid"]
            counts[pid] = counts.get(pid, 0) + 1 if int(row["rss_kib"]) >= 40960 else 0
            if counts[pid] == 3:
                fired = True
                timeline.append((elapsed, f"[재생 중 계산] FIRING PID {pid} · RSS ≥ 40 MiB × 3"))
    previous = 0
    for elapsed, event in sorted(timeline, key=lambda item: item[0]):
        if speed:
            time.sleep(max(0, elapsed - previous) / speed)
        previous = elapsed
        if isinstance(event, dict):
            show_row(event, limit)
        else:
            print("  ·", event, flush=True)
    return fired


def live(folder, topic, settings, binary):
    env = dict(os.environ, PYTHONUNBUFFERED="1", TZ="KST-9")
    # A classroom demo should not send notifications to an inherited webhook.
    for key in ("ALERT_GROWTH_KIB_S", "ALERT_WEBHOOK_URL", "ALERT_CPU_PCT", "ALERT_RSS_KIB", "ALERT_SAMPLES"):
        env.pop(key, None)
    if topic == "monitor":
        env.update(ALERT_GROWTH_KIB_S="1024", ALERT_RSS_KIB="40960", ALERT_SAMPLES="3")
    cmd = ["bash", str(HERE / "run-case.sh"), str(binary), str(folder), *map(str, settings)]
    env["DEMO_TRACE"] = "1"
    print("[demo.py → Bash]", shlex.join(cmd), flush=True)
    print("[인자 순서] 실행 파일 / 저장 폴더 / 메모리 MB / CPU 설정 % / 동시 실행 / 관찰 초")
    print("[기록] commands.log = 주요 명령 · stdout.log = 앱 출력 · monitor.csv = 리눅스 측정 · run.txt = 설정과 종료")
    process = subprocess.Popen(cmd, env=env, stdout=subprocess.DEVNULL, start_new_session=True)
    seen = {"commands.log": 0, "stdout.log": 0, "monitor.stderr": 0}
    sources = {"commands.log": "[실험기]", "stdout.log": "[앱 자체 로그]", "monitor.stderr": "[관제 도구]"}
    explained = set()
    count = 0
    try:
        while True:
            finished = process.poll() is not None
            rows = samples(folder, read_file(folder, "run.txt"))
            for filename in seen:
                lines = read_file(folder, filename).splitlines(keepends=True)
                for line in lines[seen[filename]:]:
                    if not finished and not line.endswith("\n"):
                        break
                    seen[filename] += 1
                    if filename != "stdout.log" or re.search(EVENTS[topic], line):
                        print(sources[filename], line.strip(), flush=True)
            for row in rows[count:]:
                pid, parent = row["pid"], row["ppid"]
                identity = (pid, row.get("start_ticks"))
                if identity not in explained:
                    explained.add(identity)
                    print(f"[monitor.sh] /proc/{parent}/task/*/children → 부모 {parent}의 자식 PID {pid} 발견")
                    print(f"[메모리] while read -r name amount _ 로 /proc/{pid}/status를 읽고 VmRSS: 두 번째 값 추출 → {row['rss_kib']} KiB")
                    print(f"[CPU] /proc/{pid}/stat의 사용자·커널 틱 증가량 ÷ getconf CLK_TCK ÷ 경과 초 × 100 · 첫 표본 N/A")
                    print(f"[시간] /proc/uptime에서 시작값을 뺀 초 · printf로 CSV 한 행 기록 후 sleep {env.get('MONITOR_INTERVAL') or '0.5'}")
                show_row(row, settings[0])
            count = len(rows)
            if finished:
                break
            time.sleep(0.25)
    finally:
        if process.poll() is None:
            process.terminate()
        process.wait()
    if process.returncode:
        raise RuntimeError(f"실행기 종료 코드 {process.returncode} · {folder}")


def result(folder):
    meta = read_file(folder, "run.txt")
    match = re.search(r"OBSERVATION=(\w+) ELAPSED_S=([\d.]+) WAIT_STATUS=(\d+)", meta)
    log = read_file(folder, "stdout.log")
    rows = samples(folder, meta)
    if not match or not rows or "All Boot Checks Passed!" not in log:
        raise RuntimeError(f"부트 또는 수집 실패 · {folder}의 run.txt, stdout.log, monitor.stderr 확인")
    observed, seconds, status = match.groups()
    alive = observed == "alive_at_deadline"
    label = "기한까지 생존 후 실험기 정리" if alive else "관측 중 종료"
    workers = {}
    for row in rows:
        key = (row["pid"], row.get("start_ticks", "기존 CSV"))
        workers.setdefault(key, []).append(row)
    for (pid, start), group in workers.items():
        cpu = [float(r["process_cpu_pct"]) for r in group if r["process_cpu_pct"] != "NA"]
        rss = max(int(r["rss_kib"]) for r in group)
        vsz = max((int(r["vsz_kib"]) for r in group if r.get("vsz_kib")), default=None)
        print(f"  부모 {group[0]['ppid']} → PID {pid} (시작 틱 {start}) · 최고 RSS {rss} KiB"
              f" · 최고 VSZ {str(vsz)+' KiB' if vsz else '미수집'} · 최고 구간 CPU {str(max(cpu))+'%' if cpu else 'NA'}")
    peak = max(int(r["rss_kib"]) for r in rows) / 1024
    print(f"  결과  {seconds}초 · {label} · wait {status} · RSS 최고 {peak:.2f} MiB")
    explain_exit(meta, log, observed, status)
    return log, alive, float(seconds), status


def present(topic, args, root):
    print(f"\n{'=' * 66}\n{MENU[topic]}", flush=True)
    if topic in LESSONS:
        variable, change, fixed, goal = LESSONS[topic]
        print(f"[바꿀 값] {variable}={change}    [고정] {fixed}")
        print("[관찰 목표]", goal)
    elif topic == "monitor":
        if args.live:
            print("[추가 경보] RSS 증가율 ≥ 1024 KiB/s 연속 3구간 · 실제 시간차 사용")
        print("[경보 기준] ALERT_RSS_KIB=40960 (40 MiB) · ALERT_SAMPLES=3 · 세 번 연속이면 FIRING")
        print("[관찰 목표] 경보는 monitor.sh가 냅니다. 앱의 메모리 보호 한도 200 MB와 구분하세요.")
    else:
        print("[관찰 목표] 앱이 A, B, C를 시작하고 완료한 순서 확인 · 설정 변경 없이 한 번 실행")
    if topic == "monitor":
        names = ["oom-after"]
    elif topic == "schedule":
        names = ["scheduling-app"]
    else:
        names = [topic + "-before", topic + "-after"]
    results = []
    fired = False
    for name in names:
        if len(names) == 2:
            phase = "변경 전" if name.endswith("-before") else "변경 후"
            print(f"\n[{phase}] {LESSONS[topic][0]}={CASES[name][('oom', 'cpu', 'deadlock').index(topic)]} · 앱 새 실행 조건")
        settings = CASES[name]
        memory, cpu, threads, duration = settings
        print(f"\n[{name}]  한도 {memory} MB · CPU 설정 {cpu}% · 동시 실행 {threads} · 최대 {duration}초", flush=True)
        if args.live:
            folder = root / ("monitor" if topic == "monitor" else name)
            live(folder, topic, settings, args.live)
        else:
            folder = root / name
            fired = replay(folder, topic, memory, args.speed)
        results.append(result(folder))
        if name == "deadlock-before":
            waits = {}
            for line in read_file(folder, "system.log").splitlines():
                fields = line.split()
                if len(fields) > 6 and fields[1].isdigit() and fields[6].startswith("futex"):
                    waits[fields[1]] = fields[6]
            if waits:
                print("  ps -L 마지막 대기 표본", " · ".join(
                    f"TID {tid} {channel}" for tid, channel in waits.items()
                ))
    before, alive, seconds, status = results[0]
    after, survived, end, code = results[-1]
    if topic == "oom":
        ok = not alive and not survived and status == code == "137" and end > seconds
        ok = ok and all("Memory limit exceeded" in log for log in (before, after))
        conclusion = f"한도 상향으로 {end - seconds:.2f}초 더 생존했지만 두 번 모두 보호 종료"
    elif topic == "cpu":
        ok = not alive and status == "143" and "Threshold Violated" in before
        ok = ok and survived and "Threshold Violated" not in after and "Starting cooldown" in after
        conclusion = "임계치 위반 후 종료 → cooldown 후 관측 기한까지 생존"
    elif topic == "deadlock":
        ok = alive and survived and "All tasks completed" not in before
        for worker, held, waiting in [(1, "Shared_Memory_A", "Socket_Pool_B"), (2, "Socket_Pool_B", "Shared_Memory_A")]:
            prefix = f"[Worker-Thread-{worker}] "
            acquired = before.find(f"{prefix}LOCK ACQUIRED: [{held}]")
            blocked = before.find(f"{prefix}WAITING for [{waiting}]")
            ok = ok and 0 <= acquired < blocked
        ok = ok and "All tasks completed" in after and "BLOCKED" not in after
        conclusion = "A 보유 → B 대기 / B 보유 → A 대기. 직렬 모드에서 거래 완료"
    elif topic == "schedule":
        events = re.findall(r"\[Thread-([ABC])\] Task (Started|Completed)", before)
        ok = events == [(task, state) for task in "ABC" for state in ("Started", "Completed")]
        conclusion = "A → B → C 순차 완료. 앱 작업 순서는 FCFS와 일치하며 고정 우선순위도 가능"
    else:
        if args.live:
            ok = bool(re.search(r"FIRING pid=\d+ metric=rss_kib ", read_file(folder, "monitor.stderr")))
        else:
            ok = fired
        conclusion = "RSS 40 MiB 이상 3회 연속 관측 · 첫 경보 확인"
    message = conclusion if ok else "예상 조건 미충족 · 로그와 설정을 확인하세요."
    if not ok and topic == "cpu":
        reasons = []
        if "CPU Threshold Violated" not in before:
            loads = re.findall(r"Current Load: ([0-9.]+)%", before)
            peak = f" · 앱 최대 부하 {max(map(float, loads)):.2f}%" if loads else ""
            reasons.append("변경 전 관찰 기한 안에 임계치 위반 미재현" + peak)
        elif alive or status != "143":
            reasons.append("변경 전 위반 후 보호 종료 미확인")
        if not survived or "Threshold Violated" in after:
            reasons.append("변경 후 위반 또는 기한 전 종료")
        if "Starting cooldown" not in after:
            reasons.append("변경 후 부하 감소 시작 로그 미확인")
        if reasons:
            message = " / ".join(reasons) + " · 같은 조건으로 2번을 다시 실행해 비교하세요."
    if len(results) == 2:
        message = f"{seconds:.2f}초 → {end:.2f}초 | {message}"
    print("\n[판정]", "✓" if ok else "!", message, flush=True)
    return ok, message


def main():
    parser = argparse.ArgumentParser(description="장애 실측 재생 또는 Linux 실시간 실험")
    parser.add_argument("topic", nargs="?", choices=MENU)
    parser.add_argument("--speed", type=float, default=10, help="재생 배속, 0은 대기 생략")
    parser.add_argument("--live", type=Path, metavar="BINARY", help="Linux 과제 바이너리")
    parser.add_argument("--retry", action="store_true", help="실시간 조건 미충족 주제만 1회 재실행")
    args = parser.parse_args()
    if args.retry and not args.live:
        parser.error("--retry는 --live 전용입니다.")
    if not math.isfinite(args.speed) or (args.speed != 0 and args.speed < 0.1):
        parser.error("배속은 0 또는 0.1 이상의 유한한 숫자여야 합니다.")
    if args.live:
        if sys.platform != "linux" or os.geteuid() == 0:
            parser.error("실시간 실험은 격리된 Linux의 일반 사용자로 실행하세요.")
        args.live = args.live.resolve()
        if not args.live.is_file() or not os.access(args.live, os.X_OK):
            parser.error("실행 가능한 바이너리 경로를 확인하세요.")
    while True:
        mode = "실시간 Linux 실험" if args.live else f"실측 ZIP 재생 · {args.speed:g}배속 (0 = 즉시)"
        print(f"\nAGENT LAB   /   {mode}")
        if args.live:
            print("[실행 순서] demo.py → Bash run-case.sh → 앱과 monitor.sh 동시 실행 · run-lab.sh는 호출하지 않습니다.")
        else:
            print("[기록 재생] 저장된 앱 로그와 측정 표본을 표시합니다. 지금 앱이나 리눅스 명령을 실행하지 않습니다.")
        print("  CPU는 한 코어 기준 · 막대는 설정 한도 대비 RSS · Ctrl+C 종료")
        choice = args.topic
        if not choice:
            for i, label in enumerate(MENU.values(), 1):
                print(f"  {i}. {label}")
            key = input("  0. 종료\n선택 > ").strip()
            if key == "0":
                return 0
            if key not in {"1", "2", "3", "4", "5", "6"}:
                continue
            choice = list(MENU)[int(key) - 1]
        topics = list(MENU)[:-1] if choice == "all" else [choice]
        if args.live:
            runs = Path("mission-runs")
            runs.mkdir(exist_ok=True)
            root = Path(tempfile.mkdtemp(prefix="demo-", dir=runs)).resolve()
            print("실측 저장 위치", root, flush=True)
            outcomes = []
            for topic in topics:
                try:
                    outcome = present(topic, args, root)
                    if args.retry and not outcome[0]:
                        retry = root / ("retry-" + topic)
                        retry.mkdir()
                        print(f"[재시도] 첫 판정 미충족 · 첫 기록 보존 · {retry}")
                        passed, message = present(topic, args, retry)
                        outcome = passed, "첫 판정 미충족 → 재시도 " + message
                except (RuntimeError, OSError) as exc:
                    outcome = False, f"실행 또는 수집 오류 · {exc}"
                    print(outcome[1], flush=True)
                outcomes.append(outcome)
        else:
            with zipfile.ZipFile(HERE.parent / "results/evidence.zip") as archive:
                root = zipfile.Path(archive, "evidence/")
                outcomes = [present(topic, args, root) for topic in topics]
        if len(topics) > 1:
            print(f"\n{mode}  /  시연 요약")
            for topic, (passed, message) in zip(topics, outcomes):
                print(f"  {'✓' if passed else '!'} {topic:9} {message}")
        passed_count = sum(passed for passed, _ in outcomes)
        print(f"\n확인한 시연 조건 {passed_count}/{len(outcomes)}")
        if args.topic:
            return 0 if passed_count == len(outcomes) else 1


if __name__ == "__main__":
    if sys.stdout.encoding.lower() != "utf-8":
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        sys.exit(main())
    except (KeyboardInterrupt, EOFError):
        sys.exit(130)
    except (OSError, RuntimeError, ValueError, zipfile.BadZipFile) as error:
        sys.exit(str(error))
