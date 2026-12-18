# 동료평가 문항별 답변과 증거 확인법

[리눅스 명령어 해설 모음](linux-commands.md) · [oom-before 50 40 false 55를 순서대로 읽는 법](linux-commands.md#cmd-run-case)

> 코드 아래 **명령 해설**에서 원하는 항목을 누르면 해당 설명으로 이동한다. 브라우저의 뒤로 가기를 누르면 읽던 답변으로 돌아온다.

[추가 실전 문답과 테스트 결과](#peer-extra) · HOLD, VSZ, 다중 PID, 사전 경보, 세 장애 동시 대응, cron 점검

**이 문서에서 ‘거래’는 무슨 뜻인가요?**　앱이 [기다리는 작업을 `transactions`라고 기록](../../results/evidence/deadlock-before/stdout.log#L30-L42)해서 이전 설명에 ‘거래’라고 썼습니다. 여기서는 **워커가 맡은 프로그램 내부 작업**을 뜻합니다. 워커 1은 메모리 A에서 데이터를 처리하고 마무리에 소켓 풀 B가 필요합니다. 워커 2는 소켓 풀 B에서 연결 작업을 하고 로그를 쓰려면 A가 필요합니다. 실제 결제나 데이터베이스 트랜잭션을 확인한 것은 아닙니다. 뒤의 결제 사례는 운영 상황을 가정한 예시입니다.

**완료 메시지 주의**　동시 실행을 끄고 앱을 새로 실행하면 [Healthy System Monitoring → Thread-A·B·C → All tasks completed.](../../results/evidence/deadlock-after/stdout.log#L30-L52) 순으로 나옵니다. 확인한 것은 교착 경로를 피하고 새 실행의 작업이 완료됐다는 사실입니다. 앞서 멈춘 두 워커의 작업이 재개됐다는 증거는 없습니다.

## 이 Windows PC에서 Linux 실험 다시 돌리기 · 동료평가용

### 전체 실시간 메뉴 · 이 PC에 준비된 QEMU

작업 폴더의 `LIVE-DEMO.cmd`를 더블클릭하거나 Windows PowerShell에서 아래 명령을 실행한다. 이 도우미와 VM 이미지는 해당 PC 전용이다. 다른 PC에서는 아래 Linux 실습으로 이동한다.

```powershell
Set-Location "$HOME\Documents\Codex\2026-12-08\new-chat-4"
python -X utf8 .\work\live-demo.py
```

메뉴에서 1 메모리, 2 CPU, 3 교착, 4 경보(추가 구현), 5 스케줄링 추론(과제 보너스), 6 전체 중 하나를 고른다. 실험이 끝나면 같은 VM에서 다음 번호를 고른다. 0을 누르면 종료한다. 명령 끝에 `all`이나 `cpu`를 직접 붙이면 해당 실험만 마치고 종료한다. 기본으로 조건 미충족 주제만 한 번 재시도한다. 첫 결과는 그대로 두고 새 결과는 `retry-주제/`에 분리한다. VM 종료 전 선택한 측정 파일 6종을 같은 세션 폴더의 `mission-runs/`로 복사한다. 세션의 출력은 `work/live-results/날짜-시각-menu/live.log`에 남는다.

|화면 표시|설명할 내용|
|---|---|
|`[바꿀 값]`과 `[고정]`|앱의 세 설정 중 하나를 바꾸고 나머지를 유지한 이유를 설명한다.|
|`[demo.py → Bash]`와 `[실험기]`|Python이 조건별로 run-case.sh를 호출한다. 런처 PID를 받아 monitor.sh를 시작하고 ps, top, chrt로 상태를 보완한다.|
|`[앱 자체 로그]`|앱이 직접 출력한 메시지 중 이번 주제에 맞는 줄이다.|
|`[리눅스 측정]`과 `[관제 도구]`|monitor.sh가 읽은 CPU와 RSS, 별도로 발생시킨 경보를 보여 준다.|
|`[종료 주체]`와 `[판정]`|앱의 자체 종료 선언, 위반 뒤 종료 추정, 관찰 기한 뒤 실험기 정리를 구분한다. CPU 위반이 시간 안에 재현되지 않으면 첫 결과와 재시도 결과를 함께 보여 준다.|

### 교착만 빠르게 확인하는 기존 도우미

**내 PC에서 발표할 때는 PowerShell을 열고 아래 두 줄을 한 번에 붙여 넣는다.** 이미 준비해 둔 QEMU와 실험 이미지를 사용한다. 별도로 WSL을 설치하거나 Ubuntu 창을 열 필요가 없다.

```powershell
Set-Location "$HOME\Documents\Codex\2026-12-08\new-chat-4\work"
python .\peer-local.py
```

> **사용 범위**　이 명령은 최초 실험에 쓴 Windows PC 전용이다. `work` 폴더의 실행 도우미, 과제 바이너리가 든 이미지와 QEMU는 공개 저장소에 포함하지 않았다. 다른 PC에서 저장소만 내려받았다면 바로 아래 **Linux에서 직접 실행하기** 절을 따른다. 이 로컬 데모는 교착 두 조건을 실시간으로 비교한다. OOM·CPU까지 시연할 때는 아래 Linux 실습 3단계를 참고한다.

### 화면에서 무엇을 보여 주나요?

1. `Log:` 뒤에 이번 실행의 파일 경로가 뜬다. `LAB_READY`와 `Linux 6.1.0-50-amd64`, `Ubuntu 24.04.3 LTS`가 보이면 가상 머신이 부팅된 것이다. 검은색 리눅스 창이 따로 뜨지 않는다.
2. 첫 실행 약 18초 뒤 `PID TID STAT WCHAN TIME RSS` 표가 나온다. 같은 PID 아래 서로 다른 TID가 `futex_wait_queue`에서 대기하는지 보고, 바로 이어지는 두 워커의 `BLOCKED`와 CSV 표본을 읽는다.
3. 각 조건을 32초씩 관찰한다. 부팅과 정리까지 1~2분 정도 기다린다. 화면이 잠시 조용해도 두 번째 실행이 끝나야 결과가 모인다. 출력 순서보다 각 줄 앞의 **before / after 폴더 이름**을 먼저 본다.
4. `PASS: deadlock comparison`이 출력되면 비교가 끝난다. 가상 머신은 자동 종료되고 Windows에는 요약 로그가 남는다. 가상 머신 안의 개별 파일은 종료 후 사라진다.

```text
deadlock-before/stdout.log  → Worker-Thread-1 ... BLOCKED
deadlock-before/stdout.log  → Worker-Thread-2 ... BLOCKED
deadlock-after/stdout.log   → All tasks completed.
두 run.txt                  → OBSERVATION=alive_at_deadline
```

**발표할 때 할 말**　“Windows에서 QEMU로 리눅스 가상 머신을 띄웠습니다. 메모리 설정 512 MB와 CPU 설정 40%는 고정하고 동시 실행만 켰다가 껐습니다. 두 경우 모두 관찰 기한까지 살아 있지만, 동시 실행에서는 두 워커가 서로의 락을 기다렸고 직렬 실행에서는 완료 로그가 나왔습니다. 그래서 PID와 작업 완료를 따로 확인했습니다.”

### 결과를 다시 보려면

같은 PowerShell에서 다음 명령을 실행한다. 최근 실험을 다시 읽으므로 프로그램을 한 번 더 돌릴 필요가 없다.

```powershell
$log = Get-ChildItem -File -Filter 'peer-*.log' | Sort-Object LastWriteTime -Descending | Select-Object -First 1
Select-String -Path $log.FullName -Pattern 'futex_wait|LOCK ACQUIRED|BLOCKED|All tasks completed|OBSERVATION=|PEER_DONE='
notepad.exe $log.FullName
```

`PEER_DONE=0`은 검사 셸이 정상 종료했다는 뜻이다. 실제 두 조건의 차이는 위의 로그로 확인한다. `WAIT_STATUS=143`과 `alive_at_deadline`이 함께 나온 경우에는 관찰 기한 후 실험기가 정리한 결과다. 실행이 실패하면 `Log:`에 표시된 파일의 마지막 줄과 PowerShell 오류를 함께 확인한다.

### 이 PC에서는 어떤 순서로 실행했나요?

|단계|실제 역할|
|---|---|
|Windows · `peer-local.py`|발표용으로 추가한 실행 도우미다. `qemu\qemu-system-x86_64.exe`로 `linux` 커널과 `demo.gz` 이미지를 불러온다. CPU 2개와 메모리 2,048 MiB를 할당하고 외부 네트워크 장치 없이 실행한다.|
|Linux · `guide-check.sh`|부팅된 게스트에서 일반 사용자 권한으로 실행한다. 첫 실험 도중 `ps -L`과 `tail`로 대기 위치, 앱 로그, 측정값을 읽고 두 번째 실험까지 실행한다.|
|Linux · [run-case.sh](../../scripts/run-case.sh)|과제 앱을 실행하고 실험별 폴더를 만든다. 앱의 메시지는 `stdout.log`로 보낸다.|
|Linux · [monitor.sh](../../scripts/monitor.sh)|앱과 별도로 실행되는 셸 스크립트가 `/proc`에서 CPU와 RSS를 측정해 `monitor.csv`에 쓴다. PowerShell 화면에는 각 파일의 발췌가 보인다.|

다음은 `guide-check.sh` 안에서 두 조건을 실행하는 부분이다. 위 PowerShell 명령이 자동으로 수행하므로 따로 입력할 필요가 없다.

```bash
bash scripts/run-case.sh "$APP" "$RUN/deadlock-before" 512 40 true 32 &
job=$!
# 중간의 관찰 명령은 생략
wait "$job"
bash scripts/run-case.sh "$APP" "$RUN/deadlock-after" 512 40 false 32
```

**명령 해설**　[run-case.sh 인자](linux-commands.md#cmd-run-case) · [bash](linux-commands.md#cmd-bash) · [setsid](linux-commands.md#cmd-setsid) · [변수와 인자](linux-commands.md#cmd-variables) · [kill과 wait](linux-commands.md#cmd-kill) · [리다이렉션과 파이프](linux-commands.md#cmd-redirect)

`&`는 첫 실험을 뒤에서 실행해 그동안 관찰 명령을 쓸 수 있게 한다. 실제 스크립트는 `job=$!`로 그 백그라운드 프로세스의 PID를 저장하고 `wait "$job"`으로 종료를 기다린다. 두 실험이 같은 포트를 동시에 사용하지 않게 하기 위해서다.

## Linux에서 직접 실행하기 · 동료평가 실습

**처음이라면 1~3단계만 따라 하면 된다.** 실제 과제 프로그램을 두 번 실행해 교착이 발생한 경우와 회피한 경우를 약 1분 동안 비교한다. 4단계는 평가자 앞에서 셸 명령으로 같은 실험을 직접 보여 주는 방법이다. 두 실험은 같은 포트를 쓰므로 앞선 실행을 마친 뒤 다음 실험을 시작한다.

### 1. 저장소와 과제 실행 파일 준비

아래 예시는 **Ubuntu 24.04의 일반 사용자 계정**과 Bash 기준이다. 저장소에는 관제 도구와 실측 기록이 있다. 프로그램은 과제 페이지에서 받은 `agent-app-leak.zip`을 사용한다. 먼저 Linux의 다운로드 폴더에 그 ZIP을 두고 터미널을 연다.

```bash
# 설치가 필요한 경우에만 실행
sudo apt update
sudo apt install -y git unzip python3 procps util-linux iproute2 file

# 처음 한 번만 내려받는다. 이미 받았다면 해당 저장소 폴더로 이동한다.
git clone https://github.com/hollith7-web/agent-leak-app-mission.git
cd agent-leak-app-mission
pwd
ls scripts
```

**명령 해설**　[설치와 폴더 이동](linux-commands.md#cmd-prep)

다음 블록은 ZIP 안에서 현재 CPU에 맞는 실행 파일을 찾아 `APP`이라는 변수에 경로를 저장한다. 파일을 다른 곳에 받았다면 첫 줄만 수정한다. 이미 압축을 푼 경우에는 `APP="/실제/경로/agent-leak-app-x86"`처럼 직접 지정해도 된다.

```bash
ZIP="$HOME/Downloads/agent-app-leak.zip"
BIN_DIR=$(mktemp -d)
unzip -q "$ZIP" -d "$BIN_DIR"
uname -m
case "$(uname -m)" in
  x86_64) arch=x86 ;;
  aarch64|arm64) arch=arm64 ;;
  *) arch=unsupported ;;
esac
APP=$(find "$BIN_DIR" -type f ! -path '*/__MACOSX/*' \
  \( -name "agent-leak-app-$arch" -o -name "agent-app-leak-$arch" \) -print -quit)
printf '실행 파일 = %s\n' "$APP"
```

**명령 해설**　[압축 풀기와 파일 찾기](linux-commands.md#cmd-find) · [변수와 인자](linux-commands.md#cmd-variables) · [printf](linux-commands.md#cmd-printf)

**경로가 비어 있으면 여기서 멈춘다.** `find "$BIN_DIR" -type f`로 실제 이름을 확인하고 맞는 파일을 `APP`에 지정한다. 아래부터는 같은 터미널에서 진행한다. 터미널을 새로 열면 `APP`도 다시 지정해야 한다.

### 2. 실행 전 확인

```bash
chmod +x "$APP"
file "$APP"
id -u
python3 --version
ss -ltn 'sport = :15034'
```

**명령 해설**　[실행 조건 확인](linux-commands.md#cmd-check) · [Python과 데모 옵션](linux-commands.md#cmd-python)

- `file`에 Linux ELF와 해당 CPU 아키텍처가 표시되는지 확인한다. 제출 실측은 x86_64 환경에서 진행했다.
- `id -u`가 0이면 일반 사용자로 다시 접속한다. 실험은 `sudo` 없이 실행한다. Python은 3.10 이상을 사용한다.
- `ss` 결과에 헤더만 보이면 포트가 비어 있다. LISTEN 행이 보이면 기존 실험이 끝났는지 확인한다. 앱은 모든 IPv4 인터페이스의 15034 포트에 바인딩하므로 준비가 끝나면 외부에서 접근할 수 없는 격리된 VM에서 실험한다.

### 3. 실제 교착을 먼저 재현하고 결과 비교하기

```bash
python3 scripts/demo.py deadlock --live "$APP"
```

**명령 해설**　[Python과 데모 옵션](linux-commands.md#cmd-python)

첫 줄에 **실시간 Linux 실험**이 표시되고 그 아래에 **실측 저장 위치**가 나온다. `--live "$APP"`를 생략하면 저장된 자료를 재생한다. 실시간 모드에서는 실행기가 테스트 키와 디렉터리, 환경변수를 준비하고 앱과 관제 스크립트를 함께 시작한다.

|순서|화면에서 찾을 내용|동료에게 설명할 내용|
|---|---|---|
|처음 약 32초|deadlock-before, 동시 실행 true, 두 LOCK ACQUIRED와 두 WAITING for|각 워커가 락 하나를 가진 채 상대 락을 요청한다. 로그가 멈춰도 PID와 RSS 표본이 계속 나온다.|
|다음 약 32초|deadlock-after, 동시 실행 false, All tasks completed.|같은 메모리·CPU 설정에서 동시 실행만 끄자 작업이 완료됐다.|
|마지막|두 실행의 경과 시간과 `확인한 시연 조건 1/1`|두 경우 모두 관찰 기한까지 살아 있을 수 있다. 완료 메시지와 대기 관계가 판정 근거다.|

다른 장애를 보고 싶으면 아래에서 원하는 **한 줄**을 선택한다. 마지막 줄은 약 4분 동안 다섯 항목을 순차 실행한다.

```bash
python3 scripts/demo.py oom --live "$APP"
python3 scripts/demo.py cpu --live "$APP"
python3 scripts/demo.py monitor --live "$APP"
python3 scripts/demo.py schedule --live "$APP"
python3 scripts/demo.py all --live "$APP"
```

**명령 해설**　[Python과 데모 옵션](linux-commands.md#cmd-python)

전체 실행에서 `5/5`를 확인한 뒤 저장된 여섯 비교 실험을 별도로 검사할 수도 있다. 아래 경로는 화면에 출력된 **전체 실행의 실측 저장 위치**로 바꾼다. CPU 부하가 매번 다르게 증가해 46초 이내에 위반이 재현되지 않으면 그 실행의 결과와 재시도 결과를 구별한다. 단일 항목 실행 폴더에는 검증기가 요구하는 나머지 실험이 없다.

```bash
python3 scripts/verify-evidence.py "/실측/저장/위치/demo-xxxxxx"
```

**명령 해설**　[Python과 데모 옵션](linux-commands.md#cmd-python)

마지막에 `Evidence verification passed.`가 나오면 검증기를 통과한 것이다. 실패하면 표시된 실험 폴더에서 `run.txt`의 설정과 종료 시각, `stdout.log`의 마지막 메시지, `monitor.stderr`의 수집 오류를 차례로 확인한다.

### 4. 셸로 직접 실행하고 다른 터미널에서 관찰하기

**명령 한 줄 읽기**　[`oom-before 50 40 false 55`](linux-commands.md#cmd-run-case)는 **결과 폴더 → 메모리 한도 50 MB → CPU 설정 40% → 동시 실행 끄기 → 최대 55초 관찰** 순서다. 앱이 먼저 종료되면 측정도 끝난다. [실제 9.02초 종료 기록](../../results/evidence/oom-before/run.txt#L9-L18)을 확인할 수 있다.

**터미널 A**에서 1~2단계의 `APP`이 설정된 상태로 아래를 실행한다. 인자는 차례로 실행 파일, 새 결과 폴더, 메모리 한도(MB), CPU 설정(%), 동시 실행 여부, 관찰 시간(초)이다. 두 조건 모두 32초 동안 관찰한다. 먼저 터미널 B까지 열어 두면 편하다.

```bash
mkdir -p mission-runs
RUN=$(mktemp -d mission-runs/peer-XXXXXX)
realpath "$RUN"
export TZ=KST-9 PYTHONUNBUFFERED=1
bash scripts/run-case.sh "$APP" "$RUN/deadlock-before" 512 40 true 32
```

**명령 해설**　[작업 폴더와 환경변수](linux-commands.md#cmd-dirs) · [run-case.sh 인자](linux-commands.md#cmd-run-case) · [bash](linux-commands.md#cmd-bash) · [setsid](linux-commands.md#cmd-setsid)

실행 중 터미널 A가 조용한 이유는 앱 출력과 측정값을 파일에 저장하기 때문이다. [run-case.sh](../../scripts/run-case.sh)가 앱을 백그라운드로 시작한 뒤 `$!`로 런처 PID를 얻고 [monitor.sh](../../scripts/monitor.sh)를 자동 실행한다. 별도 관제 프로세스를 추가로 띄울 필요가 없다.

**터미널 B**를 열고 A에서 `realpath`가 출력한 절대 경로를 아래 첫 줄에 넣는다. 앱이 시작된 지 약 15초가 지난 뒤 실행한다.

```bash
RUN="/터미널A에서/출력한/경로/peer-XXXXXX"
DIR="$RUN/deadlock-before"
leader=$(sed -n 's/^LAUNCHER_PID=\([0-9]*\).*/\1/p' "$DIR/run.txt")
pid=$(ps --ppid "$leader" -o pid= | awk 'NR==1 {print $1}')
printf '런처 PID=%s  앱 PID=%s\n' "$leader" "$pid"
ps -L -p "$pid" -o pid,tid,stat,wchan:28,time,rss
tail -n 4 "$DIR/stdout.log"
tail -n 4 "$DIR/monitor.csv"
```

**명령 해설**　[sed](linux-commands.md#cmd-sed) · [ps](linux-commands.md#cmd-ps) · [awk](linux-commands.md#cmd-awk) · [printf](linux-commands.md#cmd-printf) · [tail](linux-commands.md#cmd-tail) · [변수와 인자](linux-commands.md#cmd-variables)

- `sed`는 실행 기록에서 런처 번호를 뽑는다. `ps --ppid`로 그 자식인 앱을 찾는다. 앱 PID가 비어 있으면 부트 중인지, 관찰이 끝났는지 A와 `run.txt`에서 확인한다.
- `ps -L`의 TID는 스레드 번호, WCHAN은 커널 대기 위치, TIME은 누적 CPU 시간, RSS는 상주 메모리(KiB)다. 같은 프로세스의 스레드들이 공유하는 RSS를 더하지 않는다.
- `tail` 두 줄은 각각 앱의 마지막 메시지와 직접 수집한 CSV 표본을 보여 준다. 5초 뒤 다시 실행해 **CSV 시각은 바뀌는데 앱의 마지막 메시지는 그대로인지** 확인한다. WCHAN이 권한 때문에 가려지는 환경에서는 락 로그와 작업 완료 여부를 함께 본다.

```bash
# 두 번째 프레임의 스레드별 구간 CPU를 확인한다.
top -b -H -d 1 -n 2 -p "$pid"

# CSV가 추가되는 모습을 지켜본다. Ctrl+C로 터미널 B의 tail만 끝낸다.
tail -f "$DIR/monitor.csv"
```

**명령 해설**　[top](linux-commands.md#cmd-top) · [tail](linux-commands.md#cmd-tail)

**실제 확인 예시**　12월 18일 Linux VM에서는 런처가 124, 앱이 132였다. 앱의 TID 132·268·269가 모두 `futex_wait_queue`에 있었고, 경과 16.95초와 17.54초의 PID 132 표본은 모두 RSS 17,504 KiB, 구간 CPU 0.0%였다. 두 워커의 마지막 로그는 각각 B와 A를 기다리는 BLOCKED였다. 실습할 때는 본인 화면의 PID를 사용한다.

**터미널 A**에서 첫 명령이 끝나 프롬프트가 돌아오면 아래를 실행한다. 같은 관찰 시간으로 비교하며 변경한 앱 설정은 true → false 한 가지다.

```bash
bash scripts/run-case.sh "$APP" "$RUN/deadlock-after" 512 40 false 32
grep -EH 'LOCK ACQUIRED|WAITING for|All tasks completed' "$RUN"/deadlock-*/stdout.log
grep -H 'OBSERVATION=' "$RUN"/deadlock-*/run.txt
```

**명령 해설**　[run-case.sh 인자](linux-commands.md#cmd-run-case) · [grep](linux-commands.md#cmd-grep)

결과에서 파일명 앞의 `deadlock-before`와 `deadlock-after`를 구별한다. Before에는 서로 반대편 자원을 기다리는 두 메시지가, After에는 완료 메시지가 보여야 한다. 마지막 두 줄이 모두 `alive_at_deadline`이어도 작업 결과가 다른 이유를 설명하면 된다. [부트 조건과 장애별 개별 명령](../reproduction.md) · [교착 실측 보고서](../reports/03-deadlock.md)

## 저장된 실험을 재생하고 결과 읽기

**Windows에서 전체 결과를 보려면** [저장소 ZIP](https://github.com/hollith7-web/agent-leak-app-mission/archive/refs/heads/main.zip)을 내려받아 압축을 풀고, `scripts/demo.cmd`를 더블클릭한다. Python 3.10 이상이 필요하다. `선택 >`에 **6**을 입력하고 Enter를 누르면 기존 실측 기록을 10배속으로 재생한다. 약 24초 뒤 **시연 요약**이 나오며, 다시 메뉴가 뜨면 위로 스크롤해 결과를 읽는다. 확인을 마친 뒤 **0**을 입력하면 종료된다.

### 발표 중 원하는 장면만 보기

아래 명령은 압축을 푼 폴더에서 `README.md`와 `scripts/`가 보이는 위치에 터미널을 열고 실행한다. Linux와 macOS에서는 `python`을 `python3`로 바꾼다. 재생 모드는 [실측 원본 ZIP](../../results/evidence.zip)을 직접 읽으므로 과제 바이너리나 추가 압축 해제가 필요 없다.

```bash
# 메뉴를 열지 않고 전체 결과를 즉시 확인
python scripts/demo.py all --speed 0

# 교착 전후만 3배속으로 재생
python scripts/demo.py deadlock --speed 3
```

**명령 해설**　[Python과 데모 옵션](linux-commands.md#cmd-python)

|메뉴|화면에서 찾을 증거|기본 재생 결과와 해석|
|---|---|---|
|1 · OOM|RSS 막대, Current Heap, Memory limit exceeded|50 MB에서 9.02초, 200 MB에서 26.46초에 종료된다. 한도를 높여도 두 번 모두 보호 종료된다.|
|2 · CPU|Threshold Violated, Starting cooldown, 결과 행|100% 설정은 29.29초에 종료되고 40% 설정은 46.10초까지 생존한다. 두 상태가 모두 143이어도 종료 시점과 주체가 다르다.|
|3 · 교착|LOCK ACQUIRED → WAITING, TID별 futex 대기, All tasks completed.|병렬 모드에서는 두 워커가 서로의 락을 기다린다. 동시 실행을 끄면 스케줄러의 A·B·C 작업이 완료된다. 두 실행 모두 PID가 살아 있어 작업 완료 여부로 구별한다.|
|4 · 관제|FIRING과 PID|같은 PID의 RSS가 40 MiB 이상으로 3회 연속 관측되면 경보가 뜬다. 재생에서는 저장된 CSV로 경보 시점을 다시 계산한다.|
|5 · 보너스|Thread-A·B·C의 Task Started와 Task Completed|앞 작업이 완료된 뒤 다음 작업이 시작된다. 관측한 앱 처리 순서는 FCFS와 일치한다.|

**결과 행 읽기**　왼쪽의 초는 실행 후 경과 시간이고 CPU는 한 코어 기준의 구간 사용률이다. RSS는 실제 메모리에 상주하는 크기다. 아래 두 행은 CPU 기본 재생에서 볼 수 있다.

```text
결과  29.29초 · 관측 중 종료 · wait 143 · RSS 최고 17.09 MiB
결과  46.10초 · 기한까지 생존 후 실험기 정리 · wait 143 · RSS 최고 343.09 MiB
```

첫 행에서는 앱이 임계치를 넘겨 종료됐다. 둘째 행에서는 관찰을 마친 실행기가 정리 신호를 보냈다. 따라서 46.10초는 확인한 최소 생존 시간이다. 마지막에 `확인한 시연 조건 5/5`가 나오면 다섯 시연의 판정 조건이 모두 충족된 것이다. 한 항목만 실행하면 `1/1`로 표시된다. `!`가 붙은 항목은 해당 실험의 설정과 마지막 로그를 대조한다.

---

평가표의 순서대로 항목 1은 제출물 확인 8문항, 항목 2는 도구 사용 3문항, 항목 3은 원리 4문항, 항목 4는 운영 판단과 회고 5문항을 담았다. 항목 5는 보너스 크레딧의 근거다. 인용한 최초 실행, 전체 재실행, 추가 추적 실행은 각각 별개다. PID와 타임스탬프는 해당 실행 안에서만 연결한다.

## 항목 1 · 결과물이 증명하는 것

### 1-1. [OOM] 메모리 사용량이 선형적으로 증가하다가 프로세스가 강제 종료되는 패턴이 로그에 기록되어 있는가?

**관련 명령**　[/proc](linux-commands.md#cmd-proc) · [while read](linux-commands.md#cmd-read)

**답변 예시**　예. 200 MB 실험에서 MemoryWorker가 약 3초마다 25 MB씩 25, 50, 75, …, 200 MB를 기록했습니다. 따라서 앱 힙은 시간에 따라 대략 일정한 기울기로, 실제 로그에서는 계단 모양으로 증가했습니다. 200 MB에 닿자 MemoryGuard가 한계 도달과 자체 종료를 기록했습니다.

**증거 읽기**　50 MB 실행에서도 자식 PID 171의 RSS가 4.15초의 17,768 KiB에서 5.81초의 43,636 KiB로 늘고 8.12초에도 같은 값이었습니다. 앱 힙은 앱이 센 할당량이고 RSS는 해당 시점에 RAM에 상주한 프로세스 페이지의 크기입니다. 관제 샘플 사이에 마지막 할당과 종료가 일어날 수 있으므로 RSS 그래프가 정확히 50 MB를 찍을 필요는 없습니다. 첫 OOM 로그의 09:11:17 UTC는 18:11:17 KST입니다. [OOM 보고서](../reports/01-oom.md) · [RSS 그래프와 원본 줄 번호](../../results/repeat-results.md)

### 1-2. [OOM] 환경변수(MEMORY_LIMIT) 조정 후 프로세스 생존 시간이 늘어난 Before & After 비교 결과가 있는가?

**답변 예시**　CPU 설정을 40, 동시 실행을 false로 고정하고 메모리 한도만 50 MB에서 200 MB로 올렸습니다. 첫 실행의 종료 시점은 9.02초에서 26.46초로 17.44초 늦어졌습니다. 같은 조건의 재실행에서도 11.72초에서 36.71초로 늘었습니다.

**해석**　두 실행씩 평균을 내면 각각 10.37초와 31.59초입니다. 네 번 모두 해당 힙 한계에서 wait 137로 끝났습니다. 따라서 한도 조정은 조사 시간을 벌어 주지만, 살아 있는 객체가 계속 누적되는 경로는 별도로 찾아야 합니다. 조건당 2회라는 표본 수도 함께 밝힙니다. [두 조건의 평균·표준편차](../../results/repeat-results.md)

### 1-3. [CPU] CPU 사용률이 임계치를 초과하여 프로세스가 종료되는 패턴이 로그에 기록되어 있는가?

**관련 명령**　[top](linux-commands.md#cmd-top) · [ps](linux-commands.md#cmd-ps)

**답변 예시**　앱이 사용하는 부하 지표에서 확인했습니다. 18:12:21.389에 5.00%였던 Current Load가 18:12:46.357에 56.36%가 됐고, 110 ms 뒤 CpuWorker가 같은 값으로 임계치 위반을 기록했습니다. 실행 결과는 wait 143이었습니다. PTY 재실행에서는 Watchdog의 SIGTERM 메시지도 보였습니다.

**검증 포인트**　100이라는 설정값과 실제 위반 로그의 56.36은 서로 다른 값입니다. 설정값을 곧바로 종료 임계치로 읽으면 이 결과를 설명할 수 없습니다. 같은 최초 실행에서 PID 745의 세 구간 CPU는 0.0%, 9.0%, 0.0%였습니다. 별도의 커널 추적 실행에서는 PID 1276이 자신에게 SIGTERM을 보냈습니다. [CPU 로그와 시각](../reports/02-cpu.md) · [신호 생성 이벤트](../../results/live-capture.md)

### 1-4. [CPU] 환경변수(CPU_MAX_OCCUPY) 조정 후 프로세스 종료 여부/생존 시간이 변화한 Before & After 비교 결과가 있는가?

**답변 예시**　메모리 512 MB와 동시 실행 false를 고정했습니다. CPU 설정 100에서 29.29초에 보호 종료됐고 40에서는 40.00%에서 cooldown을 시작해 46.10초 관측 끝까지 생존했습니다. 재실행에서도 각각 35.91초 종료와 46.50초 생존이었습니다.

**왜 After에도 143이 있는가?**　실행기가 관찰을 마치면 살아 있는 프로세스에 SIGTERM을 보냅니다. Before의 run.txt에는 exited_during_window, After에는 alive_at_deadline과 LAB_CLEANUP이 남습니다. 따라서 After의 생존 기간은 관측 하한입니다. 추가 HTTP 탐침은 두 설정 모두 1초 내 성공이 0/5여서 요청 지연 개선까지 주장할 수 없습니다. [CPU 보고서](../reports/02-cpu.md)

### 1-5. [Deadlock] 프로세스가 살아있으나(PID 존재) CPU/메모리 변화 없이 로그가 멈춘 상태를 식별했는가?

**관련 명령**　[ps](linux-commands.md#cmd-ps) · [top](linux-commands.md#cmd-top)

**답변 예시**　31초의 ps에서 런처 PID 1963과 앱 PID 1973이 모두 보였습니다. 15초와 31초에 앱 RSS는 17,972 KiB, 표준출력은 2,661바이트로 같았습니다. top의 구간 CPU는 0.0%였고 세 TID가 futex에서 대기했습니다. 그때 마지막 두 업무 로그는 각각 상대 락을 기다린다는 메시지였습니다.

**판단 근거**　조용한 서버도 CPU를 거의 쓰지 않습니다. 이 실험에서는 이미 시작한 작업이 완료되지 않았고, 양쪽이 서로의 락을 기다린다는 추가 증거가 있었습니다. 후속 실행에서 Python 스택과 TID까지 연결했습니다. [교착 보고서](../reports/03-deadlock.md) · [후속 실행의 스택](../../results/live-capture.md)

### 1-6. [Deadlock] 환경변수(MULTI_THREAD_ENABLE) 조정 후 데드락 재현/회피 비교 결과가 있는가?

**답변 예시**　메모리 512 MB와 CPU 40을 유지했습니다. true에서는 두 워커의 BLOCKED 이후 작업 로그가 멈췄습니다. false에서는 18:14:11.715에 All tasks completed.가 찍힌 뒤 메모리·CPU 작업 로그가 계속 나왔습니다. 두 조건 모두 프로세스가 살아 있어 판정 기준을 작업 완료로 잡았습니다.

**반복 확인**　최초 실행과 전체 재실행에서 true는 2/2회 상호 대기, false는 2/2회 작업 완료였습니다. 단일 실행 모드는 경쟁 경로를 회피합니다. 병렬성을 유지하려면 모든 워커의 락 획득 순서를 통일해야 합니다. [전후 로그](../reports/03-deadlock.md) · [반복 결과](../../results/repeat-results.md)

### 1-7. [Format] 3건의 리포트 모두 GitHub Issue 구조(현상 → 증거 → 원인 → 조치)를 갖추고 있는가?

**답변 예시**　세 보고서의 1~4절이 같은 구조입니다. 예를 들어 교착 보고서는 ① 작업 정지와 재현 명령, ② PID·스레드 상태·BLOCKED 로그, ③ 두 워커의 순환 대기, ④ 직렬 모드의 작업 완료 검증 순서입니다. OOM의 조치는 한도 변경 후 종료까지 걸린 시간, CPU의 조치는 cooldown과 생존 여부로 각각 검증했습니다.

**확인 방법**　아래 세 파일을 열어 같은 번호의 절을 가로로 비교합니다. 새 이슈를 작성할 때도 같은 양식을 쓸 수 있습니다. [OOM](../reports/01-oom.md) · [CPU](../reports/02-cpu.md) · [Deadlock](../reports/03-deadlock.md) · [GitHub 이슈 템플릿](../../.github/ISSUE_TEMPLATE/incident.md)

### 1-8. [Evidence] 리포트에 PID, 로그 타임스탬프, 핵심 로그 메시지가 포함된 증거(스크린샷 또는 로그 발췌)가 첨부되어 있는가?

**답변 예시**　네. 세 리포트 모두 **로그 발췌와 원본 파일의 해당 줄로 바로 이동하는 링크**를 첨부했습니다. [압축을 풀어 올린 증거 폴더](../../results/evidence/)에서 ZIP을 내려받지 않고 확인할 수 있습니다. 앱 메시지에 PID가 없는 경우에는 같은 실행의 `system.log`에서 작업 PID를 찾고, `run.txt`와 시각을 대조했습니다.

**평가자에게 보여 줄 세 가지 증거**　아래는 2026년 12월 8일 최초 실행입니다. 각 행에서 왼쪽부터 링크를 열면 작업 프로세스, 앱이 출력한 메시지, 실행 결과를 순서대로 확인할 수 있습니다.

|리포트|① 시스템에서 확인한 작업 PID|② 앱 로그 시각과 핵심 메시지|③ 실행기가 기록한 결과|
|---|---|---|---|
|[OOM](../reports/01-oom.md)|[부모 159 → PID 171](../../results/evidence/oom-before/system.log#L2-L5)|[09:11:17,200 UTC에 `Memory limit exceeded (50MB >= 50MB)`, 2ms 뒤 `Self-terminating process 171`](../../results/evidence/oom-before/stdout.log#L32-L33)|[9.02초에 종료, 상태 137](../../results/evidence/oom-before/run.txt#L17-L18)|
|[CPU Spike](../reports/02-cpu.md)|[부모 737 → PID 745](../../results/evidence/cpu-before/system.log#L2-L5)|[18:12:46,467 KST에 `CPU Threshold Violated! (56.36%)`](../../results/evidence/cpu-before/stdout.log#L39-L40)|[29.29초에 종료, 상태 143](../../results/evidence/cpu-before/run.txt#L17-L18)|
|[Deadlock](../reports/03-deadlock.md)|[부모 1963 → PID 1973](../../results/evidence/deadlock-before/system.log#L2-L5)|[18:13:44,762 KST에 워커 1이 B를, 18:13:44,764에 워커 2가 A를 기다리며 각각 `BLOCKED`](../../results/evidence/deadlock-before/stdout.log#L34-L42)|[32.02초까지 생존 후 실험기가 정리, 상태 143](../../results/evidence/deadlock-before/run.txt#L17-L19)|

**꼬리 질문. 한 줄에 PID와 메시지가 모두 없으면 어떻게 같은 실행임을 확인하나요?**

CPU 사례를 열어 보면 [앱 로그 40행](../../results/evidence/cpu-before/stdout.log#L40)에는 `CpuWorker`와 위반 시각만 보입니다. 같은 폴더의 [run.txt 17행](../../results/evidence/cpu-before/run.txt#L17)에서 런처가 737임을 확인합니다. [monitor.csv 102행](../../results/evidence/cpu-before/monitor.csv?plain=1#L102)에서 18:12:46의 PID가 745, PPID가 737이므로 이 런처의 자식임을 확인할 수 있습니다. 56.36%는 앱의 판정값입니다. 같은 초의 CSV는 별도 구간을 측정하므로 수치가 같을 필요는 없습니다.

- **시각을 맞출 때** OOM 원본의 09:11:17 UTC는 한국 시각 18:11:17입니다. [실행 기록의 +00:00](../../results/evidence/oom-before/run.txt#L18)을 보고 9시간을 더했습니다.
- **종료 원인을 설명할 때** CPU와 교착은 모두 143입니다. 교착에서는 [31초에도 살아 있던 스레드](../../results/evidence/deadlock-before/system.log#L305-L313)와 `LAB_CLEANUP` 기록이 있어 기한 후 정리였음을 구분할 수 있습니다. 별도 실행의 [스택과 TID](../../results/live-capture.md)는 보강 자료로만 사용했습니다.

[전체 원본 폴더](../../results/evidence/) · [반복 실험 비교와 파일별 줄 번호](../../results/repeat-results.md) · [일괄 다운로드용 ZIP](../../results/evidence.zip)

## 항목 2 · 진단 도구와 판단 순서

> **발표 요령**　먼저 답변 예시를 말하고, 연결된 파일의 강조된 줄을 열어 입력값 하나가 어떻게 결과가 되는지 보여 주세요. 행 번호 링크는 실험 당시 코드에 고정했습니다. ‘실행’이라고 안내한 명령은 저장소 루트에서 사용합니다. 소스 발췌는 앞에서 만든 변수와 함수가 필요하므로 해당 줄만 터미널에 붙여 넣지 마세요.

### 2-1. monitor.sh에서 메모리 증가 패턴을 추적하기 위해 사용한 명령어와 데이터 추출 방법을 구체적으로 답변할 수 있는가?

**평가 때 이렇게 답하면 됩니다.**

> “`monitor.sh`에서는 Bash의 `while read -r` 명령으로 리눅스의 `/proc/앱PID/status` 파일을 한 줄씩 읽었습니다. 첫 칸이 `VmRSS:`인 줄에서 두 번째 칸의 숫자만 가져왔습니다. 이 숫자가 해당 프로세스가 실제 RAM에 올려 둔 메모리 크기입니다. `printf`로 경과 시간, PID, 메모리 값을 CSV에 기록하고 `sleep 0.5`로 잠깐 쉰 뒤 다시 측정했습니다. 저장된 CSV에서 `awk`로 같은 PID의 시간과 메모리 열을 뽑아 비교했습니다. PID 331은 4.51초에 43,484 KiB, 7.30초에 69,136 KiB, 10.60초에 94,720 KiB였습니다. 약 3초마다 25 MiB씩 계단식으로 늘어나는 패턴을 확인했습니다.”

#### ① 실제로 어떤 명령을 실행했나요?

[run-case.sh 49~68행](../../scripts/run-case.sh#L49-L68)에서 앱을 백그라운드로 실행한 직후 `leader=$!`로 런처 PID를 받아 아래 명령을 실행합니다.

```bash
bash "$script_dir/monitor.sh" "$leader" "${MONITOR_INTERVAL:-0.5}" > "$result/monitor.csv" 2>"$result/monitor.stderr" &
```

**명령 해설**　[bash](linux-commands.md#cmd-bash) · [setsid](linux-commands.md#cmd-setsid) · [변수와 인자](linux-commands.md#cmd-variables) · [리다이렉션과 파이프](linux-commands.md#cmd-redirect)

원본 OOM After 실험에서 런처는 323, 실제 앱은 자식 331이었습니다. 경로와 기본값을 대입하면 아래처럼 읽습니다. **설명용 예시입니다.** PID는 실행마다 바뀌고 `run-case.sh`가 자동으로 수집하므로 이 줄을 다시 실행할 필요는 없습니다.

```bash
bash scripts/monitor.sh 323 0.5 > monitor.csv 2> monitor.stderr &
```

**명령 해설**　[bash](linux-commands.md#cmd-bash) · [setsid](linux-commands.md#cmd-setsid) · [리다이렉션과 파이프](linux-commands.md#cmd-redirect) · [sleep](linux-commands.md#cmd-sleep)

- `323`부터 [자식 목록을 따라가며](../../scripts/monitor.sh#L27-L35) 331도 찾습니다. 두 프로세스가 각각 한 행씩 찍히므로 분석할 때 앱 PID만 남깁니다.
- `0.5`는 측정 후 쉬는 시간입니다. [반복문 끝의 sleep](../../scripts/monitor.sh#L103)이 끝나면 다시 측정합니다. 파일을 읽고 쓰는 시간도 들어가므로 실제 간격은 CSV의 경과 시간으로 확인합니다.
- `>`는 측정값을 파일로 보내고 `2>`는 오류를 별도 파일에 저장합니다. `&`는 앱과 측정을 동시에 진행할 수 있도록 관제 스크립트를 백그라운드에서 실행합니다.

#### ② 파일에서 메모리 숫자만 어떻게 골랐나요?

[monitor.sh 63~70행 원본](../../scripts/monitor.sh#L63-L70)

```bash
rss=
while read -r name amount _; do
    if [[ $name == VmRSS: ]]; then
        rss=$amount
        break
    fi
done < "/proc/$pid/status" 2>/dev/null || continue
[[ -n $rss ]] || continue
```

**명령 해설**　[while read](linux-commands.md#cmd-read) · [/proc](linux-commands.md#cmd-proc) · [셸 조건문](linux-commands.md#cmd-test) · [리다이렉션과 파이프](linux-commands.md#cmd-redirect)

예를 들어 `pid=331`이고 파일에 아래처럼 적혀 있다고 가정합니다.

```text
VmRSS:    43484 kB
  ↓         ↓    ↓
 name    amount  _
```

1. 맨 아래 `< "/proc/$pid/status"`가 `/proc/331/status`를 반복문의 입력으로 연결합니다. 프로세스가 실행 중일 때 읽을 수 있는 리눅스 상태 파일입니다.
2. `while read -r name amount _`는 한 줄을 공백으로 나눠 세 변수에 넣습니다. `-r`은 역슬래시를 그대로 읽는 옵션입니다. `_`에 들어간 단위는 이후 계산에서 쓰지 않습니다.
3. `[[ $name == VmRSS: ]]`는 첫 칸이 정확히 `VmRSS:`인지 검사합니다. 다른 줄은 건너뛰고 일치하면 `rss=$amount`로 숫자 43484를 저장합니다. `break`는 이번 파일 읽기만 끝냅니다. 다음 측정 때 파일을 다시 엽니다.
4. [경과 시간 계산](../../scripts/monitor.sh#L37-L44)과 [printf 출력](../../scripts/monitor.sh#L91-L93)을 거쳐 아래와 같은 CSV 한 행이 됩니다. 리눅스의 이 항목은 `kB`로 표시되며 1,024바이트를 한 단위로 사용해 CSV 열 이름을 `rss_kib`로 정했습니다.

```csv
timestamp,elapsed_s,guest_cpu_pct,pid,ppid,state,threads,rss_kib,mem_pct,process_cpu_pct,cpu_ticks
2026-12-08T18:11:54+09:00,4.51,14.1,331,323,S,1,43484,2.16,6.8,154
```

#### ③ 평가자 앞에서 증가 패턴을 어떻게 보여 주나요?

**리눅스 저장소 루트에서 실행합니다.** 아래 명령은 [저장된 원본 실험](../../results/evidence.zip)을 분석하므로 앱이 종료된 뒤에도 그대로 재현할 수 있습니다. 200 MB 실험을 고른 이유는 50 MB 실험보다 여러 차례 증가하는 구간이 길게 남아 있기 때문입니다.

```bash
python3 -m zipfile -e results/evidence.zip .
awk -F, 'NR==1 || $4==331 {print $2, $4, $8}' evidence/oom-after/monitor.csv
```

**명령 해설**　[awk](linux-commands.md#cmd-awk) · [Python과 데모 옵션](linux-commands.md#cmd-python)

|명령 조각|무엇을 하는가|
|---|---|
|`-F,`|쉼표를 기준으로 CSV 한 줄을 열로 나눕니다.|
|`NR==1 \|\| $4==331`|첫 줄인 열 제목 또는 4열 PID가 331인 행만 남깁니다.|
|`print $2, $4, $8`|2열 경과 초, 4열 PID, 8열 RSS를 파일에 기록된 순서대로 보여 줍니다.|

**출력 중 연속된 표본 발췌**

```text
elapsed_s pid rss_kib
4.51 331 43484
5.10 331 43484
5.65 331 43484
6.20 331 43484
6.74 331 43484
7.30 331 69136
7.87 331 69136
8.41 331 69136
8.96 331 69136
9.51 331 69136
10.05 331 69136
10.60 331 94720
```

4.51초부터 6.74초까지 같은 값이 유지되다가 7.30초에 뛰고, 다시 유지되다가 10.60초에 뜁니다. 이처럼 **같은 PID에서 유지와 상승이 반복**되는지 보는 게 핵심입니다.

```text
첫 증가량   (69,136 − 43,484) ÷ 1,024 = 25.05 MiB
다음 증가량 (94,720 − 69,136) ÷ 1,024 = 24.98 MiB
```

**꼬리질문 · 프로그램이 원래 출력해 준 수치인가요?**　앱이 출력하는 값도 따로 있습니다. 같은 실험의 앱 로그에서 확인할 수 있습니다.

```bash
grep -nE 'Current Heap|Memory limit exceeded|Self-terminating' evidence/oom-after/stdout.log
```

**명령 해설**　[grep](linux-commands.md#cmd-grep)

앱은 `Current Heap`을 25 → 50 → 75 → … → 200 MB로 기록했습니다. 제가 작성한 `monitor.sh`가 리눅스에서 따로 읽은 값은 프로세스 전체의 RSS입니다. 두 값의 증가 추세를 대조했습니다. RSS에는 힙 외에 공유 라이브러리 등도 포함되므로 절대값이 달라도 됩니다. RSS 증가만으로 어떤 객체가 해제되지 않았는지까지 확정할 수는 없습니다. [OOM 보고서](../reports/01-oom.md) · [증가 그래프](../../results/repeat-results.md)

### 2-2. 프로세스의 CPU 사용률을 확인하기 위해 선택한 도구와 적용한 옵션의 의미를 구분하여 서술할 수 있는가?

**답변 예시**　“CPU가 **언제** 높았는지는 `monitor.sh`로 기록하고, **어느 스레드**가 CPU를 썼는지는 `top -H`로 살펴봤습니다. `ps -L`로는 그 스레드가 **지금 실행 중인지, 어디서 기다리는지** 확인했습니다. 세 값은 측정 구간과 대상이 달라서 각각 해석했습니다.”

**왜 하나로 끝내지 않았나요?**　직접 계산한 값은 `/proc`의 누적 CPU 시간을 두 번 읽어서 구한 구간 사용률입니다. `top`과 `ps`는 Linux가 제공하는 정보를 도구가 계산해 보여 줍니다. 세 숫자를 평균 내거나 다수결로 판정하지 않습니다.

|방법과 실제 코드|선택한 이유와 장점|한계와 주의점|
|---|---|---|
|[monitor.sh와 /proc/PID/stat](../../scripts/monitor.sh#L75-L93)|앱 시작 직후부터 같은 PID의 CPU와 RSS를 한 행에 기록합니다. CSV로 남아 짧은 부하가 언제 생겼는지 되짚고 경보에도 쓸 수 있습니다.|첫 행은 비교 대상이 없어 NA입니다. 기본 0.5초 대기보다 짧은 피크는 평균에 묻힐 수 있습니다. 현재 계산은 프로세스 전체라서 어떤 스레드가 원인인지는 분리되지 않습니다.|
|[top -H](../../scripts/run-case.sh#L90)|스레드별로 최근 구간에 CPU를 많이 쓴 대상을 찾기 쉽습니다. 별도 계산 없이 화면에서 확인할 수 있습니다.|우리 스크립트는 약 3초부터 4초마다 두 화면만 수집합니다. 그 사이의 부하를 놓칠 수 있습니다. 첫 화면과 다음 화면의 기준이 달라 두 번째를 읽습니다.|
|[ps -L](../../scripts/run-case.sh#L83)|PID, TID, 실행 상태, 대기 위치, 누적 CPU 시간을 원하는 열로 뽑아 파일에 남기기 좋습니다.|%CPU는 시작 이후 평균 성격이라 방금 멈춘 스레드도 높게 보일 수 있습니다. 한 번 찍은 표로는 변화가 보이지 않습니다.|

**같은 PID 745인데 왜 100.0%, 60.4%, 0.0%가 모두 맞나요?**

|실제 출력|어느 시간에 대한 값인가요?|
|---|---|
|[monitor.csv 6·8행 — 100.0%](../../results/evidence/cpu-before/monitor.csv?plain=1#L6-L8)|1.19초부터 1.78초까지 0.59초 동안 68 → 127틱으로 59틱을 썼습니다. 초당 100틱이면 `(59 ÷ 100) ÷ 0.59 × 100 = 100%`입니다. 이 구간에 한 코어를 채웠습니다.|
|[ps 8행 — 60.4%](../../results/evidence/cpu-before/system.log#L2-L8)|약 3초에 찍힌 표입니다. 시작 직후 바빴던 시간이 평균에 남아 있지만 상태는 이미 수면(S), 대기 위치는 do_select입니다.|
|[top 두 번째 화면 — 0.0%](../../results/evidence/cpu-before/system.log#L31-L39)|그 뒤 약 0.25초간 해당 스레드에 집계된 사용률입니다. 앞서 1.78초에 끝난 피크는 이 구간에 포함되지 않습니다.|

**top만 계속 켜도 되나요?**　가능합니다. `top -b`로 주기적으로 저장할 수 있습니다. 이번에는 PID 시작 틱으로 재사용을 구별하고 실제 경과 시간·RSS·CPU를 같은 CSV에 남겨 경보와 자동 검증에 쓰기 위해 직접 수집했습니다. [추가 실행의 top 96.2%](../../results/evidence/cpu-hires/system.log#L25-L33)는 높은 부하와 측정 구간이 겹친 사례입니다.

**숫자를 직접 계산해 보면**　[현재 monitor.sh 75~85행 중 CPU 계산만 발췌](../../scripts/monitor.sh#L75-L85)

```bash
ticks=$((stat_fields[11] + stat_fields[12]))
key=$pid:${stat_fields[19]}
cpu=NA
if [[ -v previous_ticks[$key] ]] && ((now > previous_at[$key])); then
    tenths=$((100000 * (ticks - previous_ticks[$key]) / (hz * (now - previous_at[$key]))))
    cpu=$(printf '%d.%d' "$((tenths / 10))" "$((tenths % 10))")
fi
```

**명령 해설**　[CPU 계산](linux-commands.md#cmd-cpu) · [셸 조건문](linux-commands.md#cmd-test) · [printf](linux-commands.md#cmd-printf)

- `stat_fields`는 [monitor.sh 57~62행](../../scripts/monitor.sh#L57-L62)에서 PID와 괄호로 묶인 이름을 떼고 만든 배열입니다. 0번이 원본 3번 필드이므로 11·12번은 사용자 모드와 커널 모드에서 사용한 CPU 시간입니다. 두 값을 더한 `ticks`는 시작 이후 누적값입니다.
- `key`는 PID와 시작 시각을 합칩니다. 같은 번호가 다른 프로세스에 다시 배정돼도 이전 실행의 값을 빼지 않도록 합니다. `-v`는 이전 표본 존재 여부, `&&` 뒤는 시간이 실제로 흘렀는지를 확인합니다.
- 예를 들어 초당 100틱인 환경에서 0.5초 동안 10틱을 썼다면 CPU 시간은 0.1초, 사용률은 `0.1 ÷ 0.5 × 100 = 20.0%`입니다. [시간 변환 코드](https://github.com/hollith7-web/agent-leak-app-mission/blob/c3f167c3a473c2123e61285a8dc477cb4e5425b3/scripts/monitor.sh#L10-L22)에서 경과 시간을 1/100초로 바꿉니다. 그래서 식의 100000은 시간 단위 보정 100 × 백분율 100 × 소수 한 자리 보존 10입니다. 정수 나눗셈이라 나머지는 버립니다.

**스레드 상태와 구간 사용률을 함께 볼 때**　[실제 ps와 top 수집 코드](../../scripts/run-case.sh#L82-L90)

```bash
ps -L -p "$pids" -o pid,tid,psr,cls,ni,stat,wchan:28,pcpu,time,rss,vsz,comm || true
top -b -H -w 120 -d 0.25 -n 2 -p "$pids" || true
```

**명령 해설**　[ps](linux-commands.md#cmd-ps) · [top](linux-commands.md#cmd-top) · [리다이렉션과 파이프](linux-commands.md#cmd-redirect)

`$pids`에는 런처와 자식 번호가 쉼표로 들어갑니다. `-w 120`은 출력 폭을 정합니다. 맨 끝 `|| true`는 관찰 중 대상이 종료돼도 다음 수집 단계로 넘어가게 합니다. 출력이 비어 있으면 측정 실패 가능성이 있으므로 CPU 0%로 기록하지 않습니다.

|도구|옵션 또는 계산|읽는 방법|
|---|---|---|
|monitor.sh|/proc/PID/stat의 utime+stime 차이 ÷ CLK_TCK ÷ 경과 초 × 100|1코어를 계속 쓰면 약 100%. PID와 시작 틱으로 같은 실행을 식별한다. 이전 값이 없는 첫 행은 NA다.|
|top -b -H -d 0.25 -n 2 -p PID|-b는 파일 저장용 배치 출력, -H는 스레드, -d는 갱신 간격(초), -n은 프레임 수, -p는 대상 제한|두 번째 프레임에서 직전 구간의 스레드 CPU를 확인한다.|
|ps -L -p PID -o pid,tid,stat,wchan,pcpu,time|-L은 스레드 표시, -o는 출력 열 선택|pcpu는 수명 동안의 평균 성격이 있고 time은 누적 CPU 시간이다. 한 시점의 정지 상태와 대기 위치도 함께 본다.|

**실험에 적용하면**　[26.23초의 9.0%](../../results/evidence/cpu-before/monitor.csv?plain=1#L94)는 같은 PID의 더 늦은 구간입니다. [CpuWorker의 56.36%](../../results/evidence/cpu-before/stdout.log#L40)는 앱 자체의 임계치 판정값입니다. `CPU_MAX_OCCUPY=100`은 입력 설정이고, CSV 3열은 게스트 전체, 10열은 해당 프로세스의 측정값입니다. 위반은 앱 로그로, 시스템 자원 소비는 커널 카운터로 설명해야 합니다. [측정 스크립트](../../scripts/monitor.sh) · [ps·top 수집 명령](../../scripts/run-case.sh) · [CPU 실측](../reports/02-cpu.md)

#### CPU를 번갈아 쓰면 점유율이 높은 프로세스는 스파이크처럼 보이나요?

**계속 계산하면 높은 수준이 유지될 수 있고, 짧게 몰아서 계산한 뒤 쉬면 피크가 생깁니다.** 스케줄러가 실행 대상을 바꾸는 시간 단위와 우리가 그래프에 한 점을 찍는 시간 단위가 다르기 때문입니다.

한 코어에서 0.5초씩 측정한다고 가정합니다. 아래는 이해를 돕기 위한 예시입니다.

```text
측정 구간                 1      2      3      4      5
혼자 계속 계산          100%   100%   100%   100%   100%
두 작업이 반씩 사용       50%    50%    50%    50%    50%   ← 한 작업의 값
한 구간만 집중 계산        0%     0%   100%     0%     0%
```

두 작업이 5ms씩 번갈아 50번 실행되면 한 작업의 실행 시간은 250ms입니다. 500ms 동안 여러 번 실행과 대기를 반복해도 한 점에는 `250 ÷ 500 × 100 = 50%`가 찍힙니다. 반대로 한 작업이 0.1초 동안 한 코어를 독점하고 0.4초 쉬면 그 구간 평균은 20%입니다. 짧은 피크는 측정 간격이 길수록 낮아 보일 수 있습니다.

우리 앱의 [실제 스케줄링 정책](../../results/evidence/cpu-before/system.log#L9-L12)은 일반 정책인 `SCHED_OTHER`였습니다. 모든 프로세스가 고정된 순서로 똑같은 시간을 받는 라운드 로빈(`SCHED_RR`)을 가정하지 않습니다. 코어가 여러 개라면 서로 다른 코어에서 동시에 실행될 수도 있습니다. [시작 직후 측정값](../../results/evidence/cpu-before/monitor.csv?plain=1#L4-L10)은 93.5 → 100.0 → 31.0%였고 [앱의 Current Load](../../results/evidence/cpu-before/stdout.log#L31-L40)는 이후 5.00%부터 56.36%까지 단계적으로 올랐습니다. 초기 피크가 나중의 보호 종료를 일으켰다고 단정할 수 없습니다.

### 2-3. 프로세스가 “살아있지만 멈춰있는 상태”를 진단하기 위해 어떤 도구를 어떤 순서로 사용했는지, 본인의 판단 흐름을 논리적으로 제시할 수 있는가?

**관련 명령**　[ps](linux-commands.md#cmd-ps) · [top](linux-commands.md#cmd-top) · [tail](linux-commands.md#cmd-tail)

1. **생존 확인.** ps -ef에서 앱 자식 PID를 식별합니다. ps의 상태 열도 확인해 이미 종료된 좀비를 제외합니다.
2. **업무 진척 확인.** 같은 PID가 살아 있는 두 시점에서 stdout의 바이트 수·마지막 작업 메시지·완료 건수를 비교합니다. 접속을 기다리는 유휴 프로세스와 이미 시작한 작업의 정지를 구분합니다.
3. **스레드 상태 확인.** ps -L과 top -H에서 TID별 CPU, 누적 시간, WCHAN을 봅니다. CPU를 쓰면서 도는 경우와 futex에서 잠든 경우의 다음 조사가 달라집니다.
4. **대기 원인 연결.** 각 워커의 `LOCK ACQUIRED`에서 이미 가진 락을, `WAITING for`에서 새로 요청한 락을 찾습니다. `BLOCKED`는 그 요청에서 진행이 막혔다는 상태입니다. [아래 실측 코드와 해설](#wait-details)에서 로그, Python 함수, 커널 대기 위치를 연결합니다.
5. **대조 실험.** 같은 입력에서 동시 실행만 끄고 All tasks completed.가 나오는지 확인합니다. 이 단계까지 연결하면 단순 로그 버퍼링이라는 설명보다 교착이라는 설명이 관측 사실에 잘 맞습니다. [실험 보고서](../reports/03-deadlock.md) · [스택 원본](../../results/live-capture.md)

**실습 4단계 터미널 B에서 실행**　[수집기가 남기는 프로세스와 스레드 목록](../../scripts/run-case.sh#L72-L90)

```bash
for sample in 1 2; do
    date '+%T'
    ps -L -p "$pid" -o pid,tid,stat,wchan:28,time,rss
    wc -c < "$DIR/stdout.log"
    tail -n 3 "$DIR/stdout.log"
    if [ "$sample" = 1 ]; then sleep 5; fi
done
```

**명령 해설**　[for와 date](linux-commands.md#cmd-loop) · [ps](linux-commands.md#cmd-ps) · [wc](linux-commands.md#cmd-wc) · [tail](linux-commands.md#cmd-tail) · [sleep](linux-commands.md#cmd-sleep)

`for`는 같은 검사를 두 번 합니다. `wc -c`는 파일의 바이트 수를 세고 `tail`은 마지막 세 줄을 읽습니다. 두 출력에서 **같은 TID의 TIME → 로그 크기 → 마지막 작업 내용** 순서로 손가락을 짚어 비교합니다.

- PID가 사라지거나 `STAT`가 Z라면 종료 기록부터 확인합니다. TIME만 계속 늘면 반복 연산 가능성을 열어 두고 `top -H`에서 바쁜 스레드를 찾습니다.
- TIME과 로그가 그대로이고 `futex_wait_queue`가 보이면 동기화 대기 후보입니다. 정상 대기도 같은 위치에 나타납니다. 이미 시작한 작업이 무엇을 기다리는지 다음 스택에서 확인합니다.

<a id="wait-details"></a>

#### 4단계 상세 해설 · 누가 무엇을 기다리는지 어떻게 확인했나요?

**① 보유한 락과 추가로 필요한 락을 짝짓습니다.** 락은 한 번에 한 워커만 공유 자원을 사용하도록 제어하는 장치입니다. [최초 실행 로그 34~42행](../../results/evidence/deadlock-before/stdout.log#L34-L42)에서 필요한 줄만 골라 봅니다.

```bash
grep -E 'LOCK ACQUIRED|Need resource|WAITING for' results/evidence/deadlock-before/stdout.log
```

[grep 옵션](linux-commands.md#cmd-grep) · `-E`는 확장 정규식을 사용합니다. 여기서 `|`는 세 표현 중 하나라도 들어간 줄을 고릅니다.

```text
워커 1 → 작업을 끝내려면 B 필요 → B는 워커 2가 보유 → 워커 2를 기다림
워커 2 → 로그를 쓰려면 A 필요   → A는 워커 1이 보유 → 워커 1을 기다림
```

A는 `Shared_Memory_A`, B는 `Socket_Pool_B`입니다. 두 워커 모두 먼저 얻은 락을 풀기 전에 상대의 락을 요청했습니다. 그래서 워커 1 → 워커 2 → 워커 1로 돌아옵니다.

**② 앱이 살아 있을 때 스택을 채집합니다.** 스택은 그 순간 어떤 함수가 다른 함수를 호출해 어디까지 들어와 있는지 보여 주는 목록입니다. 아래는 [capture-stacks.sh 9~16행](../../scripts/capture-stacks.sh#L9-L16)의 핵심을 풀어 쓴 명령입니다. 별도 재현에서는 PID 153을 사용했습니다. 직접 실행할 때는 현재 앱 PID를 넣고, py-spy가 설치되어 있고 관찰 권한이 있는 Linux에서 실행합니다.

```bash
pid=153
ps -L -p "$pid" -o pid,tid,stat,wchan:28,comm
py-spy dump --pid "$pid"
for task in /proc/"$pid"/task/*; do
    printf 'TID %s\n' "${task##*/}"
    cat "$task/stack"
done
```

[ps](linux-commands.md#cmd-ps) · [for 반복](linux-commands.md#cmd-loop) · [/proc 경로](linux-commands.md#cmd-proc) · [printf](linux-commands.md#cmd-printf)

- `py-spy dump --pid "$pid"`는 지정한 Python 프로세스의 스레드별 호출 스택을 한 번 출력합니다. 프로세스가 종료된 뒤에는 같은 상태를 되살릴 수 없습니다.
- `/proc/153/task/*`에는 각 스레드의 디렉터리가 있습니다. 예를 들어 `task=/proc/153/task/325`라면 `${task##*/}`가 마지막 슬래시까지 떼어 내고 325만 남깁니다. `cat "$task/stack"`은 해당 스레드가 커널의 어느 함수에 머무는지 읽습니다.

**③ Python 스택을 읽습니다.**　[실측 원본 29~41행](../../results/live-capture.md#L29-L41)

```text
Thread 0x7F5F163A8080 (active): "MainThread"
    _wait_for_tstate_lock (threading.py:1116)
    join (threading.py:1096)
    trigger_deadlock (os_pbl.py:725)
    run_scenario (os_pbl.py:762)
    <module> (os_pbl.py:845)
Thread 0x7F5F152736C0 (active): "Worker-Thread-1"
    thread_1_logic (os_pbl.py:693)
    run (threading.py:953)
    _bootstrap_inner (threading.py:1016)
    _bootstrap (threading.py:973)
Thread 0x7F5F14A726C0 (active): "Worker-Thread-2"
    thread_2_logic (os_pbl.py:712)
```

메인 스레드의 호출 순서를 따라가려면 아래에서 위로 읽습니다. `trigger_deadlock`에서 `join()`을 호출했고, 그 안의 `_wait_for_tstate_lock`에서 기다리는 중입니다. `join()`은 대상 스레드가 종료될 때까지 기다리는 함수입니다. 워커가 일을 끝내지 못하니 메인도 다음 단계로 갈 수 없습니다. **순환을 만든 것은 두 워커이고 메인은 그 결과로 기다립니다.**

**④ 커널 스택과 TID를 연결합니다.** [로그를 쓴 스레드 기록](../../results/live-capture.md#L10-L19)에서 `agent-leak-app--325`와 `Worker-Thread-1`이 같은 줄에 있습니다. 이 대응을 사용합니다. Python 스택의 `0x...` 번호를 십진수로 바꿔 Linux TID로 간주하지 않습니다.

|Linux TID|Python 스택과 앱 로그에서 확인한 역할|커널 스택 원본|
|---|---|---|
|153|메인이 725행에서 join 호출 후 대기|[153의 futex 대기](../../results/live-capture.md#L46-L53)|
|325|워커 1이 693행에 있음. 로그상 A 보유, B 요청|[325의 futex 대기](../../results/live-capture.md#L55-L62)|
|326|워커 2가 712행에 있음. 로그상 B 보유, A 요청|[326의 futex 대기](../../results/live-capture.md#L64-L71)|

`futex_wait_queue`는 리눅스가 동기화 신호를 기다리며 스레드를 재운 위치입니다. 세 스레드의 커널 함수명이 같아도 기다리는 이유는 다를 수 있습니다. 커널 스택은 **대기 위치**, Python 스택은 **호출한 함수**, 앱 로그는 **락의 소유·요청 관계**를 설명합니다. 위 표는 모두 추가 실행 PID 153의 자료입니다. 최초 실행 PID 1973의 TID와 섞지 않습니다.

## 항목 3 · 장애가 발생하는 원리

### 3-1. 메모리 누수가 발생했을 때 애플리케이션의 메모리 보호 정책이 해당 프로세스를 강제 종료하는 이유를 설명할 수 있는가?

**답변 예시**　작업이 끝나도 참조가 남아 있으면 다음 작업의 할당이 이전 할당 위에 쌓입니다. 노드의 여유 메모리가 줄면 페이지 회수나 스왑으로 다른 프로세스도 느려질 수 있습니다. 앱은 한도를 넘긴 자기 프로세스를 종료해 그 주소 공간을 OS가 회수하도록 하고 영향 범위를 제한합니다. 진행 중이던 작업은 실패할 수 있으므로 재시도와 중복 처리도 고려해야 합니다.

**종료 근거를 직접 찾기**　[실측 시각과 종료 상태](../reports/01-oom.md#L21) · [verify-evidence.py 54~56행](https://github.com/hollith7-web/agent-leak-app-mission/blob/c3f167c3a473c2123e61285a8dc477cb4e5425b3/scripts/verify-evidence.py#L54-L56)

```bash
# 2-1에서 압축을 푼 뒤 저장소 루트에서 실행
grep -nE 'Current Heap|Memory limit exceeded|Self-terminating' evidence/oom-before/stdout.log
tail -n 4 evidence/oom-before/run.txt
```

**명령 해설**　[grep](linux-commands.md#cmd-grep) · [tail](linux-commands.md#cmd-tail)

`-n`은 원본 줄 번호를 붙이고 `-E`의 `|`는 세 표현 중 하나라도 일치하면 보여 줍니다. 위에서 아래로 힙 증가 → `50MB >= 50MB` → 종료 대상 171을 읽습니다. `>=`라서 한도와 같아져도 조건이 참입니다. 마지막 줄의 종료 상태 137은 셸에서 `128 + 9`로 해석할 수 있습니다.

**왜 한도를 더 올리면 해결되지 않나요?**　한도가 4배가 됐는데도 26.46초에 다시 종료됐습니다. 한도를 올려 얻은 17.44초는 원인을 조사할 여유입니다. 누수 수정 여부는 같은 작업을 여러 번 끝낸 뒤에도 남아 있는 메모리가 계속 늘어나는지로 확인하겠습니다.

**이번 실험에서 구별한 점**　50 MB와 200 MB 모두 힙이 한계와 같아진 시점에 앱의 MemoryGuard 메시지가 남았습니다. Bash wait 137은 SIGKILL과 일치하지만 발신자까지 알려 주지는 않습니다. 앱의 자체 종료 로그, 게스트 oom_kill 0, 관련 커널 OOM 메시지가 없었다는 관측을 함께 사용했습니다. [OOM 원인 분석](../reports/01-oom.md)

### 3-2. CPU 과점유 시 단일 프로세스를 종료하는 것이 시스템 보호에 왜 필요한지 근거를 제시할 수 있는가?

**답변 예시**　“CPU를 계속 쓰는 작업 때문에 다른 요청이 제때 실행되지 못하면 응답이 늦어지고, 재시도까지 쌓여 장애가 퍼질 수 있습니다. 이때 문제 프로세스 하나를 종료하면 그 프로세스가 쓰던 CPU 시간을 다른 작업에 돌려줄 수 있습니다. 다만 처리 중인 작업이 끊길 수 있어서, 먼저 부하를 줄이거나 CPU 사용량을 제한하겠습니다. 그래도 다른 서비스에 피해가 계속되면 새 요청을 정상 인스턴스로 돌리고 문제 프로세스를 종료하겠습니다.”

#### ① 이 로그는 누가 남겼나요? Linux에서 실제 적용 여부는 어떻게 확인했나요?

```text
[SafetyGuard] Process priority lowered (nice=10).
```

**이 문장은 앱이 출력했습니다.** [앱 출력 17행](../../results/evidence/cpu-after/stdout.log#L17)에서 `SafetyGuard`가 자신의 우선순위를 낮췄다고 알립니다. 아래 [run-case.sh 49행](../../scripts/run-case.sh#L49)이 앱의 표준 출력과 표준 오류를 한 파일에 저장합니다. 이 문장을 Linux 커널이 자동으로 작성한 기록으로 해석하면 안 됩니다.

```bash
setsid "$binary" > "$result/stdout.log" 2>&1 &
```

[출력 저장 기호 해설](linux-commands.md#cmd-redirect) · [실험기가 실행한 ps 명령](../../scripts/run-case.sh#L82-L83)

**실제 값은 운영체제에 따로 물어봅니다.** 앱 실행 중 아래 명령에 현재 작업 PID를 넣습니다. 1195는 이전 실험의 예시입니다.

```bash
ps -L -p 1195 -o pid,tid,cls,ni,stat,pcpu,comm
```

[ps 옵션](linux-commands.md#cmd-ps) · [40 설정의 실제 ps 원본](../../results/evidence/cpu-after/system.log#L3-L12)에서 필요한 열만 추리면 다음과 같습니다.

```text
 PID   TID  CLS  NI  STAT  %CPU  COMMAND
1195  1195   TS  10   SN   65.8  agent-leak-app-
```

- `NI`가 nice 값입니다. 작업 스레드는 10이고 [부모 런처 1188은 0](../../results/evidence/cpu-after/system.log#L6-L8)입니다. 같은 실행 파일 이름이 보여도 작업 PID를 확인해야 합니다. `system.log`는 실행기가 이런 명령의 출력을 모은 파일입니다.
- 일반 스케줄링에서 nice는 −20부터 19까지이며 값이 클수록 같은 그룹의 경쟁 작업에 비해 우선순위가 낮아집니다. 경쟁자가 없으면 한 코어를 계속 쓸 수도 있습니다. **nice=10은 CPU 10% 제한을 뜻하지 않습니다.** 위의 65.8%는 시작 이후 평균 성격의 값입니다. [Linux 스케줄링 설명](https://man7.org/linux/man-pages/man7/sched.7.html)
- [100 설정에서도 NI는 10](../../results/evidence/cpu-before/system.log#L6-L8)이었습니다. 따라서 두 실험의 종료 여부가 달라진 원인을 nice 변경으로 설명할 수 없습니다.

#### ② 종료하기 전에 어떤 방법을 선택할 수 있나요?

|관찰한 상황|선택할 방법|기대 효과와 한계|
|---|---|---|
|백그라운드 작업과 사용자 요청이 같은 CPU를 놓고 경쟁함|nice로 시작 우선순위를 정하거나 renice로 실행 중 조정|중요한 작업에 CPU를 더 배분할 수 있습니다. 사용량 상한은 보장하지 않습니다.|
|앱이 스스로 계산량을 조절할 수 있음|Cooldown으로 일시적으로 부하 감소|작업을 유지하면서 부하를 줄입니다. 무한 루프 등으로 제어 코드가 실행되지 않으면 효과가 없습니다.|
|한 서비스 안의 여러 프로세스가 과도하게 CPU를 씀|cgroup으로 서비스 전체의 CPU 시간 제한|앱이 응답하지 않아도 커널이 제한합니다. 너무 낮게 잡으면 처리 지연과 대기열이 늘어납니다.|
|특정 프로세스를 일시적으로 제한해야 함|cpulimit으로 실행과 정지를 반복|간단한 임시 조치입니다. 락을 보유한 채 정지하면 다른 작업의 대기가 길어질 수 있습니다.|
|요청 폭주나 과도한 재시도가 원인임|요청 수·동시 실행 수 제한, 재시도 간격 확대|새로 생기는 일을 줄입니다. 일부 요청은 거절하거나 뒤로 미뤄야 합니다.|
|정상적인 요청량이 서버 처리 용량을 넘어섬|여유 있는 복제본에 분산하거나 서버 추가|처리 용량이 늘어납니다. 모든 복제본이 같은 결함을 실행한다면 증설만으로 해결하기 어렵습니다.|

**이번 미션에서 관측한 Cooldown**　[앱 로그 74~80행](../../results/evidence/cpu-after/stdout.log#L74-L80)에서 메모리 메시지를 제외한 발췌입니다.

```text
[CpuWorker] Peak reached (40.00%). Starting cooldown...
[CpuWorker] Current Load: 40.00%
[CpuWorker] Current Load: 39.15%
[CpuWorker] Current Load: 37.43%
```

`CPU_MAX_OCCUPY=40`에서는 앱의 자체 부하 지표가 내려갔고 [46.10초까지 생존](../../results/evidence/cpu-after/run.txt#L18-L19)했습니다. 반면 [100 설정에서는 56.36%에 위반 메시지](../../results/evidence/cpu-before/stdout.log#L39-L40)가 찍혔습니다. 이 실험에서 확인한 완화 동작은 앱의 Cooldown입니다. 커널의 CPU 상한을 설정한 실험은 아닙니다.

**운영 예시**　systemd로 관리하는 서비스라면 아래처럼 CPU 시간에 한도를 둘 수 있습니다. `agent.service`는 예시 이름입니다. 이 명령은 실행 중인 서비스 설정을 변경하므로 과제 재현에는 사용하지 않습니다.

```bash
systemctl set-property --runtime agent.service CPUQuota=40%
```

`--runtime`은 재부팅 후에도 남는 설정을 만들지 않습니다. `CPUQuota=40%`는 이 서비스 소속 작업 전체에 한 코어의 40%에 해당하는 CPU 시간 예산을 줍니다. 예를 들어 할당 주기가 100ms라면 합계 40ms입니다. 순간적으로 40%를 넘을 수도 있습니다. [systemd CPUQuota 설명](https://man7.org/linux/man-pages/man5/systemd.resource-control.5.html) · [cgroup 해설](linux-commands.md#cmd-cgroup)

#### ③ 제한해도 회복되지 않으면 어떻게 종료하나요?

정상 복제본에 여유가 있으면 요청을 옮기고, 문제 PID와 시작 시각을 다시 확인합니다. 가능하면 처리 중인 작업을 마치게 한 뒤 SIGTERM으로 종료를 요청합니다. 정해진 시간 안에 반응하지 않고 피해가 지속될 때만 강제 종료를 검토합니다. 복구 후에는 응답 지연, 오류율, 대기열, 작업 완료 건수와 재시작 반복 여부를 확인합니다. [kill과 wait 해설](linux-commands.md#cmd-kill)

**종료 코드가 같은 두 경우를 구분하기**　아래 두 줄은 추가 실험의 커널 기록에서 발신자와 대상만 추린 것입니다. [live-capture.md 93~99행](https://github.com/hollith7-web/agent-leak-app-mission/blob/c3f167c3a473c2123e61285a8dc477cb4e5425b3/results/live-capture.md?plain=1#L93-L99) · [live-capture.md 127~130행](https://github.com/hollith7-web/agent-leak-app-mission/blob/c3f167c3a473c2123e61285a8dc477cb4e5425b3/results/live-capture.md?plain=1#L127-L130)

```text
100% 설정   agent-leak-app--1276  → sig=15 → pid=1276
 40% 설정   bash-1877             → sig=15 → pid=1904
```

왼쪽은 신호를 보낸 태스크, 오른쪽은 받은 PID입니다. 15는 SIGTERM입니다. 첫 줄은 위반 로그를 남긴 앱이 자신에게 보냈고, 두 번째 줄은 관찰 기한이 지나 실험 셸이 보냈습니다. 둘 다 143으로 끝날 수 있어서 평가 중에는 **누가 언제 보냈는지** 먼저 짚습니다.

**CPU가 잠깐 높아도 종료할 건가요?**　짧은 계산이 끝나고 대기열이 줄면 관찰을 유지합니다. 과부하가 지속되고 다른 요청의 지연과 실패가 늘면 유입과 동시 실행부터 제한합니다. 그래도 회복하지 못하면 정상 복제본으로 요청을 옮긴 뒤 문제 워커를 종료합니다. 이 판단에 필요한 지연과 실패율은 운영에서 추가로 수집할 지표입니다.

**실측 범위**　이번 앱의 Watchdog은 자체 부하 지표 위반 후 SIGTERM을 사용했습니다. 이 결과가 증명하는 것은 보호 동작입니다. 당시 OS 전체가 CPU 포화였다는 주장이나, 종료로 다른 서비스의 지연이 얼마나 줄었다는 수치는 이 실험에서 얻지 못했습니다. [앱 지표와 OS 지표 비교](../reports/02-cpu.md)

### 3-3. 교착 상태(Deadlock)가 발생하는 원리를 “상호 배제”와 “순환 대기” 개념으로 설명할 수 있는가?

**답변 예시**　A와 B 각각을 동시에 한 워커만 사용할 수 있는 것이 상호 배제입니다. 워커 1은 A를 잡고 B를 요청하고, 워커 2는 B를 잡고 A를 요청합니다. 둘 다 기존 락을 쥔 채 기다리며 상대의 락을 강제로 빼앗을 수 없어서, 각자 다음 줄로 진행해야 가능한 해제가 영원히 미뤄집니다. 이것이 순환 대기입니다.

**손으로 락 두 개를 그려 설명하기**　[03-deadlock.md 17~20행](https://github.com/hollith7-web/agent-leak-app-mission/blob/c3f167c3a473c2123e61285a8dc477cb4e5425b3/docs/reports/03-deadlock.md?plain=1#L17-L20)을 설명용 의사 코드로 옮겼습니다. 양쪽 열을 같은 단계끼리 읽습니다.

```text
단계    워커 1                  워커 2
 1      acquire(A) 성공         acquire(B) 성공
 2      acquire(B) 대기         acquire(A) 대기
 3      release(A) 도달 불가    release(B) 도달 불가
```

첫 줄에서 각 자원의 소유자는 한 명입니다. 둘째 줄에서 보유한 락을 놓지 않고 상대 자원을 요청합니다. 외부에서 락을 강제로 회수하지 않고 대기 기한도 없다면 셋째 줄을 실행할 수 있는 워커가 없습니다. **상호 배제, 점유 대기, 비선점, 순환 대기**가 함께 성립합니다.

**둘 다 A부터 얻으면요?**　워커 2가 첫 줄에서 A를 기다리면 아직 B는 비어 있습니다. 워커 1이 B까지 얻어 처리한 뒤 B와 A를 놓으면 워커 2도 진행합니다. 이 규칙을 함수에 적용한 예는 [operations.md 73~76행](https://github.com/hollith7-web/agent-leak-app-mission/blob/c3f167c3a473c2123e61285a8dc477cb4e5425b3/docs/operations.md?plain=1#L73-L76)입니다.

**예방 연결**　두 워커 모두 A를 먼저 얻도록 하면 한 워커가 A를 기다리는 동안에는 B를 쥐지 않습니다. 그 덕분에 먼저 A를 얻은 워커가 B를 얻어 일을 마치고 둘 다 해제할 수 있습니다. 잠금 구역 안에서 네트워크 응답이나 다른 스레드 종료까지 기다리는 경로도 함께 점검해야 합니다. [락 순서 코드 예시](../operations.md)

### 3-4. 로그에서 스레드 간 순환 의존 관계(A→B, B→A)를 어떻게 파악했는지 추적 과정을 설명할 수 있는가?

**답변 예시**　워커 1은 A를 가진 채 B를 기다렸고, 워커 2는 B를 가진 채 A를 기다렸습니다. 각자 필요한 락의 소유자를 따라가니 1 → 2 → 1로 돌아왔습니다. **앱 로그가 없어도 Linux에서 같은 스레드들이 계속 잠들어 있고 작업이 진행되지 않는지 조사할 수 있습니다.** 다만 대기 상태만으로는 누가 어떤 락을 소유했는지 알 수 없어, 이번에는 앱의 획득·대기 기록과 스레드 스택까지 대조했습니다.

**출처는 앱 자체 로그입니다.** 아래 네 줄은 [agent-leak-app의 stdout.log 34~42행](../../results/evidence/deadlock-before/stdout.log#L34-L42)에서 날짜, 로그 등급과 일부 태그를 생략한 발췌입니다. 시간과 워커 이름, 락 획득 및 대기 메시지는 앱이 출력했습니다.

```text
18:13:42.740 Worker-Thread-1 LOCK ACQUIRED: [Shared_Memory_A]
18:13:42.743 Worker-Thread-2 LOCK ACQUIRED: [Socket_Pool_B]
18:13:44.762 Worker-Thread-1 WAITING for [Socket_Pool_B] ... BLOCKED
18:13:44.764 Worker-Thread-2 WAITING for [Shared_Memory_A] ... BLOCKED
```

**그럼 직접 작성한 셸은 무슨 일을 했나요?**　[run-case.sh 49행](../../scripts/run-case.sh#L49)과 [66행](../../scripts/run-case.sh#L66)을 나란히 보면 출력 주체가 다릅니다.

```bash
setsid "$binary" > "$result/stdout.log" 2>&1 &
bash "$script_dir/monitor.sh" "$leader" "${MONITOR_INTERVAL:-0.5}" > "$result/monitor.csv" 2>"$result/monitor.stderr" &
```

- 첫 줄은 앱을 실행하고 `>`로 표준 출력을 파일에 저장합니다. `2>&1`은 표준 오류도 같은 곳에 보냅니다. 끝의 `&`는 앱을 백그라운드로 실행해 다음 명령을 진행하도록 합니다.
- 두 번째 줄은 [monitor.sh의 printf](../../scripts/monitor.sh#L91-L93)가 직접 만든 PID·RSS·CPU 표본을 [monitor.csv](../../results/evidence/deadlock-before/monitor.csv?plain=1#L110-L114)에 기록합니다. 관찰자의 오류와 경보는 `monitor.stderr`로 보냅니다.
- [system.log](../../results/evidence/deadlock-before/system.log#L305-L313)는 [실행 스크립트가 ps와 top 등의 결과를 모은 파일](../../scripts/run-case.sh#L82-L102)입니다. 그 안에 `tail`로 복사한 최근 앱 로그가 보이더라도 원래 메시지를 만든 주체는 앱입니다.

[셸 출력 저장 기호 해설](linux-commands.md#cmd-redirect)

`LOCK ACQUIRED` 뒤의 대괄호는 **이미 가진 자원**, `WAITING for` 뒤는 **추가로 필요한 자원**입니다. 세 번째 줄의 B를 위로 따라가면 둘째 줄의 워커 2가 보입니다. 넷째 줄의 A를 위로 따라가면 첫째 줄의 워커 1이 보입니다. 그 사이 해제나 완료가 있었는지도 확인합니다.

**스레드 번호는 어떻게 알았나요?**　[live-capture.md 11~19행](https://github.com/hollith7-web/agent-leak-app-mission/blob/c3f167c3a473c2123e61285a8dc477cb4e5425b3/results/live-capture.md?plain=1#L11-L19)에서 행 앞의 `agent-leak-app--325`와 메시지 안의 `Worker-Thread-1`을 한 쌍으로 읽습니다. `tail-350`은 로그를 읽어 다시 출력한 프로세스이므로 제외합니다. 후속 실행에서는 워커 2의 대기가 먼저 찍혔습니다. 출력 순서가 뒤바뀌어도 각 워커가 가진 자원과 요청한 자원의 쌍은 같습니다.

|최초 실행 시각(KST)|관측|판독|
|---|---|---|
|18:13:42.740|Worker 1 LOCK ACQUIRED A|A의 보유자는 1|
|18:13:42.743|Worker 2 LOCK ACQUIRED B|B의 보유자는 2|
|18:13:44.762|Worker 1 WAITING for B|1의 진행은 2가 B를 풀어야 가능|
|18:13:44.764|Worker 2 WAITING for A|2의 진행은 1이 A를 풀어야 가능|

두 의존선을 합치면 워커 1→2→1입니다. 별도 실행에서는 로그를 쓴 커널 TID 325와 326이 각각 Worker 1과 2였고 Python 프레임은 os_pbl.py의 693행과 712행이었습니다. 메인은 725행에서 join 중이었습니다. 최초 실행의 TID를 후속 실행의 숫자로 대체하지 않습니다. [네 행의 출처](../reports/03-deadlock.md) · [TID와 스택](../../results/live-capture.md)

#### 꼬리 질문. 앱 로그 없이 시스템 관제만으로 Deadlock을 찾을 수 있나요?

**먼저 말할 답변**　“교착 의심 상태를 탐지할 수 있습니다. 처리해야 할 요청이 남았는데 완료 건수가 늘지 않는다면, 먼저 살아 있는 작업 PID를 찾고 각 스레드가 어디서 기다리는지 여러 번 봅니다. 같은 스레드들이 계속 동기화 대기 중이고 CPU 사용 시간도 늘지 않으면 스택을 확인합니다. 순환 대기를 확정하려면 각 락의 소유자와 대기자를 연결할 근거가 더 필요합니다.”

**① 실제 작업 PID부터 선택합니다.** 아래는 Linux에서 교착 실험이 진행되는 동안 두 번째 터미널에서 실행할 명령입니다. 과거 기록의 PID 1973은 예시입니다. 지금 실행 중인 자식 PID로 바꿉니다.

```bash
ps -eo pid,ppid,stat,comm,args | grep '[a]gent-leak-app'
pid=1973
for sample in 1 2 3; do
    date -Is
    ps -L -p "$pid" -o pid,tid,stat,wchan:28,pcpu,time,rss,comm
    sleep 2
done
```

[ps 옵션](linux-commands.md#cmd-ps) · [grep](linux-commands.md#cmd-grep) · [반복과 시각 표시](linux-commands.md#cmd-loop) · [실제 수집 코드](../../scripts/run-case.sh#L70-L92)

`-e`로 전체 프로세스를 보고 `ppid`로 부모를 구별합니다. 최초 실험에서 1963은 런처, 1973은 실제 작업 프로세스였습니다. 부모가 자식 종료를 기다리는 것은 자연스러운 동작이므로 부모만 보면 원인을 놓칩니다. `-p`로 대상을 좁히고 `-L`로 내부 스레드를 한 줄씩 봅니다. 위의 2초 간격 세 번은 수동 실습 예시입니다.

**② 출력에서 같은 TID의 대기 위치를 비교합니다.** [실제 31초 기록](../../results/evidence/deadlock-before/system.log#L305-L313)과 [32초 기록](../../results/evidence/deadlock-before/system.log#L350-L358)에서 다음 열을 읽었습니다.

```text
  PID   TID STAT WCHAN             %CPU     TIME   RSS
 1973  1973 SNl  futex_wait_queue   4.5 00:00:01 17972
 1973  2108 SNl  futex_wait_queue   0.0 00:00:00 17972
 1973  2109 SNl  futex_wait_queue   0.0 00:00:00 17972
```

- **PID와 TID**　세 줄은 같은 프로세스 안의 스레드 세 개입니다. 1973은 메인 스레드이고 2108·2109는 별도 스레드입니다. 번호만 보고 어느 쪽이 Worker 1인지 정할 수 없습니다.
- **STAT**　첫 글자 `S`는 깨울 수 있는 수면 상태입니다. `N`은 낮은 스케줄링 우선순위, 소문자 `l`은 멀티스레드 표시입니다. 어느 문자도 교착 전용 표시는 아닙니다.
- **WCHAN**　커널에서 잠든 위치입니다. `futex_wait_queue`는 동기화 대상이 바뀌기를 기다리는 단서입니다. 락, 조건 변수, 스레드 종료 대기에서 모두 나타날 수 있습니다. 세 줄의 이름이 같아도 같은 락 하나를 기다린다고 볼 수 없습니다.
- **%CPU와 TIME**　`ps`의 4.5%에는 시작 직후에 일했던 시간도 포함됩니다. 지금 실제로 일하는지는 누적 CPU 시간이 계속 늘어나는지로 확인합니다. 초 단위 TIME에서 드러나지 않는 짧은 실행은 아래 틱 값으로 비교합니다.

**③ 앱 출력 대신 수집기가 기록한 CPU 틱을 확인합니다.** 이 명령은 실험이 끝난 뒤에도 저장소 루트에서 그대로 실행할 수 있습니다.

```bash
awk -F, '$4==1973 && ($2==15.56 || $2==31.67) {
    print "elapsed_s", $2, "RSS_KiB", $8, "CPU_pct", $10, "ticks", $11
}' results/evidence/deadlock-before/monitor.csv
```

[awk 열 선택](linux-commands.md#cmd-awk) · [15.56초 원본](../../results/evidence/deadlock-before/monitor.csv?plain=1#L56) · [31.67초 원본](../../results/evidence/deadlock-before/monitor.csv?plain=1#L114)

```text
elapsed_s 15.56 RSS_KiB 17972 CPU_pct 0.0 ticks 138
elapsed_s 31.67 RSS_KiB 17972 CPU_pct 0.0 ticks 138
```

`$4`는 PID, `$2`는 경과 초입니다. 16.11초 동안 누적 CPU 틱 차이가 138 − 138 = 0이고 RSS도 그대로였습니다. 이 값은 측정 해상도에서 CPU 사용이 늘지 않았다는 뜻입니다. **요청이 없는 서버도 이렇게 보일 수 있습니다.** 운영에서는 외부에서 보낸 시험 요청의 응답, 대기열 길이와 완료 건수를 함께 확인합니다. 요청이 없으면 정상 유휴일 수 있고, 요청이 쌓이면서 완료가 멈췄다면 원인 조사가 필요합니다.

**④ 계속 기다린다면 스레드 스택을 확인합니다.** 아래 명령은 대상이 살아 있고 관찰 권한이 있을 때 사용합니다. Python 스택에는 별도로 설치한 py-spy가 필요합니다.

```bash
for task in /proc/"$pid"/task/*; do
    echo "$task"
    cat "$task/stack"
done
py-spy dump --pid "$pid"
```

[/proc 읽기](linux-commands.md#cmd-proc) · [스택 수집 스크립트](../../scripts/capture-stacks.sh) · [별도 실행에서 얻은 Python·커널 스택](../../results/live-capture.md#L21-L70)

커널 스택은 어디에서 잠들었는지, Python 스택은 어떤 함수를 실행하다 기다리는지 보여 줍니다. 별도 실행의 PID 153에서는 메인이 `join()`에서 워커 종료를 기다렸고 두 워커는 각각 `thread_1_logic`과 `thread_2_logic`에 있었습니다. 권한 오류가 나면 스택 미확인으로 기록합니다.

**어디까지 결론 내릴 수 있나요?**　이 실험의 시스템 자료로는 여러 스레드의 동기화 대기와 CPU 활동 정체까지 확인했습니다. 앱 로그를 전혀 사용할 수 없다면 디버거나 락 추적 도구로 락별 획득·해제·대기 이벤트와 TID를 연결해 순환을 확인해야 합니다. 그 연결이 없다면 ‘교착 의심’으로 남기고 정상 유휴, 외부 응답 대기, 일시적인 락 경합도 조사합니다.

## 항목 4 · 운영 상황을 가정한 설계와 회고

### 4-1. 만약 이번 미션의 agent-leak-app이 실제 운영 서버에서 동작하고 있었다면, 메모리 누수를 장애 발생 전에 탐지하기 위해 현재의 monitor.sh를 어떻게 개선하겠는가?

**답변 예시**　현재 구현은 같은 PID·시작 틱의 RSS가 설정값 이상으로 연속 N회 관측되면 한 번 경보를 냅니다. 첫 단계로 이 절대량 경보를 켜겠습니다. 이제 구간별 RSS 증가율 경보도 켤 수 있습니다. 남은 시간 예측은 후속 개선입니다. 기존 경보는 작은 누수가 임계치에 접근하기까지 오래 걸리고, 정상적으로 큰 캐시에도 울릴 수 있기 때문입니다.

**현재 경보가 울리는 순간**　[monitor.sh 80~82행](https://github.com/hollith7-web/agent-leak-app-mission/blob/c3f167c3a473c2123e61285a8dc477cb4e5425b3/scripts/monitor.sh#L80-L82)에서 RSS가 설정값 이상이면 `breached`에 1을 넘깁니다. 경보 상태를 바꾸는 부분은 [alerts.sh 21~32행](https://github.com/hollith7-web/agent-leak-app-mission/blob/c3f167c3a473c2123e61285a8dc477cb4e5425b3/scripts/alerts.sh#L21-L32)

```bash
if ((breached)); then
    alert_count[$id]=$(( ${alert_count[$id]:-0} + 1 ))
    ((alert_count[$id] >= ${ALERT_SAMPLES:-3})) || return 0
    [[ ${alert_active[$id]:-0} == 0 ]] || return 0
    alert_active[$id]=1
    state=FIRING
else
    alert_count[$id]=0
    [[ ${alert_active[$id]:-0} == 1 ]] || return 0
    alert_active[$id]=0
    state=RESOLVED
fi
```

**명령 해설**　[셸 조건문](linux-commands.md#cmd-test) · [변수와 인자](linux-commands.md#cmd-variables)

`(( ... ))`는 숫자 조건을 검사합니다. `${ALERT_SAMPLES:-3}`은 설정을 비워 두면 3을 씁니다. `|| return 0`은 왼쪽 조건이 거짓이면 이번 검사만 정상 종료합니다. 첫 번째 검사는 연속 횟수를 채울 때까지, 두 번째 검사는 이미 경보가 켜져 있는 동안 추가 발송을 막습니다.

```text
가정한 경계  10000 KiB, 연속 3회
RSS          9900   10000   10100   10200   10300   9800
연속 횟수       0       1       2       3       4      0
이벤트          -       -       -  FIRING       -  RESOLVED
```

마지막 값에서 바로 해제됩니다. 경계 근처를 오갈 때 알림이 반복될 수 있어, 운영에서는 예를 들어 9,000 KiB 미만이 세 번 이어질 때 해제하도록 바꾸겠습니다. 이 예에서 9,800은 아직 해제 조건을 만족하지 않습니다.

|단계|제안|판단 기준|
|---|---|---|
|기준선|동일한 배포 버전, 처리량, 워밍업 이후의 RSS와 앱 힙을 기록|트래픽 급증, 캐시 채우기, 작업 종료 후에도 남는 메모리를 구분|
|추세|최근 여러 구간의 증가량/경과시간을 구하고 부하가 줄어든 뒤 회복되는지도 검사|예를 들어 같은 부하에서 연속 세 구간의 최저 RSS까지 상승하면 조사 대상으로 지정|
|여유 시간|같은 단위의 지표끼리 (한도−현재량)/양의 증가율을 계산|예를 들어 cgroup 사용량 400 MiB, 한도 512 MiB, 분당 8 MiB 증가라면 약 14분. 앱 힙 한도에 RSS를 대입하면 잘못된 예측이 됨|
|전달·검증|대응 소요 시간보다 여유가 짧아지면 선제 경보. 회복에는 낮은 해제 임계값과 지속 시간을 적용|부하 테스트에서 선행 시간·오탐·누락을 측정하고 재시작은 별도 이벤트로 기록|

표의 수치는 설계 설명용 가정입니다. 이번에 실제 검증한 기능은 [RSS 증가율 경보](../../results/peer-checks/observer-test.log), 연속 임계치, 중복 억제, 해제, 웹훅 전송입니다. [경보 구현](../../scripts/alerts.sh) · [기존 경보 실행 예](../operations.md)

#### 꼬리 질문. 메모리 누수와 정상적인 메모리 점유를 어떻게 구별하나요?

**답변 예시**　“사용량이 높다는 사실보다, 같은 작업을 반복한 뒤 더 이상 필요하지 않은 메모리가 계속 남는지 봅니다. 작업량과 휴식 시간을 일정하게 맞추고 각 회차가 끝난 뒤의 RSS와 앱 힙을 비교합니다. 기준선이 계속 오르면 누수를 의심하고 어떤 객체가 왜 남는지 추적합니다.”

예를 들어 워밍업을 마친 뒤 같은 크기의 작업 100건을 처리하고, 대기열이 비면 30초씩 쉬면서 매회 마지막 RSS를 측정한다고 가정합니다. 아래 숫자는 설명용입니다.

|휴식 종료 시점의 RSS|1회|2회|3회|4회|판단|
|---|---:|---:|---:|---:|---|
|임시 작업 공간을 다시 사용|100 MiB|101 MiB|100 MiB|101 MiB|작업 중 사용량이 급증해도 휴식 후 비슷한 수준으로 돌아옵니다.|
|상한이 있는 캐시|120 MiB|145 MiB|150 MiB|150 MiB|처음에는 늘고 이후 안정됩니다. 캐시 크기와 재사용 여부를 확인합니다.|
|계속 남는 메모리|120 MiB|140 MiB|160 MiB|180 MiB|같은 일을 마칠 때마다 20 MiB씩 더 남습니다. 누수 후보입니다.|

**RSS가 바로 줄지 않으면 누수인가요?**　런타임이 해제한 공간을 다음 할당에 재사용하려고 보관할 수 있습니다. 처리 중인 요청이 쌓인 경우에도 메모리가 늘어납니다. 그래서 대기열, 캐시 항목 수, 같은 시점의 힙 사용량을 함께 봅니다. Python 소스를 수정할 수 있다면 `tracemalloc`으로 동일한 작업 전후의 할당 위치별 차이를 비교하고, 계속 커지는 리스트나 캐시에 누가 참조를 남겼는지 조사합니다. Python 할당에 잡히지 않는 네이티브 메모리도 별도로 확인합니다.

**우리 실험에서는 어디까지 확인했나요?**　[PID 171의 RSS 증가](../../results/evidence/oom-before/monitor.csv?plain=1#L15-L29)와 [앱 한도 도달 후 종료](../../results/evidence/oom-before/stdout.log#L30-L33)를 확인했습니다. [200 MB로 높인 뒤에도 종료](../../results/evidence/oom-after/stdout.log#L30-L39)됐습니다. 휴식 후 회복 여부와 객체의 참조 관계까지 측정한 실험은 아니므로 특정 코드에서 메모리가 누수됐다고 단정하지 않습니다.

### 4-2. 이번 미션에서 겪은 3가지 장애(OOM, CPU Spike, Deadlock) 중 실제 서비스 환경에서 가장 치명적인 것은 무엇이라고 생각하는가? 그 이유와 함께, 해당 장애를 근본적으로 예방하는 방법을 제안할 수 있는가?

**답변 예시**　핵심 작업을 모든 복제본이 같은 코드로 처리하고 상태 검사가 PID 생존만 확인한다면, 저는 **교착**을 고르겠습니다. 프로세스가 살아 있어 재시작이 작동하지 않고, CPU도 낮아 자원 경보를 피할 수 있습니다. 그 사이 완료 건수는 멈추고 신규 요청은 계속 쌓일 수 있습니다. 이번 실험에서도 PID가 살아 있는 동안 작업 완료 여부가 true와 false를 갈랐습니다.

**작업 정지를 감지하는 기준**　[verify-evidence.py 67~79행](https://github.com/hollith7-web/agent-leak-app-mission/blob/c3f167c3a473c2123e61285a8dc477cb4e5425b3/scripts/verify-evidence.py#L67-L79)의 실험 검증을 운영에 옮긴 의사 코드입니다. 아래 지표가 실제 앱에 추가됐다고 가정합니다.

```python
if pending > 0 and completed_delta == 0 and oldest_wait_s > deadline_s:
    capture_thread_stacks()
    check_other_replicas()
```

`pending`은 처리할 일이 남아 있는지, `completed_delta`는 관찰 구간에 몇 건이 끝났는지, `oldest_wait_s`는 가장 오래된 미완료 요청의 대기 시간입니다. 새벽에 요청이 0건이면 완료량도 0일 수 있어 첫 조건이 필요합니다. 기한을 넘겨도 외부 DB 지연일 수 있어 스택을 확인한 뒤 원인을 분류합니다.

**한 대만 멈춰도 최고 등급인가요?**　[operations.md 5~11행](https://github.com/hollith7-web/agent-leak-app-mission/blob/c3f167c3a473c2123e61285a8dc477cb4e5425b3/docs/operations.md?plain=1#L5-L11)의 기준에서 한 대를 제외해도 작업이 이어지면 SEV2로 분류합니다. 모든 복제본에서 핵심 작업이 멈추면 SEV1입니다. 복구 확인에는 실제로 완료된 작업과 줄어드는 대기 건수를 사용합니다.

**근본 예방과 검증**　공유 자원을 함께 다루는 경로를 하나로 모아 A→B 순서를 강제하고, 예외 시에도 락이 풀리도록 범위 기반 잠금을 씁니다. 부하 시험에서는 두 워커를 동시에 출발시켜 둘 다 정해진 시간 안에 작업을 끝내는지 반복 확인합니다. 운영 감시는 마지막 성공 시각과 완료 건수를 봅니다. 단, 한 워커의 메모리 누수가 노드 전체로 확산되는 상황이라면 OOM 대응의 우선순위를 더 높이겠습니다. [심각도 및 완료 기준](../operations.md)

### 4-3. 만약 동일한 서버에서 OOM과 Deadlock이 동시에 발생한다면, 어떤 순서로 트러블슈팅을 진행하겠는가? 우선순위 판단의 근거를 설명할 수 있는가?

**동료평가에서 먼저 말할 답변**

> 서버 전체의 메모리가 계속 줄어 다른 서비스까지 멈출 위험이 있다면 **OOM 확산을 먼저 막고, 그다음 Deadlock으로 멈춘 작업을 복구하겠습니다.** 메모리가 고갈되면 정상 프로세스까지 종료될 수 있고 장애를 조사할 여유도 빠르게 줄어들기 때문입니다. 재시작하면 어느 스레드가 어떤 락을 기다렸는지 확인하기 어려워지므로, 복구를 늦추지 않는 범위에서 스레드 상태와 직전 로그를 먼저 남기겠습니다.
>
> 반대로 **메모리 문제는 한 프로세스에 한정돼 이미 안정됐고 교착으로 모든 결제가 멈췄다면 Deadlock부터 처리하겠습니다.** 이때는 메모리 문제가 더 번질 위험보다 사용자가 지금 작업을 완료하지 못하는 피해가 더 크기 때문입니다.

#### 우선순위를 정하는 세 가지 근거

|판단 기준|OOM 대응이 먼저인 신호|Deadlock 대응이 먼저인 신호|
|---|---|---|
|영향 범위가 커지는가?|서버 전체의 가용 메모리가 줄고 같은 서버의 다른 서비스에서도 오류가 늘어난다.|메모리 문제는 한 작업에 격리됐지만 교착된 작업이 공용 락을 쥐어 모든 작업이 기다린다.|
|복구할 시간이 얼마나 남았는가?|메모리가 계속 줄어 대체 인스턴스를 준비하기 전에 추가 종료가 발생할 수 있다.|문제 프로세스 종료 후 메모리가 회복됐고, 교착 쪽은 대기 요청이 계속 쌓여 타임아웃이 임박했다.|
|사용자가 업무를 계속할 수 있는가?|교착된 인스턴스의 요청은 정상 복제본이 처리하지만 다른 서비스까지 메모리 부족의 영향을 받는다.|메모리 장애가 난 작업은 대체됐지만 결제를 처리할 정상 복제본이 없고 완료 건수가 0이다.|

**이번 과제에 적용하면**　[OOM 실험](../reports/01-oom.md)에서 PID 171은 앱의 MemoryGuard가 한도 도달을 기록하고 스스로 종료했습니다. 이 기록만으로 서버 전체의 RAM이 고갈됐다고 판단할 수 없습니다. [교착 실험](../../results/evidence/deadlock-before/stdout.log#L34-L42)에서는 서로 상대의 락을 기다렸습니다. 두 실험은 별도로 실행했습니다. 만약 두 현상이 동시에 관측됐고 앱 종료 후 서버 메모리가 회복됐는데 작업이 여전히 멈췄다면, 저는 **작업 처리 복구를 먼저** 선택하겠습니다.

#### 실제 트러블슈팅 순서

1. **대상과 시각을 맞춥니다.** 종료 로그의 PID와 교착이 의심되는 PID, 시작 시각을 대조합니다. 이미 종료된 프로세스에는 스레드가 남아 있지 않으므로 이전 실행의 종료 기록과 재시작된 앱의 상태를 구분합니다.
2. **피해를 줄이고 짧게 증거를 남깁니다.** 여유가 있는 정상 인스턴스로 요청을 우회합니다. 살아 있는 프로세스의 [스레드 목록과 대기 위치](linux-commands.md#cmd-ps), 최근 락 로그, 가능하면 [스레드 스택](../../results/live-capture.md)을 저장합니다. 메모리가 급감하면 큰 덤프를 기다리지 않고 즉시 유입부터 제한합니다.
3. **위 기준으로 더 급한 쪽을 복구합니다.** 서버 고갈이 임박하면 메모리를 계속 늘리는 작업의 신규 입력을 막고 문제 인스턴스를 격리합니다. 교착이 더 급하면 해당 인스턴스를 요청 경로에서 빼고 정상 복제본으로 전환합니다. 과제에서는 `MULTI_THREAD_ENABLE=false`로 재실행해 순환 대기를 피할 수 있었습니다. 이 설정은 실행 중인 락을 풀어 주지 않습니다.
4. **남은 장애를 처리하고 두 결과를 따로 검증합니다.** 메모리가 안정되고 추가 OOM 종료가 없는지 확인합니다. 작업은 완료 로그가 계속 이어지고 대기열이 줄어드는지 봅니다. 재처리 전에 미완료 작업의 중복 반영 여부도 확인합니다.
5. **발생 순서를 분석합니다.** 교착 이후 요청이 쌓여 메모리가 증가했을 수도 있습니다. 마지막 작업 완료, 최초 락 대기, 대기열 증가, RSS 상승, 종료 시각을 나란히 놓고 비교합니다. 교착이 발단이라면 유입 제한과 요청 경로 우회가 두 증상을 함께 완화할 수 있습니다.

#### 명령어로 판단 근거 확인하기

**현장에서 먼저 볼 숫자**　[operations.md 13~30행](https://github.com/hollith7-web/agent-leak-app-mission/blob/c3f167c3a473c2123e61285a8dc477cb4e5425b3/docs/operations.md?plain=1#L13-L30)의 첫 분기를 확인하는 읽기 전용 명령입니다. 실습 4단계의 앱 PID가 살아 있고 cgroup v2가 기본 위치에 마운트된 Linux에서 실행합니다.

```bash
cat "/proc/$pid/cgroup"
cg=$(awk -F: '$1=="0" {print $3}' "/proc/$pid/cgroup")
if [ -n "$cg" ]; then
    for sample in 1 2; do
        grep '^MemAvailable:' /proc/meminfo
        grep -H . "/sys/fs/cgroup$cg"/memory.{current,max,events}
        if [ "$sample" = 1 ]; then sleep 5; fi
    done
fi
```

**명령 해설**　[cat과 cgroup](linux-commands.md#cmd-cgroup) · [awk](linux-commands.md#cmd-awk) · [grep](linux-commands.md#cmd-grep) · [for와 date](linux-commands.md#cmd-loop) · [셸 조건문](linux-commands.md#cmd-test)

`0::/경로`에서 `-F:`로 나눈 세 번째 값이 앱의 그룹 경로입니다. `grep -H`는 각 값 앞에 파일명을 붙입니다. `MemAvailable`은 노드에서 사용할 수 있는 메모리로 KiB 단위이고 `current`와 숫자로 표시된 `max`는 그룹 단위의 바이트 값입니다. `max`라는 문자열이면 해당 단계에는 고정 상한이 없습니다. 상위 그룹의 제한도 확인합니다. 파일이나 권한이 없으면 미측정으로 남깁니다.

**판단 예시**　`oom_kill`이 7에서 7이면 구간 중 증가량은 0입니다. 7에서 9라면 두 건이 추가됐습니다. 후자에 노드 여유 급감과 다른 서비스 오류가 겹치면 즉시 유입을 줄입니다. 이 카운터만으로 종료된 PID를 지목할 수는 없습니다.

[동시 장애 의사결정 흐름도](../operations.md) · [CPU Spike까지 겹친 경우](#peer-extra)

### 4-4. 이번 미션의 환경변수 조정은 임시 조치였다. 만약 소스 코드를 직접 수정할 수 있다면, 각 장애 유형별로 어떤 코드 레벨의 개선을 하겠는가?

|장애|수정할 함수와 소유권|회귀 검증|
|---|---|---|
|OOM|파일 전체를 쌓아 두는 경로를 제한된 크기의 청크 소비로 바꾼다. 파일은 with 범위 종료 시 닫고, 비동기 큐로 넘겼으면 완료·취소 시 소비자가 참조를 해제한다. 캐시는 크기·만료 정책을 둔다.|같은 요청을 반복한 뒤 보유 객체 수와 작업 종료 후 힙의 최저점을 비교한다. 예외 경로에서도 파일 핸들이 닫히는지 확인한다.|
|CPU Spike|작업 제출 함수에서 동시 작업과 대기 큐에 상한을 둔다. 승인된 작업의 슬롯은 제출 실패, 완료, 취소 경로에서 정확히 한 번 반환한다. 한 작업 자체가 과도하게 비싸면 프로파일로 핫스팟을 찾아 작업량을 줄인다.|정상 부하와 과부하에서 완료율·큐 길이·거부율·지연을 함께 측정한다. 제한을 지나치게 낮춰 정상 요청까지 실패하는지 확인한다.|
|Deadlock|두 워커가 동일한 함수에서 A, B 순서로 획득하고 역순 해제한다. 락 내부에는 공유 상태 갱신만 남기고 I/O와 join은 바깥으로 옮긴다.|동시 시작, 예외, 반복 실행에서 두 작업의 완료와 공유 상태 일관성을 모두 검사한다.|

**답변의 경계**　이 표는 소스 수정 권한이 생겼을 때의 제안입니다. 제공 바이너리에 직접 적용한 조치는 환경변수 변경이며, 저장소에서 구현한 부분은 관제·진단·검증 도구입니다. [함수별 Python 코드 예시](../operations.md)

**① 메모리 · 한 번에 들고 있는 데이터 줄이기**　[operations.md 49~52행](https://github.com/hollith7-web/agent-leak-app-mission/blob/c3f167c3a473c2123e61285a8dc477cb4e5425b3/docs/operations.md?plain=1#L49-L52)

```python
def consume_file(path, consume_chunk):
    with open(path, "rb") as stream:
        while chunk := stream.read(64 * 1024):
            consume_chunk(chunk)
```

`:=`는 읽은 데이터를 `chunk`에 저장하면서 반복 여부도 검사합니다. 한 번에 최대 64 KiB를 읽고 빈 바이트열이 나오면 끝납니다. `with`를 벗어날 때 예외가 발생한 경우에도 파일을 닫습니다. `consume_chunk`가 모든 조각을 리스트에 저장하면 메모리는 다시 늘어나므로 소비 함수가 작업 후 참조를 남기는지도 확인해야 합니다.

**② CPU · 작업을 받는 단계에서 양을 제한하기**　[operations.md 58~67행](https://github.com/hollith7-web/agent-leak-app-mission/blob/c3f167c3a473c2123e61285a8dc477cb4e5425b3/docs/operations.md?plain=1#L58-L67)

```python
def submit_job(executor, slots, fn, *args):
    if not slots.acquire(blocking=False):
        raise RuntimeError("queue full")
    try:
        job = executor.submit(fn, *args)
    except BaseException:
        slots.release()
        raise
    job.add_done_callback(lambda finished: slots.release())
    return job
```

`slots`는 동시에 허용할 실행·대기 작업 수만큼 준비한 세마포어입니다. `blocking=False`는 빈자리가 없을 때 기다리지 않고 거절합니다. 제출에 실패하면 `except`가 자리를 돌려주고 예외를 다시 올립니다. 제출에 성공하면 완료·실패·취소가 확정될 때 콜백이 자리를 돌려줍니다. 제출 직후 `finally`에서 반환하면 아직 실행 중인 작업도 빈자리로 세게 됩니다. 단일 작업이 CPU를 독점하는 문제는 이 제한만으로 해결되지 않습니다.

**③ 교착 · 모든 호출자가 같은 순서로 잠그기**　[operations.md 73~76행](https://github.com/hollith7-web/agent-leak-app-mission/blob/c3f167c3a473c2123e61285a8dc477cb4e5425b3/docs/operations.md?plain=1#L73-L76)

```python
def apply_transaction(memory_lock, socket_pool_lock, update_state):
    with memory_lock:              # 전체 호출 경로에서 A 먼저
        with socket_pool_lock:     # B는 두 번째
            update_state()         # 공유 상태만 갱신
```

안쪽 `with`를 나갈 때 B, 바깥쪽을 나갈 때 A가 풀립니다. 워커 하나가 함수 진입 전에 이미 B를 잡았다면 순서가 다시 뒤집히므로 호출부까지 검사합니다. 예외로 락이 풀려도 절반만 변경한 데이터가 자동 복구되지는 않습니다. 변경 전 검증이나 트랜잭션이 필요한 이유입니다.

### 4-5. 다시 이 미션을 처음부터 수행한다면, 트러블슈팅 과정에서 어떤 점을 다르게 접근하겠는가?

**동료평가에서 먼저 말할 답변**

> 다시 한다면 **정상 동작을 먼저 확인하고, 장애별로 무엇을 보면 원인을 구분할 수 있는지 정한 뒤 첫 실행부터 필요한 증거를 함께 수집하겠습니다.** 이번에는 교착을 재현한 뒤에야 스레드 스택을 추가로 확보했습니다. 첫 실행에서 어떤 스레드가 어느 함수에서 기다렸는지는 프로세스를 종료한 뒤 복원할 수 없어서 실험을 다시 해야 했습니다.
>
> CPU 실험에서도 변경 전후 종료 코드가 모두 143이었습니다. 숫자만 보면 두 번 다 같은 원인으로 실패했다고 생각하기 쉽습니다. 실제로는 변경 전에는 앱의 임계치 위반 뒤 종료됐고, 변경 후에는 관찰 기한까지 살아 있어서 실험기가 종료했습니다. 다음에는 **누가 언제 종료를 요청했는지, 그 직전까지 실제 작업이 진행됐는지**를 한 실행의 기록으로 묶겠습니다.
>
> 마지막으로 설정 변경 후에는 같은 부하로 여러 번 반복하고, 재현되지 않은 경우도 결과에 포함하겠습니다. 메모리 한도를 높여 종료가 늦어진 경우와 작업이 다시 완료된 경우를 구분해야 임시 조치의 효과와 남은 문제를 정확히 설명할 수 있기 때문입니다.

#### 구체적으로 무엇을 다르게 하겠습니까?

**1단계. 장애를 만들기 전에 정상 상태부터 기록합니다.**

처음에는 “앱이 실행되는가?”부터 봤습니다. 다음에는 정상일 때 어떤 로그가 얼마나 자주 찍히는지, 작업 한 건이 어떤 메시지로 끝나는지 먼저 확인하겠습니다. 같은 바이너리와 가상 CPU 수, 메모리, 작업량, 관찰 시간을 기록합니다. 예를 들어 [직렬 모드의 작업 완료 로그](../../results/evidence/deadlock-after/stdout.log)를 비교 기준으로 삼으면, 로그가 잠시 조용한 상황과 완료돼야 할 작업이 멈춘 상황을 구별하기 쉽습니다. 이 비교 기준은 작업 진행을 판단하는 용도이며 메모리까지 정상임을 보장하지 않습니다.

**2단계. 장애마다 처음 생각한 원인이 틀릴 가능성을 적어 둡니다.**

|장애|이번 결과에서 놓치기 쉬운 점|다음에는 어떻게 확인할까?|
|---|---|---|
|OOM|[50 MB에서 9.02초, 200 MB에서 26.46초](../../results/repeat-results.md#L5-L8)로 생존 시간이 늘어도 둘 다 종료됐다.|같은 양의 작업과 휴식 구간을 반복한다. 각 구간의 최저 RSS와 앱 힙이 원래 수준으로 돌아오는지 본다. 캐시가 일정 크기에서 안정된다면 누수 가설을 다시 검토한다.|
|CPU Spike|[변경 전](../../results/evidence/cpu-before/run.txt)과 [변경 후](../../results/evidence/cpu-after/run.txt) 모두 143이다. CPU 설정값도 실제 측정값과 다르다.|앱의 위반 시각, 같은 구간의 PID별 CPU, 실험기의 정리 시각을 대조한다. 보호 종료가 없더라도 처리 건수가 크게 줄었다면 성능 저하를 함께 보고한다.|
|Deadlock|[두 워커가 BLOCKED를 기록](../../results/evidence/deadlock-before/stdout.log#L34-L42)했어도 일시적인 락 경합일 수 있다.|두 번째 대기가 보일 때 스택을 확보한다. 잠시 뒤에도 같은 락을 서로 기다리고 작업 완료가 없는지 재확인한다. 대기가 풀리고 작업이 끝나면 지속적인 교착이라는 판단을 보류한다.|

**3단계. 실험에 실패했을 때도 이유가 남게 합니다.**

예를 들어 CPU 위반 메시지가 없다면 먼저 [측정 CSV와 수집기 상태](../../scripts/run-case.sh)를 확인합니다. 측정값이 정상적으로 쌓였는데 위반이 없으면 ‘관찰 시간 내 미재현’, 수집기가 도중에 멈췄다면 ‘측정 실패’입니다. 전자는 같은 조건으로 다시 실행해 환경에 따른 변동을 봅니다. 후자는 측정 도구를 고친 뒤 다시 실험합니다. 둘을 합치면 실제 장애가 몇 번 재현됐는지 알 수 없습니다.

**4단계. 조치의 효과를 반복 검증하고 한계를 함께 적습니다.**

기존 [비교표](../../results/repeat-results.md#L3-L12)는 조건별 두 번입니다. CPU 변경 전 종료 시점도 29.29초와 35.91초로 달랐습니다. 다음에는 예를 들어 각 조건을 다섯 번씩 실행하고 변경 전후의 순서를 번갈아 배치해 앞선 실험이 남긴 부하의 영향을 줄이겠습니다. 임계치 위반 횟수, 작업 완료 건수, 관찰 중 종료와 기한까지 생존한 횟수를 분리하겠습니다. 46.10초에 실험기가 정리한 결과는 ‘최소 46.10초 생존’으로 기록합니다. 다섯 번은 다음 실험의 계획이며 이미 수행한 횟수는 아닙니다.

#### 이미 개선한 부분과 다음에 구현할 부분은 무엇인가요?

- **이미 반영한 기능**　[시작 틱과 PID별 자원 기록](../../scripts/monitor.sh), [관찰자 실패 감지 테스트](../../results/peer-checks/observer-test.log), [첫 결과를 보존하는 재시도](../../scripts/demo.py)를 추가했습니다.
- **다음 개선 목표**　교착 징후가 나타나는 시점에 스택을 자동 수집하고, 종료 신호를 보낸 주체를 같은 실행에서 추적하겠습니다. 현재 [추가 스택 자료](../../results/live-capture.md)는 별도 실행에서 수집했습니다. 첫 실험의 PID에 다른 실행의 TID를 붙여 설명하지 않습니다.

**관련 명령**　[kill과 wait](linux-commands.md#cmd-kill)

**다시 한다면 첫 실행부터 자동으로 남길 근거**　현재 검증기는 다음처럼 기록된 로그를 나중에 읽습니다. [verify-evidence.py 69~74행](https://github.com/hollith7-web/agent-leak-app-mission/blob/c3f167c3a473c2123e61285a8dc477cb4e5425b3/scripts/verify-evidence.py#L69-L74)

```python
for worker, owned, requested in (("1", "Shared_Memory_A", "Socket_Pool_B"),
                                 ("2", "Socket_Pool_B", "Shared_Memory_A")):
    prefix = f"[Worker-Thread-{worker}] "
    held = before["log"].find(f"{prefix}LOCK ACQUIRED: [{owned}]")
    waited = before["log"].find(f"{prefix}WAITING for [{requested}]")
    require(0 <= held < waited, f"Deadlock: worker {worker} ownership and wait order")
```

`find`는 문자열이 시작하는 위치를 돌려주고 찾지 못하면 -1을 돌려줍니다. `0 <= held < waited`는 획득 기록이 존재하고 그 뒤에 대기가 나왔다는 뜻입니다. 두 워커 모두 통과해도 그 순간의 스택은 복원할 수 없습니다.

**다음 실험의 수집 절차 제안**　[기존 스택 수집 도구](../../scripts/capture-stacks.sh)를 실행 중에 연결하는 의사 코드입니다.

```text
새 실행 시작 → 실행 ID와 PID, 설정, 시작 시각 저장
서로 다른 두 워커의 BLOCKED 확인 → 해당 실행에서 한 번만 스택 요청
수집 성공 또는 시간 초과 기록 → 종료 신호의 발신자와 정리 시각 저장
실험 종료 → 로그 순서 검증 → 같은 실행의 TID와 스택 대응 검사
```

스택 수집이 실패해도 나머지 관찰은 계속하고 결과에 ‘스택 미확인’을 표시합니다. 이렇게 하면 현상 재현 여부와 근거를 충분히 수집했는지를 각각 평가할 수 있습니다.

|첫 실험에서 생긴 빈틈|다음 실행에서 바꿀 절차|성공 기준|
|---|---|---|
|PID 생존과 로그 정체만으로 정상 대기와 구분하기 어려웠다.|두 번째 BLOCKED에 스택 수집을 걸고 실행 ID·PID·TID·작업 ID를 함께 남긴다.|동일 실행에서 보유자·대기자·스택을 다시 연결할 수 있다.|
|Before와 After가 모두 143이라 종료 주체가 모호했다.|시작부터 signal_generate, 정리 시작 시각, cgroup 전후 카운터를 같은 실행 묶음에 저장한다.|앱이 종료한 시점과 실험기가 정리한 시점을 구분할 수 있다.|
|HTTP 상태 줄을 못 받았고 조건당 반복이 2회였다.|정상 응답이 있는 업무 요청을 먼저 검증하고, 조건 순서를 번갈아 반복한다. 기한 내 성공·실패·관측 종료를 분리한다.|응답 성공 표본에서만 지연 분포를 계산하고, 실패율과 생존 하한을 따로 보고한다.|

첫 조사에서 유지할 점은 변수 하나만 바꾸기, 원본 보존, 동일 검증기로 재검사하기입니다. [실험 히스토리와 회고](../../README.md) · [원본 검증기](../../scripts/verify-evidence.py)

## 항목 5 · 보너스 문제 해결에 따른 크레딧 부여

**관련 명령**　[chrt](linux-commands.md#cmd-chrt)

**과제 범위**　메모리·CPU·교착 진단이 기본 과제다. 경보는 관측 도구에 추가 구현했다. 보너스는 기존 앱의 로그로 스케줄링 방식을 추론하고 장단점과 적용 사례를 설명하는 문제다.

**평가자가 확인할 결과**　정상 설정에서 작업 등록 순서는 A→B→C였습니다. A가 213 ms 동안 실행되어 100% 완료된 뒤 53 ms 후 B가 시작됐고, B 완료 55 ms 후 C가 시작됐습니다. 각 작업이 끝나야 다음 작업의 진행 로그가 나타나므로 관측된 **앱 작업 처리 순서**는 FCFS와 가장 잘 맞습니다.

**시간표를 직접 읽는 방법**　[04-scheduling.md 9~15행](https://github.com/hollith7-web/agent-leak-app-mission/blob/c3f167c3a473c2123e61285a8dc477cb4e5425b3/docs/reports/04-scheduling.md?plain=1#L9-L15)

```text
A 시작 43.866 → A 완료 44.079 → B 시작 44.132
B 시작 44.132 → B 완료 44.346 → C 시작 44.401
```

같은 분 안에서 초만 표시했습니다. `44.079 − 43.866 = 0.213초`는 A의 시작부터 완료까지 걸린 시간입니다. `44.132 − 44.079 = 0.053초`는 A 완료부터 B 시작까지의 간격입니다. 이 간격만으로 CPU가 놀았다고 결론 내릴 수 없습니다. [run-case.sh 65~67행](https://github.com/hollith7-web/agent-leak-app-mission/blob/c3f167c3a473c2123e61285a8dc477cb4e5425b3/scripts/run-case.sh#L65-L67)의 `chrt -p`는 해당 PID의 커널 스케줄링 정책을 조회합니다. 앱 내부의 작업 순서는 위 시간표로 설명합니다.

**꼬리질문 — Round-Robin이나 고정 우선순위는 어떻게 구분했나요?**　RR이라면 작업이 끝나기 전에 다음 작업으로 기회가 돌아오는 패턴을 기대합니다. 별도의 동일 우선순위 SCHED_RR 대조 실험에서는 같은 CPU에서 약 100 ms 간격의 A→B→C→A 전환이 실제로 보였습니다. 과제 앱에서 chrt가 보고한 커널 정책은 SCHED_OTHER였습니다. 고정 등록 순서만으로는 우선순위 순서가 우연히 같은 경우를 배제할 수 없습니다. 등록 순서를 바꾸고 우선순위를 고정한 실험이 있다면 두 설명을 더 잘 구별할 수 있습니다. 이 자료를 바탕으로 평가자가 보너스 크레딧을 판단합니다. [작업별 시작·완료 표와 대조 실험](../reports/04-scheduling.md)

<a id="peer-extra"></a>

## 추가 동료평가 문답 · 실측과 운영 판단

**시연 순서**　[어떤 명령이 실행됐나](../../results/peer-checks/commands.log#L1-L9) → [누가 얼마나 썼나](../../results/peer-checks/system.log#L3-L8) → [언제 경보가 울렸나](../../results/peer-checks/monitor.stderr) → [누가 종료했나](../../results/peer-checks/stdout.log). 아래 PID와 시각은 12월 18일 경보 실험 기준이다. 교착 질문에는 별도 실행의 로그를 사용한다.

### 추가 1. 미리 리밋을 낮추면 누수를 예방하나요?

**말로 답하기**　“앱이 종료되는 한도와 사람이 조사하기 시작할 경보선을 따로 두었습니다. 앱 한도를 낮추면 같은 속도로 증가할 때 더 일찍 종료됩니다. 이번에는 앱의 200 MB 설정을 유지하고, 외부에서 RSS가 40 MiB 이상인 표본이 세 번 연속 들어왔을 때 경보를 보냈습니다.”

|시각 또는 경과 시간|직접 확인할 값|해석|
|---|---|---|
|3.42초|[PID 129, RSS 17,548 KiB](../../results/peer-checks/monitor.csv#L14)|아직 경보선 아래다.|
|3.98 → 4.55 → 5.10초|[같은 PID의 43,416 KiB 세 번](../../results/peer-checks/monitor.csv#L16-L20)|중간에 있는 PID 119의 행은 별도 집계한다. 40 × 1,024 = 40,960 KiB 이상이다.|
|16시 30분 03초|[FIRING, metric=rss_kib](../../results/peer-checks/monitor.stderr)|셸이 표준 오류에 남긴 알림이다. 시연 중 외부 전송은 꺼져 있다.|
|16시 30분 24초|[Current Heap 200MB, Self-terminating process 129](../../results/peer-checks/stdout.log)|앱이 종료를 결정했다. [wait 137과 MONITOR_STATUS=0](../../results/peer-checks/run.txt#L17-L19)은 각각 앱과 관찰자의 결과다.|

[Linux 실시간 데모](../../scripts/demo.py)에서 쓰는 두 기준을 직접 재현하려면 일반 사용자로 저장소 루트에서 실행한다. `APP`은 본인이 받은 실행 파일의 절대 경로다. 매번 새 결과 경로를 사용한다.

```bash
APP="$HOME/agent-leak-app-x86"
ALERT_RSS_KIB=40960 ALERT_GROWTH_KIB_S=1024 ALERT_SAMPLES=3 \
  bash scripts/run-case.sh "$APP" "mission-runs/alert-$(date +%s)" 200 40 false 48
```

[수집 코드](../../scripts/monitor.sh#L75-L101) · [경보 상태 변경](../../scripts/alerts.sh) · [스크립트 인자 읽기](linux-commands.md#cmd-run-case)

- **절대량**은 현재 얼마나 큰지 본다. **증가율**은 같은 PID와 시작 틱에서 `(이번 RSS − 직전 RSS) / 실제 경과 초`를 구한다. 가령 0.5초 동안 768 KiB 늘면 1,536 KiB/s다. 첫 행에는 차이가 없으므로 세 구간 연속 판정에는 최소 네 표본이 필요하다.
- 앱이 메모리를 한 번에 늘리고 몇 초 쉬면 증가율의 연속 조건이 깨진다. 실제 앱에서는 절대량 경보만 울렸다. [별도 메모리 할당 테스트](../../results/peer-checks/observer-test.log)에서는 기준 100 KiB/s를 두 구간 연속 넘겨 2,610 KiB/s에서 발화했고 0에서 해제됐다. 해제는 증가가 멈췄다는 뜻이다. 할당했던 메모리를 반환했는지는 RSS 수준을 다시 봐야 한다.
- RSS가 커지는 원인에는 워밍업과 정상 캐시도 있다. 동일 부하를 여러 번 주고 쉬는 구간의 최저 RSS와 앱 힙이 회복되는지 비교한다. 소스 접근 시 같은 작업 전후에 Python 할당 추적 스냅샷을 비교해 계속 남는 객체의 할당 위치와 참조자를 조사한다. 네이티브 할당은 별도 분석한다. 앱 힙 한도에서 RSS를 빼면 두 지표의 범위가 달라 오차가 크다.

### 추가 2. ps의 VSZ가 크면 물리 메모리를 그만큼 쓴 건가요?

```bash
ps -L -p 119,129 -o pid,ppid,tid,stat,wchan:28,rss,vsz,comm
```

[ps 옵션 해설](linux-commands.md#cmd-ps) · [실제 ps 출력](../../results/peer-checks/system.log#L3-L8) · [해당 시점 전후의 CSV](../../results/peer-checks/monitor.csv#L11-L14)

실행 중인 새 PID로 바꿔 쓴다. `-p`는 대상 프로세스, `-L`은 스레드별 표시, `-o`는 열 선택이다. 원본에서는 부모를 확인하는 `ps -ef`와 스레드 표가 따로 있다.

|관측 대상|RSS (KiB)|VSZ (KiB)|읽는 방법|
|---|---:|---:|---|
|119|1,212|2,896|부모 런처다. 이 행만 보면 실제 작업량을 놓친다.|
|129|17,548|22,616|자식 앱이다. 가상 주소 공간 중 현재 RAM에 올라온 부분을 RSS로 본다.|

VSZ에는 예약된 공간과 파일 매핑도 포함된다. 두 값의 차이를 전부 스왑이라고 해석할 수 없다. 스레드는 같은 주소 공간을 공유하므로 같은 PID의 RSS를 TID 개수만큼 더하지 않는다. 새 CSV의 `vsz_kib`는 [stat 23번 필드의 바이트 값을 1,024로 나눈 값](../../scripts/monitor.sh#L91-L93)이다. 과거 CSV에는 이 열이 없어서 데모에 미수집으로 표시한다.

**자식이 여러 개라면?**　[수집기](../../scripts/monitor.sh#L27-L35)가 각 TID의 children을 따라 손자까지 탐색한다. 데모는 부모 → 자식과 PID·시작 틱별 최고 RSS, VSZ, 구간 CPU를 따로 표시한다. PID가 재사용돼도 이전 작업의 CPU 틱과 섞지 않는다. 기존 단일 작업자용 [증거 검증기](../../scripts/verify-evidence.py)는 여러 후보가 나오면 자동 선택을 중단한다. 매우 짧게 실행되어 두 표본 사이에 사라진 자식은 놓칠 수 있다.

### 추가 3. Holding은 CPU를 점유하고 있다는 뜻인가요?

“여기서 보유 중인 것은 잠금입니다. 스레드가 CPU에서 내려와 잠들어도 이미 얻은 락의 소유권은 유지할 수 있습니다.”

[원본 네 줄](../../results/evidence/deadlock-before/stdout.log#L34-L42)을 시간 순서로 읽는다.

|순서|스레드 1|스레드 2|
|---|---|---|
|18시 13분 42초|A 획득 후 보유|B 획득 후 보유|
|18시 13분 44초|A를 쥔 채 B 요청|B를 쥔 채 A 요청|
|진행 조건|2가 B를 풀어야 함|1이 A를 풀어야 함|

`LOCK ACQUIRED`가 소유 근거이고 `WAITING ... BLOCKED`가 요청 근거다. 한 번에 한 스레드만 획득하는 **상호 배제**, 하나를 쥐고 다른 락을 요청하는 **점유와 대기**, 다른 스레드가 강제로 회수할 수 없는 **비선점**, 1 → 2 → 1의 **순환 대기**가 함께 성립한다. 대기 채널 하나만으로는 소유자를 알 수 없다. [다른 실행에서 로그 작성 TID와 스택을 연결한 과정](../../results/live-capture.md)도 함께 확인한다. 소스에서는 모든 경로에 A → B 순서를 적용하고 예외 시에도 역순으로 해제한다.


### 추가 4. OOM, CPU Spike, Deadlock이 같은 서버에서 동시에 발생한다면?

**30초 답변**　“우선 새 요청을 정상 인스턴스로 돌리고 장애가 같은 PID에서 발생했는지 확인합니다. 호스트 메모리 고갈이 임박했다면 짧은 상태 기록만 남기고 메모리 증가부터 멈춥니다. 동시에 CPU를 쓰는 작업의 유입과 재시도를 줄입니다. 교착은 재시작 전에 스레드별 대기 증거를 확보하고 해당 인스턴스를 교체합니다. 마지막에 실제 작업 완료와 자원 회복을 함께 확인합니다.”

이 답변은 운영 가정이다. 저장소에서는 세 장애를 각각 분리해 실험했다. 이미 종료된 같은 PID의 현재 교착을 확인할 수는 없다. 이전 인스턴스의 종료 로그와 재시작한 인스턴스의 정지를 혼동하지 않도록 시각·PID·시작 틱을 맞춘다.

|판단 순서|어디를 보나|다음 행동|
|---|---|---|
|1. 영향 범위|요청 성공률, 지연, 정상 복제본 여유, 작업 완료 건수|정상 인스턴스에 여유가 있으면 우회한다. 여유가 없으면 비필수 요청을 제한한다.|
|2. 증거 보존|시각, PID/PPID/TID, ps, top, 최근 로그, 가능한 경우 짧은 스레드 덤프|재시작 전 대기 지점을 기록한다. 메모리가 급박하면 큰 힙 덤프 때문에 복구가 지연되지 않게 한다.|
|3. 전파 차단|MemAvailable, 해당 cgroup의 memory.current와 memory.max, memory.events의 oom_kill 증분|한도가 임박하면 해당 작업의 유입을 막고 격리한다. 필요하면 대체 인스턴스를 확보한 뒤 문제 프로세스를 종료한다. 앱의 보호 종료 로그를 커널 OOM 근거로 쓰지 않는다.|
|4. CPU와 교착 분리|TID별 CPU, 실행 대기열, 동일 락 대기 반복, 처리량|과도한 재시도는 제한한다. 순환 대기 중인 인스턴스는 교체하고 미완료 작업의 중복 처리 여부를 확인한다.|
|5. 복구 검증|최저 RSS 추세, CPU, 처리량, 지연, 오류율, 추가 재시작|부하를 단계적으로 복원한다. 정지로 쌓인 큐가 메모리와 재시도를 늘렸는지 발생 순서로 검증한다.|

**순서가 바뀌는 반례**　메모리가 제한된 테스트 작업 하나만 종료됐고 정상 복제본이 복구했는데 모든 결제가 교착으로 멈췄다면 결제 경로부터 복구한다. CPU가 재시도로 포화돼 관리자 명령까지 지연된다면 재시도 차단이 첫 조치다. [치명도 및 소스 개선 예시](../operations.md)를 참조한다.

**OOM이 발생하면 메모리 반환 중 악성 코드가 삽입되나요?**　이번 로그에서 확인한 것은 힙 한도 도달과 보호 종료다. 메모리 부족만으로 코드 삽입이나 실행을 추론할 수 없다. 치명도는 서비스 중단 범위, 다른 프로세스로의 영향, 데이터 정합성, 복구 시간을 근거로 설명한다.

### 추가 5. 자동화가 실패해도 실험 성공으로 표시되나요?

[실행기](../../scripts/run-case.sh)에서 관찰자가 앱보다 먼저 사라지거나 수집 종료 코드가 비정상이거나 유효 표본이 없으면 `MONITOR_ERROR`를 남기고 코드 3으로 실패한다. 실행기가 시작조차 못 하는 쓰기 권한 문제는 터미널 오류도 확인한다. CPU 임계치 미도달처럼 데이터를 정상 수집했지만 조건이 안 맞는 경우에만 `--retry`가 해당 주제를 한 번 더 실행한다.

```bash
# 저장소 루트에서 실행. 첫 줄은 Windows에서도 가능하다.
python3 scripts/test-review.py
# 아래부터는 격리한 Linux 일반 사용자로 실행
bash scripts/test-monitor.sh
mkdir -p mission-runs
bash scripts/test-boot.sh "$APP" "mission-runs/boot-$(date +%s)"
python3 scripts/demo.py cpu --live "$APP" --retry
```

- [수집기 테스트](../../scripts/test-monitor.sh)와 [실제 출력](../../results/peer-checks/observer-test.log)에서 잘못된 간격과 없는 PID를 거부하고, 관찰자 실패가 상위로 전달되는지 확인한다. 일부 오류 메시지는 의도한 테스트 출력이다.
- [부팅 조건 테스트](../../scripts/test-boot.sh)는 매번 새 하위 폴더를 만든다. 예를 들어 49 MB에서 코드 1로 끝나더라도 실제 사유가 포트 오류라면 [검증](../../scripts/verify-evidence.py)에 실패한다. 정상 별칭 네 건은 부팅 통과 메시지까지만 검사한다. [실제 결과](../../results/peer-checks/boot-test.log)
- [회귀 테스트](../../scripts/test-review.py)는 같은 PID의 서로 다른 시작 틱, 잘못된 실패 이유, 수집 상태 및 가짜 판정을 이용한 재시도 분기를 검사한다. CPU를 실제로 포화시키는 테스트와 구별한다.

### 추가 6. crontab은 왜 쓰고 언제 필요한가요?

9초 만에 종료되는 앱은 실행과 동시에 관찰해야 한다. `run-case.sh`가 바로 붙이는 0.5초 간격의 관측을 유지하고, 오래 도는 운영 작업에서는 [check-monitor.py](../../scripts/check-monitor.py)로 관측 파일 갱신 여부를 별도 점검할 수 있다. cron은 과제 원문에서 필수로 명시되지 않았다.

```bash
python3 scripts/check-monitor.py results/peer-checks
# 운영용 crontab 예시. current는 현재 run.txt와 monitor.csv가 든 폴더를 가리켜야 한다.
*/5 * * * * /usr/bin/flock -n /srv/lab/check.lock /usr/bin/python3 /srv/lab/scripts/check-monitor.py /srv/lab/current --max-age 10 >> /srv/lab/health.log 2>&1
```

첫 줄은 완료된 자료이므로 `FINISHED`가 정상이다. 마지막 줄은 셸에 직접 붙이지 않는다. 경로, 쓰기 권한, flock 설치를 확인한 뒤 필요할 때만 사용자 crontab에 등록한다. 5분마다 중복 실행을 막고 검사 시점에 마지막 갱신이 10초보다 오래됐으면 `STALE`, 파일 누락·표본 없음·관측 실패는 `ERROR`로 기록한다. 두 경우 종료 코드는 1이다. `OK`는 수집이 최근까지 이어졌다는 뜻이며 실제 작업 성공 여부는 별도로 확인한다. 이 예시는 자동으로 서버 설정을 변경하거나 앱을 재시작하지 않는다.
