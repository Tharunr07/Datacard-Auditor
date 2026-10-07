"""Tests for the registry downloader.

No test performs a real download. The loader is injected, so the network is never touched
and the ``datasets`` dependency is never imported.
"""

from __future__ import annotations

import csv
import json
import sys
import types
from pathlib import Path

import pytest

from datacard_auditor.download import (
    STATUS_DOWNLOADED,
    STATUS_FAILED,
    STATUS_SKIPPED_EXISTING,
    STATUS_SKIPPED_PLATFORM,
    DatasetRecord,
    DownloadResult,
    Hints,
    HintsError,
    LoadHint,
    LoadOutcome,
    RegistryError,
    download_record,
    load_hints,
    load_registry,
    write_manifests,
    write_summary,
)
from datacard_auditor.download.cli import build_parser, main
from datacard_auditor.download.core import default_loader, make_loader

HEADER = (
    "dataset_name,platform,dataset_url,documentation_url,domain,format,license,"
    "dataset_revision,documentation_revision,download_date,notes"
)
SHA_A = "a" * 40
SHA_B = "b" * 40


def make_record(**overrides: str) -> DatasetRecord:
    defaults = {
        "dataset_name": "owner/name",
        "platform": "huggingface",
        "dataset_url": "https://huggingface.co/datasets/owner/name",
        "documentation_url": "https://huggingface.co/datasets/owner/name",
        "domain": "testing",
        "format": "csv",
        "license": "cc0-1.0",
        "dataset_revision": SHA_A,
        "documentation_revision": SHA_A,
        "download_date": "2026-10-06",
        "notes": "",
    }
    defaults.update(overrides)
    return DatasetRecord(**defaults)  # type: ignore[arg-type]


def write_registry(path: Path, *lines: str) -> Path:
    path.write_text("\n".join([HEADER, *lines]) + "\n", encoding="utf-8")
    return path


class RecordingLoader:
    """Stands in for the real ``datasets``-backed loader."""

    def __init__(self, fail_with: Exception | None = None) -> None:
        self.calls: list[tuple[str, str | None, Path]] = []
        self.fail_with = fail_with

    def __call__(self, repo_id: str, revision: str | None, destination: Path) -> LoadOutcome:
        self.calls.append((repo_id, revision, destination))
        if self.fail_with is not None:
            raise self.fail_with
        destination.mkdir(parents=True, exist_ok=True)
        (destination / "marker.txt").write_text("data", encoding="utf-8")
        return LoadOutcome(resolved_revision=revision, file_count=1)


# --- registry parsing ---------------------------------------------------------


def test_load_registry_reads_rows_in_order(tmp_path: Path) -> None:
    path = write_registry(
        tmp_path / "registry.csv",
        f"owner/first,huggingface,,,,csv,cc0-1.0,{SHA_A},{SHA_A},2026-10-06,",
        f"owner/second,huggingface,,,,csv,mit,{SHA_B},{SHA_B},2026-10-06,",
    )
    records = load_registry(path)
    assert [r.dataset_name for r in records] == ["owner/first", "owner/second"]
    assert records[1].license == "mit"


def test_load_registry_rejects_missing_file(tmp_path: Path) -> None:
    with pytest.raises(RegistryError, match="registry not found"):
        load_registry(tmp_path / "absent.csv")


def test_load_registry_rejects_missing_columns(tmp_path: Path) -> None:
    path = tmp_path / "registry.csv"
    path.write_text("dataset_name,platform\nowner/name,huggingface\n", encoding="utf-8")
    with pytest.raises(RegistryError, match="missing columns"):
        load_registry(path)


def test_load_registry_rejects_duplicate_dataset_name(tmp_path: Path) -> None:
    path = write_registry(
        tmp_path / "registry.csv",
        f"owner/name,huggingface,,,,csv,cc0-1.0,{SHA_A},{SHA_A},2026-10-06,",
        f"owner/name,huggingface,,,,csv,cc0-1.0,{SHA_B},{SHA_B},2026-10-06,",
    )
    with pytest.raises(RegistryError, match="duplicate dataset_name"):
        load_registry(path)


