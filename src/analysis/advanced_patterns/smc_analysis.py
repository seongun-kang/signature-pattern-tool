"""
스마트 머니 컨셉 (SMC) 분석 모듈.

Supply/Demand Zone, Order Block, Fair Value Gap,
Liquidity Sweep, Break of Structure 등을 감지합니다.
"""
from __future__ import annotations

import logging
from typing import Dict, List, Optional

import numpy as np
import pandas as pd
from scipy.signal import argrelextrema

logger = logging.getLogger(__name__)


def detect_supply_demand_zones(df: pd.DataFrame, lookback: int = 100) -> Dict[str, List[Dict]]:
    """
    공급/수요 구역을 감지합니다.
    
    급등/급락 직전의 조정 구간을 찾아서 수요/공급 구역으로 식별합니다.
    """
    supply_zones = []
    demand_zones = []
    
    if len(df) < 20:
        return {'supply': supply_zones, 'demand': demand_zones}
    
    try:
        recent = df.iloc[-lookback:] if len(df) > lookback else df
        
        # 급등/급락 구간 찾기
        for i in range(5, len(recent) - 5):
            # 5개 캔들 전후 비교
            before = recent.iloc[i-5:i]
            current = recent.iloc[i]
            after = recent.iloc[i+1:i+6]
            
            # 급등 전 조정 구간 → 수요 구역
            before_range = before['high'].max() - before['low'].min()
            after_move = (after['close'].max() - current['close']) / current['close']
            
            if before_range / current['close'] < 0.03 and after_move > 0.05:  # 작은 조정 후 5% 이상 상승
                demand_zones.append({
                    'price_range': [float(before['low'].min()), float(before['high'].max())],
                    'strength': 'strong' if after_move > 0.10 else 'medium',
                    'tested': bool(False),
                    'index': int(i)
                })
            
            # 급락 전 조정 구간 → 공급 구역
            after_move_down = (current['close'] - after['close'].min()) / current['close']
            
            if before_range / current['close'] < 0.03 and after_move_down > 0.05:
                supply_zones.append({
                    'price_range': [float(before['low'].min()), float(before['high'].max())],
                    'strength': 'strong' if after_move_down > 0.10 else 'medium',
                    'tested': bool(False),
                    'index': int(i)
                })
    
    except Exception as e:
        logger.warning(f"Error detecting supply/demand zones: {e}")
    
    return {'supply': supply_zones, 'demand': demand_zones}


def detect_order_blocks(df: pd.DataFrame) -> List[Dict]:
    """
    주문 블록을 감지합니다 (가격 급변 전 마지막 캔들).
    """
    order_blocks = []
    
    if len(df) < 10:
        return order_blocks
    
    try:
        for i in range(1, len(df) - 1):
            curr = df.iloc[i]
            next_candle = df.iloc[i+1]
            
            # 다음 캔들이 큰 움직임을 보일 때
            next_move = abs(next_candle['close'] - next_candle['open']) / next_candle['open']
            
            if next_move > 0.02:  # 2% 이상 움직임
                ob_type = 'bullish' if next_candle['close'] > next_candle['open'] else 'bearish'
                
                order_blocks.append({
                    'price': float(curr['close']),
                    'type': ob_type,
                    'volume': float(curr['volume']),
                    'index': int(i),
                    'strength': 'strong' if next_move > 0.05 else 'medium'
                })
    
    except Exception as e:
        logger.warning(f"Error detecting order blocks: {e}")
    
    return order_blocks


def detect_fair_value_gaps(df: pd.DataFrame) -> List[Dict]:
    """
    Fair Value Gap (FVG, 공정가치 갭)을 감지합니다.
    
    3개 캔들에서 첫 번째와 세 번째 사이에 빈 공간이 있으면 FVG
    """
    fvg_list = []
    
    if len(df) < 3:
        return fvg_list
    
    try:
        for i in range(2, len(df)):
            first = df.iloc[i-2]
            second = df.iloc[i-1]
            third = df.iloc[i]
            
            # 강세 FVG: first의 고점 < third의 저점
            if first['high'] < third['low']:
                fvg_list.append({
                    'start': float(first['high']),
                    'end': float(third['low']),
                    'type': 'bullish',
                    'filled': bool(False),
                    'index': int(i),
                    'mid_price': float((first['high'] + third['low']) / 2)
                })
            
            # 약세 FVG: first의 저점 > third의 고점
            elif first['low'] > third['high']:
                fvg_list.append({
                    'start': float(third['high']),
                    'end': float(first['low']),
                    'type': 'bearish',
                    'filled': bool(False),
                    'index': int(i),
                    'mid_price': float((first['low'] + third['high']) / 2)
                })
    
    except Exception as e:
        logger.warning(f"Error detecting FVG: {e}")
    
    return fvg_list


