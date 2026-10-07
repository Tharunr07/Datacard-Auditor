from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

COLUMNS: tuple[str, ...] = (
    "dataset_name",
    "platform",
    "dataset_url",
    "documentation_url",
    "domain",
    "format",
    "license",
    "dataset_revision",
    "documentation_revision",
    "download_date",
    "notes",
)

SENTINELS: frozenset[str] = frozenset({"UNKNOWN", "UNVERIFIED", "UNVERSIONED", "UNDATED", "N/A"})

DEFAULT_REGISTRY_PATH = Path("pilot/datasets/registry.csv")
DEFAULT_RAW_ROOT = Path("pilot/datasets/raw")

_SHA_LENGTH = 40


class RegistryError(ValueError):
    """The registry file is missing, malformed, or internally inconsistent."""


@dataclass(frozen=True)
class DatasetRecord:
    """One row of the pilot registry, read verbatim.

    The downloader treats this as read-only. It never writes back to the registry, because
    the registry records what the *publisher* states, which is not the downloader's to
    amend.
    """

    dataset_name: str
    platform: str
    dataset_url: str
    documentation_url: str
    domain: str
    format: str
    license: str
    dataset_revision: str
    documentation_revision: str
    download_date: str
    notes: str

    @property
    def slug(self) -> str:
        """Filesystem-safe directory name, unique per dataset.

        Hugging Face ids are ``owner/name``; the slash becomes a double underscore so one
        dataset maps to exactly one directory.
        """
        return self.dataset_name.strip().replace("/", "__")

    @property
    def is_huggingface(self) -> bool:
        return self.platform.strip().lower() == "huggingface"

    @property
    def revision(self) -> str | None:
        """The revision to pin the download to, or ``None`` if none is usable.

        A sentinel or blank value means the registry does not establish a revision. The
        caller must then fall back to the platform default *and record that it did so*,
        rather than pretending a pin was used.
        """
        candidate = self.dataset_revision.strip()
        if not candidate or candidate in SENTINELS:
            return None
        return candidate

    @property
    def has_explicit_revision(self) -> bool:
        rev = self.revision
        return rev is not None and len(rev) == _SHA_LENGTH


def load_registry(path: str | Path) -> list[DatasetRecord]:
    """Read the registry CSV into records, preserving file order.

    Raises:
        RegistryError: if the file is absent, the header is not the expected one, or the
            same ``dataset_name`` appears twice.
    """
    registry_path = Path(path)
    if not registry_path.is_file():
        raise RegistryError(f"registry not found: {registry_path}")

    with registry_path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        header = reader.fieldnames or []
        missing = [column for column in COLUMNS if column not in header]
        if missing:
            raise RegistryError(f"registry {registry_path} is missing columns: {missing}")

        records: list[DatasetRecord] = []
        seen: set[str] = set()
        for line_number, row in enumerate(reader, start=2):
            name = (row.get("dataset_name") or "").strip()
            if not name:
                continue
            if name in seen:
                raise RegistryError(
                    f"registry {registry_path} line {line_number}: duplicate dataset_name {name!r}"
                )
            seen.add(name)
            records.append(
                DatasetRecord(
                    dataset_name=name,
                    platform=(row.get("platform") or "").strip(),
                    dataset_url=(row.get("dataset_url") or "").strip(),
                    documentation_url=(row.get("documentation_url") or "").strip(),
                    domain=(row.get("domain") or "").strip(),
                    format=(row.get("format") or "").strip(),
                    license=(row.get("license") or "").strip(),
                    dataset_revision=(row.get("dataset_revision") or "").strip(),
                    documentation_revision=(row.get("documentation_revision") or "").strip(),
                    download_date=(row.get("download_date") or "").strip(),
                    notes=(row.get("notes") or "").strip(),
                )
            )
    return records
