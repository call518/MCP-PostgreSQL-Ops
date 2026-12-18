[English](postgresql-setup.md) | **Korean**

# PostgreSQL 설정

도구가 동작하려면 PostgreSQL 서버에 무엇이 필요한지 정리합니다: 선택적 확장, 최소
요구 사항, 통계 설정, RDS/Aurora 참고 사항. 어떤 도구에 무엇이 필요한지는
[도구와 호환성](tools.ko.md)에 있습니다.

## PostgreSQL 확장

**참고**: 대부분의 MCP 도구는 PostgreSQL 확장 없이 동작합니다. 일부 고급 성능 분석
도구에는 다음 확장이 필요합니다.

```sql
-- 쿼리 성능 통계 (get_pg_stat_statements_top_queries에만 필요)
CREATE EXTENSION IF NOT EXISTS pg_stat_statements;

-- 고급 모니터링 (선택, get_pg_stat_monitor_recent_queries에서 사용)
CREATE EXTENSION IF NOT EXISTS pg_stat_monitor;
```

**빠른 설정**: 새로 설치한 PostgreSQL이라면 `postgresql.conf`에 다음을 추가합니다.
```
shared_preload_libraries = 'pg_stat_statements'
```
그런 다음 PostgreSQL을 재시작하고 위의 CREATE EXTENSION 명령을 실행합니다.

- `pg_stat_statements`는 느린 쿼리 분석 도구에만 필요합니다.
- `pg_stat_monitor`는 선택 사항이며 실시간 쿼리 모니터링에 쓰입니다.
- `get_configuration_advisor`는 연결한 데이터베이스에 `pg_stat_statements`가
  설치되어 있으면 사용하고, 없어도 동작합니다.
- 나머지 도구는 이 확장들 없이 동작합니다.

## 최소 요구 사항
- PostgreSQL 12–18 (테스트 스위트가 각 버전에서 모든 도구를 실행)
- Python 3.12
- PostgreSQL 서버로의 네트워크 접근
- 시스템 카탈로그 읽기 권한

## 필요한 PostgreSQL 설정

**⚠️ 통계 수집 설정**:
일부 MCP 도구는 통계를 수집하기 위해 특정 PostgreSQL 설정이 필요합니다. 아래 설정
방법 중 하나를 고르세요.

**이 설정의 영향을 받는 도구**:
- **get_user_functions_stats**: `track_functions = pl` 또는 `track_functions = all` 필요
- **get_table_io_stats**와 **get_index_io_stats**: `track_io_timing = on`이면 시간이 더 정확함
- **get_database_stats**: `track_io_timing = on`이면 I/O 시간 정보가 추가됨

**확인**:
어떤 방법을 적용했든, 설정을 확인합니다.
```sql
SELECT name, setting, context FROM pg_settings WHERE name IN ('track_activities', 'track_counts', 'track_io_timing', 'track_functions') ORDER BY name;

       name       | setting |  context  
------------------+---------+-----------
 track_activities | on      | superuser
 track_counts     | on      | superuser
 track_functions  | pl      | superuser
 track_io_timing  | on      | superuser
(4 rows)
```

### 방법 1: postgresql.conf (직접 관리하는 PostgreSQL에 권장)
`postgresql.conf`에 다음을 추가합니다.

```ini
# 기본 통계 수집 (보통 기본으로 켜져 있음)
track_activities = on
track_counts = on

# 함수 통계 도구에 필요
track_functions = pl    # PL/pgSQL 함수 통계 수집

# 선택 사항이지만 정확한 I/O 시간을 위해 권장
track_io_timing = on    # I/O 시간 통계 수집
```

그런 다음 PostgreSQL 서버를 재시작합니다.

### 방법 2: PostgreSQL 시작 파라미터
Docker나 명령줄로 PostgreSQL을 시작하는 경우:

```bash
# Docker 예시
docker run -d \
  -e POSTGRES_PASSWORD=mypassword \
  postgres:17 \
  -c track_activities=on \
  -c track_counts=on \
  -c track_functions=pl \
  -c track_io_timing=on

# postgres 명령 직접 실행
postgres -D /data \
  -c track_activities=on \
  -c track_counts=on \
  -c track_functions=pl \
  -c track_io_timing=on
```

### 방법 3: 동적 설정 (AWS RDS, Azure, GCP 등 관리형 서비스)
`postgresql.conf`를 수정할 수 없는 관리형 PostgreSQL 서비스에서는 SQL 명령으로
설정을 동적으로 바꿉니다.

```sql
-- 기본 통계 수집 켜기 (보통 기본으로 켜져 있음)
ALTER SYSTEM SET track_activities = 'on';
ALTER SYSTEM SET track_counts = 'on';

-- 함수 통계 수집 켜기 (superuser 권한 필요)
ALTER SYSTEM SET track_functions = 'pl';

-- I/O 시간 통계 켜기 (선택 사항이지만 권장)
ALTER SYSTEM SET track_io_timing = 'on';

-- 재시작 없이 설정 다시 읽기 (따로 실행)
SELECT pg_reload_conf();
```

**세션 단위로 시험할 때의 대안**:
```sql
-- 현재 세션에만 적용 (임시)
SET track_activities = 'on';
SET track_counts = 'on';
SET track_functions = 'pl';
SET track_io_timing = 'on';
```

**참고**: 명령줄 도구를 쓸 때는 트랜잭션 블록 오류를 피하려고 SQL 문장을 하나씩
따로 실행하세요.

## RDS/Aurora 호환성

- 이 서버는 읽기 전용이며 RDS/Aurora에서 일반 역할로 동작합니다. 고급 분석을 하려면
  pg_stat_statements를 켜세요. pg_stat_monitor는 관리형 엔진에서 쓸 수 없습니다.
- RDS/Aurora에서 설정을 영구히 바꿀 때는 ALTER SYSTEM보다 DB Parameter Group을
  쓰세요.
  ```sql
  -- preload 설정 확인
  SHOW shared_preload_libraries;

  -- 대상 DB에 확장 설치
  CREATE EXTENSION IF NOT EXISTS pg_stat_statements;

  -- 모니터링에 권장하는 가시성
  GRANT pg_read_all_stats TO <app_user>;
  ```
