"""Explicit, readiness-gated offline build for the bounded Recipes fixture."""

from __future__ import annotations

import io
import os
import platform
import re
import subprocess
import zipfile
from collections.abc import Callable, Sequence
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict

from labs.protein_intelligence.bionemo_preflight import CommandResult
from labs.protein_intelligence.bionemo_recipes_execution import (
    BIONEMO_RECIPES_BASE_AMD64_DIGEST,
    BIONEMO_RECIPES_DERIVED_TAG,
    BIONEMO_RECIPES_MODEL_REVISION,
    BioNeMoRecipesExecutionError,
    validate_bionemo_recipes_execution_bundle,
)
from labs.protein_intelligence.bionemo_recipes_readiness import (
    BioNeMoRecipesReadinessReport,
    ReadinessRunner,
    inspect_bionemo_recipes_readiness,
    verify_bionemo_recipes_artifact_directory,
)


BIONEMO_RECIPES_BUILD_VERSION = "hra-bionemo-recipes-build.v1"
BuildStatus = Literal["not-run", "review-required", "blocked", "failed", "built"]
BuildRunner = Callable[[Sequence[str]], CommandResult]


class BioNeMoRecipesBuildReport(BaseModel):
    """Provenance for one explicit offline image build, never model execution."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = BIONEMO_RECIPES_BUILD_VERSION
    checked_at: datetime
    status: BuildStatus
    confirmed_offline_build: bool
    build_context_verified: bool
    readiness: BioNeMoRecipesReadinessReport
    derived_tag: str = BIONEMO_RECIPES_DERIVED_TAG
    derived_image_id: str | None = None
    recorded_build_command: tuple[str, ...]
    recorded_inspect_command: tuple[str, ...]
    build_started: bool = False
    derived_image_built: bool = False
    model_imported: bool = False
    model_executed: bool = False
    network_calls_requested: bool = False
    image_pull_requested: bool = False
    error: str | None = None
    limitations: tuple[str, ...] = (
        "A successful image build does not prove GPU compatibility or successful model inference.",
        "The command never accepts terms, pulls an image, inspects credentials, or runs the model.",
        "The derived image remains a local engineering artifact without biological or clinical meaning.",
    )


def _bounded(value: str, limit: int = 500) -> str:
    return " ".join(value.split())[-limit:]


def _default_build_runner(command: Sequence[str]) -> CommandResult:
    environment = os.environ.copy()
    for name in (
        "DOCKER_HOST",
        "DOCKER_CONTEXT",
        "DOCKER_TLS_VERIFY",
        "DOCKER_CERT_PATH",
    ):
        environment.pop(name, None)
    environment["DOCKER_BUILDKIT"] = "1"
    try:
        completed = subprocess.run(
            tuple(command),
            capture_output=True,
            check=False,
            text=True,
            timeout=3_600,
            env=environment,
        )
    except FileNotFoundError:
        return CommandResult(available=False)
    except subprocess.TimeoutExpired:
        return CommandResult(
            available=True,
            returncode=None,
            stderr="Offline Docker build timed out.",
        )
    return CommandResult(
        available=True,
        returncode=completed.returncode,
        stdout=completed.stdout.strip()[-8_000:],
        stderr=_bounded(completed.stderr),
    )


def verify_bionemo_recipes_build_context(
    bundle: bytes,
    root: str | Path,
) -> dict[str, int]:
    """Match every build-context file to the bundle and locked artifacts."""

    validate_bionemo_recipes_execution_bundle(bundle)
    directory = Path(root).expanduser().absolute()
    if directory.is_symlink() or not directory.is_dir():
        raise BioNeMoRecipesExecutionError(
            "Build context must be an existing, non-linked directory."
        )

    with zipfile.ZipFile(io.BytesIO(bundle)) as archive:
        bundle_files = set(archive.namelist())
        for name in sorted(bundle_files):
            path = directory / name
            if path.is_symlink() or not path.is_file():
                raise BioNeMoRecipesExecutionError(
                    f"Missing or linked build-context file: {name}"
                )
            if path.read_bytes() != archive.read(name):
                raise BioNeMoRecipesExecutionError(
                    f"Build-context file differs from the validated bundle: {name}"
                )

    allowed_root_entries = bundle_files | {
        "model",
        "wheelhouse",
        "built-image-id.txt",
    }
    unexpected = sorted(
        path.name
        for path in directory.iterdir()
        if path.name not in allowed_root_entries
    )
    if unexpected:
        raise BioNeMoRecipesExecutionError(
            f"Unexpected build-context entry: {unexpected[0]}"
        )

    facts = verify_bionemo_recipes_artifact_directory(directory)
    return {
        "bundle_file_count": len(bundle_files),
        **facts,
    }


def _derived_image_facts(result: CommandResult) -> dict[str, str] | None:
    if not result.available or result.returncode != 0 or not result.stdout:
        return None
    parts = result.stdout.splitlines()[0].split("|", maxsplit=5)
    if len(parts) != 6:
        return None
    return {
        "image_id": parts[0].strip(),
        "os": parts[1].strip(),
        "architecture": parts[2].strip(),
        "base_digest": parts[3].strip(),
        "model_revision": parts[4].strip(),
        "scope": parts[5].strip(),
    }


def build_bionemo_recipes_image(
    bundle: bytes,
    *,
    artifact_root: str | Path,
    terms_reviewed: bool = False,
    confirmed: bool = False,
    readiness_runner: ReadinessRunner | None = None,
    build_runner: BuildRunner | None = None,
    host_system: str | None = None,
    host_architecture: str | None = None,
    checked_at: datetime | None = None,
) -> BioNeMoRecipesBuildReport:
    """Build only after exact readiness and a separate explicit confirmation."""

    timestamp = checked_at or datetime.now(timezone.utc)
    directory = Path(artifact_root).expanduser().absolute()
    readiness = inspect_bionemo_recipes_readiness(
        bundle,
        artifact_root=directory,
        terms_reviewed=terms_reviewed,
        runner=readiness_runner,
        host_system=host_system or platform.system(),
        host_architecture=host_architecture or platform.machine(),
        checked_at=timestamp,
    )
    recorded_build_command = (
        "docker",
        "build",
        "--pull=false",
        "--network=none",
        "--no-cache",
        "--tag",
        BIONEMO_RECIPES_DERIVED_TAG,
        "--file",
        "<verified-build-context>/Dockerfile",
        "<verified-build-context>",
    )
    inspect_format = (
        "{{.Id}}|{{.Os}}|{{.Architecture}}|"
        '{{ index .Config.Labels "io.hra.base.digest" }}|'
        '{{ index .Config.Labels "io.hra.model.revision" }}|'
        '{{ index .Config.Labels "io.hra.scope" }}'
    )
    recorded_inspect_command = (
        "docker",
        "image",
        "inspect",
        BIONEMO_RECIPES_DERIVED_TAG,
        "--format",
        inspect_format,
    )

    try:
        verify_bionemo_recipes_build_context(bundle, directory)
    except (OSError, BioNeMoRecipesExecutionError) as exc:
        return BioNeMoRecipesBuildReport(
            checked_at=timestamp,
            status="blocked",
            confirmed_offline_build=confirmed,
            build_context_verified=False,
            readiness=readiness,
            recorded_build_command=recorded_build_command,
            recorded_inspect_command=recorded_inspect_command,
            error=_bounded(str(exc)),
        )

    if readiness.status != "ready-to-build":
        return BioNeMoRecipesBuildReport(
            checked_at=timestamp,
            status=("blocked" if readiness.status == "blocked" else "review-required"),
            confirmed_offline_build=confirmed,
            build_context_verified=True,
            readiness=readiness,
            recorded_build_command=recorded_build_command,
            recorded_inspect_command=recorded_inspect_command,
        )
    if not confirmed:
        return BioNeMoRecipesBuildReport(
            checked_at=timestamp,
            status="not-run",
            confirmed_offline_build=False,
            build_context_verified=True,
            readiness=readiness,
            recorded_build_command=recorded_build_command,
            recorded_inspect_command=recorded_inspect_command,
        )

    marker = directory / "built-image-id.txt"
    if marker.exists() or marker.is_symlink():
        return BioNeMoRecipesBuildReport(
            checked_at=timestamp,
            status="blocked",
            confirmed_offline_build=True,
            build_context_verified=True,
            readiness=readiness,
            recorded_build_command=recorded_build_command,
            recorded_inspect_command=recorded_inspect_command,
            error="Preserve or remove the existing built-image-id.txt before rebuilding.",
        )

    run = build_runner or _default_build_runner
    actual_build_command = (
        *recorded_build_command[:-2],
        str(directory / "Dockerfile"),
        str(directory),
    )
    build_result = run(actual_build_command)
    if not build_result.available or build_result.returncode != 0:
        return BioNeMoRecipesBuildReport(
            checked_at=timestamp,
            status="failed",
            confirmed_offline_build=True,
            build_context_verified=True,
            readiness=readiness,
            recorded_build_command=recorded_build_command,
            recorded_inspect_command=recorded_inspect_command,
            build_started=build_result.available,
            error=_bounded(build_result.stderr or "Docker build was unavailable."),
        )

    facts = _derived_image_facts(run(recorded_inspect_command))
    expected = {
        "os": "linux",
        "architecture": "amd64",
        "base_digest": BIONEMO_RECIPES_BASE_AMD64_DIGEST,
        "model_revision": BIONEMO_RECIPES_MODEL_REVISION,
        "scope": "bounded-fixture-only",
    }
    image_id = facts.get("image_id") if facts else None
    image_ok = (
        facts is not None
        and image_id is not None
        and re.fullmatch(r"sha256:[0-9a-f]{64}", image_id) is not None
        and all(facts[name] == value for name, value in expected.items())
    )
    if not image_ok:
        return BioNeMoRecipesBuildReport(
            checked_at=timestamp,
            status="blocked",
            confirmed_offline_build=True,
            build_context_verified=True,
            readiness=readiness,
            recorded_build_command=recorded_build_command,
            recorded_inspect_command=recorded_inspect_command,
            build_started=True,
            derived_image_built=True,
            derived_image_id=image_id,
            error="The derived image identity or labels do not match the reviewed contract.",
        )

    try:
        with marker.open("x", encoding="ascii", errors="strict") as output:
            output.write(f"{image_id}\n")
    except OSError as exc:
        return BioNeMoRecipesBuildReport(
            checked_at=timestamp,
            status="failed",
            confirmed_offline_build=True,
            build_context_verified=True,
            readiness=readiness,
            recorded_build_command=recorded_build_command,
            recorded_inspect_command=recorded_inspect_command,
            build_started=True,
            derived_image_built=True,
            derived_image_id=image_id,
            error=_bounded(f"Built image but could not record its ID: {exc}"),
        )

    return BioNeMoRecipesBuildReport(
        checked_at=timestamp,
        status="built",
        confirmed_offline_build=True,
        build_context_verified=True,
        readiness=readiness,
        recorded_build_command=recorded_build_command,
        recorded_inspect_command=recorded_inspect_command,
        build_started=True,
        derived_image_built=True,
        derived_image_id=image_id,
    )
