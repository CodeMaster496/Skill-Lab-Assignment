import csv
import io
from pathlib import Path
from contextlib import asynccontextmanager

import psycopg
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from database import create_tables, get_connection
from triage import TEAMS, classify, mode

STATIC = Path(__file__).resolve().parents[1] / "static"


@asynccontextmanager
async def lifespan(app):
    create_tables()
    yield


app = FastAPI(title="Relay | Support triage", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.exception_handler(psycopg.Error)
async def db_error(request, exc):
    return JSONResponse({"detail": "Database unavailable. Check PostgreSQL and .env."}, 503)


class Ticket(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    ticket_text: str = Field(min_length=1, max_length=3000, pattern=r"^[^\x00]+$")


class Batch(BaseModel):
    csv_text: str = Field(max_length=200000)


def analyze(ticket):
    try:
        result = classify(ticket.ticket_text)
    except RuntimeError as error:
        raise HTTPException(502, str(error))
    return (ticket.ticket_text, result.category, result.priority, result.sentiment,
            TEAMS[result.category], result.suggested_reply)


def save(items):
    rows = [analyze(item) for item in items]
    saved = []
    with get_connection() as conn:
        for row in rows:
            cursor = conn.execute("""
                INSERT INTO tickets (ticket_text, category, priority, sentiment,
                                     assigned_team, suggested_reply)
                VALUES (%s,%s,%s,%s,%s,%s) RETURNING *
            """, row)
            saved.append(cursor.fetchone())
    return saved


@app.get("/")
def home():
    return FileResponse(STATIC / "index.html")


@app.get("/mode")
def current_mode():
    return {"mode": mode()}


@app.post("/triage", status_code=201)
def triage(ticket: Ticket):
    return save([ticket])[0]


@app.post("/bulk", status_code=201)
def bulk(batch: Batch):
    reader = csv.DictReader(io.StringIO(batch.csv_text.lstrip("\ufeff")), strict=True)
    items = []
    try:
        if not reader.fieldnames or "ticket_text" not in reader.fieldnames:
            raise HTTPException(422, "CSV needs a ticket_text header.")
        for row in reader:
            if None in row or len(items) >= 50:
                raise HTTPException(422, "Check CSV quoting and the 50-ticket limit.")
            items.append(Ticket(ticket_text=row["ticket_text"]))
    except (csv.Error, ValidationError):
        raise HTTPException(422, f"Invalid CSV or ticket at line {reader.line_num}.")
    if not items:
        raise HTTPException(422, "CSV contains no tickets.")
    return save(items)


@app.get("/tickets")
def tickets():
    with get_connection() as conn:
        return conn.execute("SELECT * FROM tickets ORDER BY id DESC").fetchall()


@app.get("/tickets/{ticket_id}")
def get_ticket(ticket_id: int):
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM tickets WHERE id=%s", (ticket_id,)).fetchone()
        if not row:
            raise HTTPException(404, "Ticket not found.")
        return row


@app.put("/tickets/{ticket_id}")
def update(ticket_id: int, ticket: Ticket):
    values = analyze(ticket)
    with get_connection() as conn:
        row = conn.execute("""
            UPDATE tickets SET ticket_text=%s, category=%s, priority=%s,
            sentiment=%s, assigned_team=%s, suggested_reply=%s
            WHERE id=%s RETURNING *
        """, (*values, ticket_id)).fetchone()
        if not row:
            raise HTTPException(404, "Ticket not found.")
        return row


@app.delete("/tickets/{ticket_id}")
def delete(ticket_id: int):
    with get_connection() as conn:
        if not conn.execute("DELETE FROM tickets WHERE id=%s", (ticket_id,)).rowcount:
            raise HTTPException(404, "Ticket not found.")
    return {"deleted": ticket_id}
