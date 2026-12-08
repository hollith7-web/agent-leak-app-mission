# agent-leak-app 시스템 장애 분석

제공된 Linux 바이너리를 실행해 메모리 한계에 따른 자체 종료, CPU Watchdog, 스레드 교착상태를 재현했습니다. 각 케이스에서 설정 하나만 바꿔 비교하고 관제 데이터, 앱 로그, Linux 도구 출력으로 결과를 검증했습니다.

| 문서 | 내용 |
| --- | --- |
| [docs](docs/) | 실험 조건, 이슈 3건과 전후 비교, 보너스 스케줄링 분석 |
| [동료평가 준비 자료](docs/peer-review.md) | 개념 설명, 예시 문답 14개, 발표 리허설 |
| [재현 방법](docs/reproduction.md) | 부트 요구조건, 실행·관제 명령, 증거 위치 |
| [실측 원본 ZIP](evidence.zip) | PID별 CSV, 앱 로그, ps·top·chrt 출력, 커널 스케줄러 추적 |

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
```
