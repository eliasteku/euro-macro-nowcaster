"""Local JSON TTL cache for aligned macroeconomic panels."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd


@dataclass
class CachedPayload:
    """Container for cached panel data and provenance metadata."""

    panel: pd.DataFrame
    series_sources: dict[str, str]
    data_mode: str
    fetched_at: float


class MacroCache:
    """Disk-backed JSON TTL cache for the aligned monthly macro panel."""

    def __init__(self, cache_dir: Path, ttl_seconds: int = 21600) -> None:
        self.cache_dir = cache_dir
        self.ttl_seconds = ttl_seconds
        self.cache_file = self.cache_dir / "macro_panel.json"

    def is_valid(self) -> bool:
        """Return True if a fresh cache file exists within the configured TTL."""
        if not self.cache_file.exists():
            return False
        try:
            raw = json.loads(self.cache_file.read_text(encoding="utf-8"))
            fetched_at = float(raw["fetched_at"])
            return (time.time() - fetched_at) <= self.ttl_seconds
        except (OSError, ValueError, KeyError, json.JSONDecodeError):
            return False

    def load(self) -> CachedPayload | None:
        """Load cached DataFrame if present and not expired; returns None otherwise."""
        if not self.is_valid():
            return None
        try:
            raw: dict[str, Any] = json.loads(self.cache_file.read_text(encoding="utf-8"))
            panel_dict = raw["panel"]
            panel = pd.DataFrame(
                data=panel_dict["data"],
                index=pd.to_datetime(panel_dict["index"]),
                columns=panel_dict["columns"],
            )
            panel.index.name = "date"
            panel = panel.sort_index()
            return CachedPayload(
                panel=panel,
                series_sources=dict(raw["series_sources"]),
                data_mode=str(raw.get("data_mode", "live")),
                fetched_at=float(raw["fetched_at"]),
            )
        except (OSError, ValueError, KeyError, json.JSONDecodeError):
            return None

    def save(
        self,
        panel: pd.DataFrame,
        series_sources: dict[str, str],
        data_mode: str = "live",
    ) -> float:
        """Persist aligned panel and metadata to disk, returning the saved timestamp."""
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        now = time.time()
        serializable = panel.copy()
        serializable.index = serializable.index.strftime("%Y-%m-%d")
        payload = {
            "fetched_at": now,
            "data_mode": data_mode,
            "series_sources": series_sources,
            "panel": json.loads(serializable.to_json(orient="split")),
        }
        self.cache_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return now

    def clear(self) -> None:
        """Remove cached file if present."""
        if self.cache_file.exists():
            self.cache_file.unlink()
