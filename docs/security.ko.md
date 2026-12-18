[English](security.md) | **Korean**

# 보안 가이드

## 설계상 읽기 전용

- 모든 도구는 **읽기 전용**입니다 - 데이터를 수정하는 기능이 없습니다
- 민감한 정보(비밀번호)는 출력에서 마스킹됩니다
- 임의 SQL을 직접 실행하지 않습니다 - 미리 정의된 쿼리만 실행합니다
- 최소 권한 원칙을 따릅니다

MCPO를 쓰는 경우 시크릿은 Git이 무시하는 로컬 설정 파일에도 들어갑니다.
[선택 사항: MCPO/OpenAPI 엔드포인트](openwebui-guide.ko.md#선택-사항-mcpoopenapi-엔드포인트)를 보세요.

## Bearer 토큰 인증

`streamable-http` 모드에서 이 MCP 서버는 원격 접근을 보호하는 Bearer 토큰 인증을 지원합니다. 운영 환경에서 서버를 실행할 때 특히 중요합니다.

> **기본 정책**: `REMOTE_AUTH_ENABLE`이 정의되지 않았거나 null 또는 빈 값이면 `false`가 기본값입니다. 하위 호환성을 지키고, 변수를 설정하지 않았을 때 시작 오류가 나지 않게 하기 위함입니다.

### 설정

**인증 켜기:**

```bash
# .env 파일에서
REMOTE_AUTH_ENABLE=true
REMOTE_SECRET_KEY=replace-with-a-strong-random-secret
```

**또는 CLI로:**

```bash
# 모듈 방식
python -m mcp_postgresql_ops --type streamable-http --auth-enable \
  --secret-key replace-with-a-strong-random-secret

# 스크립트 방식
mcp-postgresql-ops --type streamable-http --auth-enable \
  --secret-key replace-with-a-strong-random-secret
```

### 보안 수준

1. **stdio 모드** (기본): 로컬 전용 접근, 인증 불필요
2. **streamable-http + REMOTE_AUTH_ENABLE=false**: 인증 없는 원격 접근 ⚠️ **운영 환경에 권장하지 않음**
3. **streamable-http + REMOTE_AUTH_ENABLE=true**: Bearer 토큰 인증을 쓰는 원격 접근 ✅ **운영 환경에 권장**

### 클라이언트 설정

인증이 켜져 있으면 MCP 클라이언트는 Authorization 헤더에 Bearer 토큰을 넣어야 합니다:

```json
{
  "mcpServers": {
    "mcp-postgresql-ops": {
      "type": "streamable-http",
      "url": "http://your-server:8000/mcp",
      "headers": {
        "Authorization": "Bearer replace-with-a-strong-random-secret"
      }
    }
  }
}
```

### 보안 모범 사례

- 운영 환경에서 streamable-http 모드를 쓸 때는 **항상 인증을 켭니다**
- **강력한 무작위 시크릿 키**를 씁니다(32자 이상 권장)
- 가능하면 **HTTPS를 씁니다**(SSL/TLS를 적용한 리버스 프록시 구성)
- 방화벽이나 네트워크 정책으로 **네트워크 접근을 제한**합니다
- 보안을 위해 **시크릿 키를 주기적으로 교체**합니다
- 무단 접근 시도가 있는지 **접근 로그를 모니터링**합니다

### 오류 처리

인증에 실패하면 서버는 다음을 반환합니다:
- 토큰이 없거나 잘못되었으면 **401 Unauthorized**
- 디버깅용 **상세 오류 메시지**(JSON 형식)
