---
name: digital-persona-proxy
description: >-
  Instructions for a separate agent (e.g. Tencent Cloud Agent) that calls David
  (Runyu He)'s Digital Persona proxy API for Gmail, Calendar, Drive, Sheets, Docs.
  Use when configuring or documenting how that external agent should call the proxy
  via ngrok, which port to use (8081), and how to troubleshoot common issues.
---

# Digital Persona Proxy — Instructions for the Calling Agent

This document is for **the agent that calls the proxy** (e.g. Tencent Cloud Agent). It tells that agent how to reach the API, which port and URL to use, and how to troubleshoot common issues.

---

## Port and Server

The proxy runs on **port 8081** as a standalone FastAPI application.

| Port  | Server | What you get |
|-------|--------|---------------|
| **8081** | Digital Persona proxy (Gmail, Calendar, Drive, Sheets, Docs) | **JSON API** |

**Correct setup (for the human/operator):**

The **proxy must be running before ngrok**. If the proxy is not running, ngrok will report: "the agent failed to establish a connection to the upstream web service at localhost:8081".

```bash
# 1. Start the proxy FIRST and leave it running
#    Windows: .\scripts\run-proxy.ps1
#    Or: uvicorn main:app --host 0.0.0.0 --port 8081
#    You should see: "Uvicorn running on http://0.0.0.0:8081"

# 2. Verify: open http://localhost:8081/health in a browser — you should get {"status":"ok",...}

# 3. Then start ngrok (in a separate terminal)
ngrok http 8081
```

Use the ngrok URL from step 3 as the agent's proxy base URL.

---

## Authentication

Every request **must** include:

```
X-API-KEY: <API_MASTER_KEY>
```

The value of `API_MASTER_KEY` is configured in the proxy's `.env`. Unauthorized requests receive `401`.

---

## Base URL

The calling agent must use the **proxy** base URL:

- If using ngrok: the HTTPS URL from **`ngrok http 8081`** (e.g. `https://xxxx.ngrok-free.app`).
- All endpoint paths below are relative to this base (e.g. `{base}/gmail/search`).

---

## Endpoints (for the calling agent)

### Gmail

| Action   | Method | Path            | Query / Body |
|----------|--------|-----------------|--------------|
| Search   | GET    | `/gmail/search` | `q` (required), `max` (optional, 1-100) |
| Send     | POST   | `/gmail/send`   | JSON: `to`, `subject`, `body` |

### Calendar

| Action | Method | Path                | Query / Body |
|--------|--------|---------------------|--------------|
| List   | GET    | `/calendar/events` | Query: `max`, `timeMin`, `timeMax` (optional) |
| Create | POST   | `/calendar/events` | Body (JSON): `summary`, `start`, `end` (ISO 8601), `timeZone` (optional, default Asia/Hong_Kong), `description`, `location` (optional) |

### Drive

| Action | Method | Path             | Query |
|--------|--------|------------------|-------|
| Search | GET    | `/drive/search` | `q` (required), `max` (optional) |

### Sheets

| Action | Method | Path              | Query / Body |
|--------|--------|-------------------|--------------|
| Get    | GET    | `/sheets/get`    | `spreadsheetId`, `range` (optional) |
| Update | POST   | `/sheets/update` | JSON: `spreadsheetId`, `range`, `values` |
| Append | POST   | `/sheets/append` | JSON: `spreadsheetId`, `values`, `range` (optional) |

### Docs

| Action | Method | Path         | Query |
|--------|--------|--------------|-------|
| Get text | GET | `/docs/cat` | `documentId` (required) |

Responses are **JSON**.

---

## Example requests (for the calling agent)

**Health check (no auth):**

```
GET {base}/health
```

**Search Gmail:**

```
GET {base}/gmail/search?q=is:unread&max=20
X-API-KEY: <key>
```

**Send email:**

```
POST {base}/gmail/send
X-API-KEY: <key>
Content-Type: application/json

{"to": "user@example.com", "subject": "Hello", "body": "Message."}
```

**Get document text:**

```
GET {base}/docs/cat?documentId=DOC_ID
X-API-KEY: <key>
```

**Create calendar event:**

```
POST {base}/calendar/events
X-API-KEY: <key>
Content-Type: application/json

{"summary": "Team standup", "start": "2026-03-20T14:00:00", "end": "2026-03-20T14:30:00", "timeZone": "Asia/Hong_Kong", "description": "Optional", "location": "Optional"}
```

---

## Troubleshooting (for the calling agent to report)

| Symptom | Cause | Action |
|--------|--------|--------|
| "Failed to establish connection to upstream at localhost:8081" | **Proxy is not running** on 8081 | Start the proxy: `.\scripts\run-proxy.ps1` (Windows) or `uvicorn main:app --host 0.0.0.0 --port 8081`. Leave it running, then start `ngrok http 8081`. |
| Connection refused | Proxy not running | Start proxy: `uvicorn main:app --host 0.0.0.0 --port 8081`. Start proxy **before** ngrok. |
| 401 | Wrong or missing API key | Set `X-API-KEY` to the configured `API_MASTER_KEY` |
| 502 | Google or proxy error | Inspect `detail` in JSON response |