def test_load_registry_skips_blank_rows(tmp_path: Path) -> None:
    path = write_registry(
        tmp_path / "registry.csv",
        f"owner/name,huggingface,,,,csv,cc0-1.0,{SHA_A},{SHA_A},2026-10-06,",
        "",
    )
    assert len(load_registry(path)) == 1


def test_load_registry_does_not_modify_the_file(tmp_path: Path) -> None:
    path = write_registry(
        tmp_path / "registry.csv",
        f"owner/name,huggingface,,,,csv,cc0-1.0,{SHA_A},{SHA_A},2026-10-06,keep me",
    )
    before = path.read_bytes()
    load_registry(path)
    assert path.read_bytes() == before


# --- record helpers -----------------------------------------------------------


def test_slug_replaces_the_namespace_slash() -> None:
    assert make_record().slug == "owner__name"


@pytest.mark.parametrize("value", ["UNKNOWN", "UNVERIFIED", "UNVERSIONED", "UNDATED", ""])
def test_revision_is_none_for_sentinels_and_blank(value: str) -> None:
    assert make_record(dataset_revision=value).revision is None


def test_revision_returns_registry_sha() -> None:
    assert make_record().revision == SHA_A


def test_has_explicit_revision_requires_a_full_sha() -> None:
    assert make_record().has_explicit_revision is True
    assert make_record(dataset_revision="main").has_explicit_revision is False


# --- download behaviour -------------------------------------------------------


def test_download_uses_the_registry_revision(tmp_path: Path) -> None:
    loader = RecordingLoader()
    raw_root = tmp_path / "raw"
    result = download_record(make_record(), raw_root, loader)
    assert result.status == STATUS_DOWNLOADED
    assert loader.calls == [("owner/name", SHA_A, raw_root / "owner__name")]
    assert result.revision == SHA_A
    assert result.revision_source == "registry"
    assert (raw_root / "owner__name" / "marker.txt").exists()


def test_download_falls_back_to_default_branch_when_revision_is_a_sentinel(
    tmp_path: Path,
) -> None:
    loader = RecordingLoader()
    result = download_record(make_record(dataset_revision="UNVERIFIED"), tmp_path / "raw", loader)
    assert loader.calls[0][1] is None
    assert result.revision_source == "default_branch"


def test_download_creates_a_separate_directory_per_dataset(tmp_path: Path) -> None:
    loader = RecordingLoader()
    raw_root = tmp_path / "raw"
    download_record(make_record(dataset_name="owner/one"), raw_root, loader)
    download_record(make_record(dataset_name="owner/two"), raw_root, loader)
    assert sorted(p.name for p in raw_root.iterdir()) == ["owner__one", "owner__two"]


def test_download_does_not_overwrite_existing_by_default(tmp_path: Path) -> None:
    raw_root = tmp_path / "raw"
    destination = raw_root / "owner__name"
    destination.mkdir(parents=True)
    (destination / "precious.txt").write_text("do not lose me", encoding="utf-8")

    loader = RecordingLoader()
    result = download_record(make_record(), raw_root, loader)

    assert result.status == STATUS_SKIPPED_EXISTING
    assert loader.calls == [], "loader must not run when a download already exists"
    assert (destination / "precious.txt").read_text(encoding="utf-8") == "do not lose me"


def test_force_replaces_an_existing_download(tmp_path: Path) -> None:
    raw_root = tmp_path / "raw"
    destination = raw_root / "owner__name"
    destination.mkdir(parents=True)
    (destination / "stale.txt").write_text("stale", encoding="utf-8")

    loader = RecordingLoader()
    result = download_record(make_record(), raw_root, loader, force=True)

    assert result.status == STATUS_DOWNLOADED
    assert not (destination / "stale.txt").exists()
    assert (destination / "marker.txt").exists()


