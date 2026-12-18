# agent-leak-app | 프로세스 종료와 거래 정지 원인 분석

Linux에서 같은 바이너리가 보인 세 가지 장애를 재현했다. 메모리 한도를 높이면 종료가 늦어졌고, CPU 설정을 낮추면 관찰 중 보호 종료를 피했다. 교착에서는 설정을 바꾸기 전후 모두 프로세스가 살아 있었다. 이때 복구를 확인한 증거는 **거래 완료 로그와 그 뒤의 작업 진행**이었다.

**[동료평가 추가 문답과 실습](docs/review/peer-evaluation.md#peer-extra)** · 세 장애가 겹쳤을 때의 순서, 락 보유와 대기, RSS와 VSZ, 모니터링 실패 판별을 실제 출력으로 설명합니다.

### 12월 18일 재검증

- 앱 한도를 200 MB로 유지했다. [PID 129의 RSS](results/peer-checks/monitor.csv#L16-L20)가 40 MiB 이상으로 3회 연속 관측되어 [16시 30분 03초에 경보](results/peer-checks/monitor.stderr)가 울렸다. [앱 보호 종료](results/peer-checks/stdout.log)는 약 21초 뒤였다. 한 번의 측정 결과이며 보장된 대응 시간은 아니다.
- [수집기 테스트](results/peer-checks/observer-test.log)에서 잘못된 입력, 자식 둘과 손자 하나의 구별, 관측 실패 전파, 별도 부하의 증가율 경보와 해제를 확인했다. [부팅 테스트](results/peer-checks/boot-test.log)도 실패 사유 9개와 정상 별칭 4개를 통과했다.
- 기존 ZIP과 원본은 그대로 두었다. 새 CSV에는 시작 틱과 가상 메모리를 추가했다. 실시간 데모에 `--retry`를 붙이면 조건이 맞지 않은 주제만 한 번 더 실행하고 두 기록을 분리한다.

**[처음 읽는 분을 위한 프로젝트 가이드](docs/beginners-guide.md)** · 앱 하나로 장애 세 가지를 실험하는 과정과 실제 측정표 읽는 법을 기초부터 설명합니다.

[동료평가 20문항과 답변](docs/review/peer-evaluation.md) · [개념 및 추가 문답 18개](docs/review/peer-review.md) · [재현 절차](docs/reproduction.md) · [실측 원본 ZIP](results/evidence.zip)

## 세 실험의 결과

|변경한 환경변수|변경 전|변경 후|판정|
|---|---|---|---|
|[MEMORY_LIMIT](docs/reports/01-oom.md)|50 MB에서 9.02초 만에 종료|200 MB에서 26.46초 만에 종료|17.44초 더 생존했지만 두 경우 모두 힙 한계에 도달했다.|
|[CPU_MAX_OCCUPY](docs/reports/02-cpu.md)|100% 설정에서 29.29초에 종료|40% 설정에서 46.10초까지 생존|부하가 40%에 도달하자 앱이 부하를 낮추기 시작했다.|
|[MULTI_THREAD_ENABLE](docs/reports/03-deadlock.md)|true에서 32.02초 관측 종료까지 거래 정지|false에서 거래 완료 후 32.45초까지 후속 작업 진행|동시 실행을 끄면 두 워커의 순환 대기를 피했다.|

표의 시간은 실행 시작부터 종료를 감지하거나 관찰을 마칠 때까지의 경과 시간이다. 살아 있던 프로세스는 실험기가 정리했다. 같은 조건을 한 번 더 실행해 여섯 조건에서 각각 같은 판정을 얻었다. [반복 결과와 표준편차](results/repeat-results.md)

## 동료평가 데모

**Windows**에서 저장소를 내려받아 압축을 풀고 [scripts/demo.cmd](scripts/demo.cmd)를 더블클릭한다. Python 3.10 이상이 필요하다. 터미널에서는 저장소 루트에서 아래 명령을 실행한다. Linux와 macOS는 `python` 자리에 `python3`를 사용한다.

```bash
python scripts/demo.py
```

|메뉴|시연할 내용|화면에서 확인할 것|
|---|---|---|
|1 · OOM|50 MB와 200 MB 비교|RSS 막대와 앱 힙의 증가, MemoryGuard 메시지, 종료까지 걸린 시간|
|2 · CPU|100%와 40% 비교|앱의 Current Load와 프로세스 CPU, 위반 종료와 관찰 후 정리의 차이|
|3 · 교착|병렬과 직렬 실행 비교|두 워커가 쥔 락과 기다리는 락, 정체된 PID의 표본, 직렬 모드의 완료 로그|
|4 · 관제|200 MB 메모리 실험을 자세히 관찰|자식 PID의 RSS가 40 MiB 이상인 세 번째 연속 표본에서 FIRING|
|5 · 보너스|작업 순서 관찰|A·B·C 각각의 시작과 완료 순서|
|6 · 전체|1~5 순차 시연|실험별 판정과 마지막에 충족한 시연 조건 수|

기본은 [저장된 실험 기록](results/evidence.zip)의 **10배속 재생**이다. 네트워크 연결이나 과제 바이너리 없이 실행할 수 있다. 메뉴 4는 기록한 CSV에서 경보 조건을 다시 계산한다. 나머지 메뉴에서는 가독성을 위해 약 2초 간격으로 표본을 골라 출력한다. 로그 시각은 원본 시계, 왼쪽의 초는 실험 경과 시간이다. 시작 시각이 초 단위라 재생 중 두 자료의 상대 위치에는 약 1초 오차가 있을 수 있다.

```bash
# 교착 시연만 천천히 보거나 전체 결과를 즉시 확인한다.
python scripts/demo.py deadlock --speed 3
python scripts/demo.py all --speed 0
```

**실시간 실험**은 격리된 Linux에서 일반 사용자로 실행한다. [부트 조건과 도구](docs/reproduction.md)를 확인하고 과제에서 제공한 실행 파일 경로를 넘긴다. 메뉴 4는 실제 monitor.sh 경보를 표시한다. 데모는 웹훅 전송을 끄고 관측 자료를 실행마다 별도 `mission-runs/demo-*/`에 보존한다. 전체 시연은 관제와 보너스를 포함해 총 8회 실행한다.

```bash
chmod +x /path/to/agent-leak-app-x86
python3 scripts/demo.py --live /path/to/agent-leak-app-x86
```

**시연 순서 예시**　3번에서 두 워커의 LOCK ACQUIRED와 WAITING을 먼저 읽는다. 같은 PID의 여러 표본에서 RSS와 CPU가 정체된 동안 어떤 거래가 끝나지 않았는지 설명한 뒤, 직렬 실행의 All tasks completed와 비교한다. 이어서 1번으로 한도를 높여도 다시 종료되는 모습을 보여 주고, 4번에서 종료보다 앞서 경보가 발생하는 시점을 짚는다. 메뉴에서 0을 누르면 종료한다. 실행 도중에는 Ctrl+C로 중단한다.


## 실험 설계와 진행 기록

2026년 12월 8일, QEMU 2 vCPU와 Ubuntu Base 24.04.3을 사용했다. 앱은 일반 사용자 UID 65534로 실행했다. 먼저 부트 검사를 통과한 뒤 업무 중 발생한 장애인지 확인했다. 잘못된 설정 9건은 부트 중 상태 1로 끝났고, 비교 대상 6건은 모두 부트를 통과했다.

|시각(KST)|조사 내용|다음 확인이 필요했던 이유|
|---|---|---|
|18:11|CPU 40, 동시 실행 false에서 메모리 한도만 변경|첫 실험은 힙 표본이 두 개뿐이었다. 200 MB 조건에서 증가가 반복되는지 확인했다.|
|18:12|메모리 512 MB, 동시 실행 false에서 CPU 설정만 변경|두 실행 모두 종료 코드가 143이었다. 정리 시점과 신호 발신자를 추가로 조사했다.|
|18:13~18:15|메모리 512 MB, CPU 40에서 동시 실행만 변경하고 정상 작업 순서를 기록|PID 생존만 보면 두 조건이 같았다. 거래 완료와 스레드 대기 상태를 대조했다.|
|18:23~18:26|여섯 조건을 다시 실행해 동일 검증기로 검사|종료 시점이 달라져도 같은 보호 메시지와 거래 결과가 나오는지 확인했다.|
|19:29~19:32|교착 스택, 로그 작성자 TID, CPU 신호 발신자와 cgroup 이벤트를 추가 수집|기존 로그에서 추론했던 락 관계와 종료 주체를 별도 실행에서 직접 확인했다.|

제공 바이너리는 환경변수로 제어했다. 직접 작성한 부분은 실행 환경 준비, 표본 수집과 경보, 스택 채집, 결과 검증이다. 초기 실행과 추가 진단 실행은 PID가 다르므로 같은 실행 안에서만 식별자를 연결했다.

## 1. 메모리 한도를 올리면 왜 다시 종료되는가

**현상과 증거**　최초 실행에서 자식 PID 171의 RSS는 4.15초에 17,768 KiB, 5.81초에 43,636 KiB였고 8.12초에도 그 값이었다. 아래는 최초 실행의 UTC 로그에서 날짜와 로그 등급을 생략한 발췌다. 09:11:17 UTC는 18:11:17 KST다.

```text
09:11:14,048 [MemoryWorker] Current Heap: 25MB
09:11:17,195 [MemoryWorker] Current Heap: 50MB
09:11:17,200 [MemoryGuard] Memory limit exceeded (50MB >= 50MB)
09:11:17,202 [MemoryGuard] Self-terminating process 171 to prevent system instability.
```

![50 MB와 200 MB 설정에서 앱 자식 PID의 경과 시간별 RSS](results/rss.png)

**원인 판정**　200 MB 조건에서는 앱 힙이 약 3초마다 25 MB씩 여덟 단계로 늘었다. 18:11:54.133의 25 MB에서 18:12:16.352의 200 MB까지 약 22.22초에 175 MB가 늘었다. 관측 구간의 평균 증가율은 약 7.88 MB/s다. 그래프는 운영체제가 측정한 상주 메모리다. 앱 힙과 측정 범위가 다르고, 마지막 할당 직후 종료되면 다음 RSS 표본을 얻지 못한다.

두 실행의 상태 137은 SIGKILL과 일치한다. 발신자를 판단할 때는 자체 종료 메시지, 게스트의 oom_kill 0, 커널 OOM 기록 부재를 함께 확인했다. 관측된 종료는 앱의 MemoryGuard 동작으로 설명된다. 어떤 객체가 계속 남는지는 소스나 힙 프로파일이 필요하다.

**조치와 검증**　두 번씩 실행한 평균 생존 시간은 50 MB에서 10.37초, 200 MB에서 31.59초였다. 한도를 올려 조사할 시간을 벌었다. 재발 방지 작업은 처리 완료 후에도 남는 참조를 추적하고 큐·캐시의 보유량을 제한하는 것이다. [원본 경로와 줄 번호](results/repeat-results.md)

## 2. CPU 실험에서 두 종료 코드가 모두 143인 이유

**현상과 증거**　최초 실행의 PID 745에서 앱이 기록한 부하와 커널이 측정한 구간 CPU를 대조했다.

```text
18:12:21,389 [CpuWorker] Current Load: 5.00%
18:12:46,357 [CpuWorker] Current Load: 56.36%
18:12:46,467 [CpuWorker] CPU Threshold Violated! (56.36%).
```

같은 실행의 25.68초·26.23초·26.79초에 프로세스 CPU는 0.0% → 9.0% → 0.0%였다. 56.36%는 앱이 위반을 보고한 값이다. 100% 설정값만으로 내부 보호 임계치나 호스트 전체 포화 여부를 결정할 수 없다.

|확인한 증거|100% 설정|40% 설정|
|---|---|---|
|최초 실행의 마지막 동작|임계치 위반 후 관측 중 종료|18:13:22.625에 40.00% 도달 후 cooldown|
|run.txt|exited_during_window|alive_at_deadline 및 LAB_CLEANUP|
|추가 실행의 커널 signal_generate|앱 PID 1276이 자신에게 SIGTERM 전송|관찰을 마친 Bash PID 1877이 앱 PID 1904에 SIGTERM 전송|

**조치와 검증**　40% 조건은 두 차례 각각 46.10초와 46.50초까지 생존했다. 추가 실험에서 두 설정 모두 cgroup의 oom_kill 증분은 0이었다. 루프백 포트에 보낸 HTTP HEAD 요청은 각 5건 모두 1초 안에 상태 줄을 받지 못했다. 확인된 효과는 관찰 중 보호 종료를 피한 것이며, 응답시간 개선 여부는 판단할 수 없다. [신호와 요청별 기록](results/live-capture.md)

## 3. 살아 있는 프로세스에서 거래가 멈춘 이유

**현상과 증거**　ps로 런처 PID 1963과 자식 PID 1973을 구분했다. 15초와 31초에 자식의 RSS는 17,972 KiB, 출력 파일은 2,661바이트였다. 세 스레드의 구간 CPU는 모두 0.0%였고 대기 위치는 futex_wait_queue였다. 유휴 상태에서도 가능한 수치라서 이미 시작된 거래가 어느 지점에서 멈췄는지 확인했다.

|시각(KST)|워커 로그에서 읽은 동작|의존 관계|
|---|---|---|
|18:13:42.740|Worker 1이 Shared_Memory_A 획득|A 보유자는 1|
|18:13:42.743|Worker 2가 Socket_Pool_B 획득|B 보유자는 2|
|18:13:44.762|Worker 1이 B를 요청하고 BLOCKED|1은 2의 해제를 기다림|
|18:13:44.764|Worker 2가 A를 요청하고 BLOCKED|2는 1의 해제를 기다림|

```mermaid
flowchart LR
    W1["Worker 1"] -->|요청| B["Socket_Pool_B"]
    B -->|보유자| W2["Worker 2"]
    W2 -->|요청| A["Shared_Memory_A"]
    A -->|보유자| W1
```

**원인 판정**　각 락은 한 번에 한 워커만 쓸 수 있다. 두 워커 모두 첫 락을 보유한 채 추가 락을 기다리고, 상대 락을 강제로 회수할 수 없어 순환 대기가 생겼다. 후속 실행의 PID 153에서는 쓰기 이벤트로 TID 325와 326을 각각 워커 1과 2에 연결했다. Python 스택은 각각 os_pbl.py 693행과 712행에 있었고 메인은 725행에서 join 중이었다. [Python·커널 스택](results/live-capture.md)

**조치와 검증**　동시 실행을 끄자 18:14:11.715에 `All tasks completed.`가 기록됐고 이후에도 힙과 부하 로그가 이어졌다. 두 번 모두 동시 모드에서 상호 대기, 직렬 모드에서 거래 완료를 확인했다. 병렬 처리를 유지하려면 두 워커 모두 A→B 순서로 획득하고 예외 시에도 B→A 순서로 해제하도록 변경한다.

## 관제 구현과 운영 판단

[monitor.sh](scripts/monitor.sh)는 런처의 자식 PID를 따라가서 각 프로세스의 값을 별도 CSV 행으로 쓴다. 런처와 자식의 RSS를 합산하면 공유 페이지를 중복 계산할 수 있다.

|확인할 질문|명령 또는 데이터|판독 방법|
|---|---|---|
|메모리는 얼마나 늘었나?|/proc/PID/status의 VmRSS|같은 PID의 CSV 2열 경과 초와 8열 RSS(KiB)를 비교한다.|
|어느 구간에 CPU를 썼나?|/proc/PID/stat의 utime과 stime|두 틱 합의 증가량을 CLK_TCK와 실제 경과 초로 나눈 뒤 100을 곱한다. 1코어가 100%이며 첫 표본은 NA다.|
|어느 워커가 멈췄나?|`ps -L -p PID -o pid,tid,stat,wchan,time`과 `top -b -H -d 0.25 -n 2 -p PID`|스레드별 대기 위치와 누적 시간을 읽고 top 두 번째 프레임의 구간 CPU를 대조한다.|

**조기 경보**　아래 예는 같은 프로세스에서 RSS 40 MiB 이상 또는 구간 CPU 50% 이상이 지표별로 세 번 연속 관측될 때 발생한다. 임계치 아래로 내려오면 해제한다. PID가 종료되면 이후 표본이 없으므로 별도 생존 확인이 필요하다.

```bash
# pid에는 현재 관찰할 런처의 PID를 지정한다.
ALERT_RSS_KIB=40960 ALERT_CPU_PCT=50 ALERT_SAMPLES=3 \
  bash scripts/monitor.sh "$pid" 0.5 > samples.csv 2> alerts.log
```

실제 프로세스에서 RSS 경보를 확인했고 로컬 웹훅 수신기는 발생 → 해제 → 재발생 세 건에 HTTP 204를 반환했다. 운영 환경에서는 부하가 감소한 뒤에도 메모리 최저점이 높아지는지 추적하고, 같은 단위로 측정한 잔여 용량과 증가율로 대응 시간을 추정한다.

**동시 장애 대응**　노드 여유 메모리가 급락해 이웃 서비스까지 영향을 받으면 유입 제한과 노드 격리를 먼저 한다. 메모리가 안정적인데 모든 거래가 교착됐다면 정상 복제본으로 거래를 우선 전환한다. 두 경우 모두 복구 판정에는 메모리 추세와 실제 거래 완료가 필요하다. [심각도·대응 흐름도·함수별 개선 예시](docs/operations.md)

## 보너스 · 작업 순서로 스케줄링 추론하기

A는 213 ms에 완료됐고 53 ms 후 B가 시작됐다. B는 214 ms에 완료됐고 55 ms 후 C가 시작됐다. C는 212 ms에 끝났다. 세 작업이 각각 100%에 도달해야 다음 작업이 시작된 패턴은 등록 순서대로 처리하는 FCFS와 가장 잘 맞는다.

앱 프로세스에서 chrt로 확인한 Linux 정책은 SCHED_OTHER였다. 별도로 같은 CPU에서 실행한 동일 우선순위 SCHED_RR 대조군은 약 100 ms마다 A→B→C→A로 전환됐다. 앱에서 등록 순서를 고정했기 때문에 우연히 같은 순서를 만드는 고정 우선순위 방식도 가능하다. [시각별 로그와 알고리즘 비교](docs/reports/04-scheduling.md)

## 저장소 구조와 재현

```text
├── README.md
├── docs/
│   ├── reports/       장애 3건과 스케줄링 분석
│   ├── review/        평가표 20문항과 추가 개념 문답
│   ├── operations.md  장애 대응과 코드 개선 예시
│   └── reproduction.md
├── scripts/           데모·실행·관제·경보·스택 수집·검증
├── results/           원본 ZIP·RSS 그래프·반복 통계·추가 실측
└── .github/ISSUE_TEMPLATE/
```

### 저장된 결과 확인

저장소 루트에서 원본을 풀고 최초 실행과 전체 재실행을 각각 검증한다. 마지막 명령은 최초 OOM의 앱 PID 171만 골라 경과 시간, PID, RSS를 출력한다.

```bash
python3 -m zipfile -e results/evidence.zip .
python3 scripts/verify-evidence.py ./evidence
python3 scripts/verify-evidence.py ./evidence/suite-qa
awk -F, 'NR==1 || $4==171 {print $2, $4, $8}' evidence/oom-before/monitor.csv
```

### 제공 바이너리로 다시 실행

격리된 Linux의 일반 사용자로 실행한다. 과제 ZIP에서 아키텍처에 맞는 실행 파일을 꺼내고, 아래 경로를 실제 파일로 바꾼다. 포트 15034와 새 결과 디렉터리가 필요하다. [부트 조건과 개별 실행 명령](docs/reproduction.md)

```bash
chmod +x /path/to/agent-leak-app-x86
bash scripts/run-lab.sh /path/to/agent-leak-app-x86 ./mission-runs
python3 scripts/verify-evidence.py ./mission-runs
bash scripts/test-alerts.sh
```

[run-lab.sh](scripts/run-lab.sh)가 여섯 조건을 순서대로 실행하고 [run-case.sh](scripts/run-case.sh)가 실행별 설정과 관찰 종료를 관리한다. 결과 폴더의 run.txt에서 설정·PID·종료 시점을 확인한 뒤 stdout.log의 앱 메시지, monitor.csv의 구간 지표, system.log의 ps·top 출력을 같은 시간대에 맞춰 읽는다.

## 회고와 동료평가

첫 실험에서 놓친 두 가지는 로그를 쓴 워커의 TID와 종료 신호를 보낸 주체였다. 이 자료를 얻기 위해 각각 별도 재현이 필요했다. 다음에는 두 번째 BLOCKED에서 스택을 자동 수집하고 실행 시작부터 신호 발신자와 정리 시각을 같은 실행 ID로 저장하겠다. 조건당 두 번의 실험은 재현 여부를 확인하기에 유용했지만 장기 장애율을 추정하기에는 표본이 적다.

[20개 문항별 답변](docs/review/peer-evaluation.md)에서 제출 증거 8개, 도구 사용 3개, 장애 원리 4개, 운영 판단과 회고 5개를 평가표 순서대로 확인할 수 있다. [문서 안내](docs/README.md)에는 각 질문에서 열어 볼 보고서와 원본이 정리돼 있다.
