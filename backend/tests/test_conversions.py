import hashlib
import json
import logging
from dataclasses import replace
from datetime import UTC, datetime
from uuid import UUID, uuid4

import httpx
import pytest
import trimesh

from app.api.v1.conversions import get_conversion_repository
from app.api.v1.reconstructions import get_job_repository
from app.conversion import (
    Axis,
    BrickPlacement,
    ConversionError,
    ConversionSettings,
    GridPosition,
    convert_glb,
)
from app.conversion.colors import COLORS_BY_ID
from app.conversion.core import (
    BRICK_CATALOGUE,
    HIGH_FIDELITY_MAX_PARTS,
    HIGH_FIDELITY_V8,
    SURFACE_GRID_V6_SHAPE_AWARE,
    SURFACE_GRID_V7_CONNECTIVITY_AWARE,
    GridSize,
)
from app.conversion.experimental_assembly import Assembly, WorkLimit
from app.conversion.geometry_first_v8 import prepare_source
from app.conversion.high_fidelity import MAX_GRID_CELLS, MAX_WIDTH_STUDS, _foundation_fits
from app.conversion.part_catalogue import PART_BY_ID
from app.core.auth import AuthenticatedUser, get_current_user
from app.core.config import Settings
from app.domain.artifacts import Artifact, ArtifactStatus
from app.domain.jobs import ConversionJob, Job, JobStatus, JobType, WorkerConversionJob
from app.main import create_app
from app.outbox import auto_dispatch
from app.providers.blob_storage import BlobStorageError, StoredBlobProperties
from app.repositories.conversion import ConversionInitiation, ConversionInitiationRejection
from app.workers.conversion_worker import ConversionJobProcessor, serialize_lego_model

OWNER_ID = UUID("0c3d60a8-5117-44e5-821b-abc1c0c8f3d0")
OTHER_OWNER_ID = UUID("6e43e80d-9276-4d37-af4f-12f7f85d4f50")
PROJECT_ID = UUID("eb4d4208-4c79-4bb4-a636-329a37ee5c24")
SOURCE_ID = UUID("6817a1e8-e37b-4565-a004-038e01fe8d3f")


def box_glb() -> bytes:
    exported = trimesh.creation.box(extents=(4.0, 3.0, 2.0)).export(file_type="glb")
    assert isinstance(exported, bytes)
    return exported


def conversion_job(
    *,
    status: JobStatus = JobStatus.QUEUED,
    source_artifact_id: UUID = SOURCE_ID,
    target_parts: int = 24,
    up_axis: str = "y",
    output_artifact_id: UUID | None = None,
    algorithm_version: str = "surface-grid-v4",
    max_parts: int | None = None,
) -> ConversionJob:
    now = datetime.now(UTC)
    return ConversionJob(
        job=Job(
            id=uuid4(),
            project_id=PROJECT_ID,
            type=JobType.CONVERSION,
            status=status,
            idempotency_key="request-key",
            provider_job_id=None,
            error_code=None,
            error_message=None,
            created_at=now,
            updated_at=now,
        ),
        source_artifact_id=source_artifact_id,
        target_parts=target_parts,
        up_axis=up_axis,
        output_artifact_id=output_artifact_id,
        algorithm_version=algorithm_version,
        max_parts=max_parts,
    )


class FakeConversionRepository:
    def __init__(self) -> None:
        self.initiation = ConversionInitiation(conversion=conversion_job(), created=True)
        self.worker_job: WorkerConversionJob | None = None
        self.claimed = True
        self.claims = 0
        self.failures: list[tuple[str, str]] = []
        self.created_outputs: list[dict[str, object]] = []
        self.create_requests: list[dict[str, object]] = []
        self.succeeded = 0

    async def create_or_get(self, **kwargs: object) -> ConversionInitiation:
        self.create_requests.append(kwargs)
        return self.initiation

    async def get_for_owner(self, *, job_id: UUID, owner_id: UUID) -> ConversionJob | None:
        conversion = self.initiation.conversion
        if owner_id != OWNER_ID or conversion is None or conversion.job.id != job_id:
            return None
        return conversion

    async def get_for_worker(self, **_: object) -> WorkerConversionJob | None:
        return self.worker_job

    async def claim(self, **_: object) -> bool:
        self.claims += 1
        return self.claimed

    async def mark_failed(
        self,
        *,
        error_code: str,
        error_message: str,
        **_: object,
    ) -> None:
        self.failures.append((error_code, error_message))

    async def create_output_artifact(self, **kwargs: object) -> UUID:
        self.created_outputs.append(kwargs)
        return uuid4()

    async def finalize_success(self, **kwargs: object) -> bool:
        self.created_outputs.append(kwargs)
        self.succeeded += 1
        return True

    async def mark_succeeded(self, **_: object) -> None:
        self.succeeded += 1


