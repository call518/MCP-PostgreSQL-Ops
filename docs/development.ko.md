[English](development.md) | **Korean**

# 개발 가이드

체크아웃한 소스에서 서버를 실행하고, 테스트를 실행하고, 도구를 추가하는 방법입니다.
기여 규칙(도구 규칙, 문서, pull request)은 [CONTRIBUTING.ko.md](../CONTRIBUTING.ko.md)에
있습니다.

## 테스트와 개발

```bash
# 개발용으로 clone하고 설정
git clone https://github.com/call518/MCP-PostgreSQL-Ops.git
cd MCP-PostgreSQL-Ops
uv sync --extra dev   # 테스트와 pre-commit 의존성 포함

# 직접 실행 방법. 서버는 환경 변수만 읽습니다;
# uv에서는 --env-file로 .env에서 불러옵니다.
# 1. uv run 사용 (개발에 권장)
uv run --env-file .env mcp-postgresql-ops --log-level DEBUG

# 2. 모듈 실행 (PYTHONPATH 필요)
PYTHONPATH=src python -m mcp_postgresql_ops --log-level DEBUG

# 3. 설치 후
mcp-postgresql-ops --log-level DEBUG

# 버전 호환성 테스트 (여러 PostgreSQL 버전 필요)
# .env의 POSTGRES_HOST를 다른 버전을 가리키도록 수정
```

## 테스트 실행

테스트 스위트는 두 가지입니다:

- **통합 테스트** (`tests/test_tools_integration.py`)는 실제 PostgreSQL 서버에 대해 도구를 호출하며 Docker가 필요합니다.
- **단위 테스트** (나머지 모든 `tests/test_*.py`)는 mock이나 fake로 버전 로직, 생성된 SQL, 출력 형식, 서버 설정, 릴리스 스크립트를 검사합니다. Docker나 PostgreSQL이 필요 없습니다.

