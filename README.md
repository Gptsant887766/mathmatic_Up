# UPTGT_AI_TEACHER

A remote **MCP server** that turns Claude into a personal UP TGT Mathematics teacher. It stores your progress in
PostgreSQL so the same class continues on **Claude Desktop, Claude Web and Claude Android**.

Type in Claude: **"Start my UP TGT Mathematics Day 1 class."** Claude reads your saved progress, does pending
revisions, teaches in Hinglish step by step, gives MCQs without revealing answers, grades them with +3/−1 marking,
and saves everything.

## What's inside

| Part | Details |
|---|---|
| MCP SDK | Official Python SDK **`mcp==2.3.0`** (in v2, `FastMCP` is renamed **`MCPServer`**; `from mcp.server.mcpserver import MCPServer`) |
| Transport | Streamable HTTP at **`/mcp`** (stateless, JSON responses) |
| Auth | `Authorization: Bearer …` with **either** a static API key **or** OAuth 2.1 access tokens (DCR + PKCE S256, password page) |
| Other endpoints | `GET /health` (checks the database), `GET /` (service info), OAuth: `/.well-known/*`, `/register`, `/authorize`, `/token`, `/revoke`, `/oauth/login` |
| Database | PostgreSQL via SQLAlchemy 2 + psycopg 3, pooled (`pool_pre_ping`, recycle 30 min), Alembic migrations |
| Validation | Pydantic models for every tool input and structured output |
| Tests | 170 pytest tests (protocol, auth, OAuth flow, every tool, migrations, MCQ maths checks) |
| Deploy | `Dockerfile` + Render Blueprint `render.yaml` |

### The 12 tools

| Tool | What it does |
|---|---|
| `get_daily_dashboard` | Class day number, today's study time vs 8 h, streak, due revisions, current/next topic, weak topics, unfinished tests, today's plan |
| `get_student_profile` | Reads (or updates) the profile: UP TGT Mathematics 2026, Beginner/Weak, 8 h/day, Hinglish, step-by-step |
| `syllabus_tracker` | 18 modules / 60 topics mapped to the **official UPESSC 2026 TGT Maths units**, status per topic, next topic |
| `explain_topic` | 15-step lesson plan (Introduction → … → Interactive test), formulas, common mistakes, your history on the topic |
| `formula_notes` | 120 seeded formulas; add your own; search |
| `generate_mcqs` | Practice set with **answers hidden**. 38 topics have code-checked generators; for others Claude writes MCQs and the server stores/grades them. Duplicate questions are blocked by fingerprint |
| `generate_mock_test` | Exam-style mixed test, 1 min/question, +3/−1 |
| `evaluate_test` | Grades once, reveals answers + step-by-step solutions + option-wise explanations, logs mistakes, updates accuracy |
| `track_progress` | Saves topic status, study minutes per activity, notes, mistakes; or returns a summary |
| `identify_weakness` | Weak topics (accuracy < 60 % after ≥ 5 answers, or frequent recent mistakes), strong topics, frequent mistakes |
| `revision_scheduler` | Spaced repetition on **Day 1, 3, 7, 15, 30** after completion; below 60 % adds a remedial revision |
| `create_study_plan` | 8-hour plan (2 h concept, 2 h practice, 2 h MCQ, 1 h revision, 1 h test); change and save your own schedule |

There is also an MCP prompt, `start_class`, which you can pick from Claude's prompt menu.

### Syllabus source
Units come from the UPESSC "Revised Syllabus and Scheme → TGT → Mathematics (Code 07)", effective 2026, and the exam
scheme in Advertisement 07/2026 (checked 14 Dec 2026): 90 Maths + 30 GK MCQs, 360 marks, +3/−1, 2 hours.
All topics you asked for are included; extra official units were added (Commercial Maths, Geometry, Complex Numbers,
P&C, Binomial, Theory of Equations, Set Theory/Group Theory, Real Analysis, Statics, Dynamics). Foundation topics not
named in the official text (e.g. Indices) are marked `in_official_syllabus: false`. Unit-wise weightage is not
officially published. **Re-verify when the next notification comes out.**

---

## 1. Run it on your Windows 11 laptop

Prerequisites: Python 3.11+, Git, and PostgreSQL (install from postgresql.org, or run `docker run -p 5432:5432 -e POSTGRES_PASSWORD=postgres postgres:16`).

```powershell
git clone https://github.com/<you>/uptgt-ai-teacher.git
cd uptgt-ai-teacher
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
copy .env.example .env      # then edit .env: DATABASE_URL, MCP_API_KEY, TEACHER_PASSWORD
```

Create the database once: `psql -U postgres -c "CREATE DATABASE uptgt;"`

Load the `.env` values into the shell (PowerShell):
```powershell
Get-Content .env | Where-Object { $_ -match '^[A-Z_]+=' } | ForEach-Object { $k,$v = $_ -split '=',2; Set-Item "env:$k" $v }
python -m app.main          # runs migrations + seed, serves http://localhost:8000/mcp
```

Check: open http://localhost:8000/health → `{"status":"ok","database":"ok",...}`

### Run the tests
```powershell
psql -U postgres -c "CREATE DATABASE uptgt_test;"
$env:TEST_DATABASE_URL = "postgresql://postgres:postgres@localhost:5432/uptgt_test"
python -m pytest -v
```
The test database is wiped and rebuilt on every run — never point it at your real database.

