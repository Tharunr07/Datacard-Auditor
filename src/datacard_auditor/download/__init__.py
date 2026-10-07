"""Download the pilot's Hugging Face datasets as recorded in ``pilot/datasets/registry.csv``.

Scope note: this module only fetches datasets. It does not parse them, extract claims, or
run any checks.
"""

from .core import (
    STATUS_DOWNLOADED,
    STATUS_FAILED,
    STATUS_SKIPPED_EXISTING,
    STATUS_SKIPPED_PLATFORM,
    DownloadResult,
    LoadOutcome,
    download_all,
    download_record,
    write_manifests,
    write_summary,
)
from .hints import DEFAULT_HINTS_PATH, Hints, HintsError, LoadHint, load_hints
from .registry import DatasetRecord, RegistryError, load_registry

__all__ = [
    "DEFAULT_HINTS_PATH",
    "STATUS_DOWNLOADED",
    "STATUS_FAILED",
    "STATUS_SKIPPED_EXISTING",
    "STATUS_SKIPPED_PLATFORM",
    "DatasetRecord",
    "DownloadResult",
    "Hints",
    "HintsError",
    "LoadHint",
    "LoadOutcome",
    "RegistryError",
    "download_all",
    "download_record",
    "load_hints",
    "load_registry",
    "write_manifests",
    "write_summary",
]
