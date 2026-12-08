# 시스템 장애 진단 보고서

제공된 agent-leak-app-x86를 격리 Linux VM에서 일반 사용자로 실행했습니다. 아래 수치는 2026년 12월 8일 실측 결과입니다. 작성한 자동 실행기로 전후 비교 6건을 다시 검증했습니다.

| 보고서 | 변경 설정 | 전후 결과 |
| --- | --- | --- |
| [OOM Crash](01-oom.md) | MEMORY_LIMIT 50 → 200MB | MemoryGuard 종료 시점 9.02 → 26.46초. 힙과 RSS 누적 재발 |
| [CPU Latency](02-cpu.md) | CPU_MAX_OCCUPY 100 → 40% | 29.29초에 Watchdog 종료 → 46.10초 관찰 종료까지 생존 |
| [Deadlock](03-deadlock.md) | MULTI_THREAD_ENABLE true → false | 두 워커의 순환 대기 → 작업 완료와 후속 로그 확인 |
| [보너스 스케줄링](04-scheduling.md) | 정상 실행과 SCHED_RR 대조 | 앱의 작업 순서가 FCFS와 일치. 커널의 앱 스케줄링 정책은 SCHED_OTHER |

[재현 방법과 실행 조건](reproduction.md) · [동료평가 개념 및 예시 문답](peer-review.md) · [실측 원본 ZIP](../evidence.zip)

- [반복 실행 통계와 RSS 그래프](repeat-results.md)
- [스레드 스택·신호·경보 실측](live-capture.md)
- [심각도·대응 순서·예방 코드·경보 설정](operations.md)
