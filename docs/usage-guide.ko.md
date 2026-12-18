[English](usage-guide.md) | **Korean**

# 사용 가이드

요청은 먼저 작업 영역별로, 그다음 도구별로 묶었습니다. 각 도구는 읽기 전용 쿼리를
실행하며, 결과는 PostgreSQL 버전, 설치된 확장, 연결한 역할(role)의 권한에 따라
달라집니다.

## 🧭 영역별 요청

**📈 데이터베이스 성능 분석**
- "데이터베이스 전체 성능 통계를 보여 줘"
- "트랜잭션 커밋 비율과 I/O 패턴을 분석해 줘"
- "모든 데이터베이스의 버퍼 캐시 hit ratio를 확인해 줘"
- "임시 파일 사용량과 deadlock 횟수를 모니터링해 줘"

**🔧 Background Writer와 체크포인트**
- "체크포인트 성능과 타이밍을 분석해 줘"
- "background writer 효율 통계를 보여 줘"
- "버퍼 할당과 쓰기 패턴을 확인해 줘"
- "예약된 체크포인트와 요청된 체크포인트의 비율을 모니터링해 줘"

**🔍 서버 상태 점검**
- "PostgreSQL 서버 상태를 확인해 줘."
- "지금 어떤 데이터베이스에 연결되어 있어?"
- "현재 데이터베이스 연결 정보를 보여 줘."
- "확장이 설치되어 있는지 확인해 줘."
- "현재 활성 연결 수를 보여 줘."
- "PostgreSQL 버전과 설정을 보여 줘."

**📊 성능 분석**
- "가장 느린 쿼리 20개를 보여 줘."
- "사용되지 않는 인덱스를 찾아 줘."
- "최근 쿼리 활동을 분석해 줘."
- "성능 병목을 찾아 줘."
- "쿼리별 캐시 hit ratio를 보여 줘."

**💾 용량 관리**
- "데이터베이스 크기를 확인해 줘."
- "가장 큰 테이블을 찾아 줘."
- "VACUUM이 필요한 테이블을 보여 줘."
- "데이터베이스별 디스크 사용량을 분석해 줘."
- "테이블과 인덱스 크기를 보여 줘."
- "테이블 bloat와 dead tuple을 분석해 줘."
- "데이터베이스 전체 bloat 요약을 보여 줘."
- "autovacuum 상태와 트리거 조건을 확인해 줘."
- "최근 autovacuum 활동 패턴을 모니터링해 줘."
- "지금 실행 중인 VACUUM 작업을 보여 줘."
- "VACUUM 효과와 유지 관리 패턴을 분석해 줘."

**🗄️ 구조 분석**
- "모든 데이터베이스를 소유자와 함께 나열해 줘."
- "public 스키마의 테이블을 보여 줘."
- "사용자 계정과 권한을 보여 줘."
- "데이터베이스 구조를 살펴봐 줘."

**📈 고급 모니터링**
- "활성 세션과 쿼리를 모니터링해 줘."
- "인덱스 사용 효율을 분석해 줘."
- "VACUUM과 ANALYZE 이력을 확인해 줘."
- "PostgreSQL 설정을 검토해 줘."
- "메모리 관련 설정 파라미터를 찾아 줘."
- "로깅 설정 옵션을 모두 보여 줘."
- "연결 관련 설정을 검색해 줘."
- "연결 패턴을 파악해 줘."

## 🩺 문제 해결 요청

**연결 문제**
- "PostgreSQL 서버 연결을 확인해 줘."
- "연결 파라미터를 확인해 줘."
- "데이터베이스 접근 권한을 시험해 줘."

**확장 문제**
- "pg_stat_statements가 설치되어 있는지 확인해 줘."
- "pg_stat_monitor를 쓸 수 있는지 확인해 줘."
- "설치된 확장 상태를 보여 줘."

**성능 문제**
- "느린 쿼리 성능을 분석해 줘."
- "데이터베이스 부하와 연결을 확인해 줘."
- "인덱스 사용 효율을 검토해 줘."
- "최근 쿼리 패턴을 모니터링해 줘."

## 🔁 여러 단계 작업

정기 점검을 하려면 다음 요청을 순서대로 보내세요.

**정기 상태 점검**
1. "서버 상태와 활성 연결을 확인해 줘."
2. "지난 한 시간 동안 가장 느린 쿼리 10개를 보여 줘."
3. "모든 데이터베이스에 접근할 수 있는지 확인해 줘."
4. "유지 관리가 필요한 테이블이 있는지 확인해 줘."

**용량 계획**
1. "데이터베이스 크기와 증가 추세를 분석해 줘."
2. "가장 큰 테이블과 인덱스를 찾아 줘."
3. "스키마별 디스크 사용량을 검토해 줘."
4. "저장 용량 요구 사항을 계획해 줘."

**성능 최적화**
1. "자원을 가장 많이 쓰는 쿼리를 찾아 줘."
2. "사용되지 않거나 비효율적인 인덱스를 찾아 줘."
3. "캐시 hit ratio를 분석해 줘."
4. "쿼리 실행 패턴을 모니터링해 줘."

## 🟢 확장 비의존 도구 (항상 사용 가능)

- **get_server_info**
  - "PostgreSQL 서버 버전과 확장 상태를 보여 줘."
  - "pg_stat_statements가 설치되어 있는지 확인해 줘."
  - "서버 호환성을 확인해 줘."
  - "서버 버전과 호환 기능을 보여 줘."
  - "이 PostgreSQL 버전에서 쓸 수 있는 MCP 도구를 확인해 줘."
  - "기능 사용 가능 매트릭스와 업그레이드 권고를 보여 줘."
  - 🔄 **출력 변경 (3.5.7+)**: 기능 목록에 `Enhanced WAL Receiver (13+)`와 `Parallel Leader Tracking (13+)`로 표시되며, 해당 컬럼이 있는 PostgreSQL 13–15에서 둘 다 사용 가능으로 나옵니다.
- **get_active_connections**
  - "모든 활성 연결을 보여 줘."
  - "현재 세션을 데이터베이스와 사용자와 함께 나열해 줘."
  - "현재 세션과 실행 중인 쿼리를 모니터링해 줘."
