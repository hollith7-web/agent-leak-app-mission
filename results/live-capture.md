# 추가 재현에서 수집한 원본 발췌

분석 대상은 격리된 Linux x86_64 게스트에서 일반 사용자로 실행했다. 관측 프로세스만 게스트의 커널 추적 권한을 사용했다. 아래 세 블록은 각각 별도 실행이다.

## 교착 시점의 스레드

PID 153 실행에서 tracefs의 vfs_write 이벤트로 로그를 쓴 TID를 읽고 두 BLOCKED 이후 py-spy와 커널 스택을 수집했다. agent-leak-app-- 뒤 숫자가 작성자 TID다. tail-350은 로그를 복사한 도구다. 같은 메시지가 여러 번 쓰인 행은 하나의 락 획득으로 센다.

```text
application pid=153 launcher=143
 agent-leak-app--325     [001] .....    25.372394: mission_write: (vfs_write+0x0/0x3f0) msg="2026-12-08 19:29:21,481 [INFO] [AgentWorker][Worker-Thread-1] LOCK ACQUIRED: [Shared_Memory_A]. (Holding...)
 agent-leak-app--325     [001] .....    25.373105: mission_write: (vfs_write+0x0/0x3f0) msg="2026-12-08 19:29:21,481 [INFO] [AgentWorker][Worker-Thread-1] LOCK ACQUIRED: [Shared_Memory_A]. (Holding...)
 agent-leak-app--326     [001] .....    25.375234: mission_write: (vfs_write+0x0/0x3f0) msg="2026-12-08 19:29:21,484 [INFO] [AgentWorker][Worker-Thread-2] LOCK ACQUIRED: [Socket_Pool_B]. (Holding...)
 agent-leak-app--326     [001] .....    25.375529: mission_write: (vfs_write+0x0/0x3f0) msg="2026-12-08 19:29:21,484 [INFO] [AgentWorker][Worker-Thread-2] LOCK ACQUIRED: [Socket_Pool_B]. (Holding...)
            tail-350     [001] .....    26.089867: mission_write: (vfs_write+0x0/0x3f0) msg="2026-12-08 19:29:21,481 [INFO] [AgentWorker][Worker-Thread-1] LOCK ACQUIRED: [Shared_Memory_A]. (Holding...)
 agent-leak-app--326     [001] .....    27.393025: mission_write: (vfs_write+0x0/0x3f0) msg="2026-12-08 19:29:23,502 [INFO] [AgentWorker][Worker-Thread-2] WAITING for [Shared_Memory_A]... (Status: BLOCKED)
 agent-leak-app--326     [001] .....    27.393251: mission_write: (vfs_write+0x0/0x3f0) msg="2026-12-08 19:29:23,502 [INFO] [AgentWorker][Worker-Thread-2] WAITING for [Shared_Memory_A]... (Status: BLOCKED)
 agent-leak-app--325     [000] .....    27.393869: mission_write: (vfs_write+0x0/0x3f0) msg="2026-12-08 19:29:23,504 [INFO] [AgentWorker][Worker-Thread-1] WAITING for [Socket_Pool_B]... (Status: BLOCKED)
 agent-leak-app--325     [000] .....    27.394088: mission_write: (vfs_write+0x0/0x3f0) msg="2026-12-08 19:29:23,504 [INFO] [AgentWorker][Worker-Thread-1] WAITING for [Socket_Pool_B]... (Status: BLOCKED)
2026-12-08T19:29:24+09:00
py-spy 0.4.4
  PID   TID STAT WCHAN                        COMMAND
  153   153 SNl  futex_wait_queue             agent-leak-app-
  153   325 SNl  futex_wait_queue             agent-leak-app-
  153   326 SNl  futex_wait_queue             agent-leak-app-
Process 153: /lab/agent-leak-app-x86
Python v3.10.12 (/lab/agent-leak-app-x86)

Thread 0x7F5F163A8080 (active): "MainThread"
    _wait_for_tstate_lock (threading.py:1116)
    join (threading.py:1096)
    trigger_deadlock (os_pbl.py:725)
    run_scenario (os_pbl.py:762)
    <module> (os_pbl.py:845)
Thread 0x7F5F152736C0 (active): "Worker-Thread-1"
    thread_1_logic (os_pbl.py:693)
    run (threading.py:953)
    _bootstrap_inner (threading.py:1016)
    _bootstrap (threading.py:973)
Thread 0x7F5F14A726C0 (active): "Worker-Thread-2"
    thread_2_logic (os_pbl.py:712)
    run (threading.py:953)
    _bootstrap_inner (threading.py:1016)
    _bootstrap (threading.py:973)

TID 153 kernel stack
[<0>] futex_wait_queue+0x60/0x90
[<0>] futex_wait+0x185/0x270
[<0>] do_futex+0x106/0x1b0
[<0>] __x64_sys_futex+0x8e/0x1d0
[<0>] do_syscall_64+0x5d/0xb0
[<0>] entry_SYSCALL_64_after_hwframe+0x6e/0xd8
active syscall: 202 0x7f5f10000b70 0x189 0x0 0x0 0x0 0xffffffff 0x7fff2f8b0750 0x7f5f16441d71

TID 325 kernel stack
[<0>] futex_wait_queue+0x60/0x90
[<0>] futex_wait+0x185/0x270
[<0>] do_futex+0x106/0x1b0
[<0>] __x64_sys_futex+0x8e/0x1d0
[<0>] do_syscall_64+0x5d/0xb0
[<0>] entry_SYSCALL_64_after_hwframe+0x6e/0xd8
active syscall: 202 0x3586c4d0 0x189 0x0 0x0 0x0 0xffffffff 0x7f5f152722f0 0x7f5f16441d71

TID 326 kernel stack
[<0>] futex_wait_queue+0x60/0x90
[<0>] futex_wait+0x185/0x270
[<0>] do_futex+0x106/0x1b0
[<0>] __x64_sys_futex+0x8e/0x1d0
[<0>] do_syscall_64+0x5d/0xb0
[<0>] entry_SYSCALL_64_after_hwframe+0x6e/0xd8
active syscall: 202 0x35875660 0x189 0x0 0x0 0x0 0xffffffff 0x7f5f14a712f0 0x7f5f16441d71
```

