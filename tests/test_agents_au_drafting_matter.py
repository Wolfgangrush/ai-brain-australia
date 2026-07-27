"""
Acceptance tests (TDD) — Australia drafting_agent + matter_agent (both were stubs).

drafting_agent: Australian pleading/interlocutory doc-type router (originating
application, statement of claim, defence, notice of motion, affidavit, concise
statement) pointing at draft-with-docx. matter_agent: local store under
~/.ailawfirm_australia. NO foreign residue.
"""

import inspect
import re

from ailawfirm_australia.agents import drafting_agent, matter_agent

FOREIGN_RESIDUE = re.compile(
    r"\b1963\b|CrPC|BNSS|\bSLP\b|\b482\b|\bwrit\b|indian-|ailawfirm[-_]india|"
    r"Limitation Act 1959|Limitation Act 1980|ROC 2021|\bSGHC\b|ailawfirm[_-]singapore|"
    r"\bFRCP\b|\bUCC\b|ailawfirm[_-]usa|ailawfirm[_-]uk|\bDIFC\b|ailawfirm[_-]dubai",
    re.I,
)


def _flat(d: dict) -> str:
    return " ".join(str(v) for v in d.values())


class TestDraftingAustralia:
    def test_statement_of_claim(self):
        r = drafting_agent.handle("draft a statement of claim")
        assert "statement of claim" in r.get("doc_type", "").lower()
        assert "draft-with-docx" in _flat(r).lower()

    def test_originating_application(self):
        r = drafting_agent.handle("draft an originating application")
        assert "originating application" in r.get("doc_type", "").lower()

    def test_defence(self):
        r = drafting_agent.handle("draft a defence and counterclaim")
        assert "defence" in r.get("doc_type", "").lower()

    def test_affidavit(self):
        r = drafting_agent.handle("draft an affidavit in reply")
        assert "affidavit" in r.get("doc_type", "").lower()

    def test_shape_keys(self):
        r = drafting_agent.handle("draft a notice of motion")
        assert "doc_type" in r and "suggested_skill" in r

    def test_not_a_stub(self):
        out = _flat(drafting_agent.handle("draft a statement of claim")).lower()
        assert "stub" not in out and "v0.2" not in out and "planned for v0.2" not in out

    def test_no_foreign_residue(self):
        for q in [
            "draft a statement of claim",
            "draft a writ petition",
            "draft an SLP",
            "draft a complaint under FRCP",
        ]:
            assert not FOREIGN_RESIDUE.search(_flat(drafting_agent.handle(q))), q


class TestMatterAustralia:
    def test_store_path_is_australia(self):
        src = inspect.getsource(matter_agent)
        assert ".ailawfirm_australia" in src
        assert ".ailawfirm-india" not in src and ".ailawfirm_singapore" not in src

    def test_add_then_list_roundtrip(self, tmp_path, monkeypatch):
        store = tmp_path / "matters.json"
        monkeypatch.setattr(matter_agent, "_STORE_PATH", store, raising=False)
        matter_agent.handle("add matter Commonwealth v Smith")
        assert "Smith" in _flat(matter_agent.handle("list matters"))

    def test_shape_keys(self):
        assert matter_agent.handle("list matters").get("agent") == "matter_agent"

    def test_not_a_stub(self):
        out = _flat(matter_agent.handle("list matters")).lower()
        assert "stub" not in out and "planned for v0.2" not in out

    def test_no_foreign_residue(self):
        for q in ["add matter ABC", "list matters", "status of XYZ"]:
            assert not FOREIGN_RESIDUE.search(_flat(matter_agent.handle(q))), q