- **get_postgresql_config**
  - "PostgreSQL 설정 파라미터를 모두 보여 줘."
  - "메모리 관련 설정을 모두 찾아 줘."
  - "shared_buffers 설정 파라미터를 보여 줘."
  - "연결 관련 설정을 검색해 줘."
  - "로깅 설정을 찾아 줘."
  - "특정 파라미터를 확인해 줘."
  - 💡 **차이점**: 이 도구는 값을 나열하고, `get_configuration_advisor`는 측정한 활동과 비교해 값을 점검합니다.
- **get_database_list**
  - "모든 데이터베이스와 크기를 나열해 줘."
  - "데이터베이스 목록을 소유자 정보와 함께 보여 줘."
  - "모든 데이터베이스를 소유자, 크기와 함께 나열해 줘."
  - "데이터베이스 인코딩과 연결 제한을 보여 줘."
- **get_table_list**
  - "ecommerce 데이터베이스의 모든 테이블을 나열해 줘."
  - "public 스키마의 테이블 크기를 보여 줘."
  - "기본 데이터베이스의 모든 테이블을 나열해 줘."
  - "특정 데이터베이스의 테이블을 보여 줘."
  - 🔄 **출력 변경 (3.5.7+)**: 새 `size_estimated` 컬럼. 크기를 테이블 OID로 읽으므로, 모든 스키마에 `USAGE`가 없는 `pg_monitor` 같은 역할도 `permission denied for schema` 대신 결과를 받습니다. 각 크기 옆에 `pg_class.relpages`에서 계산한 추정치가 있습니다. 다른 세션이 (테이블이나 그 인덱스 중 하나에 대해) ACCESS EXCLUSIVE 락을 잡고 있거나 기다리는 테이블은 도구를 기다리게 하지 않고 `locked`로 표시됩니다.
- **get_table_schema_info**
  - "ecommerce 데이터베이스 customers 테이블의 상세 스키마 정보를 보여 줘."
  - "ecommerce 데이터베이스 products 테이블의 컬럼 상세와 제약 조건을 알려 줘."
  - "ecommerce 데이터베이스 sales 스키마 orders 테이블의 구조를 인덱스, 외래 키와 함께 분석해 줘."
  - "inventory 데이터베이스 public 스키마의 모든 테이블에 대한 스키마 개요를 보여 줘."
  - "hr_system 데이터베이스 employees 테이블의 제약 조건과 인덱스를 포함한 전체 구조를 알려 줘."
  - "inventory 데이터베이스 inventory_items 테이블의 컬럼 정보를 데이터 타입, 제약 조건과 함께 보여 줘."
  - 📋 **기능**: 컬럼 타입, 제약 조건, 인덱스, 외래 키, 테이블 메타데이터
  - ⚠️ **필수**: `database_name` 파라미터를 지정해야 합니다
  - 🔄 **출력 변경 (3.5.0+)**: 참조되는 테이블은 스키마로 한정됩니다(`p(id)` 대신 `b.p(id)`). 여러 외래 키에 속한 컬럼은 COLUMN 행 하나로 보이며, 대상은 같은 순서로 쉼표로 구분됩니다(`a.p, b.p` / `id, id`). PostgreSQL이 파티션된 참조 테이블에 대해 만드는 파티션별 FK 복제본은 더 이상 나열되지 않습니다.
  - 🔄 **출력 변경 (3.5.7+)**: CONSTRAINT 행은 PostgreSQL이 검사하지 않는 제약 조건을 `NOT ENFORCED`(PG 18+) 또는 `NOT VALID`(기존 행 미검증)로 표시합니다. 테이블 크기는 `78 MB (est. 75 MB)`로 표시되고, 스키마 개요에 `table_size_estimated` 컬럼이 있습니다. 다른 세션이 (테이블이나 그 인덱스 중 하나에 대해) ACCESS EXCLUSIVE 락을 잡고 있거나 기다리는 테이블은 도구를 기다리게 하지 않고 `locked`로 표시됩니다. 테이블 하나를 지정하면 컬럼 기본값을 그 테이블에 락을 걸고 deparse 하므로, 테이블이 락에 걸려 있는 동안에는 기다리지 않고 약 4초 뒤 락 타임아웃 오류를 반환합니다.
- **get_database_schema_info**
  - "ecommerce 데이터베이스의 모든 스키마와 그 내용을 보여 줘."
  - "ecommerce 데이터베이스 sales 스키마의 상세 정보를 알려 줘."
  - "inventory 데이터베이스의 스키마 구조와 권한을 분석해 줘."
  - "hr_system 데이터베이스의 스키마 개요를 테이블 수, 크기와 함께 보여 줘."
  - "ecommerce 데이터베이스 모든 스키마의 소유자와 접근 권한을 보여 줘."
  - "객체 수와 크기를 포함한 종합 스키마 통계를 알려 줘."
  - 📋 **기능**: 스키마 소유자, 권한, 객체 수, 크기, 내용
  - ⚠️ **필수**: `database_name` 파라미터를 지정해야 합니다
  - 🔄 **출력 변경 (3.5.7+)**: 객체 크기는 `78 MB (est. 75 MB)`로 표시되고, 합계에 추정 합계가 붙으며, 개요에 `total_size_estimated` 컬럼이 있습니다. 크기를 테이블 OID로 읽으므로, 모든 스키마에 `USAGE`가 없는 `pg_monitor` 같은 역할도 `permission denied for schema` 대신 결과를 받습니다. 각 크기 옆에 `pg_class.relpages`에서 계산한 추정치가 있습니다. 다른 세션이 (테이블이나 그 인덱스 중 하나에 대해) ACCESS EXCLUSIVE 락을 잡고 있거나 기다리는 테이블은 도구를 기다리게 하지 않고 `locked`로 표시됩니다. 측정 합계는 그런 테이블을 빼고 그 개수를 밝힙니다(`3 locked tables excluded`).
