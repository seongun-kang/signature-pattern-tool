"""
트레이딩 전략 라이브러리.

다양한 기술적 지표 기반 트레이딩 전략을 정의합니다.
"""
from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, List, Optional

import numpy as np
import pandas as pd


@dataclass
class Signal:
    """트레이딩 시그널"""
    timestamp: pd.Timestamp
    action: str  # 'buy', 'sell', 'hold'
    price: float
    reason: str
    confidence: float = 0.5  # 0-1


class Strategy(ABC):
    """전략 기본 클래스"""
    
    def __init__(self, name: str, params: Optional[Dict] = None):
        self.name = name
        self.params = params or {}
    
    @abstractmethod
    def generate_signals(self, df: pd.DataFrame) -> List[Signal]:
        """
        OHLCV 데이터로부터 트레이딩 시그널을 생성합니다.
        
        Args:
            df: 지표가 계산된 OHLCV 데이터프레임
            
        Returns:
            시그널 리스트
        """
        pass
    
    def get_description(self) -> str:
        """전략 설명을 반환합니다."""
        return f"{self.name} - {self.__class__.__doc__}"


class RSIOversoldOverbought(Strategy):
    """
    RSI 과매도/과매수 전략.
    
    RSI가 30 이하일 때 매수, 70 이상일 때 매도.
    """
    
    def __init__(self, oversold: int = 30, overbought: int = 70):
        super().__init__("RSI Oversold/Overbought", {
            'oversold': oversold,
            'overbought': overbought
        })
    
    def generate_signals(self, df: pd.DataFrame) -> List[Signal]:
        if 'rsi' not in df.columns or df.empty:
            return []
        
        signals = []
        oversold = self.params['oversold']
        overbought = self.params['overbought']
        
        for i in range(1, len(df)):
            prev_rsi = df['rsi'].iloc[i-1]
            curr_rsi = df['rsi'].iloc[i]
            
            if pd.isna(prev_rsi) or pd.isna(curr_rsi):
                continue
            
            # RSI가 과매도 영역에서 벗어나면 매수
            if prev_rsi <= oversold and curr_rsi > oversold:
                signals.append(Signal(
                    timestamp=df.index[i],
                    action='buy',
                    price=df['close'].iloc[i],
                    reason=f'RSI crossed above {oversold} (oversold)',
                    confidence=min((oversold - prev_rsi) / oversold, 1.0)
                ))
            
            # RSI가 과매수 영역으로 진입하면 매도
            elif prev_rsi < overbought and curr_rsi >= overbought:
                signals.append(Signal(
                    timestamp=df.index[i],
                    action='sell',
                    price=df['close'].iloc[i],
                    reason=f'RSI crossed above {overbought} (overbought)',
                    confidence=min((curr_rsi - overbought) / (100 - overbought), 1.0)
                ))
        
        return signals


class MACrossover(Strategy):
    """
    이동평균 크로스오버 전략.
    
    단기 이동평균이 장기 이동평균을 상향 돌파하면 매수 (골든크로스),
    하향 돌파하면 매도 (데드크로스).
    """
    
    def __init__(self, fast_period: int = 20, slow_period: int = 50):
        super().__init__("MA Crossover", {
            'fast_period': fast_period,
            'slow_period': slow_period
        })
    
    def generate_signals(self, df: pd.DataFrame) -> List[Signal]:
        fast_ma = f"sma_{self.params['fast_period']}"
        slow_ma = f"sma_{self.params['slow_period']}"
        
        if fast_ma not in df.columns or slow_ma not in df.columns or df.empty:
            return []
        
        signals = []
        
        for i in range(1, len(df)):
            prev_fast = df[fast_ma].iloc[i-1]
            curr_fast = df[fast_ma].iloc[i]
            prev_slow = df[slow_ma].iloc[i-1]
            curr_slow = df[slow_ma].iloc[i]
            
            if pd.isna(prev_fast) or pd.isna(curr_fast) or pd.isna(prev_slow) or pd.isna(curr_slow):
                continue
            
            # 골든크로스
            if prev_fast <= prev_slow and curr_fast > curr_slow:
                distance_pct = abs(curr_fast - curr_slow) / curr_slow
                signals.append(Signal(
                    timestamp=df.index[i],
                    action='buy',
                    price=df['close'].iloc[i],
                    reason=f'Golden Cross: {fast_ma} crossed above {slow_ma}',
                    confidence=min(distance_pct * 10, 1.0)
                ))
            
            # 데드크로스
            elif prev_fast >= prev_slow and curr_fast < curr_slow:
                distance_pct = abs(curr_fast - curr_slow) / curr_slow
                signals.append(Signal(
                    timestamp=df.index[i],
                    action='sell',
                    price=df['close'].iloc[i],
                    reason=f'Death Cross: {fast_ma} crossed below {slow_ma}',
                    confidence=min(distance_pct * 10, 1.0)
                ))
        
        return signals


