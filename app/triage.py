"""
Core triage pipeline:
1. Retrieve relevant KB articles (RAG).
2. Ask the model to classify severity, summarize business impact,
   and propose root causes + next steps, grounded in the retrieved KB context.
3. Parse and validate the structured output.
"""
import json

from app.azure_openai_client import chat_json
from app.models import TicketInput, TriageResult, Severity
from app.rag import retrieve_kb_context

SYSTEM_PROMPT = """You are Incident Copilot, an assistant that helps support engineers triage \
customer incidents quickly and accurately.

Given a customer ticket, its logs, and a set of candidate knowledge base articles, you must:
1. Classify severity as one of: SEV1 (critical, customer-facing outage), SEV2 (major degradation), \
SEV3 (minor, workaround exists), SEV4 (cosmetic/low impact).
2. Summarize the business impact in 2-3 sentences, from the perspective of what the customer \
is actually unable to do.
3. List 2-4 probable root causes, ordered from most to least likely, based on the logs and \
description provided. Do not invent root causes unsupported by the evidence.
4. List 3-5 concrete next investigation steps an engineer should take.
5. Cite which of the provided KB article IDs (if any) are genuinely relevant. Do not cite an \
article unless it plausibly addresses the reported issue.
6. Provide a confidence score between 0 and 1 reflecting how certain you are given the available \
evidence.

Respond with ONLY a JSON object matching this exact shape:
{
  "severity": "SEV1" | "SEV2" | "SEV3" | "SEV4",
  "business_impact_summary": string,
  "probable_root_causes": string[],
  "recommended_next_steps": string[],
  "relevant_kb_ids": string[],
  "confidence": number
}
"""


def _build_user_prompt(ticket: TicketInput, kb_context: str) -> str:
    return f"""TICKET ID: {ticket.ticket_id}
CUSTOMER: {ticket.customer_name or "unknown"}
SUBJECT: {ticket.subject}

DESCRIPTION:
{ticket.description}

LOGS (excerpt):
{ticket.logs_text or "No logs provided."}

SCREENSHOT: {"Attached: " + ticket.screenshot_blob_url if ticket.screenshot_blob_url else "None attached."}

CANDIDATE KNOWLEDGE BASE ARTICLES:
{kb_context}
"""


def run_triage(ticket: TicketInput) -> TriageResult:
    kb_matches, kb_context = retrieve_kb_context(ticket)
    user_prompt = _build_user_prompt(ticket, kb_context)

    raw = chat_json(SYSTEM_PROMPT, user_prompt)
    parsed = json.loads(raw)

    relevant_ids = set(parsed.get("relevant_kb_ids", []))
    related_matches = [m for m in kb_matches if m.id in relevant_ids]

    return TriageResult(
        ticket_id=ticket.ticket_id,
        severity=Severity(parsed["severity"]),
        business_impact_summary=parsed["business_impact_summary"],
        probable_root_causes=parsed["probable_root_causes"],
        recommended_next_steps=parsed["recommended_next_steps"],
        related_kb_articles=related_matches,
        confidence=float(parsed["confidence"]),
    )
