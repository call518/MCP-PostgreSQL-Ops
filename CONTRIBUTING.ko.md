[English](CONTRIBUTING.md) | **Korean**

# MCP PostgreSQL Operations에 기여하기

기여해 주셔서 감사합니다. 버그 수정, 새 모니터링 도구, 테스트, 문서 개선을 모두
환영합니다.

## 이슈 신고

버그 신고, 기능 요청, 문서 문제, 질문은 이슈로 열어 주세요. 버그라면
PostgreSQL 버전, 호출한 도구와 인자, 전체 출력이나 오류를 적어 주세요.

보안 취약점은 공개 이슈가 아니라
[GitHub Security Advisories](https://github.com/call518/MCP-PostgreSQL-Ops/security/advisories/new)로
비공개 신고해 주세요.

## 개발 환경 설정

필요 조건: Python 3.12, [uv](https://docs.astral.sh/uv/), Git, 그리고 통합 테스트용
Docker.

```bash
git clone https://github.com/YOUR-USERNAME/MCP-PostgreSQL-Ops.git
cd MCP-PostgreSQL-Ops
uv sync --extra dev               # 런타임, 테스트, pre-commit 의존성
uv run pre-commit install         # 커밋마다 gitleaks 비밀 정보 검사
```

자신의 PostgreSQL에 서버를 연결하려면 `.env.example`을 `.env`로 복사하고
`POSTGRES_*` 변수를 설정한 뒤 실행합니다. 서버는 환경 변수만 읽으므로
`--env-file`로 파일을 넘깁니다.

```bash
uv run --env-file .env mcp-postgresql-ops --log-level DEBUG    # stdio 전송
uv run --env-file .env mcp-postgresql-ops --type streamable-http --host 127.0.0.1 --port 8000
```

`.env`나 어떤 자격 증명도 커밋하지 마세요.

## 프로젝트 구조

| 경로 | 내용 |
|------|------|
| `src/mcp_postgresql_ops/mcp_main.py` | MCP 도구(`@mcp.tool()`)와 명령줄 진입점 |
| `src/mcp_postgresql_ops/functions.py` | 연결, `execute_query`, 출력 형식, 크기 헬퍼 |
| `src/mcp_postgresql_ops/version_compat.py` | PostgreSQL 버전 감지와 버전별 쿼리 |
| `src/mcp_postgresql_ops/server_instructions.md` | 모든 MCP 클라이언트에 보내는 지침; [AGENTS.md](AGENTS.md) 참고 |
| `tests/` | 단위·통합 테스트; Docker 테스트 스택은 `tests/docker/` |
| `docs/` | 사용자·개발자 가이드(영어와 한국어 `*.ko.md`); `docs/validation.md`는 실제 실행한 점검 기록 |
| `scripts/` | 릴리스, CHANGELOG, MCPB 패키징 스크립트 |

## 도구 작성

- 도구는 `mcp_main.py`의 `async def` 함수이며 문자열을 반환합니다. SQL은
  `execute_query` / `execute_single_query`로 실행하고, 행은 `format_table_data`로
  출력합니다.
- 읽기 전용만 허용합니다: 카탈로그, 통계 뷰, 설정. 데이터, 설정, 서버 상태를
  바꾸는 문장은 허용하지 않습니다.
- PostgreSQL 12–18을 지원합니다. `get_postgresql_version()`으로 기능을 확인하고,
  기능이 없는 버전에서는 분명한 안내를 반환합니다. `pg_stat_statements` 같은
  확장은 대상 데이터베이스에 설치되어 있는지 확인하고, 설치된 버전을 따릅니다.
- 데이터가 데이터베이스별로 다르면 `database_name`을 받습니다.
- 실패한 쿼리를 실제 값(0, 빈 값, "unknown")으로 보고하지 마세요. 오류를
  반환합니다. 선택적 섹션이 실패하면 출력에 `<section> query failed: <error>`를
  보여 줍니다.
- docstring은 기존 형식(`[Tool Purpose]`, `[Exact Functionality]`,
  `[Required Use Cases]`, `[Strictly Prohibited Use Cases]`, `Args`, `Returns`)으로
  작성하며, 도구가 실제로 하는 일과 일치해야 합니다.
- 여러 도구에 걸친 규칙은 `server_instructions.md`에 둡니다. 수정할 때는
  [AGENTS.md](AGENTS.md)의 규칙을 따르세요.

## 테스트

풀 리퀘스트를 열기 전에 테스트를 실행하세요.

```bash
# 단위 테스트: Docker나 PostgreSQL 불필요 (CI 명령)
uv run pytest tests --ignore=tests/test_tools_integration.py -v

# 전체 테스트: Docker에서 PostgreSQL 12-18, 커넥션 풀러, standby를 띄우고
# 모두 실행한 뒤 컨테이너를 제거
uv run pytest -v
```

수정이나 기능마다 테스트를 추가하거나 갱신하세요. 생성되는 SQL과 출력 형식은 단위
테스트로, 실제 서버에서의 동작은 `tests/test_tools_integration.py`의 통합 테스트로
확인합니다. [개발 가이드](docs/development.ko.md#테스트-실행)의 "테스트 실행"
절에 모든 테스트 파일과 테스트 스택이 정리되어 있으니, 테스트를 추가하거나 바꿀
때 함께 갱신하세요.

## 문서

- 도구, 파라미터, 설정, 출력이 바뀌면 문서를 갱신하세요: `docs/tools.md`(버전에
  따라 달라지는 도구의 호환성), `docs/usage-guide.md`(요청 예시), 그리고 해당
  설정을 설명하는 가이드. `README.md`에는 개요만 둡니다.
- 도구의 출력 형식이 바뀌면 `docs/usage-guide.md`의 해당 도구에
  "Output change (x.y.z+)" 항목을 추가하고 커밋 메시지에도 적으세요.
- 바꾼 영어 문서의 한국어판(`*.ko.md`)도 같은 풀 리퀘스트에서 갱신하세요.
- `CHANGELOG.md`는 Git에 두지 않습니다. 릴리스 workflow가
  `scripts/generate_changelog.py`로 릴리스 태그로부터 생성해 각 GitHub Release에
  첨부합니다.

## 풀 리퀘스트

1. 포크에서 `main`으로부터 브랜치를 만듭니다(예: `fix/io-stats-null`).
2. 풀 리퀘스트 하나에는 변경 하나와 그 테스트, 문서만 담습니다.
3. 커밋 메시지는 `type(scope): summary` 형식으로 씁니다. 예:
   `fix(tools): show NULL, not 0, for bgwriter checkpoint columns on PG 17+`.
   주로 쓰는 type: `fix`, `feat`, `test`, `docs`, `chore`.
4. 풀 리퀘스트 설명에 무엇이 바뀌었는지, 어떤 PostgreSQL 버전에서 어떻게
   테스트했는지 적습니다.
5. CI가 단위·통합 테스트를 실행하며, 테스트가 통과하고 리뷰가 끝나면 병합됩니다.
