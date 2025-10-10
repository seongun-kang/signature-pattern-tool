from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict

try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover - fallback for Python <3.11
    import tomli as tomllib  # type: ignore


class SettingsError(RuntimeError):
    """Raised when the settings file cannot be loaded."""


@dataclass
class Settings:
    raw: Dict[str, Any]
    path: Path

    def get(self, *keys: str, default: Any = None) -> Any:
        """Retrieve nested values using dotted keys.

        Example: ``settings.get("datasource", "api_key")``.
        """

        node: Any = self.raw
        for key in keys:
            if not isinstance(node, dict) or key not in node:
                return default
            node = node[key]
        return node


def load_settings(path: str | Path | None = None) -> Settings:
    """Load settings from a TOML file and wrap them in a Settings object."""

    candidate = Path(path) if path else Path("configs") / "settings.toml"
    if not candidate.exists():
        example = Path("configs") / "settings.example.toml"
        raise SettingsError(
            f"Settings file not found at {candidate}. Copy {example} and populate with credentials."
        )

    try:
        data = tomllib.loads(candidate.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:  # type: ignore[attr-defined]
        raise SettingsError(f"Invalid TOML in {candidate}: {exc}") from exc

    return Settings(raw=data, path=candidate)
