from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Iterable, Tuple

from src.config import Settings

from .periods import DEFAULT_PERIODS, resolve_periods


class PatternEngine:
    """Coordinate pattern analysis across tickers and time windows."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def run(self, *, output_dir: Path | None = None) -> Path:
        tickers = list(self._tickers())
        if not tickers:
            raise RuntimeError("No tickers configured; nothing to analyse")

        output_dir = output_dir or Path(self.settings.get("output", "processed_dir", default="data/processed"))
        output_dir.mkdir(parents=True, exist_ok=True)

        results: Dict[str, Dict[str, Dict[str, object]]] = {}
        for ticker in tickers:
            logging.info("Analysing %s", ticker)
            periods = self._periods()
            results[ticker] = {}
            for label, (start, end) in periods.items():
                results[ticker][label] = self._analyse_ticker_period(ticker, start, end)

        latest_name = self.settings.get("output", "latest_filename", default="latest_analysis.json")
        output_path = output_dir / latest_name
        output_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
        logging.info("Wrote analysis artefact to %s", output_path)
        return output_path

    def _analyse_ticker_period(self, ticker: str, start: datetime | None, end: datetime) -> Dict[str, object]:
        """Placeholder analysis for a single ticker + time window."""

        window = f"{start.isoformat() if start else 'BEGINNING'} → {end.isoformat()}"
        logging.debug("Computing placeholder metrics for %s (%s)", ticker, window)

        # TODO: plug in actual indicator, pattern, and performance calculations.
        return {
            "window": window,
            "metrics": {
                "samples": 0,
                "notes": "Pending implementation",
            },
            "patterns": [],
        }

    def _periods(self) -> Dict[str, Tuple[datetime | None, datetime]]:
        configured = self.settings.get("analysis", "periods", default=DEFAULT_PERIODS)
        start_str = self.settings.get("datasource", "start_date", default="2019-01-01")
        try:
            available_start = datetime.fromisoformat(start_str)
        except ValueError:
            available_start = datetime.utcnow().replace(year=datetime.utcnow().year - 5)
        return resolve_periods(configured, available_start=available_start)

    def _tickers(self) -> Iterable[str]:
        tickers = self.settings.get("datasource", "tickers", default=[])
        return tickers
