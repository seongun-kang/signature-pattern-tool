"""
캔들스틱 패턴 감지 모듈.

도지, 망치, 슈팅스타, 엔걸핑, 모닝스타, 이브닝스타 등
주요 캔들스틱 패턴을 자동으로 감지합니다.
"""
from __future__ import annotations

import logging
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


def _get_candle_properties(row) -> Dict:
    """캔들의 속성을 계산합니다."""
    body = abs(row['close'] - row['open'])
    upper_shadow = row['high'] - max(row['open'], row['close'])
    lower_shadow = min(row['open'], row['close']) - row['low']
    total_range = row['high'] - row['low']
    
    return {
        'body': body,
        'upper_shadow': upper_shadow,
        'lower_shadow': lower_shadow,
        'total_range': total_range,
        'is_bullish': row['close'] > row['open']
    }


def detect_doji(df: pd.DataFrame, tolerance: float = 0.001) -> List[Dict]:
    """
    도지 패턴을 감지합니다 (시가 ≈ 종가).
    """
    patterns = []
    
    for i in range(len(df)):
        row = df.iloc[i]
        props = _get_candle_properties(row)
        
        # 시가와 종가가 거의 같음
        if props['total_range'] > 0 and props['body'] / props['total_range'] < tolerance:
            patterns.append({
                'pattern_name': 'doji',
                'index': int(i),
                'price': float(row['close']),
                'signal': 'neutral',
                'strength': 'medium',
                'reliability': 0.6,
                'context': 'indecision'
            })
    
    return patterns


def detect_hammer(df: pd.DataFrame) -> List[Dict]:
    """망치 패턴을 감지합니다 (긴 하단 꼬리 + 작은 몸통)."""
    patterns = []
    
    for i in range(len(df)):
        row = df.iloc[i]
        props = _get_candle_properties(row)
        
        if props['total_range'] == 0:
            continue
        
        # 긴 하단 꼬리 (전체 범위의 2/3 이상)
        # 작은 몸통 (전체 범위의 1/3 이하)
        # 상단 꼬리 거의 없음
        if (props['lower_shadow'] > props['total_range'] * 0.66 and
            props['body'] < props['total_range'] * 0.33 and
            props['upper_shadow'] < props['total_range'] * 0.1):
            
            # 하락 추세에서 나타나면 강세 반전
            patterns.append({
                'pattern_name': 'hammer',
                'index': int(i),
                'price': float(row['close']),
                'signal': 'buy',
                'strength': 'strong',
                'reliability': 0.75,
                'context': 'bullish_reversal'
            })
    
    return patterns


def detect_inverted_hammer(df: pd.DataFrame) -> List[Dict]:
    """역망치 패턴을 감지합니다."""
    patterns = []
    
    for i in range(len(df)):
        row = df.iloc[i]
        props = _get_candle_properties(row)
        
        if props['total_range'] == 0:
            continue
        
        # 긴 상단 꼬리, 작은 몸통, 하단 꼬리 거의 없음
        if (props['upper_shadow'] > props['total_range'] * 0.66 and
            props['body'] < props['total_range'] * 0.33 and
            props['lower_shadow'] < props['total_range'] * 0.1):
            
            patterns.append({
                'pattern_name': 'inverted_hammer',
                'index': int(i),
                'price': float(row['close']),
                'signal': 'buy',
                'strength': 'medium',
                'reliability': 0.65,
                'context': 'bullish_reversal'
            })
    
    return patterns


def detect_shooting_star(df: pd.DataFrame) -> List[Dict]:
    """슈팅스타 패턴을 감지합니다 (긴 상단 꼬리 + 작은 몸통)."""
    patterns = []
    
    for i in range(len(df)):
        row = df.iloc[i]
        props = _get_candle_properties(row)
        
        if props['total_range'] == 0:
            continue
        
        # 역망치와 비슷하지만 상승 추세 끝에서 나타나면 약세
        if (props['upper_shadow'] > props['total_range'] * 0.66 and
            props['body'] < props['total_range'] * 0.33 and
            props['lower_shadow'] < props['total_range'] * 0.1):
            
            patterns.append({
                'pattern_name': 'shooting_star',
                'index': int(i),
                'price': float(row['close']),
                'signal': 'sell',
                'strength': 'strong',
                'reliability': 0.75,
                'context': 'bearish_reversal'
            })
    
    return patterns


