from __future__ import annotations

import hashlib
import json
import zipfile
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Sequence

from labs.protein_intelligence import (
    BIONEMO_RECIPES_BASE_AMD64_DIGEST,
    BIONEMO_RECIPES_BASE_REFERENCE,
    BIONEMO_RECIPES_BUILD_VERSION,
    BIONEMO_RECIPES_DERIVED_TAG,
    BIONEMO_RECIPES_MAX_FIXTURE_RESIDUES,
    BIONEMO_RECIPES_MODEL_REVISION,
    CommandResult,
    LocalESM2Config,
    build_bionemo_recipes_execution_bundle,
    build_bionemo_recipes_image,
    fixture_sequence_record,
    get_protein_target,
)
from labs.protein_intelligence import bionemo_recipes_readiness as readiness
from labs.protein_intelligence import __main__ as protein_cli
from labs.protein_intelligence.bionemo_recipes_execution import BioNeMoRuntimeArtifact


CHECKED_AT = datetime(2026, 7, 20, 12, 0, tzinfo=timezone.utc)
GPU_COMMAND = (
    "nvidia-smi",
    "--query-gpu=name,driver_version,compute_cap,memory.total",
    "--format=csv,noheader",
)
DOCKER_VERSION_COMMAND = ("docker", "version", "--format", "{{json .}}")
DOCKER_INFO_COMMAND = (
    "docker",
    "info",
    "--format",
    "{{range $name, $runtime := .Runtimes}}{{$name}}{{println}}{{end}}",
)
CONTEXT_COMMAND = (
    "docker",
    "context",
    "inspect",
    "--format",
    "{{json .Endpoints.docker.Host}}",
)
BASE_IMAGE_COMMAND = (
    "docker",
    "image",
    "inspect",
    BIONEMO_RECIPES_BASE_REFERENCE,
    "--format",
    "{{.Id}}|{{.Os}}|{{.Architecture}}|{{json .RepoDigests}}",
)
INSPECT_FORMAT = (
    "{{.Id}}|{{.Os}}|{{.Architecture}}|"
    '{{ index .Config.Labels "io.hra.base.digest" }}|'
    '{{ index .Config.Labels "io.hra.model.revision" }}|'
    '{{ index .Config.Labels "io.hra.scope" }}'
)
DERIVED_IMAGE_COMMAND = (
    "docker",
    "image",
    "inspect",
    BIONEMO_RECIPES_DERIVED_TAG,
    "--format",
    INSPECT_FORMAT,
)


class FakeRunner:
    def __init__(self, responses: dict[tuple[str, ...], CommandResult]) -> None:
        self.responses = responses
        self.calls: list[tuple[str, ...]] = []

    def __call__(self, command: Sequence[str]) -> CommandResult:
        key = tuple(command)
        self.calls.append(key)
        return self.responses.get(key, CommandResult(available=False))


def _bundle() -> bytes:
    record = fixture_sequence_record(
        get_protein_target("HTT"),
        retrieved_at=date(2026, 7, 20),
    )
    return build_bionemo_recipes_execution_bundle(
        record,
        LocalESM2Config(max_residues=BIONEMO_RECIPES_MAX_FIXTURE_RESIDUES),
        planned_at=date(2026, 7, 20),
    )


def _build_context(tmp_path: Path, bundle: bytes, monkeypatch) -> Path:
    bundle_path = tmp_path / "source.zip"
    bundle_path.write_bytes(bundle)
    root = tmp_path / "context"
    root.mkdir()
    with zipfile.ZipFile(bundle_path) as archive:
        archive.extractall(root)

    model_content = b"reviewed-model"
    wheel_content = b"reviewed-wheel"
    model = BioNeMoRuntimeArtifact(
        filename="model.bin",
        size_bytes=len(model_content),
        sha256=hashlib.sha256(model_content).hexdigest(),
    )
    wheel = BioNeMoRuntimeArtifact(
        filename="runtime.whl",
        size_bytes=len(wheel_content),
        sha256=hashlib.sha256(wheel_content).hexdigest(),
        package="runtime",
        version="1.0",
    )
    monkeypatch.setattr(readiness, "MODEL_ARTIFACTS", (model,))
    monkeypatch.setattr(readiness, "RUNTIME_WHEELS", (wheel,))
    (root / "model").mkdir()
    (root / "wheelhouse").mkdir()
    (root / "model" / model.filename).write_bytes(model_content)
    (root / "wheelhouse" / wheel.filename).write_bytes(wheel_content)
    return root


def _readiness_runner() -> FakeRunner:
    return FakeRunner(
        {
            GPU_COMMAND: CommandResult(
                returncode=0,
                stdout="NVIDIA A100, 591.86, 8.0, 40960 MiB",
            ),
            DOCKER_VERSION_COMMAND: CommandResult(
                returncode=0,
                stdout=json.dumps(
                    {
                        "Client": {"Version": "29.1.3", "Os": "linux"},
                        "Server": {"Version": "29.1.3", "Os": "linux"},
                    }
                ),
            ),
            DOCKER_INFO_COMMAND: CommandResult(
                returncode=0,
                stdout="io.containerd.runc.v2\nnvidia\nrunc",
            ),
            CONTEXT_COMMAND: CommandResult(
                returncode=0,
                stdout=json.dumps("unix:///var/run/docker.sock"),
            ),
            BASE_IMAGE_COMMAND: CommandResult(
                returncode=0,
                stdout=(
                    "sha256:"
                    + "b" * 64
                    + "|linux|amd64|"
                    + json.dumps([BIONEMO_RECIPES_BASE_REFERENCE])
                ),
            ),
        }
    )


