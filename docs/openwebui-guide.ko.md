[English](openwebui-guide.md) | **Korean**

# OpenWebUI 가이드

이 가이드는 Docker Compose로 OpenWebUI 0.13, MCP 서버, 선택 사항인 MCPO 프록시,
일회용 PostgreSQL 데모를 실행한 다음, OpenAPI 엔드포인트와 OpenWebUI 문제를
다룹니다. [빠른 시작](../README.ko.md#빠른-시작)에 같은 단계가 짧게 정리되어
있습니다.

## Docker Compose 스택

필요 사항: Git, Compose 플러그인이 있는 Docker, 그리고 tool calling(도구 호출)을
지원하는 모델이 있는 OpenWebUI 모델 제공자.

**1. 설정**

```bash
git clone https://github.com/call518/MCP-PostgreSQL-Ops.git
cd MCP-PostgreSQL-Ops
cp .env.example .env
cp mcp-config.json.http mcp-config.json.http.local
chmod 600 mcp-config.json.http.local
openssl rand -hex 32   # 출력값을 WEBUI_SECRET_KEY로 사용
vi .env                # WEBUI_SECRET_KEY 설정; 필요하면 포트 조정
```

`mcp-config.json.http.local`은 Git이 무시하며 MCPO에만 마운트됩니다.
`REMOTE_AUTH_ENABLE=true`이면 이 로컬 파일의 `<REMOTE_SECRET_KEY>`를 `.env`에
설정한 것과 같은 시크릿으로 바꾸세요. Git이 추적하는 `mcp-config.json.http`
파일은 자격 증명이 없는 템플릿으로 그대로 둡니다.

`.env.example`의 기본 자격 증명은 포함된 일회용 PostgreSQL 데모 전용입니다.
기존 데이터베이스나 외부에서 접근 가능한 데이터베이스에 재사용하지 마세요.

**2. 시작**

```bash
docker compose up -d
docker compose ps --all  # mcp-server가 healthy가 되고 init이 0으로 종료될 때까지 대기
```

이 명령은 `http://localhost:3003`에 OpenWebUI, `http://localhost:18003/mcp`에
MCP 서버, `http://localhost:8003`에 선택 사항인 MCPO/OpenAPI 호환 엔드포인트,
그리고 일회용 PostgreSQL 데모 환경을 시작합니다. 데모에는 ecommerce, analytics,
inventory, HR 데이터와 함께, 현실적인 모니터링 질문을 위해 의도적으로 만든
bloat와 인덱스 패턴이 들어 있습니다.

**3. OpenWebUI를 MCP 서버에 연결**

1. `http://localhost:3003`을 열고 관리자 계정을 만든 뒤 **Settings → Admin →
   Connections**에서 모델 제공자를 추가합니다:
   - **OpenAI:** URL `https://api.openai.com/v1`로 OpenAI API 연결을 추가하고,
     OpenAI API 키를 입력(Auth **Bearer**)한 다음, **API Type**을
     **Chat Completions**로 설정하고 저장합니다.
   - **Docker 호스트의 Ollama:** Compose 파일이 이미 OpenWebUI를
     `http://host.docker.internal:11434`로 연결해 둡니다. Docker에서 Ollama에
     접근할 수 있는지 확인하고 도구를 지원하는 모델을 pull 하세요.

   계속하기 전에 새 채팅에서 모델이 보이는지 확인합니다.
2. 빠른 시작은 모델 reasoning(추론)을 끈 상태로 Chat Completions를 통해 도구를
   호출하며, `.env.example`에 이미 들어 있는 다음 기본값을 사용합니다:

   ```dotenv
   DEFAULT_MODEL_PARAMS={"reasoning_effort":"none"}
   ```

   이 값은 **API Type: Chat Completions**가 필요합니다. **Responses**에서는
   OpenWebUI 0.13.0이 여전히 `reasoning_effort`를 보내므로 모든 요청이
   `Unsupported parameter: 'reasoning_effort'`로 실패합니다. `open-webui-data`
   볼륨이 이미 있으면, 저장된 데이터베이스 값이 우선하므로 **Settings → Admin →
   Models → Model Defaults → Model Parameters**에서 같은 값을 설정하세요.
   대신 **Responses**로 모델 reasoning을 유지하려면
   [OpenAI reasoning 모델](#openai-reasoning-모델)을 보세요.
3. **Settings → Admin → Tools → Integrations → External Tool Servers**에서
   유형 **MCP (Streamable HTTP)**, URL `http://mcp-server:8000/mcp`, 인증 **None**인
   연결을 추가합니다. 이는 빠른 시작 기본값 `REMOTE_AUTH_ENABLE=false`와
   일치합니다. 로컬 Docker 호스트 밖으로 서버를 노출하기 전에는 Bearer 인증을
   켜고 설정하세요.
4. **Settings → Admin → System → Interface → Chat**에서 **Tool Search**와
   **Defer Built-in Tools**를 켜고 **Deferral Threshold**를 `0`으로 설정합니다.
   이렇게 하면 전체 PostgreSQL 도구 목록이 모델의 도구 한도 안에 들어갑니다.
5. 새 채팅의 **Integrations → Tools**에서 연결을 켜고 다음과 같이 물어봅니다:
   `Use mcp-postgresql-ops to show tables that need VACUUM.`

설정이나 도구 호출이 실패하면 기존 볼륨 우선순위, 모델별·채팅별 재정의, 제공자
호환성 참고 사항을 [OpenWebUI 문제](#openwebui-문제)에서 확인하세요.

> **MCPO는 선택 사항입니다.** OpenWebUI 0.13은 MCP 서버에 직접 연결하므로 MCPO
> 프록시가 필요 없습니다. 레거시 클라이언트용으로 도구를 OpenAPI/Swagger
> 서비스로 노출하려면 `http://localhost:8003`의 MCPO를 사용하세요. 모든 프로젝트가
> 같은 배포 구성을 유지하도록 Compose 파일이 MCPO를 시작합니다. MCPO 없이
> 실행하려면 `docker compose up -d mcp-server open-webui`를 사용하세요.

Docker 스택을 기존 PostgreSQL 서버에 연결하려면 `.env`의 `POSTGRES_*` 값을
수정하고 다음을 실행합니다:

```bash
docker compose -f docker-compose.custom-db.yml up -d
```

## 선택 사항: MCPO/OpenAPI 엔드포인트

OpenWebUI 0.13은 MCP 서버를 직접 사용하므로 이 연결에는 MCPO가 필요 없습니다.
표준 Compose 배포는 이 프로젝트의 자매 MCP 저장소들과 같은 배포 구성을 유지하기
위해 여전히 MCPO를 시작합니다.
[MCPO Swagger 엔드포인트](http://localhost:8003/mcp-postgresql-ops/docs)를 열거나,
`docker compose up -d mcp-server open-webui`로 MCPO를 생략하세요.

MCPO는 `MCPO_CONFIG_FILE`이 가리키는, Git이 무시하는 파일을 읽습니다. Compose를
시작하기 전에 추적되는 템플릿에서 이 파일을 만드세요:

```bash
cp mcp-config.json.http mcp-config.json.http.local
chmod 600 mcp-config.json.http.local
```

Bearer 인증을 켜면 `.env`와 로컬 파일의 `Authorization` 헤더에 같은
`REMOTE_SECRET_KEY`를 넣으세요. 시크릿을 추적되는 템플릿에 넣지 마세요.

![MCPO Swagger APIs](../img/screenshot-swagger-api.png)

## OpenWebUI 문제
1. **`Function tools with reasoning_effort are not supported for <model> in
   /v1/chat/completions`**: 일부 OpenAI reasoning 모델은 Chat Completions API에서
   tool calling(MCP 도구에 필요)과 `reasoning_effort` 값을 함께 쓰는 요청을
   거부합니다.

   **기본으로 켜져 있음**: `.env.example`은 모든 모델에 `reasoning_effort=none`을
   적용하는 다음 OpenWebUI 전역 기본값을 설정합니다:
   ```dotenv
   DEFAULT_MODEL_PARAMS={"reasoning_effort":"none"}
   ```
   OpenWebUI는 전역 기본 모델 파라미터, 모델별 파라미터, 채팅별 파라미터 순으로
   병합합니다(나중 값이 우선). 그래도 오류가 나면 다음을 확인하세요:
   - **이 설정이 추가되기 전에 만든 `.env`**: 위 줄을 `.env`에 추가합니다.
   - **기존 `open-webui-data` 볼륨**: 이 값은 첫 시작 때만 OpenWebUI
     데이터베이스에 저장되고, 이후에는 저장된 값이 우선합니다. 대신 관리자
     UI에서 설정하세요: **Settings → Admin → Models**에서 기본 모델 설정을 열고
     Advanced Params의 **Reasoning Effort**를 `none`으로 설정합니다.
   - **모델별 또는 채팅별 재정의**: **Settings → Admin → Models → \<model\> →
     Advanced Params** 또는 채팅의 **Controls → Advanced Params**에서
     **Reasoning Effort**를 `none`으로 설정합니다.

   > **참고:** 전역 기본값은 모든 모델에 `reasoning_effort`를 보냅니다. 이
   > 파라미터를 지원하지 않는 모델이나 제공자는 요청을 거부할 수 있습니다. 그런
   > 경우 `.env`에서 이 줄을 지우고 모델별로 Reasoning Effort를 설정하세요.
2. **`Unsupported parameter: 'reasoning_effort' ... moved to
   'reasoning.effort'`**: OpenWebUI 0.13.0이 **API Type: Responses**인 OpenAI
   연결로 Chat Completions 파라미터 `reasoning_effort`(`none`이라도)를 보냈습니다.
   **Settings → Admin → Connections → OpenAI 연결 편집**에서 **API Type**을
   **Chat Completions**로 설정하거나(빠른 시작 기본값), **Responses**를 유지하고
   [OpenAI reasoning 모델](#openai-reasoning-모델)에 설명된 대로 모든 범위에서
   Reasoning Effort를 **Default**로 설정하세요. 그런 다음 새 채팅을 시작합니다.

## OpenAI reasoning 모델

OpenAI reasoning 모델에서는 연결의 **API Type**과 **Reasoning Effort**
파라미터가 맞아야 합니다. **Settings → Admin → Connections → OpenAI 연결
편집**에서 **API Type**을 설정하고, 다음 조합 중 하나를 사용하세요:

| 구성 | API Type | Reasoning Effort | 결과 |
| --- | --- | --- | --- |
| 빠른 시작 기본값 | **Chat Completions** | `none` (`DEFAULT_MODEL_PARAMS`에서) | 도구 동작; 모델 reasoning 꺼짐 |
| 도구와 함께 reasoning | **Responses** | 모든 범위에서 **Default** | 도구 동작; 모델이 기본 reasoning effort 사용 |

OpenWebUI 0.13.0에서는 다른 조합이 실패합니다:

- `none`을 포함한 어떤 `reasoning_effort` 값이든 **Responses**와 함께 쓰는 경우:
  OpenWebUI가 Chat Completions 파라미터 `reasoning_effort`를 그대로 보내고,
  Responses API가 `Unsupported parameter: 'reasoning_effort'`로 거부합니다.
- `none`이 아닌 reasoning effort를 **Chat Completions**와 함께 쓰는 경우: API가
  `Function tools with reasoning_effort are not supported`로 요청을 거부합니다.

대신 모델 reasoning을 쓰려면 첫 시작 전에 `DEFAULT_MODEL_PARAMS={}`로 설정하고,
연결의 **API Type**을 **Responses**로 설정하고, **Settings → Admin → Models →
Model Defaults**와 **Settings → Admin → Models → _model_ → Advanced Params**의
**Reasoning Effort**를 **Default**로 둡니다. 채팅의 **Controls → Advanced
Params**와 **Settings → General → Advanced Parameters**에서 `reasoning_effort`나
`reasoning` 재정의를 모두 지운 뒤 새 채팅을 시작하세요. OpenWebUI는 이 범위들의
파라미터를 병합할 수 있으므로 예전 재정의가 남아 있으면 요청이 여전히 실패할 수
있습니다. `open-webui-data` 볼륨이 이미 있으면, 저장된 데이터베이스 값이 `.env`보다
우선하므로 관리자 UI의 **Model Defaults**에서 `reasoning_effort`를 지우세요.

이런 제약이 없는 모델과 제공자는 평소의 API type과 reasoning 설정을 그대로 써도
됩니다.
