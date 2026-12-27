"""Configuration shared by the isolated API and explicit local verification."""

import os

from app.domain.artifacts import RECONSTRUCTION_SOURCE_KINDS

AUTH_URL = "http://127.0.0.1:55421"
BROWSER_ORIGINS = ["http://127.0.0.1:5173", "http://localhost:5173", AUTH_URL]
IMPORTED_MODEL_KIND = "imported_model"
LOCAL_CONVERSION_SOURCE_KINDS = RECONSTRUCTION_SOURCE_KINDS | {IMPORTED_MODEL_KIND}
DATABASE_NAME = "postgres"
DATABASE_HOST = "db"
DATABASE_LOOPBACK_PORT = 55422
API_LOGIN = "image_to_lego_api"
CONVERSION_LOGIN = "image_to_lego_conversion_worker"
DISPATCHER_LOGIN = "image_to_lego_dispatcher_login"
EXPECTED_PUBLIC_KEY = "ITL_AUTH_PUBLIC_KEY"
FORBIDDEN_ENV_PREFIXES = (
    "AZURE_",
    "FAL_",
    "SUPABASE_",
    "PG",
    "HTTP_PROXY",
    "ALL_PROXY",
    "HTTPS_PROXY",
    "DATABASE_URL",
    "OUTBOX_",
    "APP_ENV",
    "TEST_DATABASE_URL",
)


def reject_external_configuration() -> None:
    if any(name.upper().startswith(FORBIDDEN_ENV_PREFIXES) for name in os.environ):
        raise RuntimeError("The local API received external configuration or proxy settings.")
