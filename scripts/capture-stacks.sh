#!/usr/bin/env bash
# Run as the observer in an isolated x86_64 Linux lab after both BLOCKED messages.
set -eu
pid=${1:?usage: capture-stacks.sh APPLICATION_PID PY_SPY}
spy=${2:?path to py-spy}
[[ $pid =~ ^[1-9][0-9]*$ && -d /proc/$pid/task ]]
date -Is
"$spy" --version
ps -L -p "$pid" -o pid,tid,stat,wchan:28,comm
"$spy" dump --pid "$pid"
for task in /proc/"$pid"/task/*; do
    printf '\nTID %s kernel stack\n' "${task##*/}"
    cat "$task/stack"
    printf 'active syscall: '
    cat "$task/syscall"
done
