#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C TZ=${TZ:-Asia/Seoul} TERM=dumb

if (( $# != 6 )); then
    printf 'Usage: %s BINARY NEW_RESULT_DIR MEMORY_LIMIT CPU_MAX_OCCUPY MULTI_THREAD_ENABLE OBSERVATION_SECONDS\n' "$0" >&2
    exit 2
fi
binary=$(realpath "$1")
result=$(realpath -m "$2")
memory=$3 cpu=$4 threads=$5 duration=$6
[[ $EUID != 0 ]] || { echo 'Run as a regular Linux user.' >&2; exit 2; }
[[ -x $binary && $memory =~ ^[0-9]{2,3}$ && $cpu =~ ^[0-9]{2,3}$ && $duration =~ ^[1-9][0-9]{0,3}$ ]] || exit 2
(( 10#$memory >= 50 && 10#$memory <= 512 && 10#$cpu >= 10 && 10#$cpu <= 100 )) || exit 2
case ${threads,,} in true|1|yes) threads=true ;; false|0|no) threads=false ;; *) exit 2 ;; esac
[[ ! -e $result ]] || { echo "Result directory already exists: $result" >&2; exit 2; }
umask 077
mkdir -p "$result/home/"{upload_files,api_keys,logs}
export AGENT_HOME="$result/home" AGENT_PORT=15034 MEMORY_LIMIT="$((10#$memory))" CPU_MAX_OCCUPY="$((10#$cpu))" MULTI_THREAD_ENABLE="$threads"
export AGENT_UPLOAD_DIR="$AGENT_HOME/upload_files" AGENT_KEY_PATH="$AGENT_HOME/api_keys" AGENT_LOG_DIR="$AGENT_HOME/logs"
printf %s agent_api_key_test > "$AGENT_KEY_PATH/secret.key"
script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
meta="$result/run.txt"
port_snapshot() {
    awk 'NR==1 || ($2 == "00000000:3ABA" && $4 == "0A")' /proc/net/tcp
}
{
    date -Is
    uname -a
    id
    sha256sum "$binary"
    getconf _NPROCESSORS_ONLN
    head -n 3 /proc/meminfo
    printf 'MEMORY_LIMIT=%s CPU_MAX_OCCUPY=%s MULTI_THREAD_ENABLE=%s WINDOW_S=%s\n' "$MEMORY_LIMIT" "$CPU_MAX_OCCUPY" "$MULTI_THREAD_ENABLE" "$duration"
    printf 'AGENT_HOME=%s\nAGENT_PORT=%s\nAGENT_UPLOAD_DIR=%s\nAGENT_KEY_PATH=%s\nAGENT_LOG_DIR=%s\n' "$AGENT_HOME" "$AGENT_PORT" "$AGENT_UPLOAD_DIR" "$AGENT_KEY_PATH" "$AGENT_LOG_DIR"
    printf 'IPv4 listener before launch (hex port 3ABA)\n'
    port_snapshot
} > "$meta"
# Opt-in teaching trace. Only log selected commands, never the key or environment.
trace() {
    [[ ${DEMO_TRACE:-0} == 1 ]] || return 0
    printf '[%(%H:%M:%S)T run-case.sh] %s\n' -1 "$1" >> "$result/commands.log"
}
trace "Bash $BASH_VERSION · PID $$ · uid=$EUID · uname -a / id / sha256sum → run.txt"
trace "export MEMORY_LIMIT=$MEMORY_LIMIT CPU_MAX_OCCUPY=$CPU_MAX_OCCUPY MULTI_THREAD_ENABLE=$MULTI_THREAD_ENABLE"
start=$(cut -d' ' -f1 /proc/uptime)
SECONDS=0
trace "setsid $(printf %q "$binary") > $(printf %q "$result/stdout.log") 2>&1 &"
setsid "$binary" > "$result/stdout.log" 2>&1 &
leader=$!
trace "leader=\$! → 런처 PID $leader (방금 시작한 백그라운드 작업)"
printf 'LAUNCHER_PID=%s START_UPTIME_S=%s\n' "$leader" "$start" >> "$meta"
stop_app() {
    trace "kill -TERM -- -$leader → 실험기가 앱 프로세스 그룹에 종료 요청"
    kill -TERM -- "-$leader" 2>/dev/null || return 0
    for _ in {1..10}; do
        kill -0 -- "-$leader" 2>/dev/null || return 0
        sleep 0.1
    done
    trace "kill -KILL -- -$leader → 종료 대기 후 실험기가 강제 종료 요청"
    kill -KILL -- "-$leader" 2>/dev/null || true
}
trap stop_app EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
bash "$script_dir/monitor.sh" "$leader" "${MONITOR_INTERVAL:-0.5}" > "$result/monitor.csv" 2>"$result/monitor.stderr" &
observer=$!
trace "bash $(printf %q "$script_dir/monitor.sh") $leader ${MONITOR_INTERVAL:-0.5} → 관찰 PID $observer · 측정값 monitor.csv / 경보 monitor.stderr"

snapshot() {
    local pids target
    pids=$(ps -e -o pid=,pgid= | awk -v pg="$leader" '$2==pg { print $1 }' | paste -sd, -)
    [[ -n $pids ]] || return 0
    printf '\n=== %s elapsed=%ss ===\n' "$(date -Is)" "$SECONDS"
    trace "실행 후 ${SECONDS}초 · 대상 PID $pids · 상태 기록 → system.log"
    if [[ -z ${shown_tools:-} ]]; then
        trace "ps -ef → 부모 확인 / ps -L -p $pids -o pid,tid,psr,cls,ni,stat,wchan:28,pcpu,time,rss,vsz,comm → 스레드와 대기 위치"
        trace "chrt -p ${pids%%,*} → 스케줄링 정책 (각 PID를 차례로 조회)"
        trace "top -b -H -w 120 -d 0.25 -n 2 -p $pids → 스레드별 CPU를 0.25초 간격으로 두 번 표시"
        shown_tools=1
    fi
    ps -ef | awk -v ids="$pids" 'BEGIN { n=split(ids,p,","); for(i=1;i<=n;i++) keep[p[i]]=1 } NR==1 || $2 in keep'
    ps -L -p "$pids" -o pid,tid,psr,cls,ni,stat,wchan:28,pcpu,time,rss,vsz,comm || true
    for target in ${pids//,/ }; do
        chrt -p "$target" 2>/dev/null | sed "s/^/PID $target /" || true
    done
    stat -c 'stdout bytes=%s mtime=%y' "$result/stdout.log"
    tail -n 5 "$result/stdout.log"
    port_snapshot
    top -b -H -w 120 -d 0.25 -n 2 -p "$pids" || true
}

next=3
while ((SECONDS < duration)) && kill -0 "$leader" 2>/dev/null; do
    if ! kill -0 "$observer" 2>/dev/null && kill -0 "$leader" 2>/dev/null; then
        echo "MONITOR_ERROR=observer_stopped_early" >> "$meta"
        echo "Observer stopped early, see $result/monitor.stderr" >&2
        exit 3
    fi
    if ((SECONDS >= next)); then
        snapshot >> "$result/system.log" 2>&1
        next=$((next + 4))
    fi
    sleep 0.2
done
if kill -0 "$leader" 2>/dev/null; then
    trace "kill -0 $leader → 기한까지 프로세스 존재. 마지막 상태를 저장하고 정리합니다."
    observed=alive_at_deadline
    snapshot >> "$result/system.log" 2>&1
    finish=$(cut -d' ' -f1 /proc/uptime)
    printf 'LAB_CLEANUP=SIGTERM_WITH_KILL_FALLBACK\n' >> "$meta"
    stop_app
else
    trace "관찰 중 런처 종료 감지 · 실험기 정리 요청 전"
    observed=exited_during_window
    finish=$(cut -d' ' -f1 /proc/uptime)
fi
status=0
wait "$leader" 2>/dev/null || status=$?
trace "wait $leader → 종료 상태 $status · 종료 주체는 앱 메시지와 정리 기록을 대조합니다."
monitor_rc=0
wait "$observer" || monitor_rc=$?
printf 'MONITOR_STATUS=%s\n' "$monitor_rc" >> "$meta"
if ((monitor_rc != 0)) || ! awk -F, 'NR>1 && NF==13 && $8~/^[0-9]+$/ {ok=1} END {exit !ok}' "$result/monitor.csv"; then
    echo "MONITOR_ERROR=invalid_capture" >> "$meta"
    echo "Invalid capture, see $result/monitor.stderr" >&2
    exit 3
fi
printf 'OBSERVATION=%s ELAPSED_S=%s WAIT_STATUS=%s END=%s\n' "$observed" \
    "$(awk -v start="$start" -v finish="$finish" 'BEGIN {printf "%.2f", finish-start}')" "$status" "$(date -Is)" >> "$meta"
trap - EXIT
cat "$meta"
