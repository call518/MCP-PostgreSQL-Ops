[English](configuration-advisor.md) | **Korean**

# Configuration advisor (`get_configuration_advisor`)

`get_postgresql_config`는 설정값을 나열합니다. `get_configuration_advisor`는
측정한 활동과 설정을 비교하고 근거가 있는 진단 결과(finding)를 돌려주므로, 모델이
직접 자료를 모으고 계산할 필요가 없습니다.

```text
get_configuration_advisor(category="all", interval_seconds=10, database_name=None)
```

| 파라미터 | 기본값 | 의미 |
|-----------|---------|---------|
| `category` | `all` | `all` 또는 아래 카테고리 중 하나. 다른 값은 거부 |
| `interval_seconds` | `10` | 두 샘플 사이의 초, 1–60. 다른 값은 거부 |
| `database_name` | 기본 데이터베이스 | 테이블 단위 점검 대상, 설정을 읽는 연결의 데이터베이스, `pg_stat_statements`를 찾는 데이터베이스 |

**측정 방식.** 도구는 설정과 통계를 읽고, `interval_seconds`만큼 기다린 뒤 다시
읽습니다. 각 조회는 자체 연결과 `READ ONLY` 트랜잭션에서 실행되는 별도 쿼리이므로,
두 번째 샘플이 첫 번째 샘플에서 캐시된 통계를 다시 쓰는 일이 없고 기다리는 동안
붙잡고 있는 연결이나 트랜잭션도 없습니다. 누적 카운터는 서버 시계로 잰 경과 시간
동안의 변화량과 비율이 되고, 세션 수는 그 시점의 값입니다. `planner` 카테고리는
측정 구간이 필요 없으므로 기다리지 않습니다.

**진단 결과에 담기는 것.** 상태, 관련 설정(값, 단위, 적용 방법: 재시작·reload·`SET`,
값의 출처, 기본 내장값), 측정 구간에서 관측한 내용, 그리고 판단 기준:
`documented`(PostgreSQL 공식 문서의 규칙), `observed`(이번 실행에서 측정),
`heuristic`(경험칙). 주의가 필요한 결과에는 조치, 그 부작용(trade-off), 다음에
확인할 점도 들어 있습니다.

| 상태 | 의미 |
|--------|---------|
| `CRITICAL` | 문서에 명시된 심각한 위험이 있음 (예: `fsync=off`, XID 나이가 failsafe 나이를 넘음, 일반 연결 슬롯 고갈, 커밋이 동기 standby를 기다리는데 연결된 동기 standby가 없음) |
| `WARNING` | 구체적인 위험이나 문제가 관측됨 (예: 아카이빙 실패, `full_page_writes=off`, 계획보다 적은 병렬 워커 실행) |
| `REVIEW` | 자세히 볼 가치가 있음. 모든 경험칙 규칙은 여기까지만 올라감 |
| `OK` | 측정 구간에서 해당 점검으로 발견된 것이 없음 |
| `INFO` | 참고 정보 |
| `UNKNOWN` | 평가하지 못함: 조회 실패, 통계 초기화, 서버 재시작, 권한으로 가려진 데이터, 또는 해당 버전에 데이터가 없음 |

