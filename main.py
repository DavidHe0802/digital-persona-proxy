"""
Digital Persona proxy: FastAPI REST API for Google Workspace (Gmail, Calendar, Drive, Sheets, Docs).
Uses OAuth2 refresh token; no CLI dependency.
Run with: uvicorn main:app --reload --host 0.0.0.0 --port 8081
Requires: API_MASTER_KEY, REFRESH_TOKEN, CLIENT_ID, CLIENT_SECRET in .env.
"""
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import List, Optional, Union

from dotenv import load_dotenv
from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

from auth import is_auth_configured, verify_api_key
import google_api

_base = Path(__file__).resolve().parent
load_dotenv(_base / ".env")

app_router = APIRouter(dependencies=[Depends(verify_api_key)])


# --- Gmail ---

@app_router.get("/gmail/search")
def gmail_search(
    q: str = Query(..., description="Gmail search query (e.g. is:unread newer_than:7d)"),
    max_results: int = Query(10, alias="max", ge=1, le=100),
) -> dict:
    """Search Gmail; returns messages (metadata) matching query."""
    try:
        return google_api.gmail_search(q, max_results=max_results)
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))


class GmailSendBody(BaseModel):
    to: str = Field(..., description="Recipient email")
    subject: str = Field("", description="Subject")
    body: str = Field("", description="Body (plain text)")


@app_router.post("/gmail/send")
def gmail_send(body: GmailSendBody) -> dict:
    """Send an email via Gmail."""
    try:
        out = google_api.gmail_send(body.to, body.subject, body.body)
        return {"ok": True, "id": out.get("id"), "message": "sent"}
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))


# --- Calendar ---

@app_router.get("/calendar/events")
def calendar_events(
    max_results: int = Query(50, alias="max", ge=1, le=250),
    time_min: Optional[str] = Query(None, alias="timeMin"),
    time_max: Optional[str] = Query(None, alias="timeMax"),
) -> dict:
    """List calendar events from primary calendar."""
    try:
        return google_api.calendar_events(
            max_results=max_results,
            time_min=time_min,
            time_max=time_max,
        )
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))


class CalendarCreateEventBody(BaseModel):
    model_config = {"populate_by_name": True}
    summary: str = Field(..., description="Event title")
    start: str = Field(..., description="Start datetime ISO 8601 e.g. 2026-03-20T14:00:00")
    end: str = Field(..., description="End datetime ISO 8601 e.g. 2026-03-20T15:00:00")
    timeZone: Optional[str] = Field("Asia/Hong_Kong", description="IANA timezone")
    description: Optional[str] = None
    location: Optional[str] = None


@app_router.post("/calendar/events")
def calendar_create_event(body: CalendarCreateEventBody) -> dict:
    """Create an event on the primary calendar."""
    try:
        return google_api.calendar_create_event(
            summary=body.summary,
            start_datetime=body.start,
            end_datetime=body.end,
            timezone=body.timeZone or "Asia/Hong_Kong",
            description=body.description,
            location=body.location,
        )
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))


# --- Drive ---

@app_router.get("/drive/search")
def drive_search(
    q: str = Query(..., description="Drive search query (e.g. mimeType='application/pdf')"),
    max_results: int = Query(20, alias="max", ge=1, le=100),
) -> dict:
    """Search Google Drive; returns files list."""
    try:
        return google_api.drive_search(q, max_results=max_results)
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))


# --- Sheets ---

@app_router.get("/sheets/get")
def sheets_get(
    spreadsheet_id: str = Query(..., alias="spreadsheetId"),
    range: Optional[str] = Query(None, description="A1 range e.g. Sheet1!A1:D10"),
) -> dict:
    """Get spreadsheet values for a range."""
    try:
        return google_api.sheets_get(spreadsheet_id, range_name=range)
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))


class SheetsUpdateBody(BaseModel):
    model_config = {"populate_by_name": True}
    spreadsheet_id: str = Field(..., alias="spreadsheetId")
    range: str = Field(..., description="A1 range")
    values: List[List[Union[str, int, float]]] = Field(..., description="2D array of values")


@app_router.post("/sheets/update")
def sheets_update(body: SheetsUpdateBody) -> dict:
    """Update a range in a spreadsheet."""
    try:
        return google_api.sheets_update(body.spreadsheet_id, body.range, body.values)
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))


class SheetsAppendBody(BaseModel):
    model_config = {"populate_by_name": True}
    spreadsheet_id: str = Field(..., alias="spreadsheetId")
    range: Optional[str] = Field(None, description="Sheet name or A1 range")
    values: List[List[Union[str, int, float]]] = Field(..., description="Rows to append")


@app_router.post("/sheets/append")
def sheets_append(body: SheetsAppendBody) -> dict:
    """Append rows to a spreadsheet."""
    try:
        return google_api.sheets_append(
            body.spreadsheet_id, body.values, range_name=body.range
        )
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))


# --- Docs ---

@app_router.get("/docs/cat")
def docs_cat(
    document_id: str = Query(..., alias="documentId"),
) -> dict:
    """Get Google Doc content as plain text (Drive export)."""
    try:
        content = google_api.docs_cat(document_id)
        return {"content": content, "documentId": document_id}
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))


# --- App ---

@asynccontextmanager
async def lifespan(app):
    yield


app = FastAPI(
    title="Digital Persona — Google Workspace Proxy API",
    description="REST API for Gmail, Calendar, Drive, Sheets, Docs using OAuth2. For use by Tencent Cloud Agent via ngrok.",
    lifespan=lifespan,
)


@app.get("/health")
def health():
    """No auth. Returns 200 and whether API_MASTER_KEY is set."""
    return {"status": "ok", "auth_configured": is_auth_configured()}


app.include_router(app_router)
