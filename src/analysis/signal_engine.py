"""
실시간 시그널 생성 엔진.

최적 전략을 기반으로 현재 시점의 트레이딩 시그널을 생성합니다.
"""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

import pandas as pd
from sqlalchemy import select

from src.config import Settings
from src.database.connection import get_session_factory
from src.database.models import OHLCVData

from .indicators import calculate_indicators
from .strategy_library import get_strategy


@dataclass
class TradingSignal:
    """트레이딩 시그널"""
    ticker: str
    timeframe: str
    strategy_name: str
    
    # 시그널 정보
    signal_type: str  # 'BUY', 'SELL', 'HOLD'
    current_price: float
    timestamp: datetime
    
    # 진입/청산 레벨
    entry_price: Optional[float] = None
    stop_loss: Optional[float] = None
    take_profit: List[float] = None
    
    # 리스크 관리
    risk_reward_ratio: Optional[float] = None
    position_size_pct: Optional[float] = None
    
    # 시그널 근거
    reasons: List[str] = None
    confidence: float = 0.5
    
    # 기술적 지표 상태
    indicators: Dict = None
    
    def __post_init__(self):
        if self.take_profit is None:
            self.take_profit = []
        if self.reasons is None:
            self.reasons = []
        if self.indicators is None:
            self.indicators = {}