### Run with Docker
```powershell
docker build -t uptgt-ai-teacher .
docker run --env-file .env -p 8000:8000 uptgt-ai-teacher
```
(If PostgreSQL runs on the laptop, use `host.docker.internal` instead of `localhost` in `DATABASE_URL`.)

### Database migrations
Migrations run automatically at start-up (`RUN_MIGRATIONS_ON_START=true`). Manually: `alembic upgrade head`.
After changing `app/models.py`: `alembic revision --autogenerate -m "describe change"` and commit the new file in
`migrations/versions/`. A test fails if models and migrations drift apart.

---

## 2. Put it on GitHub

1. Create a **private** repository on github.com (e.g. `uptgt-ai-teacher`). Don't add a README there.
2. In the project folder:
   ```powershell
   git init
   git add .
   git status            # make sure .env is NOT listed (it is in .gitignore)
   git commit -m "UPTGT_AI_TEACHER MCP server"
   git branch -M main
   git remote add origin https://github.com/<you>/uptgt-ai-teacher.git
   git push -u origin main
   ```
3. GitHub Actions (`.github/workflows/tests.yml`) runs the full test suite against PostgreSQL on every push.

Never commit `.env`, API keys or passwords.

---

## 3. Deploy on Render

1. Sign in at render.com with GitHub. **New → Blueprint** → select the repository. Render reads `render.yaml` and
   proposes a web service `uptgt-ai-teacher` (Docker, Singapore) and a PostgreSQL database `uptgt-db`.
2. When asked, type a **TEACHER_PASSWORD** (≥ 10 characters). `MCP_API_KEY` is generated by Render automatically.
3. Review the plan sizes in `render.yaml` before you click **Apply**:
   - `0.5c-512mb` web service: always on. On `free` it sleeps after 15 minutes idle and takes ~1 minute to wake,
     which can make Claude's connection time out.
   - `0.1c-256mb` Postgres: persistent. A `free` Render Postgres database **expires 30 days after creation**
     (then a 14-day grace period) — your progress would be lost. Use a paid database for real study.
4. After the deploy finishes, open `https://uptgt-ai-teacher.onrender.com/health` (your exact URL is shown at the top of
   the service page). Render serves HTTPS on port 443 and forwards to the container's `$PORT`.

**Your MCP URL is:** `https://<your-service>.onrender.com/mcp`

Copy `MCP_API_KEY` from Render → service → **Environment** if you need the static key (Claude Code / mcp-remote).

---

## 4. Connect Claude

### Claude Web, Claude Desktop and Claude Android (OAuth — the normal way)
Claude's custom connectors sign in with OAuth. A fixed bearer token ("Request headers") is a **beta that only some
organizations see**, so this server ships its own small OAuth sign-in: you type your `TEACHER_PASSWORD` once.

1. On claude.ai (or Claude Desktop) open **Customize → Connectors → Add custom connector**.
2. Name: `UPTGT AI Teacher`. URL: `https://<your-service>.onrender.com/mcp`.
3. If asked for **Authentication**, choose **Sign in now**; for **OAuth client**, choose **Register automatically**.
   Leave client ID/secret empty.
4. Click **Add**, then **Connect**. A page "UPTGT AI Teacher" opens: type your teacher password → **Allow Claude**.
5. The connector now syncs to your account, so it works in Claude Desktop and in the Claude Android app (signed in
   with the same account). In a chat, check it is switched on under **+ → Connectors**.
6. For the best results, create a claude.ai **Project** called "UP TGT Maths" and paste the contents of `CLAUDE.md`
   into the Project instructions. (The server also sends short teaching instructions to Claude automatically.)

Then type: **Start my UP TGT Mathematics Day 1 class.**

### If your organization shows "Request headers" (beta)
Choose **No sign-in**, add header `authorization` with value `Bearer <MCP_API_KEY>` (include the word `Bearer` and a space).

### Claude Code (CLI)
```bash
claude mcp add --transport http uptgt https://<your-service>.onrender.com/mcp --header "Authorization: Bearer <MCP_API_KEY>"
```

### Claude Desktop via config file (alternative to the connector)
`%APPDATA%\Claude\claude_desktop_config.json` (needs Node.js for `npx`):
```json
{
  "mcpServers": {
    "uptgt": {
      "command": "npx",
      "args": ["-y", "mcp-remote", "https://<your-service>.onrender.com/mcp", "--header", "Authorization:${AUTH}"],
      "env": { "AUTH": "Bearer <MCP_API_KEY>" }
    }
  }
}
```
Restart Claude Desktop after editing. Prefer the connector above; it needs no file and works on all devices.

---

## 5. Security notes
- Every MCP call needs a valid bearer token; `/health` and `/` expose no student data.
- Tokens are compared in constant time; OAuth tokens are stored only as SHA-256 hashes; refresh tokens rotate;
  authorization codes are single-use and expire in 5 minutes; 5 wrong passwords cancel a sign-in attempt.
- Tokens are never accepted in the URL. Secrets come only from environment variables.
- To log out every device: change `TEACHER_PASSWORD` and run `DELETE FROM oauth_tokens;` (or rotate `MCP_API_KEY`).

## 6. Project layout
```
app/            server.py (MCP + tools), services.py (logic), models.py, schemas.py, auth.py,
                question_bank.py (MCQ generators), curriculum.py (syllabus + formulas), seed.py, config.py, db.py, main.py
migrations/     Alembic migrations
tests/          pytest suite
CLAUDE.md       permanent teaching instructions
docs/TROUBLESHOOTING.md
```

See **docs/TROUBLESHOOTING.md** if something doesn't work.
