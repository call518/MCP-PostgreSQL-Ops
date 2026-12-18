[English](validation.md) | **Korean**

# 검증 기록

이 저장소에서 실제로 실행한 점검 기록입니다. 각 항목에 무엇을 검증했고 무엇을
검증하지 않았는지 적습니다.

## 2026-12-18: Advisor의 pg_stat_statements 사용, insert 트리거, 테이블스페이스 (로컬 테스트)

- **기준 커밋**: `5e81c02`, 아래 항목의 커밋되지 않은 변경과 이번 변경 포함
- **환경**: 아래 항목과 같음. 실행 전에 세 compose 파일 모두 `down -v`와
  `up -d --wait`로 스택을 다시 만듦
- **테스트 대상 변경**:
  - `get_configuration_advisor`는 `database_name`에 `pg_stat_statements`가
    설치되어 있으면 측정 구간의 statement별 증분으로 memory, cache, wal, io,
    parallelism 수치 뒤의 statement를 나열합니다(planner: 리셋 이후 JIT 시간).
    설치되지 않았거나 preload 되지 않았으면 헤더에 그렇다고 적으며, 부분 결과로
    취급하지 않습니다.
  - insert 기반 autovacuum 트리거(PostgreSQL 13+, PostgreSQL 18은 unfrozen 비율을
    쓰는 공식)와 테이블스페이스별 cost, I/O concurrency 재정의를 평가합니다.
  - 쿼리를 작성하기 전에 스택에서 확인한 것: 확장 버전 1.7(PostgreSQL 12)부터
    1.12(18)까지와 각 컬럼; `pg_stat_statements(false)`는 1.7–1.12에서 동작;
    `pg_read_all_stats`가 없는 역할은 다른 역할의 항목을 `queryid`가 NULL인 채로
    봄; 설치되었지만 preload 되지 않은 확장은
    `pg_stat_statements must be loaded via shared_preload_libraries`를 발생시킴
    (preload 없는 임시 PostgreSQL 16 컨테이너); 마스킹 패턴이 PostgreSQL 정규식에서
    `PASSWORD`, `CONNECTION`, `USER MAPPING`, `dblink`, `pwd`에 일치함;
    `relallfrozen`은 18에만 있음.
  - 서버 instructions: advisor는 pg_stat_statements 없이도 실행되며 누적값에
    "since reset"을 붙임(3,580자).

명령과 결과:

```bash
uv run pytest tests --ignore=tests/test_tools_integration.py -q
# 432 passed in 3.33s (기존 404 + 신규 28)
uv run pytest tests/test_tools_integration.py -q -k "ConfigurationAdvisor or configuration_advisor"
# 187 passed, 2 skipped in 309.23s (건너뜀: 12와 13의 statement 리셋 테스트)
uv run pytest -q
# 2432 passed, 37 skipped in 562.49s (기존과 같은 35개 건너뜀 + 위의 2개)
```

검증하지 않은 것:

- 실제 데이터로 statement별 JIT 시간과 parallel worker 부족(스택에서 JIT를 쓰거나
  worker를 못 받은 statement가 없었음; 단위 테스트만).
- 측정 구간 중 밀려난 statement(단위 테스트만).
- CI 통합 작업, 관리형 서비스, lint(`ruff` 미설치).

## 2026-12-18: 새 도구 `get_configuration_advisor` (로컬 테스트)

- **기준 커밋**: `5e81c02`, 아래의 커밋되지 않은 변경 포함
- **환경**: `uv`로 Python 3.12.11, 2026-12-13 항목의 테스트 스택(PostgreSQL 12–18
  각각에 PgBouncer, Pgpool-II, ProxySQL, standby), 실행 전에
  `docker compose ... up -d --wait`로 시작
