# [Bug] CPU Latency - 앱 CPU 보호 정책이 SIGTERM으로 종료

## 1. Description (현상 설명)

2026-12-08 18:12:16 KST, UID 65534로 실행했다. CpuWorker 지표가 상승했고 29.29초에 Watchdog 종료를 관측했다.

```bash
bash scripts/run-case.sh ./agent-leak-app-x86 ./cpu-before 512 100 false 46
bash scripts/run-case.sh ./agent-leak-app-x86 ./cpu-after 512 40 false 46
```

## 2. Evidence & Logs (증거 자료)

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

CpuWorker 지표가 보호 조건을 넘자 Watchdog이 SIGTERM으로 종료했다. 앱이 출력한 부하 지표와 커널의 CPU 시간은 계산과 표집 구간이 다르다. OS에서는 부트 이후 짧은 CPU 소비가 관측됐다. runnable 작업들이 가용 코어를 경쟁하면 대기 시간이 늘고 요청 지연으로 이어질 수 있다. 요청 지연은 이 시험에서 계측하지 않았다.

## 4. Workaround & Verification (조치 및 검증)

| CPU_MAX_OCCUPY | 앱 로그 | 결과 |
| --- | --- | --- |
| Before 100% | 56.36%, Threshold Violated | 29.29초에 SIGTERM / status 143 |
| After 40% | 40.00%, Starting cooldown | 46.10초 관찰에서 생존 / 실험 종료 뒤 정리 |

CPU_MAX_OCCUPY만 변경하자 기존 종료 시점보다 16.81초 이상 생존했다. After 로그는 MemoryWorker도 함께 실행했으며 커널 구간 CPU의 부트 이후 피크는 39.6%였다. 조치의 검증 기준은 앱의 cooldown과 종료 여부다.

## 5. 신호 발신자와 응답성
추가 실행에서 CPU 100% 설정의 자식 PID 1276이 52.81% 위반을 기록했고, 커널 signal_generate에 같은 태스크가 자신에게 SIGTERM을 보낸 이벤트가 남았다. 40% 설정은 46.28초까지 생존했고 정리용 Bash가 SIGTERM을 보냈다. 두 경우 모두 전용 cgroup과 게스트의 oom_kill 증분은 0이었다.

두 설정에서 루프백 포트에 HEAD 요청을 각각 5회 보냈다. 1초 내 HTTP 상태 줄 수신은 각각 0/5였다. 정상 응답시간이나 p95를 계산할 성공 표본이 없다. 이 측정으로 확인한 개선은 보호 종료 회피이며, HTTP 응답성 개선은 미확인이다. [커널·cgroup·요청별 실측](../../results/live-capture.md) · [직전 top과 앱 로그 줄 번호](../../results/repeat-results.md)
