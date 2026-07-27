"""Local matter store for Australian matters.

Pure stdlib JSON store under ``~/.ailawfirm_australia/``. Supports a small
set of natural-language commands. ``handle`` never raises.
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

_STORE_PATH = Path(os.path.expanduser("~/.ailawfirm_australia/matters.json"))


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _load() -> Dict[str, Dict[str, Any]]:
    try:
        with open(_STORE_PATH, "r", encoding="utf-8") as fh:
            raw = json.load(fh)
        if isinstance(raw, dict):
            return raw
        return {}
    except (OSError, ValueError):
        return {}


def _save(data: Dict[str, Dict[str, Any]]) -> None:
    try:
        _STORE_PATH.parent.mkdir(parents=True, exist_ok=True)
        tmp = _STORE_PATH.with_suffix(".json.tmp")
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
        os.replace(tmp, _STORE_PATH)
    except OSError:
        pass


def _add_matter(name: str) -> Dict[str, Any]:
    name = (name or "").strip()
    if not name:
        return {
            "agent": "matter_agent",
            "status": "error",
            "action": "add",
            "summary": "matter name required",
        }
    data = _load()
    existing = data.get(name) or {}
    record = {
        "name": name,
        "note": existing.get("note", ""),
        "updated": _now_iso(),
    }
    data[name] = record
    _save(data)
    return {
        "agent": "matter_agent",
        "status": "ok",
        "action": "added",
        "matter": name,
        "updated": record["updated"],
        "summary": f"matter {name!r} recorded at {record['updated']}",
    }


def _list_matters() -> Dict[str, Any]:
    data = _load()
    names: List[str] = sorted(data.keys())
    return {
        "agent": "matter_agent",
        "status": "ok",
        "action": "list",
        "names": names,
        "count": len(names),
        "summary": ", ".join(names) if names else "no matters on file",
    }


def _status_of(name: str) -> Dict[str, Any]:
    name = (name or "").strip()
    data = _load()
    record = data.get(name)
    if not record:
        return {
            "agent": "matter_agent",
            "status": "not_found",
            "action": "lookup",
            "matter": name,
            "summary": f"no matter on file for {name!r}",
        }
    return {
        "agent": "matter_agent",
        "status": "ok",
        "action": "lookup",
        "matter": name,
        "updated": record.get("updated", ""),
        "note": record.get("note", ""),
        "summary": f"{name}: updated {record.get('updated', '')}",
    }


def handle(payload: str) -> Dict[str, Any]:
    """Dispatch a natural-language command for the matter store."""
    try:
        text = (payload or "").strip()
        lower = text.lower()

        if (
            lower.startswith("add matter ")
            or lower == "new matter"
            or lower.startswith("new matter ")
        ):
            if lower.startswith("add matter "):
                name = text[len("add matter ") :].strip()
            elif lower == "new matter":
                name = ""
            else:
                name = text[len("new matter ") :].strip()
            return _add_matter(name)

        if lower in ("list matters", "show matters", "my matters"):
            return _list_matters()

        if (
            lower.startswith("status of ")
            or lower.startswith("about ")
            or lower.startswith("matter ")
        ):
            if lower.startswith("status of "):
                name = text[len("status of ") :].strip()
            elif lower.startswith("about "):
                name = text[len("about ") :].strip()
            else:
                name = text[len("matter ") :].strip()
            return _status_of(name)

        return {
            "agent": "matter_agent",
            "status": "unknown_command",
            "received": text,
            "summary": (
                "supported commands: add matter <name>, "
                "new matter <name>, list matters, status of <name>"
            ),
        }
    except Exception as exc:
        return {
            "agent": "matter_agent",
            "status": "error",
            "summary": f"unable to process: {exc!s}",
        }


def handle_matter(query: str) -> dict:
    """Backward-compatible v0.1 entry point — delegates to handle()."""
    return handle(query)