- **테스트 대상 변경**:
  - 새 모듈 `config_advisor.py`와 도구 `get_configuration_advisor`
    (`category`, `interval_seconds` 1–60, `database_name`): 별도의 READ ONLY
    트랜잭션에서 설정과 통계를 두 번 샘플링, 소스별 카운터 증분, 카테고리별 규칙과
    상태, 근거.
  - 규칙을 작성하기 전에 스택에서 확인한 것: `pg_read_all_stats`가 없는 역할은
    다른 역할 세션의 `backend_type`과 `state`를 NULL로 봄; 그런 역할도
    `pg_control_system()`을 읽을 수 있음; `wal_buffers`는 `boot_val` -1과 함께
    계산된 값(512 × 8kB)을 보여 줌; PostgreSQL 16 standby에서는 restartpoint가
    `checkpoints_req`를, 17에서는 `restartpoints_req`와 `restartpoints_done`을
    증가시킴.
  - 개발 중 수정: `lock_timeout`이 도구 자신의 `SET LOCAL` 값을 보여 줌(이제
    세션 시작 값); `wal` 카테고리만 지정하면 PostgreSQL 12–13에서 샘플링하지
    않음; 데이터베이스별 `enable_*` 재정의가 나열되지 않음.
  - 서버 instructions: 누적 통계 규칙에 advisor를 예외로 명시(3,465자).
  - 새 단위 테스트 파일 `tests/test_configuration_advisor.py`(116개)와 advisor
    통합 테스트(168회 실행).

명령과 결과:

```bash
uv run pytest tests --ignore=tests/test_tools_integration.py -q
# 404 passed in 2.46s (기존 288 + 신규 116)
uv run pytest -q
# 2385 passed, 35 skipped in 559.36s (신규 284개; 건너뜀은 기존과 같음)
```

검증하지 않은 것:

- 이 변경을 포함한 CI 통합 작업.
- 실제 서버에서 측정 구간 중 서버 재시작과 서버 전환(가짜 샘플을 쓰는 단위
  테스트만).
- synchronous standby, 아카이빙 실패, `fsync=off`, wraparound age 데이터가 있는
  서버(단위 테스트만).
- 관리형 서비스(RDS, Aurora, Cloud SQL, Azure).
- Lint(프로젝트 환경에 `ruff` 미설치).

## 2026-12-14: 쿼리를 READ ONLY 트랜잭션에서 실행 (로컬 테스트)

- **기준 커밋**: `26359f4`, 아래의 커밋되지 않은 변경 포함
- **환경**: `uv`로 Python 3.12.11, Docker Compose v5.8.1, 2026-12-13 항목의
  테스트 스택(PostgreSQL 12–18 각각에 PgBouncer, Pgpool-II, ProxySQL, standby)
- **테스트 대상 변경**:
  - `execute_query`가 각 트랜잭션을 `BEGIN` 대신 `BEGIN READ ONLY`로 열어 서버가
    쓰기를 거부합니다. 전에는 미리 정의된 SQL로만 읽기 전용을 지켰습니다.
    `default_transaction_read_only`가 아니라 트랜잭션마다 설정하는 이유는
    PgBouncer가 알 수 없는 startup 파라미터를 거부하고, 세션 설정은 transaction
    pooling에서 다른 클라이언트로 새기 때문입니다.
  - 모든 버전의 primary와 각 pooler에 대한 새 통합 테스트
    `test_queries_run_read_only`: 쿼리의 트랜잭션이 읽기 전용이고,
    `CREATE TEMP TABLE`이 `ReadOnlySQLTransactionError`로 실패하며, 새 연결은
    여전히 `transaction_read_only = off`를 보여 줌.
  - 서버 instructions, README, 단위 테스트 기대값 갱신.

명령과 결과:

```bash
uv run pytest tests --ignore=tests/test_tools_integration.py -q
# 288 passed in 2.62s
uv run pytest -q
# 2101 passed, 35 skipped in 309.35s (신규 28개, 건너뜀 없음; 건너뜀은 기존과 같음)
# 이후: 남은 테스트 컨테이너 없음
```

검증하지 않은 것:

- 이 변경을 포함한 CI 통합 작업.
- 테스트 스택에 설치하지 않는 `pg_stat_monitor`.
- Lint(프로젝트 환경에 `ruff` 미설치).