- **get_table_relationships**
  - "ecommerce 데이터베이스 customers 테이블의 모든 관계를 보여 줘."
  - "ecommerce 데이터베이스 sales 스키마 orders 테이블의 외래 키 관계를 분석해 줘."
  - "ecommerce 데이터베이스 전체의 관계 개요를 알려 줘."
  - "ecommerce 데이터베이스에서 products 테이블을 참조하는 모든 테이블을 찾아 줘."
  - "inventory 데이터베이스의 스키마 간 관계를 보여 줘."
  - "hr_system 데이터베이스의 모든 외래 키 의존 관계를 보여 줘."
  - "들어오는 외래 키와 나가는 외래 키를 포함해 테이블 관계를 분석해 줘."
  - "특정 테이블의 전체 관계 매핑을 제약 조건 상세와 함께 알려 줘."
  - 📋 **기능**: 외래 키 관계(들어오는/나가는), 스키마 간 의존 관계, 제약 조건 상세
  - ⚠️ **필수**: `database_name` 파라미터를 지정해야 합니다
  - 💡 **사용법**: 데이터베이스 전체 관계 분석은 `table_name`을 비워 둡니다
  - 🔄 **출력 변경 (3.5.0+)**: 외래 키를 `pg_constraint`에서 읽으므로 FK 컬럼 쌍은 한 번씩만 나열됩니다. 다른 테이블이나 스키마의 같은 이름 FK가 더 이상 섞이지 않습니다. 통계와 "Referenced N times"는 조인된 행 대신 FK 제약 조건을 세며, 파티션별 FK 복제본은 세지 않습니다.
  - 🔄 **출력 변경 (3.5.7+)**: `relationship_type`(`all`, `foreign_keys`, `dependencies`, `inheritance`)이 이제 테이블 하나의 섹션을 거릅니다. 전에는 무시되었으며, 알 수 없는 값은 이제 오류입니다. INHERITANCE 행은 실제 부모를 표시하고(전에는 자식을 두 번 보여 줌) 테이블의 자식과 파티션을 포함합니다. FK 행은 `NOT ENFORCED`(PG 18+)와 `NOT VALID` 제약 조건을 표시합니다.
- **get_user_list**
  - "모든 데이터베이스 사용자와 역할을 나열해 줘."
  - "특정 데이터베이스의 사용자 권한을 보여 줘."
  - "모든 데이터베이스 사용자를 권한과 함께 보여 줘."
  - "모든 사용자의 superuser 여부와 계정 제한을 보여 줘."
- **get_index_usage_stats**
  - "인덱스 사용 효율을 분석해 줘."
  - "현재 데이터베이스에서 사용되지 않는 인덱스를 찾아 줘."
  - "기본 데이터베이스의 인덱스 사용을 분석해 줘."
  - "특정 데이터베이스의 인덱스 효율을 확인해 줘."
  - "스캔이 0인 사용되지 않는 인덱스를 찾아 줘('Never used' 항목 확인)."
- **get_database_size_info**
  - "데이터베이스 용량 분석을 보여 줘."
  - "크기가 가장 큰 데이터베이스를 찾아 줘."
  - "모든 데이터베이스의 디스크 사용량을 크기순으로 보여 줘."
  - "모든 데이터베이스의 전체 저장 공간 사용량을 계산해 줘."
- **get_table_size_info**
  - "테이블과 인덱스 크기 분석을 보여 줘."
  - "특정 스키마에서 가장 큰 테이블을 찾아 줘."
  - "public 스키마의 테이블 크기를 분석해 줘."
  - "특정 데이터베이스 스키마의 테이블 크기를 확인해 줘."
  - 🔄 **출력 변경 (3.5.7+)**: `pg_class.relpages`(VACUUM, ANALYZE, CREATE INDEX가 갱신; FSM/VM fork 제외)에서 계산한 새 `table_size_estimated`, `index_size_estimated`, `total_size_estimated` 컬럼이 있으므로, 차이가 크면 통계가 오래되었다는 뜻입니다. 합계 줄에 추정 합계가 붙습니다. 다른 세션이 (테이블이나 그 인덱스 중 하나에 대해) ACCESS EXCLUSIVE 락을 잡고 있거나 기다리는 테이블은 도구를 기다리게 하지 않고 `locked`로 표시됩니다. 측정 합계는 그런 테이블을 빼고 그 개수를 밝힙니다.
- **get_vacuum_analyze_stats**
  - "최근 VACUUM과 ANALYZE 작업을 보여 줘."
  - "VACUUM이 필요한 테이블을 나열해 줘."
  - "모든 테이블의 VACUUM과 ANALYZE 이력을 검토해 줘."
  - "특정 데이터베이스의 유지 관리 상태를 확인해 줘."
  - "유지 관리가 필요한 테이블을 찾아 줘(last_vacuum 날짜 확인)."
- **get_current_database_info**
  - "지금 어떤 데이터베이스에 연결되어 있어?"
  - "현재 데이터베이스 정보와 연결 정보를 보여 줘."
  - "데이터베이스 인코딩, collation, 크기 정보를 보여 줘."
  - "현재 데이터베이스 정보와 속성을 보여 줘."
  - "데이터베이스 인코딩, collation, 연결 제한을 보여 줘."
  - "현재 데이터베이스 크기와 설정 상세를 알려 줘."
  - "연결 컨텍스트와 데이터베이스 속성을 보여 줘."
  - 📋 **기능**: 데이터베이스 이름, 인코딩, collation, 크기, 연결 제한
  - 🔧 **PostgreSQL 12-18**: 완전 호환, 확장 불필요
