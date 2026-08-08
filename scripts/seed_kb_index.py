"""
One-time (or repeatable) script to create the Azure AI Search index and
load the sample knowledge base articles into it.

Run from the project root:
    python -m scripts.seed_kb_index
"""
import json
from pathlib import Path

from app.azure_search_client import ensure_index_exists, upsert_kb_article
from app.models import KBArticle

SAMPLE_KB_PATH = Path(__file__).parent.parent / "sample_data" / "kb_articles.json"


def main() -> None:
    print("Ensuring Azure AI Search index exists...")
    ensure_index_exists()

    with open(SAMPLE_KB_PATH) as f:
        raw_articles = json.load(f)

    print(f"Embedding and upserting {len(raw_articles)} KB articles...")
    for raw in raw_articles:
        article = KBArticle(**raw)
        upsert_kb_article(article)
        print(f"  upserted {article.id}: {article.title}")

    print("Done. Index is ready to query.")


if __name__ == "__main__":
    main()
