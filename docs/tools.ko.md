[English](tools.md) | **Korean**

# 도구와 PostgreSQL 호환성

모든 도구는 미리 정의된 읽기 전용 SQL을 실행합니다. 이 문서는 도구마다 지원하는
PostgreSQL 버전과 읽는 카탈로그를 정리합니다. 도구별 요청 예시는
[사용 가이드](usage-guide.ko.md)에 있습니다.

> **자동 적응:** 모든 도구는 지원하는 모든 버전에서 별도 설정 없이 동작합니다.

## 🟢 **확장이 필요 없는 도구**

| 도구 | 필요한 확장 | PG 12 | PG 13 | PG 14 | PG 15 | PG 16 | PG 17 | PG 18 | 사용하는 시스템 뷰/테이블 |
|-----------|-------------------|-------|-------|-------|-------|-------|-------|-------|--------------------------|
| `get_server_info` | ❌ 없음 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | `version()`, `pg_extension` |
| `get_active_connections` | ❌ 없음 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | `pg_stat_activity` |
| `get_postgresql_config` | ❌ 없음 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | `pg_settings` |
| `get_database_list` | ❌ 없음 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | `pg_database` |
| `get_table_list` | ❌ 없음 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | `information_schema.tables` |
| `get_table_schema_info` | ❌ 없음 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | `information_schema.*`, `pg_indexes`, `pg_constraint` |
| `get_database_schema_info` | ❌ 없음 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | `pg_namespace`, `pg_class`, `pg_proc` |
| `get_table_relationships` | ❌ 없음 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | `pg_constraint`, `information_schema.*` |
| `get_user_list` | ❌ 없음 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | `pg_user`, `pg_roles` |
| `get_index_usage_stats` | ❌ 없음 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | `pg_stat_user_indexes` |
| `get_database_size_info` | ❌ 없음 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | `pg_database_size()` |
| `get_table_size_info` | ❌ 없음 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | `pg_total_relation_size()` |
| `get_vacuum_analyze_stats` | ❌ 없음 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ **Enhanced** | `pg_stat_user_tables` |
| `get_current_database_info` | ❌ 없음 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | `pg_database`, `current_database()` |
| `get_table_bloat_analysis` | ❌ 없음 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | `pg_stat_user_tables` |
| `get_database_bloat_overview` | ❌ 없음 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | `pg_stat_user_tables` |
| `get_autovacuum_status` | ❌ 없음 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | `pg_stat_user_tables` |
| `get_autovacuum_activity` | ❌ 없음 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | `pg_stat_user_tables` |
| `get_running_vacuum_operations` | ❌ 없음 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | `pg_stat_activity` |
| `get_vacuum_effectiveness_analysis` | ❌ 없음 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | `pg_stat_user_tables` |
| `get_lock_monitoring` | ❌ 없음 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | `pg_locks`, `pg_stat_activity` |
| `get_wal_status` | ❌ 없음 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | `pg_current_wal_lsn()` |
| `get_database_stats` | ❌ 없음 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ **Enhanced** | `pg_stat_database` |
| `get_table_io_stats` | ❌ 없음 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | `pg_statio_user_tables` |
| `get_index_io_stats` | ❌ 없음 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | `pg_statio_user_indexes` |
| `get_database_conflicts_stats` | ❌ 없음 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | `pg_stat_database_conflicts` |

## 🚀 **버전 인식 도구 (자동 적응)**