- **get_table_bloat_analysis**
  - "현재 데이터베이스의 테이블 bloat를 분석해 줘."
  - "user_logs 테이블 패턴의 dead tuple 비율과 bloat 추정치를 보여 줘."
  - "bloat가 커서 VACUUM 유지 관리가 필요한 테이블을 찾아 줘."
  - "dead tuple이 최소 100개인 특정 스키마의 bloat를 분석해 줘."
  - "public 스키마의 테이블 bloat를 분석해 줘."
  - "ecommerce 데이터베이스에서 dead tuple 비율이 높은 테이블을 보여 줘."
  - "VACUUM 유지 관리가 필요한 테이블을 찾아 줘."
  - "dead tuple이 5000개 넘는 테이블의 bloat를 확인해 줘."
  - "inventory 데이터베이스 public 스키마에서 bloat가 큰 테이블을 찾아 줘."
  - "추정 bloat 크기와 VACUUM 권고를 보여 줘."
  - 📋 **기능**: dead tuple 비율, bloat 크기 추정, VACUUM 권고, 패턴 필터
  - 🔧 **PostgreSQL 12-18**: 완전 호환, 확장 불필요
  - 💡 **사용법**: pg_stat_user_tables를 쓰는 확장 비의존 방식
  - 🔄 **출력 변경 (3.5.7+)**: 크기에 `pg_class.relpages`에서 계산한 `*_estimated` 컬럼이 있습니다. 크기를 테이블 OID로 읽으므로, 모든 스키마에 `USAGE`가 없는 `pg_monitor` 같은 역할도 `permission denied for schema` 대신 결과를 받습니다. 다른 세션이 (테이블이나 그 인덱스 중 하나에 대해) ACCESS EXCLUSIVE 락을 잡고 있거나 기다리는 테이블은 도구를 기다리게 하지 않고 `locked`로 표시되며, 그런 테이블의 bloat 크기는 추정치를 사용합니다.
- **get_database_bloat_overview**
  - "데이터베이스 전체 bloat 요약을 스키마별로 보여 줘."
  - "모든 스키마의 저장 효율을 한눈에 보여 줘."
  - "유지 관리가 필요한 스키마를 찾아 줘."
  - "inventory 데이터베이스의 bloat 개요를 알려 줘."
  - "bloat 비율이 가장 높은 스키마를 찾아 줘."
  - "bloat 통계로 데이터베이스 유지 관리를 계획해 줘."
  - "ecommerce 데이터베이스의 모든 스키마 bloat를 비교해 줘."
  - "전체 추정 bloat와 스키마 크기를 보여 줘."
  - 📋 **기능**: 스키마 단위 집계, 전체 bloat 추정, 유지 관리 상태
  - 🔧 **PostgreSQL 12-18**: 완전 호환, 확장 불필요
  - 🔄 **출력 변경 (3.5.7+)**: 크기에 `pg_class.relpages`에서 계산한 `*_estimated` 컬럼이 있습니다. 크기를 테이블 OID로 읽으므로, 모든 스키마에 `USAGE`가 없는 `pg_monitor` 같은 역할도 `permission denied for schema` 대신 결과를 받습니다. 다른 세션이 (테이블이나 그 인덱스 중 하나에 대해) ACCESS EXCLUSIVE 락을 잡고 있거나 기다리는 테이블은 도구를 기다리게 하지 않고 `locked`로 표시되며, 그런 테이블의 bloat 크기는 추정치를 사용합니다.
- **get_autovacuum_status**
  - "autovacuum 설정과 트리거 조건을 확인해 줘."
  - "즉시 autovacuum 조치가 필요한 테이블을 보여 줘."
  - "public 스키마의 autovacuum 임계값 비율을 분석해 줘."
  - "autovacuum 트리거 지점에 가까운 테이블을 찾아 줘."
  - "모든 테이블의 autovacuum 임계값 비율을 분석해 줘."
  - "public 스키마에서 autovacuum 트리거 지점에 가까운 테이블을 찾아 줘."
  - "log 테이블 패턴의 autovacuum 상태를 확인해 줘."
  - "ecommerce 데이터베이스의 autovacuum 긴급도 분석을 보여 줘."
  - "dead tuple 비율이 autovacuum 임계값에 가까운 테이블을 모니터링해 줘."
  - 📋 **기능**: 트리거 임계값 분석, 긴급도 분류, 설정 상태
  - 🔧 **PostgreSQL 12-18**: 완전 호환, 확장 불필요
  - 💡 **사용법**: pg_stat_user_tables를 쓰는 확장 비의존 autovacuum 모니터링
  - 🔄 **출력 변경 (3.5.7+)**: 크기에 `pg_class.relpages`에서 계산한 `*_estimated` 컬럼이 있습니다. 크기를 테이블 OID로 읽으므로, 모든 스키마에 `USAGE`가 없는 `pg_monitor` 같은 역할도 `permission denied for schema` 대신 결과를 받습니다. 다른 세션이 (테이블이나 그 인덱스 중 하나에 대해) ACCESS EXCLUSIVE 락을 잡고 있거나 기다리는 테이블은 도구를 기다리게 하지 않고 `locked`로 표시되며, 그런 테이블의 bloat 크기는 추정치를 사용합니다.
- **get_autovacuum_activity**
  - "지난 48시간의 autovacuum 활동 패턴을 보여 줘."
  - "autovacuum 실행 빈도와 타이밍을 모니터링해 줘."
  - "autovacuum 패턴이 불규칙한 테이블을 찾아 줘."
  - "최근 autovacuum과 autoanalyze 이력을 분석해 줘."
  - "지난 7일간 public 스키마의 autovacuum 활동을 확인해 줘."
  - "최근 autovacuum 활동이 없는 테이블을 보여 줘."
  - "스키마별 autovacuum 작업량 분포를 모니터링해 줘."
  - "autovacuum 빈도가 매우 높은 테이블을 찾아 줘."
  - 📋 **기능**: 활동 패턴, 실행 빈도, 타이밍 분석
  - 🔧 **PostgreSQL 12-18**: 완전 호환, 확장 불필요
  - 💡 **사용법**: autovacuum 이력 패턴 분석
  - 🔄 **출력 변경 (3.5.7+)**: 크기에 `pg_class.relpages`에서 계산한 `*_estimated` 컬럼이 있습니다. 크기를 테이블 OID로 읽으므로, 모든 스키마에 `USAGE`가 없는 `pg_monitor` 같은 역할도 `permission denied for schema` 대신 결과를 받습니다. 다른 세션이 (테이블이나 그 인덱스 중 하나에 대해) ACCESS EXCLUSIVE 락을 잡고 있거나 기다리는 테이블은 도구를 기다리게 하지 않고 `locked`로 표시되며, 그런 테이블의 bloat 크기는 추정치를 사용합니다.
