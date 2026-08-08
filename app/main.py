"""
Incident Copilot API.

Run locally:
    uvicorn app.main:app --reload

Endpoints:
    POST /tickets/attachments   -> upload a screenshot/log file, get back a blob URL
    POST /tickets/triage        -> run full triage on a ticket (RAG + severity + summary)
    GET  /kb/search              -> raw KB search, useful for debugging the retriever
    GET  /health                 -> liveness check
"""
from fastapi import FastAPI, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.models import TicketInput, TriageResult, KBMatch
from app.triage import run_triage
from app.azure_search_client import search_kb
from app.azure_blob_client import upload_attachment

app = FastAPI(
    title="Incident Copilot",
    description="AI-powered incident triage: severity classification, business impact, "
    "and RAG-grounded investigation guidance for support engineers.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten before any real deployment
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/tickets/attachments")
async def upload_ticket_attachment(file: UploadFile) -> dict:
    try:
        file_bytes = await file.read()
        url = upload_attachment(file_bytes, file.filename, file.content_type or "application/octet-stream")
        return {"blob_url": url}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Upload failed: {e}")


@app.post("/tickets/triage", response_model=TriageResult)
def triage_ticket(ticket: TicketInput) -> TriageResult:
    try:
        return run_triage(ticket)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Triage failed: {e}")


@app.get("/kb/search", response_model=list[KBMatch])
def kb_search(q: str) -> list[KBMatch]:
    try:
        return search_kb(q)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"KB search failed: {e}")
