# 리눅스 명령어를 한 줄씩 읽는 법

[동료평가 답변으로 이동](peer-evaluation.md) · 원래 읽던 위치로 돌아갈 때는 브라우저의 뒤로 가기를 누르세요.

아래 코드는 문법을 설명하는 발췌입니다. `$APP`, `$RUN`, `$pid` 등은 본문에서 준비한 값이 필요합니다. 명령 전체를 한 번에 실행하지 마세요.

<a id="cmd-run-case"></a>
## run-case.sh 인자

실험 한 번을 준비하고 앱과 관측 도구를 실행한 뒤 결과를 저장합니다.

```bash
bash scripts/run-case.sh "$APP" "$RUN/oom-before" 50 40 false 55
```

맨 앞 bash는 셸, scripts/run-case.sh는 읽을 파일입니다. 그 뒤부터 스크립트에서 $1, $2, … 로 받습니다. 경로 두 개와 설정 세 개, 시간 한 개가 필요합니다.

|위치|값|무슨 뜻인가요?|
|---|---|---|
|$1|"$APP"|실행할 앱 파일 경로|
|$2|"$RUN/oom-before"|새 결과 폴더. 이름을 바꿔도 장애 종류가 바뀌지는 않습니다.|
|$3|50|MEMORY_LIMIT, 앱의 메모리 한도 50 MB|
|$4|40|CPU_MAX_OCCUPY, CPU 부하 설정 40%. 현재 사용률과 구별합니다.|
|$5|false|MULTI_THREAD_ENABLE, 동시 실행 끄기. true는 켜기입니다.|
|$6|55|최대 관찰 시간 55초. 먼저 끝나면 남은 시간을 기다리지 않습니다.|

