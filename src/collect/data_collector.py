from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Iterable

from src.config import Settings


@dataclass
class DataCollector:
    """Fetch OHLCV data from external APIs and persist into the local database."""

    settings: Settings

    def run_daily(self, as_of: datetime | None = None) -> None:
        """Entry point for the scheduled daily job."""

        as_of = as_of or datetime.utcnow()
        tickers = self._tickers
        logging.info("Collecting latest bars for %d tickers on %s", len(tickers), as_of.date())
        # TODO: Implement API calls and database writes.
        for ticker in tickers:
            logging.debug("Placeholder ingestion for %s", ticker)

    def backfill(self, mode: str = "recent") -> None:
        """Perform an extended backfill based on requested mode."""

        logging.info("Backfill mode: %s", mode)
        # TODO: Implement historical fetch based on mode (all, N days, custom range, etc.).

    @property
    def _tickers(self) -> Iterable[str]:
        tickers = self.settings.get("datasource", "tickers", default=[])
        if not tickers:
            logging.warning("No tickers configured under [datasource].tickers")
        return tickers
