[English](configuration.md) | **Korean**

# 설정

MCP 서버의 명령줄 옵션과 환경 변수, 그리고 Docker Compose 파일이 쓰는 변수입니다.
HTTP용 Bearer 인증은 [보안 가이드](security.ko.md)에서 설명합니다.

## 명령줄 인자

- `--type`: 전송 방식(`stdio` 또는 `streamable-http`) - 기본값: `stdio`
- `--host`: HTTP 전송의 호스트 주소 - 기본값: `127.0.0.1`
- `--port`: HTTP 전송의 포트 번호 - 기본값: `8000`
- `--auth-enable`: streamable-http 모드에서 Bearer 토큰 인증 사용 - 기본값: `false`
- `--secret-key`: Bearer 토큰 인증용 비밀 키(인증을 켜면 필수)
- `--log-level`: 로그 수준(DEBUG, INFO, WARNING, ERROR, CRITICAL) - 기본값: `INFO`

**Streamable HTTP는 세션 없이(stateless HTTP) 동작합니다.** 서버는 `Mcp-Session-Id`를
발급하지 않고 각 POST 요청을 독립적으로 처리합니다. 그래서 서버가 재시작된 뒤에도
클라이언트와 MCPO 같은 프록시가 오래된 세션 ID 때문에 실패하지 않고 계속 동작합니다.
`/mcp`에 대한 `GET`과 `DELETE`는 `405 Method Not Allowed`를 반환합니다. 세션이
필요한 기능은 이 모드에서 쓸 수 없습니다: 서버에서 클라이언트로의 요청(sampling,
elicitation, roots), 독립 스트림의 알림(`list_changed` 등), 스트림 재개, 세션별
상태. 이 서버의 도구는 이 중 어느 것도 쓰지 않습니다.

## 환경 변수

| 변수 | 설명 | 기본값 | 프로젝트 기본값 |
|----------|-------------|---------|-----------------|
| `PYTHONPATH` | Python 모듈 검색 경로(개발 모드에서만 필요) | - | `/app/src` |
| `MCPO_CONFIG_FILE` | Docker Compose가 마운트하는, Git이 무시하는 로컬 MCPO 설정 파일 | `mcp-config.json.http.local` | `mcp-config.json.http.local` |
| `MCP_LOG_LEVEL` | 서버 로그 수준(DEBUG, INFO, WARNING, ERROR) | `INFO` | `INFO` |
| `FASTMCP_TYPE` | MCP 전송 프로토콜(CLI는 stdio, 웹은 streamable-http) | `stdio` | `streamable-http` |
| `FASTMCP_HOST` | HTTP 서버 바인드 주소(모든 인터페이스는 0.0.0.0) | `127.0.0.1` | `0.0.0.0` |
| `FASTMCP_PORT` | MCP 통신용 HTTP 서버 포트 | `8000` | `8000` |
| `REMOTE_AUTH_ENABLE` | streamable-http 모드에서 Bearer 토큰 인증 사용(정의되지 않았거나 null·빈 값이면 `false`) | `false` | `false` |
| `REMOTE_SECRET_KEY` | Bearer 토큰 인증용 비밀 키(인증을 켜면 필수) | - | 비어 있음 |
| `PGSQL_VERSION` | Docker 이미지를 고를 PostgreSQL 메이저 버전 | `16` | `16` |
| `PGDATA` | Docker 컨테이너 안의 PostgreSQL 데이터 디렉터리(**수정하지 마세요**) | `/var/lib/postgresql/data` | `/data/db` |
| `POSTGRES_HOST` | PostgreSQL 서버 호스트 이름 또는 IP 주소 | `127.0.0.1` | `host.docker.internal` |
| `POSTGRES_PORT` | PostgreSQL 서버 포트 번호 | `5432` | `15432` |
| `POSTGRES_USER` | PostgreSQL 연결 사용자 이름(읽기 권한 필요) | `postgres` | `postgres` |
| `POSTGRES_PASSWORD` | PostgreSQL 사용자 비밀번호(특수 문자 지원) | `changeme` | `changeme` |
| `POSTGRES_DB` | 연결의 기본 데이터베이스 이름 | `testdb` | `ecommerce` |
| `POSTGRES_APPLICATION_NAME` | `pg_stat_activity`와 로그의 `%a`에 표시되는 서버 세션 이름. ProxySQL은 이를 `proxysql`로 바꿈 | `mcp-postgresql-ops` | - |
| `POSTGRES_STATEMENT_TIMEOUT` | 쿼리 하나의 최대 실행 시간. 밀리초 또는 단위(`ms`, `s`, `min`, `h`, `d`)를 붙인 값(예: `30s`). 아래 설명 참고 | - (PostgreSQL 서버의 설정이 적용됨) | - |
| `POSTGRES_MAX_CONNECTIONS` | PostgreSQL `max_connections` 설정값 | `200` | `200` |
| `DOCKER_BIND_ADDRESS` | Docker가 포트를 게시할 호스트 주소 | `127.0.0.1` | `127.0.0.1` |
| `DOCKER_EXTERNAL_PORT_OPENWEBUI` | Open WebUI 컨테이너의 호스트 포트 매핑 | `8080` | `3003` |
| `DOCKER_EXTERNAL_PORT_MCP_SERVER` | MCP 서버 컨테이너의 호스트 포트 매핑 | `8080` | `18003` |
| `DOCKER_EXTERNAL_PORT_MCPO_PROXY` | MCPO 프록시 컨테이너의 호스트 포트 매핑 | `8000` | `8003` |
| `DOCKER_INTERNAL_PORT_POSTGRESQL` | PostgreSQL 컨테이너 내부 포트 | `5432` | `5432` |

