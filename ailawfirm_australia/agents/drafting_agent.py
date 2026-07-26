"""Australian pleading / interlocutory draft router.

Pure stdlib router that maps a free-text draft request to the appropriate
Australian court document type and points the caller at the
``draft-with-docx`` skill. No network, no foreign residue.
"""

from __future__ import annotations

from typing import Any, Dict


def handle(payload: str) -> Dict[str, Any]:
    """Route a draft request to an Australian document type.

    Returns a mapping with the keys ``agent``, ``status``, ``doc_type``,
    ``suggested_skill``, ``next_step`` and ``note``.
    """
    text = (payload or "").lower()

    if "originating application" in text:
        doc_type = "Originating Application"
    elif "statement of claim" in text:
        doc_type = "Statement of Claim"
    elif "defence" in text or "counterclaim" in text:
        doc_type = "Defence / Counterclaim"
    elif "affidavit" in text:
        doc_type = "Affidavit"
    elif "notice of motion" in text or "interlocutory" in text:
        doc_type = "Notice of Motion"
    elif "reply" in text:
        doc_type = "Reply"
    elif "concise statement" in text:
        doc_type = "Concise Statement (FCR 2011 r 20.04)"
    elif "outline of submissions" in text or "submissions" in text:
        doc_type = "Outline of Submissions"
    else:
        doc_type = "General document (confirm doc type)"

    return {
        "agent": "drafting_agent",
        "status": "ok",
        "doc_type": doc_type,
        "suggested_skill": "draft-with-docx",
        "next_step": (
            "Invoke draft-with-docx with the case folder; confirm the "
            "Federal Court Rules 2011 / applicable state UCPR and "
            "prescribed form."
        ),
        "note": (
            "Australian jurisdiction; verify the applicable court rules "
            "and prescribed form before filing."
        ),
    }


def handle_drafting(query: str) -> dict:
    """Backward-compatible v0.1 entry point — delegates to handle()."""
    return handle(query)
