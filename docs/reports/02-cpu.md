# [Bug] CPU Latency - 앱 CPU 보호 정책이 SIGTERM으로 종료

## 1. Description (현상 설명)

2026-12-08 18:12:16 KST, UID 65534로 실행했다. CpuWorker 지표가 상승했고 29.29초에 Watchdog 종료를 관측했다.

```bash
bash scripts/run-case.sh ./agent-leak-app-x86 ./cpu-before 512 100 false 46
bash scripts/run-case.sh ./agent-leak-app-x86 ./cpu-after 512 40 false 46
```

## 2. Evidence & Logs (증거 자료)

**리눅스에서도 높은 CPU 사용률이 관측됐다.** 최초 실행의 `monitor.sh`는 시작 1.78초에 100.0%를 기록했다. 추가 실행과 반복 검증에서는 `top`이 각각 96.2%를 기록했다. 두 96.2% 표본 모두 앱이 첫 `Current Load`를 출력하기 전이다.

### 2.1 같은 CPU 설정에서 세 번의 실행 비교

세 실행 모두 `MEMORY_LIMIT=512`, `CPU_MAX_OCCUPY=100`, `MULTI_THREAD_ENABLE=false`로 설정했다. 아래 `top` 수치는 저장된 각 스냅샷의 두 번째 화면에서 앱 스레드의 `%CPU` 열을 비교한 최댓값이다. 한 코어 기준이며, 가상 머신 전체 사용률이나 실행 내내 유지된 값으로 해석하지 않는다.