def test_running_twice_is_idempotent(tmp_path: Path) -> None:
    raw_root = tmp_path / "raw"
    loader = RecordingLoader()
    first = download_record(make_record(), raw_root, loader)
    second = download_record(make_record(), raw_root, loader)
    assert first.status == STATUS_DOWNLOADED
    assert second.status == STATUS_SKIPPED_EXISTING
    assert len(loader.calls) == 1


def test_non_huggingface_platform_is_skipped_without_downloading(tmp_path: Path) -> None:
    loader = RecordingLoader()
    result = download_record(
        make_record(platform="kaggle", dataset_name="owner/kaggle-set"), tmp_path / "raw", loader
    )
    assert result.status == STATUS_SKIPPED_PLATFORM
    assert loader.calls == []
    assert "kaggle" in result.error


def test_failure_is_captured_and_reported(tmp_path: Path) -> None:
    loader = RecordingLoader(fail_with=RuntimeError("boom"))
    result = download_record(make_record(), tmp_path / "raw", loader)
    assert result.status == STATUS_FAILED
    assert result.error_type == "RuntimeError"
    assert result.error == "boom"


def test_one_failure_does_not_stop_the_run(tmp_path: Path) -> None:
    """A failing record must not prevent later records from being downloaded."""
    raw_root = tmp_path / "raw"

    def flaky(repo_id: str, revision: str | None, destination: Path) -> LoadOutcome:
        if repo_id == "owner/bad":
            raise ValueError("corrupt archive")
        destination.mkdir(parents=True, exist_ok=True)
        return LoadOutcome(resolved_revision=revision)

    records = [
        make_record(dataset_name="owner/bad"),
        make_record(dataset_name="owner/good"),
    ]
    results = [download_record(r, raw_root, flaky) for r in records]

    assert [r.status for r in results] == [STATUS_FAILED, STATUS_DOWNLOADED]
    assert (raw_root / "owner__good").is_dir()


def test_download_does_not_write_to_the_registry(tmp_path: Path) -> None:
    path = write_registry(
        tmp_path / "registry.csv",
        f"owner/name,huggingface,,,,csv,cc0-1.0,{SHA_A},{SHA_A},2026-10-06,original",
    )
    before = path.read_bytes()
    result = download_record(load_registry(path)[0], tmp_path / "raw", RecordingLoader())
    assert result.status == STATUS_DOWNLOADED
    assert path.read_bytes() == before


# --- status reporting ---------------------------------------------------------


def test_manifest_records_the_revision_used(tmp_path: Path) -> None:
    raw_root = tmp_path / "raw"
    result = download_record(make_record(), raw_root, RecordingLoader())
    write_manifests(raw_root, [result])

    manifest = json.loads(
        (raw_root / "_meta" / "owner__name.manifest.json").read_text(encoding="utf-8")
    )
    assert manifest["revision"] == SHA_A
    assert manifest["revision_source"] == "registry"
    assert manifest["status"] == STATUS_DOWNLOADED
    assert "recorded_at" in manifest


def test_manifest_records_failures_with_the_error(tmp_path: Path) -> None:
    raw_root = tmp_path / "raw"
    result = download_record(make_record(), raw_root, RecordingLoader(fail_with=OSError("disk")))
    write_manifests(raw_root, [result])

    manifest = json.loads(
        (raw_root / "_meta" / "owner__name.manifest.json").read_text(encoding="utf-8")
    )
    assert manifest["status"] == STATUS_FAILED
    assert manifest["error_type"] == "OSError"


def test_summary_csv_lists_status_for_every_dataset(tmp_path: Path) -> None:
    raw_root = tmp_path / "raw"
    results = [
        download_record(make_record(dataset_name="owner/ok"), raw_root, RecordingLoader()),
        download_record(
            make_record(dataset_name="owner/bad"),
            raw_root,
            RecordingLoader(fail_with=ValueError("nope")),
        ),
    ]
    summary_path = write_summary(raw_root, results)

    with summary_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))

    assert len(rows) == 2
    by_name = {row["dataset_name"]: row for row in rows}
    assert by_name["owner/ok"]["status"] == STATUS_DOWNLOADED
    assert by_name["owner/bad"]["status"] == STATUS_FAILED
    assert by_name["owner/bad"]["error"] == "nope"