class FakeBlobStorage:
    def __init__(self, content: bytes) -> None:
        self.content = content
        self.downloads = 0
        self.uploads: list[tuple[str, bytes, str, str]] = []
        self.reuse_existing = False
        self.collision = False
        self.download_error: BlobStorageError | None = None

    async def download_bounded(self, **_: object) -> bytes:
        self.downloads += 1
        if self.download_error is not None:
            raise self.download_error
        return self.content

    async def create_upload_url(self, **_: object) -> str:
        return "https://storage.example.test/upload"

    async def create_read_url(self, **_: object) -> str:
        return "https://storage.example.test/read"

    async def upload_generated_artifact(
        self,
        *,
        blob_name: str,
        content: bytes,
        mime_type: str,
        sha256: str,
    ) -> bool:
        self.uploads.append((blob_name, content, mime_type, sha256))
        return not self.reuse_existing

    async def get_properties(self, **_: object) -> StoredBlobProperties | None:
        if not self.uploads:
            return None
        blob_name, content, mime_type, sha256 = self.uploads[-1]
        assert blob_name
        if self.collision:
            return StoredBlobProperties(
                size_bytes=len(content), content_type="text/plain", sha256=sha256
            )
        return StoredBlobProperties(size_bytes=len(content), content_type=mime_type, sha256=sha256)


def worker_job(
    content: bytes,
    *,
    status: JobStatus = JobStatus.QUEUED,
    output_artifact_id: UUID | None = None,
    algorithm_version: str = "surface-grid-v4",
    max_parts: int | None = None,
) -> WorkerConversionJob:
    source = Artifact(
        id=SOURCE_ID,
        project_id=PROJECT_ID,
        kind="reconstructed_model",
        blob_name="projects/source/model.glb",
        mime_type="model/gltf-binary",
        size_bytes=len(content),
        sha256=hashlib.sha256(content).hexdigest(),
        status=ArtifactStatus.READY,
        expires_at=None,
        created_at=datetime.now(UTC),
    )
    return WorkerConversionJob(
        conversion=conversion_job(
            status=status,
            output_artifact_id=output_artifact_id,
            algorithm_version=algorithm_version,
            max_parts=max_parts,
        ),
        owner_id=OWNER_ID,
        source_artifact=source,
    )


@pytest.fixture
def api_context() -> tuple[httpx.AsyncClient, FakeConversionRepository]:
    repository = FakeConversionRepository()
    app = create_app(Settings())

    async def current_user() -> AuthenticatedUser:
        return AuthenticatedUser(str(OWNER_ID), None, None, None)

    app.dependency_overrides[get_current_user] = current_user
    app.dependency_overrides[get_conversion_repository] = lambda: repository
    app.dependency_overrides[get_job_repository] = lambda: repository
    return (
        httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test"),
        repository,
    )


def request_body(**overrides: str | int) -> dict[str, str | int]:
    body: dict[str, str | int] = {
        "projectId": str(PROJECT_ID),
        "sourceArtifactId": str(SOURCE_ID),
        "targetParts": 24,
        "upAxis": "y",
    }
    body.update(overrides)
    return body


@pytest.mark.asyncio
async def test_conversion_create_and_exact_replay_are_durable_requests(
    api_context: tuple[httpx.AsyncClient, FakeConversionRepository],
) -> None:
    client, repository = api_context
    created = await client.post(
        "/api/v1/conversions", headers={"Idempotency-Key": "key"}, json=request_body()
    )
    repository.initiation = ConversionInitiation(
        conversion=repository.initiation.conversion,
        created=False,
    )
    replayed = await client.post(
        "/api/v1/conversions", headers={"Idempotency-Key": "key"}, json=request_body()
    )
    await client.aclose()
    assert created.status_code == 201
    assert replayed.status_code == 200


