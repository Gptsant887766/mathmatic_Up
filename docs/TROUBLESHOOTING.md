# Troubleshooting

## Quick checks
1. `https://<service>.onrender.com/health` → must show `"database":"ok"`.
2. `https://<service>.onrender.com/.well-known/oauth-protected-resource/mcp` → `resource` must equal your connector URL exactly
   (`https://<service>.onrender.com/mcp`). If it shows `http://localhost...`, set `PUBLIC_BASE_URL` on Render.
3. Test the API key from PowerShell:
   ```powershell
   curl.exe -i -X POST https://<service>.onrender.com/mcp -H "Authorization: Bearer <MCP_API_KEY>" `
     -H "Accept: application/json, text/event-stream" -H "Content-Type: application/json" `
     -d '{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"initialize\",\"params\":{\"protocolVersion\":\"2025-06-18\",\"capabilities\":{},\"clientInfo\":{\"name\":\"curl\",\"version\":\"1\"}}}'
   ```
   `200` with `serverInfo.name = UPTGT_AI_TEACHER` means the server is fine.

| Symptom | Cause | Fix |
|---|---|---|
| Claude: "Couldn't reach the MCP server" | Service asleep (free plan), wrong URL, or deploy failed | Open `/health` first to wake it; use the URL ending in `/mcp`; check Render **Logs** |
| Claude: "Authorization with the MCP server failed" | Wrong `PUBLIC_BASE_URL`, or sign-in page expired | Check quick-check 2; remove the connector and add it again; type the password within 10 minutes |
| Sign-in page says "Password galat hai" | Wrong `TEACHER_PASSWORD` | Check it in Render → Environment (it is case-sensitive) |
| "Bahut galat attempts" | 5 wrong passwords | Click **Connect** in Claude again to get a fresh page |
| `401 Unauthorized` with Claude Code / mcp-remote | Missing `Bearer ` prefix or wrong key | Header must be exactly `Authorization: Bearer <MCP_API_KEY>` |
| Server won't start: "Set MCP_API_KEY and/or TEACHER_PASSWORD" | No auth configured | Set at least one; the server refuses to run without authentication |
| "MCP_API_KEY must be at least 24 characters" | Short key | `python -c "import secrets; print(secrets.token_urlsafe(32))"` |
| `/health` shows `"database":"error"` (503) | Database down, expired (free plan) or wrong `DATABASE_URL` | Check the Render database status; free databases expire after 30 days |
| Tools don't appear in a chat | Connector switched off for this chat | **+ → Connectors** → turn on UPTGT AI Teacher |
| Claude reveals answers early | Instructions not loaded | Paste `CLAUDE.md` into the Project instructions; remind Claude "answers evaluate_test ke baad" |
| "No built-in generator for …" | Topic has no code generator (e.g. Group Theory, Real Analysis) | Expected: Claude writes the MCQs and passes them in `questions`; the server still hides answers and grades |
| "Only N of M could be made without repeating" | Generator ran out of new variants at that level | Change `difficulty` or let Claude author extra questions |
| Times or "today" look wrong | Time zone | `APP_TIMEZONE` defaults to `Asia/Kolkata` |
| Desktop config method: `npx` not found | Node.js missing | Install Node.js LTS, or use the connector method instead |
| Want to log out all devices | Leaked password/key | Change `TEACHER_PASSWORD`/`MCP_API_KEY` on Render and run `DELETE FROM oauth_tokens;` |

## Local development issues
- `psycopg.OperationalError: connection refused` → PostgreSQL not running or wrong port in `DATABASE_URL`.
- Tests wipe `TEST_DATABASE_URL`. Use a separate database (e.g. `uptgt_test`).
- Docker on Windows reaching a laptop database: use `host.docker.internal` as the host.

## Logs
Render → service → **Logs**. Each tool call logs `tool=<name> ok in <ms>`; failures log the error type.
Tokens and passwords are never logged.
