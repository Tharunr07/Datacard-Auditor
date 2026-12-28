"""The offline demo runs the real pipeline, and the demo page shows exactly that result."""

from __future__ import annotations

import json

from datacard_auditor.demo import PAGE_DATA, main, run_demo


def test_demo_shows_every_verdict_from_real_checks() -> None:
    result = run_demo()
    assert result["status"] == "completed"
    assert result["rejected"] == []
    verdicts = {c["quote"]: c["verdict"] for c in result["claims"]}
    assert verdicts["There are no missing values."] == "CONTRADICTED"
    assert verdicts["`rentals` ranges from 0 to 200."] == "CONTRADICTED"
    assert set(result["summary"]["by_verdict"]) == {
        "CONFIRMED",
        "CONTRADICTED",
        "AMBIGUOUS",
        "CANNOT_VERIFY",
    }


def test_quotes_can_be_highlighted_in_the_documentation() -> None:
    result = run_demo()
    assert all(result["documentation"].count(c["quote"]) == 1 for c in result["claims"])


def test_demo_says_its_claims_are_scripted(capsys) -> None:
    assert run_demo()["scripted_extraction"] is True
    assert main([]) == 0
    assert "Claims are scripted" in capsys.readouterr().out


def test_page_data_matches_a_fresh_run() -> None:
    saved = json.loads(PAGE_DATA.read_text(encoding="utf-8"))
    assert saved == json.loads(json.dumps(run_demo())), (
        "run: python -m datacard_auditor.demo --write"
    )