def detect_hanging_man(df: pd.DataFrame) -> List[Dict]:
    """행잉맨 패턴을 감지합니다."""
    patterns = []
    
    for i in range(len(df)):
        row = df.iloc[i]
        props = _get_candle_properties(row)
        
        if props['total_range'] == 0:
            continue
        
        # 망치와 모양은 같지만 상승 추세 끝에서 나타나면 약세
        if (props['lower_shadow'] > props['total_range'] * 0.66 and
            props['body'] < props['total_range'] * 0.33 and
            props['upper_shadow'] < props['total_range'] * 0.1):
            
            patterns.append({
                'pattern_name': 'hanging_man',
                'index': int(i),
                'price': float(row['close']),
                'signal': 'sell',
                'strength': 'medium',
                'reliability': 0.65,
                'context': 'bearish_reversal'
            })
    
    return patterns


def detect_marubozu(df: pd.DataFrame) -> List[Dict]:
    """마루보주 패턴을 감지합니다 (꼬리 없는 캔들)."""
    patterns = []
    
    for i in range(len(df)):
        row = df.iloc[i]
        props = _get_candle_properties(row)
        
        if props['total_range'] == 0:
            continue
        
        # 몸통이 거의 전체 범위 (95% 이상)
        if props['body'] / props['total_range'] > 0.95:
            signal = 'buy' if props['is_bullish'] else 'sell'
            pattern_type = 'bullish_marubozu' if props['is_bullish'] else 'bearish_marubozu'
            
            patterns.append({
                'pattern_name': pattern_type,
                'index': int(i),
                'price': float(row['close']),
                'signal': signal,
                'strength': 'strong',
                'reliability': 0.7,
                'context': 'strong_trend'
            })
    
    return patterns


def detect_engulfing(df: pd.DataFrame) -> List[Dict]:
    """
    엔걸핑 패턴을 감지합니다 (강세/약세).
    """
    patterns = []
    
    for i in range(1, len(df)):
        prev_row = df.iloc[i-1]
        curr_row = df.iloc[i]
        
        prev_props = _get_candle_properties(prev_row)
        curr_props = _get_candle_properties(curr_row)
        
        prev_body_top = max(prev_row['open'], prev_row['close'])
        prev_body_bottom = min(prev_row['open'], prev_row['close'])
        curr_body_top = max(curr_row['open'], curr_row['close'])
        curr_body_bottom = min(curr_row['open'], curr_row['close'])
        
        # 강세 엔걸핑: 이전 음봉을 완전히 감싸는 양봉
        if (not prev_props['is_bullish'] and curr_props['is_bullish'] and
            curr_body_bottom < prev_body_bottom and curr_body_top > prev_body_top):
            
            patterns.append({
                'pattern_name': 'bullish_engulfing',
                'candles': [i-1, i],
                'index': int(i),
                'price': float(curr_row['close']),
                'signal': 'buy',
                'strength': 'strong',
                'reliability': 0.8,
                'context': 'bullish_reversal'
            })
        
        # 약세 엔걸핑: 이전 양봉을 완전히 감싸는 음봉
        elif (prev_props['is_bullish'] and not curr_props['is_bullish'] and
              curr_body_top > prev_body_top and curr_body_bottom < prev_body_bottom):
            
            patterns.append({
                'pattern_name': 'bearish_engulfing',
                'candles': [i-1, i],
                'index': int(i),
                'price': float(curr_row['close']),
                'signal': 'sell',
                'strength': 'strong',
                'reliability': 0.8,
                'context': 'bearish_reversal'
            })
    
    return patterns


def detect_harami(df: pd.DataFrame) -> List[Dict]:
    """하라미 패턴을 감지합니다 (큰 캔들 안에 작은 캔들)."""
    patterns = []
    
    for i in range(1, len(df)):
        prev_row = df.iloc[i-1]
        curr_row = df.iloc[i]
        
        prev_props = _get_candle_properties(prev_row)
        curr_props = _get_candle_properties(curr_row)
        
        prev_body_top = max(prev_row['open'], prev_row['close'])
        prev_body_bottom = min(prev_row['open'], prev_row['close'])
        curr_body_top = max(curr_row['open'], curr_row['close'])
        curr_body_bottom = min(curr_row['open'], curr_row['close'])
        
        # 현재 캔들이 이전 캔들 몸통 안에 포함
        if (curr_body_top < prev_body_top and curr_body_bottom > prev_body_bottom):
            
            if not prev_props['is_bullish'] and curr_props['is_bullish']:
                pattern_type = 'bullish_harami'
                signal = 'buy'
            elif prev_props['is_bullish'] and not curr_props['is_bullish']:
                pattern_type = 'bearish_harami'
                signal = 'sell'
            else:
                continue
            
            patterns.append({
                'pattern_name': pattern_type,
                'candles': [i-1, i],
                'index': int(i),
                'price': float(curr_row['close']),
                'signal': signal,
                'strength': 'medium',
                'reliability': 0.7,
                'context': 'reversal'
            })
    
    return patterns


