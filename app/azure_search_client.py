"""
Wrapper around Azure AI Search for the knowledge-base RAG index.
Handles index creation (vector + keyword hybrid) and querying.
"""
from azure.core.credentials import AzureKeyCredential
from azure.search.documents import SearchClient
from azure.search.documents.indexes import SearchIndexClient
from azure.search.documents.indexes.models import (
    SearchIndex,
    SearchField,
    SearchFieldDataType,
    SimpleField,
    SearchableField,
    VectorSearch,
    HnswAlgorithmConfiguration,
    VectorSearchProfile,
)
from azure.search.documents.models import VectorizedQuery

from app.config import get_settings
from app.azure_openai_client import embed_text
from app.models import KBArticle, KBMatch

settings = get_settings()

# Must match the embedding deployment: 1536 for text-embedding-3-small, 3072 for text-embedding-3-large.
EMBEDDING_DIMENSIONS = 1536


def _credential() -> AzureKeyCredential:
    return AzureKeyCredential(settings.azure_search_api_key)


def get_index_client() -> SearchIndexClient:
    return SearchIndexClient(endpoint=settings.azure_search_endpoint, credential=_credential())


def get_search_client() -> SearchClient:
    return SearchClient(
        endpoint=settings.azure_search_endpoint,
        index_name=settings.azure_search_index_name,
        credential=_credential(),
    )


def ensure_index_exists() -> None:
    """Creates the KB vector index if it doesn't already exist. Safe to call repeatedly."""
    index_client = get_index_client()
    existing = [i.name for i in index_client.list_indexes()]
    if settings.azure_search_index_name in existing:
        return

    fields = [
        SimpleField(name="id", type=SearchFieldDataType.String, key=True),
        SearchableField(name="title", type=SearchFieldDataType.String),
        SearchableField(name="content", type=SearchFieldDataType.String),
        SimpleField(name="product_area", type=SearchFieldDataType.String, filterable=True),
        SimpleField(name="url", type=SearchFieldDataType.String),
        SearchField(
            name="content_vector",
            type=SearchFieldDataType.Collection(SearchFieldDataType.Single),
            searchable=True,
            vector_search_dimensions=EMBEDDING_DIMENSIONS,
            vector_search_profile_name="default-profile",
        ),
    ]

    vector_search = VectorSearch(
        algorithms=[HnswAlgorithmConfiguration(name="default-hnsw")],
        profiles=[
            VectorSearchProfile(name="default-profile", algorithm_configuration_name="default-hnsw")
        ],
    )

    index = SearchIndex(name=settings.azure_search_index_name, fields=fields, vector_search=vector_search)
    index_client.create_index(index)


def upsert_kb_article(article: KBArticle) -> None:
    """Embeds and upserts a single KB article into the index."""
    vector = embed_text(f"{article.title}\n{article.content}")
    doc = {
        "id": article.id,
        "title": article.title,
        "content": article.content,
        "product_area": article.product_area or "",
        "url": article.url or "",
        "content_vector": vector,
    }
    get_search_client().merge_or_upload_documents(documents=[doc])


def search_kb(query_text: str, top_k: int | None = None) -> list[KBMatch]:
    """Hybrid (vector + keyword) search over the KB index."""
    top_k = top_k or settings.max_kb_results
    query_vector = embed_text(query_text)

    vector_query = VectorizedQuery(
        vector=query_vector, k_nearest_neighbors=top_k, fields="content_vector"
    )

    results = get_search_client().search(
        search_text=query_text,
        vector_queries=[vector_query],
        select=["id", "title", "content", "url"],
        top=top_k,
    )

    matches = []
    for r in results:
        matches.append(
            KBMatch(
                id=r["id"],
                title=r["title"],
                content=r.get("content") or "",
                url=r.get("url"),
                score=r.get("@search.score", 0.0),
            )
        )
    return matches
