from __future__ import annotations

import csv
import json
import shutil
from collections.abc import Callable
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

from .hints import Hints, LoadHint
from .registry import DatasetRecord

STATUS_DOWNLOADED = "downloaded"
STATUS_SKIPPED_EXISTING = "skipped_existing"
STATUS_SKIPPED_PLATFORM = "skipped_unsupported_platform"
STATUS_FAILED = "failed"

REVISION_SOURCE_REGISTRY = "registry"
REVISION_SOURCE_DEFAULT_BRANCH = "default_branch"

META_DIRNAME = "_meta"
SUMMARY_FILENAME = "download-status.csv"
MANIFEST_SUFFIX = ".manifest.json"

SUMMARY_COLUMNS: tuple[str, ...] = (
    "dataset_name",
    "platform",
    "status",
    "revision",
    "revision_source",
    "destination",
    "error_type",
    "error",
)


@dataclass(frozen=True)
class LoadOutcome:
    """What the loader reports back after materialising one dataset."""

    resolved_revision: str | None = None
    file_count: int | None = None


@dataclass(frozen=True)
class DownloadResult:
    dataset_name: str
    platform: str
    status: str
    revision: str | None
    revision_source: str | None
    destination: str
    error_type: str = ""
    error: str = ""


# A loader takes (repo_id, revision, destination) and materialises the dataset there.
Loader = Callable[[str, str | None, Path], LoadOutcome]


def default_loader(repo_id: str, revision: str | None, destination: Path) -> LoadOutcome:
    """Download a Hugging Face dataset with the ``datasets`` library and save it to disk.

    ``datasets`` is imported lazily so that importing this module, running the test suite,
    or using ``--list`` never requires the dependency.
    """
    return _load(repo_id, revision, destination, None)


def _hf_url(repo_id: str, revision: str | None, filename: str) -> str:
    """Address a repo file, pinned to the registry revision when one is known."""
    if revision:
        return f"hf://datasets/{repo_id}@{revision}/{filename}"
    return f"hf://datasets/{repo_id}/{filename}"


def _load(
    repo_id: str, revision: str | None, destination: Path, hint: LoadHint | None
) -> LoadOutcome:
    from datasets import load_dataset

    if hint is None:
        data = load_dataset(repo_id, revision=revision) if revision else load_dataset(repo_id)
    elif hint.builder:
        # A builder is required to pass builder options such as `delimiter`. Files are
        # addressed by URL so the registry revision still pins the download.
        files = [_hf_url(repo_id, revision, name) for name in hint.data_files]
        extra = {"delimiter": hint.delimiter} if hint.delimiter else {}
        data = load_dataset(hint.builder, data_files=files, **extra)
    elif hint.data_files:
        files = hint.files_as_list()
        data_files = files[0] if len(files) == 1 else files
        if revision:
            data = load_dataset(repo_id, revision=revision, data_files=data_files)
        else:
            data = load_dataset(repo_id, data_files=data_files)
    else:
        data = load_dataset(repo_id, revision=revision) if revision else load_dataset(repo_id)

    destination.mkdir(parents=True, exist_ok=True)
    data.save_to_disk(str(destination))
    return LoadOutcome(resolved_revision=revision)


def make_loader(hints: Hints) -> Loader:
    """Bind load hints to the default loader, preserving the 3-argument Loader contract."""

    def loader(repo_id: str, revision: str | None, destination: Path) -> LoadOutcome:
        return _load(repo_id, revision, destination, hints.get(repo_id))

    return loader


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def download_record(
    record: DatasetRecord,
    raw_root: Path,
    loader: Loader = default_loader,
    *,
    force: bool = False,
) -> DownloadResult:
    """Download one registry record into ``raw_root/<slug>``.

    Never raises: a failure is converted into a ``failed`` result so that one bad dataset
    cannot stop the run. Never overwrites an existing directory unless ``force`` is set,
    and ``force`` is only ever set deliberately by an operator.
    """
    destination = raw_root / record.slug

    if not record.is_huggingface:
        return DownloadResult(
            dataset_name=record.dataset_name,
            platform=record.platform,
            status=STATUS_SKIPPED_PLATFORM,
            revision=None,
            revision_source=None,
            destination=str(destination),
            error_type="UnsupportedPlatform",
            error=f"platform {record.platform!r} is not supported by this downloader",
        )

    if destination.exists() and not force:
        return DownloadResult(
            dataset_name=record.dataset_name,
            platform=record.platform,
            status=STATUS_SKIPPED_EXISTING,
            revision=record.revision,
            revision_source=REVISION_SOURCE_REGISTRY if record.revision else None,
            destination=str(destination),
            error_type="",
            error="destination already exists; not overwriting (use --force to replace)",
        )

    revision = record.revision
    revision_source = REVISION_SOURCE_REGISTRY if revision else REVISION_SOURCE_DEFAULT_BRANCH

    try:
        if destination.exists():
            shutil.rmtree(destination)
        outcome = loader(record.dataset_name, revision, destination)
    except Exception as exc:
        return DownloadResult(
            dataset_name=record.dataset_name,
            platform=record.platform,
            status=STATUS_FAILED,
            revision=revision,
            revision_source=revision_source,
            destination=str(destination),
            error_type=type(exc).__name__,
            error=str(exc),
        )

    return DownloadResult(
        dataset_name=record.dataset_name,
        platform=record.platform,
        status=STATUS_DOWNLOADED,
        revision=outcome.resolved_revision or revision,
        revision_source=revision_source,
        destination=str(destination),
    )


def download_all(
    records: list[DatasetRecord],
    raw_root: Path,
    loader: Loader = default_loader,
    *,
    force: bool = False,
) -> list[DownloadResult]:
    """Download every record, continuing past failures."""
    raw_root.mkdir(parents=True, exist_ok=True)
    return [download_record(record, raw_root, loader, force=force) for record in records]


def write_manifests(raw_root: Path, results: list[DownloadResult]) -> None:
    """Persist one manifest per dataset, recording the revision actually used."""
    meta_root = raw_root / META_DIRNAME
    meta_root.mkdir(parents=True, exist_ok=True)
    for result in results:
        payload = asdict(result)
        payload["recorded_at"] = _utc_now()
        target = meta_root / f"{result.dataset_name.replace('/', '__')}{MANIFEST_SUFFIX}"
        target.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def write_summary(raw_root: Path, results: list[DownloadResult]) -> Path:
    """Write the run summary CSV that records per-dataset download status."""
    raw_root.mkdir(parents=True, exist_ok=True)
    target = raw_root / SUMMARY_FILENAME
    with target.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(SUMMARY_COLUMNS), extrasaction="ignore")
        writer.writeheader()
        for result in results:
            writer.writerow(asdict(result))
    return target