[실제 설정과 9.02초 종료](../../results/evidence/oom-before/run.txt#L9-L18) · [앱의 종료 메시지](../../results/evidence/oom-before/stdout.log#L30-L33)

<a id="cmd-bash"></a>
## bash

셸 스크립트 안의 명령을 순서대로 실행합니다.

```bash
bash scripts/monitor.sh 323 0.5
```

323은 이 예시의 런처 PID, 0.5는 측정 후 쉬는 초입니다. run-case.sh가 실제 번호를 넘깁니다. 명령을 따로 중복 실행하지 않아도 됩니다.

<a id="cmd-setsid"></a>
## setsid

앱을 새 세션에서 시작해 실험 단위로 정리할 수 있게 합니다.

```bash
setsid "$binary" > "$result/stdout.log" 2>&1 &
```

마지막 &로 백그라운드에 보내고 바로 다음 줄에서 leader=$!로 PID를 얻습니다. 세션은 관련 프로세스 그룹을 묶는 단위입니다.

<a id="cmd-redirect"></a>
## 리다이렉션과 파이프

한 명령의 입력과 출력이 어디로 갈지 정합니다.

```bash
bash scripts/monitor.sh "$leader" 0.5 > monitor.csv 2> monitor.stderr &
```

>는 파일을 새로 쓰고 >>는 이어 씁니다. 2>는 오류 출력, 2>&1은 오류와 일반 출력을 합칩니다. <는 파일을 입력으로, |는 앞 명령 출력을 뒤 명령 입력으로 연결합니다. 2>/dev/null은 오류 출력을 버리므로 문제를 찾을 때는 가려진 오류에 주의합니다.

<a id="cmd-variables"></a>
## 변수와 인자

변수에 저장된 값을 꺼내거나 명령 결과를 변수에 담습니다.

```bash
leader=$!
interval=${2:-0.5}
pid=$(ps --ppid "$leader" -o pid= | awk 'NR==1 {print $1}')
```

셸의 $1과 $2는 첫째와 둘째 인자입니다. ${2:-0.5}는 둘째 인자가 없거나 비어 있을 때 0.5를 씁니다. $!는 직전 백그라운드 PID, $(...)는 명령 출력입니다. "$pid"처럼 묶으면 공백을 포함한 값도 하나로 전달됩니다.

<a id="cmd-read"></a>
## while read

한 줄씩 읽으며 항목 이름과 숫자를 공백 기준으로 나눕니다.

```bash
while read -r name amount _; do
    if [[ $name == VmRSS: ]]; then rss=$amount; break; fi
done < "/proc/$pid/status"
```

VmRSS: 43484 kB라면 name은 VmRSS:, amount는 43484, _는 kB를 받습니다. -r은 역슬래시를 그대로 읽습니다. break는 파일 읽기를 끝내고 continue는 다음 반복으로 넘어갑니다.

<a id="cmd-proc"></a>
## /proc

리눅스가 실행 중인 정보를 파일 형태로 보여 주는 경로입니다.

```bash
cat "/proc/$pid/status"
cat /proc/uptime
```

status의 VmRSS는 RAM에 있는 양입니다. stat에는 누적 CPU 틱이 있고 task/TID/children에는 자식 번호가 있습니다. uptime 첫 값은 부팅 이후 초입니다. PID가 종료되면 해당 경로도 사라집니다.

<a id="cmd-awk"></a>
## awk

표를 행별로 읽어 조건에 맞는 열만 출력합니다.

```bash
awk -F, 'NR==1 || $4==331 {print $2, $4, $8}' results/evidence/oom-after/monitor.csv
```

CSV를 쉼표(-F,)로 나눕니다. NR은 행 번호, ||는 또는, $4는 4열입니다. 첫 줄과 PID 331의 행을 남기고 경과 초, PID, RSS를 표시합니다. 작은따옴표 안의 $2는 awk의 둘째 열입니다.

[실제 CSV에서 331번의 4.51초 표본 확인](../../results/evidence/oom-after/monitor.csv?plain=1#L16-L17)

<a id="cmd-ps"></a>
## ps

지금 살아 있는 프로세스와 스레드 정보를 한 번 출력합니다.

```bash
ps -ef
ps --ppid "$leader" -o pid=
ps -L -p "$pid" -o pid,tid,stat,wchan:28,time,rss
```

-e는 전체 프로세스, -f는 부모 번호 등을 포함하는 긴 형식입니다. --ppid는 특정 부모의 자식, -p는 지정 PID, -L은 스레드를 고릅니다. -o는 출력 열을 정하고 pid=는 제목을 숨깁니다. wchan:28은 대기 위치를 28칸 폭으로 표시합니다. TIME은 누적 CPU 시간입니다.

<a id="cmd-top"></a>
## top

짧은 간격으로 화면을 갱신해 어느 스레드가 CPU를 쓰는지 봅니다.

```bash
top -b -H -w 120 -d 0.25 -n 2 -p "$pids"
```

-b는 저장하기 좋은 출력, -H는 스레드별 표시, -w는 폭, -d는 갱신 간격(초), -n은 출력 횟수, -p는 대상입니다. 두 번째 화면의 %CPU와 같은 화면의 id(유휴율)를 읽습니다.

<a id="cmd-grep"></a>
## grep

로그에서 조건에 맞는 줄을 찾습니다.

```bash
grep -nE 'Current Heap|Self-terminating' results/evidence/oom-before/stdout.log
```

-n은 줄 번호, -E는 확장 정규식, -H는 파일명입니다. 따옴표 속 |는 둘 중 하나를 뜻합니다. ^는 줄의 시작입니다. grep -H . 은 빈 줄을 제외하고 파일명을 붙입니다.

<a id="cmd-tail"></a>
## tail

최근 기록을 확인하거나 새로 추가되는 행을 지켜봅니다.

```bash
tail -n 4 "$DIR/stdout.log"
tail -f "$DIR/monitor.csv"
```

-n 4는 끝 네 줄만 출력합니다. -f는 파일을 계속 지켜봅니다. 관찰용 터미널에서 Ctrl+C를 누르면 그 터미널의 tail이 끝납니다.

<a id="cmd-wc"></a>
## wc

파일에 기록된 양을 셉니다.

```bash
wc -c < "$DIR/stdout.log"
```

-c는 바이트 수입니다. 몇 초 뒤에도 크기가 같다면 마지막 메시지와 완료 건수를 확인합니다. 크기만 같다고 교착을 확정할 수는 없습니다.

<a id="cmd-sed"></a>
## sed

특정 형식의 줄에서 필요한 문자열을 뽑거나 바꿉니다.

```bash
sed -n 's/^LAUNCHER_PID=\([0-9]*\).*/\1/p' "$DIR/run.txt"
```

-n은 자동 출력을 끕니다. s/패턴/대체값/p는 패턴에 맞으면 바꿔 출력합니다. \1은 괄호로 잡은 첫 값입니다. LAUNCHER_PID=323 START_UPTIME_S=7.25에서 323만 남습니다.

<a id="cmd-sleep"></a>
## sleep

지정한 시간만큼 현재 명령 흐름을 쉽니다.

```bash
sleep 0.5
```

0.5초를 쉰 다음 다시 수집합니다. 측정과 파일 기록도 시간이 들어 실제 표본 간격은 0.5초보다 길 수 있습니다.

<a id="cmd-printf"></a>
## printf

값을 정해진 형식으로 출력합니다.

```bash
printf 'PID=%s RSS=%s KiB\n' "$pid" "$rss"
```

%s 자리에 뒤쪽 값을 하나씩 넣습니다. \n은 줄바꿈입니다. monitor.sh는 이 방식으로 CSV 행을 만듭니다.

<a id="cmd-cpu"></a>
## CPU 계산

틱 단위의 누적 CPU 시간을 초로 바꿔 구간 사용률을 구합니다.

```bash
hz=$(getconf CLK_TCK)
ticks=$((stat_fields[11] + stat_fields[12]))
```

getconf CLK_TCK는 초당 틱 수를 출력합니다. $((...))는 정수 계산입니다. 100틱이 1초일 때 0.5초 사이 10틱을 썼다면 0.1초 ÷ 0.5초 × 100 = 20%입니다.

<a id="cmd-test"></a>
## 셸 조건문

문자열이나 숫자 조건에 따라 다음 동작을 고릅니다.

```bash
[[ $name == VmRSS: ]] && rss=$amount
((alert_count[$id] >= 3)) || return 0
```

[[ ]]로 문자열 등을 검사하고 (( ))로 수를 계산하거나 비교합니다. &&는 앞이 성공하면 실행, ||는 실패하면 실행입니다. return 0은 현재 함수를 정상 종료합니다. [ -n "$cg" ]는 값이 비어 있지 않은지 확인합니다.

<a id="cmd-kill"></a>
## kill과 wait

대상이 남았는지 확인하거나 종료를 요청하고 종료 상태를 받습니다.

```bash
kill -0 "$leader"
wait "$job"
```

kill -0은 신호를 보내지 않고 대상의 존재와 접근 가능 여부를 확인합니다. wait는 현재 셸이 시작한 자식의 종료까지 기다립니다. run-case.sh는 기한이 끝나면 해당 그룹에 TERM을 요청하고 필요할 때만 KILL을 사용합니다. 다른 작업의 PID를 넣지 마세요.

<a id="cmd-chrt"></a>
## chrt

리눅스 커널의 스케줄링 정책과 우선순위를 조회합니다.

```bash
chrt -p "$pid"
```

-p와 PID만 주면 현재 정책을 읽습니다. SCHED_OTHER는 커널의 처리 정책입니다. 앱에서 A → B → C로 작업했는지는 앱 로그에서 확인합니다.

<a id="cmd-prep"></a>
## 설치와 폴더 이동

Ubuntu에서 필요한 도구를 설치하고 저장소 위치를 확인합니다.

```bash
sudo apt update
git clone 저장소주소
cd agent-leak-app-mission
pwd
ls scripts
```

sudo는 관리자 권한으로 실행하고 apt update는 패키지 목록을 갱신합니다. apt install -y는 설치 확인에 동의합니다. git clone은 내려받기, cd는 이동, pwd는 현재 경로, ls는 목록입니다. 과제 앱은 일반 사용자로 실행합니다.

<a id="cmd-find"></a>
## 압축 풀기와 파일 찾기

작업 폴더를 만들고 CPU 종류에 맞는 앱을 찾습니다.

```bash
BIN_DIR=$(mktemp -d)
unzip -q "$ZIP" -d "$BIN_DIR"
uname -m
find "$BIN_DIR" -type f
```

mktemp -d는 새 임시 폴더를 만듭니다. unzip의 -q는 안내를 줄이고 -d는 대상 폴더를 정합니다. uname -m은 CPU 구조를 출력합니다. case는 결과별로 분기합니다. find의 -type f는 파일만, -name은 이름, -print -quit는 첫 일치를 출력하고 끝냅니다.

<a id="cmd-check"></a>
## 실행 조건 확인

실행 권한, 파일 종류, 사용자와 포트를 확인합니다.

```bash
chmod +x "$APP"
file "$APP"
id -u
ss -ltn 'sport = :15034'
```

chmod +x는 실행 권한을 줍니다. file은 파일 형식을 표시합니다. id -u의 0은 관리자입니다. ss의 -l은 연결을 받을 준비가 된 소켓, -t는 TCP, -n은 번호 표시입니다. LISTEN 행이 보이면 포트가 사용 중입니다.

<a id="cmd-dirs"></a>
## 작업 폴더와 환경변수

실험별 결과를 분리하고 자식 프로그램에 설정값을 전달합니다.

```bash
mkdir -p mission-runs
RUN=$(mktemp -d mission-runs/peer-XXXXXX)
realpath "$RUN"
export TZ=KST-9 PYTHONUNBUFFERED=1
```

mkdir -p는 필요한 상위 폴더까지 만듭니다. realpath는 절대 경로를 출력합니다. export는 이후 실행하는 자식에게 값을 전달합니다. TZ는 시간대, PYTHONUNBUFFERED는 Python 출력 지연을 줄이는 설정입니다.

<a id="cmd-python"></a>
## Python과 데모 옵션

파이썬으로 실험을 실행하거나 저장된 원본을 검증합니다.

```bash
python3 scripts/demo.py --live "$APP"
```

--live와 실행 파일을 주면 리눅스에서 새 실험을 합니다. 생략하면 ZIP을 재생합니다. --speed 0은 재생 대기 생략입니다. python3 -m zipfile -e는 압축을 풀고 verify-evidence.py는 풀린 폴더를 검사합니다.

<a id="cmd-loop"></a>
## for와 date

같은 확인을 여러 번 하고 시각을 표시합니다.

```bash
for sample in 1 2; do date '+%T'; sleep 5; done
```

sample에 1과 2를 순서대로 넣습니다. date의 %T는 시·분·초입니다. 본문에서는 첫 번째 확인 뒤에만 5초를 기다립니다.

<a id="cmd-cgroup"></a>
## cat과 cgroup

프로세스가 속한 리눅스 자원 관리 그룹과 메모리 상태를 봅니다.

```bash
cat "/proc/$pid/cgroup"
```

cat은 파일 내용을 화면에 씁니다. cgroup v2의 0::/경로에서 마지막 항목이 그룹 경로입니다. memory.current는 사용량, memory.max는 상한, memory.events는 누적 이벤트입니다. {current,max,events}는 Bash가 세 경로로 펼칩니다.
