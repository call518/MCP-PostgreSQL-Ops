**English** | [Korean](openwebui-guide.ko.md)

# OpenWebUI guide

This guide runs OpenWebUI 0.13, the MCP server, the optional MCPO proxy and a
disposable PostgreSQL demo with Docker Compose, then covers the OpenAPI
endpoint and OpenWebUI problems. The [Quick Start](../README.md#quick-start)
has the same steps in short form.

## Docker Compose stack

Requirements: Git, Docker with the Compose plugin, and an OpenWebUI model
provider whose model supports tool calling.

**1. Configure**

```bash
git clone https://github.com/call518/MCP-PostgreSQL-Ops.git
cd MCP-PostgreSQL-Ops
cp .env.example .env
cp mcp-config.json.http mcp-config.json.http.local
chmod 600 mcp-config.json.http.local
openssl rand -hex 32   # use the output as WEBUI_SECRET_KEY
vi .env                # set WEBUI_SECRET_KEY; adjust ports if needed
```

`mcp-config.json.http.local` is ignored by Git and is mounted only into MCPO.
If `REMOTE_AUTH_ENABLE=true`, replace `<REMOTE_SECRET_KEY>` in that local file
with the same secret configured in `.env`. Leave the tracked
`mcp-config.json.http` file as a credential-free template.

The default `.env.example` credentials are only for the included disposable
PostgreSQL demo. Do not reuse them for an existing or externally reachable
database.

**2. Start**

```bash
docker compose up -d
docker compose ps --all  # wait for mcp-server to be healthy and init to exit 0
```

This starts OpenWebUI at `http://localhost:3003`, the MCP server at
`http://localhost:18003/mcp`, optional MCPO/OpenAPI compatibility at
`http://localhost:8003`, and a disposable PostgreSQL demo environment. The
demo includes ecommerce, analytics, inventory, and HR data plus intentional
bloat and index patterns for realistic monitoring questions.

**3. Connect OpenWebUI to the MCP server**

1. Open `http://localhost:3003`, create the administrator account, and add a
   model provider under **Settings → Admin → Connections**:
   - **OpenAI:** add an OpenAI API connection with URL
     `https://api.openai.com/v1`, enter your OpenAI API key (Auth **Bearer**),
     set **API Type** to **Chat Completions**, and save it.
   - **Ollama on the Docker host:** the Compose file already points OpenWebUI
     to `http://host.docker.internal:11434`; ensure Ollama is reachable from
     Docker and pull a tool-capable model.

   Confirm that the model appears in a new chat before continuing.
2. The Quick Start calls tools through Chat Completions with model reasoning
   turned off, using this default already present in `.env.example`:

   ```dotenv
   DEFAULT_MODEL_PARAMS={"reasoning_effort":"none"}
   ```

   This value requires **API Type: Chat Completions**. With **Responses**,
   OpenWebUI 0.13.0 still sends `reasoning_effort`, and every request fails with
   `Unsupported parameter: 'reasoning_effort'`. If the `open-webui-data` volume
   already exists, set the same value under **Settings → Admin → Models → Model
   Defaults → Model Parameters** because its saved database value takes
   precedence. To keep model reasoning through **Responses** instead, see
   [OpenAI reasoning models](#openai-reasoning-models).
3. Under **Settings → Admin → Tools → Integrations → External Tool Servers**,
   add a connection of type **MCP (Streamable HTTP)** with URL
   `http://mcp-server:8000/mcp` and authentication **None**. This matches the
   Quick Start default `REMOTE_AUTH_ENABLE=false`; enable and configure Bearer
   authentication before exposing the server outside the local Docker host.
4. Under **Settings → Admin → System → Interface → Chat**, enable **Tool
   Search** and **Defer Built-in Tools**, then set **Deferral Threshold** to `0`.
   This keeps the full PostgreSQL tool list within the model's tool limits.
5. In a new chat, enable the connection under **Integrations → Tools** and ask:
   `Use mcp-postgresql-ops to show tables that need VACUUM.`

If setup or tool calls fail, see [OpenWebUI Issues](#openwebui-issues) for
existing-volume precedence, per-model and per-chat overrides, and provider
compatibility notes.

> **MCPO is optional.** OpenWebUI 0.13 connects to the MCP server directly and
> does not require the MCPO proxy. To expose the tools as an OpenAPI/Swagger
> service for a legacy client, use MCPO at `http://localhost:8003`. The Compose
> file starts it so every project keeps the same deployment layout. To run
> without it, use `docker compose up -d mcp-server open-webui`.

To connect the Docker stack to an existing PostgreSQL server instead, update
the `POSTGRES_*` values in `.env` and run:

```bash
docker compose -f docker-compose.custom-db.yml up -d
```

## Optional MCPO/OpenAPI endpoint

OpenWebUI 0.13 uses the MCP server directly; MCPO is not required for that
connection. The standard Compose deployment still starts MCPO to preserve the
same deployment layout across this project's sibling MCP repositories. Open
the [MCPO Swagger endpoint](http://localhost:8003/mcp-postgresql-ops/docs), or
omit MCPO with `docker compose up -d mcp-server open-webui`.

MCPO reads the ignored file selected by `MCPO_CONFIG_FILE`. Create it from the
tracked template before starting Compose:

```bash
cp mcp-config.json.http mcp-config.json.http.local
chmod 600 mcp-config.json.http.local
```

When Bearer authentication is enabled, put the same `REMOTE_SECRET_KEY` in
`.env` and in the local file's `Authorization` header. Never place the secret
in the tracked template.

![MCPO Swagger APIs](../img/screenshot-swagger-api.png)

## OpenWebUI Issues
1. **`Function tools with reasoning_effort are not supported for <model> in
   /v1/chat/completions`**: Some OpenAI reasoning models reject requests that
   combine tool calling (required for MCP tools) with a `reasoning_effort`
   value on the Chat Completions API.

   **Enabled by default**: `.env.example` sets this OpenWebUI global default,
   which applies `reasoning_effort=none` to every model:
   ```dotenv
   DEFAULT_MODEL_PARAMS={"reasoning_effort":"none"}
   ```
   OpenWebUI merges global default model params first, then per-model params,
   then per-chat params (later values win). If you still see the error, check:
   - **`.env` created before this setting was added**: Add the line above to
     `.env`.
   - **Existing `open-webui-data` volume**: The value is stored in the
     OpenWebUI database only on first startup, and the stored value takes
     precedence afterward. Set it in the Admin UI instead: in **Settings →
     Admin → Models**, open the default model settings and set **Reasoning
     Effort** to `none` under Advanced Params.
   - **Per-model or per-chat override**: Set **Reasoning Effort** to `none`
     in **Settings → Admin → Models → \<model\> → Advanced Params** or in the
     chat's **Controls → Advanced Params**.

   > **Note:** The global default sends `reasoning_effort` to every model.
   > Models or providers that do not support this parameter may reject the
   > request. In that case, remove the line from `.env` and set Reasoning
   > Effort per model instead.
2. **`Unsupported parameter: 'reasoning_effort' ... moved to
   'reasoning.effort'`**: OpenWebUI 0.13.0 sent the Chat Completions parameter
   `reasoning_effort` (even `none`) through an OpenAI connection with **API
   Type: Responses**. Set **API Type** to **Chat Completions** under **Settings
   → Admin → Connections → edit the OpenAI connection** (Quick Start default),
   or keep **Responses** and set Reasoning Effort to **Default** in every scope
   as described in [OpenAI reasoning models](#openai-reasoning-models). Then
   start a new chat.

## OpenAI reasoning models

For OpenAI reasoning models, the connection's **API Type** and the **Reasoning
Effort** parameter must match. Set **API Type** under **Settings → Admin →
Connections → edit the OpenAI connection**, and use one of these combinations:

| Setup | API Type | Reasoning Effort | Result |
| --- | --- | --- | --- |
| Quick Start default | **Chat Completions** | `none` (from `DEFAULT_MODEL_PARAMS`) | Tools work; model reasoning is off |
| Reasoning with tools | **Responses** | **Default** in every scope | Tools work; the model uses its default reasoning effort |

Other combinations fail with OpenWebUI 0.13.0:

- **Responses** with any `reasoning_effort` value, including `none`: OpenWebUI
  sends the Chat Completions parameter `reasoning_effort` unchanged, and the
  Responses API rejects it with `Unsupported parameter: 'reasoning_effort'`.
- **Chat Completions** with a reasoning effort other than `none`: the API
  rejects the request with `Function tools with reasoning_effort are not
  supported`.

To use model reasoning instead, set `DEFAULT_MODEL_PARAMS={}` before the first
start, set the connection's **API Type** to **Responses**, and leave
**Reasoning Effort** at **Default** under **Settings → Admin → Models → Model
Defaults** and **Settings → Admin → Models → _model_ → Advanced Params**.
Remove any `reasoning_effort` or `reasoning` override from the chat's
**Controls → Advanced Params** and **Settings → General → Advanced
Parameters**, then start a new chat. OpenWebUI can merge parameters from these
scopes, so an old override can still make the request fail. If the
`open-webui-data` volume already exists, clear `reasoning_effort` under
**Model Defaults** in the administrator UI, because the saved database value
takes precedence over `.env`.

Models and providers without this constraint may keep their normal API type
and reasoning settings.
