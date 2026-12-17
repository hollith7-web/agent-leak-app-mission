# 운영 판단과 예방 조치

## 장애가 겹쳤을 때

실험은 단일 인스턴스에서 수행했다. 아래 등급은 온콜이 같은 증상을 접했을 때 적용할 제안이다. SEV1은 핵심 기능 전체 중단 또는 여러 서비스로 번지는 자원 고갈, SEV2는 일부 인스턴스나 기능의 중단, SEV3은 사용자 영향이 확인되기 전의 경고다. P0는 지금 격리·복구, P1은 복구 직후 재발 방지, P2는 후속 관측 개선이다.

|현상|기본 심각도와 근거|즉시 대응|예방 순위와 완료 기준|
|---|---|---|---|
|메모리 누적|SEV2. 50·200 MB 모두 보호 종료. 호스트 메모리 압박이 다른 서비스로 번지면 SEV1|P0. 할당이 증가하는 작업 유입을 제한하고 여유 용량을 확인한 뒤 트래픽을 이동|P1. 작업별 보유량 상한과 해제 경로 검증. 동일 입력을 반복한 뒤 살아 있는 객체 수가 상한 안에 드는지 검사|
|CPU 보호 종료|SEV2. 100% 설정에서 작업 도중 앱 종료. 임계치 접근만 관측하면 SEV3|P0. 부하를 분산하고 40% 설정에서 거래 완료 및 응답을 확인|P1. 동시 작업 수와 큐 길이를 제한하고 초과 요청은 역압력으로 처리. 피크 부하에서도 처리량과 마감시간을 함께 검증|
|교착|SEV2. PID가 살아 있어도 거래 두 개의 진행이 중단. 모든 복제본에서 거래가 멈추면 SEV1|P0. 영향 인스턴스에서 스택을 확보하고 새 거래를 정상 인스턴스로 이동. 직렬 모드에서 거래 완료 확인|P1. 모든 경로에서 A→B 순서로 획득. 병렬 회귀 시험에서 양쪽 작업이 제한 시간 안에 완료되는지 확인|

동시에 발생하면 **영향 범위 → 확산까지 남은 시간 → 대체 처리 가능성** 순서로 결정한다. 예를 들어 노드 여유 메모리가 급락하고 이웃 프로세스까지 종료되면 그 노드의 부하 격리가 먼저다. 메모리가 안정적이고 모든 결제 거래가 교착된 상황에서는 거래 경로 복구가 먼저다. 같은 우선순위라면 담당자를 나눠 복구와 증거 보존을 동시에 진행한다.

```mermaid
flowchart TD
    A[오류율·완료 건수·최근 성공 시각 확인] --> B{노드 자원 고갈이 다른 서비스로 확산 중인가?}
    B -->|예| C[SEV1 자원 격리 및 유입 제한]
    B -->|아니오| D{핵심 거래가 전체 중단됐는가?}
    D -->|예| E[SEV1 정상 경로로 전환]
    D -->|아니오| F[부분 중단 SEV2 또는 경고 SEV3]
    C --> G[PID 생존과 종료 주체 확인]
    E --> G
    F --> G
    G -->|종료| H[wait 상태와 Guard 로그·커널 signal·cgroup 이벤트 대조]
    G -->|생존하나 진척 없음| I[스레드 스택·TID·락 보유 및 대기 연결]
    G -->|진척 있으나 느림| J[구간 CPU·RSS 추세와 요청 지연 비교]
    H --> K[같은 거래 재시도 후 완료·오류율·자원 추세 확인]
    I --> K
    J --> K
```

## 도구 옵션과 해석

