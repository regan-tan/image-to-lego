"""The local-only Blob adapter uses Azurite shared-key SAS and fixed endpoints."""

import base64
from datetime import datetime
from urllib.parse import quote

from azure.core.pipeline.transport import AioHttpTransport
from azure.storage.blob import BlobSasPermissions, generate_blob_sas
from azure.storage.blob.aio import BlobServiceClient

from app.providers.blob_storage import SAS_CLOCK_SKEW, AzureBlobStorage

ACCOUNT = "itllocal"
CONTAINER = "artifacts"
BROWSER_BLOB_URL = f"http://127.0.0.1:55423/{ACCOUNT}"
INTERNAL_BLOB_URL = f"http://blob:10000/{ACCOUNT}"
# Pin authenticated REST requests to the emulator's advertised API version.
AZURITE_API_VERSION = "2026-10-06"
DOWNLOAD_CHUNK_BYTES = 256 * 1024


def azurite_client(account_url: str, key: str) -> BlobServiceClient:
    if account_url not in {INTERNAL_BLOB_URL, BROWSER_BLOB_URL}:
        raise ValueError("Only the dedicated local Azurite endpoints are allowed.")
    if len(base64.b64decode(key, validate=True)) != 64:
        raise ValueError("Invalid local Azurite account key.")
    return BlobServiceClient(
        account_url=account_url,
        credential={"account_name": ACCOUNT, "account_key": key},
        api_version=AZURITE_API_VERSION,
        transport=AioHttpTransport(use_env_settings=False),
        connection_timeout=3,
        read_timeout=5,
        retry_total=0,
        max_single_get_size=DOWNLOAD_CHUNK_BYTES,
        max_chunk_get_size=DOWNLOAD_CHUNK_BYTES,
    )


class AzuriteBlobStorage(AzureBlobStorage):
    def __init__(self, key: str, *, account_url: str = INTERNAL_BLOB_URL) -> None:
        # Reuse the production object operations without creating an Azure identity.
        self._account_url = BROWSER_BLOB_URL
        self._account_name = ACCOUNT
        self._container_name = CONTAINER
        self._credential = None
        self._service_client = azurite_client(account_url, key)
        self._account_key = key

    async def create_upload_url(self, *, blob_name: str, expires_at: datetime) -> str:
        return self._blob_url(blob_name, BlobSasPermissions(create=True), expires_at)

    async def create_read_url(
        self,
        *,
        blob_name: str,
        expires_at: datetime,
        download_file_name: str | None = None,
    ) -> str:
        return self._blob_url(
            blob_name, BlobSasPermissions(read=True), expires_at, download_file_name
        )

    def _blob_url(
        self,
        blob_name: str,
        permission: BlobSasPermissions,
        expires_at: datetime,
        download_file_name: str | None = None,
    ) -> str:
        disposition = None
        if download_file_name is not None:
            disposition = f"attachment; filename*=UTF-8''{quote(download_file_name, safe='')}"
        sas = generate_blob_sas(
            account_name=ACCOUNT,
            container_name=CONTAINER,
            blob_name=blob_name,
            account_key=self._account_key,
            permission=permission,
            start=min(datetime.now(expires_at.tzinfo), expires_at) - SAS_CLOCK_SKEW,
            expiry=expires_at,
            protocol="http",
            content_disposition=disposition,
        )
        return f"{BROWSER_BLOB_URL}/{CONTAINER}/{quote(blob_name, safe='/')}?{sas}"
