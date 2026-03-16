# Digital Persona Proxy — Google Workspace API

FastAPI REST API proxy for Google Workspace (Gmail, Calendar, Drive, Sheets, Docs). Uses OAuth2 refresh token for authentication. Designed for use by external agents (e.g. Tencent Cloud Agent) via ngrok.

## Stack

- **Backend:** Python 3, FastAPI, uvicorn
- **Google API access:** OAuth2 refresh token via `requests` (no Google client library)
- **Auth:** `X-API-KEY` header validated against `API_MASTER_KEY`

---

## Quick start

### 1. Configure environment

Copy `.env.example` to `.env` and fill in your credentials:

```bash
cp .env.example .env
```

Required variables:
- `API_MASTER_KEY` — secret key for `X-API-KEY` header authentication
- `REFRESH_TOKEN`, `CLIENT_ID`, `CLIENT_SECRET` — Google OAuth2 credentials
- `ACCESS_TOKEN` (optional) — use a current token to skip refresh (expires in ~1h)

### 2. Run with Docker (recommended)

```bash
docker compose up --build
```

Or with plain Docker:

```bash
docker build -t digital-persona-proxy .
docker run -p 8081:8081 --env-file .env digital-persona-proxy
```

### 3. Run locally (with Python)

```bash
python -m venv .venv
# Windows:
.\.venv\Scripts\Activate.ps1
# Linux/macOS:
source .venv/bin/activate

pip install -r requirements.txt
uvicorn main:app --reload --host 0.0.0.0 --port 8081
```

Or use the convenience scripts:

```bash
# Windows
.\scripts\run-proxy.ps1

# Linux/macOS
./scripts/run-proxy.sh
```

### 4. Verify

Open http://localhost:8081/health — you should get:

```json
{"status": "ok", "auth_configured": true}
```

---

## Exposing via ngrok

The proxy is typically exposed to external agents via ngrok:

```bash
# Start the proxy first (port 8081), then:
ngrok http 8081
```

Use the ngrok HTTPS URL as the agent's proxy base URL.

---

## Authentication

Every request (except `/health`) requires:

```
X-API-KEY: <API_MASTER_KEY>
```

Unauthorized requests receive `401`.

---

## Endpoints

### Health

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/health` | None | Returns status and whether auth is configured |

### Gmail

| Method | Path | Query / Body |
|--------|------|--------------|
| GET | `/gmail/search` | `q` (required), `max` (optional, 1-100) |
| POST | `/gmail/send` | JSON: `to`, `subject`, `body` |

### Calendar

| Method | Path | Query / Body |
|--------|------|--------------|
| GET | `/calendar/events` | `max`, `timeMin`, `timeMax` (all optional) |
| POST | `/calendar/events` | JSON: `summary`, `start`, `end` (ISO 8601), `timeZone`, `description`, `location` |

### Drive

| Method | Path | Query |
|--------|------|-------|
| GET | `/drive/search` | `q` (required), `max` (optional) |

### Sheets

| Method | Path | Query / Body |
|--------|------|--------------|
| GET | `/sheets/get` | `spreadsheetId`, `range` (optional) |
| POST | `/sheets/update` | JSON: `spreadsheetId`, `range`, `values` |
| POST | `/sheets/append` | JSON: `spreadsheetId`, `values`, `range` (optional) |

### Docs

| Method | Path | Query |
|--------|------|-------|
| GET | `/docs/cat` | `documentId` (required) |

---

## Project structure

```
main.py             # FastAPI app, all API routes
auth.py             # X-API-KEY authentication
google_api.py       # Google Workspace API client (OAuth2 refresh token)
requirements.txt    # Python dependencies
Dockerfile          # Container image
docker-compose.yml  # One-command up
scripts/            # Convenience run scripts
.env.example        # Environment template
```