@pytest.mark.asyncio
async def test_new_conversion_schedules_dispatch_but_replay_does_not(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repository = FakeConversionRepository()
    app = create_app(
        Settings(
            outbox_auto_dispatch_enabled=True,
            outbox_dispatcher_database_url="postgresql+asyncpg://dispatcher.example.test/app",
        )
    )
    dispatched_settings: list[Settings] = []

    async def record_dispatch(settings: Settings) -> None:
        dispatched_settings.append(settings)

    async def current_user() -> AuthenticatedUser:
        return AuthenticatedUser(str(OWNER_ID), None, None, None)

    monkeypatch.setattr(auto_dispatch, "_run_auto_dispatch", record_dispatch)
    app.dependency_overrides[get_current_user] = current_user
    app.dependency_overrides[get_conversion_repository] = lambda: repository
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        created = await client.post(
            "/api/v1/conversions", headers={"Idempotency-Key": "key"}, json=request_body()
        )
        repository.initiation = ConversionInitiation(
            conversion=repository.initiation.conversion,
            created=False,
        )
        replayed = await client.post(
            "/api/v1/conversions", headers={"Idempotency-Key": "key"}, json=request_body()
        )

    assert created.status_code == 201
    assert replayed.status_code == 200
    assert len(dispatched_settings) == 1


@pytest.mark.asyncio
async def test_conversion_submission_pause_rejects_before_creating_a_job() -> None:
    repository = FakeConversionRepository()
    original_initiation = repository.initiation
    app = create_app(Settings(job_submissions_enabled=False))

    async def current_user() -> AuthenticatedUser:
        return AuthenticatedUser(str(OWNER_ID), None, None, None)

    app.dependency_overrides[get_current_user] = current_user
    app.dependency_overrides[get_conversion_repository] = lambda: repository
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.post(
            "/api/v1/conversions", headers={"Idempotency-Key": "key"}, json=request_body()
        )

    assert response.status_code == 503
    assert response.json() == {"detail": "Job submissions are temporarily paused."}
    assert repository.initiation is original_initiation


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("algorithm_version", "expected_version"),
    [
        (None, "surface-grid-v4"),
        ("surface-grid-v3", "surface-grid-v3"),
        ("surface-grid-v4", "surface-grid-v4"),
        ("surface-grid-v6-shape-aware", "surface-grid-v6-shape-aware"),
        ("surface-grid-v7-connectivity-aware", "surface-grid-v7-connectivity-aware"),
        (HIGH_FIDELITY_V8, HIGH_FIDELITY_V8),
    ],
)
async def test_conversion_request_persists_requested_algorithm_version(
    api_context: tuple[httpx.AsyncClient, FakeConversionRepository],
    algorithm_version: str | None,
    expected_version: str,
) -> None:
    client, repository = api_context
    body = request_body()
    if algorithm_version is not None:
        body["algorithmVersion"] = algorithm_version
    if algorithm_version in (SURFACE_GRID_V7_CONNECTIVITY_AWARE, HIGH_FIDELITY_V8):
        body["maxParts"] = 24

    response = await client.post(
        "/api/v1/conversions", headers={"Idempotency-Key": "key"}, json=body
    )
    await client.aclose()

    assert response.status_code == 201
    assert repository.create_requests[0]["algorithm_version"] == expected_version
    if algorithm_version == HIGH_FIDELITY_V8:
        assert repository.create_requests[0]["max_parts"] == 24


@pytest.mark.asyncio
async def test_high_fidelity_requires_an_in_range_hard_cap(
    api_context: tuple[httpx.AsyncClient, FakeConversionRepository],
) -> None:
    client, repository = api_context
    body = {**request_body(), "algorithmVersion": HIGH_FIDELITY_V8}
    for request in (body, {**body, "maxParts": HIGH_FIDELITY_MAX_PARTS + 1}):
        response = await client.post(
            "/api/v1/conversions", headers={"Idempotency-Key": "key"}, json=request
        )
        assert response.status_code == 422
    assert not repository.create_requests
    await client.aclose()


@pytest.mark.asyncio
async def test_reliable_conversion_request_persists_the_opt_in_hard_cap(
    api_context: tuple[httpx.AsyncClient, FakeConversionRepository],
) -> None:
    client, repository = api_context
    body = request_body()
    body["algorithmVersion"] = "surface-grid-v5-reliable"
    body["maxParts"] = 24

    response = await client.post(
        "/api/v1/conversions", headers={"Idempotency-Key": "key"}, json=body
    )
    await client.aclose()

    assert response.status_code == 201
    assert repository.create_requests[0]["max_parts"] == 24


@pytest.mark.asyncio
async def test_shape_aware_conversion_request_accepts_the_opt_in_hard_cap(
    api_context: tuple[httpx.AsyncClient, FakeConversionRepository],
) -> None:
    client, repository = api_context
    body = request_body()
    body["algorithmVersion"] = "surface-grid-v6-shape-aware"
    body["maxParts"] = 24

    response = await client.post(
        "/api/v1/conversions", headers={"Idempotency-Key": "key"}, json=body
    )
    await client.aclose()

    assert response.status_code == 201
    assert repository.create_requests[0]["max_parts"] == 24


@pytest.mark.asyncio
async def test_connectivity_aware_conversion_requires_and_persists_the_opt_in_hard_cap(
    api_context: tuple[httpx.AsyncClient, FakeConversionRepository],
) -> None:
    client, repository = api_context
    body = request_body()
    body["algorithmVersion"] = "surface-grid-v7-connectivity-aware"

    missing_cap = await client.post(
        "/api/v1/conversions", headers={"Idempotency-Key": "key"}, json=body
    )
    assert missing_cap.status_code == 422
    assert (
        missing_cap.json()["detail"]
        == "surface-grid-v7-connectivity-aware requires a maximum parts limit."
    )

    body["maxParts"] = 24
    accepted = await client.post(
        "/api/v1/conversions", headers={"Idempotency-Key": "key-2"}, json=body
    )
    await client.aclose()

    assert accepted.status_code == 201
    assert repository.create_requests[0]["max_parts"] == 24


