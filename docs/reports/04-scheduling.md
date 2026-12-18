# [Analysis] 로그 패턴 분석을 통한 스케줄링 알고리즘 추론

## 1. 로그 관찰 개요

정상 조합 MEMORY_LIMIT=512, CPU_MAX_OCCUPY=40, MULTI_THREAD_ENABLE=false의 스케줄링 시작 로그를 사용했다. 동일 조합을 사용한 CPU After와 Deadlock After도 함께 비교했다.

## 2. 증거 자료

**원본 바로 보기**　링크를 누르면 GitHub에서 해당 파일의 근거 구간이 열립니다. [전체 폴더](../../results/evidence/) · [ZIP 다운로드](../../results/evidence.zip)

|확인할 내용|원본에서 볼 부분|
|---|---|
|정상 조건 · 앱 자체 로그|[실행 설정 · 9~19행](../../results/evidence/scheduling-app/run.txt#L9-L19) · [A·B·C 시작과 완료 · 37~52행](../../results/evidence/scheduling-app/stdout.log#L37-L52)|
|리눅스 정책|[PID 3101과 3109의 SCHED_OTHER · 2~12행](../../results/evidence/scheduling-app/system.log#L2-L12) · [커널 문맥 전환 기록 · 1~20행](../../results/evidence/bonus/app-switches.txt#L1-L20)|
|별도 Round-Robin 대조|[세 작업의 정책과 우선순위 · 1~15행](../../results/evidence/rr-verified/rr-meta.txt#L1-L15) · [약 100 ms마다 전환 · 17~20행](../../results/evidence/rr-verified/rr-switches.txt#L17-L20)|


| 작업 | 시작 KST | 100% 완료 KST | 시작에서 완료 | 다음 시작까지 |
| --- | --- | --- | --- | --- |
| Thread-A | 18:14:43.866 | 18:14:44.079 | 213ms | 완료 후 53ms |
| Thread-B | 18:14:44.132 | 18:14:44.346 | 214ms | 완료 후 55ms |
| Thread-C | 18:14:44.401 | 18:14:44.613 | 212ms | 전체 완료 |

20%씩 진행되고 진행 로그 간격은 약 52~55ms였다. A→B와 B→C 시작 간격은 266ms와 269ms였다.

## 3. 패턴 분석 및 결론

등록 순서가 A→B→C이고 모든 작업이 100%가 된 뒤 다음 작업이 시작됐다. 세 후보 중 관측한 앱 작업 흐름은 FCFS와 가장 잘 맞는다. 고정 등록 순서만 관찰했으므로 같은 순위를 만들 수 있는 고정 Priority와의 구별에는 입력 조건을 바꾼 추가 자료가 필요하다.

앱 PID 3101과 3109는 SCHED_OTHER였다. 커널 추적의 전환은 A/B/C 이름의 로그에 직접 매핑할 수 없다. 같은 CPU의 동일 우선순위(10) SCHED_RR 대조 작업을 세 개 시작한 경우에는 A→B→C→A가 100.008ms, 100.419ms, 99.902ms 간격으로 반복됐다. · [Linux sched(7)](https://man7.org/linux/man-pages/man7/sched.7.html)

| 방식 | 장점과 한계 | 서비스 예 |
| --- | --- | --- |
| FCFS | 순서가 단순하고 큰 작업이 뒤의 짧은 작업을 지연시킬 수 있다. | 길이가 비슷하고 순서가 중요한 배치 |
| Round-Robin | 동급 작업에 초기 실행 기회를 자주 주지만 짧은 퀀텀에서 문맥 전환 비용이 높다. | 중요도가 비슷한 작업의 시분할 |
| Priority | 긴급 작업을 먼저 처리할 수 있지만 낮은 우선순위 작업이 기아에 빠질 수 있다. | 실시간 요구가 있는 작업과 일반 작업의 분리 |