| 파일 | 스위트 | 검사 내용 |
|------|-------|----------------|
| `test_tools_integration.py` | 통합 | PostgreSQL 12–18에서 모든 도구: 핵심 도구, 버전 제한 도구와 버전별 컬럼, 각 버전 카탈로그에 대한 버전 조건, 스키마 범위로 제한된 외래 키, 다른 세션이 락을 잡은 테이블의 크기(대기 없이 추정치와 함께 `locked`), 측정 크기와 추정 크기를 카탈로그와 비교, 스키마 접근 권한이 없는 `pg_monitor` 역할, 상속과 제약 조건 상태(`NOT VALID`, `NOT ENFORCED`), 실행 중인 VACUUM 진행 상황, 데이터베이스별 확장 버전에 따른 `pg_stat_statements`, 그리고 카테고리별 `get_configuration_advisor`(측정 구간 중 임시 파일과 idle 트랜잭션, 측정 구간 중 통계 리셋과 설정 reload, 마스킹된 설정, 데이터베이스별 재정의와 테이블별 autovacuum 설정, insert 기반 트리거, 테이블스페이스별 비용, `track_io_timing` 꺼짐, `pg_read_all_stats`가 없는 역할, `pg_stat_statements`: 측정 구간에 귀속된 statement, 마스킹된 텍스트, 측정 구간 중 리셋, 확장이 없는 데이터베이스). 각 버전마다 추가로: PgBouncer, Pgpool-II, ProxySQL을 거친 경우와 streaming standby에서의 모든 도구, 각 pooler를 거친 락 처리와 `lock_timeout` 격리, primary와 각 pooler를 거쳐 다른 클라이언트에 영향 없이 `READ ONLY` 트랜잭션이 거부하는 쓰기, primary와 각 pooler, standby에서의 `application_name`과 `statement_timeout`, standby와 primary의 `get_wal_status`, 복제 쌍의 WAL receiver와 sender 상태, standby에서의 `get_configuration_advisor` |
| `test_configuration_advisor.py` | 단위 | `get_configuration_advisor`: 도구 스키마와 인자 검증, 설정 단위와 특수 값, 측정 시간 동안의 증분과 비율, hit ratio와 0인 분모, 측정 구간 중 재시작·서버 변경·통계 리셋·설정 변경, 실패한 소스, PostgreSQL 버전별과 `pg_stat_statements` 버전별 SQL, statement 증분(새 항목, 리셋된 항목, 밀려난 항목, 숨겨진 항목, 리셋 이후 누적값으로 대체), insert 기반 트리거, 테이블스페이스별 설정, 상태 규칙, 숨겨진 세션, 꺼진 timing, 읽기 전용 SQL, 마스킹된 설정, 대기 중 쿼리 없음 |
| `test_version_compat.py` | 단위 | PostgreSQL 12–18의 버전 속성과 비교, 버전 감지(실패는 캐시하지 않고 예외로 전달), 버전 인식 SQL, 확장 버전에 따라 고른 `pg_stat_statements` 컬럼 |
| `test_execute_query_lock_timeout.py` | 단위 | 모든 쿼리가 `SET LOCAL lock_timeout`을 건 `READ ONLY` 트랜잭션에서 실행됨; 락 타임아웃은 한 번 재시도한 뒤 예외로 전달; 다른 오류는 재시도하지 않음; 확장 검사는 대상 데이터베이스를 사용 |
| `test_connection_settings.py` | 단위 | 시작 파라미터는 `application_name`뿐임; `POSTGRES_STATEMENT_TIMEOUT`을 검증하고 트랜잭션에서 `SET LOCAL`로 설정하며, 취소된 쿼리는 재시도하지 않음 |
| `test_quote_relation_names.py` | 단위 | 테이블 크기는 락 인식 헬퍼를 통해 OID로 가져오며, 따옴표 없는 이름이나 이름→`regclass` 캐스트를 쓰지 않음 |
| `test_relationship_type_filter.py` | 단위 | `get_table_relationships`는 `relationship_type`의 섹션만 보여 주고, 알 수 없는 값은 쿼리 없이 거부 |
| `test_constraint_info_schema_join.py` | 단위 | `get_table_schema_info`의 제약 조건과 컬럼 키 쿼리가 요청한 테이블로 범위가 제한됨 |
| `test_table_schema_info_namespace_join.py` | 단위 | `get_table_schema_info`의 테이블과 인덱스 쿼리가 스키마 기준으로 `pg_class`를 조인 |
| `test_bgwriter_null_columns.py` | 단위 | PostgreSQL 17+에서 `get_bgwriter_stats`가 bgwriter 행의 checkpoint 컬럼을 0이 아닌 NULL로 보고 |
| `test_io_stats_null_counters.py` | 단위 | `get_io_stats`와 `get_table_io_stats`가 합계와 hit ratio에서 NULL I/O 카운터를 처리 |
| `test_io_stats_null_order.py` | 단위 | `get_io_stats`와 `get_per_backend_io_stats`가 합계가 NULL인 행을 맨 앞에 정렬하지 않음 |
| `test_per_backend_wal_pg18.py` | 단위 | `get_per_backend_io_stats` WAL 쿼리가 PostgreSQL 18 컬럼만 사용 |
| `test_wait_events_filter.py` | 단위 | `get_wait_events`가 세션 요약에 `wait_event_type`을 적용 |
| `test_wal_status_standby_unit.py` | 단위 | `get_wal_status`가 standby에서는 replay LSN, primary에서는 current LSN을 선택 |
| `test_hours_since_vacuum.py` | 단위 | `hours_since_*` 컬럼이 interval의 시간 성분이 아니라 전체 시간을 사용 |
| `test_format_time_ms.py` | 단위 | 출력 형식이 `*_exec_time`과 `*_blk_*_time` 값은 밀리초로, 다른 시간·기간 컬럼은 초로 읽음 |
| `test_section_query_failures.py` | 단위 | 선택 섹션이 실패하면 도구 출력에 그 오류를 표시 |
| `test_tool_schema_null_defaults.py` | 단위 | 기본값이 null인 모든 도구 인자가 null도 받음 |
| `test_server_instructions.py` | 단위 | 서버 instructions가 길이 제한 안에서 클라이언트에 전달되고, MCP prompt가 노출되지 않음 |
| `test_transport_run.py` | 단위 | `main()`이 예상한 transport 인자를 `mcp.run()`에 전달 |
| `test_changelog.py` | 단위 | 가짜 git 이력으로부터 CHANGELOG 생성 |
| `test_release.py` | 단위 | 릴리스 버전 검사, 릴리스 노트, GitHub 릴리스 게시(GitHub 쓰기 없이), MCPB manifest와 workflow |

`uv run pytest`는 Docker 테스트 컨테이너를 자동으로 시작하고, 완전히 초기화될 때까지 기다린 뒤, 모든 테스트를 실행하고, 모두 정리합니다(`docker compose down -v`). 컨테이너는 PostgreSQL 12–18(`tests/docker/docker-compose.test.yml`)과, 버전마다 그 앞에 둔 connection pooler 세 개(`tests/docker/docker-compose.pooler.yml`)와 streaming standby 하나(`tests/docker/docker-compose.standby.yml`)로, 모두 35개입니다. pooler는 transaction pooling 모드의 PgBouncer와 raw 모드의 Pgpool-II(둘 다 `alpine:3.22`에서 Alpine 패키지로 빌드), 그리고 ProxySQL 3.0(이미지 `proxysql/proxysql:3.0.13`)입니다. 첫 실행 때 이 이미지들을 빌드하고 pull 하므로 네트워크 접근이 필요합니다.