@pytest.mark.asyncio
async def test_legacy_conversion_rejects_a_hard_cap(
    api_context: tuple[httpx.AsyncClient, FakeConversionRepository],
) -> None:
    client, _ = api_context
    body = request_body()
    body["maxParts"] = 24

    response = await client.post(
        "/api/v1/conversions", headers={"Idempotency-Key": "key"}, json=body
    )
    await client.aclose()

    assert response.status_code == 422
    assert (
        response.json()["detail"]
        == "Maximum parts is available only with surface-grid-v5-reliable or "
        "surface-grid-v6-shape-aware, or surface-grid-v7-connectivity-aware."
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("rejection", "expected_status"),
    [
        (ConversionInitiationRejection.NOT_FOUND, 404),
        (ConversionInitiationRejection.WRONG_ARTIFACT_KIND, 422),
        (ConversionInitiationRejection.SOURCE_NOT_READY, 409),
        (ConversionInitiationRejection.IDEMPOTENCY_CONFLICT, 409),
        (ConversionInitiationRejection.INSUFFICIENT_CREDITS, 402),
        (ConversionInitiationRejection.CONCURRENT_LIMIT, 429),
        (ConversionInitiationRejection.ROLLING_LIMIT, 429),
    ],
)
async def test_conversion_rejects_other_owner_invalid_or_not_ready_source(
    api_context: tuple[httpx.AsyncClient, FakeConversionRepository],
    rejection: ConversionInitiationRejection,
    expected_status: int,
) -> None:
    client, repository = api_context
    repository.initiation = ConversionInitiation(rejection=rejection)
    response = await client.post(
        "/api/v1/conversions", headers={"Idempotency-Key": "key"}, json=request_body()
    )
    await client.aclose()
    assert response.status_code == expected_status


@pytest.mark.asyncio
async def test_get_job_returns_a_conversion_status_for_its_owner(
    api_context: tuple[httpx.AsyncClient, FakeConversionRepository],
) -> None:
    client, repository = api_context
    conversion = repository.initiation.conversion
    assert conversion is not None
    response = await client.get(f"/api/v1/jobs/{conversion.job.id}")
    await client.aclose()
    assert response.status_code == 200
    assert response.json()["type"] == "conversion"


@pytest.mark.asyncio
async def test_worker_stores_one_canonical_lego_model() -> None:
    content = box_glb()
    repository = FakeConversionRepository()
    repository.worker_job = worker_job(content)
    blob = FakeBlobStorage(content)
    await ConversionJobProcessor(repository=repository, blob_storage=blob).process(
        job_id=repository.worker_job.conversion.job.id,
        owner_id=OWNER_ID,
        attempt_id=uuid4(),
    )
    assert repository.claims == 0
    assert repository.succeeded == 1
    assert len(repository.created_outputs) == 1
    expected_blob_suffix = f"/conversions/{repository.worker_job.conversion.job.id}/lego-model.json"
    assert blob.uploads[0][0].endswith(expected_blob_suffix)
    output = json.loads(blob.uploads[0][1])
    assert output["partCount"] == len(output["placements"])
    assert output["placements"][0]["brickType"]
    assert output["placements"][0]["partId"]
    assert output["placements"][0]["partName"]
    assert output["placements"][0]["colorId"]
    assert output["placements"][0]["colorName"]
    assert output["placements"][0]["colorHex"].startswith("#")
    first_placement = output["placements"][0]
    assert (
        first_placement["externalIds"]["bricklink"]["partId"]
        == PART_BY_ID[first_placement["partId"]].bricklink_id
    )
    assert (
        first_placement["externalIds"]["bricklink"]["colorId"]
        == COLORS_BY_ID[first_placement["colorId"]].bricklink_color_id
    )
    assert "heightPlates" in output["dimensions"]
    assert "heightBricks" not in output["dimensions"]
    assert output["metadata"]["buildability"]["version"] == "stud-connectivity-v1"
    assert (
        output["metadata"]["verticalInsertionAccessibility"]["version"] == "vertical-insertion-v1"
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("algorithm_version", ["surface-grid-v3", "surface-grid-v4"])
async def test_worker_uses_persisted_algorithm_version(algorithm_version: str) -> None:
    content = box_glb()
    repository = FakeConversionRepository()
    repository.worker_job = worker_job(content, algorithm_version=algorithm_version)
    blob = FakeBlobStorage(content)

    await ConversionJobProcessor(repository=repository, blob_storage=blob).process(
        job_id=repository.worker_job.conversion.job.id,
        owner_id=OWNER_ID,
        attempt_id=uuid4(),
    )

    output = json.loads(blob.uploads[0][1])
    assert output["metadata"]["algorithmVersion"] == algorithm_version


@pytest.mark.parametrize(
    ("extents", "expected_grid"),
    [
        pytest.param((1.0, 1.0, 1.55), GridSize(29, 45, 73), id="cell-limit"),
        pytest.param((1.0, 0.01, 4.5), GridSize(28, 126, 1), id="padded-foundation-limit"),
    ],
)
def test_high_fidelity_selects_largest_grid_that_fits_the_source(
    extents: tuple[float, float, float], expected_grid: GridSize
) -> None:
    content = trimesh.creation.box(extents=extents).export(file_type="glb")
    assert isinstance(content, bytes)
    source = prepare_source(
        content,
        width_studs=MAX_WIDTH_STUDS,
        max_grid_cells=MAX_GRID_CELLS,
        fit_grid=_foundation_fits,
    )
    assert source.grid == expected_grid
    assert source.vertices_mm[:, 0].max() == pytest.approx(expected_grid.width_studs * 8)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("cap", "width", "reason"),
    [
        (1, None, None),
        (300, 11, "piece-budget"),
        (HIGH_FIDELITY_MAX_PARTS, 34, "width-ceiling"),
    ],
)
async def test_high_fidelity_worker_publishes_only_an_audited_complete_model(
    cap: int, width: int | None, reason: str | None
) -> None:
    content = box_glb()
    repository = FakeConversionRepository()
    job = worker_job(content, algorithm_version=HIGH_FIDELITY_V8, max_parts=cap)
    repository.worker_job = job
    blob = FakeBlobStorage(content)
    await ConversionJobProcessor(repository=repository, blob_storage=blob).process(
        job_id=job.conversion.job.id,
        owner_id=OWNER_ID,
        attempt_id=uuid4(),
    )
    if width is None:
        assert [failure[0] for failure in repository.failures] == ["conversion_failed"]
        assert not blob.uploads
        return
    assert repository.succeeded == 1
    payload = json.loads(blob.uploads[0][1])
    meta = payload["metadata"]
    assert meta["algorithmVersion"] == HIGH_FIDELITY_V8
    assert meta["placementRepresentation"] == "canonical-upright-v1"
    assert meta["maxParts"] == cap
    assert meta["gridSize"]["widthStuds"] == meta["highFidelity"]["selectedWidthStuds"] == width
    assert meta["highFidelity"]["resolutionReason"] == reason
    assert meta["highFidelity"]["cavityExceptions"] == 0
    assert meta["highFidelity"]["foundationParts"] > 0
    assert meta["buildability"]["unsupportedPlacements"] == 0
    assert all(p["partColorVerified"] and p["geometryAsset"] for p in payload["placements"])
    assert payload["partCount"] <= cap
    assert sorted(
        index for step in payload["instructionSteps"] for index in step["placementIndices"]
    ) == list(range(payload["partCount"]))


