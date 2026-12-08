# agent-leak-app 시스템 장애 분석

제공된 Linux 바이너리를 실행해 메모리 한계에 따른 자체 종료, CPU Watchdog, 스레드 교착상태를 재현했습니다. 각 케이스에서 설정 하나만 바꿔 비교하고 관제 데이터, 앱 로그, Linux 도구 출력으로 결과를 검증했습니다.

| 문서 | 내용 |
| --- | --- |
| [docs](docs/) | 실험 조건, 이슈 3건과 전후 비교, 보너스 스케줄링 분석 |
| [동료평가 준비 자료](docs/peer-review.md) | 개념 설명, 예시 문답 14개, 발표 리허설 |
| [재현 방법](docs/reproduction.md) | 부트 요구조건, 실행·관제 명령, 증거 위치 |
| [실측 원본 ZIP](evidence.zip) | PID별 CSV, 앱 로그, ps·top·chrt 출력, 커널 스케줄러 추적 |

## 실험 히스토리

2026년 12월 8일 한국 표준시 기준이다. 첫 OOM 실행의 원본 시각은 UTC이므로 다른 로그와 비교할 때 9시간을 더한다.

1. **환경 준비** — QEMU의 2 vCPU Linux 게스트에서 제공 바이너리를 일반 사용자(UID 65534)로 실행했다. 포트 15034의 리스너, 테스트 키, 로그 쓰기 권한과 부트 검사 6단계를 확인했다. 잘못된 설정 9건은 종료 코드 1을 반환했고, 불리언 별칭 4건은 부트를 통과했다.
2. **18:11 메모리 실험** — CPU 설정 40과 동시 실행 false를 고정했다. 50MB와 200MB에서 각각 힙 한계 도달 로그와 앱 자식 PID의 RSS 증가를 확인했다.
3. **18:12 CPU 실험** — 메모리 설정 512와 동시 실행 false를 고정했다. 앱의 부하 로그, PID별 구간 CPU, 게스트 전체 CPU를 같은 시간대에 대조했다.
4. **18:13~18:15 교착 및 스케줄링 실험** — 512MB·CPU 40에서 동시 실행을 켜고 끈 결과를 비교했다. 정상 조합에서는 A/B/C 작업의 시작·완료 시각을 추출하고 chrt와 커널 전환 기록을 확인했다.
5. **보완 측정과 재현성 확인** — PTY로 보호 종료 문구를 다시 수집하고 CPU 표집 간격을 줄여 짧은 피크를 확인했다. 이후 run-lab.sh로 6개 케이스 전체를 다시 실행했다.

## 설정 변경 전후의 실측 결과

시간은 실행부터 종료 감지 또는 관찰 종료까지의 경과 시간이다. **생존**으로 표시한 실행은 해당 시간까지 살아 있었으며 그 뒤 실행기가 정리했다.

| 케이스와 설정 | 최초 실행 | 전체 재실행 | 원인을 가르는 증거 |
| --- | --- | --- | --- |
| OOM · 50 → 200MB | 9.02초 → 26.46초 종료 | 11.72초 → 36.71초 종료 | 두 설정 모두 MemoryGuard 종료, wait 137 |
| CPU · 100 → 40% | 29.29초 종료 → 46.10초 생존 | 35.91초 종료 → 46.50초 생존 | Before에서 Watchdog SIGTERM, After에서 cooldown |
| Deadlock · true → false | 32.02초 정체 → 32.45초 진행 | 33.69초 정체 → 31.99초 진행 | 양쪽 모두 PID가 남아 있어 로그와 스레드 상태로 구분 |

### 동료평가에서 어떤 증거를 보여 줄까

- **OOM** — 최초 실행의 PID 171에서 RSS가 17,768 → 43,636 KiB로 증가했다. 200MB 실행의 표집 피크는 197,456 KiB였다. 앱이 힙 한계 도달과 자체 종료를 기록했고 게스트의 oom_kill 카운터는 0이었다. 한계를 올리면 종료는 늦어지지만 누적은 재발한다. [OOM 보고서](docs/01-oom.md)
- **CPU** — 앱이 기록한 Current Load는 5.00 → 56.36%였다. 같은 실행에서 자식 PID 745의 25.68초·26.23초·26.79초 구간 CPU는 0.0 → 9.0 → 0.0%였다. 56.36%는 앱 내부 지표다. 40% 설정에서 검증한 효과는 보호 종료 회피이며, 요청 응답시간은 측정하지 않았다. [CPU 보고서](docs/02-cpu.md)
- **Deadlock** — Worker 1은 Shared_Memory_A를 보유하고 Socket_Pool_B를 기다렸고 Worker 2는 반대 방향으로 기다렸다. PID 1973의 15초·31초 표본에서 RSS 17,972 KiB와 로그 크기 2,661바이트가 같았고 세 TID가 futex 대기 중이었다. false 실행에서는 All tasks completed 이후에도 진행 로그가 이어졌다. [Deadlock 보고서](docs/03-deadlock.md)
- **스케줄링** — A가 213ms 동안 진행해 완료된 뒤 53ms 후 B가 시작했고, B가 완료된 뒤 55ms 후 C가 시작했다. 등록 순서대로 끝난 앱 작업은 FCFS와 일치한다. 동일 등록 순서만으로 고정 우선순위를 배제할 수는 없다. chrt가 보고한 앱의 커널 정책은 SCHED_OTHER였다. [보너스 분석](docs/04-scheduling.md)

### 평가자가 확인할 원본

evidence.zip을 풀면 각 실행 폴더의 run.txt에서 설정과 종료 주체를, monitor.csv에서 PID별 구간 CPU와 RSS를, system.log에서 ps·top 스냅숏을 볼 수 있다. stdout.log에는 앱 로그가 있다. console/에는 PTY 재실행 로그가, suite-qa/에는 전체 재실행 6건이 들어 있다. Before와 After가 모두 143으로 기록된 CPU 실험에서는 run.txt의 OBSERVATION과 LAB_CLEANUP을 함께 읽어야 한다.

## 재현

격리된 Linux에서 일반 사용자로 실행합니다. 과제에서 제공한 ZIP에서 아키텍처에 맞는 바이너리를 추출합니다. 아래 예는 실측에 사용한 x86_64 바이너리입니다.

```bash
chmod +x /path/to/agent-leak-app-x86
bash run-lab.sh /path/to/agent-leak-app-x86 ./mission-runs
python3 verify-evidence.py ./mission-runs
```

저장된 증거는 아래 두 명령으로 풀어서 검증할 수 있습니다.

```bash
python3 -m zipfile -e evidence.zip .
python3 verify-evidence.py ./evidence
python3 verify-evidence.py ./evidence/suite-qa
```
