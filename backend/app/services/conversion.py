from dataclasses import dataclass
from uuid import UUID

from app.conversion.core import (
    HIGH_FIDELITY_MAX_PARTS,
    HIGH_FIDELITY_V8,
    MAX_TARGET_PARTS,
    SURFACE_GRID_V5_RELIABLE,
    SURFACE_GRID_V6_SHAPE_AWARE,
    SURFACE_GRID_V7_CONNECTIVITY_AWARE,
)
from app.core.errors import ApplicationError
from app.domain.jobs import ConversionJob
from app.repositories.conversion import ConversionInitiationRejection, ConversionRepository

MAX_IDEMPOTENCY_KEY_LENGTH = 200


@dataclass(frozen=True, slots=True)
class ConversionRequest:
    project_id: UUID
    source_artifact_id: UUID
    target_parts: int
    max_parts: int | None
    up_axis: str
    algorithm_version: str


class ConversionInitiationService:
    """Creates a conversion job and durable publication intent."""

    def __init__(
        self,
        *,
        repository: ConversionRepository,
    ) -> None:
        self._repository = repository

    async def initiate(
        self,
        *,
        owner_id: UUID,
        request: ConversionRequest,
        idempotency_key: str,
    ) -> tuple[ConversionJob, bool]:
        if request.target_parts <= 0:
            raise ApplicationError(
                code="invalid_target_parts",
                message="Target parts must be greater than zero.",
            )
        if request.target_parts > MAX_TARGET_PARTS:
            raise ApplicationError(
                code="invalid_target_parts",
                message="Target parts exceeds the configured safety limit.",
            )
        if request.max_parts is not None and (
            request.max_parts <= 0 or request.max_parts > MAX_TARGET_PARTS
        ):
            raise ApplicationError(
                code="invalid_max_parts",
                message="Maximum parts must be between 1 and the configured safety limit.",
            )
        if request.algorithm_version == HIGH_FIDELITY_V8 and (
            request.max_parts is None or not 1 <= request.max_parts <= HIGH_FIDELITY_MAX_PARTS
        ):
            raise ApplicationError(
                code="invalid_max_parts",
                message=(
                    f"High fidelity requires a maximum of 1 to {HIGH_FIDELITY_MAX_PARTS} parts."
                ),
            )
        if request.max_parts is not None and request.algorithm_version not in {
            HIGH_FIDELITY_V8,
            SURFACE_GRID_V5_RELIABLE,
            SURFACE_GRID_V6_SHAPE_AWARE,
            SURFACE_GRID_V7_CONNECTIVITY_AWARE,
        }:
            raise ApplicationError(
                code="invalid_max_parts",
                message=(
                    "Maximum parts is available only with surface-grid-v5-reliable or "
                    "surface-grid-v6-shape-aware, or surface-grid-v7-connectivity-aware."
                ),
            )
        if (
            request.algorithm_version == SURFACE_GRID_V7_CONNECTIVITY_AWARE
            and request.max_parts is None
        ):
            raise ApplicationError(
                code="invalid_max_parts",
                message="surface-grid-v7-connectivity-aware requires a maximum parts limit.",
            )
        normalized_key = idempotency_key.strip()
        if not normalized_key or len(normalized_key) > MAX_IDEMPOTENCY_KEY_LENGTH:
            raise ApplicationError(
                code="invalid_idempotency_key",
                message="Idempotency-Key must contain between 1 and 200 characters.",
            )
        created = await self._repository.create_or_get(
            owner_id=owner_id,
            project_id=request.project_id,
            source_artifact_id=request.source_artifact_id,
            target_parts=request.target_parts,
            max_parts=request.max_parts,
            up_axis=request.up_axis,
            algorithm_version=request.algorithm_version,
            idempotency_key=normalized_key,
        )
        if created.rejection is ConversionInitiationRejection.NOT_FOUND:
            raise ApplicationError(
                code="conversion_source_not_found",
                message="The project or reconstructed model does not exist.",
            )
        if created.rejection is ConversionInitiationRejection.RELEASE_DRAINING:
            raise ApplicationError(
                code="release_draining",
                message=(
                    "Job submissions are temporarily paused for maintenance. Please retry later."
                ),
            )
        if created.rejection is ConversionInitiationRejection.WRONG_ARTIFACT_KIND:
            raise ApplicationError(
                code="invalid_conversion_source",
                message="The selected artifact is not a reconstructed model.",
            )
        if created.rejection is ConversionInitiationRejection.SOURCE_NOT_READY:
            raise ApplicationError(
                code="conversion_source_not_ready",
                message="The reconstructed model is not ready for conversion.",
            )
        if created.rejection is ConversionInitiationRejection.IDEMPOTENCY_CONFLICT:
            raise ApplicationError(
                code="idempotency_conflict",
                message="Idempotency-Key was already used for another conversion request.",
            )
        if created.rejection is ConversionInitiationRejection.INSUFFICIENT_CREDITS:
            raise ApplicationError(
                code="insufficient_credits",
                message="You do not have enough credits for conversion.",
            )
        if created.rejection is ConversionInitiationRejection.CONCURRENT_LIMIT:
            raise ApplicationError(
                code="concurrent_limit",
                message="You already have the maximum number of active conversion jobs.",
            )
        if created.rejection is ConversionInitiationRejection.ROLLING_LIMIT:
            raise ApplicationError(
                code="rolling_limit",
                message="You have reached the conversion limit for the last 24 hours.",
            )
        if created.conversion is None:
            raise RuntimeError("Conversion repository returned no result.")
        if not created.created:
            return created.conversion, False
        return created.conversion, True