## 2026-12-13: 모든 PostgreSQL 버전에 pooler와 standby; 버전 조건을 카탈로그와 대조 (로컬 테스트)

- **기준 커밋**: `6eb8262`, 아래의 커밋되지 않은 변경 포함
- **환경**: `uv`로 Python 3.12.11, Docker Compose v5.8.1, 이미지
  `postgres:{12..18}-alpine`, `alpine:3.22`의 PgBouncer 1.24.0과 Pgpool-II 4.6.8,
  `proxysql/proxysql:3.0.13`
- **테스트 대상 변경**:
  - pooler와 standby 테스트는 PostgreSQL 18에서만 실행되었습니다. 이제 모든
    버전에 PgBouncer(호스트 포트 64NN), Pgpool-II(99NN), ProxySQL(61NN), streaming
    standby(55NN)가 있어 PG 12–18과 함께 35개 컨테이너입니다. pooler 설정은
    backend 서비스 이름을 채워 넣는 템플릿입니다.
  - primary는 이미지가 다른 원격 연결에 쓰는 인증 방식(PostgreSQL 13까지 md5,
    14부터 scram-sha-256)으로 복제를 허용합니다. 모두 `scram-sha-256`으로 하면
    PostgreSQL 12 standby가 실패했습니다:
    `password authentication failed for user "postgres"`.
  - 버전 조건 수정. 모든 `PostgreSQLVersion` 속성을 PostgreSQL 12–18의 카탈로그와
    비교했습니다(속성 16개 × 버전 7개; `pg_stat_statements` 컬럼 속성은 확장 버전을
    따르므로 제외). 두 개가 맞지 않았습니다: `has_enhanced_wal_receiver`
    (`written_lsn`, `flushed_lsn`)와 `has_parallel_leader_tracking`(`leader_pid`)이
    16+와 14+였지만 컬럼은 13부터 있습니다. 그래서 PostgreSQL 13–15 standby의 WAL
    receiver는 두 LSN을 `None`으로 보여 주었습니다. PostgreSQL 12는 이제
    `received_lsn`을 `flushed_lsn`으로 보여 줍니다.
  - 새 테스트: 각 버전의 카탈로그에 대한 모든 조건, 각 standby의 WAL receiver LSN,
    standby를 나열하는 primary, 버전별 WAL receiver 쿼리(단위).
  - `TestRunningVacuumProgress`는 쿼리 텍스트에 이미 들어 있는 테이블 이름이
    나타날 때까지만 기다렸습니다. 이제 progress 행을 기다립니다. CI의
    PostgreSQL 12에서 한 번 실패했습니다(`target_table: not started`).

명령과 결과:

```bash
uv run pytest -q
# 2073 passed, 35 skipped in 302.05s (건너뜀: 오래된 버전에서 PG 17+/18+ 전용 테스트)
# 이후: 남은 테스트 컨테이너와 네트워크 없음
uv run pytest tests/test_tools_integration.py -q -k TestRunningVacuumProgress   # 10회
# 매번 7 passed (70회 실행)
```

검증하지 않은 것:

- 이 변경을 포함한 CI 통합 작업(`docker-compose.test.yml`만 시작하므로 pooler와
  standby 테스트는 그곳에서 건너뛸 것으로 예상).
- 테스트 스택에 설치하지 않는 `pg_stat_monitor`. 그 쿼리는 확장 버전이 아니라
  서버 버전으로 `total_exec_time`이나 `total_time`을 고릅니다(이 변경의 보고 참고).
- Lint(프로젝트 환경에 `ruff` 미설치).

## 2026-12-13: `uv run pytest` 한 번으로 pooler와 standby 테스트 실행 (로컬 테스트)