# --- CLI ----------------------------------------------------------------------


def test_cli_list_does_not_download(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = write_registry(
        tmp_path / "registry.csv",
        f"owner/name,huggingface,,,,csv,cc0-1.0,{SHA_A},{SHA_A},2026-10-06,",
    )
    exit_code = main(["--registry", str(path), "--raw-root", str(tmp_path / "raw"), "--list"])
    assert exit_code == 0
    assert not (tmp_path / "raw").exists()
    assert "owner/name" in capsys.readouterr().out


def test_cli_rejects_unknown_dataset_name(tmp_path: Path) -> None:
    path = write_registry(
        tmp_path / "registry.csv",
        f"owner/name,huggingface,,,,csv,cc0-1.0,{SHA_A},{SHA_A},2026-10-06,",
    )
    exit_code = main(["--registry", str(path), "--only", "owner/absent", "--list"])
    assert exit_code == 2


def test_cli_reports_missing_registry(tmp_path: Path) -> None:
    assert main(["--registry", str(tmp_path / "absent.csv")]) == 2


def test_cli_exposes_force_flag() -> None:
    args = build_parser().parse_args(["--force"])
    assert args.force is True
    assert build_parser().parse_args([]).force is False


# --- the real datasets loader (with a stubbed `datasets` package) --------------


def _install_fake_datasets(monkeypatch: pytest.MonkeyPatch, calls: dict) -> None:
    class FakeData:
        def save_to_disk(self, path: str) -> None:
            calls["saved"] = path

    def fake_load_dataset(repo_id: str, revision: str | None = None) -> FakeData:
        calls["load"] = (repo_id, revision)
        return FakeData()

    module = types.ModuleType("datasets")
    module.load_dataset = fake_load_dataset  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "datasets", module)


