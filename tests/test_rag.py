"""The model can only ground an answer in text it has seen, so article content must reach the prompt."""
from unittest.mock import patch

from app.models import KBMatch, TicketInput
from app.rag import MAX_ARTICLE_CHARS, retrieve_kb_context

TICKET = TicketInput(ticket_id="TCK-1", subject="Login loop", description="Users are sent back to login.")


@patch("app.rag.search_kb")
def test_article_content_reaches_the_prompt(mock_search):
    mock_search.return_value = [
        KBMatch(id="kb-001", title="SSO token expiry", content="Clear the client token cache.", score=0.9)
    ]
    matches, context = retrieve_kb_context(TICKET)
    assert "[kb-001] SSO token expiry" in context
    assert "Clear the client token cache." in context
    assert "content" not in matches[0].model_dump()


@patch("app.rag.search_kb")
def test_long_articles_are_cut(mock_search):
    mock_search.return_value = [KBMatch(id="kb-002", title="Long", content="x" * 10_000, score=0.5)]
    _, context = retrieve_kb_context(TICKET)
    assert context.count("x") == MAX_ARTICLE_CHARS


@patch("app.rag.search_kb", return_value=[])
def test_no_matches_is_stated_plainly(mock_search):
    matches, context = retrieve_kb_context(TICKET)
    assert matches == []
    assert "No related knowledge base articles" in context