- **기준 커밋**: `6641ac4`, 아래의 커밋되지 않은 변경 포함
- **환경**: 다음 항목과 같음; Docker Compose v5.8.1
- **테스트 대상 변경** (테스트와 테스트 스택만; 서버 코드 변경 없음):
  - 새 `tests/docker/docker-compose.standby.yml`: `pg18-standby`(`pg_basebackup`으로
    만든 `pg18`의 streaming replica, 같은 preload 설정)와 복제 연결을 허용하는
    `pg18` init 스크립트. 호스트 포트: standby 5428, `docker-compose.pooler.yml`의
    PgBouncer 6418, Pgpool-II 9918, ProxySQL 6138.
  - `tests/conftest.py`가 세 compose 파일을 시작하고 제거합니다
    (`up -d --wait`, `down -v`). 시작에 실패해도 정리합니다.
  - `docker-compose.test.yml`이 Compose 프로젝트 이름을
    `test-mcp-postgresql-ops`로 설정합니다(전에는 폴더 이름 `docker`).
  - pooler와 standby 테스트를 `tests/test_poolers.py`와
    `tests/test_wal_status_standby.py`에서 `tests/test_tools_integration.py`로 옮겨,
    단위 테스트 명령(`--ignore=tests/test_tools_integration.py`, CI와 같음)에 Docker가
    필요 없습니다. 모든 도구가 standby에서도 실행됩니다. 각 서비스는 포트에 접근할
    수 없으면 건너뜁니다. `MCP_TEST_STANDBY_PORT`와 `MCP_TEST_PRIMARY_PORT`로 여전히
    standby 테스트를 다른 서버로 지정할 수 있습니다.

명령과 결과:

```bash
uv run pytest -v
# 986 passed, 35 skipped in 130.00s (건너뜀: 오래된 버전에서 PG 17+/18+ 전용 테스트)
# 실행 중: 컨테이너 test-mcp-postgresql-ops-<service>-1,
#   네트워크 test-mcp-postgresql-ops_default
# 이후: 남은 테스트 컨테이너와 네트워크 없음; 빌드한 이미지
#   test-mcp-postgresql-ops-pgbouncer와 -pgpool은 다음 실행을 위해 유지
uv run pytest tests --ignore=tests/test_tools_integration.py -q
# 281 passed
```

`test_tool_works_through_pooler_and_on_standby`의 148회 실행(도구 37개 × pooler 3개와
standby)과 모든 `TestPoolers`, `TestStandby` 테스트가 통과했습니다.

검증하지 않은 것:

- CI 통합 작업. `docker-compose.test.yml`만 시작하므로 pooler와 standby 테스트는
  그곳에서 건너뛸 것으로 예상(포트 접근 불가).
- Lint(프로젝트 환경에 `ruff` 미설치).

## 2026-12-13: PgBouncer, Pgpool-II, ProxySQL을 거친 도구 (로컬 테스트)

- **기준 커밋**: `0c3f86a`, 아래의 커밋되지 않은 변경 포함
- **환경**: `uv`로 Python 3.12.11, asyncpg 0.30.0, Docker 이미지
  `postgres:18-alpine`(18.6); `alpine:3.22`에서 Alpine 패키지 `pgbouncer`
  1.24.0-r0와 `pgpool` 4.6.8-r0로 빌드한 PgBouncer와 Pgpool-II; ProxySQL 이미지
  `proxysql/proxysql:3.0.13`(3.0.13-613-ge49994f)
- **테스트 대상 변경** (테스트와 테스트 스택만; 서버 코드 변경 없음):
  - `tests/docker/docker-compose.pooler.yml`과 `tests/docker/pooler/`: `pg18` 서비스
    앞의 PgBouncer(`pool_mode = transaction`, 포트 6432, SCRAM-SHA-256),
    Pgpool-II(connection cache를 쓰는 raw 모드, 포트 9999, SCRAM-SHA-256),
    ProxySQL(hostgroup 하나, backend monitor 꺼짐, 포트 6133).
  - `tests/test_poolers.py`: 필수 인자를 넣은 모든 등록 도구, 같은 pooler의 다른
    클라이언트가 ACCESS EXCLUSIVE로 잡은 테이블, 도구 호출 뒤 새 클라이언트의
    `SHOW lock_timeout`. 각 pooler는 `MCP_TEST_PGBOUNCER_PORT`,
    `MCP_TEST_PGPOOL_PORT`, `MCP_TEST_PROXYSQL_PORT`가 설정되지 않으면 건너뜁니다.