@pytest.mark.asyncio
async def test_high_fidelity_grid_limit_reports_safe_failure_without_publishing() -> None:
    content = trimesh.creation.box(extents=(1.0, 400.0, 400.0)).export(file_type="glb")
    assert isinstance(content, bytes)
    repository = FakeConversionRepository()
    job = worker_job(content, algorithm_version=HIGH_FIDELITY_V8, max_parts=HIGH_FIDELITY_MAX_PARTS)
    repository.worker_job = job
    blob = FakeBlobStorage(content)

    await ConversionJobProcessor(repository=repository, blob_storage=blob).process(
        job_id=job.conversion.job.id,
        owner_id=OWNER_ID,
        attempt_id=uuid4(),
    )

    assert repository.failures == [
        (
            "conversion_failed",
            "This model exceeds a High Fidelity V8 processing limit. "
            "Choose Classic V4 to try converting it.",
        )
    ]
    assert not blob.uploads
    assert not repository.created_outputs
    assert repository.succeeded == 0


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("cap", "failure_reason"),
    [
        (3, "packing exceeded its limits"),
        (12, "failed foundation or mechanical audit"),
    ],
    ids=["subject-cap-exhaustion", "audit-exhaustion"],
)
async def test_high_fidelity_worker_rejects_incomplete_or_unaudited_results(
    cap: int, failure_reason: str, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    def exhaust_audit(*_: object) -> None:
        raise WorkLimit("Independent audit ran out of work.")

    monkeypatch.setattr(Assembly, "audit", exhaust_audit)
    content = box_glb()
    repository = FakeConversionRepository()
    job = worker_job(content, algorithm_version=HIGH_FIDELITY_V8, max_parts=cap)
    repository.worker_job = job
    blob = FakeBlobStorage(content)
    await ConversionJobProcessor(repository=repository, blob_storage=blob).process(
        job_id=job.conversion.job.id, owner_id=OWNER_ID, attempt_id=uuid4()
    )

    assert repository.failures == [
        ("conversion_failed", "The reconstructed model could not be converted to LEGO.")
    ]
    assert failure_reason in caplog.text
    assert not blob.uploads
    assert not repository.created_outputs
    assert repository.succeeded == 0


@pytest.mark.asyncio
async def test_worker_uses_the_persisted_v6_hard_cap_and_serializes_it() -> None:
    content = box_glb()
    repository = FakeConversionRepository()
    repository.worker_job = worker_job(
        content,
        algorithm_version=SURFACE_GRID_V6_SHAPE_AWARE,
        max_parts=8,
    )
    blob = FakeBlobStorage(content)

    await ConversionJobProcessor(repository=repository, blob_storage=blob).process(
        job_id=repository.worker_job.conversion.job.id,
        owner_id=OWNER_ID,
        attempt_id=uuid4(),
    )

    output = json.loads(blob.uploads[0][1])
    assert output["metadata"]["algorithmVersion"] == SURFACE_GRID_V6_SHAPE_AWARE
    assert output["metadata"]["maxParts"] == 8
    assert output["partCount"] <= 8


def test_v7_serialization_includes_final_optimizer_diagnostics() -> None:
    v6 = convert_glb(
        box_glb(),
        ConversionSettings(
            target_parts=8,
            max_parts=8,
            algorithm_version=SURFACE_GRID_V6_SHAPE_AWARE,
        ),
    )
    assert v6.metadata.diagnostics is not None
    v7 = replace(
        v6,
        metadata=replace(
            v6.metadata,
            algorithm_version=SURFACE_GRID_V7_CONNECTIVITY_AWARE,
            diagnostics=replace(
                v6.metadata.diagnostics,
                connectivity_optimization_attempted=True,
                connectivity_candidate_count=10,
                connectivity_verified_pair_count=12,
                connectivity_modeled_edge_count=12,
                connectivity_solver_status="FEASIBLE",
                connectivity_accepted=True,
            ),
        ),
    )

    serialized = json.loads(serialize_lego_model(v7))

    assert serialized["metadata"]["connectivityAware"] == {
        "attempted": True,
        "eligibilityReason": None,
        "candidateCount": 10,
        "verifiedConnectionPairCount": 12,
        "modeledObjectiveEdgeCount": 12,
        "solverStatus": "FEASIBLE",
        "solverRuntimeSeconds": None,
        "accepted": True,
        "fallbackReason": None,
    }


def test_legacy_grid_conversion_is_explicitly_not_purchase_ready() -> None:
    model = convert_glb(
        box_glb(),
        ConversionSettings(target_parts=24, up_axis=Axis.Y, algorithm_version="surface-grid-v3"),
    )

    output = json.loads(serialize_lego_model(model))

    assert "partColorVerificationVersion" not in output["metadata"]
    assert all(placement["partColorVerified"] is False for placement in output["placements"])


def test_lego_model_json_is_stable() -> None:
    source = box_glb()
    settings = ConversionSettings(target_parts=24, up_axis=Axis.Y)
    model = convert_glb(source, settings)
    repeated_model = convert_glb(source, settings)
    first = serialize_lego_model(model)
    second = serialize_lego_model(repeated_model)
    assert first == second
    assert model.metadata.fidelity == repeated_model.metadata.fidelity
    assert json.loads(first)["metadata"]["algorithmVersion"] == model.metadata.algorithm_version
    assert json.loads(first)["metadata"]["partColorVerificationVersion"] == "catalogue-v1"
    assert json.loads(first)["metadata"]["fidelity"]["meanIoU"] == model.metadata.fidelity.mean_iou
    assert json.loads(first)["metadata"]["buildability"]["evaluatedPlacements"] >= 0
    assert all(
        placement["partColorVerified"] is True for placement in json.loads(first)["placements"]
    )
    assert (
        json.loads(first)["metadata"]["verticalInsertionAccessibility"]["evaluatedPlacements"] >= 0
    )


def test_slope_placement_serializes_with_its_explicit_shape() -> None:
    model = convert_glb(box_glb(), ConversionSettings(target_parts=24, up_axis=Axis.Y))
    slope = next(part for part in BRICK_CATALOGUE if part.part_id == "4286")
    slope_model = replace(
        model,
        placements=(BrickPlacement(slope, GridPosition(0, 0, 0), 0),),
        part_count=1,
    )

    output = json.loads(serialize_lego_model(slope_model))

    assert output["placements"] == [
        {
            "brickType": "slope_1x3",
            "partId": "4286",
            "partName": "Slope 33 3 x 1",
            "shape": "slope_33_3x1",
            "geometryAsset": "4286",
            "dimensions": {"lengthStuds": 3, "widthStuds": 1, "heightPlates": 3},
            "position": {"x": 0, "y": 0, "z": 0},
            "orientationDegrees": 0,
            "color": "light_bluish_gray",
            "colorId": None,
            "colorName": None,
            "colorHex": None,
            "externalIds": {"bricklink": {"partId": "4286", "colorId": None}},
            "partColorVerified": False,
        }
    ]


def test_serialized_model_keeps_its_existing_schema_while_ordering_supports_first() -> None:
    model = convert_glb(box_glb(), ConversionSettings(target_parts=24, up_axis=Axis.Y))
    output = json.loads(serialize_lego_model(model))

    assert set(output) == {
        "partCount",
        "dimensions",
        "metadata",
        "placements",
        "instructionSteps",
        "instructionGuide",
    }
    assert set(output["placements"][0]) == {
        "brickType",
        "partId",
        "partName",
        "shape",
        "geometryAsset",
        "dimensions",
        "position",
        "orientationDegrees",
        "color",
        "colorId",
        "colorName",
        "colorHex",
        "externalIds",
        "partColorVerified",
    }
    positions = [placement["position"]["z"] for placement in output["placements"]]
    assert positions == sorted(positions)
    assert [step["stepNumber"] for step in output["instructionSteps"]] == list(
        range(1, len(output["instructionSteps"]) + 1)
    )
    assert output["instructionGuide"]["version"] == "build-guide-v2"


def test_v2_instruction_guide_covers_every_placement_and_has_exact_step_quantities() -> None:
    model = convert_glb(box_glb(), ConversionSettings(target_parts=24, up_axis=Axis.Y))

    output = json.loads(serialize_lego_model(model))

    guide_steps = output["instructionGuide"]["steps"]
    covered = [index for step in guide_steps for index in step["placementIndices"]]
    assert sorted(covered) == list(range(len(output["placements"])))
    assert len(covered) == len(set(covered))
    for step in guide_steps:
        assert sum(part["quantity"] for part in step["parts"]) == len(step["placementIndices"])
        assert [placement["placementIndex"] for placement in step["placements"]] == step[
            "placementIndices"
        ]
        for placement in step["placements"]:
            canonical = output["placements"][placement["placementIndex"]]
            assert placement["position"] == canonical["position"]
            assert placement["orientationDegrees"] == canonical["orientationDegrees"]
            assert placement["partId"] == canonical["partId"]
            assert placement["colorId"] == canonical["colorId"]


@pytest.mark.asyncio
async def test_worker_fails_when_source_sha256_does_not_match() -> None:
    content = box_glb()
    repository = FakeConversionRepository()
    repository.worker_job = worker_job(content)
    repository.worker_job = WorkerConversionJob(
        conversion=repository.worker_job.conversion,
        owner_id=OWNER_ID,
        source_artifact=replace(repository.worker_job.source_artifact, sha256="0" * 64),
    )
    blob = FakeBlobStorage(content)
    await ConversionJobProcessor(repository=repository, blob_storage=blob).process(
        job_id=repository.worker_job.conversion.job.id,
        owner_id=OWNER_ID,
        attempt_id=uuid4(),
    )
    assert repository.failures[0][0] == "conversion_source_integrity_failed"
    assert not blob.uploads


@pytest.mark.asyncio
async def test_running_job_without_output_resumes_without_claiming_again() -> None:
    content = box_glb()
    repository = FakeConversionRepository()
    repository.worker_job = worker_job(content, status=JobStatus.RUNNING)
    repository.claimed = False
    blob = FakeBlobStorage(content)
    await ConversionJobProcessor(repository=repository, blob_storage=blob).process(
        job_id=repository.worker_job.conversion.job.id,
        owner_id=OWNER_ID,
        attempt_id=uuid4(),
    )
    assert repository.claims == 0
    assert repository.succeeded == 1
    assert len(repository.created_outputs) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("algorithm_version", "cap"), [("surface-grid-v4", None), (HIGH_FIDELITY_V8, 12)]
)
async def test_running_job_with_existing_output_is_marked_succeeded_without_reconverting(
    algorithm_version: str, cap: int | None
) -> None:
    content = box_glb()
    repository = FakeConversionRepository()
    repository.worker_job = worker_job(
        content,
        status=JobStatus.RUNNING,
        output_artifact_id=uuid4(),
        algorithm_version=algorithm_version,
        max_parts=cap,
    )
    blob = FakeBlobStorage(content)
    await ConversionJobProcessor(repository=repository, blob_storage=blob).process(
        job_id=repository.worker_job.conversion.job.id,
        owner_id=OWNER_ID,
        attempt_id=uuid4(),
    )
    assert repository.claims == 0
    assert repository.succeeded == 1
    assert blob.downloads == 0
    assert not blob.uploads
    assert not repository.created_outputs