def test_default_loader_pins_the_requested_revision(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls: dict = {}
    _install_fake_datasets(monkeypatch, calls)
    destination = tmp_path / "out"

    outcome = default_loader("owner/name", SHA_A, destination)

    assert calls["load"] == ("owner/name", SHA_A)
    assert calls["saved"] == str(destination)
    assert outcome.resolved_revision == SHA_A
    assert destination.is_dir()


def test_default_loader_omits_revision_when_not_pinned(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Without a revision, load_dataset must be called with the platform default."""
    calls: dict = {}
    _install_fake_datasets(monkeypatch, calls)

    outcome = default_loader("owner/name", None, tmp_path / "out")

    assert calls["load"] == ("owner/name", None)
    assert outcome.resolved_revision is None


def test_download_record_uses_the_default_loader_by_default(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls: dict = {}
    _install_fake_datasets(monkeypatch, calls)

    result = download_record(make_record(), tmp_path / "raw")

    assert result.status == STATUS_DOWNLOADED
    assert calls["load"] == ("owner/name", SHA_A)


# --- CLI run path -------------------------------------------------------------


def _fake_download_all(results: list[DownloadResult]):
    def fake(records: list[DatasetRecord], raw_root: Path, *args: object, **kwargs: object):
        raw_root.mkdir(parents=True, exist_ok=True)
        return results

    return fake


def test_cli_exit_code_is_zero_when_nothing_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = write_registry(
        tmp_path / "registry.csv",
        f"owner/name,huggingface,,,,csv,cc0-1.0,{SHA_A},{SHA_A},2026-10-06,",
    )
    results = [
        DownloadResult("owner/name", "huggingface", STATUS_DOWNLOADED, SHA_A, "registry", "x")
    ]
    monkeypatch.setattr("datacard_auditor.download.cli.download_all", _fake_download_all(results))

    exit_code = main(["--registry", str(path), "--raw-root", str(tmp_path / "raw")])

    assert exit_code == 0
    assert (tmp_path / "raw" / "download-status.csv").exists()
    assert (tmp_path / "raw" / "_meta" / "owner__name.manifest.json").exists()


def test_cli_exit_code_is_one_and_errors_are_reported(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    path = write_registry(
        tmp_path / "registry.csv",
        f"owner/name,huggingface,,,,csv,cc0-1.0,{SHA_A},{SHA_A},2026-10-06,",
    )
    results = [
        DownloadResult("owner/name", "huggingface", STATUS_DOWNLOADED, SHA_A, "registry", "x"),
        DownloadResult(
            "owner/broken",
            "huggingface",
            STATUS_FAILED,
            None,
            None,
            "y",
            "ConnectionError",
            "read timed out",
        ),
    ]
    monkeypatch.setattr("datacard_auditor.download.cli.download_all", _fake_download_all(results))

    exit_code = main(["--registry", str(path), "--raw-root", str(tmp_path / "raw")])
    output = capsys.readouterr().out

    assert exit_code == 1
    assert "read timed out" in output
    assert "owner/broken" in output

    with (tmp_path / "raw" / "download-status.csv").open(newline="", encoding="utf-8") as handle:
        rows = {row["dataset_name"]: row for row in csv.DictReader(handle)}
    assert rows["owner/broken"]["status"] == STATUS_FAILED
    assert rows["owner/broken"]["error_type"] == "ConnectionError"


# --- load hints ---------------------------------------------------------------

SHA_FLIGHT = "12f59eedda47052143417d72a04c142b9805e4f1"
SHA_STUDENT = "85a4fba73197d748e4cfd445a5e9c2ed35ca4a21"


def test_missing_hints_file_is_not_an_error(tmp_path: Path) -> None:
    assert load_hints(tmp_path / "absent.json").entries == {}


def test_hints_accepts_a_bare_string_for_data_files(tmp_path: Path) -> None:
    path = tmp_path / "hints.json"
    path.write_text(json.dumps({"owner/one": {"data_files": "only.csv"}}), encoding="utf-8")
    hint = load_hints(path).get("owner/one")
    assert hint is not None
    assert hint.data_files == ("only.csv",)
    assert hint.builder is None


def test_hints_reject_unknown_keys(tmp_path: Path) -> None:
    path = tmp_path / "hints.json"
    path.write_text(json.dumps({"owner/one": {"nope": 1}}), encoding="utf-8")
    with pytest.raises(HintsError, match="unknown keys"):
        load_hints(path)


def test_hints_reject_malformed_json(tmp_path: Path) -> None:
    path = tmp_path / "hints.json"
    path.write_text("{not json", encoding="utf-8")
    with pytest.raises(HintsError, match="not valid JSON"):
        load_hints(path)


def _capture_load_dataset(monkeypatch: pytest.MonkeyPatch) -> list[dict]:
    calls: list[dict] = []

    class FakeData:
        def save_to_disk(self, path: str) -> None:
            return None

    def fake_load_dataset(*args: object, **kwargs: object) -> FakeData:
        calls.append({"args": args, "kwargs": kwargs})
        return FakeData()

    module = types.ModuleType("datasets")
    module.load_dataset = fake_load_dataset  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "datasets", module)
    return calls


def test_flight_delay_hint_selects_the_csv_not_the_images(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Regression: a plain load produced 5 rows of PNG images instead of the table."""
    calls = _capture_load_dataset(monkeypatch)
    hints = Hints(
        entries={
            "avihayamor/US_flight-delay-2024": LoadHint(data_files=("flight_data_2024_sample.csv",))
        }
    )

    result = download_record(
        make_record(dataset_name="avihayamor/US_flight-delay-2024", dataset_revision=SHA_FLIGHT),
        tmp_path / "raw",
        make_loader(hints),
    )

    assert result.status == STATUS_DOWNLOADED
    assert calls[0]["args"] == ("avihayamor/US_flight-delay-2024",)
    assert calls[0]["kwargs"] == {
        "revision": SHA_FLIGHT,
        "data_files": "flight_data_2024_sample.csv",
    }


def test_student_performance_hint_forces_semicolon_delimiter(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Regression: comma sniffing collapsed the header into 1 column instead of 33."""
    calls = _capture_load_dataset(monkeypatch)
    hints = Hints(
        entries={
            "DElmazi/Student_Performance": LoadHint(
                builder="csv",
                delimiter=";",
                data_files=("student-mat.csv", "student-por.csv"),
            )
        }
    )

    result = download_record(
        make_record(dataset_name="DElmazi/Student_Performance", dataset_revision=SHA_STUDENT),
        tmp_path / "raw",
        make_loader(hints),
    )

    assert result.status == STATUS_DOWNLOADED
    assert calls[0]["args"] == ("csv",)
    assert calls[0]["kwargs"] == {
        "data_files": [
            f"hf://datasets/DElmazi/Student_Performance@{SHA_STUDENT}/student-mat.csv",
            f"hf://datasets/DElmazi/Student_Performance@{SHA_STUDENT}/student-por.csv",
        ],
        "delimiter": ";",
    }


def test_builder_hint_pins_to_the_registry_revision_not_a_hardcoded_one(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """The revision must come from the registry, so a re-pin cannot silently drift."""
    calls = _capture_load_dataset(monkeypatch)
    hints = Hints(entries={"owner/data": LoadHint(builder="csv", data_files=("a.csv",))})

    download_record(
        make_record(dataset_name="owner/data", dataset_revision=SHA_B),
        tmp_path / "raw",
        make_loader(hints),
    )

    assert calls[0]["kwargs"]["data_files"] == [f"hf://datasets/owner/data@{SHA_B}/a.csv"]


def test_datasets_without_hints_use_the_plain_repo_load(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls = _capture_load_dataset(monkeypatch)
    result = download_record(
        make_record(dataset_name="owner/plain"), tmp_path / "raw", make_loader(Hints())
    )
    assert result.status == STATUS_DOWNLOADED
    assert calls[0]["args"] == ("owner/plain",)
    assert calls[0]["kwargs"] == {"revision": SHA_A}


# --- the shipped pilot hints --------------------------------------------------


def test_shipped_hints_cover_the_two_mis_loading_datasets() -> None:
    project_root = Path(__file__).resolve().parents[1]
    hints = load_hints(project_root / "pilot" / "datasets" / "load_hints.json")

    flight = hints.get("avihayamor/US_flight-delay-2024")
    assert flight is not None
    assert flight.data_files == ("flight_data_2024_sample.csv",)
    assert flight.builder is None

    student = hints.get("DElmazi/Student_Performance")
    assert student is not None
    assert student.builder == "csv"
    assert student.delimiter == ";"
    assert student.data_files == ("student-mat.csv", "student-por.csv")


def test_shipped_hints_do_not_reference_a_stale_revision() -> None:
    """Hints name files only; the revision must always come from the registry."""
    project_root = Path(__file__).resolve().parents[1]
    raw = (project_root / "pilot" / "datasets" / "load_hints.json").read_text(encoding="utf-8")
    assert "hf://" not in raw
    assert "@" not in raw.replace("dhyann", "")


def test_registry_revisions_used_by_hints_are_the_recorded_ones() -> None:
    """Both hinted datasets must still be pinned to the SHAs the registry records."""
    project_root = Path(__file__).resolve().parents[1]
    records = {
        r.dataset_name: r
        for r in load_registry(project_root / "pilot" / "datasets" / "registry.csv")
    }
    assert records["avihayamor/US_flight-delay-2024"].revision == SHA_FLIGHT
    assert records["DElmazi/Student_Performance"].revision == SHA_STUDENT


# --- the real pilot registry --------------------------------------------------


def test_project_registry_has_twenty_huggingface_rows() -> None:
    """Guard the pilot data itself: 20 rows, all Hugging Face, all pinned to a SHA."""
    project_root = Path(__file__).resolve().parents[1]
    records = load_registry(project_root / "pilot" / "datasets" / "registry.csv")

    assert len(records) == 20
    assert all(record.is_huggingface for record in records)
    assert all(record.has_explicit_revision for record in records)
    assert all(record.revision == record.documentation_revision for record in records)
    assert len({record.dataset_name for record in records}) == 20
    assert len({record.domain for record in records}) >= 5