명령과 결과:

```bash
docker compose -f tests/docker/docker-compose.test.yml \
  -f tests/docker/docker-compose.pooler.yml up -d --wait \
  pg18 pgbouncer pgpool proxysql
MCP_TEST_PGBOUNCER_PORT=6432 MCP_TEST_PGPOOL_PORT=9999 MCP_TEST_PROXYSQL_PORT=6133 \
  uv run pytest tests/test_poolers.py -q
# 120 passed
uv run pytest tests --ignore=tests/test_tools_integration.py -q
# 281 passed, 122 skipped (그중 120개는 변수 없이 실행한 test_poolers.py)
```

각 pooler를 거쳐 관찰한 것:

| 점검 | PgBouncer (transaction) | Pgpool-II (raw) | ProxySQL |
|---|---|---|---|
| 도구 37개 전부 | 예상된 `pg_stat_monitor` 미설치 외에는 오류 결과 없음 | 같음 | 같음 |
| 락이 걸린 테이블에서 `get_table_size_info` | 추정치와 함께 `locked`, 2초 미만 | 같음 | 같음 |
| 락이 걸린 테이블에서 `get_table_schema_info` | 2초 대기 두 번 뒤 `LockWaitTimeoutError` | 같음 | 같음 |
| startup 파라미터로 준 `lock_timeout` | 거부: `unsupported startup parameter: lock_timeout` | 허용 | 허용, 그러나 `SHOW lock_timeout`은 `0` 반환 |
| 도구 호출 뒤 이후 클라이언트의 `SHOW lock_timeout` | `0` | `0` | `0` |
| 클라이언트 하나가 세션에서 `SET lock_timeout` | 이후 클라이언트 8개 중 8개가 `2s`로 봄 | 연결 해제 시 `DISCARD ALL`로 리셋 | 다른 클라이언트에 보이지 않음; 재사용될 때 서버 연결은 다시 `0` |

마지막 두 행이 `SET LOCAL`이 필요한 이유입니다. startup 파라미터는 PgBouncer가
거부하고 ProxySQL이 버리며, PgBouncer transaction pooling에서는 세션 설정이 서버
연결에 남아 다른 클라이언트에 닿습니다. 이전 항목의 "pooler는 알 수 없는 startup
파라미터를 거부한다"는 메모는 PgBouncer에만 해당합니다. 각 쿼리 전에 세션 `SET`을
추가하는 변형은 `test_lock_timeout_does_not_reach_other_clients[pgbouncer]`를
실패시킵니다(`'2s' == '0'`). 위 행에서 보듯 Pgpool-II 경우는 그 변형에서도
통과합니다.

ProxySQL은 `select pg_backend_pid()`로 시작하는 쿼리에 직접 응답하며, 그 값은
asyncpg가 디코딩할 수 없습니다(`insufficient data in buffer`). 그런 쿼리에 컬럼이 더
있으면 행에 컬럼이 하나뿐입니다(`ProtocolError`). 쿼리의 다른 위치에 있는
`pg_backend_pid()`는 PostgreSQL에 도달해 실제 backend PID를 반환합니다. 서버의
쿼리는 이를 `WHERE` 절과 서브쿼리에서만 사용합니다.

검증하지 않은 것:

- PgBouncer session·statement pooling, 로드 밸런싱을 쓰는 Pgpool-II
  streaming-replication 모드, ProxySQL query rule, 읽기/쓰기 분리, backend monitor,
  RDS Proxy, 그 밖의 pooler.
- CI의 pooler 테스트(CI 명령은 이 테스트를 건너뜀).
- Lint(프로젝트 환경에 `ruff` 미설치).

## 2026-12-13: PostgreSQL 18 리뷰 수정: 락 안전 크기, 확장 버전, 관계 (로컬 테스트)

- **기준 커밋**: `a260ad2`, 아래의 커밋되지 않은 변경 포함
- **환경**: `uv`로 Python 3.12.11, FastMCP 3.4.10, asyncpg 0.30.0, Docker 이미지
  `postgres:{12..18}-alpine`(12.22, 13.23, 14.24, 15.19, 16.15, 17.11, 18.6)