**참고**: `POSTGRES_DB`는 특정 데이터베이스를 지정하지 않았을 때 작업 대상이 되는
기본 데이터베이스입니다. Docker 환경에서 기본값이 아닌 이름으로 설정하면,
PostgreSQL을 처음 시작할 때 이 데이터베이스가 자동으로 만들어집니다.

**쿼리 실행 시간 제한**: `POSTGRES_STATEMENT_TIMEOUT`을 설정하면 각 쿼리는 자체 트랜잭션에서
`SET LOCAL statement_timeout`을 걸고 실행됩니다. 그래서 pooler를 거쳐도 동작하며 다른
클라이언트에는 영향을 주지 않습니다. 더 오래 실행되는 쿼리는 PostgreSQL이 취소하고, 도구는
`canceling statement due to statement timeout` 오류를 반환합니다. `0`은 PostgreSQL 서버에
설정된 값이 있어도 제한을 끕니다. 값이 잘못되면 MCP 서버가 시작되지 않습니다. 이 변수를
설정하면 `get_postgresql_config`는 `statement_timeout`에 이 값을 source `session`으로
표시하며, `reset_val`은 세션이 시작될 때의 값입니다.
2s 미만으로 설정하면 락을 기다리는 쿼리도 2초 lock timeout보다 먼저 취소되므로, 재시도되지
않고 오류에 `get_lock_monitoring` 안내도 나오지 않습니다.

**PostgreSQL로의 TLS**: 서버는 asyncpg로 연결하며, asyncpg는 아래 libpq 환경 변수를
읽습니다. `POSTGRES_*` 변수와 함께 설정하세요.

- `PGSSLMODE`: `disable`, `allow`, `prefer`(기본값: 서버가 TLS를 제공하면 사용),
  `require`, `verify-ca`, `verify-full`.
- `PGSSLROOTCERT`: `verify-ca`와 `verify-full`이 쓰는 CA 인증서 파일. 설정하지 않으면
  기본값은 `~/.postgresql/root.crt`입니다.

`verify-full`에서는 `POSTGRES_HOST`가 서버 인증서의 호스트 이름과 일치해야 합니다.

**포트 설정**: 내장 PostgreSQL 컨테이너는 포트 매핑 `15432:5432`를 씁니다.
- `POSTGRES_PORT=15432`: 호스트 접근과 MCP 서버 연결에 쓰는 외부 포트
- `DOCKER_INTERNAL_PORT_POSTGRESQL=5432`: 컨테이너 내부 포트(PostgreSQL 기본값)
- 외부 PostgreSQL 서버를 쓸 때는 `POSTGRES_PORT`를 서버의 실제 포트에 맞추세요
