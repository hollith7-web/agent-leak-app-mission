# 재현 방법과 증거 안내

저장소 루트에서 명령을 실행합니다.

## 부트 조건과 확인 결과

| 항목 | 실험 설정 |
| --- | --- |
| 계정 | Linux 일반 사용자 nobody (UID 65534) |
| 실행 환경 | Ubuntu Base 24.04.3, Linux 6.1.0-50-amd64, QEMU 2 vCPU, MemTotal 2,012,140 KiB |
| `AGENT_HOME` | 실행별로 새 작업 디렉터리 생성 |
| `AGENT_PORT` | 15034로 설정. `/proc/net/tcp`에서 `00000000:3ABA` 리스너 확인 |
| `AGENT_UPLOAD_DIR` | `$AGENT_HOME/upload_files` |
| `AGENT_KEY_PATH` | `$AGENT_HOME/api_keys`. `secret.key`의 값은 과제 지정용 `agent_api_key_test` |
| `AGENT_LOG_DIR` | 실행 계정이 쓸 수 있는 `$AGENT_HOME/logs` |
| `MEMORY_LIMIT` | 정수 50~512MB |
| `CPU_MAX_OCCUPY` | 정수 10~100% |
| `MULTI_THREAD_ENABLE` | true/false, 1/0, yes/no |

보고서에 포함한 전후 실행 6건과 별칭 검사 4건에서 부트 검사를 통과했습니다. 환경변수, 디렉터리, 키를 하나씩 잘못 지정한 9건은 종료 코드 1을 기록했습니다. [부트 검사 원본 ZIP](../results/evidence.zip)의 `evidence/boot-checks/`

## 재현

격리된 Linux에서 일반 사용자로 실행합니다. 이 실험은 Ubuntu Base 24.04.3, x86_64 Linux 6.1, QEMU TCG 2 vCPU에서 수행했습니다. 바이너리는 제공 ZIP에서 Linux 아키텍처와 일치하는 것을 꺼냅니다. 실측에 사용한 파일은 x86_64용입니다.

```bash
chmod +x /path/to/agent-leak-app-x86
bash scripts/run-lab.sh /path/to/agent-leak-app-x86 ./mission-runs
python3 scripts/verify-evidence.py ./mission-runs
```

Linux의 Bash, procps(ps·top), util-linux(setsid·chrt), GNU 기본 명령과 /proc을 사용합니다. 검증 스크립트는 Python 3 표준 라이브러리를 사용합니다. 포트 15034는 게스트에서 비어 있어야 합니다. 실험 중 0.0.0.0:15034에 바인딩하므로 외부와 연결된 게스트에서는 VM 네트워크를 격리한 뒤 실행합니다. 전체 실행은 약 3분입니다. 재실행할 때는 새 결과 디렉터리를 지정합니다.

한 케이스만 실행하려면 아래와 같이 지정합니다. 인자는 바이너리, 새 결과 경로, 메모리 한계(MB), CPU 설정(%), 동시 실행 여부, 관찰 시간(초) 순서입니다.

```bash
bash scripts/run-case.sh /path/to/agent-leak-app-x86 ./oom-50 50 40 false 55
MONITOR_INTERVAL=0.10 bash scripts/run-case.sh /path/to/agent-leak-app-x86 ./cpu-hires 512 100 false 44
```

| 케이스 | Before | After | 공통 설정 |
| --- | --- | --- | --- |
| OOM | MEMORY_LIMIT=50 | MEMORY_LIMIT=200 | CPU=40, MULTI_THREAD_ENABLE=false |
| CPU | CPU_MAX_OCCUPY=100 | CPU_MAX_OCCUPY=40 | MEMORY_LIMIT=512, MULTI_THREAD_ENABLE=false |
| Deadlock | MULTI_THREAD_ENABLE=true | MULTI_THREAD_ENABLE=false | MEMORY_LIMIT=512, CPU=40 |

실행기는 실행별 AGENT_HOME과 upload_files, api_keys, 쓰기 가능한 logs를 생성합니다. 제공된 테스트 키를 api_keys/secret.key에 쓰고 권한을 0600으로 설정합니다. 앱의 표준 출력과 로그를 저장하고 별도 프로세스 그룹에서 정리합니다. run.txt의 OBSERVATION 및 LAB_CLEANUP으로 앱 자체 종료와 관찰 종료 후의 정리를 구분합니다.

## 증거 읽기

