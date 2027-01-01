[English](installation.md) | **Korean**

# 설치 방법

모든 방법은 같은 서버를 실행합니다. 하나만 고르면 되며, 여러 방법을 함께 쓸 필요는 없습니다.

| 구성 | 적합한 경우 | 필요 조건 | 가이드 |
| --- | --- | --- | --- |
| MCPB 확장 | 가장 빠른 Claude Desktop 설정 | Claude Desktop | [빠른 시작, 방법 A](../README.ko.md#방법-a-claude-desktop-mcpb-확장-가장-빠름) |
| `claude mcp add` | 명령 하나로 끝나는 Claude Code 설정 | Claude Code, `uv` | [빠른 시작, 방법 B](../README.ko.md#방법-b-claude-code-cli-명령-하나로-추가) |
| `uvx --python 3.12 mcp-postgresql-ops` | 명시적인 로컬 설정 | `uv` | [아래](#pypi에서-uvx로-실행) |
| Docker Compose | OpenWebUI와 HTTP MCP 클라이언트 | Docker Compose | [OpenWebUI 가이드](openwebui-guide.ko.md) |
| 소스 체크아웃 | 개발과 사용자 정의 | Git, `uv` | [아래](#소스에서-실행) |

서버는 연결 설정을 `POSTGRES_*` 환경 변수에서 읽습니다. 모든 변수와 명령줄 옵션은
[설정](configuration.ko.md)을 보세요.

## PyPI에서 uvx로 실행

```bash
# 로컬 stdio 전송
uvx --python 3.12 mcp-postgresql-ops --type stdio

# Streamable HTTP 전송
uvx --python 3.12 mcp-postgresql-ops \
  --type streamable-http \
  --host 127.0.0.1 \
  --port 8000
```

## 소스에서 실행

```bash
git clone https://github.com/call518/MCP-PostgreSQL-Ops.git
cd MCP-PostgreSQL-Ops
uv sync
uv run mcp-postgresql-ops --help
```

`pip install mcp-postgresql-ops`로도 설치할 수 있습니다.

## Claude Desktop 설정

(선택) 로컬 소스로 실행:

```json
{
  "mcpServers": {
    "mcp-postgresql-ops": {
      "command": "uv",
      "args": ["run", "python", "-m", "mcp_postgresql_ops"],
      "env": {
        "POSTGRES_HOST": "127.0.0.1",
        "POSTGRES_PORT": "15432",
        "POSTGRES_USER": "postgres",
        "POSTGRES_PASSWORD": "changeme",
        "POSTGRES_DB": "ecommerce"
      }
    }
  }
}
```

## MCP 서버 단독 실행

### PyPI와 uvx로

```bash
# Stdio 모드
uvx --python 3.12 mcp-postgresql-ops \
  --type stdio

# HTTP 모드
uvx --python 3.12 mcp-postgresql-ops \
  --type streamable-http \
  --host 127.0.0.1 \
  --port 8000 \
  --log-level DEBUG
```

### 로컬 소스로

```bash
# 방법 1: 모듈 실행 (개발용, PYTHONPATH 필요)
PYTHONPATH=/path/to/MCP-PostgreSQL-Ops/src
python -m mcp_postgresql_ops \
  --type stdio

# 방법 2: 스크립트 직접 실행 (프로젝트 디렉터리에서 uv로 설치한 뒤)
uv run mcp-postgresql-ops \
  --type stdio

# 방법 3: 설치된 패키지 스크립트 (pip/uv로 설치한 뒤)
mcp-postgresql-ops \
  --type stdio

# HTTP 모드 예시:
# 개발 모드
PYTHONPATH=/path/to/MCP-PostgreSQL-Ops/src
python -m mcp_postgresql_ops \
  --type streamable-http \
  --host 127.0.0.1 \
  --port 8000 \
  --log-level DEBUG

# 운영 모드 (설치한 뒤)
mcp-postgresql-ops \
  --type streamable-http \
  --host 127.0.0.1 \
  --port 8000 \
  --log-level DEBUG
```

## (선택) 여러 PostgreSQL 인스턴스 설정

```json
{
  "mcpServers": {
    "Postgresql-A": {
      "command": "uvx",
      "args": ["--python", "3.12", "mcp-postgresql-ops"],
      "env": {
        "POSTGRES_HOST": "a.foo.com",
        "POSTGRES_PORT": "5432",
        "POSTGRES_USER": "postgres",
        "POSTGRES_PASSWORD": "postgres",
        "POSTGRES_DB": "postgres"
      }
    },
    "Postgresql-B": {
      "command": "uvx",
      "args": ["--python", "3.12", "mcp-postgresql-ops"],
      "env": {
        "POSTGRES_HOST": "b.bar.com",
        "POSTGRES_PORT": "5432",
        "POSTGRES_USER": "postgres",
        "POSTGRES_PASSWORD": "postgres",
        "POSTGRES_DB": "postgres"
      }
    }
  }
}
```