def _build_command(root: Path) -> tuple[str, ...]:
    return (
        "docker",
        "build",
        "--pull=false",
        "--network=none",
        "--no-cache",
        "--tag",
        BIONEMO_RECIPES_DERIVED_TAG,
        "--file",
        str(root / "Dockerfile"),
        str(root),
    )


def test_build_requires_separate_confirmation(tmp_path, monkeypatch) -> None:
    bundle = _bundle()
    root = _build_context(tmp_path, bundle, monkeypatch)
    build_runner = FakeRunner({})

    report = build_bionemo_recipes_image(
        bundle,
        artifact_root=root,
        terms_reviewed=True,
        readiness_runner=_readiness_runner(),
        build_runner=build_runner,
        host_system="Linux",
        host_architecture="x86_64",
        checked_at=CHECKED_AT,
    )

    assert report.schema_version == BIONEMO_RECIPES_BUILD_VERSION
    assert report.status == "not-run"
    assert report.build_context_verified is True
    assert report.build_started is False
    assert build_runner.calls == []


def test_build_rejects_unexpected_context_file(tmp_path, monkeypatch) -> None:
    bundle = _bundle()
    root = _build_context(tmp_path, bundle, monkeypatch)
    (root / "possible-secret.txt").write_text("do not send", encoding="utf-8")
    build_runner = FakeRunner({})

    report = build_bionemo_recipes_image(
        bundle,
        artifact_root=root,
        terms_reviewed=True,
        confirmed=True,
        readiness_runner=_readiness_runner(),
        build_runner=build_runner,
        host_system="Linux",
        host_architecture="x86_64",
        checked_at=CHECKED_AT,
    )

    assert report.status == "blocked"
    assert "Unexpected build-context entry" in str(report.error)
    assert build_runner.calls == []


def test_build_rejects_extracted_script_tampering(tmp_path, monkeypatch) -> None:
    bundle = _bundle()
    root = _build_context(tmp_path, bundle, monkeypatch)
    (root / "run_fixture.py").write_text("print('changed')", encoding="utf-8")

    report = build_bionemo_recipes_image(
        bundle,
        artifact_root=root,
        terms_reviewed=True,
        confirmed=True,
        readiness_runner=_readiness_runner(),
        build_runner=FakeRunner({}),
        host_system="Linux",
        host_architecture="x86_64",
        checked_at=CHECKED_AT,
    )

    assert report.status == "blocked"
    assert "differs from the validated bundle" in str(report.error)


def test_confirmed_build_records_exact_derived_image(tmp_path, monkeypatch) -> None:
    bundle = _bundle()
    root = _build_context(tmp_path, bundle, monkeypatch)
    image_id = "sha256:" + "c" * 64
    build_runner = FakeRunner(
        {
            _build_command(root): CommandResult(returncode=0, stdout="built"),
            DERIVED_IMAGE_COMMAND: CommandResult(
                returncode=0,
                stdout=(
                    f"{image_id}|linux|amd64|{BIONEMO_RECIPES_BASE_AMD64_DIGEST}|"
                    f"{BIONEMO_RECIPES_MODEL_REVISION}|bounded-fixture-only"
                ),
            ),
        }
    )

    report = build_bionemo_recipes_image(
        bundle,
        artifact_root=root,
        terms_reviewed=True,
        confirmed=True,
        readiness_runner=_readiness_runner(),
        build_runner=build_runner,
        host_system="Linux",
        host_architecture="x86_64",
        checked_at=CHECKED_AT,
    )

    assert report.status == "built"
    assert report.derived_image_id == image_id
    assert report.model_executed is False
    assert report.network_calls_requested is False
    assert report.image_pull_requested is False
    assert (root / "built-image-id.txt").read_text(encoding="ascii") == image_id + "\n"
    assert build_runner.calls == [_build_command(root), DERIVED_IMAGE_COMMAND]


def test_build_cli_preserves_confirmation_boundary(
    tmp_path, monkeypatch, capsys
) -> None:
    calls: list[dict[str, object]] = []

    class StubReport:
        def __init__(self, confirmed: bool) -> None:
            self.status = "built" if confirmed else "not-run"

        def model_dump(self, *, mode: str) -> dict[str, object]:
            assert mode == "json"
            return {"status": self.status}

    def fake_build(_bundle: bytes, **kwargs: object) -> StubReport:
        calls.append(kwargs)
        return StubReport(bool(kwargs["confirmed"]))

    monkeypatch.setattr(protein_cli, "build_bionemo_recipes_image", fake_build)
    bundle_path = tmp_path / "bundle.zip"
    bundle_path.write_bytes(b"fixture")
    args = [
        "bionemo-recipes-build",
        "--bundle",
        str(bundle_path),
        "--artifact-root",
        str(tmp_path),
        "--terms-reviewed",
    ]

    assert protein_cli.main(args) == 3
    assert json.loads(capsys.readouterr().out) == {"status": "not-run"}
    assert calls[-1]["terms_reviewed"] is True
    assert calls[-1]["confirmed"] is False

    assert protein_cli.main([*args, "--confirm-offline-build"]) == 0
    assert json.loads(capsys.readouterr().out) == {"status": "built"}
    assert calls[-1]["confirmed"] is True
