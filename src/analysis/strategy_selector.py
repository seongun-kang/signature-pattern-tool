"""
전략 자동 선택 시스템.

각 티커와 타임프레임별로 최적의 전략을 선택합니다.
"""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

import pandas as pd
from sqlalchemy import select

from src.config import Settings
from src.database.connection import get_session_factory
from src.database.models import OHLCVData, BacktestResult

from .indicators import calculate_indicators
from .strategy_library import get_strategy, list_strategies
from .backtest_engine import BacktestEngine


@dataclass
class StrategyScore:
    """전략 점수"""
    strategy_name: str
    ticker: str
    timeframe: str
    score: float
    win_rate: float
    profit_factor: float
    sharpe_ratio: float
    total_return_pct: float
    total_trades: int
    confidence: float  # 신뢰도 (0-1)


class StrategySelector:
    """전략 자동 선택기"""
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self.session_factory = get_session_factory()
        self.backtest_engine = BacktestEngine(
            initial_capital=10000.0,
            commission=0.001,
            slippage=0.0005
        )
    
    def select_best_strategies(
        self,
        tickers: Optional[List[str]] = None,
        timeframes: Optional[List[str]] = None,
        min_trades: int = 5,
        lookback_days: int = 90
    ) -> Dict[str, Dict[str, StrategyScore]]:
        """
        각 티커와 타임프레임별로 최적의 전략을 선택합니다.
        
        Args:
            tickers: 분석할 티커 목록 (None이면 설정 파일에서 로드)
            timeframes: 분석할 타임프레임 목록 (None이면 설정 파일에서 로드)
            min_trades: 최소 거래 횟수 (이보다 적으면 신뢰도 낮음)
            lookback_days: 백테스트 기간 (일)
            
        Returns:
            {ticker: {timeframe: StrategyScore}} 형태의 딕셔너리
        """
        if tickers is None:
            tickers = self.settings.get("datasource", "tickers", default=[])
        
        if timeframes is None:
            timeframes = self.settings.get("datasource", "timeframes", default=["1D"])
        
        logging.info("Selecting best strategies for %d tickers, %d timeframes", 
                    len(tickers), len(timeframes))
        
        result = {}
        
        for ticker in tickers:
            logging.info("Processing ticker: %s", ticker)
            result[ticker] = {}
            
            for timeframe in timeframes:
                logging.info("  Timeframe: %s", timeframe)
                
                try:
                    best_strategy = self._select_best_for_ticker_timeframe(
                        ticker, timeframe, min_trades, lookback_days
                    )
                    
                    if best_strategy:
                        result[ticker][timeframe] = best_strategy
                        logging.info("    Best: %s (score: %.2f, win rate: %.2f%%)",
                                   best_strategy.strategy_name,
                                   best_strategy.score,
                                   best_strategy.win_rate)
                    else:
                        logging.warning("    No suitable strategy found")
                        
                except Exception as e:
                    logging.error("    Failed to select strategy: %s", e)
        
        return result
    
    def _select_best_for_ticker_timeframe(
        self,
        ticker: str,
        timeframe: str,
        min_trades: int,
        lookback_days: int
    ) -> Optional[StrategyScore]:
        """특정 티커와 타임프레임에 대한 최적 전략 선택"""
        
        # 데이터 로드
        df = self._load_data(ticker, timeframe, lookback_days)
        
        if df.empty or len(df) < 50:
            logging.warning("Insufficient data for %s/%s", ticker, timeframe)
            return None
        
        # 지표 계산
        df = calculate_indicators(df)
        
        # 모든 전략 백테스트
        strategies_to_test = list_strategies()
        scores = []
        
        for strategy_name in strategies_to_test:
            try:
                strategy = get_strategy(strategy_name)
                result = self.backtest_engine.run(strategy, df, ticker, timeframe)
                
                # 데이터베이스에 저장
                self._save_backtest_result(result)
                
                # 점수 계산
                score_obj = self._calculate_score(result, min_trades)
                if score_obj:
                    scores.append(score_obj)
                    
            except Exception as e:
                logging.error("Failed to backtest %s: %s", strategy_name, e)
        
        # 점수가 가장 높은 전략 선택
        if not scores:
            return None
        
        best = max(scores, key=lambda s: s.score)
        return best
    
    def _calculate_score(
        self,
        backtest_result,
        min_trades: int
    ) -> Optional[StrategyScore]:
        """백테스트 결과로부터 전략 점수를 계산합니다."""
        
        if backtest_result.total_trades == 0:
            return None
        
        # 신뢰도 계산 (거래 횟수 기반)
        confidence = min(backtest_result.total_trades / min_trades, 1.0)
        
        # 복합 점수 계산
        # 승률 40% + Profit Factor 30% + Sharpe Ratio 20% + 최근 성과 10%
        
        # 승률 점수 (0-100)
        win_rate_score = backtest_result.win_rate
        
        # Profit Factor 점수 (0-100, 3.0이 만점)
        pf_score = min(backtest_result.profit_factor / 3.0, 1.0) * 100
        
        # Sharpe Ratio 점수 (0-100, 2.0이 만점)
        sharpe_score = min(abs(backtest_result.sharpe_ratio) / 2.0, 1.0) * 100
        
        # 총 수익률 점수 (0-100, 50%가 만점)
        return_score = min(backtest_result.total_return_pct / 50.0, 1.0) * 100
        
        # 가중 평균 점수
        composite_score = (
            win_rate_score * 0.40 +
            pf_score * 0.30 +
            sharpe_ratio * 0.20 +
            return_score * 0.10
        ) * confidence  # 신뢰도로 조정
        
        return StrategyScore(
            strategy_name=backtest_result.strategy_name,
            ticker=backtest_result.ticker,
            timeframe=backtest_result.timeframe,
            score=composite_score,
            win_rate=backtest_result.win_rate,
            profit_factor=backtest_result.profit_factor,
            sharpe_ratio=backtest_result.sharpe_ratio,
            total_return_pct=backtest_result.total_return_pct,
            total_trades=backtest_result.total_trades,
            confidence=confidence
        )
    
    def _load_data(
        self,
        ticker: str,
        timeframe: str,
        lookback_days: int
    ) -> pd.DataFrame:
        """데이터베이스에서 데이터 로드"""
        
        end_date = datetime.utcnow()
        start_date = end_date - pd.Timedelta(days=lookback_days)
        
        with self.session_factory() as session:
            query = select(OHLCVData).where(
                OHLCVData.ticker == ticker,
                OHLCVData.timeframe == timeframe,
                OHLCVData.timestamp >= start_date,
                OHLCVData.timestamp <= end_date
            ).order_by(OHLCVData.timestamp)
            
            result = session.execute(query)
            records = result.scalars().all()
            
            if not records:
                return pd.DataFrame()
            
            data = []
            for record in records:
                data.append({
                    'timestamp': record.timestamp,
                    'open': record.open,
                    'high': record.high,
                    'low': record.low,
                    'close': record.close,
                    'volume': record.volume,
                })
            
            df = pd.DataFrame(data)
            df.set_index('timestamp', inplace=True)
            
            return df
    
    def _save_backtest_result(self, result):
        """백테스트 결과를 데이터베이스에 저장"""
        
        with self.session_factory() as session:
            # 기존 결과 삭제 (같은 전략, 티커, 타임프레임)
            session.query(BacktestResult).filter(
                BacktestResult.strategy_name == result.strategy_name,
                BacktestResult.ticker == result.ticker,
                BacktestResult.timeframe == result.timeframe
            ).delete()
            
            # 새 결과 저장
            db_result = BacktestResult(
                strategy_name=result.strategy_name,
                ticker=result.ticker,
                timeframe=result.timeframe,
                start_date=result.start_date,
                end_date=result.end_date,
                total_trades=result.total_trades,
                winning_trades=result.winning_trades,
                losing_trades=result.losing_trades,
                win_rate=result.win_rate,
                total_profit=result.total_profit,
                total_loss=result.total_loss,
                net_profit=result.net_profit,
                profit_factor=result.profit_factor,
                avg_profit=result.avg_profit,
                avg_loss=result.avg_loss,
                avg_profit_loss=result.avg_profit_loss,
                max_drawdown=result.max_drawdown,
                max_drawdown_pct=result.max_drawdown_pct,
                sharpe_ratio=result.sharpe_ratio,
                total_return_pct=result.total_return_pct,
                avg_holding_period_hours=result.avg_holding_period_hours
            )
            
            session.add(db_result)
            session.commit()
    
    def export_to_json(
        self,
        strategy_scores: Dict[str, Dict[str, StrategyScore]],
        output_path: Path
    ):
        """전략 선택 결과를 JSON으로 저장"""
        
        result = {}
        
        for ticker, timeframes in strategy_scores.items():
            result[ticker] = {}
            for timeframe, score in timeframes.items():
                result[ticker][timeframe] = {
                    'strategy': score.strategy_name,
                    'score': score.score,
                    'win_rate': score.win_rate,
                    'profit_factor': score.profit_factor,
                    'sharpe_ratio': score.sharpe_ratio,
                    'total_return_pct': score.total_return_pct,
                    'total_trades': score.total_trades,
                    'confidence': score.confidence,
                    'last_updated': datetime.utcnow().isoformat()
                }
        
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(result, indent=2), encoding='utf-8')
        
        logging.info("Strategy selection results saved to %s", output_path)


def run_strategy_selection(settings: Settings) -> Dict:
    """전략 선택을 실행하고 결과를 반환합니다."""
    
    selector = StrategySelector(settings)
    
    # 전략 선택
    best_strategies = selector.select_best_strategies()
    
    # JSON으로 저장
    output_dir = Path(settings.get("output", "processed_dir", default="data/processed"))
    output_path = output_dir / "best_strategies.json"
    selector.export_to_json(best_strategies, output_path)
    
    return best_strategies