- **get_running_vacuum_operations**
  - "지금 실행 중인 VACUUM과 ANALYZE 작업을 보여 줘."
  - "활성 유지 관리 작업과 진행 상황을 모니터링해 줘."
  - "쿼리를 막고 있는 VACUUM 작업이 있는지 확인해 줘."
  - "오래 실행되는 유지 관리 작업을 찾아 줘."
  - "ecommerce 데이터베이스에서 오래 실행되는 유지 관리 작업을 찾아 줘."
  - "실행 중인 모든 유지 관리 작업의 실시간 상태를 보여 줘."
  - "VACUUM FULL 작업과 그 영향 수준을 모니터링해 줘."
  - 📋 **기능**: 실시간 작업 상태, 경과 시간, 영향 수준, 프로세스 상세
  - 🔧 **PostgreSQL 12-18**: 완전 호환, 확장 불필요
  - 💡 **사용법**: pg_stat_activity를 쓰는 실시간 유지 관리 모니터링
  - 🔄 **출력 변경 (3.5.7+)**: `target_table`은 `pg_stat_progress_*` 뷰에서 가져온 테이블 이름을 보여 주며(전에는 `VACUUM`/`ANALYZE` 키워드를 보여 줌), 새 `phase`, `progress_percent`, `wait_event_type`, `wait_event` 컬럼과 PG 18+의 `delay_time_ms`(cost 기반 지연 sleep; `track_cost_delay_timing`이 켜져 있지 않으면 0)가 있습니다. VACUUM FULL/CLUSTER, CREATE INDEX/REINDEX, autovacuum worker가 포함됩니다. 락을 기다리는 작업처럼 아직 progress 뷰에 없는 작업은 `not started`로 표시됩니다. ANALYZE 진행 상황은 PG 13+가 필요합니다.
- **get_vacuum_effectiveness_analysis**
  - "VACUUM 효과와 유지 관리 패턴을 분석해 줘."
  - "수동 VACUUM과 autovacuum의 효율을 비교해 줘."
  - "유지 관리 패턴이 최적이 아닌 테이블을 찾아 줘."
  - "VACUUM 빈도와 테이블 활동 비율을 확인해 줘."
  - "public 스키마에서 유지 관리 패턴이 최적이 아닌 테이블을 찾아 줘."
  - "유지 관리 효과가 낮은 테이블을 찾아 줘."
  - "모든 스키마의 유지 관리 패턴 분석을 보여 줘."
  - "VACUUM 일정을 개선해야 하는 테이블을 찾아 줘."
  - 📋 **기능**: 유지 관리 패턴 분석, 효과 평가, DML 대비 VACUUM 비율
  - 🔧 **PostgreSQL 12-18**: 완전 호환, 확장 불필요
  - 💡 **사용법**: 기존 통계를 이용한 전략적 VACUUM 분석
  - 🔄 **출력 변경 (3.5.7+)**: 크기에 `pg_class.relpages`에서 계산한 `*_estimated` 컬럼이 있습니다. 크기를 테이블 OID로 읽으므로, 모든 스키마에 `USAGE`가 없는 `pg_monitor` 같은 역할도 `permission denied for schema` 대신 결과를 받습니다. 다른 세션이 (테이블이나 그 인덱스 중 하나에 대해) ACCESS EXCLUSIVE 락을 잡고 있거나 기다리는 테이블은 도구를 기다리게 하지 않고 `locked`로 표시되며, 그런 테이블의 bloat 크기는 추정치를 사용합니다.
- **get_lock_monitoring**
  - "현재 모든 락과 대기 중인(blocked) 세션을 보여 줘."
  - "granted=false 필터로 대기 중인 세션만 보여 줘."
  - "username 필터로 특정 사용자의 락을 모니터링해 줘."
  - "mode 필터로 exclusive 락을 확인해 줘."
- **get_wal_status**
  - "WAL 상태와 아카이빙 정보를 보여 줘."
  - "WAL 생성량과 현재 LSN 위치를 모니터링해 줘."
- **get_replication_status**
  - "복제 연결과 지연 상태를 확인해 줘."
  - "복제 슬롯과 WAL receiver 상태를 모니터링해 줘."
  - "복제 상태를 보여 줘(PG12-18 버전 호환)."
  - "복제가 활성인지, standby 서버가 연결되어 있는지 확인해 줘."
  - 🔄 **출력 변경 (3.5.7+)**: PostgreSQL 13–15 standby에서 WAL receiver의 `written_lsn`과 `flushed_lsn`이 `None` 대신 값을 보여 주고, PostgreSQL 12에서는 `flushed_lsn`이 `received_lsn`을 보여 줍니다.
- **get_database_stats**
  - "종합 데이터베이스 성능 지표를 보여 줘."
  - "트랜잭션 커밋 비율과 I/O 통계를 분석해 줘."
  - "버퍼 캐시 hit ratio와 임시 파일 사용량을 모니터링해 줘."
  - "데이터베이스 전체 성능 통계를 보여 줘."
  - "모든 데이터베이스의 트랜잭션 커밋 비율을 분석해 줘."
  - "버퍼 캐시 hit ratio와 I/O 통계를 확인해 줘."
  - "임시 파일 사용량과 deadlock 횟수를 모니터링해 줘."
- **get_bgwriter_stats**
  - "체크포인트 성능과 타이밍을 분석해 줘."
  - "체크포인트 성능을 보여 줘."
  - "background writer 효율 통계를 보여 줘."
  - "버퍼 할당과 fsync 패턴을 모니터링해 줘."
  - "background writer 효율과 버퍼 통계를 보여 줘."
  - "체크포인트 스케줄링 패턴을 모니터링해 줘."
  - "버퍼 할당과 fsync 성능을 확인해 줘."
  - "예약된 체크포인트와 요청된 체크포인트의 비율을 모니터링해 줘."
  - 🔄 **출력 변경 (3.5.5+)**: PostgreSQL 17+에서 `Background Writer (PG17+)` 행의 체크포인트 컬럼은 background writer에 해당하지 않으므로 `0` 대신 `NULL`입니다.
