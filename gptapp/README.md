# Strategic Planning Copilot (Apps SDK UI + MCP)

This folder recreates the existing strategic planning workflow (Discover → Define → Develop → Deliver) as a ChatGPT app using the Apps SDK UI patterns from the official quickstart and sample widget flow.

## What's included
- `server.js`: Node MCP server exposing tools and a `ui://widget/planner.html` resource (text/html+skybridge) as shown in the quickstart.
- `public/planner-widget.html`: Apps SDK UI widget that renders the session, captures inputs, and triggers MCP tools via `window.openai.callTool`.
- `app.yaml`: Manifest you can point ChatGPT at when adding the app.
- `package.json`: Matches the quickstart dependencies (`@modelcontextprotocol/sdk`, `zod`) plus `openai` for AI generation.

## Run locally (mirrors quickstart flow)
1) Install deps: `npm install`
2) Start MCP server: `npm start` (defaults to `http://localhost:8787/mcp`)
3) Test with MCP Inspector: `npx @modelcontextprotocol/inspector@latest http://localhost:8787/mcp`
4) Expose publicly if needed: `ngrok http 8787`
5) Add to ChatGPT: use the connector wizard and `app.yaml` or paste the MCP URL (`http://localhost:8787/mcp`) when prompted.

## Environment
- `OPENAI_API_KEY`: Enables real model calls; otherwise the server returns a fallback stub.
- `MODEL`: Optional override (defaults to `gpt-4o-mini`).
- `PORT` / `MCP_PATH`: Override server port or path if needed.

## Tools exposed (all mapped to existing Python logic)
- `start_session`: Creates a session, stores the business idea, sets phase to `discover`.
- `run_discover` / `run_define` / `run_develop` / `run_deliver`: Validate inputs per phase, call OpenAI (or fallback), advance the workflow, and emit widget-friendly structuredContent.
- `session_status`: Reloads the current session state for the widget.

## UI behavior
- Uses the Apps SDK UI event contract (`openai:set_globals`, `window.openai.callTool`) per the quickstart.
- Widget surfaces the current phase badge, per-phase outputs, and structured inputs with newline/comma parsing for list fields.
- When ChatGPT isn't attached, the widget runs in a read-only/local preview mode.

## Parity with existing app
- Prompts are copied from the legacy Flask app for all four phases.
- Phase input schemas mirror the Python validation and keep the business idea threaded through every tool call.
- Structured content mirrors the session map so ChatGPT can render the widget consistently.