- 이 폴더의 [이슈 보고서](README.md)에는 GitHub Issue용 Markdown 3건과 스케줄링 분석이 있습니다.
- 저장소 루트의 `evidence/{oom,cpu,deadlock}-{before,after}/`는 PDF에 인용한 실행입니다. `run.txt`에는 시간·PID·설정·종료 정보, `monitor.csv`에는 PID별 RSS와 CPU, `system.log`에는 ps, ps -L, top -H, chrt 및 리스너 출력이 들어 있습니다. `stdout.log`와 `home/logs/agent_app.log`는 앱 로그입니다.
- 저장소 루트의 `evidence/console/`에는 PTY로 다시 수집한 SELF-TERMINATED·WATCHDOG 콘솔 문구가 있습니다. `evidence/cpu-hires/`는 0.10초 간격 설정으로 표집한 보완 실행입니다.
- 저장소 루트의 `evidence/boot-checks/`는 잘못된 설정 9건과 1/0·yes/no 별칭 4건의 부트 로그입니다. 별칭의 종료 코드 124는 부트 통과 뒤 시험 제한시간이 끝나면서 기록됐습니다.
- 저장소 루트의 `evidence/scheduling-app/`와 `evidence/bonus/app-switches.txt`는 앱의 보너스 실행·전환 추적, `evidence/rr-verified/`는 100ms SCHED_RR 비교의 실제 기록입니다.
- 저장소 루트의 `evidence/kernel-oom.txt`는 게스트의 oom_kill 카운터와 OOM 메시지 확인 결과입니다. OOM Before의 원본 시각은 UTC이고, PDF의 설명은 한국 표준시입니다.

관제의 프로세스 CPU는 한 코어 기준의 구간 비율이고, 게스트 CPU는 전체 vCPU 기준입니다. 앱 로그 자체의 Current Load는 앱 지표입니다. RSS는 PID별 값이며 부모·자식 공유 페이지의 중복을 피하기 위해 합산하지 않습니다. 첫 샘플의 구간 CPU는 NA입니다.

## 보너스 재현

```bash
bash scripts/run-case.sh /path/to/agent-leak-app-x86 ./scheduling-app 512 40 false 21
grep -E 'Registered Tasks|Task Started|Task Completed' ./scheduling-app/stdout.log
grep SCHED_OTHER ./scheduling-app/system.log
```

커널 추적은 격리 VM에서 tracefs에 접근할 수 있는 계정의 작업입니다. 앱 실행은 일반 사용자 터미널에서 유지합니다. 별도의 tracefs 인스턴스에서 sched_switch 이벤트의 filter를 `prev_comm ~ "agent-leak-app*" || next_comm ~ "agent-leak-app*"`로 설정하고 앱 실행 구간을 기록합니다. RR 대조는 세 작업을 같은 vCPU에 고정하고 `chrt -r 10`으로 동일 정책·우선순위를 적용한 뒤 PID 필터로 전환을 기록합니다. 실제 사용한 필터와 시각은 각 추적 파일 첫 줄 및 이벤트 행에 남아 있습니다.

```bash
python3 -m zipfile -e results/evidence.zip .
python3 scripts/verify-evidence.py ./evidence
```

실측용 x86_64 바이너리 SHA-256

```text
7e0a19cfa80ece6b547a5008273661f0d4d71e526e96b51e0d0f341dd1bb3e40
```

## 추가 스택 수집 재현

격리한 x86_64 Linux 게스트에서 앱은 일반 사용자로 실행한다. 별도의 관측 셸에서만 tracefs와 대상 프로세스 스택에 접근한다. 이 실험은 Linux 6.1, py-spy 0.4.4, Python 3.10.12 패키징 바이너리를 사용했다.

1. 앱 실행 전에 격리 게스트의 tracefs에 `p:mission_write vfs_write msg=+u0(%si):string` 이벤트를 등록하고 `events/kprobes/mission_write/enable`을 1로 설정한다. 이 식은 x86_64의 두 번째 인자 레지스터를 사용한다. 게스트는 실험 앱만 실행하고 원시 쓰기 버퍼는 외부에 전송하지 않는다.
2. `bash scripts/run-case.sh /path/to/agent-leak-app-x86 ./stack-case 512 40 true 65`로 시작한다. stdout.log에 두 BLOCKED가 나온 뒤 추적을 끈다. trace에서 앱의 LOCK ACQUIRED와 BLOCKED 메시지만 추려 작성자 TID를 읽는다.
3. run.txt의 LAUNCHER_PID를 부모로 하는 앱 자식 PID를 `ps -o pid= --ppid "$leader"`로 확인한다. 관측 창 안에 `bash scripts/capture-stacks.sh "$pid" /path/to/py-spy > stacks.txt`를 실행한다. Python 스택·숫자 TID별 커널 스택과 같은 실행의 쓰기 이벤트를 짝짓는다.
4. 수집 후 `-:mission_write`를 kprobe_events에 써서 이 실험의 이벤트를 제거한다. 다음 실행의 PID와 TID는 다시 조회한다. [실측 예시](../results/live-capture.md)
