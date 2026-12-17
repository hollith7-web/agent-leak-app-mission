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
start=$(cut -d' ' -f1 /proc/uptime)
SECONDS=0
setsid "$binary" > "$result/stdout.log" 2>&1 &
leader=$!
printf 'LAUNCHER_PID=%s START_UPTIME_S=%s\n' "$leader" "$start" >> "$meta"
stop_app() {
    kill -TERM -- "-$leader" 2>/dev/null || return 0
    for _ in {1..10}; do
        kill -0 -- "-$leader" 2>/dev/null || return 0
        sleep 0.1
    done
    kill -KILL -- "-$leader" 2>/dev/null || true
}
trap stop_app EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
bash "$script_dir/monitor.sh" "$leader" "${MONITOR_INTERVAL:-0.5}" > "$result/monitor.csv" 2>"$result/monitor.stderr" &
observer=$!

snapshot() {
    local pids target
    pids=$(ps -e -o pid=,pgid= | awk -v pg="$leader" '$2==pg { print $1 }' | paste -sd, -)
    [[ -n $pids ]] || return 0
    printf '\n=== %s elapsed=%ss ===\n' "$(date -Is)" "$SECONDS"
    ps -ef | awk -v ids="$pids" 'BEGIN { n=split(ids,p,","); for(i=1;i<=n;i++) keep[p[i]]=1 } NR==1 || $2 in keep'
    ps -L -p "$pids" -o pid,tid,psr,cls,ni,stat,wchan:28,pcpu,time,rss,comm || true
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
    if ((SECONDS >= next)); then
        snapshot >> "$result/system.log" 2>&1
        next=$((next + 4))
    fi
    sleep 0.2
done
if kill -0 "$leader" 2>/dev/null; then
    observed=alive_at_deadline
    snapshot >> "$result/system.log" 2>&1
    finish=$(cut -d' ' -f1 /proc/uptime)
    printf 'LAB_CLEANUP=SIGTERM_WITH_KILL_FALLBACK\n' >> "$meta"
    stop_app
else
    observed=exited_during_window
    finish=$(cut -d' ' -f1 /proc/uptime)
fi
status=0
wait "$leader" 2>/dev/null || status=$?
wait "$observer" || true
printf 'OBSERVATION=%s ELAPSED_S=%s WAIT_STATUS=%s END=%s\n' "$observed" \
    "$(awk -v start="$start" -v finish="$finish" 'BEGIN {printf "%.2f", finish-start}')" "$status" "$(date -Is)" >> "$meta"
trap - EXIT
cat "$meta"