- **테스트 대상 변경**:
  - 모든 쿼리를 `SET LOCAL lock_timeout = '2s'`를 건 트랜잭션에서 실행합니다. 락
    타임아웃은 한 번 재시도한 뒤 `LockWaitTimeoutError`로 보고합니다.
  - 테이블 크기를 OID로 가져오고(`schema||'.'||name` regclass 캐스트 없음),
    (테이블, 그 TOAST 테이블, 인덱스에 대한) ACCESS EXCLUSIVE 락이 잡혀 있거나 대기
    중인 테이블은 건너뜁니다(`locked`). 모든 테이블 크기 옆에 `pg_class.relpages`
    추정치가 있습니다.
  - `pg_stat_statements` 컬럼은 조회하는 데이터베이스에 설치된 확장 버전을
    따릅니다. 확장 검사는 `database_name`을 사용하고 쿼리 오류를 그대로 던집니다.
  - `get_running_vacuum_operations`가 `pg_stat_progress_*` 뷰를 읽습니다.
  - `get_table_relationships`: `relationship_type`이 섹션을 거르고, 상속은 실제
    부모를 표시하며, FK 행은 `NOT ENFORCED`/`NOT VALID`를 표시합니다.
    `get_table_schema_info`도 제약 조건을 같은 방식으로 표시합니다.
  - 통합 테스트는 `Error` 결과와 실패한 섹션에서 실패합니다.
  - `server_instructions.md`: 측정/추정/`locked` 크기에 대한 규칙 하나(3,186자).

| 명령 | 결과 |
|---|---|
| `uv run pytest tests --ignore=tests/test_tools_integration.py` | 281 passed, 2 skipped / 283 (건너뜀: standby 포트 미설정) |
| `uv run pytest` (단위 + 통합, PostgreSQL 12-18) | 827 passed, 37 skipped / 864 (건너뜀: PG 17+/18+ 버전 조건과 standby 포트) |

새 테스트 범위:

- `tests/test_execute_query_lock_timeout.py`: 각 쿼리를 감싸는
  `BEGIN; SET LOCAL lock_timeout`과 `COMMIT`, 락 타임아웃 뒤 한 번 재시도, 두 번째
  뒤 오류, 다른 오류는 재시도 없음, 롤백 실패가 쿼리 오류를 가리지 않음, 확장
  검사는 대상 데이터베이스를 사용하고 오류를 던짐.
- `tests/test_relationship_type_filter.py`: 각 `relationship_type`이 해당 섹션을
  유지; 알 수 없는 값은 쿼리 없이 오류.
- `tests/test_version_compat.py`: 확장 버전 1.7-1.12별 컬럼(PostgreSQL 18 서버의
  1.11 포함)과 확장이 없는 경우.
- `tests/test_quote_relation_names.py`: `mcp_main.py`가 relation 크기 함수를 직접
  호출하지 않고, 조립한 이름을 `regclass`로 캐스트하지 않음.
- `tests/test_tools_integration.py` (PostgreSQL 12-18): ACCESS EXCLUSIVE로 락을 건
  테이블, ACCESS EXCLUSIVE 요청이 대기 중인 테이블, 인덱스만 락이 걸린 테이블(열린
  트랜잭션의 `REINDEX INDEX`)이 `locked`로 표시되고 합계에 세어지며, 크기 도구 8개가
  15초 안에 응답함; 락이 걸린 테이블의 `get_table_schema_info`는 멈추지 않고 락
  오류로 실패함; 측정 크기와 추정 크기가 `pg_relation_size`/`pg_indexes_size`/
  `pg_total_relation_size`와 `relpages * block_size`에 일치함; 스키마에 `USAGE`가
  없는 `pg_monitor` 역할로 도구 10개; 상속 부모, `NOT VALID`(모든 버전)와
  `NOT ENFORCED`(PG 18) 제약 조건; 실행 중인 VACUUM이 테이블과 phase를 보여 줌;
  오래된 확장 버전의 `pg_stat_statements`와 조회한 데이터베이스에 없는 경우.