## CPU 실험과 호스트 신호

관측한 호스트는 앱을 실행한 Linux 게스트 커널이다. 각 설정에서 같은 전용 cgroup으로 실행하고 시작·종료 시 memory.events와 전역 oom_kill을 읽었다. 각 HTTP 시도는 루프백 15034에 HEAD / 요청 후 상태 줄을 최대 1초 기다렸다. 124는 외부 timeout의 기한 만료다. 로그에서 signal_generate 앞의 이름은 발신 태스크, 뒤의 pid는 대상이다.

```text
CPU_MAX_OCCUPY=100
2026-12-08T19:30:34+09:00
low 0
high 0
max 0
oom 0
oom_kill 0
oom_group_kill 0
oom_kill 0
HTTP_HEAD probe=1 elapsed_ms=1024 exit=124
HTTP_HEAD probe=2 elapsed_ms=1022 exit=124
HTTP_HEAD probe=3 elapsed_ms=1033 exit=124
HTTP_HEAD probe=4 elapsed_ms=1035 exit=124
HTTP_HEAD probe=5 elapsed_ms=1019 exit=124
 agent-leak-app--1276    [000] d..1.   134.256938: signal_generate: sig=15 errno=0 code=0 comm=agent-leak-app- pid=1276 grp=1 res=0
 agent-leak-app--1263    [001] d..1.   134.279503: signal_generate: sig=15 errno=0 code=-6 comm=agent-leak-app- pid=1263 grp=0 res=0
LAUNCHER_PID=1263 START_UPTIME_S=98.82
OBSERVATION=exited_during_window ELAPSED_S=35.62 WAIT_STATUS=143 END=2026-12-08T19:31:10+09:00
2026-12-08 19:31:07,140 [INFO] [CpuWorker] Current Load: 46.59%
2026-12-08 19:31:10,261 [INFO] [CpuWorker] Current Load: 52.81%
2026-12-08 19:31:10,366 [CRITICAL] [CpuWorker] CPU Threshold Violated! (52.809999999999995%).
last sampled pids
2026-12-08T19:31:09+09:00,34.83,20.1,1263,1247,S,1,1116,0.11,0.0,66
2026-12-08T19:31:09+09:00,34.83,20.1,1276,1263,S,1,17520,1.78,0.0,173
2026-12-08T19:31:10+09:00,35.37,12.0,1263,1247,S,1,1116,0.11,0.0,66
2026-12-08T19:31:10+09:00,35.37,12.0,1276,1263,S,1,0,0.00,11.1,179
2026-12-08T19:31:11+09:00
low 0
high 0
max 0
oom 0
oom_kill 0
oom_group_kill 0
oom_kill 0
CPU_MAX_OCCUPY=40
2026-12-08T19:31:11+09:00
low 0
high 0
max 0
oom 0
oom_kill 0
oom_group_kill 0
oom_kill 0
HTTP_HEAD probe=1 elapsed_ms=1017 exit=124
HTTP_HEAD probe=2 elapsed_ms=1032 exit=124
HTTP_HEAD probe=3 elapsed_ms=1037 exit=124
HTTP_HEAD probe=4 elapsed_ms=1026 exit=124
HTTP_HEAD probe=5 elapsed_ms=1030 exit=124
            bash-1877    [001] d..2.   181.695748: signal_generate: sig=15 errno=0 code=0 comm=agent-leak-app- pid=1904 grp=1 res=0
            bash-1877    [001] d..2.   181.695770: signal_generate: sig=15 errno=0 code=0 comm=agent-leak-app- pid=1892 grp=1 res=0
 agent-leak-app--1892    [000] d..1.   181.698656: signal_generate: sig=15 errno=0 code=0 comm=agent-leak-app- pid=1904 grp=1 res=1
 agent-leak-app--1892    [001] d..1.   181.734166: signal_generate: sig=15 errno=0 code=-6 comm=agent-leak-app- pid=1892 grp=0 res=0
LAUNCHER_PID=1892 START_UPTIME_S=135.46
LAB_CLEANUP=SIGTERM_WITH_KILL_FALLBACK
OBSERVATION=alive_at_deadline ELAPSED_S=46.28 WAIT_STATUS=143 END=2026-12-08T19:31:58+09:00
2026-12-08 19:31:50,688 [INFO] [CpuWorker] Current Load: 40.00%
2026-12-08 19:31:53,810 [INFO] [CpuWorker] Current Load: 32.05%
2026-12-08 19:31:56,933 [INFO] [CpuWorker] Current Load: 22.97%
last sampled pids
2026-12-08T19:31:57+09:00,45.62,26.1,1892,1877,S,1,1196,0.12,0.0,46
2026-12-08T19:31:57+09:00,45.62,26.1,1904,1892,S,3,375928,38.22,5.1,267
2026-12-08T19:31:57+09:00,46.16,15.5,1892,1877,S,1,1196,0.12,0.0,46
2026-12-08T19:31:57+09:00,46.16,15.5,1904,1892,S,3,375928,38.22,0.0,267
2026-12-08T19:31:58+09:00
low 0
high 0
max 0
oom 0
oom_kill 0
oom_group_kill 0
oom_kill 0
```

