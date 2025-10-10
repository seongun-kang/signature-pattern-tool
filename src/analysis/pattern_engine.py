from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Iterable, Optional, Tuple

import pandas as pd
from sqlalchemy import select

from src.config import Settings
from src.database.connection import get_session_factory
from src.database.models import OHLCVData

from .periods import DEFAULT_PERIODS, resolve_periods
from .indicators import calculate_indicators, get_indicator_summary
from .chart_patterns import analyze_patterns

# 고급 패턴 모듈 임포트
from .advanced_patterns import geometric_patterns
from .advanced_patterns import candlestick_patterns
from .advanced_patterns import smc_analysis
from .advanced_patterns import wyckoff_analysis
from .advanced_patterns import harmonic_patterns
from .advanced_patterns import elliott_wave
from .advanced_patterns import volume_profile
from .advanced_patterns import ichimoku
from .advanced_patterns.json_utils import convert_to_serializable


class PatternEngine:
    """Coordinate pattern analysis across tickers and time windows."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.session_factory = get_session_factory()

    def run(self, *, output_dir: Path | None = None) -> Path:
        tickers = list(self._tickers())
        if not tickers:
            raise RuntimeError("No tickers configured; nothing to analyse")

        output_dir = output_dir or Path(self.settings.get("output", "processed_dir", default="data/processed"))
        output_dir.mkdir(parents=True, exist_ok=True)

        # 타임프레임 목록
        timeframes = self.settings.get("datasource", "timeframes", default=["1D"])
        
        results: Dict[str, Dict[str, Dict[str, Dict[str, object]]]] = {}
        for ticker in tickers:
            logging.info("Analysing %s", ticker)
            results[ticker] = {}
            
            for timeframe in timeframes:
                logging.info("  Timeframe: %s", timeframe)
                periods = self._periods()
                results[ticker][timeframe] = {}
                
                for label, (start, end) in periods.items():
                    results[ticker][timeframe][label] = self._analyse_ticker_period(
                        ticker, timeframe, start, end
                    )

        latest_name = self.settings.get("output", "latest_filename", default="latest_analysis.json")
        output_path = output_dir / latest_name
        
        # JSON 직렬화 가능한 타입으로 변환
        serializable_results = convert_to_serializable(results)
        
        output_path.write_text(json.dumps(serializable_results, indent=2), encoding="utf-8")
        logging.info("Wrote analysis artefact to %s", output_path)
        return output_path

    def _analyse_ticker_period(
        self, 
        ticker: str, 
        timeframe: str,
        start: datetime | None, 
        end: datetime
    ) -> Dict[str, object]:
        """Analyze a single ticker + timeframe + time window."""

        window = f"{start.isoformat() if start else 'BEGINNING'} → {end.isoformat()}"
        logging.debug("Computing metrics for %s/%s (%s)", ticker, timeframe, window)

        # 데이터베이스에서 OHLCV 데이터 로드
        df = self._load_ohlcv_data(ticker, timeframe, start, end)
        
        if df.empty:
            logging.warning("No data found for %s/%s in period %s", ticker, timeframe, window)
            return {
                "window": window,
                "timeframe": timeframe,
                "data_available": False,
                "samples": 0,
                "message": "No data available for this period"
            }
        
        logging.debug("Loaded %d bars for %s/%s", len(df), ticker, timeframe)
        
        # 기술적 지표 계산
        try:
            df = calculate_indicators(df)
        except Exception as e:
            logging.error("Failed to calculate indicators for %s/%s: %s", ticker, timeframe, e)
            return {
                "window": window,
                "timeframe": timeframe,
                "data_available": True,
                "samples": len(df),
                "error": str(e)
            }
        
        # 지표 요약
        indicator_summary = get_indicator_summary(df)
        
        # 차트 패턴 분석
        try:
            pattern_analysis = analyze_patterns(df)
        except Exception as e:
            logging.error("Failed to analyze patterns for %s/%s: %s", ticker, timeframe, e)
            pattern_analysis = {"error": str(e)}
        
        # 고급 패턴 분석 추가
        advanced_analysis = {}
        
        try:
            # 기하학적 패턴
            advanced_analysis['geometric'] = geometric_patterns.analyze_all_geometric_patterns(df)
        except Exception as e:
            logging.warning(f"Failed to analyze geometric patterns: {e}")
            advanced_analysis['geometric'] = {"error": str(e)}
        
        try:
            # 캔들스틱 패턴
            advanced_analysis['candlestick'] = candlestick_patterns.analyze_all_candlestick_patterns(df)
        except Exception as e:
            logging.warning(f"Failed to analyze candlestick patterns: {e}")
            advanced_analysis['candlestick'] = {"error": str(e)}
        
        try:
            # SMC
            advanced_analysis['smc'] = smc_analysis.analyze_smc(df)
        except Exception as e:
            logging.warning(f"Failed to analyze SMC: {e}")
            advanced_analysis['smc'] = {"error": str(e)}
        
        try:
            # 위코프
            advanced_analysis['wyckoff'] = wyckoff_analysis.analyze_wyckoff(df)
        except Exception as e:
            logging.warning(f"Failed to analyze Wyckoff: {e}")
            advanced_analysis['wyckoff'] = {"error": str(e)}
        
        try:
            # 하모닉 패턴
            advanced_analysis['harmonic'] = harmonic_patterns.analyze_harmonic_patterns(df)
        except Exception as e:
            logging.warning(f"Failed to analyze harmonic patterns: {e}")
            advanced_analysis['harmonic'] = {"error": str(e)}
        
        try:
            # 엘리엇 파동
            advanced_analysis['elliott_wave'] = elliott_wave.analyze_elliott_wave(df)
        except Exception as e:
            logging.warning(f"Failed to analyze Elliott Wave: {e}")
            advanced_analysis['elliott_wave'] = {"error": str(e)}
        
        try:
            # 거래량 프로파일
            advanced_analysis['volume_profile'] = volume_profile.analyze_volume_profile(df)
        except Exception as e:
            logging.warning(f"Failed to analyze volume profile: {e}")
            advanced_analysis['volume_profile'] = {"error": str(e)}
        
        try:
            # 일목균형표
            advanced_analysis['ichimoku'] = ichimoku.analyze_ichimoku(df)
        except Exception as e:
            logging.warning(f"Failed to analyze Ichimoku: {e}")
            advanced_analysis['ichimoku'] = {"error": str(e)}
        
        return {
            "window": window,
            "timeframe": timeframe,
            "data_available": True,
            "samples": len(df),
            "indicators": indicator_summary,
            "patterns": pattern_analysis,
            "advanced_patterns": advanced_analysis,
            "price_change_pct": float((df['close'].iloc[-1] - df['close'].iloc[0]) / df['close'].iloc[0] * 100) if len(df) > 0 else 0,
        }
    
    def _load_ohlcv_data(
        self,
        ticker: str,
        timeframe: str,
        start: Optional[datetime],
        end: datetime
    ) -> pd.DataFrame:
        """데이터베이스에서 OHLCV 데이터를 로드합니다."""
        
        with self.session_factory() as session:
            query = select(OHLCVData).where(
                OHLCVData.ticker == ticker,
                OHLCVData.timeframe == timeframe,
                OHLCVData.timestamp <= end
            )
            
            if start:
                query = query.where(OHLCVData.timestamp >= start)
            
            query = query.order_by(OHLCVData.timestamp)
            
            result = session.execute(query)
            records = result.scalars().all()
            
            if not records:
                return pd.DataFrame()
            
            # DataFrame으로 변환
            data = []
            for record in records:
                data.append({
                    'timestamp': record.timestamp,
                    'open': record.open,
                    'high': record.high,
                    'low': record.low,
                    'close': record.close,
                    'volume': record.volume,
                    'vwap': record.vwap,
                    'transactions': record.transactions,
                })
            
            df = pd.DataFrame(data)
            df.set_index('timestamp', inplace=True)
            
            return df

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