class SignalEngine:
    """시그널 생성 엔진"""
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self.session_factory = get_session_factory()
    
    def generate_signals(
        self,
        tickers: Optional[List[str]] = None,
        timeframes: Optional[List[str]] = None,
        use_best_strategies: bool = True
    ) -> Dict[str, Dict[str, TradingSignal]]:
        """
        현재 시점의 트레이딩 시그널을 생성합니다.
        
        Args:
            tickers: 분석할 티커 목록
            timeframes: 분석할 타임프레임 목록
            use_best_strategies: 최적 전략 사용 여부
            
        Returns:
            {ticker: {timeframe: TradingSignal}} 형태의 딕셔너리
        """
        if tickers is None:
            tickers = self.settings.get("datasource", "tickers", default=[])
        
        if timeframes is None:
            timeframes = self.settings.get("datasource", "timeframes", default=["1D"])
        
        # 최적 전략 로드
        best_strategies = None
        if use_best_strategies:
            best_strategies = self._load_best_strategies()
        
        logging.info("Generating signals for %d tickers, %d timeframes", 
                    len(tickers), len(timeframes))
        
        result = {}
        
        for ticker in tickers:
            result[ticker] = {}
            
            for timeframe in timeframes:
                try:
                    # 최적 전략 가져오기
                    if best_strategies and ticker in best_strategies:
                        strategy_info = best_strategies[ticker].get(timeframe)
                        if strategy_info:
                            strategy_name = strategy_info['strategy']
                        else:
                            strategy_name = 'rsi_oversold_overbought'  # 기본 전략
                    else:
                        strategy_name = 'rsi_oversold_overbought'
                    
                    # 시그널 생성
                    signal = self._generate_signal_for_ticker(
                        ticker, timeframe, strategy_name
                    )
                    
                    if signal:
                        result[ticker][timeframe] = signal
                        logging.info("%s/%s: %s (confidence: %.2f)",
                                   ticker, timeframe, signal.signal_type, signal.confidence)
                        
                except Exception as e:
                    logging.error("Failed to generate signal for %s/%s: %s", 
                                ticker, timeframe, e)
        
        return result
    
    def _generate_signal_for_ticker(
        self,
        ticker: str,
        timeframe: str,
        strategy_name: str
    ) -> Optional[TradingSignal]:
        """특정 티커와 타임프레임에 대한 시그널 생성"""
        
        # 최근 데이터 로드
        df = self._load_recent_data(ticker, timeframe, lookback_bars=500)
        
        if df.empty or len(df) < 50:
            logging.warning("Insufficient data for %s/%s", ticker, timeframe)
            return None
        
        # 지표 계산
        df = calculate_indicators(df)
        
        # 전략 실행
        strategy = get_strategy(strategy_name)
        signals = strategy.generate_signals(df)
        
        # 최신 시그널 찾기
        latest_signal = None
        if signals:
            # 최근 10개 바 내의 시그널만 유효
            recent_signals = [s for s in signals if (df.index[-1] - s.timestamp).days <= 1]
            if recent_signals:
                latest_signal = recent_signals[-1]
        
        # 현재 가격 및 지표
        current_price = df['close'].iloc[-1]
        current_time = df.index[-1]
        
        # ATR 기반 손절/익절 계산
        atr = df['atr'].iloc[-1] if 'atr' in df.columns and not pd.isna(df['atr'].iloc[-1]) else current_price * 0.02
        
        # 시그널 타입 결정
        signal_type = 'HOLD'
        entry_price = None
        stop_loss = None
        take_profit = []
        reasons = []
        confidence = 0.5
        
        if latest_signal:
            if latest_signal.action == 'buy':
                signal_type = 'BUY'
                entry_price = current_price
                stop_loss = current_price - (2 * atr)
                take_profit = [
                    current_price + (2 * atr),  # TP1: 2:1
                    current_price + (3 * atr),  # TP2: 3:1
                    current_price + (4 * atr),  # TP3: 4:1
                ]
                reasons.append(latest_signal.reason)
                confidence = latest_signal.confidence
                
            elif latest_signal.action == 'sell':
                signal_type = 'SELL'
                entry_price = current_price
                stop_loss = current_price + (2 * atr)
                take_profit = [
                    current_price - (2 * atr),
                    current_price - (3 * atr),
                    current_price - (4 * atr),
                ]
                reasons.append(latest_signal.reason)
                confidence = latest_signal.confidence
        
        # 추가 근거 (지표 상태)
        indicators_state = self._get_indicators_state(df)
        
        # RSI 상태
        if 'rsi' in df.columns:
            rsi = df['rsi'].iloc[-1]
            if not pd.isna(rsi):
                if rsi < 30:
                    reasons.append(f"RSI oversold ({rsi:.1f})")
                    if signal_type == 'HOLD':
                        signal_type = 'BUY'
                        entry_price = current_price
                        stop_loss = current_price - (2 * atr)
                        take_profit = [current_price + (2 * atr), current_price + (3 * atr)]
                        confidence = 0.6
                elif rsi > 70:
                    reasons.append(f"RSI overbought ({rsi:.1f})")
                    if signal_type == 'HOLD':
                        signal_type = 'SELL'
                        entry_price = current_price
                        stop_loss = current_price + (2 * atr)
                        take_profit = [current_price - (2 * atr), current_price - (3 * atr)]
                        confidence = 0.6
        
        # 리스크/리워드 비율 계산
        risk_reward_ratio = None
        if entry_price and stop_loss and take_profit:
            risk = abs(entry_price - stop_loss)
            reward = abs(take_profit[0] - entry_price) if take_profit else 0
            if risk > 0:
                risk_reward_ratio = reward / risk
        
        # 포지션 사이즈 (리스크 1% 기준)
        position_size_pct = 1.0  # 기본 1%
        
        trading_signal = TradingSignal(
            ticker=ticker,
            timeframe=timeframe,
            strategy_name=strategy_name,
            signal_type=signal_type,
            current_price=float(current_price),
            timestamp=current_time.to_pydatetime(),
            entry_price=float(entry_price) if entry_price else None,
            stop_loss=float(stop_loss) if stop_loss else None,
            take_profit=[float(tp) for tp in take_profit],
            risk_reward_ratio=float(risk_reward_ratio) if risk_reward_ratio else None,
            position_size_pct=position_size_pct,
            reasons=reasons if reasons else ['No clear signal'],
            confidence=confidence,
            indicators=indicators_state
        )
        
        return trading_signal
    
    def _load_recent_data(
        self,
        ticker: str,
        timeframe: str,
        lookback_bars: int = 500
    ) -> pd.DataFrame:
        """최근 데이터 로드"""
        
        with self.session_factory() as session:
            query = select(OHLCVData).where(
                OHLCVData.ticker == ticker,
                OHLCVData.timeframe == timeframe
            ).order_by(OHLCVData.timestamp.desc()).limit(lookback_bars)
            
            result = session.execute(query)
            records = result.scalars().all()
            
            if not records:
                return pd.DataFrame()
            
            # 역순으로 정렬 (시간순)
            records = list(reversed(records))
            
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
    
    def _load_best_strategies(self) -> Optional[Dict]:
        """최적 전략 JSON 로드"""
        output_dir = Path(self.settings.get("output", "processed_dir", default="data/processed"))
        strategies_path = output_dir / "best_strategies.json"
        
        if not strategies_path.exists():
            logging.warning("Best strategies file not found: %s", strategies_path)
            return None
        
        try:
            return json.loads(strategies_path.read_text(encoding='utf-8'))
        except Exception as e:
            logging.error("Failed to load best strategies: %s", e)
            return None
    
    def _get_indicators_state(self, df: pd.DataFrame) -> Dict:
        """현재 지표 상태를 요약합니다."""
        
        if df.empty:
            return {}
        
        latest = df.iloc[-1]
        state = {}
        
        # RSI
        if 'rsi' in df.columns and not pd.isna(latest['rsi']):
            state['rsi'] = float(latest['rsi'])
        
        # MACD
        if 'macd' in df.columns and not pd.isna(latest['macd']):
            state['macd'] = float(latest['macd'])
            if 'macd_signal' in df.columns:
                state['macd_signal'] = float(latest['macd_signal'])
        
        # 볼린저 밴드
        if 'bb_percent' in df.columns and not pd.isna(latest['bb_percent']):
            state['bb_percent'] = float(latest['bb_percent'])
        
        # ATR
        if 'atr' in df.columns and not pd.isna(latest['atr']):
            state['atr'] = float(latest['atr'])
        
        return state
    
    def export_signals(
        self,
        signals: Dict[str, Dict[str, TradingSignal]],
        output_path: Path
    ):
        """시그널을 JSON 파일로 저장"""
        
        result = {}
        
        for ticker, timeframes in signals.items():
            result[ticker] = {}
            for timeframe, signal in timeframes.items():
                result[ticker][timeframe] = asdict(signal)
                # datetime을 문자열로 변환
                result[ticker][timeframe]['timestamp'] = signal.timestamp.isoformat()
        
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(result, indent=2), encoding='utf-8')
        
        logging.info("Signals exported to %s", output_path)


def generate_trading_signals(settings: Settings) -> Dict:
    """트레이딩 시그널을 생성하고 저장합니다."""
    
    engine = SignalEngine(settings)
    
    # 시그널 생성
    signals = engine.generate_signals()
    
    # JSON으로 저장
    output_dir = Path(settings.get("output", "processed_dir", default="data/processed"))
    output_path = output_dir / "trading_signals.json"
    engine.export_signals(signals, output_path)
    
    return signals