def detect_liquidity_sweeps(df: pd.DataFrame, swing_window: int = 10) -> List[Dict]:
    """
    유동성 스윕을 감지합니다 (고점/저점 터치 후 급반전).
    """
    sweeps = []
    
    if len(df) < swing_window * 2:
        return sweeps
    
    try:
        highs = df['high'].values
        lows = df['low'].values
        
        # 스윙 고점/저점 찾기
        high_peaks = argrelextrema(highs, np.greater, order=swing_window)[0]
        low_peaks = argrelextrema(lows, np.less, order=swing_window)[0]
        
        # 스윙 고점 돌파 후 급락 (유동성 스윕)
        for peak in high_peaks:
            if peak < len(df) - 5:
                peak_price = highs[peak]
                next_5 = df.iloc[peak+1:peak+6]
                
                # 고점 돌파 시도
                if next_5['high'].max() >= peak_price * 0.999:
                    # 그 후 급락
                    drop = (next_5['high'].max() - next_5['low'].min()) / next_5['high'].max()
                    if drop > 0.02:
                        sweeps.append({
                            'type': 'high_sweep',
                            'level': float(peak_price),
                            'index': int(peak),
                            'reversal': 'bearish'
                        })
        
        # 스윙 저점 돌파 후 급등
        for valley in low_peaks:
            if valley < len(df) - 5:
                valley_price = lows[valley]
                next_5 = df.iloc[valley+1:valley+6]
                
                if next_5['low'].min() <= valley_price * 1.001:
                    rally = (next_5['high'].max() - next_5['low'].min()) / next_5['low'].min()
                    if rally > 0.02:
                        sweeps.append({
                            'type': 'low_sweep',
                            'level': float(valley_price),
                            'index': int(valley),
                            'reversal': 'bullish'
                        })
    
    except Exception as e:
        logger.warning(f"Error detecting liquidity sweeps: {e}")
    
    return sweeps


def detect_break_of_structure(df: pd.DataFrame) -> List[Dict]:
    """
    Break of Structure (BOS) / Change of Character (ChoCh)를 감지합니다.
    """
    bos_list = []
    
    if len(df) < 20:
        return bos_list
    
    try:
        highs = df['high'].values
        lows = df['low'].values
        
        high_peaks = argrelextrema(highs, np.greater, order=5)[0]
        low_peaks = argrelextrema(lows, np.less, order=5)[0]
        
        # 상승 추세에서 BOS: 이전 고점 돌파
        for i in range(1, len(high_peaks)):
            if highs[high_peaks[i]] > highs[high_peaks[i-1]]:
                bos_list.append({
                    'type': 'bullish_bos',
                    'level': float(highs[high_peaks[i-1]]),
                    'new_high': float(highs[high_peaks[i]]),
                    'index': int(high_peaks[i]),
                    'signal': 'continuation_up'
                })
        
        # 하락 추세에서 BOS: 이전 저점 이탈
        for i in range(1, len(low_peaks)):
            if lows[low_peaks[i]] < lows[low_peaks[i-1]]:
                bos_list.append({
                    'type': 'bearish_bos',
                    'level': float(lows[low_peaks[i-1]]),
                    'new_low': float(lows[low_peaks[i]]),
                    'index': int(low_peaks[i]),
                    'signal': 'continuation_down'
                })
    
    except Exception as e:
        logger.warning(f"Error detecting BOS: {e}")
    
    return bos_list


def analyze_market_structure(df: pd.DataFrame) -> Dict:
    """
    마켓 구조를 분석합니다 (Higher High/Lower Low 등).
    """
    if len(df) < 20:
        return {'structure': 'insufficient_data'}
    
    try:
        highs = df['high'].values
        lows = df['low'].values
        
        high_peaks = argrelextrema(highs, np.greater, order=5)[0]
        low_peaks = argrelextrema(lows, np.less, order=5)[0]
        
        if len(high_peaks) < 2 or len(low_peaks) < 2:
            return {'structure': 'unclear'}
        
        # 최근 2개 고점/저점 비교
        recent_highs = highs[high_peaks[-2:]]
        recent_lows = lows[low_peaks[-2:]]
        
        # Higher High + Higher Low = 상승 추세
        if recent_highs[1] > recent_highs[0] and recent_lows[1] > recent_lows[0]:
            return {
                'structure': 'bullish',
                'trend': 'uptrend',
                'higher_high': bool(True),
                'higher_low': bool(True)
            }
        
        # Lower High + Lower Low = 하락 추세
        elif recent_highs[1] < recent_highs[0] and recent_lows[1] < recent_lows[0]:
            return {
                'structure': 'bearish',
                'trend': 'downtrend',
                'lower_high': bool(True),
                'lower_low': bool(True)
            }
        
        # 혼합 = 중립/전환
        else:
            return {
                'structure': 'neutral',
                'trend': 'sideways_or_reversal'
            }
    
    except Exception as e:
        logger.warning(f"Error analyzing market structure: {e}")
        return {'structure': 'error'}


def analyze_smc(df: pd.DataFrame) -> Dict:
    """
    모든 SMC 분석을 수행합니다.
    
    Args:
        df: OHLCV 데이터프레임
        
    Returns:
        전체 SMC 분석 결과
    """
    logger.info("Analyzing Smart Money Concepts...")
    
    results = {
        'zones': detect_supply_demand_zones(df),
        'order_blocks': detect_order_blocks(df),
        'fvg': detect_fair_value_gaps(df),
        'liquidity_sweeps': detect_liquidity_sweeps(df),
        'bos': detect_break_of_structure(df),
        'market_structure': analyze_market_structure(df),
    }
    
    return results