class BollingerBandsBounce(Strategy):
    """
    볼린저 밴드 바운스 전략.
    
    가격이 하단 밴드에 닿으면 매수, 상단 밴드에 닿으면 매도.
    """
    
    def __init__(self, touch_threshold: float = 0.01):
        super().__init__("Bollinger Bands Bounce", {
            'touch_threshold': touch_threshold
        })
    
    def generate_signals(self, df: pd.DataFrame) -> List[Signal]:
        required_cols = ['bb_upper', 'bb_lower', 'close']
        if not all(col in df.columns for col in required_cols) or df.empty:
            return []
        
        signals = []
        threshold = self.params['touch_threshold']
        
        for i in range(1, len(df)):
            close = df['close'].iloc[i]
            bb_upper = df['bb_upper'].iloc[i]
            bb_lower = df['bb_lower'].iloc[i]
            
            if pd.isna(close) or pd.isna(bb_upper) or pd.isna(bb_lower):
                continue
            
            # 하단 밴드 근처에서 바운스
            if close <= bb_lower * (1 + threshold):
                distance = (bb_lower - close) / bb_lower
                signals.append(Signal(
                    timestamp=df.index[i],
                    action='buy',
                    price=close,
                    reason='Price touched lower Bollinger Band',
                    confidence=min(abs(distance) * 20, 1.0)
                ))
            
            # 상단 밴드 근처에서 바운스
            elif close >= bb_upper * (1 - threshold):
                distance = (close - bb_upper) / bb_upper
                signals.append(Signal(
                    timestamp=df.index[i],
                    action='sell',
                    price=close,
                    reason='Price touched upper Bollinger Band',
                    confidence=min(abs(distance) * 20, 1.0)
                ))
        
        return signals


class MACDCrossover(Strategy):
    """
    MACD 크로스오버 전략.
    
    MACD 라인이 시그널 라인을 상향 돌파하면 매수,
    하향 돌파하면 매도.
    """
    
    def __init__(self):
        super().__init__("MACD Crossover", {})
    
    def generate_signals(self, df: pd.DataFrame) -> List[Signal]:
        required_cols = ['macd', 'macd_signal']
        if not all(col in df.columns for col in required_cols) or df.empty:
            return []
        
        signals = []
        
        for i in range(1, len(df)):
            prev_macd = df['macd'].iloc[i-1]
            curr_macd = df['macd'].iloc[i]
            prev_signal = df['macd_signal'].iloc[i-1]
            curr_signal = df['macd_signal'].iloc[i]
            
            if pd.isna(prev_macd) or pd.isna(curr_macd) or pd.isna(prev_signal) or pd.isna(curr_signal):
                continue
            
            # MACD가 시그널 라인을 상향 돌파
            if prev_macd <= prev_signal and curr_macd > curr_signal:
                histogram = abs(curr_macd - curr_signal)
                signals.append(Signal(
                    timestamp=df.index[i],
                    action='buy',
                    price=df['close'].iloc[i],
                    reason='MACD crossed above signal line',
                    confidence=min(histogram * 50, 1.0)
                ))
            
            # MACD가 시그널 라인을 하향 돌파
            elif prev_macd >= prev_signal and curr_macd < curr_signal:
                histogram = abs(curr_macd - curr_signal)
                signals.append(Signal(
                    timestamp=df.index[i],
                    action='sell',
                    price=df['close'].iloc[i],
                    reason='MACD crossed below signal line',
                    confidence=min(histogram * 50, 1.0)
                ))
        
        return signals


