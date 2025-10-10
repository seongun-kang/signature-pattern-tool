"""
위코프 방법론 분석 모듈 (간소화 버전).

Accumulation, Distribution, Volume Analysis를 통해
스마트 머니의 움직임을 분석합니다.
"""
from __future__ import annotations

import logging
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


def detect_accumulation_phase(df: pd.DataFrame) -> Optional[Dict]:
    """축적 단계를 감지합니다 (간소화 버전)."""
    if len(df) < 50:
        return None
    
    try:
        recent = df.iloc[-50:]
        
        # 박스권 + 거래량 증가 = 축적 가능성
        price_range = (recent['high'].max() - recent['low'].min()) / recent['close'].mean()
        avg_volume = recent['volume'].mean()
        recent_volume = recent.iloc[-10:]['volume'].mean()
        
        if price_range < 0.10 and recent_volume > avg_volume * 1.2:
            return {
                'detected': bool(True),
                'confidence': 0.7,
                'price_range': [float(recent['low'].min()), float(recent['high'].max())],
                'volume_increase': float(recent_volume / avg_volume)
            }
    
    except Exception as e:
        logger.warning(f"Error detecting accumulation: {e}")
    
    return None


def detect_distribution_phase(df: pd.DataFrame) -> Optional[Dict]:
    """분산 단계를 감지합니다 (간소화 버전)."""
    if len(df) < 50:
        return None
    
    try:
        recent = df.iloc[-50:]
        
        # 고점 부근 박스권 + 거래량 증가 = 분산 가능성
        price_range = (recent['high'].max() - recent['low'].min()) / recent['close'].mean()
        avg_volume = recent['volume'].mean()
        recent_volume = recent.iloc[-10:]['volume'].mean()
        
        # 가격이 상대적으로 높은 위치
        current_price = df['close'].iloc[-1]
        recent_high = recent['high'].max()
        
        if price_range < 0.10 and recent_volume > avg_volume * 1.2 and current_price > recent_high * 0.95:
            return {
                'detected': bool(True),
                'confidence': 0.7,
                'price_range': [float(recent['low'].min()), float(recent['high'].max())],
                'volume_increase': float(recent_volume / avg_volume)
            }
    
    except Exception as e:
        logger.warning(f"Error detecting distribution: {e}")
    
    return None


def detect_spring(df: pd.DataFrame, lookback: int = 50) -> Optional[Dict]:
    """스프링을 감지합니다 (지지선 하락 후 급반등)."""
    if len(df) < lookback:
        return None
    
    try:
        recent = df.iloc[-lookback:]
        support = recent['low'].quantile(0.10)
        
        for i in range(len(recent) - 5, len(recent)):
            if recent.iloc[i]['low'] < support * 0.99:  # 지지선 이탈
                next_5 = df.iloc[i+1:i+6] if i+6 < len(df) else df.iloc[i+1:]
                if not next_5.empty:
                    rally = (next_5['close'].max() - recent.iloc[i]['low']) / recent.iloc[i]['low']
                    if rally > 0.03:
                        return {
                            'detected': bool(True),
                            'spring_price': float(recent.iloc[i]['low']),
                            'support_level': float(support),
                            'rally_size': float(rally * 100)
                        }
    
    except Exception as e:
        logger.warning(f"Error detecting spring: {e}")
    
    return None


def detect_upthrust(df: pd.DataFrame, lookback: int = 50) -> Optional[Dict]:
    """업스러스트를 감지합니다 (저항선 돌파 후 급락)."""
    if len(df) < lookback:
        return None
    
    try:
        recent = df.iloc[-lookback:]
        resistance = recent['high'].quantile(0.90)
        
        for i in range(len(recent) - 5, len(recent)):
            if recent.iloc[i]['high'] > resistance * 1.01:  # 저항선 돌파
                next_5 = df.iloc[i+1:i+6] if i+6 < len(df) else df.iloc[i+1:]
                if not next_5.empty:
                    drop = (recent.iloc[i]['high'] - next_5['close'].min()) / recent.iloc[i]['high']
                    if drop > 0.03:
                        return {
                            'detected': bool(True),
                            'upthrust_price': float(recent.iloc[i]['high']),
                            'resistance_level': float(resistance),
                            'drop_size': float(drop * 100)
                        }
    
    except Exception as e:
        logger.warning(f"Error detecting upthrust: {e}")
    
    return None


def analyze_volume_spread(df: pd.DataFrame) -> Dict:
    """Volume Spread Analysis (VSA)를 수행합니다."""
    if len(df) < 20:
        return {'insufficient_data': bool(True)}
    
    try:
        recent = df.iloc[-20:]
        
        # 거래량과 가격 변동 관계
        volume_avg = recent['volume'].mean()
        spread_avg = (recent['high'] - recent['low']).mean()
        
        last = df.iloc[-1]
        last_volume = last['volume']
        last_spread = last['high'] - last['low']
        
        # 높은 거래량 + 작은 스프레드 = 축적/분산 신호
        if last_volume > volume_avg * 1.5 and last_spread < spread_avg * 0.8:
            return {
                'signal': 'no_demand' if last['close'] < last['open'] else 'no_supply',
                'volume_ratio': float(last_volume / volume_avg),
                'spread_ratio': float(last_spread / spread_avg)
            }
        
        return {'signal': 'normal'}
    
    except Exception as e:
        logger.warning(f"Error analyzing VSA: {e}")
        return {'error': str(e)}


def determine_market_phase(df: pd.DataFrame) -> str:
    """현재 시장 단계를 판단합니다."""
    if len(df) < 50:
        return 'unknown'
    
    try:
        accumulation = detect_accumulation_phase(df)
        distribution = detect_distribution_phase(df)
        
        # 최근 추세
        recent_50 = df.iloc[-50:]
        trend = (df['close'].iloc[-1] - recent_50['close'].iloc[0]) / recent_50['close'].iloc[0]
        
        if accumulation and accumulation['detected']:
            return 'accumulation'
        elif distribution and distribution['detected']:
            return 'distribution'
        elif trend > 0.10:
            return 'markup'
        elif trend < -0.10:
            return 'markdown'
        else:
            return 'sideways'
    
    except Exception as e:
        logger.warning(f"Error determining phase: {e}")
        return 'error'


def analyze_wyckoff(df: pd.DataFrame) -> Dict:
    """모든 위코프 분석을 수행합니다."""
    logger.info("Analyzing Wyckoff method...")
    
    results = {
        'accumulation': detect_accumulation_phase(df),
        'distribution': detect_distribution_phase(df),
        'spring': detect_spring(df),
        'upthrust': detect_upthrust(df),
        'vsa': analyze_volume_spread(df),
        'current_phase': determine_market_phase(df),
    }
    
    return results