@pytest.mark.asyncio
@pytest.mark.parametrize("status", [JobStatus.SUCCEEDED, JobStatus.FAILED, JobStatus.CANCELED])
async def test_terminal_duplicate_delivery_is_a_no_op(status: JobStatus) -> None:
    content = box_glb()
    repository = FakeConversionRepository()
    repository.worker_job = worker_job(content, status=status)
    blob = FakeBlobStorage(content)
    await ConversionJobProcessor(repository=repository, blob_storage=blob).process(
        job_id=repository.worker_job.conversion.job.id,
        owner_id=OWNER_ID,
        attempt_id=uuid4(),
    )
    assert repository.claims == 0
    assert repository.succeeded == 0
    assert blob.downloads == 0
    assert not blob.uploads
    assert not repository.created_outputs


@pytest.mark.asyncio
async def test_redelivered_running_job_does_not_create_a_second_output() -> None:
    content = box_glb()
    repository = FakeConversionRepository()
    repository.worker_job = worker_job(content, status=JobStatus.RUNNING)
    blob = FakeBlobStorage(content)
    processor = ConversionJobProcessor(repository=repository, blob_storage=blob)
    await processor.process(
        job_id=repository.worker_job.conversion.job.id,
        owner_id=OWNER_ID,
        attempt_id=uuid4(),
    )

    completed_job = repository.worker_job
    repository.worker_job = replace(
        completed_job,
        conversion=replace(completed_job.conversion, output_artifact_id=uuid4()),
    )
    await processor.process(
        job_id=repository.worker_job.conversion.job.id,
        owner_id=OWNER_ID,
        attempt_id=uuid4(),
    )

    assert len(repository.created_outputs) == 1
    assert repository.succeeded == 2
    assert len(blob.uploads) == 1


