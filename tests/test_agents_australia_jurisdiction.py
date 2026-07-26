"""
Acceptance test (TDD) — Australia deadline_agent (the only stub; drafting+matter work).

Honest multi-jurisdiction design: contract/tort 6y is the general Australian rule
but land/PI/defamation vary by state/territory, so every answer carries the
"varies by state/territory · verify the applicable Limitation Act" caveat.
NO foreign residue (India / Singapore / UK / USA).
"""

import re

import pytest

from ailawfirm_australia.agents import deadline_agent

FOREIGN_RESIDUE = re.compile(
    r"\b1963\b|CrPC|BNSS|\bSLP\b|\b482\b|indian-|ailawfirm[-_]india|"
    r"Limitation Act 1959|Limitation Act 1980|ROC 2021|\bSGHC\b|ailawfirm[_-]singapore|"
    r"\bCPR\b|ailawfirm[_-]uk|\bUCC\b|\bFRCP\b|ailawfirm[_-]usa",
    re.I,
)


def _flat(d: dict) -> str:
    return " ".join(str(v) for v in d.values())


class TestDeadlineAustralia:
    def test_contract_six_years(self):
        b = _flat(deadline_agent.handle("breach of contract claim")).lower()
        assert "6 year" in b
        assert "state" in b or "territory" in b

    def test_tort_six_years(self):
        b = _flat(deadline_agent.handle("tort negligence property damage")).lower()
        assert "6 year" in b

    def test_personal_injury_three_years(self):
        b = _flat(deadline_agent.handle("personal injury claim after an accident")).lower()
        assert "3 year" in b

    def test_defamation_one_year(self):
        b = _flat(deadline_agent.handle("defamation libel claim")).lower()
        assert "1 year" in b or "one year" in b

    def test_recovery_of_land(self):
        b = _flat(deadline_agent.handle("action to recover land")).lower()
        assert "12" in b

    def test_varies_caveat(self):
        b = _flat(deadline_agent.handle("contract claim")).lower()
        assert "varies" in b or "verify" in b

    def test_shape_keys(self):
        r = deadline_agent.handle("contract claim")
        for k in ("agent", "category", "period"):
            assert k in r

    def test_no_foreign_residue(self):
        for q in ["contract", "personal injury", "defamation", "recover land"]:
            assert not FOREIGN_RESIDUE.search(_flat(deadline_agent.handle(q))), q