def detect_piercing_dark_cloud(df: pd.DataFrame) -> List[Dict]:
    """피어싱 패턴과 암운 패턴을 감지합니다."""
    patterns = []
    
    for i in range(1, len(df)):
        prev_row = df.iloc[i-1]
        curr_row = df.iloc[i]
        
        prev_props = _get_candle_properties(prev_row)
        curr_props = _get_candle_properties(curr_row)
        
        prev_mid = (prev_row['open'] + prev_row['close']) / 2
        
        # 피어싱 패턴: 음봉 후 양봉이 50% 이상 회복
        if (not prev_props['is_bullish'] and curr_props['is_bullish'] and
            curr_row['close'] > prev_mid and curr_row['open'] < prev_row['close']):
            
            patterns.append({
                'pattern_name': 'piercing_pattern',
                'candles': [i-1, i],
                'index': int(i),
                'price': float(curr_row['close']),
                'signal': 'buy',
                'strength': 'strong',
                'reliability': 0.75,
                'context': 'bullish_reversal'
            })
        
        # 암운 패턴: 양봉 후 음봉이 50% 이상 하락
        elif (prev_props['is_bullish'] and not curr_props['is_bullish'] and
              curr_row['close'] < prev_mid and curr_row['open'] > prev_row['close']):
            
            patterns.append({
                'pattern_name': 'dark_cloud_cover',
                'candles': [i-1, i],
                'index': int(i),
                'price': float(curr_row['close']),
                'signal': 'sell',
                'strength': 'strong',
                'reliability': 0.75,
                'context': 'bearish_reversal'
            })
    
    return patterns


def detect_tweezer(df: pd.DataFrame) -> List[Dict]:
    """트위저 탑/바텀 패턴을 감지합니다."""
    patterns = []
    
    for i in range(1, len(df)):
        prev_row = df.iloc[i-1]
        curr_row = df.iloc[i]
        
        # 트위저 탑: 두 캔들의 고점이 거의 같음
        if abs(prev_row['high'] - curr_row['high']) / prev_row['high'] < 0.001:
            patterns.append({
                'pattern_name': 'tweezer_top',
                'candles': [i-1, i],
                'index': int(i),
                'price': float(curr_row['high']),
                'signal': 'sell',
                'strength': 'medium',
                'reliability': 0.7,
                'context': 'bearish_reversal'
            })
        
        # 트위저 바텀: 두 캔들의 저점이 거의 같음
        if abs(prev_row['low'] - curr_row['low']) / prev_row['low'] < 0.001:
            patterns.append({
                'pattern_name': 'tweezer_bottom',
                'candles': [i-1, i],
                'index': int(i),
                'price': float(curr_row['low']),
                'signal': 'buy',
                'strength': 'medium',
                'reliability': 0.7,
                'context': 'bullish_reversal'
            })
    
    return patterns


def detect_morning_star(df: pd.DataFrame) -> List[Dict]:
    """모닝스타 패턴을 감지합니다 (3개 캔들)."""
    patterns = []
    
    for i in range(2, len(df)):
        first = df.iloc[i-2]
        second = df.iloc[i-1]
        third = df.iloc[i]
        
        first_props = _get_candle_properties(first)
        second_props = _get_candle_properties(second)
        third_props = _get_candle_properties(third)
        
        # 1. 큰 음봉
        # 2. 작은 캔들 (도지 또는 작은 몸통)
        # 3. 큰 양봉
        if (not first_props['is_bullish'] and
            first_props['body'] > second_props['body'] * 2 and
            third_props['is_bullish'] and
            third_props['body'] > second_props['body'] * 2):
            
            # 세 번째 캔들이 첫 번째 캔들의 50% 이상 회복
            if third['close'] > (first['open'] + first['close']) / 2:
                patterns.append({
                    'pattern_name': 'morning_star',
                    'candles': [i-2, i-1, i],
                    'index': int(i),
                    'price': float(third['close']),
                    'signal': 'buy',
                    'strength': 'very_strong',
                    'reliability': 0.85,
                    'context': 'bullish_reversal'
                })
    
    return patterns


