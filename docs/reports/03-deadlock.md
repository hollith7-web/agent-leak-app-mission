# [Bug] Deadlock - 두 워커가 반대편 락을 기다리며 진행 중단

## 1. Description (현상 설명)

2026-12-08 18:13:33 KST, UID 65534로 동시 실행을 켰다. 부트 뒤 거래 워커가 상대 락을 기다리면서 로그가 멈췄다. 자식 PID 1973은 32.02초 동안 살아 있었다.

```bash
bash scripts/run-case.sh ./agent-leak-app-x86 ./deadlock-before 512 40 true 32
bash scripts/run-case.sh ./agent-leak-app-x86 ./deadlock-after 512 40 false 32
```

## 2. Evidence & Logs (증거 자료)

31초의 ps -ef에서 앱 PID 1963과 자식 PID 1973을 확인했다. 15초와 31초의 ps -L 및 top -H에서 TID 1973·2108·2109가 계속 수면 상태였다. WCHAN은 futex_wait_queue, top의 구간 CPU는 모두 0.0%, TIME+는 1.35/0.01/0.01초였다. RSS는 17,972 KiB, 표준출력 크기는 2,661바이트로 같았다. [실측 원본 ZIP](../../results/evidence.zip)에서 확인할 경로는 `evidence/deadlock-before/`입니다.

```text
18:13:42.740 Worker-Thread-1 LOCK ACQUIRED: [Shared_Memory_A]
18:13:42.743 Worker-Thread-2 LOCK ACQUIRED: [Socket_Pool_B]
18:13:44.762 Worker-Thread-1 WAITING for [Socket_Pool_B] ... BLOCKED
18:13:44.764 Worker-Thread-2 WAITING for [Shared_Memory_A] ... BLOCKED
```

## 3. Root Cause Analysis (근본 원인)

Worker 1은 A를 보유하고 B를 기다린다. Worker 2는 B를 보유하고 A를 기다린다. 각 락의 상호 배제, 락을 보유한 상태의 추가 대기, 비선점, 1→2→1의 순환 대기가 성립한다. 앱 로그로 락 관계를 구성했고 스레드별 futex 대기와 시간·메모리 정체로 뒷받침했다. 앱 로그에 워커 TID가 없으므로 스레드 이름과 숫자의 일대일 매핑은 확인하지 않았다.

## 4. Workaround & Verification (조치 및 검증)

MULTI_THREAD_ENABLE만 true에서 false로 바꿨다. Before는 18:13:44.764 KST 이후 두 BLOCKED 로그에서 진척이 멈췄다. After는 18:14:11.715에 `All tasks completed.`를 기록했고 MemoryWorker와 CpuWorker 로그가 반복되며 32.45초까지 생존했다. 두 실행은 관측 이후 정리했다. 락을 동일한 순서로 획득하도록 소스 경로를 정리하면 순환 대기를 방지할 수 있다. [실측 원본 ZIP](../../results/evidence.zip)에서 확인할 경로는 `evidence/deadlock-after/`입니다.

## 5. TID와 Python·커널 스택 교차 확인
새 실행의 PID 153에서 두 BLOCKED 뒤에 캡처했다. MainThread는 `trigger_deadlock:725 → join → _wait_for_tstate_lock`에서 멈췄다. 커널이 기록한 쓰기 이벤트와 같은 실행의 이름 있는 워커 스택을 연결했다.

|Linux TID|Python 프레임|보유 → 대기|커널 스택|
|---:|---|---|---|
|325 (Worker-Thread-1)|`thread_1_logic (os_pbl.py:693)`|Shared_Memory_A → Socket_Pool_B|futex_wait_queue|
|326 (Worker-Thread-2)|`thread_2_logic (os_pbl.py:712)`|Socket_Pool_B → Shared_Memory_A|futex_wait_queue|

325가 기다리는 B의 보유자는 326이고, 326이 기다리는 A의 보유자는 325다. 숫자 매핑은 이번 실행에만 적용한다. [동일 시점의 쓰기 이벤트·Python 스택·커널 스택](../../results/live-capture.md) · [반복 실행 판정](../../results/repeat-results.md) · [락 순서 수정 예시](../operations.md)