- **get_user_functions_stats**
  - "사용자 정의 함수 성능을 분석해 줘."
  - "함수 호출 횟수와 실행 시간을 보여 줘."
  - "사용자 정의 함수의 성능 병목을 찾아 줘."
  - "느리거나 자주 호출되는 함수를 찾아 줘."
  - "함수 성능 병목을 모니터링해 줘."
  - ⚠️ **필요 조건**: postgresql.conf의 `track_functions = pl`
- **get_table_io_stats**
  - "테이블 I/O 성능과 버퍼 hit ratio를 분석해 줘."
  - "버퍼 캐시 성능이 나쁜 테이블을 찾아 줘."
  - "TOAST 테이블 I/O 통계를 모니터링해 줘."
  - "public 스키마 테이블의 디스크 읽기와 버퍼 캐시 hit를 비교해 줘."
  - 💡 **보강 조건**: 정확한 시간 측정을 위해 `track_io_timing = on`
  - 🔄 **출력 변경 (3.5.5+)**: 인덱스가 없는 테이블도 나열되며(전에는 활동 필터가 제외함), `total_disk_reads`는 없는 인덱스 카운터를 0으로 셉니다. 인덱스가 없는 테이블의 `index_hit_ratio_percent`와 TOAST 테이블이 없는 테이블의 `toast_hit_ratio_percent`는 `0` 대신 `NULL`입니다.
- **get_index_io_stats**
  - "인덱스 I/O 성능과 버퍼 효율을 보여 줘."
  - "디스크 I/O를 과하게 일으키는 인덱스를 찾아 줘."
  - "인덱스의 캐시 친화성 패턴을 모니터링해 줘."
  - "특정 스키마의 인덱스 버퍼 hit ratio를 분석해 줘."
  - 💡 **보강 조건**: 정확한 시간 측정을 위해 `track_io_timing = on`
- **get_database_conflicts_stats**
  - "standby 서버의 복제 충돌을 확인해 줘."
  - "충돌 유형과 해결 통계를 분석해 줘."
  - "standby 서버의 쿼리 취소 패턴을 모니터링해 줘."
  - "WAL 생성량과 현재 LSN 위치를 모니터링해 줘."
  - "standby 서버의 복제 충돌을 확인해 줘."
  - "복제 슬롯과 WAL receiver 상태를 모니터링해 줘."
- **get_replication_status**
  - "복제 연결과 지연 상태를 확인해 줘."
  - "복제 슬롯과 WAL receiver 상태를 모니터링해 줘."

## 🚀 버전 인식 도구 (자동 적응)

- **get_io_stats** (신규!)
  - "종합 I/O 통계를 보여 줘." (PostgreSQL 16+는 상세 분류 제공)
  - "I/O 통계를 분석해 줘."
  - "버퍼 캐시 효율과 I/O 타이밍을 분석해 줘."
  - "backend 유형과 context별 I/O 패턴을 모니터링해 줘."
  - 📈 **PG16+**: 타이밍, backend 유형, context를 포함한 전체 pg_stat_io
  - 📊 **PG12-15**: 버퍼 hit ratio를 보여 주는 기본 pg_statio_* 대체 방식
  - 📈 **PG18+**: 정확한 I/O 크기 추적을 위한 바이트 단위 I/O 컬럼(`read_bytes`, `write_bytes`, `extend_bytes`) 추가
  - 🔄 **출력 변경 (3.5.5+)**: PostgreSQL 12-15에서 인덱스나 TOAST 테이블이 없는 테이블도 나열되고 실제 I/O로 순위가 매겨집니다(전에는 제외됨). PostgreSQL 16+에서는 그 행에서 `reads`나 `hits`를 추적하지 않으면 `hit_ratio_percent`가 `0` 대신 `NULL`입니다.
- **get_bgwriter_stats** (개선!)
  - "background writer와 체크포인트 성능을 보여 줘."
  - 📈 **PG17+**: `pg_stat_checkpointer`로 checkpointer와 bgwriter 통계 분리
  - 📊 **PG12-16**: 합쳐진 bgwriter 통계(checkpointer 데이터 포함)
  - 📈 **PG18+**: completed_checkpoints와 slru_buffers_written 컬럼 추가
- **get_server_info** (개선!)
  - "서버 버전과 호환 기능을 보여 줘."
  - "서버 호환성을 확인해 줘."
  - "이 PostgreSQL 버전에서 쓸 수 있는 MCP 도구를 확인해 줘."
  - "기능 사용 가능 매트릭스와 업그레이드 권고를 보여 줘."
- **get_all_tables_stats** (개선!)
  - "모든 테이블의 종합 통계를 보여 줘." (PG12-18 버전 호환)
  - "include_system=true 파라미터로 시스템 테이블을 포함해 줘."
  - "테이블 접근 패턴과 유지 관리 필요성을 분석해 줘."
  - "모든 사용자 테이블의 종합 통계를 보여 줘(PG12-18 버전 호환)."
  - "include_system=true로 시스템 테이블을 통계 분석에 포함해 줘."
  - "dead tuple 비율과 테이블 활동을 모니터링해 줘."
  - "vacuum 이후 insert 통계를 보여 줘(PG13+ 전용)."
  - 📈 **PG13+**: 최적의 유지 관리 일정을 위해 vacuum 이후 insert 수(`n_ins_since_vacuum`) 추적
  - 📊 **PG12**: 지원하지 않는 컬럼은 NULL로 두는 호환 모드
  - 📈 **PG18+**: 유지 관리 소요 시간 추적용 VACUUM 시간 컬럼(`total_vacuum_time`, `total_autovacuum_time`, `total_analyze_time`, `total_autoanalyze_time`)
- **get_wait_events** (신규!)
  - "대기 이벤트 유형과 설명을 보여 줘."
  - "이 PostgreSQL 버전에서 쓸 수 있는 대기 이벤트는 뭐야?"
  - "사용 가능한 대기 이벤트 유형과 설명을 나열해 줘."
  - "Lock 유형으로 거른 대기 이벤트를 보여 줘."
  - 📈 **PG17+**: 전체 설명이 있는 기본 `pg_wait_events` 카탈로그
  - 📊 **PG12-16**: 유형별로 묶은 `pg_stat_activity`의 현재 대기로 대체