```bash
# 모든 테스트 실행 (단위 + 통합) — Docker는 자동으로 관리됨
uv run pytest -v

# 단위 테스트만 (Docker나 PostgreSQL 불필요; CI와 같은 명령)
uv run pytest tests --ignore=tests/test_tools_integration.py -v

# 도구 인자 스키마 테스트만 (Docker나 PostgreSQL 불필요)
uv run pytest tests/test_tool_schema_null_defaults.py -v

# 통합 테스트만
uv run pytest tests/test_tools_integration.py -v
```

결과 읽는 법:

- `-v`의 각 줄은 테스트 결과(`PASSED`, `FAILED`, `SKIPPED`, `ERROR`)와 실행 진행률(`[ 94%]`)로 끝납니다. 백분율은 실행이 얼마나 진행되었는지일 뿐 결과가 아닙니다.
- 마지막 줄은 요약입니다. 예: `2073 passed, 35 skipped in 299.92s`. `failed`나 `error` 개수가 없으면 실행이 성공한 것이며, 실패한 테스트는 그 위에 오류와 함께 나열됩니다.
- 건너뛴 테스트는 예상된 것입니다: 버전별 테스트는 오래된 PostgreSQL 버전에서 건너뛰고, pooler나 standby 테스트는 해당 서비스가 실행 중이 아니면 건너뜁니다. `-rs`는 건너뛴 각 테스트와 이유를 나열합니다:

```bash
uv run pytest -rs
```

> **참고**: 통합 테스트에는 Docker가 실행 중이어야 합니다. 테스트 스택은 호스트 포트 5412–5418(PG 12–18), 5512–5518(standby), 6412–6418(PgBouncer), 9912–9918(Pgpool-II), 6112–6118(ProxySQL)을 사용합니다. 마지막 두 자리가 PostgreSQL 메이저 버전입니다.

Docker 없이 통합 테스트를 실행하려면 그 포트들 중 하나 이상에서 PostgreSQL을 직접 시작하고(사용자 `postgres`, 비밀번호 `testpass`, `tests/docker/init-test-db.sql`을 불러온 데이터베이스 `testdb`, `pg_stat_statements` preload) `MCP_TEST_SKIP_DOCKER=1`을 설정하세요. 포트에 서버가 없는 버전, pooler, standby는 건너뜁니다:

```bash
# 예: 포트 5416의 PostgreSQL 16만
MCP_TEST_SKIP_DOCKER=1 uv run pytest tests/test_tools_integration.py -k PG16 -v
```

PostgreSQL 12–18이 이미 실행 중이면 컨테이너를 시작하거나 제거하지 않으므로, pooler와 standby 테스트는 그 서비스들도 실행 중일 때만 실행됩니다.

## 버전 호환성 테스트

MCP 서버는 PostgreSQL 12-18 버전에 자동으로 적응합니다. 여러 버전에서 테스트하려면:

1. **테스트 데이터베이스 준비**: 여러 PostgreSQL 버전(12, 14, 15, 16, 17, 18)
2. **호환성 테스트 실행**: 각 버전을 가리키고 도구 동작을 확인
3. **기능 감지 확인**: 버전 감지와 기능 사용 가능 여부가 올바른지 확인
4. **대체 동작 확인**: 오래된 버전에서 기능이 정상적으로 축소되는지 확인

## 사용자 정의 도구 추가

이 MCP 서버는 쉽게 확장하도록 설계되었습니다. 다음 단계에 따라 직접 만든 도구를 추가하세요:

### 단계별 가이드

#### 1. **헬퍼 함수 추가 (선택)**

재사용할 데이터 함수를 `src/mcp_postgresql_ops/functions.py`에 추가합니다:

```python
async def get_your_custom_data(target_database: str = None, limit: int = 20) -> List[Dict[str, Any]]:
    """Your custom data retrieval function."""
    try:
        # 구현 예 - PostgreSQL 요구에 맞게 수정
        query = """
        SELECT 
            schemaname,
            tablename,
            attname as column_name,
            n_distinct,
            most_common_vals,
            most_common_freqs
        FROM pg_stats 
        WHERE schemaname NOT IN ('information_schema', 'pg_catalog')
        ORDER BY schemaname, tablename, attname
        LIMIT $1
        """
        
        results = await execute_query(query, [limit], database=target_database)
        return results
        
    except Exception as e:
        logger.error(f"Failed to get custom data: {e}")
        raise
```