| 도구 | 필요한 확장 | PG 12 | PG 13 | PG 14 | PG 15 | PG 16 | PG 17 | PG 18 | 특징 |
|-----------|-------------------|-------|-------|-------|-------|-------|-------|-------|------------------|
| `get_io_stats` | ❌ 없음 | ✅ Basic | ✅ Basic | ✅ Basic | ✅ Basic | ✅ **Enhanced** | ✅ **Enhanced** | ✅ **Enhanced** | PG16+: `pg_stat_io` 지원; PG18+: 바이트 컬럼 |
| `get_bgwriter_stats` | ❌ 없음 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ **Special** | ✅ **Enhanced** | PG17: checkpointer 통계 분리; PG18+: `num_done`, `slru_written` |
| `get_replication_status` | ❌ 없음 | ✅ Compatible | ✅ **Enhanced** | ✅ **Enhanced** | ✅ **Enhanced** | ✅ **Enhanced** | ✅ **Enhanced** | ✅ **Enhanced** | PG13+: `wal_status`, `safe_wal_size`, WAL receiver `written_lsn`, `flushed_lsn` (PG12: `flushed_lsn`에 `received_lsn` 표시); PG17+: `invalidation_reason`, `inactive_since` |
| `get_all_tables_stats` | ❌ 없음 | ✅ Compatible | ✅ **Enhanced** | ✅ **Enhanced** | ✅ **Enhanced** | ✅ **Enhanced** | ✅ **Enhanced** | ✅ **Enhanced** | PG13+: VACUUM 관리를 위한 `n_ins_since_vacuum` 추적 |
| `get_user_functions_stats` | ⚙️ 설정 필요 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | `track_functions=pl` 필요 |
| `get_wait_events` | ❌ 없음 | ✅ Fallback | ✅ Fallback | ✅ Fallback | ✅ Fallback | ✅ Fallback | ✅ **Native** | ✅ **Native** | PG17+: `pg_wait_events` 카탈로그; PG12-16: `pg_stat_activity`의 현재 대기로 대체 |
| `get_wal_summarizer_status` | ❌ 없음 | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | ✅ | PG17+: 증분 백업용 WAL summarizer 모니터링 |
| `get_async_io_status` | ❌ 없음 | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | PG18+: `pg_aios` 비동기 I/O 서브시스템 모니터링 |
| `get_per_backend_io_stats` | ❌ 없음 | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | PG18+: 백엔드별 I/O와 WAL 통계 |
| `get_configuration_advisor` | ❌ 없음 | ✅ Basic | ✅ Basic | ✅ | ✅ | ✅ **Enhanced** | ✅ **Enhanced** | ✅ **Enhanced** | `pg_settings`, `pg_stat_database`, `pg_stat_activity`, `pg_stat_bgwriter`, `pg_stat_archiver`, `pg_stat_user_tables`, `pg_database`의 두 샘플과 설정을 비교; PG14+: `pg_stat_wal`, 세션 카운터; PG16+: `pg_stat_io`; PG17+: `pg_stat_checkpointer`; PG18+: `pg_stat_io`의 WAL I/O, 병렬 워커 실행 수; PG13+: insert 기반 autovacuum 발동 조건; `pg_stat_statements`가 있으면(확장 버전별): 수치의 원인이 된 문장 |

## 🟡 **확장이 필요한 도구**

| 도구 | 필요한 확장 | PG 12 | PG 13 | PG 14 | PG 15 | PG 16 | PG 17 | PG 18 | 비고 |
|-----------|-------------------|-------|-------|-------|-------|-------|-------|-------|-------|
| `get_pg_stat_statements_top_queries` | `pg_stat_statements` | ✅ **Compatible** | ✅ **Enhanced** | ✅ **Enhanced** | ✅ **Enhanced** | ✅ **Enhanced** | ✅ **Enhanced** | ✅ **Enhanced** | PG12: `total_time` → `total_exec_time`; PG13+: 기본 `total_exec_time`; PG17+: `stats_since` |
| `get_pg_stat_monitor_recent_queries` | `pg_stat_monitor` | ✅ **Compatible** | ✅ **Enhanced** | ✅ **Enhanced** | ✅ **Enhanced** | ✅ **Enhanced** | ✅ **Enhanced** | ✅ **Enhanced** | PG12: `total_time` → `total_exec_time`; PG13+: 기본 `total_exec_time` |

## 🆕 **버전별 기능**

### PostgreSQL 17
- **`pg_wait_events` 뷰**: 설명이 포함된 대기 이벤트 카탈로그 (`get_wait_events`에서 사용)
- **WAL summarizer**: 증분 백업 지원 모니터링 (`get_wal_summarizer_status`에서 사용)
- **복제 슬롯 개선**: `invalidation_reason`, `inactive_since` 컬럼 (`get_replication_status`에서 사용)
- **`pg_stat_statements` `stats_since`**: 통계가 마지막으로 초기화된 시점 (`get_pg_stat_statements_top_queries`에서 사용)
- **VACUUM 진행 상황**: 진행 뷰의 인덱스 vacuum 추적 (`get_running_vacuum_operations`의 향후 개선 대상)

### PostgreSQL 18
- **`pg_aios` 뷰**: 비동기 I/O 서브시스템 모니터링 (`get_async_io_status`에서 사용)
- **백엔드별 I/O 통계**: 개별 백엔드의 I/O와 WAL 통계 (`get_per_backend_io_stats`에서 사용)
- **VACUUM/ANALYZE 시간 컬럼**: `total_vacuum_time`, `total_autovacuum_time`, `total_analyze_time`, `total_autoanalyze_time` 누적 시간 (`get_vacuum_analyze_stats`에서 사용)
- **`pg_stat_io` 바이트 컬럼**: `read_bytes`, `write_bytes`, `extend_bytes` (`get_io_stats`에서 사용)
- **병렬 워커 통계**: `parallel_workers_launched`, `parallel_workers_to_launch` (`get_database_stats`에서 사용)
- **Checkpointer 개선**: `num_done`, `slru_written` 컬럼 (`get_bgwriter_stats`에서 사용)