- **get_wal_summarizer_status** (신규! PG 17+)
  - "증분 백업용 WAL summarizer 상태를 보여 줘."
  - "WAL 요약 진행 상황을 모니터링해 줘."
  - "증분 백업용 WAL summarizer 상태를 모니터링해 줘."
  - "WAL summarizer 진행 상황과 설정을 확인해 줘."
  - 📈 **PG17+**: `pg_get_wal_summarizer_state()`를 통한 WAL summarizer 모니터링
  - ❌ **PG12-16**: 사용 불가(안내 메시지 반환)
  - 🔄 **출력 변경 (3.5.4+)**: state나 summaries 쿼리가 실패하면 고정된 "unavailable" 문구 대신 PostgreSQL 오류와 함께 보고합니다(`WAL summarizer state query failed: ...`, `WAL summaries query failed: ...`).
- **get_async_io_status** (신규! PG 18+)
  - "비동기 I/O 서브시스템 상태를 보여 줘."
  - "비동기 I/O 작업을 위한 pg_aios를 모니터링해 줘."
  - "비동기 I/O 서브시스템 상태를 모니터링해 줘."
  - "I/O 작업 모니터링용 pg_aios 뷰를 보여 줘."
  - 📈 **PG18+**: 비동기 I/O 모니터링용 `pg_aios` 뷰
  - ❌ **PG12-17**: 사용 불가(안내 메시지 반환)
  - 🔄 **출력 변경 (3.5.4+)**: `pg_aios` 쿼리가 실패하면 `pg_aios view unavailable` 대신 오류와 함께 보고합니다(`pg_aios query failed: ...`). `pg_read_all_stats`가 없는 역할은 `permission denied for view pg_aios`를 받습니다.
- **get_per_backend_io_stats** (신규! PG 18+)
  - "backend별 I/O와 WAL 통계를 보여 줘."
  - "개별 backend 프로세스별 I/O 패턴을 분석해 줘."
  - 📈 **PG18+**: WAL 통계를 포함한 backend별 I/O 통계
  - ❌ **PG12-17**: 사용 불가(안내 메시지 반환)
  - 🔄 **출력 변경 (3.5.4+)**: I/O 시간 컬럼 이름이 `*_time_ms`이며 소수점 2자리로 반올림한 밀리초로 표시됩니다. PostgreSQL 18에서 WAL 섹션이 다시 표시되며, WAL 쿼리가 실패하면 오류와 함께 보고합니다(`Per-backend WAL stats query failed: ...`).

- **get_configuration_advisor** (신규!)
  - "모든 카테고리에 대해 get_configuration_advisor를 10초 동안 실행하고, 관찰된 문제와 추가로 확인할 사항을 구분해 줘."
  - "성능을 높이려면 어떤 PostgreSQL 설정부터 봐야 하고, 이유는 뭐야?"
  - "메모리와 연결 설정이 현재 부하에 맞아? 무엇을 튜닝해야 하고, 바꿀 때 무엇을 조심해야 해?"
  - "30초 측정 구간으로 체크포인트와 WAL 설정을 점검해 줘."
  - "ecommerce 데이터베이스의 autovacuum 설정과 트랜잭션 ID wraparound 위험을 점검해 줘."
  - "지금 임시 파일을 가장 많이 쓰는 쿼리는 뭐고, 원인이 work_mem이야?"
  - 📋 **기능**: 샘플링 구간의 카운터 증분과 비교해 점검한 설정, 항목별 상태와 근거, 설정별 적용 방법(restart/reload/SET), `pg_stat_statements`가 설치되어 있으면 수치 뒤의 statement; [Configuration advisor](configuration-advisor.ko.md) 참고
  - 📈 **PG14+**: WAL 레코드, full page image, `wal_buffers_full`; **PG16+**: 프로세스 유형별 I/O; **PG17+**: standby의 restartpoint; **PG18+**: WAL I/O와 parallel worker 실행; **PG13+**: insert 기반 autovacuum 트리거

## 🟡 확장 의존 도구

- **get_pg_stat_statements_top_queries** (`pg_stat_statements` 필요)
  - "가장 느린 쿼리 10개를 보여 줘."
  - "inventory 데이터베이스의 느린 쿼리를 분석해 줘."
  - "ecommerce 데이터베이스의 느린 쿼리를 분석해 줘."
  - "가장 느린 쿼리 20개를 보여 줘."
  - "자원을 가장 많이 쓰는 쿼리를 찾아 줘."
  - "쿼리 실행 패턴을 모니터링해 줘."
  - "쿼리별 캐시 hit ratio를 보여 줘."
  - 📈 **버전 호환**: PG12는 `total_time` → `total_exec_time` 매핑을, PG13+는 원래 컬럼을 사용
  - 💡 **버전 간 호환**: PostgreSQL 12-18 호환을 위해 쿼리 구조를 자동으로 조정
  - 📈 **PG17+ / PG18+**: `stats_since`(PG17+)와 `parallel_workers`(PG18+) 추가
  - 🔄 **출력 변경 (3.5.4+)**: `*_exec_time`과 `*blk_read_time`/`*blk_write_time`을 형식화하기 전에 밀리초에서 변환합니다. 이전 버전은 이 값을 1000배 크게 보여 주었습니다(예: 4초를 `1.11h`로).
  - 🔄 **출력 변경 (3.5.7+)**: 컬럼은 서버 버전이 아니라 조회하는 데이터베이스에 설치된 `pg_stat_statements` 버전을 따르므로, `pg_upgrade` 후 `ALTER EXTENSION pg_stat_statements UPDATE` 전에도 도구가 동작합니다(예: PostgreSQL 18에서 1.11). 확장은 기본 데이터베이스 대신 `database_name`에서 확인하며, 그곳에 없으면 SQL 오류 대신 그렇다고 알려 줍니다.
