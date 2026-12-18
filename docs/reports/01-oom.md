# [Bug] OOM Crash - MemoryGuard가 힙 한계에서 프로세스 종료

## 1. Description (현상 설명)

2026-12-08 18:11:08 KST, 격리된 Linux x86_64 게스트에서 UID 65534로 제공 바이너리를 실행했다. 부트 검사 직후 자식 PID 171의 RSS가 단계적으로 증가했고, 9.02초에 종료됐다.

```bash
bash scripts/run-case.sh ./agent-leak-app-x86 ./oom-before 50 40 false 55
bash scripts/run-case.sh ./agent-leak-app-x86 ./oom-after 200 40 false 48
```

## 2. Evidence & Logs (증거 자료)

**원본 바로 보기**　링크를 누르면 GitHub에서 해당 파일의 근거 구간이 열립니다. [전체 폴더](../../results/evidence/) · [ZIP 다운로드](../../results/evidence.zip)

|확인할 내용|원본에서 볼 부분|
|---|---|
|50 MB · 리눅스 측정|[PID 171의 RSS 증가 · 15~29행](../../results/evidence/oom-before/monitor.csv?plain=1#L15-L29) · [7초 ps 대조 · 35~41행](../../results/evidence/oom-before/system.log#L35-L41)|
|50 MB · 앱과 실행기|[한도 도달과 자체 종료 · 30~33행](../../results/evidence/oom-before/stdout.log#L30-L33) · [9.02초, 137 · 9~18행](../../results/evidence/oom-before/run.txt#L9-L18)|
|200 MB · 같은 실험 반복|[PID 331의 계단식 증가 · 16~94행](../../results/evidence/oom-after/monitor.csv?plain=1#L16-L94) · [25 → 200 MB · 30~39행](../../results/evidence/oom-after/stdout.log#L30-L39) · [26.46초, 137 · 9~18행](../../results/evidence/oom-after/run.txt#L9-L18)|
|추가 확인|[별도 콘솔에서 SELF-TERMINATED · 34~39행](../../results/evidence/console/oom.log#L34-L39) · [커널 OOM 기록 · 1~3행](../../results/evidence/kernel-oom.txt#L1-L3)|
|반복 실험 · 별도 PID|[변경 전 · 9~18행](../../results/evidence/suite-qa/oom-before/run.txt#L9-L18) · [변경 후 · 9~18행](../../results/evidence/suite-qa/oom-after/run.txt#L9-L18)|

변경 전 CSV의 시각은 UTC(+00:00)입니다. 09:11:17에 9시간을 더하면 앱 로그의 한국 시간 18:11:17과 같습니다.


| 실행 경과 | PID | monitor.sh RSS |
| --- | ---: | ---: |
| 4.15초 | 171 | 17,768 KiB |
| 5.81초 | 171 | 43,636 KiB |
| 8.12초 | 171 | 43,636 KiB |
| 25.98초 (After) | 331 | 197,456 KiB |

`ps -L`의 Before 7초 표본도 PID 171의 RSS 43,636 KiB를 기록했다. 18:11:17 KST에 MemoryGuard가 `Memory limit exceeded (50MB >= 50MB)`와 `Self-terminating process 171`을 남겼다. wait는 137이었다. PTY 재실행은 `SELF-TERMINATED (Memory Limit Exceeded)`까지 기록했다. 게스트의 `oom_kill`은 0이었고 dmesg에 OOM 종료 흔적이 없었다.

## 3. Root Cause Analysis (근본 원인)

애플리케이션의 MemoryWorker 로그는 힙이 25MB씩 누적되는 패턴을 보인다. PID의 RSS 증가와 겹쳐 데이터를 계속 보유하는 메모리 누수 패턴으로 판단했다. MemoryGuard가 앱의 힙 지표와 설정 한계를 비교하고 스스로 종료했다. 137은 Bash의 128+SIGKILL(9) 표현이다. 힙 지표와 RSS의 분모는 다르며 마지막 할당 직후 종료가 발생하면 샘플에 그 할당량이 들어가지 않을 수 있다. 보유 객체와 소스 위치는 외부 관찰로 특정하기 어렵다.

## 4. Workaround & Verification (조치 및 검증)

| MEMORY_LIMIT | 마지막 보호 지점 | 표집 RSS 피크 | 종료까지 |
| --- | --- | --- | --- |
| Before 50 MB | Heap 50 MB, status 137 | 42.61 MiB | 9.02초 |
| After 200 MB | Heap 200 MB, status 137 | 192.83 MiB | 26.46초 |

MEMORY_LIMIT만 높여 생존 시간이 17.44초 늘었다. 힙 증가와 보호 종료는 두 번째 실행에서도 재현됐다. 소스 변경이 가능하면 객체의 수명과 보유량을 추적하고 작업 데이터나 캐시 상한을 검증한다.

## 5. MemoryGuard 정책을 어디까지 확인했는가
50 MB 실행에서 앱이 기록한 Current Heap 25→50 MB 간격은 3.147초였다. 50 MB 기록 5 ms 후 Guard가 `50MB >= 50MB`를 출력했다. 200 MB 실행에서도 25 MB씩 증가해 경계값에서 종료했다. 확인된 비교식은 로그의 앱 힙 값 ≥ 설정값이다. 할당 로그 사이의 약 3초는 관측 간격이며 독립 감시 타이머의 주기나 정확한 힙 산출식은 로그에서 식별되지 않는다. [CSV 그래프·반복 통계·원본 줄 번호](../../results/repeat-results.md) · [예방 코드와 심각도](../operations.md)