| 카테고리 | 설정 | 측정 항목 |
|----------|----------|--------------|
| `connections` | `max_connections`, `superuser_reserved_connections`, `reserved_connections` (16+), 타임아웃 | 두 샘플의 클라이언트 백엔드 수(백그라운드 프로세스 제외), 상태, 측정 구간 내내 idle in transaction인 세션, 초당 새 세션 수 (14+) |
| `memory` | `work_mem`, `hash_mem_multiplier`, `maintenance_work_mem`, `autovacuum_work_mem`, `temp_buffers`, `temp_file_limit`, `shared_buffers`, `huge_pages` | 측정 구간의 임시 파일 수와 바이트, autovacuum 워커당 메모리, `huge_pages_status` (17+); 임시 블록을 가장 많이 쓴 문장 |
| `cache` | `shared_buffers`, `effective_cache_size` | 적중률 `Δblks_hit / (Δblks_hit + Δblks_read) × 100`, `track_io_timing`이 켜져 있으면 블록당 읽기 시간; 공유 버퍼 밖에서 블록을 가장 많이 읽은 문장 |
| `wal` | `wal_buffers`, `wal_level`, `wal_compression`, `wal_writer_*`, `track_wal_io_timing` | 초당 WAL 바이트, 레코드와 full page image (14+), `wal_buffers_full` (14+), WAL 쓰기와 동기화 (14–17 `pg_stat_wal`, 18+ `pg_stat_io`); WAL을 가장 많이 만든 문장 |
| `checkpoint` | `checkpoint_timeout`, `checkpoint_completion_target`, `max_wal_size`, `min_wal_size`, `bgwriter_*` | 정시(timed)와 요청(requested) 체크포인트(standby에서는 restartpoint), 관측된 속도로 계산한 체크포인트 간격당 WAL, background writer 중단, 백엔드가 직접 쓴 버퍼와 fsync |
| `autovacuum` | `autovacuum`, `track_counts`, 워커, naptime, 임계값과 scale factor, cost limit과 delay, freeze 나이 | 두 샘플의 실행 중인 워커, dead tuple·insert (13+)·analyze 발동 조건을 넘은 테이블(테이블별 저장 옵션 포함), autovacuum이 꺼진 테이블, XID와 MultiXact 나이, 가장 오래된 xmin 보유자 |
| `planner` | 비용 상수, `effective_cache_size`, `default_statistics_target`, `enable_*`, `jit` | 기본 내장값과 다른 `enable_*` 설정, `random_page_cost < seq_page_cost`(서버 전체와 tablespace별), ANALYZE가 필요한 테이블, 순차 읽기가 가장 많은 테이블; 마지막 초기화 이후 JIT 시간이 가장 긴 문장 |
| `io` | `track_io_timing`, `effective_io_concurrency`, `maintenance_io_concurrency`, `io_method` 관련 설정 (18+) | 프로세스 유형별 읽기·쓰기 (16+ `pg_stat_io`; 12–15 `pg_stat_database`), tablespace별 I/O concurrency; 읽기 시간이 가장 긴 문장 |
| `parallelism` | `max_worker_processes`, `max_parallel_*`, `parallel_*_cost` | 상위 풀보다 큰 한도, 계획 대비 실제 실행된 워커 (18+); 계획보다 적은 워커로 실행된 문장 |
| `durability` | `fsync`, `full_page_writes`, `synchronous_commit`, `synchronous_standby_names`, `wal_level`, `archive_mode`, `data_checksums` | 연결된 동기 standby, 측정 구간의 아카이빙 성공과 실패 |

**수치의 원인이 된 문장 (`pg_stat_statements`).** 확장이 `database_name`에 설치되어
있으면, 위 표에서 "…문장"으로 끝나는 카테고리에 `statements` 진단 결과가 추가됩니다.
측정 구간에서 해당 지표가 가장 큰 상위 3개 문장(모든 데이터베이스 대상)을 호출 수,
실행 시간, 데이터베이스, 역할, 120자로 자른 정규화된 쿼리 문장과 함께 보여 줍니다.
측정 구간에 해당하는 문장이 없으면 마지막 `pg_stat_statements` 초기화 이후 목록이
이어서 나옵니다. `planner` 목록(JIT 시간)은 항상 누적값입니다. 세부 사항:

- 컬럼은 서버 버전이 아니라 설치된 확장 버전을 따릅니다. WAL은 1.8+(PostgreSQL 13),
  JIT은 1.10+(15), 병렬 워커는 1.12+(18)가 필요합니다. 더 오래된 버전이면 필요한
  버전을 알려 주는 `INFO` 결과가 나옵니다.
