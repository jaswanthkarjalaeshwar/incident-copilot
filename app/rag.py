"""
Retrieval-augmented context builder: turns a ticket into a KB query,
retrieves candidate articles, and formats them for the triage prompt.
"""
from app.azure_search_client import search_kb
from app.models import KBMatch, TicketInput

MAX_ARTICLE_CHARS = 2000


def build_kb_query(ticket: TicketInput) -> str:
    parts = [ticket.subject, ticket.description]
    if ticket.logs_text:
        parts.append(ticket.logs_text[:2000])  # cap log excerpt length
    return "\n".join(parts)


def retrieve_kb_context(ticket: TicketInput) -> tuple[list[KBMatch], str]:
    query = build_kb_query(ticket)
    matches = search_kb(query)

    if not matches:
        return [], "No related knowledge base articles were found."

    formatted = "\n\n".join(
        f"[{m.id}] {m.title} (relevance score: {m.score:.3f})\n{m.content[:MAX_ARTICLE_CHARS]}".rstrip()
        for m in matches
    )
    return matches, formatted
