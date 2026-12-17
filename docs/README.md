# 시스템 장애 진단 보고서

제공된 agent-leak-app-x86를 격리 Linux VM에서 일반 사용자로 실행했습니다. 아래 수치는 2026년 12월 8일 실측 결과입니다. 작성한 자동 실행기로 전후 비교 6건을 다시 검증했습니다.

| 보고서 | 변경 설정 | 전후 결과 |
| --- | --- | --- |
| [OOM Crash](reports/01-oom.md) | MEMORY_LIMIT 50 → 200MB | MemoryGuard 종료 시점 9.02 → 26.46초. 힙과 RSS 누적 재발 |
| [CPU Latency](reports/02-cpu.md) | CPU_MAX_OCCUPY 100 → 40% | 29.29초에 Watchdog 종료 → 46.10초 관찰 종료까지 생존 |
| [Deadlock](reports/03-deadlock.md) | MULTI_THREAD_ENABLE true → false | 두 워커의 순환 대기 → 작업 완료와 후속 로그 확인 |
| [보너스 스케줄링](reports/04-scheduling.md) | 정상 실행과 SCHED_RR 대조 | 앱의 작업 순서가 FCFS와 일치. 커널의 앱 스케줄링 정책은 SCHED_OTHER |

[재현 방법과 실행 조건](reproduction.md) · [동료평가 개념 및 예시 문답](review/peer-review.md) · [실측 원본 ZIP](../results/evidence.zip)

- [반복 실행 통계와 RSS 그래프](../results/repeat-results.md)
- [스레드 스택·신호·경보 실측](../results/live-capture.md)
- [심각도·대응 순서·예방 코드·경보 설정](operations.md)

## 동료평가 진행 순서

[평가표 20문항 상세 답변](review/peer-evaluation.md) · [실험 히스토리와 종합 분석](../README.md)

|평가자가 물어볼 내용|먼저 보여 줄 증거|답변에서 구별할 점|
|---|---|---|
|한도를 높이면 누수가 해결됐나요?|[RSS 그래프와 두 차례 실험](../results/repeat-results.md)|평균 생존 시간은 10.37초에서 31.59초로 늘었지만 네 번 모두 앱이 종료됐다.|
|CPU 전후 실행이 둘 다 143인데 왜 결과가 다른가요?|[커널 신호 발신 기록](../results/live-capture.md)|100% 조건은 앱이 자신에게, 40% 조건은 관찰 종료 뒤 실행기가 앱에 SIGTERM을 보냈다.|
|유휴 상태와 교착을 어떻게 구별했나요?|[락 소유 관계와 스택](reports/03-deadlock.md)|시작한 거래의 완료 여부와 두 워커의 상호 대기를 함께 확인했다.|
|실제 서버라면 무엇부터 복구하나요?|[동시 장애 판단표](operations.md)|노드 전체로 번지는 위험과 핵심 거래의 중단 범위를 비교한다.|
|FCFS로 확정할 수 있나요?|[작업 전환 시각](reports/04-scheduling.md)|관측한 순서는 FCFS와 일치한다. 등록 순서를 바꿔야 고정 우선순위 가설과 구별할 수 있다.|

## 증거를 직접 확인하는 방법

[원본 ZIP](../results/evidence.zip)을 저장소 루트에서 풀면 최초 실행은 `evidence/`, 전체 재실행은 `evidence/suite-qa/`에 있다. 각 실행 폴더에서 run.txt로 PID와 설정을 찾고 stdout.log의 마지막 업무 메시지와 monitor.csv의 같은 시간대를 맞춘다. system.log에는 ps와 top이 관측한 스레드 상태가 남아 있다.

```bash
python3 -m zipfile -e results/evidence.zip .
python3 scripts/verify-evidence.py ./evidence
python3 scripts/verify-evidence.py ./evidence/suite-qa
```
