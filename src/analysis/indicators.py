"""
기술적 지표 계산 모듈.

pandas-ta 라이브러리를 활용하여 다양한 기술 지표를 계산합니다.
"""
from __future__ import annotations

import logging
from typing import Dict, List, Optional

import pandas as pd
import numpy as np

try:
    import pandas_ta as ta
except ImportError:
    ta = None
    logging.warning("pandas-ta not installed. Install with: pip install pandas-ta")


def calculate_indicators(df: pd.DataFrame, config: Optional[Dict] = None) -> pd.DataFrame:
    """
    OHLCV 데이터프레임에 기술 지표를 계산하여 추가합니다.
    
    Args:
        df: OHLCV 데이터를 포함한 DataFrame (columns: open, high, low, close, volume)
        config: 지표별 설정 (기간 등). None이면 기본값 사용
        
    Returns:
        지표가 추가된 DataFrame
    """
    if df.empty:
        logging.warning("Empty dataframe provided to calculate_indicators")
        return df
    
    # 필요한 컬럼 확인
    required_cols = ['open', 'high', 'low', 'close', 'volume']
    missing_cols = [col for col in required_cols if col not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing required columns: {missing_cols}")
    
    df = df.copy()
    config = config or {}
    
    logging.debug("Calculating technical indicators for %d bars", len(df))
    
    # 1. 이동평균선 (Moving Averages)
    df = calculate_moving_averages(df, config)
    
    # 2. RSI (Relative Strength Index)
    df = calculate_rsi(df, config)
    
    # 3. MACD (Moving Average Convergence Divergence)
    df = calculate_macd(df, config)
    
    # 4. 볼린저 밴드 (Bollinger Bands)
    df = calculate_bollinger_bands(df, config)
    
    # 5. ATR (Average True Range)
    df = calculate_atr(df, config)
    
    # 6. 거래량 지표
    df = calculate_volume_indicators(df, config)
    
    # 7. 스토캐스틱 (Stochastic Oscillator)
    df = calculate_stochastic(df, config)
    
    # 8. ADX (Average Directional Index)
    df = calculate_adx(df, config)
    
    logging.debug("Indicators calculation completed")
    
    return df


def calculate_moving_averages(df: pd.DataFrame, config: Dict) -> pd.DataFrame:
    """이동평균선 계산 (SMA, EMA)"""
    
    # SMA (Simple Moving Average)
    sma_periods = config.get('sma_periods', [20, 50, 200])
    for period in sma_periods:
        if len(df) >= period:
            df[f'sma_{period}'] = df['close'].rolling(window=period).mean()
    
    # EMA (Exponential Moving Average)
    ema_periods = config.get('ema_periods', [12, 26, 50])
    for period in ema_periods:
        if len(df) >= period:
            df[f'ema_{period}'] = df['close'].ewm(span=period, adjust=False).mean()
    
    return df


def calculate_rsi(df: pd.DataFrame, config: Dict) -> pd.DataFrame:
    """RSI (Relative Strength Index) 계산"""
    
    period = config.get('rsi_period', 14)
    
    if len(df) < period + 1:
        df['rsi'] = np.nan
        return df
    
    # RSI 계산
    delta = df['close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    
    rs = gain / loss
    df['rsi'] = 100 - (100 / (1 + rs))
    
    return df


def calculate_macd(df: pd.DataFrame, config: Dict) -> pd.DataFrame:
    """MACD (Moving Average Convergence Divergence) 계산"""
    
    fast = config.get('macd_fast', 12)
    slow = config.get('macd_slow', 26)
    signal = config.get('macd_signal', 9)
    
    if len(df) < slow + signal:
        df['macd'] = np.nan
        df['macd_signal'] = np.nan
        df['macd_histogram'] = np.nan
        return df
    
    # MACD 계산
    ema_fast = df['close'].ewm(span=fast, adjust=False).mean()
    ema_slow = df['close'].ewm(span=slow, adjust=False).mean()
    
    df['macd'] = ema_fast - ema_slow
    df['macd_signal'] = df['macd'].ewm(span=signal, adjust=False).mean()
    df['macd_histogram'] = df['macd'] - df['macd_signal']
    
    return df


def calculate_bollinger_bands(df: pd.DataFrame, config: Dict) -> pd.DataFrame:
    """볼린저 밴드 (Bollinger Bands) 계산"""
    
    period = config.get('bb_period', 20)
    std_dev = config.get('bb_std', 2)
    
    if len(df) < period:
        df['bb_upper'] = np.nan
        df['bb_middle'] = np.nan
        df['bb_lower'] = np.nan
        df['bb_width'] = np.nan
        return df
    
    # 볼린저 밴드 계산
    df['bb_middle'] = df['close'].rolling(window=period).mean()
    rolling_std = df['close'].rolling(window=period).std()
    
    df['bb_upper'] = df['bb_middle'] + (rolling_std * std_dev)
    df['bb_lower'] = df['bb_middle'] - (rolling_std * std_dev)
    df['bb_width'] = df['bb_upper'] - df['bb_lower']
    
    # 볼린저 밴드 %B (가격이 밴드 내에서 어느 위치에 있는지)
    df['bb_percent'] = (df['close'] - df['bb_lower']) / (df['bb_upper'] - df['bb_lower'])
    
    return df


def calculate_atr(df: pd.DataFrame, config: Dict) -> pd.DataFrame:
    """ATR (Average True Range) 계산"""
    
    period = config.get('atr_period', 14)
    
    if len(df) < period + 1:
        df['atr'] = np.nan
        return df
    
    # True Range 계산
    high_low = df['high'] - df['low']
    high_close = (df['high'] - df['close'].shift()).abs()
    low_close = (df['low'] - df['close'].shift()).abs()
    
    true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    
    # ATR은 True Range의 이동평균
    df['atr'] = true_range.rolling(window=period).mean()
    
    return df


def calculate_volume_indicators(df: pd.DataFrame, config: Dict) -> pd.DataFrame:
    """거래량 관련 지표 계산"""
    
    period = config.get('volume_ma_period', 20)
    
    if len(df) < period:
        df['volume_ma'] = np.nan
        df['volume_ratio'] = np.nan
        return df
    
    # 거래량 이동평균
    df['volume_ma'] = df['volume'].rolling(window=period).mean()
    
    # 거래량 비율 (현재 거래량 / 평균 거래량)
    df['volume_ratio'] = df['volume'] / df['volume_ma']
    
    # OBV (On Balance Volume)
    df['obv'] = (np.sign(df['close'].diff()) * df['volume']).fillna(0).cumsum()
    
    return df


def calculate_stochastic(df: pd.DataFrame, config: Dict) -> pd.DataFrame:
    """스토캐스틱 오실레이터 (Stochastic Oscillator) 계산"""
    
    k_period = config.get('stoch_k_period', 14)
    d_period = config.get('stoch_d_period', 3)
    
    if len(df) < k_period + d_period:
        df['stoch_k'] = np.nan
        df['stoch_d'] = np.nan
        return df
    
    # %K 계산
    low_min = df['low'].rolling(window=k_period).min()
    high_max = df['high'].rolling(window=k_period).max()
    
    df['stoch_k'] = 100 * (df['close'] - low_min) / (high_max - low_min)
    
    # %D 계산 (%K의 이동평균)
    df['stoch_d'] = df['stoch_k'].rolling(window=d_period).mean()
    
    return df


def calculate_adx(df: pd.DataFrame, config: Dict) -> pd.DataFrame:
    """ADX (Average Directional Index) 계산"""
    
    period = config.get('adx_period', 14)
    
    if len(df) < period * 2:
        df['adx'] = np.nan
        df['plus_di'] = np.nan
        df['minus_di'] = np.nan
        return df
    
    # +DM, -DM 계산
    high_diff = df['high'].diff()
    low_diff = -df['low'].diff()
    
    plus_dm = high_diff.where((high_diff > low_diff) & (high_diff > 0), 0)
    minus_dm = low_diff.where((low_diff > high_diff) & (low_diff > 0), 0)
    
    # True Range 계산
    high_low = df['high'] - df['low']
    high_close = (df['high'] - df['close'].shift()).abs()
    low_close = (df['low'] - df['close'].shift()).abs()
    true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    
    # Smoothed values
    atr = true_range.rolling(window=period).mean()
    plus_dm_smooth = plus_dm.rolling(window=period).mean()
    minus_dm_smooth = minus_dm.rolling(window=period).mean()
    
    # +DI, -DI 계산
    df['plus_di'] = 100 * plus_dm_smooth / atr
    df['minus_di'] = 100 * minus_dm_smooth / atr
    
    # DX 계산
    di_diff = (df['plus_di'] - df['minus_di']).abs()
    di_sum = df['plus_di'] + df['minus_di']
    dx = 100 * di_diff / di_sum
    
    # ADX는 DX의 이동평균
    df['adx'] = dx.rolling(window=period).mean()
    
    return df


def get_indicator_summary(df: pd.DataFrame) -> Dict:
    """
    현재 시점의 지표 요약 정보를 반환합니다.
    
    Returns:
        지표별 최신 값과 시그널을 포함한 딕셔너리
    """
    if df.empty:
        return {}
    
    latest = df.iloc[-1]
    
    # Timestamp를 문자열로 변환
    timestamp = None
    if hasattr(latest, 'name') and latest.name is not None:
        timestamp = latest.name.isoformat() if hasattr(latest.name, 'isoformat') else str(latest.name)
    
    summary = {
        'timestamp': timestamp,
        'price': {
            'close': float(latest['close']) if 'close' in df.columns else None,
            'open': float(latest['open']) if 'open' in df.columns else None,
            'high': float(latest['high']) if 'high' in df.columns else None,
            'low': float(latest['low']) if 'low' in df.columns else None,
        },
        'moving_averages': {},
        'momentum': {},
        'volatility': {},
        'volume': {},
    }
    
    # 이동평균선
    for col in df.columns:
        if col.startswith('sma_') or col.startswith('ema_'):
            summary['moving_averages'][col] = float(latest[col]) if not pd.isna(latest[col]) else None
    
    # 모멘텀 지표
    if 'rsi' in df.columns:
        summary['momentum']['rsi'] = float(latest['rsi']) if not pd.isna(latest['rsi']) else None
        if summary['momentum']['rsi']:
            if summary['momentum']['rsi'] < 30:
                summary['momentum']['rsi_signal'] = 'oversold'
            elif summary['momentum']['rsi'] > 70:
                summary['momentum']['rsi_signal'] = 'overbought'
            else:
                summary['momentum']['rsi_signal'] = 'neutral'
    
    if 'macd' in df.columns:
        summary['momentum']['macd'] = {
            'value': float(latest['macd']) if not pd.isna(latest['macd']) else None,
            'signal': float(latest['macd_signal']) if 'macd_signal' in df.columns and not pd.isna(latest['macd_signal']) else None,
            'histogram': float(latest['macd_histogram']) if 'macd_histogram' in df.columns and not pd.isna(latest['macd_histogram']) else None,
        }
    
    if 'stoch_k' in df.columns:
        summary['momentum']['stochastic'] = {
            'k': float(latest['stoch_k']) if not pd.isna(latest['stoch_k']) else None,
            'd': float(latest['stoch_d']) if 'stoch_d' in df.columns and not pd.isna(latest['stoch_d']) else None,
        }
    
    # 변동성 지표
    if 'bb_upper' in df.columns:
        summary['volatility']['bollinger_bands'] = {
            'upper': float(latest['bb_upper']) if not pd.isna(latest['bb_upper']) else None,
            'middle': float(latest['bb_middle']) if 'bb_middle' in df.columns and not pd.isna(latest['bb_middle']) else None,
            'lower': float(latest['bb_lower']) if not pd.isna(latest['bb_lower']) else None,
            'width': float(latest['bb_width']) if 'bb_width' in df.columns and not pd.isna(latest['bb_width']) else None,
            'percent': float(latest['bb_percent']) if 'bb_percent' in df.columns and not pd.isna(latest['bb_percent']) else None,
        }
    
    if 'atr' in df.columns:
        summary['volatility']['atr'] = float(latest['atr']) if not pd.isna(latest['atr']) else None
    
    if 'adx' in df.columns:
        summary['volatility']['adx'] = {
            'value': float(latest['adx']) if not pd.isna(latest['adx']) else None,
            'plus_di': float(latest['plus_di']) if 'plus_di' in df.columns and not pd.isna(latest['plus_di']) else None,
            'minus_di': float(latest['minus_di']) if 'minus_di' in df.columns and not pd.isna(latest['minus_di']) else None,
        }
    
    # 거래량 지표
    if 'volume_ma' in df.columns:
        summary['volume']['ma'] = float(latest['volume_ma']) if not pd.isna(latest['volume_ma']) else None
        summary['volume']['ratio'] = float(latest['volume_ratio']) if 'volume_ratio' in df.columns and not pd.isna(latest['volume_ratio']) else None
    
    if 'obv' in df.columns:
        summary['volume']['obv'] = float(latest['obv']) if not pd.isna(latest['obv']) else None
    
    return summary

