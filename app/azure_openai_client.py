"""
Thin wrapper around the Azure OpenAI SDK so the rest of the app never
touches the SDK directly. Makes it easy to mock in tests.

Uses Azure's newer v1 API surface (GA since August 2025), which drops the
old dated `api-version` query parameter in favor of a stable `/openai/v1/`
route. This avoids the app breaking every time Azure retires an old dated
API version string.
"""
from openai import OpenAI

from app.config import get_settings

settings = get_settings()

_client: OpenAI | None = None


def get_client() -> OpenAI:
    global _client
    if _client is None:
        base_url = settings.azure_openai_endpoint.rstrip("/") + "/openai/v1/"
        _client = OpenAI(
            api_key=settings.azure_openai_api_key,
            base_url=base_url,
        )
    return _client


def chat_json(system_prompt: str, user_prompt: str, temperature: float = 0.2) -> str:
    """
    Calls the chat deployment and forces a JSON object response.
    Returns the raw JSON string content (caller is responsible for parsing).
    """
    client = get_client()
    response = client.chat.completions.create(
        model=settings.azure_openai_chat_deployment,
        temperature=temperature,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    )
    return response.choices[0].message.content


def embed_text(text: str) -> list[float]:
    client = get_client()
    response = client.embeddings.create(
        model=settings.azure_openai_embedding_deployment,
        input=text,
    )
    return response.data[0].embedding