## 경보 전이와 실제 프로세스 감시

첫 세 줄은 결정적 입력에 대한 경보 테스트다. 뒤의 CSV와 stderr는 같은 직렬 콘솔에 표시한 sleep 프로세스의 실측이다.

```text
fixture FIRING pid=42 metric=rss_kib value=11 threshold=10
fixture RESOLVED pid=42 metric=rss_kib value=8 threshold=10
fixture FIRING pid=42 metric=rss_kib value=10 threshold=10
timestamp,elapsed_s,guest_cpu_pct,pid,ppid,state,threads,rss_kib,mem_pct,process_cpu_pct,cpu_ticks
2026-12-08T10:32:35+00:00,0.01,0.0,2688,2679,S,1,1092,0.11,NA,0
2026-12-08T10:32:35+00:00,0.32,3.3,2688,2679,S,1,1092,0.11,0.0,0
2026-12-08T10:32:35+00:00 FIRING pid=2688 metric=rss_kib value=1092 threshold=1
2026-12-08T10:32:36+00:00,0.63,0.0,2688,2679,S,1,1092,0.11,0.0,0
2026-12-08T10:32:36+00:00,0.93,1.8,2688,2679,S,1,1092,0.11,0.0,0
2026-12-08T10:32:36+00:00,1.24,3.3,2688,2679,S,1,1092,0.11,0.0,0
2026-12-08T10:32:36+00:00,1.56,3.4,2688,2679,S,1,1092,0.11,0.0,0
2026-12-08T10:32:37+00:00,1.88,5.0,2688,2679,S,1,1092,0.11,0.0,0
2026-12-08T10:32:37+00:00,2.21,3.3,2688,2679,S,1,1092,0.11,0.0,0
2026-12-08T10:32:37+00:00,2.54,1.6,2688,2679,S,1,1092,0.11,0.0,0
2026-12-08T10:32:38+00:00,2.86,4.9,2688,2679,S,1,1092,0.11,0.0,0
```