#### 2. **MCP 도구 만들기**

도구 함수를 `src/mcp_postgresql_ops/mcp_main.py`에 추가합니다:

```python
@mcp.tool()
async def get_your_custom_analysis(limit: int = 50, database_name: Optional[str] = None) -> str:
    """
    [Tool Purpose]: Brief description of what your tool does
    
    [Exact Functionality]:
    - Feature 1: Data aggregation and analysis
    - Feature 2: Database monitoring and insights
    - Feature 3: Performance metrics and reporting
    
    [Required Use Cases]:
    - When user asks "your specific analysis request"
    - Your PostgreSQL-specific monitoring needs
    
    Args:
        limit: Maximum results (1-100)
        database_name: Target database name (optional, uses default if not specified)
    
    Returns:
        Formatted analysis results
    """
    try:
        # 입력 한도는 항상 검증
        limit = max(1, min(limit, 100))
        
        # 사용자 정의 데이터 가져오기
        results = await get_your_custom_data(target_database=database_name, limit=limit)
        
        if not results:
            return "No data found for custom analysis."
        
        # 결과를 형식화해 반환
        return format_table_data(results, f"Custom Analysis Results (Top {len(results)})")
        
    except Exception as e:
        logger.error(f"Failed to get custom analysis: {e}")
        return f"Error: {str(e)}"
```

#### 3. **import 갱신**

`src/mcp_postgresql_ops/mcp_main.py`의 import 부분(30번째 줄 근처)에 헬퍼 함수를 추가합니다:

```python
from .functions import (
    execute_query,
    execute_single_query,
    format_table_data,
    format_bytes,
    format_duration,
    get_server_version,
    check_extension_exists,
    get_pg_stat_statements_data,
    get_pg_stat_monitor_data,
    sanitize_connection_info,
    get_current_database_name,
    POSTGRES_CONFIG,
    get_your_custom_data,  # 새 함수를 여기에 추가
)
```

#### 4. **도구 문서화**

- **Docstring**: 도구 docstring은 모델이 도구를 고를 때 읽는 내용입니다. 목적, 인자, 언제 쓰고 언제 쓰지 않는지를 설명하세요.
- **요청 예시**: 도구의 요청 예시를 [사용 가이드](usage-guide.ko.md)에 추가합니다.
- **서버 instructions**: 여러 도구에 걸친 규칙이 바뀔 때만 `src/mcp_postgresql_ops/server_instructions.md`를 수정하세요. 클라이언트가 이 내용을 모델 컨텍스트에 넣고, Claude Code는 4,096자를 넘으면 잘라내므로 짧게 유지하고 도구 설명을 반복하지 마세요.

#### 5. **도구 테스트**

도구에 단위 테스트나 통합 테스트를 추가하고([테스트 실행](#테스트-실행) 참고) 실행합니다:

```bash
uv run pytest tests --ignore=tests/test_tools_integration.py   # 단위 테스트
uv run pytest                                                  # 모든 테스트 (Docker)

# Docker 스택으로 시험
docker compose up -d
docker compose logs -f mcp-server

# 자연어 질의로 테스트:
# "Show me your custom analysis"
# "Get custom analysis for ecommerce database"
# "Analyze custom data with limit 25"
```

### 중요 참고 사항

- **다중 데이터베이스 지원**: 모든 도구는 특정 데이터베이스를 지정하는 선택 파라미터 `database_name`을 지원합니다
- **입력 검증**: `limit` 파라미터는 항상 `max(1, min(limit, 100))`로 검증합니다
- **오류 처리**: 예외를 던지는 대신 사용자가 이해할 수 있는 오류 메시지를 반환합니다
- **로깅**: 디버깅에는 `logger.error()`를 쓰고 사용자에게는 깔끔한 오류 메시지를 반환합니다
- **PostgreSQL 호환성**: 사용자 정의 쿼리는 PostgreSQL 12-18에서 모두 동작해야 합니다
- **확장 의존성**: 도구에 특정 확장이 필요하면 `check_extension_exists()`로 사용 가능 여부를 확인합니다

### 고급 패턴

버전 인식 쿼리나 확장에 의존하는 기능은 `get_pg_stat_statements_top_queries` 같은 기존 도구를 참고 패턴으로 보세요.

이제 끝입니다! 직접 만든 도구를 어떤 MCP 클라이언트에서든 자연어 질의로 사용할 수 있습니다.