- 각 샘플에서는 쿼리 문장 없이 카운터만 읽고(`pg_stat_statements(false)`), 문장은
  나중에 목록에 오른 문장만 한 번 읽습니다. `password`, `connection`,
  `user mapping`, `dblink`, `host=` 같은 단어가 들어 있는 문장은 SQL 단계에서
  가려지므로 서버 밖으로 나가지 않습니다. 이 도구가 보낸 쿼리에는 그렇다는 표시가
  붙습니다.
- 측정 구간 중 전체 초기화(1.9부터 감지 가능)가 있으면 결과는 `UNKNOWN`입니다.
  구간 중 초기화되거나 밀려난(evicted) 항목은 제외하고 그 수를 세므로, 이때 합계는
  하한값입니다.
- `pg_read_all_stats`가 없으면 다른 역할의 항목에는 `queryid`가 없어 개수만 셉니다.
- 확장이 설치되지 않았거나, 설치됐지만 `shared_preload_libraries`에 없으면 헤더에
  한 번만 표시하며 부분 결과로 보지 않습니다. 도구는 확장을 설치, 업데이트,
  초기화하지 않습니다.

헤더에는 서버 버전, primary 또는 standby 여부, 연결한 역할의 `pg_read_all_stats`
보유 여부, 측정 구간, 상태별 개수, 결과가 **부분적(partial)**인지(그리고 어떤
점검인지), 해당 서버 버전에서 제공할 수 없는 점검, 측정 구간 중 바뀌거나 reload된
설정, 재시작을 기다리는 설정, 데이터베이스/역할별 재정의(이름만), 그리고
`pg_stat_statements` 사용 가능 여부가 나옵니다.

**제약 사항.**

- 아무것도 바꾸지 않습니다: `ALTER SYSTEM`, reload, 통계 초기화, 계측 설정 변경을
  하지 않습니다. 확장이 필요 없고 설치하지도 않으며, `pg_stat_statements`는 있을
  때만 사용합니다.
- 최적값을 계산하지 않습니다: 호스트·컨테이너 메모리, CPU 수, 스토리지 종류,
  워크로드 유형, 최대 동시 접속, 복구 요구 사항은 이 도구가 볼 수 없습니다. 이 값은
  모델이나 사용자가 제공해야 합니다.
- 짧은 측정 구간은 그 구간만 보여 줍니다. 10초 동안 체크포인트나 임시 파일이 없었다는
  것이 정상이라는 증거는 아닙니다. 통계는 활동보다 최대 약 1초(PostgreSQL 15 이전은
  500ms) 늦게 반영되고, 실행 중인 문장은 끝날 때 집계됩니다.
- 최대 동시 연결 수와 거부된 연결 수는 통계에 없으므로 추정하지 않습니다. 테이블
  통계(`n_dead_tup`, `reltuples`)는 추정값이며, dead tuple은 디스크상의 bloat를
  측정하지 않습니다. insert 발동 조건은 `n_ins_since_vacuum`을 쓰며, 이 값은 수동
  `VACUUM`으로도 초기화됩니다.
- 테이블 단위 점검은 `database_name`만 대상으로 합니다. 설정은 이 도구 자신의 연결
  기준이며, 데이터베이스나 역할별로 설정된 값은 다른 세션에서 다를 수 있으므로
  재정의로 따로 보고합니다.
- `pg_read_all_stats`가 없으면 다른 역할의 세션은 프로세스 유형과 상태가 보이지
  않습니다. 이때 연결 점검은 범위나 `UNKNOWN`을 보여 줍니다.
- 이 도구 자신의 짧은 연결(통계 출처마다 하나: 샘플당 최대 10개, 첫 샘플 전 최대
  2개, 두 번째 샘플 후 최대 7개)도 세션 수와 통계에 포함됩니다.
- `archive_command`, `archive_library`, `synchronous_standby_names`는 설정 여부만
  보고합니다.

요청 예시는 [사용 가이드](usage-guide.ko.md#-버전-인식-도구-자동-적응)에 있습니다.