|명령·필드|무엇을 확인하는가|해석 시 주의|
|---|---|---|
|`ps -L -p PID -o pid,tid,stat,wchan`|대상 프로세스의 경량 스레드, 상태, 커널 대기 위치|futex 대기는 정상 대기에서도 보인다. 스택과 진척을 대조한다.|
|`top -b -H -d 0.25 -n 2 -p PID`|배치 모드에서 스레드별 두 프레임을 수집|두 번째 프레임이 직전 구간을 나타낸다. 앱 내부 Current Load와 분모가 다르다.|
|`chrt -p PID`|커널 스케줄링 정책과 실시간 우선순위 조회|앱의 작업 등록·처리 순서는 로그에서 따로 확인한다.|
|`py-spy dump --pid PID`|Python 워커별 함수와 소스 줄|출력의 16진 스레드 식별자를 커널 TID로 사용하면 안 된다.|
|`/proc/PID/task/TID/stack`|각 TID의 커널 호출 스택|격리된 진단 환경에서 읽기 권한이 필요하다.|
|`memory.events`의 oom_kill|해당 cgroup의 누적 OOM kill 횟수|실행 전후 차이와 PID·신호를 대조한다.|

## 함수 수준 수정 예시

아래는 소스 수정 권한이 있을 때 적용할 Python 예시다. 제공 바이너리에서 실측한 변경은 환경변수 조정이다.

```python
def consume_file(path, consume_chunk):
    with open(path, "rb") as stream:
        while chunk := stream.read(64 * 1024):
            consume_chunk(chunk)
```

파일은 함수 종료·예외 시 닫힌다. 한 번에 64 KiB를 읽으며 다음 반복에서 이전 참조가 교체된다. 소비 함수가 청크를 전역 리스트에 저장하면 누적은 계속된다. 비동기 소비자가 소유권을 가져가면 크기 제한 큐를 사용하고 완료·취소 시 소비자가 참조를 해제한다.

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

모든 제출자가 같은 bounded semaphore를 공유한다. 제출 실패는 호출자가, 제출 성공은 future의 완료 콜백이 슬롯을 한 번 반환한다. 취소된 future에도 완료 콜백이 호출된다. 호출자는 포화 시 재시도를 제한하고 오류율·대기시간을 기록한다.

```python
def apply_transaction(memory_lock, socket_pool_lock, update_state):
    with memory_lock:              # 전체 호출 경로에서 A 먼저
        with socket_pool_lock:     # B는 두 번째
            update_state()         # 공유 상태만 갱신
```

두 워커가 같은 락 객체와 같은 함수를 사용한다. 예외가 나도 B, A 역순으로 해제된다. 네트워크 I/O와 스레드 join은 두 락을 해제한 뒤 실행한다. 테스트에서는 두 워커를 barrier로 동시에 시작해 join 타임아웃과 완료 건수를 검사한다.

## 경보 설정과 검증

```bash
ALERT_RSS_KIB=40960 ALERT_CPU_PCT=50 ALERT_SAMPLES=3 bash scripts/monitor.sh "$pid" 0.5 >samples.csv 2>alerts.log
bash scripts/test-alerts.sh
```

RSS는 KiB, CPU는 1코어를 100%로 한 프로세스 구간 CPU다. 각 임계값을 생략하면 해당 경보를 끈다. PID와 시작 틱이 같은 프로세스의 지표가 임계값 이상으로 연속 N회이면 FIRING을 한 번 기록한다. 한 번이라도 아래로 떨어지면 카운트를 초기화하고 기존 경보에 RESOLVED를 한 번 기록한다. 종료된 PID는 다음 표본이 없어 해제 이벤트가 생기지 않는다. 첫 CPU 표본 NA는 판정에서 제외한다. 이 경보는 앱 내부 Watchdog와 독립적이다.

운영 수신기가 JSON의 `text` 필드를 받을 수 있다면 `ALERT_WEBHOOK_URL`을 환경으로 전달한다. URL은 로그나 저장소에 기록하지 않는다. 호출당 2초 제한, 로컬 stderr 우선 기록, 실패 시 WEBHOOK_FAILED를 기록한다. 동기 전송 중에는 다음 표본이 지연될 수 있다. run-case.sh 사용 시 stderr는 결과 디렉터리의 monitor.stderr에 남는다.
