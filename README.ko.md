[English](README.md) | **Korean**

# MCP-PostgreSQL-Ops

> Claude와 같은 AI 어시스턴트에게 느린 쿼리, 락(lock), bloat, VACUUM, 인덱스,
> 복제, WAL, 용량에 대한 읽기 전용 PostgreSQL 관측 기능을 제공합니다.

[![MCP Toplist](https://mcptoplist.com/badge/smithery%2Fcall518%2Fmcp-postgresql-ops.svg)](https://mcptoplist.com/server/smithery%2Fcall518%2Fmcp-postgresql-ops)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)
![Python](https://img.shields.io/badge/Python-3776AB?style=flat&logo=python&logoColor=white)
![Docker Pulls](https://img.shields.io/docker/pulls/call518/mcp-server-postgresql-ops)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-12--18-4169E1?style=flat&logo=postgresql&logoColor=white)

[![Deploy to PyPI with tag](https://github.com/call518/MCP-PostgreSQL-Ops/actions/workflows/pypi-publish.yml/badge.svg)](https://github.com/call518/MCP-PostgreSQL-Ops/actions/workflows/pypi-publish.yml)
![PyPI](https://img.shields.io/pypi/v/MCP-PostgreSQL-Ops?label=pypi%20package)
![PyPI - Downloads](https://img.shields.io/pypi/dm/MCP-PostgreSQL-Ops)

---

## MCP-PostgreSQL-Ops란?

MCP-PostgreSQL-Ops는 Claude, OpenWebUI 등 MCP 클라이언트가 자연어 질문으로
PostgreSQL 서버를 살펴볼 수 있게 해 줍니다. "지금 VACUUM이 필요한 테이블은?"
같은 요청을 미리 정의된 읽기 전용 SQL 쿼리로 바꿔 실행하고, 데이터베이스를
진단하는 데 필요한 근거를 돌려줍니다.

- **읽기 전용 도구:** 임의 SQL 실행이나 데이터를 바꾸는 작업이 없습니다.
- **PostgreSQL 12–18:** 버전마다 다른 뷰와 컬럼을 자동으로 감지합니다.
- **확장 없이도 유용:** 핵심 모니터링은 바로 동작하고, `pg_stat_statements`와
  `pg_stat_monitor`가 있으면 쿼리 분석이 추가됩니다.
- **Configuration advisor(설정 진단):** 짧은 측정 구간 동안 관측한 활동과
  설정을 비교하고, 각 진단 결과를 근거와 판단 기준과 함께 보고합니다.
- **배포 방식 선택:** Claude Desktop 확장을 설치하거나, `uvx`로 실행하거나,
  OpenWebUI를 HTTP MCP 서버에 직접 연결할 수 있습니다.

AI가 생성한 코드 설명은 다음에서 볼 수 있습니다.
[![Ask DeepWiki](https://img.shields.io/badge/Ask-DeepWiki-blue)](https://deepwiki.com/call518/MCP-PostgreSQL-Ops)

## 무엇을 물어볼 수 있나요?

```text
현재 활성 연결과 대기 중인(blocked) 세션을 보여 줘
실행 시간을 가장 많이 쓰는 쿼리는?
bloat가 큰 테이블을 찾고 무엇부터 손봐야 하는지 설명해 줘
VACUUM이나 autovacuum 튜닝이 필요한 테이블은?
사용되지 않거나 비효율적인 인덱스를 보여 줘
복제, WAL, 체크포인트, 백그라운드 프로세스를 점검해 줘
데이터베이스 크기, 증가 추세, I/O 활동을 요약해 줘
이 워크로드에서 먼저 검토해야 할 PostgreSQL 설정은 무엇이고, 이유는?
ecommerce 스키마의 테이블 관계를 그려 줘
```

**더 많은 요청 예시:** [사용 가이드](docs/usage-guide.ko.md)에 영역별(성능, 상태
점검, 용량과 VACUUM, 구조, 문제 해결, 여러 단계 작업) 요청과 도구별 예시가
있습니다.

핵심 도구는 일반적인 카탈로그 접근 권한으로 동작합니다. 여러 데이터베이스에
걸친 넓은 가시성은 PostgreSQL 역할(role)의 권한에 따라 달라지므로, 운영 환경에서는
최소 권한의 모니터링 계정을 사용하세요.

**예시: 느린 쿼리의 근거와 권고 사항**

![Slow-query analysis](img/screenshot-000.png)

더 많은 예시는 [스크린샷 예시](docs/usage-guide.ko.md#-스크린샷-예시)와
[스크린샷과 사용 위키](https://github.com/call518/MCP-PostgreSQL-Ops/wiki)에
있습니다.

## 빠른 시작

MCP 서버를 실행하는 컴퓨터에서 접속할 수 있는 PostgreSQL 서버가 있거나, 포함된
데모 데이터베이스를 띄울 Docker가 필요합니다. 아래 세 방법 중 하나를 고르세요.
세 방법 모두 읽기 전용입니다.

<a id="claude-desktop-integration"></a>

### 방법 A: Claude Desktop MCPB 확장 (가장 빠름)

필요 조건: 확장을 지원하는 Claude Desktop, 그리고 Claude Desktop을 실행하는
컴퓨터에서 접속할 수 있는 PostgreSQL 서버.

1. 최신 [GitHub Release](https://github.com/call518/MCP-PostgreSQL-Ops/releases)를
   열고 `mcp-postgresql-ops-<version>.mcpb`를 내려받습니다.
2. Claude Desktop에서 **Settings → Extensions → Advanced settings →
   Install Extension…**을 열고 내려받은 파일을 선택합니다.
3. PostgreSQL 호스트, 포트, 사용자, 비밀번호, 기본 데이터베이스를 입력합니다.
4. Claude에게 물어봅니다: `Show the current active PostgreSQL connections.`

비밀번호 입력란은 민감 정보로 표시되며 Claude Desktop이 저장합니다. 확장은
서버를 로컬에서 `stdio`로 실행하며 HTTP 포트를 열지 않습니다.

### 방법 B: Claude Code CLI (명령 하나로 추가)

필요 조건: [Claude Code](https://code.claude.com/docs/en/setup),
[`uv`](https://docs.astral.sh/uv/getting-started/installation/), 그리고 Claude
Code를 실행하는 컴퓨터에서 접속할 수 있는 PostgreSQL 서버.

1. 연결 값을 실제 값으로 바꿔 터미널(bash 또는 zsh)에서 실행합니다.

   ```bash
   claude mcp add mcp-postgresql-ops --scope user \
     --env POSTGRES_HOST=127.0.0.1 \
     --env POSTGRES_PORT=5432 \
     --env POSTGRES_USER=postgres \
     --env POSTGRES_PASSWORD='your-password' \
     --env POSTGRES_DB=postgres \
     -- uvx --python 3.12 mcp-postgresql-ops --type stdio
   ```

2. 새 `claude` 세션을 시작하고 `/mcp`에서 `mcp-postgresql-ops`가 연결되었는지
   확인합니다. MCP 서버가 시작된다는 뜻이며, PostgreSQL 로그인 성공을 뜻하지는
   않습니다.
3. Claude에게 물어봅니다:
   `Use mcp-postgresql-ops to show the current active PostgreSQL connections.`

`--scope user`는 모든 프로젝트에서 서버를 쓸 수 있게 합니다. 생략하면 현재
프로젝트에만 추가됩니다. Claude Code는 비밀번호를 포함한 이 값들을
`~/.claude.json`에 저장하며, 명령이 셸 기록에 남을 수 있습니다. 서버를
제거하려면 `claude mcp remove mcp-postgresql-ops --scope user`를 실행하세요.

### 방법 C: 포함된 데모 데이터베이스와 OpenWebUI 0.13

필요 조건: Git, Compose 플러그인이 있는 Docker, 그리고 도구 호출(tool calling)을
지원하는 모델이 있는 OpenWebUI 모델 제공자.

**1. 설정**

```bash
git clone https://github.com/call518/MCP-PostgreSQL-Ops.git
cd MCP-PostgreSQL-Ops
cp .env.example .env
cp mcp-config.json.http mcp-config.json.http.local
chmod 600 mcp-config.json.http.local
openssl rand -hex 32   # 출력값을 WEBUI_SECRET_KEY로 사용
vi .env                # WEBUI_SECRET_KEY 설정, 필요하면 포트 조정
```

`.env.example`의 기본 자격 증명은 포함된 일회용 PostgreSQL 데모 전용입니다.
기존 데이터베이스나 외부에서 접속 가능한 데이터베이스에 재사용하지 마세요.

**2. 시작**

```bash
docker compose up -d
docker compose ps --all  # mcp-server가 healthy가 되고 init이 0으로 종료될 때까지 대기
```

OpenWebUI(`http://localhost:3003`), MCP 서버(`http://localhost:18003/mcp`),
선택 사항인 MCPO/OpenAPI 호환 엔드포인트(`http://localhost:8003`), 그리고
일회용 PostgreSQL 데모가 시작됩니다. 데모에는 ecommerce, analytics, inventory,
HR 데이터와 의도적으로 만든 bloat·인덱스 패턴이 들어 있습니다.

**3. 모델 제공자 연결**

1. `http://localhost:3003`을 열고 관리자 계정을 만듭니다.
2. **Settings → Admin → Connections**에서 URL `https://api.openai.com/v1`,
   OpenAI API 키(Auth **Bearer**), **API Type** **Chat Completions**로 OpenAI API
   연결을 추가하고 저장합니다. Docker 호스트의 Ollama를 쓰려면
   [OpenWebUI 가이드](docs/openwebui-guide.ko.md#docker-compose-스택)를 보세요.
3. Quick Start는 모델 추론(reasoning)을 끈 상태로 Chat Completions를 통해 도구를
   호출하며, `.env.example`에 이미 들어 있는 다음 기본값을 사용합니다.

   ```dotenv
   DEFAULT_MODEL_PARAMS={"reasoning_effort":"none"}
   ```

   이 값은 **API Type: Chat Completions**가 필요합니다. **Responses**에서는
   OpenWebUI 0.13.0이 여전히 `reasoning_effort`를 보내므로 모든 요청이
   `Unsupported parameter: 'reasoning_effort'`로 실패합니다. `open-webui-data`
   볼륨이 이미 있으면 저장된 데이터베이스 값이 우선하므로 **Settings → Admin →
   Models → Model Defaults → Model Parameters**에 같은 값을 설정하세요.
   **Responses**로 모델 추론을 유지하려면
   [OpenAI reasoning 모델](docs/openwebui-guide.ko.md#openai-reasoning-모델)을
   보세요.

**4. MCP 서버 연결**

1. **Settings → Admin → Tools → Integrations → External Tool Servers**에서
   유형 **MCP (Streamable HTTP)**, URL `http://mcp-server:8000/mcp`, 인증
   **None**으로 연결을 추가합니다. Quick Start 기본값 `REMOTE_AUTH_ENABLE=false`에
   맞춘 설정입니다. 서버를 로컬 Docker 호스트 밖으로 노출하기 전에 Bearer 인증을
   켜세요.
2. **Settings → Admin → System → Interface → Chat**에서 **Tool Search**와
   **Defer Built-in Tools**를 켜고 **Deferral Threshold**를 `0`으로 설정합니다.
   전체 PostgreSQL 도구 목록이 모델의 도구 한도 안에 들어가게 하기 위한
   설정입니다.
3. 새 채팅에서 **Integrations → Tools**의 연결을 켜고 물어봅니다:
   `Use mcp-postgresql-ops to show tables that need VACUUM.`

> **MCPO는 선택 사항입니다.** OpenWebUI 0.13은 MCP 서버에 직접 연결하므로 MCPO
> 프록시가 필요 없습니다. MCPO 없이 실행하려면
> `docker compose up -d mcp-server open-webui`를 사용하세요.

[OpenWebUI 가이드](docs/openwebui-guide.ko.md)에서 로컬 MCPO 파일, 기존
PostgreSQL 서버에 스택 연결하기, OpenAPI 엔드포인트, OpenWebUI 문제 해결을
다룹니다.

### 다른 설치 방법

| 구성 | 가이드 |
| --- | --- |
| `uvx`, `pip`, 소스 체크아웃, Claude Desktop 설정 파일, 여러 PostgreSQL 서버 | [설치 방법](docs/installation.ko.md) |
| 기존 PostgreSQL 서버를 쓰는 OpenWebUI, 또는 MCPO(OpenAPI)를 통한 연결 | [OpenWebUI 가이드](docs/openwebui-guide.ko.md) |
| 명령줄 옵션, 환경 변수, PostgreSQL로의 TLS | [설정](docs/configuration.ko.md) |
| PostgreSQL 쪽 확장과 통계 설정, RDS/Aurora | [PostgreSQL 설정](docs/postgresql-setup.ko.md) |

## 이 프로젝트를 쓰는 이유

- **임의 SQL이 아닌 운영 근거:** 모든 도구는 미리 정의된 모니터링 쿼리를 쓰고,
  확인 가능한 PostgreSQL 통계를 돌려줍니다.
- **버전 자동 적응:** 서버 하나로 PostgreSQL 12부터 18까지 지원하며, 새 버전의
  I/O, 대기 이벤트(wait event), checkpointer, WAL 뷰도 포함합니다.
- **유지 보수 정보를 한곳에:** bloat, VACUUM, autovacuum, 인덱스, 락, 용량, 복제,
  쿼리 성능을 함께 다룹니다.
- **관리형 서비스 친화적:** 핵심 도구는 RDS/Aurora와 일반 모니터링 역할에서
  동작합니다. 고급 가시성은 여전히 제공자의 권한 정책을 따릅니다.
- **여러 클라이언트:** Claude Desktop, OpenWebUI, 모든 Streamable HTTP MCP
  클라이언트, 그리고 MCPO를 통한 선택적 OpenAPI 클라이언트.

## 동작 방식

![빠른 시작/튜토리얼 흐름도](img/MCP-Workflow-of-Quickstart-Tutorial.png)

필수 구성 요소는 MCP 서버이며, 여기서 대상 서비스는 읽기 전용 SQL로 조회하는
PostgreSQL 12–18입니다. 이 서버가 지원하는 transport는 `stdio`와 Streamable
HTTP(`streamable-http`)입니다. OpenWebUI는 MCP 서버를 직접 호출할 수 있고,
MCPO는 선택적인 프로토콜 어댑터일 뿐입니다.
[DeepWiki 아키텍처](https://deepwiki.com/call518/MCP-PostgreSQL-Ops)에서 코드
수준의 설명을 볼 수 있습니다.

## Configuration advisor (설정 진단)

`get_configuration_advisor`는 설정과 통계를 `interval_seconds`(1–60, 기본값 10)
간격으로 두 번 읽고, 측정한 활동과 설정을 비교합니다. 대상은 연결, 메모리, 캐시,
WAL, 체크포인트, autovacuum, 플래너(planner), I/O, 병렬 처리, 내구성(durability)입니다.
각 진단 결과에는 상태(`CRITICAL`, `WARNING`, `REVIEW`, `OK`, `INFO`, `UNKNOWN`),
관측 내용, 판단 기준(documented: 공식 문서, observed: 관측값, heuristic: 경험칙),
변경 적용 방법이 들어 있습니다. `pg_stat_statements`가 설치되어 있으면 수치의
원인이 된 문장(statement)도 알려 줍니다. 아무것도 변경하지 않습니다.

```text
get_configuration_advisor를 모든 카테고리에 대해 10초 동안 실행하고, 관측된 문제와 추가로 확인할 점을 나눠서 정리해 줘.
```

자세한 내용: [Configuration advisor](docs/configuration-advisor.ko.md)

## 안전성과 보안

- **읽기 전용.** 모든 도구는 미리 정의된 SQL을 `READ ONLY` 트랜잭션에서 실행하며,
  임의 SQL 실행 기능이 없습니다.
- **최소 권한.** 모니터링 역할을 사용하세요. `pg_read_all_stats`(또는
  `pg_monitor`)가 있으면 통계 뷰에서 볼 수 있는 범위가 넓어집니다.
- **HTTP 접근 보호.** `streamable-http`로 서버를 localhost 밖에 노출하기 전에
  Bearer 토큰 인증(`REMOTE_AUTH_ENABLE=true`)과 HTTPS를 켜세요.

자세한 내용: [보안 가이드](docs/security.ko.md). 취약점은
[GitHub Security Advisories](https://github.com/call518/MCP-PostgreSQL-Ops/security/advisories/new)로 비공개 신고해 주세요.

## 호환성

- **PostgreSQL 12–18.** 테스트 스위트는 각 버전에서 모든 도구를 직접 연결,
  PgBouncer, Pgpool-II, ProxySQL을 거친 연결, 그리고 스트리밍 standby에서
  실행합니다.
- **확장은 선택 사항.** `pg_stat_statements`는 느린 쿼리 분석에만 필요하고,
  `pg_stat_monitor`는 선택 사항입니다.
- **RDS/Aurora.** 일반 역할로 동작합니다. `pg_stat_monitor`는 관리형 엔진에서
  사용할 수 없습니다.
- **Python 3.12.**

도구별로 필요한 버전과 확장: [도구와 호환성](docs/tools.ko.md)

## 문서

| 가이드 | 내용 |
| --- | --- |
| [사용 가이드](docs/usage-guide.ko.md) | 영역별 요청, 문제 해결 요청, 여러 단계 작업, 도구별 요청 예시와 출력 변경 사항 |
| [도구와 호환성](docs/tools.ko.md) | 모든 도구의 PostgreSQL 12–18 지원, 필요한 확장, 사용하는 뷰; 버전별 기능 |
| [Configuration advisor](docs/configuration-advisor.ko.md) | `get_configuration_advisor`: 파라미터, 측정 방식, 상태, 카테고리, `pg_stat_statements` 기반 문장 지목, 제약 사항 |
| [설치 방법](docs/installation.ko.md) | `uvx`, `pip`, 소스 체크아웃, Claude Desktop 설정, 단독 서버 실행, 여러 PostgreSQL 서버 |
| [OpenWebUI 가이드](docs/openwebui-guide.ko.md) | Docker Compose 스택, 기존 PostgreSQL 서버, MCPO/OpenAPI 엔드포인트, OpenWebUI와 OpenAI reasoning 모델 문제 |
| [설정](docs/configuration.ko.md) | 명령줄 옵션, 무상태(stateless) HTTP, 환경 변수, PostgreSQL로의 TLS, 포트 |
| [PostgreSQL 설정](docs/postgresql-setup.ko.md) | 확장, 최소 요구 사항, 통계 설정, RDS/Aurora |
| [보안 가이드](docs/security.ko.md) | 읽기 전용 설계, Bearer 토큰 인증, 클라이언트 설정 |
| [문제 해결](docs/troubleshooting.ko.md) | 연결, 확장, 설정, 성능, 버전 문제 |
| [개발 가이드](docs/development.ko.md) | 체크아웃에서 실행, 테스트 스위트와 테스트 스택, 사용자 정의 도구 추가 |
| [검증 기록](docs/validation.ko.md) | 실제로 실행한 점검의 날짜, 리비전, 조건, 결과 |

## 기여하기

버그 신고, 새 모니터링 도구, 테스트, 문서 개선을 환영합니다. 개발 환경 설정,
도구 작성 규칙, 실행할 테스트, 풀 리퀘스트 절차는
[CONTRIBUTING.ko.md](CONTRIBUTING.ko.md)를 보세요. 보안 취약점은 공개 이슈가 아니라
[GitHub Security Advisories](https://github.com/call518/MCP-PostgreSQL-Ops/security/advisories/new)로 비공개 신고해 주세요.

## 라이선스

**MIT License**에 따라 자유롭게 사용, 수정, 배포할 수 있습니다.

## ⭐ 다른 프로젝트

**같은 저자의 다른 MCP 서버:**

- [MCP-Airflow-API](https://github.com/call518/MCP-Airflow-API)
- [MCP-Ambari-API](https://github.com/call518/MCP-Ambari-API)
- [MCP-OpenStack-API](https://github.com/call518/MCP-OpenStack-API)
- [LogSentinelAI - LLB-Based Log Analyzer](https://github.com/call518/LogSentinelAI)