부하 점검(PostgreSQL 17.11, 테이블 3,000개와 인덱스 6,000개가 있는 데이터베이스;
같은 호스트에서 5회 호출의 중앙값):

| 도구 | `a260ad2` | 변경 후 | 변경 후, 테이블 2개 락 |
|---|---|---|---|
| `get_table_list` | 1225.6 ms | 1219.8 ms | 1225.3 ms |
| `get_table_size_info` | 1290.5 ms | 1452.5 ms | 1642.2 ms |
| `get_database_schema_info` | 1350.3 ms | 1334.3 ms | 1390.8 ms |
| `get_table_bloat_analysis` | 115.5 ms | 116.5 ms | 133.8 ms |
| `get_autovacuum_status` | 105.3 ms | 110.7 ms | 144.8 ms |

테이블에 락이 걸려 있으면 `a260ad2`는 락이 풀릴 때까지 기다립니다.

`a260ad2` 소스(`git archive`; PostgreSQL 12와 18; 그곳에서 수집할 수 없는
`test_release.py`, `test_changelog.py`, `test_execute_query_lock_timeout.py` 제외)에
대한 새 테스트: 96 failed, 281 passed, 7 skipped. 실패는 결함을 재현합니다: 락이
걸린 테이블에서 15초 뒤에도 기다리는 도구 호출 44개, `pg_monitor` 역할의
`permission denied for schema`, PostgreSQL 18의 확장 1.11에서
`column "parallel_workers_to_launch" does not exist`, 상속 부모, 무시된
`relationship_type`, 없는 제약 조건 상태와 `*_estimated` 컬럼.
`test_version_compat.py`의 쿼리 테스트는 단언 때문이 아니라 mock 할
`get_extension_version`이 그곳에 없어서만 실패합니다.

검증하지 않은 것:

- PgBouncer, RDS Proxy, 그 밖의 pooler를 거친 동작(`SET LOCAL`을 고른 이유는
  pooler가 알 수 없는 startup 파라미터를 거부하기 때문).
- standby 서버(standby 테스트는 건너뜀).
- Lint(프로젝트 환경에 `ruff` 미설치).
- 실제 MCP 클라이언트에서의 동작.

## 2026-12-06: 버전 감지 실패를 캐시하지 않음 (로컬 테스트)

- **기준 커밋**: `07482bd`, 아래의 커밋되지 않은 stateless streamable-http 변경과
  이번 변경 포함
- **테스트 대상 변경**: `get_postgresql_version()`은 `SELECT version()`이 실패하거나
  결과를 파싱할 수 없으면 `RuntimeError`를 던지고 아무것도 캐시하지 않습니다.
  전에는 감지한 것처럼 `12.0.0`을 캐시해서, 프로세스를 재시작할 때까지 도구가
  "not available on PostgreSQL 12.0.0"을 보고했습니다.

| 명령 | 결과 |
|---|---|
| `uv run pytest tests --ignore=tests/test_tools_integration.py` | 219 passed / 219 |

새 테스트 범위(`tests/test_version_compat.py`,
`TestGetPostgresqlVersionDetection`): 버전 문자열 세 개의 파싱과 캐시; 쿼리 오류,
행 없음, null 버전, 파싱할 수 없는 버전은 각각 캐시 없이 예외를 던지고, 다음 호출이
버전을 다시 감지함.

검증하지 않은 것:

- 새 테스트가 이전 코드에서 실패하는지(실행하지 않음).
- 실제로 접근할 수 없는 서버나 PostgreSQL이 아닌 서버에 대한 도구 출력, 그리고
  PostgreSQL 12-18 통합 테스트를 포함한 `uv run pytest`.

## 2026-12-06: Stateless streamable-http (로컬 테스트)

- **기준 커밋**: `07482bd`, `streamable-http`에서 `mcp.run()`에
  `stateless_http=True`를 넘기는 커밋되지 않은 변경 포함
