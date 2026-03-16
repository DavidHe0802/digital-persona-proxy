"""
Google Workspace API client using OAuth2 refresh token.
Uses REFRESH_TOKEN, CLIENT_ID, CLIENT_SECRET from environment.
No CLI dependency.
"""
import base64
import os
from email.mime.multipart import MIMEMultipart
from urllib.parse import quote
from email.mime.text import MIMEText
from typing import Any, Dict, List, Optional

import requests


def _get_env(name: str) -> str:
    v = os.environ.get(name, "").strip()
    if not v:
        raise RuntimeError(f"{name} must be set in environment (.env)")
    return v


def get_access_token() -> str:
    """Return ACCESS_TOKEN from env if set; else exchange REFRESH_TOKEN for a new access token."""
    access_token = os.environ.get("ACCESS_TOKEN", "").strip()
    if access_token:
        return access_token
    url = "https://oauth2.googleapis.com/token"
    data = {
        "client_id": _get_env("CLIENT_ID"),
        "client_secret": _get_env("CLIENT_SECRET"),
        "refresh_token": _get_env("REFRESH_TOKEN"),
        "grant_type": "refresh_token",
    }
    r = requests.post(url, data=data, timeout=30)
    r.raise_for_status()
    return r.json()["access_token"]


def _headers(access_token: str) -> Dict[str, str]:
    return {"Authorization": f"Bearer {access_token}"}


# --- Gmail ---


def gmail_search(q: str, max_results: int = 10) -> Dict[str, Any]:
    """List message IDs matching query, then fetch minimal message list."""
    token = get_access_token()
    base = "https://gmail.googleapis.com/gmail/v1/users/me"
    # List messages
    r = requests.get(
        f"{base}/messages",
        headers=_headers(token),
        params={"q": q, "maxResults": max_results},
        timeout=30,
    )
    r.raise_for_status()
    data = r.json()
    message_ids = [m["id"] for m in data.get("messages", [])]
    if not message_ids:
        return {"messages": [], "resultSizeEstimate": data.get("resultSizeEstimate", 0)}
    # Batch get snippet + threadId for each (optional: full payload in one go via batch or multiple calls)
    messages = []
    for mid in message_ids:
        mr = requests.get(
            f"{base}/messages/{mid}",
            headers=_headers(token),
            params={"format": "metadata", "metadataHeaders": ["Subject", "From", "To", "Date"]},
            timeout=30,
        )
        mr.raise_for_status()
        messages.append(mr.json())
    return {"messages": messages, "resultSizeEstimate": data.get("resultSizeEstimate", 0)}


def gmail_send(to: str, subject: str, body: str) -> Dict[str, Any]:
    """Send a plain-text email."""
    token = get_access_token()
    msg = MIMEMultipart()
    msg["To"] = to
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain"))
    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode("ascii").rstrip("=")
    r = requests.post(
        "https://gmail.googleapis.com/gmail/v1/users/me/messages/send",
        headers={**_headers(token), "Content-Type": "application/json"},
        json={"raw": raw},
        timeout=30,
    )
    r.raise_for_status()
    return r.json()


# --- Calendar ---


def calendar_events(
    max_results: int = 50,
    time_min: Optional[str] = None,
    time_max: Optional[str] = None,
) -> Dict[str, Any]:
    """List events from primary calendar."""
    token = get_access_token()
    params = {
        "singleEvents": True,
        "orderBy": "startTime",
        "maxResults": max_results,
    }
    if time_min:
        params["timeMin"] = time_min
    if time_max:
        params["timeMax"] = time_max
    r = requests.get(
        "https://www.googleapis.com/calendar/v3/calendars/primary/events",
        headers=_headers(token),
        params=params,
        timeout=30,
    )
    r.raise_for_status()
    return r.json()


def calendar_create_event(
    summary: str,
    start_datetime: str,
    end_datetime: str,
    timezone: str = "Asia/Hong_Kong",
    description: Optional[str] = None,
    location: Optional[str] = None,
) -> Dict[str, Any]:
    """Create an event on the primary calendar."""
    token = get_access_token()
    body = {
        "summary": summary,
        "start": {"dateTime": start_datetime, "timeZone": timezone},
        "end": {"dateTime": end_datetime, "timeZone": timezone},
    }
    if description is not None:
        body["description"] = description
    if location is not None:
        body["location"] = location
    r = requests.post(
        "https://www.googleapis.com/calendar/v3/calendars/primary/events",
        headers={**_headers(token), "Content-Type": "application/json"},
        json=body,
        timeout=30,
    )
    r.raise_for_status()
    return r.json()


# --- Drive ---


def drive_search(q: str, max_results: int = 20) -> Dict[str, Any]:
    """Search/list Drive files with query."""
    token = get_access_token()
    r = requests.get(
        "https://www.googleapis.com/drive/v3/files",
        headers=_headers(token),
        params={
            "q": q,
            "pageSize": max_results,
            "fields": "files(id,name,mimeType,webViewLink,modifiedTime)",
        },
        timeout=30,
    )
    r.raise_for_status()
    return r.json()


# --- Sheets ---


def sheets_get(spreadsheet_id: str, range_name: Optional[str] = None) -> Dict[str, Any]:
    """Get values from a range. range_name e.g. Sheet1!A1:D10 or just Sheet1."""
    token = get_access_token()
    range_param = quote(range_name or "Sheet1", safe="")
    r = requests.get(
        f"https://sheets.googleapis.com/v4/spreadsheets/{spreadsheet_id}/values/{range_param}",
        headers=_headers(token),
        timeout=30,
    )
    r.raise_for_status()
    return r.json()


def sheets_update(
    spreadsheet_id: str, range_name: str, values: List[List[Any]]
) -> Dict[str, Any]:
    """Update a range with values."""
    token = get_access_token()
    range_enc = quote(range_name, safe="")
    r = requests.put(
        f"https://sheets.googleapis.com/v4/spreadsheets/{spreadsheet_id}/values/{range_enc}",
        headers={**_headers(token), "Content-Type": "application/json"},
        params={"valueInputOption": "USER_ENTERED"},
        json={"values": values},
        timeout=30,
    )
    r.raise_for_status()
    return r.json()


def sheets_append(
    spreadsheet_id: str, values: List[List[Any]], range_name: Optional[str] = None
) -> Dict[str, Any]:
    """Append rows to a sheet."""
    token = get_access_token()
    range_param = quote(range_name or "Sheet1", safe="")
    r = requests.post(
        f"https://sheets.googleapis.com/v4/spreadsheets/{spreadsheet_id}/values/{range_param}:append",
        headers={**_headers(token), "Content-Type": "application/json"},
        params={"valueInputOption": "USER_ENTERED"},
        json={"values": values},
        timeout=30,
    )
    r.raise_for_status()
    return r.json()


# --- Docs ---


def docs_cat(document_id: str) -> str:
    """Export Google Doc as plain text via Drive export."""
    token = get_access_token()
    r = requests.get(
        f"https://www.googleapis.com/drive/v3/files/{document_id}/export",
        headers=_headers(token),
        params={"mimeType": "text/plain"},
        timeout=30,
    )
    r.raise_for_status()
    return r.text
