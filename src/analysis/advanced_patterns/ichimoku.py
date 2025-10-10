"""
일목균형표 (Ichimoku Kinko Hyo) 분석 모듈.

전환선, 기준선, 선행스팬, 후행스팬, 구름을 계산하고 분석합니다.
"""
from __future__ import annotations

import logging
from typing import Dict, Optional

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


def calculate_tenkan_sen(df: pd.DataFrame, period: int = 9) -> pd.Series:
    """전환선을 계산합니다 (단기 추세선)."""
    high_period = df['high'].rolling(window=period).max()
    low_period = df['low'].rolling(window=period).min()
    return (high_period + low_period) / 2


def calculate_kijun_sen(df: pd.DataFrame, period: int = 26) -> pd.Series:
    """기준선을 계산합니다 (중기 추세선)."""
    high_period = df['high'].rolling(window=period).max()
    low_period = df['low'].rolling(window=period).min()
    return (high_period + low_period) / 2


def calculate_senkou_span_a(tenkan: pd.Series, kijun: pd.Series, shift: int = 26) -> pd.Series:
    """선행스팬 A를 계산합니다."""
    senkou_a = ((tenkan + kijun) / 2).shift(shift)
    return senkou_a


def calculate_senkou_span_b(df: pd.DataFrame, period: int = 52, shift: int = 26) -> pd.Series:
    """선행스팬 B를 계산합니다."""
    high_period = df['high'].rolling(window=period).max()
    low_period = df['low'].rolling(window=period).min()
    senkou_b = ((high_period + low_period) / 2).shift(shift)
    return senkou_b


def calculate_chikou_span(df: pd.DataFrame, shift: int = 26) -> pd.Series:
    """후행스팬을 계산합니다."""
    return df['close'].shift(-shift)


def analyze_kumo(df: pd.DataFrame, senkou_a: pd.Series, senkou_b: pd.Series) -> Dict:
    """구름(Kumo)을 분석합니다."""
    if len(df) < 26:
        return {'insufficient_data': bool(True)}
    
    try:
        current_price = df['close'].iloc[-1]
        current_senkou_a = senkou_a.iloc[-1] if not pd.isna(senkou_a.iloc[-1]) else None
        current_senkou_b = senkou_b.iloc[-1] if not pd.isna(senkou_b.iloc[-1]) else None
        
        if current_senkou_a is None or current_senkou_b is None:
            return {'insufficient_data': bool(True)}
        
        # 구름 색상
        kumo_color = 'bullish' if current_senkou_a > current_senkou_b else 'bearish'
        
        # 구름 두께
        kumo_thickness = abs(current_senkou_a - current_senkou_b)
        thickness_pct = kumo_thickness / current_price
        
        if thickness_pct > 0.05:
            thickness_strength = 'strong'
        elif thickness_pct > 0.02:
            thickness_strength = 'medium'
        else:
            thickness_strength = 'weak'
        
        # 가격 vs 구름
        if current_price > max(current_senkou_a, current_senkou_b):
            price_vs_kumo = 'above'
        elif current_price < min(current_senkou_a, current_senkou_b):
            price_vs_kumo = 'below'
        else:
            price_vs_kumo = 'inside'
        
        return {
            'color': kumo_color,
            'thickness': thickness_strength,
            'thickness_value': float(kumo_thickness),
            'price_vs_kumo': price_vs_kumo
        }
    
    except Exception as e:
        logger.warning(f"Error analyzing kumo: {e}")
        return {'error': str(e)}


def generate_ichimoku_signals(
    df: pd.DataFrame,
    tenkan: pd.Series,
    kijun: pd.Series,
    senkou_a: pd.Series,
    senkou_b: pd.Series,
    chikou: pd.Series
) -> Dict:
    """일목균형표 매매 신호를 생성합니다."""
    if len(df) < 26:
        return {'signal': 'insufficient_data'}
    
    try:
        # TK Cross (전환선 x 기준선)
        tk_cross = None
        if len(tenkan) >= 2 and len(kijun) >= 2:
            if not pd.isna(tenkan.iloc[-2]) and not pd.isna(kijun.iloc[-2]):
                if tenkan.iloc[-2] < kijun.iloc[-2] and tenkan.iloc[-1] > kijun.iloc[-1]:
                    tk_cross = 'bullish'
                elif tenkan.iloc[-2] > kijun.iloc[-2] and tenkan.iloc[-1] < kijun.iloc[-1]:
                    tk_cross = 'bearish'
        
        # 가격 vs 구름
        current_price = df['close'].iloc[-1]
        current_senkou_a = senkou_a.iloc[-1] if not pd.isna(senkou_a.iloc[-1]) else current_price
        current_senkou_b = senkou_b.iloc[-1] if not pd.isna(senkou_b.iloc[-1]) else current_price
        
        kumo_top = max(current_senkou_a, current_senkou_b)
        kumo_bottom = min(current_senkou_a, current_senkou_b)
        
        if current_price > kumo_top:
            price_signal = 'bullish'
        elif current_price < kumo_bottom:
            price_signal = 'bearish'
        else:
            price_signal = 'neutral'
        
        # 종합 신호
        if tk_cross == 'bullish' and price_signal == 'bullish':
            overall_signal = 'strong_buy'
        elif tk_cross == 'bullish' or price_signal == 'bullish':
            overall_signal = 'buy'
        elif tk_cross == 'bearish' and price_signal == 'bearish':
            overall_signal = 'strong_sell'
        elif tk_cross == 'bearish' or price_signal == 'bearish':
            overall_signal = 'sell'
        else:
            overall_signal = 'neutral'
        
        return {
            'tk_cross': tk_cross,
            'price_signal': price_signal,
            'overall_signal': overall_signal
        }
    
    except Exception as e:
        logger.warning(f"Error generating signals: {e}")
        return {'signal': 'error'}


def analyze_ichimoku(df: pd.DataFrame) -> Dict:
    """일목균형표 전체 분석을 수행합니다."""
    logger.info("Analyzing Ichimoku Kinko Hyo...")
    
    if len(df) < 52:
        return {'error': 'insufficient_data', 'required_minimum': 52}
    
    # 각 선 계산
    tenkan = calculate_tenkan_sen(df)
    kijun = calculate_kijun_sen(df)
    senkou_a = calculate_senkou_span_a(tenkan, kijun)
    senkou_b = calculate_senkou_span_b(df)
    chikou = calculate_chikou_span(df)
    
    # 구름 분석
    kumo = analyze_kumo(df, senkou_a, senkou_b)
    
    # 신호 생성
    signals = generate_ichimoku_signals(df, tenkan, kijun, senkou_a, senkou_b, chikou)
    
    results = {
        'tenkan_sen': float(tenkan.iloc[-1]) if not pd.isna(tenkan.iloc[-1]) else None,
        'kijun_sen': float(kijun.iloc[-1]) if not pd.isna(kijun.iloc[-1]) else None,
        'senkou_span_a': float(senkou_a.iloc[-1]) if not pd.isna(senkou_a.iloc[-1]) else None,
        'senkou_span_b': float(senkou_b.iloc[-1]) if not pd.isna(senkou_b.iloc[-1]) else None,
        'chikou_span': float(chikou.iloc[-1]) if not pd.isna(chikou.iloc[-1]) else None,
        'kumo': kumo,
        'signals': signals,
    }
    
    return results