def detect_evening_star(df: pd.DataFrame) -> List[Dict]:
    """이브닝스타 패턴을 감지합니다 (3개 캔들)."""
    patterns = []
    
    for i in range(2, len(df)):
        first = df.iloc[i-2]
        second = df.iloc[i-1]
        third = df.iloc[i]
        
        first_props = _get_candle_properties(first)
        second_props = _get_candle_properties(second)
        third_props = _get_candle_properties(third)
        
        # 1. 큰 양봉
        # 2. 작은 캔들
        # 3. 큰 음봉
        if (first_props['is_bullish'] and
            first_props['body'] > second_props['body'] * 2 and
            not third_props['is_bullish'] and
            third_props['body'] > second_props['body'] * 2):
            
            # 세 번째 캔들이 첫 번째 캔들의 50% 이상 하락
            if third['close'] < (first['open'] + first['close']) / 2:
                patterns.append({
                    'pattern_name': 'evening_star',
                    'candles': [i-2, i-1, i],
                    'index': int(i),
                    'price': float(third['close']),
                    'signal': 'sell',
                    'strength': 'very_strong',
                    'reliability': 0.85,
                    'context': 'bearish_reversal'
                })
    
    return patterns


def detect_three_white_soldiers(df: pd.DataFrame) -> List[Dict]:
    """세 백병사 패턴을 감지합니다 (3개 연속 상승 캔들)."""
    patterns = []
    
    for i in range(2, len(df)):
        first = df.iloc[i-2]
        second = df.iloc[i-1]
        third = df.iloc[i]
        
        first_props = _get_candle_properties(first)
        second_props = _get_candle_properties(second)
        third_props = _get_candle_properties(third)
        
        # 3개 모두 양봉이고 연속적으로 상승
        if (first_props['is_bullish'] and second_props['is_bullish'] and third_props['is_bullish'] and
            second['close'] > first['close'] and third['close'] > second['close'] and
            second['open'] > first['open'] and third['open'] > second['open']):
            
            patterns.append({
                'pattern_name': 'three_white_soldiers',
                'candles': [i-2, i-1, i],
                'index': int(i),
                'price': float(third['close']),
                'signal': 'buy',
                'strength': 'very_strong',
                'reliability': 0.8,
                'context': 'strong_uptrend'
            })
    
    return patterns


def detect_three_black_crows(df: pd.DataFrame) -> List[Dict]:
    """세 까마귀 패턴을 감지합니다 (3개 연속 하락 캔들)."""
    patterns = []
    
    for i in range(2, len(df)):
        first = df.iloc[i-2]
        second = df.iloc[i-1]
        third = df.iloc[i]
        
        first_props = _get_candle_properties(first)
        second_props = _get_candle_properties(second)
        third_props = _get_candle_properties(third)
        
        # 3개 모두 음봉이고 연속적으로 하락
        if (not first_props['is_bullish'] and not second_props['is_bullish'] and not third_props['is_bullish'] and
            second['close'] < first['close'] and third['close'] < second['close'] and
            second['open'] < first['open'] and third['open'] < second['open']):
            
            patterns.append({
                'pattern_name': 'three_black_crows',
                'candles': [i-2, i-1, i],
                'index': int(i),
                'price': float(third['close']),
                'signal': 'sell',
                'strength': 'very_strong',
                'reliability': 0.8,
                'context': 'strong_downtrend'
            })
    
    return patterns


def analyze_all_candlestick_patterns(df: pd.DataFrame) -> Dict:
    """
    모든 캔들스틱 패턴을 분석합니다.
    
    Args:
        df: OHLCV 데이터프레임
        
    Returns:
        모든 패턴 분석 결과
    """
    logger.info("Analyzing candlestick patterns...")
    
    results = {
        'doji': detect_doji(df),
        'hammer': detect_hammer(df),
        'inverted_hammer': detect_inverted_hammer(df),
        'shooting_star': detect_shooting_star(df),
        'hanging_man': detect_hanging_man(df),
        'marubozu': detect_marubozu(df),
        'engulfing': detect_engulfing(df),
        'harami': detect_harami(df),
        'piercing_dark_cloud': detect_piercing_dark_cloud(df),
        'tweezer': detect_tweezer(df),
        'morning_star': detect_morning_star(df),
        'evening_star': detect_evening_star(df),
        'three_white_soldiers': detect_three_white_soldiers(df),
        'three_black_crows': detect_three_black_crows(df),
    }
    
    return results
