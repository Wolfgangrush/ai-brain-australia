"""Configuration system for AI Brain — Australia.

Priority: env vars > config file (~/.aibrain-australia/config.json) > defaults.
"""

import json
import os
from pathlib import Path

DEFAULT_CONFIG_DIR = os.path.expanduser("~/.aibrain-australia")
DEFAULT_CALENDAR_DIR = os.path.join(DEFAULT_CONFIG_DIR, "calendars")
DEFAULT_AI_PROVIDER = "cloud"

# Local inference IS wired in this release: connect-local writes `ai_provider`
# into config.json, and brain/llm.py reads that file on every call to decide
# between local (Ollama) and cloud. EXPLICIT CONFIG BEATS AMBIENT ENVIRONMENT
# — see brain/llm.complete() and tests/test_local_provider.py.
LOCAL_TIER_IMPLEMENTED = True

# Defaults for the local (Ollama) tier. They are written into config.json by
# `init()` and read at inference time by brain/llm.complete() — never sourced
# from environment variables, so a stray export cannot redirect local traffic.
DEFAULT_OLLAMA_HOST = "http://localhost:11434"
DEFAULT_OLLAMA_MODEL = "qwen3:14b"
DEFAULT_TIMEZONE = "Australia/Sydney"


def _migrate_legacy_config_dir(new_dir):
    """Move a pre-2026-08-25 ``~/.ailawfirm-*`` directory to its ``~/.aibrain-*`` name.

    The package was renamed away from "ailawfirm" on 2026-08-25. Anyone already
    running an earlier build has their matters, config and audit log in the old
    directory. Renaming the code without moving the data would silently present
    them with an empty brain, so the move happens once, automatically, and only
    when the new location does not yet exist. If anything goes wrong the old
    directory is left exactly where it is and the new one is simply created
    empty — losing data is never an acceptable failure mode here.
    """
    from pathlib import Path

    new_dir = Path(new_dir)
    if new_dir.exists():
        return new_dir
    legacy = Path(str(new_dir).replace("/.aibrain-", "/.ailawfirm-"))
    if legacy != new_dir and legacy.is_dir():
        try:
            legacy.rename(new_dir)
            print(f"  [migrated] {legacy}  ->  {new_dir}")
        except OSError:
            return legacy
    return new_dir


class AIBrainAustraliaConfig:
    """Configuration manager for AI Brain — Australia."""

    def __init__(self, config_dir=None):
        self._config_dir = (
            Path(config_dir) if config_dir else Path(_migrate_legacy_config_dir(DEFAULT_CONFIG_DIR))
        )
        self._config_file = self._config_dir / "config.json"
        self._file_config = {}

        if self._config_file.exists():
            try:
                with open(self._config_file, "r") as f:
                    self._file_config = json.load(f)
            except (json.JSONDecodeError, OSError):
                self._file_config = {}

    @property
    def config_dir(self):
        return str(self._config_dir)

    @property
    def calendar_dir(self):
        env_val = os.environ.get("AIBRAIN_AUS_CALENDAR_DIR")
        if env_val:
            return env_val
        return self._file_config.get("calendar_dir", DEFAULT_CALENDAR_DIR)

    @property
    def ai_provider(self):
        """Resolve the ``ai_provider`` value at runtime.

        Resolution order: env override (``AIBRAIN_AUS_AI_PROVIDER``) →
        ``config.json`` → ``DEFAULT_AI_PROVIDER``. With ``LOCAL_TIER_IMPLEMENTED=True``
        this value determines WHERE inference runs (read fresh per call by
        ``brain/llm.complete()``). When set to ``"ollama"`` or ``"local"`` the
        cloud env-vars are ignored unless ``AIBRAIN_FORCE_CLOUD=1`` is also
        exported — see ``brain/llm.py`` and ``tests/test_local_provider.py``.
        """
        env_val = os.environ.get("AIBRAIN_AUS_AI_PROVIDER")
        if env_val:
            return env_val
        return self._file_config.get("ai_provider", DEFAULT_AI_PROVIDER)

    @property
    def ollama_host(self):
        return self._file_config.get("ollama_host", DEFAULT_OLLAMA_HOST)

    @property
    def ollama_model(self):
        return self._file_config.get("ollama_model", DEFAULT_OLLAMA_MODEL)

    @property
    def timezone(self):
        env_val = os.environ.get("AIBRAIN_AUS_TIMEZONE")
        if env_val:
            return env_val
        return self._file_config.get("timezone", DEFAULT_TIMEZONE)

    @property
    def cloud_warning_acknowledged(self):
        return self._file_config.get("cloud_warning_acknowledged", False)

    def init(self):
        """Create config directory and write default config.json."""
        self._config_dir.mkdir(parents=True, exist_ok=True)
        default_config = {
            "ai_provider": DEFAULT_AI_PROVIDER,
            "ollama_host": DEFAULT_OLLAMA_HOST,
            "ollama_model": DEFAULT_OLLAMA_MODEL,
            "timezone": DEFAULT_TIMEZONE,
            "calendar_dir": DEFAULT_CALENDAR_DIR,
            "cloud_warning_acknowledged": False,
        }
        if not self._config_file.exists():
            with open(self._config_file, "w") as f:
                json.dump(default_config, f, indent=2)
        return self._config_file
