"""
Unit tests for the triage pipeline. All Azure calls are mocked so this
suite runs with no live credentials and no network access.
"""
import json
from unittest.mock import patch

from app.models import TicketInput, KBMatch
from app.triage import run_triage

FAKE_MODEL_RESPONSE = json.dumps(
    {
        "severity": "SEV1",
        "business_impact_summary": "All Northwind Traders support staff are locked out of the "
        "dashboard, blocking their ability to serve their own customers.",
        "probable_root_causes": [
            "SSO token expiring mid-session due to stale client cache",
            "Clock skew between app server and identity provider",
        ],
        "recommended_next_steps": [
            "Check IdP token TTL configuration for the northwind user pool",
            "Verify clock sync between auth-service hosts and the IdP",
            "Ask the customer to clear cached tokens and retry",
        ],
        "relevant_kb_ids": ["kb-001"],
        "confidence": 0.82,
    }
)

FAKE_KB_MATCHES = [
    KBMatch(id="kb-001", title="Login failures after SSO token expiry", score=0.91, url="https://kb.example.com/articles/kb-001"),
    KBMatch(id="kb-002", title="Slow dashboard load times", score=0.31, url="https://kb.example.com/articles/kb-002"),
]


@patch("app.triage.chat_json", return_value=FAKE_MODEL_RESPONSE)
@patch("app.rag.search_kb", return_value=FAKE_KB_MATCHES)
def test_run_triage_happy_path(mock_search, mock_chat):
    ticket = TicketInput(
        ticket_id="TCK-10432",
        customer_name="Northwind Traders",
        subject="Users stuck in login loop",
        description="Team is stuck in a login loop since this morning.",
        logs_text="token_validation_failed reason=expired_token",
    )

    result = run_triage(ticket)

    assert result.ticket_id == "TCK-10432"
    assert result.severity == "SEV1"
    assert result.confidence == 0.82
    assert len(result.related_kb_articles) == 1
    assert result.related_kb_articles[0].id == "kb-001"
    assert "SSO token" in result.probable_root_causes[0]