|실험과 설정 원본|앱 PID|`top -H` 최고 관측값과 시각(KST)|앱의 임계치 위반 로그(KST)|종료 감지|
|---|---:|---|---|---:|
|[최초 실행](../../results/evidence/cpu-before/run.txt#L9-L18)|745|[3.8% · 18:12:33](../../results/evidence/cpu-before/system.log#L148-L156)|[56.36% · 18:12:46.467](../../results/evidence/cpu-before/stdout.log#L38-L40)|29.29초|
|[추가 측정](../../results/evidence/cpu-hires/run.txt#L9-L18)|3618|[96.2% · 18:19:24](../../results/evidence/cpu-hires/system.log#L25-L33)|[51.51% · 18:19:59.619](../../results/evidence/cpu-hires/stdout.log#L31-L42)|38.17초|
|[반복 검증](../../results/evidence/suite-qa/cpu-before/run.txt#L9-L18)|5578|[96.2% · 18:24:00](../../results/evidence/suite-qa/cpu-before/system.log#L25-L33)|[51.86% · 18:24:31.260](../../results/evidence/suite-qa/cpu-before/stdout.log#L31-L41)|35.91초|

### 2.2 최초 실행에서 100.0%와 3.8%가 함께 나온 이유

[PID 745의 CSV 원본](../../results/evidence/cpu-before/monitor.csv?plain=1#L4-L10)에서 4열이 745인 행의 2열(경과 초)과 10열(프로세스 CPU)을 읽었다. 3열은 게스트 전체의 CPU 사용률이다.

|경과 시간|PID 745 사용률|게스트 전체 사용률|
|---:|---:|---:|
|1.19초|93.5%|62.0%|
|1.78초|**100.0%**|61.8%|
|2.36초|31.0%|28.3%|

[run-case.sh의 수집 주기](../../scripts/run-case.sh#L90-L99)를 보면 `top`은 약 3초부터 4초마다 실행하고 매번 0.25초 간격으로 두 화면을 저장한다. [최초 3초 스냅샷](../../results/evidence/cpu-before/system.log#L2-L39)에서는 이미 PID 745가 0.0%였다. 따라서 1.78초의 피크는 `top`의 첫 수집보다 앞선다. 추가 측정에서 0.10초로 줄인 값은 `monitor.sh`의 대기 시간이다.

### 2.3 초기 피크와 보호 종료를 어떻게 구분했나

반복 검증의 **같은 PID 5578**을 시간순으로 따라가면 다음과 같다.

|시각(KST)|측정 주체와 기록|
|---|---|
|18:24:00|[리눅스 top](../../results/evidence/suite-qa/cpu-before/system.log#L25-L33)에서 앱 스레드는 96.2%, 게스트 전체 유휴율은 71.1%였다.|
|18:24:02.785|[앱 CpuWorker](../../results/evidence/suite-qa/cpu-before/stdout.log#L31-L32)가 첫 부하 값 5.00%를 출력했다.|
|18:24:28|[리눅스 top](../../results/evidence/suite-qa/cpu-before/system.log#L298-L306)에서 같은 스레드의 사용률은 18.5%였다.|
|18:24:31.260|[앱 자체 로그](../../results/evidence/suite-qa/cpu-before/stdout.log#L39-L41)에 51.86% 임계치 위반이 기록됐다.|
|18:24:32|[실험기](../../results/evidence/suite-qa/cpu-before/run.txt#L17-L18)가 관찰 중 종료와 상태 143을 기록했다.|

부하 설정을 40으로 낮춘 [변경 후 실험](../../results/evidence/cpu-after/run.txt#L9-L19)에서도 [시작 1.11초에 PID 1195가 100.0%](../../results/evidence/cpu-after/monitor.csv?plain=1#L4-L8)를 기록했지만 관찰 기한까지 살아 있었다. **초기 피크만으로 보호 종료의 원인을 판정할 수 없다.** 초기화 과정의 영향은 가능성으로 남는다. 종료 판단에는 앱의 위반 메시지, 종료 시점, 별도 실행의 신호 발신 기록을 함께 사용했다.

### 2.4 종료 원인과 변경 후 결과를 확인할 원본

**원본 바로 보기**　링크를 누르면 GitHub에서 해당 파일의 근거 구간이 열립니다. [전체 폴더](../../results/evidence/) · [ZIP 다운로드](../../results/evidence.zip)

|확인할 내용|원본에서 볼 부분|
|---|---|
|100% · 앱 자체 로그|[56.36% 위반 · 38~40행](../../results/evidence/cpu-before/stdout.log#L38-L40) · [29.29초에 종료 · 9~18행](../../results/evidence/cpu-before/run.txt#L9-L18)|
|100% · 리눅스 측정|[PID 745의 세 표본 · 91~96행](../../results/evidence/cpu-before/monitor.csv?plain=1#L91-L96) · [top의 3.8%와 idle 69.4% · 148~156행](../../results/evidence/cpu-before/system.log#L148-L156)|
|별도 실행|[31.61초의 22.2% · 380~381행](../../results/evidence/cpu-hires/monitor.csv?plain=1#L380-L381) · [Watchdog의 SIGTERM 선언 · 41~46행](../../results/evidence/console/cpu.log#L41-L46)|
|40% · 변경 후|[부하 감소 시작 · 71~80행](../../results/evidence/cpu-after/stdout.log#L71-L80) · [PID 1195의 39.6% · 87~88행](../../results/evidence/cpu-after/monitor.csv?plain=1#L87-L88) · [46.10초 생존 후 정리 · 9~19행](../../results/evidence/cpu-after/run.txt#L9-L19)|
|신호 발신자 · 추가 실측|[앱이 보낸 SIGTERM](../../results/live-capture.md?plain=1#L93-L99) · [정리용 Bash가 보낸 SIGTERM](../../results/live-capture.md?plain=1#L127-L130)|
|반복 실험 · 별도 PID|[변경 전 · 9~18행](../../results/evidence/suite-qa/cpu-before/run.txt#L9-L18) · [변경 후 · 9~19행](../../results/evidence/suite-qa/cpu-after/run.txt#L9-L19)|


```text
18:12:21.389 [CpuWorker] Current Load: 5.00%
18:12:46.357 [CpuWorker] Current Load: 56.36%
18:12:46.467 [CpuWorker] CPU Threshold Violated! (56.36%).
WAIT_STATUS=143
```

monitor.sh에서 PID 745의 25.68초, 26.23초, 26.79초 표본은 각각 0.0%, 9.0%, 0.0%였다. 같은 표본의 게스트 CPU는 6.3%, 10.2%, 10.5%였다. 15초 부근의 top -H에는 TID 745가 3.8%, 같은 프레임의 게스트 idle은 69.4%로 기록됐다. 0.10초 sleep 보완 관제의 부트 후 피크는 PID 3618의 22.2%(31.61초)였다. 동일 설정으로 PTY 재실행하여 `WATCHDOG: INITIATING EMERGENCY ABORT (SIGTERM)`을 확인했다.

## 3. Root Cause Analysis (근본 원인)

CpuWorker 지표가 보호 조건을 넘자 Watchdog이 SIGTERM으로 종료했다. 앱의 내부 부하 계산식은 확인할 수 없으며 리눅스의 구간 CPU 사용률과 일대일로 대응하지 않는다. runnable 작업들이 가용 코어를 경쟁하면 대기 시간이 늘고 요청 지연으로 이어질 수 있다. 요청 지연은 이 시험에서 계측하지 않았다.

## 4. Workaround & Verification (조치 및 검증)

| CPU_MAX_OCCUPY | 앱 로그 | 결과 |
| --- | --- | --- |
| Before 100% | 56.36%, Threshold Violated | 29.29초에 SIGTERM / status 143 |
| After 40% | 40.00%, Starting cooldown | 46.10초 관찰에서 생존 / 실험 종료 뒤 정리 |

CPU_MAX_OCCUPY만 변경하자 기존 종료 시점보다 16.81초 이상 생존했다. After 로그는 MemoryWorker도 함께 실행했으며 monitor.sh가 기록한 시작 5초 이후의 프로세스 CPU 최고값은 39.6%였다. 조치의 검증 기준은 앱의 cooldown과 종료 여부다.

## 5. 신호 발신자와 응답성
추가 실행에서 CPU 100% 설정의 자식 PID 1276이 52.81% 위반을 기록했고, 커널 signal_generate에 같은 태스크가 자신에게 SIGTERM을 보낸 이벤트가 남았다. 40% 설정은 46.28초까지 생존했고 정리용 Bash가 SIGTERM을 보냈다. 두 경우 모두 전용 cgroup과 게스트의 oom_kill 증분은 0이었다.

두 설정에서 루프백 포트에 HEAD 요청을 각각 5회 보냈다. 1초 내 HTTP 상태 줄 수신은 각각 0/5였다. 정상 응답시간이나 p95를 계산할 성공 표본이 없다. 이 측정으로 확인한 개선은 보호 종료 회피이며, HTTP 응답성 개선은 미확인이다. [커널·cgroup·요청별 실측](../../results/live-capture.md) · [직전 top과 앱 로그 줄 번호](../../results/repeat-results.md)
