"""
백테스팅 엔진.

전략을 과거 데이터에 적용하여 성과를 측정합니다.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

from .strategy_library import Strategy, Signal


@dataclass
class Trade:
    """개별 거래 기록"""
    entry_time: pd.Timestamp
    entry_price: float
    exit_time: Optional[pd.Timestamp] = None
    exit_price: Optional[float] = None
    position_type: str = 'long'  # 'long' 또는 'short'
    quantity: float = 1.0
    entry_reason: str = ''
    exit_reason: str = ''
    
    @property
    def profit_loss(self) -> Optional[float]:
        """손익 계산"""
        if self.exit_price is None:
            return None
        
        if self.position_type == 'long':
            return (self.exit_price - self.entry_price) * self.quantity
        else:  # short
            return (self.entry_price - self.exit_price) * self.quantity
    
    @property
    def profit_loss_pct(self) -> Optional[float]:
        """손익률 계산 (%)"""
        if self.exit_price is None:
            return None
        
        if self.position_type == 'long':
            return (self.exit_price - self.entry_price) / self.entry_price * 100
        else:  # short
            return (self.entry_price - self.exit_price) / self.entry_price * 100
    
    @property
    def is_closed(self) -> bool:
        """거래가 종료되었는지"""
        return self.exit_price is not None


@dataclass
class BacktestResult:
    """백테스트 결과"""
    strategy_name: str
    ticker: str
    timeframe: str
    start_date: datetime
    end_date: datetime
    trades: List[Trade] = field(default_factory=list)
    
    # 성과 메트릭
    total_trades: int = 0
    winning_trades: int = 0
    losing_trades: int = 0
    win_rate: float = 0.0
    
    total_profit: float = 0.0
    total_loss: float = 0.0
    net_profit: float = 0.0
    profit_factor: float = 0.0
    
    avg_profit: float = 0.0
    avg_loss: float = 0.0
    avg_profit_loss: float = 0.0
    
    max_drawdown: float = 0.0
    max_drawdown_pct: float = 0.0
    
    sharpe_ratio: float = 0.0
    total_return_pct: float = 0.0
    
    avg_holding_period_hours: float = 0.0
    
    def calculate_metrics(self, initial_capital: float = 10000.0):
        """성과 메트릭을 계산합니다."""
        closed_trades = [t for t in self.trades if t.is_closed]
        
        if not closed_trades:
            logging.warning("No closed trades to calculate metrics")
            return
        
        self.total_trades = len(closed_trades)
        
        # 손익 계산
        profits = []
        losses = []
        
        for trade in closed_trades:
            pl = trade.profit_loss_pct
            if pl > 0:
                self.winning_trades += 1
                profits.append(pl)
            elif pl < 0:
                self.losing_trades += 1
                losses.append(abs(pl))
        
        # 승률
        self.win_rate = self.winning_trades / self.total_trades * 100 if self.total_trades > 0 else 0
        
        # 평균 손익
        self.avg_profit = np.mean(profits) if profits else 0
        self.avg_loss = np.mean(losses) if losses else 0
        self.avg_profit_loss = np.mean([t.profit_loss_pct for t in closed_trades])
        
        # 총 손익
        self.total_profit = sum(profits)
        self.total_loss = sum(losses)
        self.net_profit = self.total_profit - self.total_loss
        
        # Profit Factor
        self.profit_factor = self.total_profit / self.total_loss if self.total_loss > 0 else 0
        
        # 총 수익률
        self.total_return_pct = self.net_profit
        
        # Maximum Drawdown 계산
        self._calculate_drawdown(initial_capital)
        
        # Sharpe Ratio 계산
        self._calculate_sharpe_ratio()
        
        # 평균 보유 기간
        holding_periods = []
        for trade in closed_trades:
            if trade.exit_time:
                hours = (trade.exit_time - trade.entry_time).total_seconds() / 3600
                holding_periods.append(hours)
        
        self.avg_holding_period_hours = np.mean(holding_periods) if holding_periods else 0
    
    def _calculate_drawdown(self, initial_capital: float):
        """최대 낙폭 계산"""
        if not self.trades:
            return
        
        capital = initial_capital
        peak = capital
        max_dd = 0
        max_dd_pct = 0
        
        for trade in self.trades:
            if trade.is_closed:
                # 거래 후 자본 업데이트
                pl_amount = (trade.profit_loss_pct / 100) * capital
                capital += pl_amount
                
                # 피크 업데이트
                if capital > peak:
                    peak = capital
                
                # Drawdown 계산
                dd = peak - capital
                dd_pct = (dd / peak * 100) if peak > 0 else 0
                
                if dd > max_dd:
                    max_dd = dd
                if dd_pct > max_dd_pct:
                    max_dd_pct = dd_pct
        
        self.max_drawdown = max_dd
        self.max_drawdown_pct = max_dd_pct
    
    def _calculate_sharpe_ratio(self):
        """Sharpe Ratio 계산 (연율화)"""
        if not self.trades:
            return
        
        returns = [t.profit_loss_pct for t in self.trades if t.is_closed]
        
        if len(returns) < 2:
            self.sharpe_ratio = 0
            return
        
        mean_return = np.mean(returns)
        std_return = np.std(returns)
        
        if std_return == 0:
            self.sharpe_ratio = 0
            return
        
        # 연율화 (거래 빈도 고려)
        # 간단하게 sqrt(252)를 사용 (일봉 기준)
        self.sharpe_ratio = (mean_return / std_return) * np.sqrt(252)
    
    def to_dict(self) -> Dict:
        """딕셔너리로 변환"""
        return {
            'strategy_name': self.strategy_name,
            'ticker': self.ticker,
            'timeframe': self.timeframe,
            'start_date': self.start_date.isoformat() if self.start_date else None,
            'end_date': self.end_date.isoformat() if self.end_date else None,
            'total_trades': self.total_trades,
            'winning_trades': self.winning_trades,
            'losing_trades': self.losing_trades,
            'win_rate': self.win_rate,
            'total_profit': self.total_profit,
            'total_loss': self.total_loss,
            'net_profit': self.net_profit,
            'profit_factor': self.profit_factor,
            'avg_profit': self.avg_profit,
            'avg_loss': self.avg_loss,
            'avg_profit_loss': self.avg_profit_loss,
            'max_drawdown': self.max_drawdown,
            'max_drawdown_pct': self.max_drawdown_pct,
            'sharpe_ratio': self.sharpe_ratio,
            'total_return_pct': self.total_return_pct,
            'avg_holding_period_hours': self.avg_holding_period_hours,
        }


class BacktestEngine:
    """백테스팅 엔진"""
    
    def __init__(
        self,
        initial_capital: float = 10000.0,
        commission: float = 0.001,  # 0.1% 수수료
        slippage: float = 0.0005,   # 0.05% 슬리피지
    ):
        self.initial_capital = initial_capital
        self.commission = commission
        self.slippage = slippage
    
    def run(
        self,
        strategy: Strategy,
        df: pd.DataFrame,
        ticker: str,
        timeframe: str
    ) -> BacktestResult:
        """
        전략을 백테스트합니다.
        
        Args:
            strategy: 테스트할 전략
            df: 지표가 계산된 OHLCV 데이터
            ticker: 티커 심볼
            timeframe: 타임프레임
            
        Returns:
            백테스트 결과
        """
        logging.info("Running backtest for %s on %s/%s", strategy.name, ticker, timeframe)
        
        if df.empty:
            logging.warning("Empty dataframe provided for backtest")
            return BacktestResult(
                strategy_name=strategy.name,
                ticker=ticker,
                timeframe=timeframe,
                start_date=datetime.utcnow(),
                end_date=datetime.utcnow()
            )
        
        # 시그널 생성
        signals = strategy.generate_signals(df)
        logging.debug("Generated %d signals", len(signals))
        
        # 거래 시뮬레이션
        result = BacktestResult(
            strategy_name=strategy.name,
            ticker=ticker,
            timeframe=timeframe,
            start_date=df.index[0].to_pydatetime() if len(df) > 0 else datetime.utcnow(),
            end_date=df.index[-1].to_pydatetime() if len(df) > 0 else datetime.utcnow()
        )
        
        current_position: Optional[Trade] = None
        
        for signal in signals:
            if signal.action == 'buy' and current_position is None:
                # 매수 (롱 포지션 진입)
                entry_price = signal.price * (1 + self.slippage)  # 슬리피지 적용
                current_position = Trade(
                    entry_time=signal.timestamp,
                    entry_price=entry_price,
                    position_type='long',
                    entry_reason=signal.reason
                )
                
            elif signal.action == 'sell' and current_position is not None:
                # 매도 (포지션 청산)
                exit_price = signal.price * (1 - self.slippage)  # 슬리피지 적용
                current_position.exit_time = signal.timestamp
                current_position.exit_price = exit_price
                current_position.exit_reason = signal.reason
                
                result.trades.append(current_position)
                current_position = None
        
        # 마지막 포지션이 열려있으면 마지막 가격으로 청산
        if current_position is not None:
            current_position.exit_time = df.index[-1]
            current_position.exit_price = df['close'].iloc[-1]
            current_position.exit_reason = 'End of backtest period'
            result.trades.append(current_position)
        
        # 메트릭 계산
        result.calculate_metrics(self.initial_capital)
        
        logging.info("Backtest complete: %d trades, %.2f%% win rate, %.2f%% total return",
                    result.total_trades, result.win_rate, result.total_return_pct)
        
        return result
    
    def run_multiple_strategies(
        self,
        strategies: List[Strategy],
        df: pd.DataFrame,
        ticker: str,
        timeframe: str
    ) -> List[BacktestResult]:
        """여러 전략을 백테스트합니다."""
        results = []
        
        for strategy in strategies:
            try:
                result = self.run(strategy, df, ticker, timeframe)
                results.append(result)
            except Exception as e:
                logging.error("Failed to backtest %s: %s", strategy.name, e)
        
        return results


def compare_strategies(results: List[BacktestResult]) -> pd.DataFrame:
    """전략들의 성과를 비교합니다."""
    if not results:
        return pd.DataFrame()
    
    comparison_data = []
    
    for result in results:
        comparison_data.append({
            'Strategy': result.strategy_name,
            'Total Trades': result.total_trades,
            'Win Rate (%)': result.win_rate,
            'Total Return (%)': result.total_return_pct,
            'Profit Factor': result.profit_factor,
            'Sharpe Ratio': result.sharpe_ratio,
            'Max Drawdown (%)': result.max_drawdown_pct,
            'Avg Profit (%)': result.avg_profit,
            'Avg Loss (%)': result.avg_loss,
        })
    
    df = pd.DataFrame(comparison_data)
    
    # 정렬 (Total Return 기준)
    df = df.sort_values('Total Return (%)', ascending=False)
    
    return df

