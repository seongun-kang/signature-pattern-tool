from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Dict, Iterable, List, Optional

import pandas as pd
import requests
from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.dialects.postgresql import insert as pg_insert
from tenacity import retry, stop_after_attempt, wait_exponential

from src.config import Settings
from src.database.connection import get_session_factory
from src.database.models import OHLCVData


@dataclass
class DataCollector:
    """Fetch OHLCV data from external APIs and persist into the local database."""

    settings: Settings

    def __post_init__(self):
        """Initialize database session factory."""
        self.session_factory = get_session_factory()
        self.api_key = self.settings.get("datasource", "api_key")
        self.base_url = self.settings.get("datasource", "base_url", default="https://api.polygon.io")
        
        if not self.api_key or self.api_key == "YOUR_API_KEY_HERE":
            raise ValueError("Polygon.io API key not configured in settings.toml")

    def run_daily(self, as_of: datetime | None = None) -> None:
        """Entry point for the scheduled daily job."""
        as_of = as_of or datetime.utcnow()
        tickers = list(self._tickers)
        timeframes = self._timeframes
        
        logging.info("Collecting latest bars for %d tickers, %d timeframes on %s", 
                     len(tickers), len(timeframes), as_of.date())
        
        # 최근 7일치 데이터 수집 (누락된 데이터 보완)
        end_date = as_of
        start_date = end_date - timedelta(days=7)
        
        for ticker in tickers:
            for timeframe in timeframes:
                try:
                    logging.info("Fetching %s data for %s", timeframe, ticker)
                    self._fetch_and_store(ticker, timeframe, start_date, end_date)
                    time.sleep(15)  # Rate limiting: 분당 5개 요청 = 12초, 여유있게 15초
                except Exception as e:
                    logging.error("Failed to fetch %s/%s: %s", ticker, timeframe, e)

    def backfill(self, mode: str = "recent", custom_start: Optional[datetime] = None) -> None:
        """Perform an extended backfill based on requested mode."""
        logging.info("Backfill mode: %s", mode)
        
        end_date = datetime.utcnow()
        
        # 시작 날짜 결정
        if mode == "all" or custom_start:
            start_date_str = self.settings.get("datasource", "start_date", default="2019-01-01")
            start_date = custom_start or datetime.fromisoformat(start_date_str)
        elif mode == "recent":
            start_date = end_date - timedelta(days=90)  # 최근 3개월
        elif mode == "1year":
            start_date = end_date - timedelta(days=365)
        else:
            logging.warning("Unknown mode '%s', defaulting to 'recent'", mode)
            start_date = end_date - timedelta(days=90)
        
        tickers = list(self._tickers)
        timeframes = self._timeframes
        
        logging.info("Backfilling %d tickers, %d timeframes from %s to %s", 
                     len(tickers), len(timeframes), start_date.date(), end_date.date())
        
        for ticker in tickers:
            for timeframe in timeframes:
                try:
                    logging.info("Backfilling %s data for %s", timeframe, ticker)
                    self._fetch_and_store(ticker, timeframe, start_date, end_date)
                    time.sleep(15)  # Rate limiting: Polygon 무료 티어는 분당 5개 요청
                except Exception as e:
                    logging.error("Failed to backfill %s/%s: %s", ticker, timeframe, e)

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=15, max=60),
        reraise=True
    )
    def _fetch_and_store(
        self, 
        ticker: str, 
        timeframe: str, 
        start_date: datetime, 
        end_date: datetime
    ) -> None:
        """Fetch data from Polygon.io and store in database."""
        
        # Polygon API 파라미터 변환
        multiplier, timespan = self._parse_timeframe(timeframe)
        
        # API 엔드포인트
        url = f"{self.base_url}/v2/aggs/ticker/{ticker}/range/{multiplier}/{timespan}/{start_date.strftime('%Y-%m-%d')}/{end_date.strftime('%Y-%m-%d')}"
        
        params = {
            "apiKey": self.api_key,
            "adjusted": "true",
            "sort": "asc",
            "limit": 50000
        }
        
        logging.debug("Requesting: %s", url)
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()
        
        data = response.json()
        
        # DELAYED는 무료 티어에서 정상 (15-20분 지연 데이터)
        status = data.get("status")
        if status not in ("OK", "DELAYED"):
            logging.warning("API returned non-OK status for %s/%s: %s", 
                          ticker, timeframe, status)
            return
        
        if status == "DELAYED":
            logging.debug("Receiving delayed data for %s/%s (free tier)", ticker, timeframe)
        
        results = data.get("results", [])
        if not results:
            logging.info("No data returned for %s/%s", ticker, timeframe)
            return
        
        logging.info("Fetched %d bars for %s/%s", len(results), ticker, timeframe)
        
        # 데이터베이스에 저장
        self._store_bars(ticker, timeframe, results)

    def _store_bars(self, ticker: str, timeframe: str, bars: List[Dict]) -> None:
        """Store OHLCV bars in database using upsert logic."""
        
        if not bars:
            return
        
        records = []
        for bar in bars:
            # Polygon의 타임스탬프는 밀리초 단위
            timestamp = datetime.fromtimestamp(bar["t"] / 1000.0)
            
            record = {
                "ticker": ticker,
                "timeframe": timeframe,
                "timestamp": timestamp,
                "open": bar["o"],
                "high": bar["h"],
                "low": bar["l"],
                "close": bar["c"],
                "volume": bar["v"],
                "transactions": bar.get("n"),
                "vwap": bar.get("vw"),
                "created_at": datetime.utcnow()
            }
            records.append(record)
        
        # 데이터베이스에 upsert
        backend = self.settings.get("database", "backend", default="sqlite")
        
        with self.session_factory() as session:
            if backend == "sqlite":
                # SQLite upsert
                stmt = sqlite_insert(OHLCVData).values(records)
                stmt = stmt.on_conflict_do_update(
                    index_elements=["ticker", "timeframe", "timestamp"],
                    set_={
                        "open": stmt.excluded.open,
                        "high": stmt.excluded.high,
                        "low": stmt.excluded.low,
                        "close": stmt.excluded.close,
                        "volume": stmt.excluded.volume,
                        "transactions": stmt.excluded.transactions,
                        "vwap": stmt.excluded.vwap,
                        "created_at": stmt.excluded.created_at,
                    }
                )
            else:
                # PostgreSQL/TimescaleDB upsert
                stmt = pg_insert(OHLCVData).values(records)
                stmt = stmt.on_conflict_do_update(
                    index_elements=["ticker", "timeframe", "timestamp"],
                    set_={
                        "open": stmt.excluded.open,
                        "high": stmt.excluded.high,
                        "low": stmt.excluded.low,
                        "close": stmt.excluded.close,
                        "volume": stmt.excluded.volume,
                        "transactions": stmt.excluded.transactions,
                        "vwap": stmt.excluded.vwap,
                        "created_at": stmt.excluded.created_at,
                    }
                )
            
            session.execute(stmt)
            session.commit()
            logging.info("Stored %d bars for %s/%s", len(records), ticker, timeframe)

    def _parse_timeframe(self, timeframe: str) -> tuple[int, str]:
        """
        Parse timeframe string to Polygon API parameters.
        
        Examples:
            "1m" -> (1, "minute")
            "10m" -> (10, "minute")
            "1h" -> (1, "hour")
            "1D" -> (1, "day")
            "1W" -> (1, "week")
        """
        timeframe = timeframe.strip()
        
        # 숫자 부분과 단위 부분 분리
        multiplier = ""
        unit = ""
        
        for char in timeframe:
            if char.isdigit():
                multiplier += char
            else:
                unit += char
        
        multiplier = int(multiplier) if multiplier else 1
        unit = unit.lower()
        
        # Polygon API timespan 매핑
        timespan_map = {
            "m": "minute",
            "min": "minute",
            "h": "hour",
            "hr": "hour",
            "hour": "hour",
            "d": "day",
            "day": "day",
            "w": "week",
            "week": "week",
            "mo": "month",
            "month": "month",
        }
        
        timespan = timespan_map.get(unit)
        if not timespan:
            raise ValueError(f"Unknown timeframe unit: {unit}")
        
        return multiplier, timespan

    @property
    def _tickers(self) -> Iterable[str]:
        tickers = self.settings.get("datasource", "tickers", default=[])
        if not tickers:
            logging.warning("No tickers configured under [datasource].tickers")
        return tickers

    @property
    def _timeframes(self) -> List[str]:
        timeframes = self.settings.get("datasource", "timeframes", default=["1D"])
        if not timeframes:
            logging.warning("No timeframes configured, defaulting to ['1D']")
            timeframes = ["1D"]
        return timeframes