class CombinedMomentum(Strategy):
    """
    복합 모멘텀 전략.
    
    RSI, MACD, 스토캐스틱을 결합하여 강한 시그널을 생성.
    3개 지표 중 2개 이상이 동의할 때 시그널 발생.
    """
    
    def __init__(self):
        super().__init__("Combined Momentum", {})
    
    def generate_signals(self, df: pd.DataFrame) -> List[Signal]:
        required_cols = ['rsi', 'macd', 'macd_signal', 'stoch_k']
        if not all(col in df.columns for col in required_cols) or df.empty:
            return []
        
        signals = []
        
        for i in range(1, len(df)):
            buy_votes = 0
            sell_votes = 0
            reasons = []
            
            # RSI 투표
            rsi = df['rsi'].iloc[i]
            if not pd.isna(rsi):
                if rsi < 30:
                    buy_votes += 1
                    reasons.append('RSI oversold')
                elif rsi > 70:
                    sell_votes += 1
                    reasons.append('RSI overbought')
            
            # MACD 투표
            macd = df['macd'].iloc[i]
            macd_signal = df['macd_signal'].iloc[i]
            if not pd.isna(macd) and not pd.isna(macd_signal):
                if macd > macd_signal:
                    buy_votes += 1
                    reasons.append('MACD bullish')
                else:
                    sell_votes += 1
                    reasons.append('MACD bearish')
            
            # 스토캐스틱 투표
            stoch_k = df['stoch_k'].iloc[i]
            if not pd.isna(stoch_k):
                if stoch_k < 20:
                    buy_votes += 1
                    reasons.append('Stochastic oversold')
                elif stoch_k > 80:
                    sell_votes += 1
                    reasons.append('Stochastic overbought')
            
            # 2개 이상의 지표가 동의하면 시그널 생성
            if buy_votes >= 2:
                signals.append(Signal(
                    timestamp=df.index[i],
                    action='buy',
                    price=df['close'].iloc[i],
                    reason=', '.join(reasons),
                    confidence=buy_votes / 3.0
                ))
            elif sell_votes >= 2:
                signals.append(Signal(
                    timestamp=df.index[i],
                    action='sell',
                    price=df['close'].iloc[i],
                    reason=', '.join(reasons),
                    confidence=sell_votes / 3.0
                ))
        
        return signals


# 사용 가능한 전략 레지스트리
AVAILABLE_STRATEGIES = {
    'rsi_oversold_overbought': RSIOversoldOverbought,
    'ma_crossover': MACrossover,
    'bollinger_bounce': BollingerBandsBounce,
    'macd_crossover': MACDCrossover,
    'combined_momentum': CombinedMomentum,
}


def get_strategy(strategy_name: str, **kwargs) -> Strategy:
    """전략 이름으로 전략 인스턴스를 생성합니다."""
    if strategy_name not in AVAILABLE_STRATEGIES:
        raise ValueError(f"Unknown strategy: {strategy_name}. Available: {list(AVAILABLE_STRATEGIES.keys())}")
    
    strategy_class = AVAILABLE_STRATEGIES[strategy_name]
    return strategy_class(**kwargs)


def list_strategies() -> List[str]:
    """사용 가능한 전략 목록을 반환합니다."""
    return list(AVAILABLE_STRATEGIES.keys())