- **환경**: `uv`로 Python 3.12.11, FastMCP 3.4.10, mcp 1.30.0(지원 프로토콜 버전
  `2025-11-25`까지), httpx 0.28.1

| 명령 | 결과 |
|---|---|
| `uv run pytest tests --ignore=tests/test_tools_integration.py` (변경 전) | 210 passed / 210 |
| `uv run pytest tests --ignore=tests/test_tools_integration.py` (변경 후) | 212 passed / 212 |

새 테스트 범위(`tests/test_transport_run.py`): `main()`이 `streamable-http`에서는
`stateless_http=True`로, stdio에서는 `transport="stdio"`만으로 `mcp.run()`을 호출함.

HTTP 비교: `httpx.ASGITransport`로 프로세스 안에서 구동한 `mcp.http_app()`,
`protocolVersion` `2025-06-18`의 raw JSON-RPC. PostgreSQL 연결은 하지 않음.

| 점검 | `stateless_http=False` | `stateless_http=True` |
|---|---|---|
| `initialize` | 200, `mcp-session-id` 발급 | 200, `mcp-session-id` 없음 |
| 세션 ID 없는 `tools/list` | 400 `Missing session ID` | 200, 도구 목록 |
| 알 수 없는 세션 ID의 `tools/list` | 404 `Session not found` | 200, 도구 목록 |
| `GET /mcp` | 400 `Missing session ID` | 405 |
| `DELETE /mcp` | 400 `Missing session ID` | 405 |
| 같은 앱에 대한 `fastmcp.Client` | 프로토콜 `2025-11-25`, 도구 37개 | 프로토콜 `2025-11-25`, 도구 37개 |

검증하지 않은 것:

- MCPO 프록시, OpenWebUI, 그 밖의 MCP 클라이언트가 연결된 상태에서 실제 서버
  재시작.
- Docker Compose 스택. 이미지는 의존성만 설치하고 `./src`는 실행 시 마운트되므로,
  변경을 반영하려면 다시 빌드할 필요 없이 컨테이너만 재시작하면 됨.
- PostgreSQL 12-18 통합 테스트를 포함한 `uv run pytest`.
- Lint(프로젝트 환경에 `ruff` 미설치).

## 2026-11-13: 서버 instructions가 prompt template을 대체 (로컬 테스트)

- **기준 커밋**: `17cee21`, `prompt_template.md`를 제거하고
  `server_instructions.md`를 추가하는 커밋되지 않은 변경 포함
- **환경**: `uv`로 Python 3.12, FastMCP 3.4.10, PostgreSQL 12-18 통합 컨테이너용
  Docker
- **테스트 대상 변경**: 서버가 `server_instructions.md`를
  `FastMCP(instructions=...)`에 넘김; `prompt_template_full`,
  `prompt_template_headings`, `prompt_template_section` prompt와
  `get_prompt_template` 도구 제거

| 명령 | 결과 |
|---|---|
| `uv run pytest tests --ignore=tests/test_tools_integration.py` | 210 passed / 210 |
| `uv run pytest` (단위 + 통합, PostgreSQL 12-18) | 546 passed, 35 skipped / 581 (건너뜀은 모두 PG 17+/18+ 버전 조건) |

새 테스트 범위(`tests/test_server_instructions.py`):

- instructions가 비어 있지 않고 최대 4,096자.
- 프로세스 안의 `fastmcp.Client`가 `initialize_result.instructions`로
  instructions를 받고, `list_prompts()`는 빈 목록을 반환. FastMCP 3.4.10에는
  discover 모드가 없어서 initialize 경로만 테스트함.

검증하지 않은 것:

- 실제 MCP 클라이언트(Claude Code, Claude Desktop, OpenWebUI)에서의 동작.
- `server_instructions.md`가 Git에 추적된 뒤 빌드한 wheel이나 mcpb 패키지.
  setuptools-scm은 추적되는 파일만 패키징하므로, 빌드한 패키지에서 서버가 시작하려면
  이 파일이 커밋되어 있어야 함.
