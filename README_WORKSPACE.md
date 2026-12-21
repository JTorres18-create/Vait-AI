# VAIT Private — build 01

This is a standalone development application. It does not replace main.py or the existing glasses or voice routes. Public sign-up is disabled. Do not expose this build to the public or use sensitive records until production hardening and deployment testing are completed.

## Files
- workspace_app.py: FastAPI server, password hashing, SQLite accounts/sessions/chats/notes and basic AI context retrieval.
- workspace.html: approved minimalist layout, connected to the server rather than localStorage.
- test_workspace.py: eight local automated tests using a fake AI responder, no API charges.
- requirements-workspace.txt: separate development dependencies.

## Windows local test (PowerShell)
Extract the ZIP to an ordinary private directory, or copy the four source/dependency files and this README to your local `vait-workspace-v3` checkout. Never upload private_data, any database, .env, or keys/passwords. Add `private_data/`, `*.sqlite3*` to .gitignore before starting the app in a git checkout.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-workspace.txt
.\.venv\Scripts\python.exe workspace_app.py set-password Jose
.\.venv\Scripts\python.exe workspace_app.py set-password Joan
$env:VAIT_LOCAL_HTTP = "1"
.\.venv\Scripts\python.exe -m uvicorn workspace_app:app --host 127.0.0.1 --port 8000
```
Open http://127.0.0.1:8000. Enter unique passwords (at least 12 characters) privately in the terminal. The password entry is hidden. No passwords should be sent through chat or committed to GitHub. Do not reuse your existing passwords. If port 8000 is in use, use 8001 instead.

For live chat, set OPENAI_API_KEY privately in your local environment before starting the server, using your own project credentials. The existing Railway key is not automatically available locally. Use VAIT_EVERYDAY_MODEL to select a model available to your API project. Without a key, sign-in, notes, and history work but live chat returns a configuration error. API calls may cost money. Do not paste your key in any chat. To run tests: `.\.venv\Scripts\python.exe -m unittest -v test_workspace.py`.

## GitHub and deployment
Copy only the five listed files to the `vait-workspace-v3` branch. Do not replace or merge main.py. Do not deploy to existing production Railway service. A separate private staging service with a persistent volume, HTTPS-only cookies (VAIT_LOCAL_HTTP unset), VAIT_WORKSPACE_DB pointing into the volume, secure account provisioning, authentication and real-model tests is the next milestone. SQLite is intended for a small private single-service deployment; migrate to PostgreSQL and add more robust authorization, rate limits, abuse controls, account recovery, data deletion and billing safeguards before public beta.

## Limits
Titles use the first message (editable); retrieval is basic keyword-based, with limited recent context and bounded notes, not semantic search. Calendar/finance folders currently store manual notes only. No public access, file uploads, migration of legacy personal memory, voice integration, autonomous coding, external account connections, or cross-chat semantic memory. The old service is unchanged and not connected to these accounts. This build was tested with FastAPI TestClient and JavaScript syntax checks, not a real browser or live AI provider. Do not use the test suite's sample passwords for real accounts.
