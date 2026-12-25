[English](troubleshooting.md) | **Korean**

# 문제 해결

OpenWebUI와 OpenAI 모델 오류는
[OpenWebUI 가이드](openwebui-guide.ko.md#openwebui-문제)에서 다룹니다.

## 연결 문제
1. PostgreSQL 서버 상태를 확인합니다
2. `.env` 파일의 연결 파라미터를 확인합니다
3. 네트워크 연결을 확인합니다
4. 사용자 권한을 확인합니다

## 확장 오류
1. `get_server_info`를 실행해 확장 상태를 확인합니다
2. 없는 확장을 설치합니다:
   ```sql
   CREATE EXTENSION pg_stat_statements;
   CREATE EXTENSION pg_stat_monitor;
   ```
3. 필요하면 PostgreSQL을 재시작합니다
4. 확장은 데이터베이스마다 설치됩니다: `database_name`으로 지정하는 각
   데이터베이스에 `pg_stat_statements`를 설치하세요.
5. `pg_upgrade` 후에는 각 데이터베이스에서 `ALTER EXTENSION pg_stat_statements UPDATE;`를
   실행해야 새 버전의 컬럼을 쓸 수 있습니다. 그전까지 도구는 설치된 확장 버전의
   컬럼을 보여 줍니다.

## 설정 문제
1. **함수 통계에서 "No data found"**: `track_functions` 설정을 확인합니다
   ```sql
   SHOW track_functions;  -- 'pl' 또는 'all'이어야 함
   ```

   **관리형 서비스(AWS RDS 등)의 빠른 해결**:
   ```sql
   ALTER SYSTEM SET track_functions = 'pl';
   SELECT pg_reload_conf();
   ```

2. **I/O 시간 데이터가 없음**: 시간 수집을 켭니다
   ```sql
   SHOW track_io_timing;  -- 'on'이어야 함
   ```

   **빠른 해결**:
   ```sql
   ALTER SYSTEM SET track_io_timing = 'on';
   SELECT pg_reload_conf();
   ```

3. **설정 변경 적용**:
   - **직접 관리**: `postgresql.conf`에 설정을 추가하고 서버를 재시작
   - **관리형 서비스**: `ALTER SYSTEM SET` + `SELECT pg_reload_conf()` 사용
   - **임시 시험**: 현재 세션에 `SET parameter = value` 사용
   - 통계가 쌓이도록 데이터베이스 활동을 발생시킵니다

## 성능 문제
1. `limit` 파라미터로 결과 크기를 줄입니다
2. 사용량이 적은 시간에 모니터링합니다
3. 분석하기 전에 데이터베이스 부하를 확인합니다
4. 락 대기: 모든 쿼리는 `SET LOCAL lock_timeout = '2s'`를 건 `READ ONLY` 트랜잭션에서
   실행되며, 락 타임아웃이 나면 한 번 재시도합니다. 크기 컬럼은 다른 세션이 ACCESS
   EXCLUSIVE 락을 잡고 있거나 기다리는 테이블을 건너뜁니다(`locked`). 그래도 락을
   기다리는 쿼리는 멈춰 있지 않고 약 4초 뒤 오류를 반환합니다. 막고 있는 세션은
   `get_lock_monitoring`으로 찾으세요.
5. 오래 걸리는 쿼리: [`POSTGRES_STATEMENT_TIMEOUT`](configuration.ko.md#환경-변수)을 설정하면
   지정한 시간보다 오래 실행되는 쿼리를 취소합니다.

## 버전 호환성 문제

> 자세한 내용은 [도구와 호환성](tools.ko.md)을 보세요.

1. **먼저 호환성 확인**:
   ```bash
   # "Use get_server_info to check version and available features"
   ```

2. **버전별 기능 이해**:
   - **PostgreSQL 18**: 비동기 I/O, VACUUM 시간, 백엔드별 통계를 포함한 모든 기능
   - **PostgreSQL 17**: checkpointer 통계 분리, 대기 이벤트, WAL summarizer
   - **PostgreSQL 16**: pg_stat_io 뷰
   - **PostgreSQL 14+**: 병렬 쿼리 추적
   - **PostgreSQL 12-13**: 핵심 기능만

3. **도구가 "Not Available"을 보여 줄 때**:
   - 더 새로운 PostgreSQL 버전이 필요한 기능입니다
   - 도구는 가능한 최선의 대안을 자동으로 사용합니다
   - 더 나은 모니터링을 위해 PostgreSQL 업그레이드를 고려하세요
