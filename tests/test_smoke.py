from datacard_auditor import __version__


def test_version_is_semver() -> None:
    major, minor, patch = __version__.split(".")
    assert major.isdigit()
    assert minor.isdigit()
    assert patch.isdigit()
