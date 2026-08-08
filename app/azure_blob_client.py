"""
Wrapper around Azure Blob Storage for ticket attachments (screenshots, log files).
"""
import uuid
from azure.storage.blob import BlobServiceClient, ContentSettings

from app.config import get_settings

settings = get_settings()

_client: BlobServiceClient | None = None


def get_blob_service_client() -> BlobServiceClient:
    global _client
    if _client is None:
        _client = BlobServiceClient.from_connection_string(settings.azure_storage_connection_string)
    return _client


def ensure_container_exists() -> None:
    client = get_blob_service_client()
    container = client.get_container_client(settings.azure_storage_container)
    if not container.exists():
        container.create_container()


def upload_attachment(file_bytes: bytes, filename: str, content_type: str) -> str:
    """Uploads a file and returns its blob URL."""
    ensure_container_exists()
    blob_name = f"{uuid.uuid4()}-{filename}"
    container = get_blob_service_client().get_container_client(settings.azure_storage_container)
    container.upload_blob(
        name=blob_name,
        data=file_bytes,
        content_settings=ContentSettings(content_type=content_type),
        overwrite=True,
    )
    return container.get_blob_client(blob_name).url