@pytest.mark.asyncio
async def test_worker_reuses_matching_canonical_blob_and_rejects_collision() -> None:
    content = box_glb()
    repository = FakeConversionRepository()
    repository.worker_job = worker_job(content)
    blob = FakeBlobStorage(content)
    blob.reuse_existing = True
    await ConversionJobProcessor(repository=repository, blob_storage=blob).process(
        job_id=repository.worker_job.conversion.job.id,
        owner_id=OWNER_ID,
        attempt_id=uuid4(),
    )
    assert repository.succeeded == 1
    assert len(repository.created_outputs) == 1

    collision_repository = FakeConversionRepository()
    collision_repository.worker_job = worker_job(content)
    collision_blob = FakeBlobStorage(content)
    collision_blob.reuse_existing = True
    collision_blob.collision = True
    collision_processor = ConversionJobProcessor(
        repository=collision_repository,
        blob_storage=collision_blob,
    )
    await collision_processor.process(
        job_id=collision_repository.worker_job.conversion.job.id,
        owner_id=OWNER_ID,
        attempt_id=uuid4(),
    )
    assert collision_repository.failures[0][0] == "canonical_lego_model_conflict"
    assert not collision_repository.created_outputs


@pytest.mark.asyncio
async def test_high_fidelity_retry_uses_identical_bytes_and_rejects_an_old_blob(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    content = box_glb()
    repository = FakeConversionRepository()
    job = worker_job(
        content, status=JobStatus.RUNNING, algorithm_version=HIGH_FIDELITY_V8, max_parts=12
    )
    repository.worker_job = job
    blob = FakeBlobStorage(content)
    processor = ConversionJobProcessor(repository=repository, blob_storage=blob)
    await processor.process(job_id=job.conversion.job.id, owner_id=OWNER_ID, attempt_id=uuid4())
    first_upload = blob.uploads[0]
    stored = await blob.get_properties(blob_name=first_upload[0])
    assert stored is not None

    async def read_existing_properties(*, blob_name: str) -> StoredBlobProperties | None:
        assert blob_name == first_upload[0]
        return stored

    blob.reuse_existing = True
    monkeypatch.setattr(blob, "get_properties", read_existing_properties)
    await processor.process(job_id=job.conversion.job.id, owner_id=OWNER_ID, attempt_id=uuid4())
    assert blob.uploads == [first_upload, first_upload]
    assert repository.succeeded == 2

    stored = replace(stored, sha256="0" * 64)
    await processor.process(job_id=job.conversion.job.id, owner_id=OWNER_ID, attempt_id=uuid4())
    assert [failure[0] for failure in repository.failures] == ["canonical_lego_model_conflict"]
    assert repository.succeeded == 2


@pytest.mark.asyncio
async def test_invalid_glb_becomes_a_safe_failed_job() -> None:
    content = b"not-a-glb"
    repository = FakeConversionRepository()
    repository.worker_job = worker_job(content)
    blob = FakeBlobStorage(content)
    await ConversionJobProcessor(repository=repository, blob_storage=blob).process(
        job_id=repository.worker_job.conversion.job.id,
        owner_id=OWNER_ID,
        attempt_id=uuid4(),
    )
    assert repository.failures[0][0] == "conversion_failed"
    assert not blob.uploads


@pytest.mark.asyncio
async def test_conversion_failure_logs_a_single_line_sanitized_reason(
    caplog: pytest.LogCaptureFixture,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    content = box_glb()
    repository = FakeConversionRepository()
    repository.worker_job = worker_job(content)
    blob = FakeBlobStorage(content)

    def fail_conversion(*_: object) -> object:
        raise ConversionError("repair status=INFEASIBLE\nwith a multiline detail")

    monkeypatch.setattr("app.workers.conversion_worker.convert_glb", fail_conversion)
    caplog.set_level(logging.WARNING, logger="app.workers.conversion_worker")

    await ConversionJobProcessor(repository=repository, blob_storage=blob).process(
        job_id=repository.worker_job.conversion.job.id,
        owner_id=OWNER_ID,
        attempt_id=uuid4(),
    )

    assert repository.failures == [
        ("conversion_failed", "The reconstructed model could not be converted to LEGO.")
    ]
    assert "Conversion failed:" in caplog.text
    assert "repair status=INFEASIBLE with a multiline detail" in caplog.text
    assert "\nwith a multiline detail" not in caplog.text
