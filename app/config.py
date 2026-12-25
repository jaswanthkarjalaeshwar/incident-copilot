"""
Centralized configuration for Incident Copilot.
All values are pulled from environment variables (.env in local dev,
App Service Configuration / Key Vault references in Azure).
"""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # --- Azure OpenAI ---
    azure_openai_endpoint: str = ""
    azure_openai_api_key: str = ""
    azure_openai_api_version: str = "2024-10-21"
    azure_openai_chat_deployment: str = "gpt-4o"          # deployment name, not model name
    azure_openai_embedding_deployment: str = "text-embedding-3-small"

    # --- Azure AI Search ---
    azure_search_endpoint: str = ""
    azure_search_api_key: str = ""
    azure_search_index_name: str = "incident-kb-index"

    # --- Azure Blob Storage ---
    azure_storage_connection_string: str = ""
    azure_storage_container: str = "incident-attachments"

    # --- App behavior ---
    max_kb_results: int = 5
    environment: str = "local"


@lru_cache
def get_settings() -> Settings:
    return Settings()
