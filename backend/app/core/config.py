from functools import lru_cache

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

RECONSTRUCTION_SOURCE_SAS_PICKUP_BUFFER_MINUTES = 5
SERVICE_BUS_MAX_LOCK_RENEWAL_SECONDS = 15 * 60
SERVICE_BUS_MAX_LOCK_RENEWAL_LIMIT_SECONDS = 60 * 60
WORKER_JOB_LEASE_SECONDS = 120
WORKER_JOB_LEASE_RENEWAL_SECONDS = 30
WORKER_JOB_LEASE_RECOVERY_BUFFER_SECONDS = 5
WORKER_RELEASE_DRAIN_POLL_SECONDS = 5
OUTBOX_DISPATCHER_CLAIM_LEASE_SECONDS = 60
OUTBOX_DISPATCHER_KNOWN_FAILURE_RETRY_SECONDS = 30
OUTBOX_DISPATCHER_MAX_MESSAGES = 20
OUTBOX_DISPATCHER_MAX_RUNTIME_SECONDS = 45


class Settings(BaseSettings):
    """Configuration loaded from environment variables and an optional local .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    database_url: str | None = None
    supabase_url: str | None = None
    supabase_jwt_audience: str = "authenticated"
    azure_storage_account_url: str | None = None
    azure_storage_container: str | None = None
    upload_max_image_size_bytes: int = Field(default=10 * 1024 * 1024, gt=0)
    upload_quota_limit: int = Field(default=30, gt=0)
    upload_quota_window_hours: int = Field(default=24, gt=0)
    upload_pending_lifetime_hours: int = Field(default=24, gt=0)
    upload_sas_lifetime_minutes: int = Field(default=10, gt=0)
    artifact_read_url_lifetime_minutes: int = Field(default=10, gt=0)
    azure_service_bus_namespace: str | None = None
    azure_service_bus_queue: str | None = None
    azure_service_bus_generation_queue: str | None = None
    outbox_auto_dispatch_enabled: bool = False
    outbox_dispatcher_database_url: str | None = None
    outbox_dispatcher_claim_lease_seconds: int = Field(
        default=OUTBOX_DISPATCHER_CLAIM_LEASE_SECONDS, ge=1, le=600
    )
    outbox_dispatcher_known_failure_retry_seconds: int = Field(
        default=OUTBOX_DISPATCHER_KNOWN_FAILURE_RETRY_SECONDS, ge=1, le=3600
    )
    outbox_dispatcher_max_messages: int = Field(
        default=OUTBOX_DISPATCHER_MAX_MESSAGES, ge=1, le=1000
    )
    outbox_dispatcher_max_runtime_seconds: int = Field(
        default=OUTBOX_DISPATCHER_MAX_RUNTIME_SECONDS, ge=1, le=3600
    )
    job_submissions_enabled: bool = True
    reconstruction_submissions_enabled: bool = True
    service_bus_max_lock_renewal_seconds: int = Field(
        default=SERVICE_BUS_MAX_LOCK_RENEWAL_SECONDS,
        ge=60,
        le=SERVICE_BUS_MAX_LOCK_RENEWAL_LIMIT_SECONDS,
    )
    worker_job_lease_seconds: int = Field(default=WORKER_JOB_LEASE_SECONDS, ge=60, le=600)
    worker_job_lease_renewal_seconds: int = Field(
        default=WORKER_JOB_LEASE_RENEWAL_SECONDS,
        ge=10,
        le=300,
    )
    worker_job_lease_recovery_buffer_seconds: int = Field(
        default=WORKER_JOB_LEASE_RECOVERY_BUFFER_SECONDS,
        ge=1,
        le=60,
    )
    worker_release_drain_poll_seconds: int = Field(
        default=WORKER_RELEASE_DRAIN_POLL_SECONDS,
        ge=1,
        le=60,
    )
    fal_key: str | None = None
    reconstruction_poll_interval_seconds: int = Field(default=10, gt=0)
    reconstruction_max_runtime_minutes: int = Field(default=20, gt=0)
    reconstruction_max_model_size_bytes: int = Field(default=100 * 1024 * 1024, gt=0)
    reconstruction_source_sas_lifetime_minutes: int = Field(default=25, gt=0)
    reconstruction_http_timeout_seconds: int = Field(default=30, gt=0)
    # The sweep skips a deleted project's folder until all its blobs are at least this old, so it
    # never races a browser upload that was granted a SAS just before the project was deleted.
    blob_sweep_min_age_minutes: int = Field(default=60, gt=0)
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])

    @model_validator(mode="after")
    def validate_reconstruction_source_sas_lifetime(self) -> "Settings":
        minimum_lifetime = (
            self.reconstruction_max_runtime_minutes
            + RECONSTRUCTION_SOURCE_SAS_PICKUP_BUFFER_MINUTES
        )
        if self.reconstruction_source_sas_lifetime_minutes < minimum_lifetime:
            raise ValueError(
                "RECONSTRUCTION_SOURCE_SAS_LIFETIME_MINUTES must cover the maximum "
                "reconstruction runtime plus five minutes."
            )
        if self.worker_job_lease_renewal_seconds >= self.worker_job_lease_seconds:
            raise ValueError(
                "WORKER_JOB_LEASE_RENEWAL_SECONDS must be less than the lease duration."
            )
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