- **get_pg_stat_monitor_recent_queries** (선택, `pg_stat_monitor` 사용)
  - "최근 쿼리를 실시간으로 보여 줘."
  - "지난 5분간의 쿼리 활동을 모니터링해 줘."
  - "최근 쿼리 15개를 상세 통계와 함께 모니터링해 줘."
  - "ecommerce 데이터베이스의 최근 쿼리를 추적해 줘."
  - 📈 **버전 호환**: PG12는 `total_time` → `total_exec_time` 매핑을, PG13+는 원래 컬럼을 사용
  - 💡 **버전 간 호환**: PostgreSQL 12-18 호환을 위해 쿼리 구조를 자동으로 조정
  - 🔄 **출력 변경 (3.5.4+)**: `total_exec_time`과 `mean_exec_time`을 형식화하기 전에 밀리초에서 변환합니다(이전 버전은 1000배 크게 보여 줌).
  - 🔄 **출력 변경 (3.5.7+)**: 확장은 기본 데이터베이스 대신 `database_name`에서 확인합니다.

## 🔧 고급 사용 예시

**다중 데이터베이스 분석**
- "데이터베이스 간 테이블 크기를 비교해 줘."
- "database_name 파라미터로 여러 데이터베이스의 성능을 모니터링해 줘."
- "특정 데이터베이스의 느린 쿼리를 분석해 줘."
- "특정 데이터베이스의 인덱스 효율을 확인해 줘."

**스키마 분석**
- "ecommerce 데이터베이스 products 테이블의 상세 스키마를 모든 제약 조건과 함께 보여 줘."
- "ecommerce 데이터베이스 sales.orders 테이블의 테이블 관계와 외래 키 의존 관계를 분석해 줘."
- "inventory 데이터베이스 inventory_items 테이블의 전체 컬럼 정보를 데이터 타입과 함께 알려 줘."
- "hr_system 데이터베이스 employees 테이블의 모든 인덱스와 제약 조건을 보여 줘."
- "ecommerce 데이터베이스 sales 스키마의 모든 테이블 구조를 검토해 줘."
- "여러 데이터베이스의 테이블 스키마를 비교해 줘."

**성능 심층 분석**
- "사용되지 않는 인덱스를 찾아 줘."
- "최근 쿼리 활동을 분석해 줘."
- "성능 병목을 찾아 줘."
- "캐시 hit ratio를 분석해 줘."
- "쿼리 실행 패턴을 모니터링해 줘."

**용량 계획**
- "데이터베이스 크기와 증가 추세를 분석해 줘."
- "가장 큰 테이블과 인덱스를 찾아 줘."
- "스키마별 디스크 사용량을 검토해 줘."
- "저장 용량 요구 사항을 계획해 줘."

**설정 문제 해결**
- "연결 관련 설정을 검색해 줘."
- "로깅 설정을 찾아 줘."
- "특정 파라미터를 확인해 줘."

**💡 팁**: 모든 도구는 `database_name` 파라미터로 다중 데이터베이스 작업을 지원합니다. 이를 통해 PostgreSQL superuser는 MCP 서버 인스턴스 하나에서 여러 데이터베이스를 분석하고 모니터링할 수 있습니다.

## 📸 스크린샷 예시

이 스크린샷은 이 서버의 이전 버전으로 찍었으므로, 현재 출력 컬럼과 문구는 다를 수
있습니다.

**OpenWebUI (gpt-4.1, MCPO 경유):** "Show tables needing immediate autovacuum
attention." 모델이 `get_autovacuum_status`를 호출하고, autovacuum 임계값에
얼마나 가까운지에 따라 테이블 순위를 매깁니다.

![OpenWebUI의 autovacuum 점검](../img/screenshot-005.png)

**Claude Desktop (Claude Sonnet 4, 2025-08-23):** "Show all active connections
in a clear and readable html table format." 모델이 `get_active_connections`를
호출하고 결과를 HTML artifact로 보여 줍니다.

![Claude Desktop에서 HTML 표로 본 활성 연결](../img/screenshot-claude-desktop-airflow-connections-html.png)

**OpenWebUI (gpt-4.1, MCPO 경유):** "Find all memory-related configuration
settings." 모델이 `get_postgresql_config`를 호출하고 메모리 설정을 단위, context,
source와 함께 나열합니다.

![OpenWebUI의 메모리 설정](../img/screenshot-001.png)

**Claude Desktop (Claude Sonnet 4):** "Show PostgreSQL configuration parameter
for shared_buffers." 모델이 설정 하나에 대해 `get_postgresql_config`를 호출하고
값을 설명합니다.

![Claude Desktop의 shared_buffers](../img/screenshot-claude-desktop-question-001.png)

**OpenWebUI (gpt-4.1, MCPO 경유):** "Show top 10 slowest queries." 모델이
`get_pg_stat_statements_top_queries`를 호출합니다. 이 스크린샷(2025-08-22)은
실행 시간을 1000배 크게 보여 주던 3.5.4 이전에 찍은 것이므로, `8.26m`과 `11.30s`는
실제 소요 시간이 아닙니다. 위의 이 도구 출력 변경 내용을 참고하세요.

![OpenWebUI의 느린 쿼리, 3.5.4 이전](../img/screenshot-004.png)

**OpenWebUI (gpt-4.1, MCPO 경유):** "Compare table sizes across databases."
모델이 `get_database_list`를 호출해 테이블 크기가 아니라 데이터베이스 크기를
비교했습니다. 테이블을 비교하려면 도구 이름을 지정하거나 데이터베이스별로
요청하세요. 예: "Use get_table_size_info for the ecommerce and inventory
databases."

![OpenWebUI의 데이터베이스 크기](../img/screenshot-002.png)

**Claude Desktop (Claude Sonnet 4):** "Show all relationships for customers
table in ecommerce database as a Mermaid diagram." Claude Desktop은 도구 결과를
Mermaid 다이어그램으로 보여 줄 수 있습니다. 다만 이 스크린샷에서는 첫 답변 문장에
나오듯 모델이 도구를 호출하지 않고 일반적인 이커머스 스키마를 그렸으므로,
다이어그램은 데이터베이스에서 온 것이 아닙니다. 실제 외래 키를 반영하려면
`get_table_relationships`를 사용하라고 요청하세요.

![도구 호출 없이 그린 Claude Desktop의 Mermaid 다이어그램](../img/screenshot-claude-desktop-mermaid-diagram.png)
