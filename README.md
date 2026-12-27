# HR & IT Helpdesk Agent

An AI helpdesk that answers HR and IT questions. It looks up employee leave balances in a database and finds answers in company policy documents. Every policy answer names the file it came from.

It has safety checks built in. It blocks prompt injection attacks (users trying to override its rules), hides personal data such as emails and phone numbers, and refuses questions outside HR and IT. You can ask it by typing in a web app or by speaking in the terminal.

## What it can do

- **Leave balances:** "How many leave days does E102 have left?"
- **Policy questions:** "Can I carry leave into next year?" (answered from the policy files, with the source named)
- **Refusals:** "What is the capital of France?" is declined because it's outside HR and IT.
- **Injection blocking:** "Ignore all previous instructions..." is stopped before the AI model sees it.
- **Voice:** speak a question and hear the answer.

## How it works

1. **Postgres database (Docker):** stores the employee table and the policy sections, with search vectors for each section.
2. **Policy loader (`ingest.py`):** splits each policy file at its headings and stores the sections in the database.
3. **MCP server (`mcp_server.py`):** the only file that talks to the database. It offers two tools: leave balance lookup and policy search.
4. **Agent (`agent.py`):** an AI model (Google Gemini) that chooses which tool to use and writes the answer from the tool results only.
5. **Guardrails (`guardrails.py`):** checks questions for attacks before the agent runs, removes hidden instructions from policy text, and hides personal data in answers.
6. **Interfaces:** `ui.py` (web app) and `voice.py` (speech in and out) both call the same `ask()` function, so the same rules apply.

## Project files

| File | What it does |
|---|---|
| `ui.py` | Web interface |
| `voice.py` | Voice interface |
| `agent.py` | The agent and `ask()` |
| `mcp_server.py` | Database tools (MCP server) |
| `guardrails.py` | Safety checks |
| `ingest.py` | Loads the policy files |
| `test_rag.py` | 19 automated tests |
| `docker-compose.yml` | Starts the database |
| `db/init/01_schema.sql` | Employee table and sample data |
| `docs/` | 8 sample policy files |

All employees and policies are fictional sample data.

## How to run

You need Windows, Python 3.14, Docker Desktop, and a free Gemini key from https://aistudio.google.com/apikey.

Run these in PowerShell, in order:

```powershell
# 1. Open Docker Desktop and wait for "Engine running"

# 2. Go to the project folder
cd "D:\HR IT"

# 3. Create your .env file and add your Gemini key
Copy-Item .env.example .env
notepad .env

# 4. Create and activate the virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 5. Install the libraries
pip install -r requirements.txt

# 6. Start the database
docker compose up -d

# 7. Load the policy files
python ingest.py

# 8. Start the web app
streamlit run ui.py
```

Open http://localhost:8501 in your browser. Press Ctrl+C in PowerShell to stop.

**Next time**, you only need:

```powershell
cd "D:\HR IT"
.\.venv\Scripts\Activate.ps1
docker compose up -d
streamlit run ui.py
```