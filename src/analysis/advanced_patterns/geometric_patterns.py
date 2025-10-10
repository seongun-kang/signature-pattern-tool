"""
기하학적 차트 패턴 감지 모듈.

헤드앤숄더, 더블탑/바텀, 삼각수렴, 플래그, 페넌트, 컵앤핸들 등
주요 차트 패턴을 자동으로 감지합니다.
"""
from __future__ import annotations

import logging
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from scipy.signal import argrelextrema

logger = logging.getLogger(__name__)


def detect_head_and_shoulders(df: pd.DataFrame, window: int = 5) -> Optional[Dict]:
    """
    헤드앤숄더 패턴을 감지합니다.
    
    Args:
        df: OHLCV 데이터프레임
        window: 고점을 찾기 위한 윈도우 크기
        
    Returns:
        패턴 정보 또는 None
    """
    if len(df) < window * 10:
        return None
    
    try:
        # 고점 찾기
        highs = df['high'].values
        high_peaks_idx = argrelextrema(highs, np.greater, order=window)[0]
        
        if len(high_peaks_idx) < 3:
            return None
        
        # 최근 3개의 고점 가져오기
        recent_peaks = high_peaks_idx[-3:]
        if len(recent_peaks) < 3:
            return None
        
        left_shoulder_idx, head_idx, right_shoulder_idx = recent_peaks
        
        left_shoulder = highs[left_shoulder_idx]
        head = highs[head_idx]
        right_shoulder = highs[right_shoulder_idx]
        
        # 헤드앤숄더 조건 확인
        # 1. 머리가 가장 높아야 함
        if head <= left_shoulder or head <= right_shoulder:
            return None
        
        # 2. 양 어깨가 비슷한 높이 (±5%)
        shoulder_diff = abs(left_shoulder - right_shoulder) / left_shoulder
        if shoulder_diff > 0.05:
            return None
        
        # 3. 머리가 어깨보다 충분히 높아야 함 (최소 3%)
        if (head - left_shoulder) / left_shoulder < 0.03:
            return None
        
        # 넥라인 계산 (좌어깨와 머리 사이 저점, 머리와 우어깨 사이 저점)
        left_valley_idx = df.iloc[left_shoulder_idx:head_idx]['low'].idxmin()
        right_valley_idx = df.iloc[head_idx:right_shoulder_idx]['low'].idxmin()
        
        left_valley = df.loc[left_valley_idx, 'low']
        right_valley = df.loc[right_valley_idx, 'low']
        
        # 넥라인 (두 저점을 잇는 선)
        neckline = (left_valley + right_valley) / 2
        
        # 목표가: 넥라인 - (머리 - 넥라인)
        target_price = neckline - (head - neckline)
        
        # 현재 가격이 넥라인 아래로 내려갔는지 확인 (브레이크아웃 확인)
        current_price = df['close'].iloc[-1]
        breakout_confirmed = current_price < neckline * 0.99  # 1% 여유
        
        # 신뢰도 계산
        shoulder_similarity = 1 - shoulder_diff
        head_prominence = (head - max(left_shoulder, right_shoulder)) / head
        confidence = (shoulder_similarity * 0.5 + head_prominence * 0.5)
        
        return {
            'pattern_type': 'head_and_shoulders',
            'confidence': float(confidence),
            'neckline': float(neckline),
            'left_shoulder': {
                'price': float(left_shoulder),
                'index': int(left_shoulder_idx)
            },
            'head': {
                'price': float(head),
                'index': int(head_idx)
            },
            'right_shoulder': {
                'price': float(right_shoulder),
                'index': int(right_shoulder_idx)
            },
            'target_price': float(target_price),
            'breakout_confirmed': breakout_confirmed,
            'signal': 'sell' if breakout_confirmed else 'watch',
            'current_price': float(current_price)
        }
    
    except Exception as e:
        logger.warning(f"Error detecting head and shoulders: {e}")
        return None


def detect_inverse_head_and_shoulders(df: pd.DataFrame, window: int = 5) -> Optional[Dict]:
    """
    역 헤드앤숄더 패턴을 감지합니다.
    
    Args:
        df: OHLCV 데이터프레임
        window: 저점을 찾기 위한 윈도우 크기
        
    Returns:
        패턴 정보 또는 None
    """
    if len(df) < window * 10:
        return None
    
    try:
        # 저점 찾기
        lows = df['low'].values
        low_peaks_idx = argrelextrema(lows, np.less, order=window)[0]
        
        if len(low_peaks_idx) < 3:
            return None
        
        # 최근 3개의 저점 가져오기
        recent_valleys = low_peaks_idx[-3:]
        if len(recent_valleys) < 3:
            return None
        
        left_shoulder_idx, head_idx, right_shoulder_idx = recent_valleys
        
        left_shoulder = lows[left_shoulder_idx]
        head = lows[head_idx]
        right_shoulder = lows[right_shoulder_idx]
        
        # 역 헤드앤숄더 조건 확인
        # 1. 머리가 가장 낮아야 함
        if head >= left_shoulder or head >= right_shoulder:
            return None
        
        # 2. 양 어깨가 비슷한 높이 (±5%)
        shoulder_diff = abs(left_shoulder - right_shoulder) / left_shoulder
        if shoulder_diff > 0.05:
            return None
        
        # 3. 머리가 어깨보다 충분히 낮아야 함 (최소 3%)
        if (left_shoulder - head) / left_shoulder < 0.03:
            return None
        
        # 넥라인 계산 (좌어깨와 머리 사이 고점, 머리와 우어깨 사이 고점)
        left_peak_idx = df.iloc[left_shoulder_idx:head_idx]['high'].idxmax()
        right_peak_idx = df.iloc[head_idx:right_shoulder_idx]['high'].idxmax()
        
        left_peak = df.loc[left_peak_idx, 'high']
        right_peak = df.loc[right_peak_idx, 'high']
        
        # 넥라인 (두 고점을 잇는 선)
        neckline = (left_peak + right_peak) / 2
        
        # 목표가: 넥라인 + (넥라인 - 머리)
        target_price = neckline + (neckline - head)
        
        # 현재 가격이 넥라인 위로 올라갔는지 확인 (브레이크아웃 확인)
        current_price = df['close'].iloc[-1]
        breakout_confirmed = current_price > neckline * 1.01  # 1% 여유
        
        # 신뢰도 계산
        shoulder_similarity = 1 - shoulder_diff
        head_prominence = (min(left_shoulder, right_shoulder) - head) / min(left_shoulder, right_shoulder)
        confidence = (shoulder_similarity * 0.5 + head_prominence * 0.5)
        
        return {
            'pattern_type': 'inverse_head_and_shoulders',
            'confidence': float(confidence),
            'neckline': float(neckline),
            'left_shoulder': {
                'price': float(left_shoulder),
                'index': int(left_shoulder_idx)
            },
            'head': {
                'price': float(head),
                'index': int(head_idx)
            },
            'right_shoulder': {
                'price': float(right_shoulder),
                'index': int(right_shoulder_idx)
            },
            'target_price': float(target_price),
            'breakout_confirmed': breakout_confirmed,
            'signal': 'buy' if breakout_confirmed else 'watch',
            'current_price': float(current_price)
        }
    
    except Exception as e:
        logger.warning(f"Error detecting inverse head and shoulders: {e}")
        return None


def detect_double_top_bottom(df: pd.DataFrame, tolerance: float = 0.02) -> List[Dict]:
    """
    더블탑/더블바텀 패턴을 감지합니다.
    
    Args:
        df: OHLCV 데이터프레임
        tolerance: 두 고점/저점이 같다고 판단하는 허용 오차 (2%)
        
    Returns:
        감지된 패턴 리스트
    """
    patterns = []
    
    if len(df) < 20:
        return patterns
    
    try:
        # 더블탑 감지
        highs = df['high'].values
        high_peaks_idx = argrelextrema(highs, np.greater, order=5)[0]
        
        if len(high_peaks_idx) >= 2:
            for i in range(len(high_peaks_idx) - 1):
                first_peak_idx = high_peaks_idx[i]
                second_peak_idx = high_peaks_idx[i + 1]
                
                first_peak = highs[first_peak_idx]
                second_peak = highs[second_peak_idx]
                
                # 두 고점이 비슷한지 확인
                if abs(first_peak - second_peak) / first_peak <= tolerance:
                    # 중간 저점 찾기
                    valley_idx = df.iloc[first_peak_idx:second_peak_idx]['low'].idxmin()
                    valley = df.loc[valley_idx, 'low']
                    
                    # 넥라인
                    neckline = valley
                    
                    # 목표가
                    target_price = neckline - (first_peak - neckline)
                    
                    # 브레이크아웃 확인
                    current_price = df['close'].iloc[-1]
                    breakout_confirmed = current_price < neckline * 0.99
                    
                    patterns.append({
                        'pattern_type': 'double_top',
                        'confidence': 0.75,
                        'first_peak': {'price': float(first_peak), 'index': int(first_peak_idx)},
                        'second_peak': {'price': float(second_peak), 'index': int(second_peak_idx)},
                        'neckline': float(neckline),
                        'target_price': float(target_price),
                        'breakout_confirmed': breakout_confirmed,
                        'signal': 'sell' if breakout_confirmed else 'watch'
                    })
        
        # 더블바텀 감지
        lows = df['low'].values
        low_peaks_idx = argrelextrema(lows, np.less, order=5)[0]
        
        if len(low_peaks_idx) >= 2:
            for i in range(len(low_peaks_idx) - 1):
                first_valley_idx = low_peaks_idx[i]
                second_valley_idx = low_peaks_idx[i + 1]
                
                first_valley = lows[first_valley_idx]
                second_valley = lows[second_valley_idx]
                
                # 두 저점이 비슷한지 확인
                if abs(first_valley - second_valley) / first_valley <= tolerance:
                    # 중간 고점 찾기
                    peak_idx = df.iloc[first_valley_idx:second_valley_idx]['high'].idxmax()
                    peak = df.loc[peak_idx, 'high']
                    
                    # 넥라인
                    neckline = peak
                    
                    # 목표가
                    target_price = neckline + (neckline - first_valley)
                    
                    # 브레이크아웃 확인
                    current_price = df['close'].iloc[-1]
                    breakout_confirmed = current_price > neckline * 1.01
                    
                    patterns.append({
                        'pattern_type': 'double_bottom',
                        'confidence': 0.75,
                        'first_valley': {'price': float(first_valley), 'index': int(first_valley_idx)},
                        'second_valley': {'price': float(second_valley), 'index': int(second_valley_idx)},
                        'neckline': float(neckline),
                        'target_price': float(target_price),
                        'breakout_confirmed': breakout_confirmed,
                        'signal': 'buy' if breakout_confirmed else 'watch'
                    })
    
    except Exception as e:
        logger.warning(f"Error detecting double top/bottom: {e}")
    
    return patterns


def detect_triple_top_bottom(df: pd.DataFrame, tolerance: float = 0.02) -> List[Dict]:
    """트리플탑/트리플바텀 패턴을 감지합니다."""
    patterns = []
    
    if len(df) < 30:
        return patterns
    
    try:
        # 트리플탑: 3개의 비슷한 고점
        highs = df['high'].values
        high_peaks_idx = argrelextrema(highs, np.greater, order=5)[0]
        
        if len(high_peaks_idx) >= 3:
            for i in range(len(high_peaks_idx) - 2):
                peaks = [high_peaks_idx[i], high_peaks_idx[i+1], high_peaks_idx[i+2]]
                peak_values = [highs[p] for p in peaks]
                
                # 모든 고점이 비슷한지 확인
                avg_peak = np.mean(peak_values)
                if all(abs(p - avg_peak) / avg_peak <= tolerance for p in peak_values):
                    neckline = df.iloc[peaks[0]:peaks[2]]['low'].min()
                    patterns.append({
                        'pattern_type': 'triple_top',
                        'confidence': 0.8,
                        'peaks': [{'price': float(highs[p]), 'index': int(p)} for p in peaks],
                        'neckline': float(neckline),
                        'signal': 'sell'
                    })
        
        # 트리플바텀: 3개의 비슷한 저점
        lows = df['low'].values
        low_peaks_idx = argrelextrema(lows, np.less, order=5)[0]
        
        if len(low_peaks_idx) >= 3:
            for i in range(len(low_peaks_idx) - 2):
                valleys = [low_peaks_idx[i], low_peaks_idx[i+1], low_peaks_idx[i+2]]
                valley_values = [lows[v] for v in valleys]
                
                avg_valley = np.mean(valley_values)
                if all(abs(v - avg_valley) / avg_valley <= tolerance for v in valley_values):
                    neckline = df.iloc[valleys[0]:valleys[2]]['high'].max()
                    patterns.append({
                        'pattern_type': 'triple_bottom',
                        'confidence': 0.8,
                        'valleys': [{'price': float(lows[v]), 'index': int(v)} for v in valleys],
                        'neckline': float(neckline),
                        'signal': 'buy'
                    })
    
    except Exception as e:
        logger.warning(f"Error detecting triple top/bottom: {e}")
    
    return patterns


def detect_triangles(df: pd.DataFrame, window: int = 10) -> List[Dict]:
    """
    삼각수렴 패턴을 감지합니다 (대칭, 상승, 하락).
    """
    patterns = []
    
    if len(df) < window * 3:
        return patterns
    
    try:
        recent_data = df.iloc[-100:]
        highs = recent_data['high'].values
        lows = recent_data['low'].values
        
        # 고점과 저점의 추세 계산
        high_peaks_idx = argrelextrema(highs, np.greater, order=5)[0]
        low_peaks_idx = argrelextrema(lows, np.less, order=5)[0]
        
        if len(high_peaks_idx) >= 2 and len(low_peaks_idx) >= 2:
            # 고점 추세선
            high_slope = np.polyfit(high_peaks_idx, highs[high_peaks_idx], 1)[0]
            # 저점 추세선
            low_slope = np.polyfit(low_peaks_idx, lows[low_peaks_idx], 1)[0]
            
            # 대칭 삼각형: 고점 하락 + 저점 상승
            if high_slope < 0 and low_slope > 0:
                patterns.append({
                    'pattern_type': 'symmetrical_triangle',
                    'confidence': 0.7,
                    'upper_trendline_slope': float(high_slope),
                    'lower_trendline_slope': float(low_slope),
                    'signal': 'watch'  # 돌파 방향 대기
                })
            
            # 상승 삼각형: 고점 수평 + 저점 상승
            elif abs(high_slope) < 0.001 and low_slope > 0:
                patterns.append({
                    'pattern_type': 'ascending_triangle',
                    'confidence': 0.75,
                    'signal': 'buy'  # 상승 확률 높음
                })
            
            # 하락 삼각형: 고점 하락 + 저점 수평
            elif high_slope < 0 and abs(low_slope) < 0.001:
                patterns.append({
                    'pattern_type': 'descending_triangle',
                    'confidence': 0.75,
                    'signal': 'sell'  # 하락 확률 높음
                })
    
    except Exception as e:
        logger.warning(f"Error detecting triangles: {e}")
    
    return patterns


def detect_flag_pennant(df: pd.DataFrame, lookback: int = 50) -> List[Dict]:
    """
    플래그/페넌트 패턴을 감지합니다.
    """
    patterns = []
    
    if len(df) < lookback:
        return patterns
    
    try:
        recent = df.iloc[-lookback:]
        
        # 급등/급락 확인 (깃대)
        price_change = (recent['close'].iloc[-1] - recent['close'].iloc[0]) / recent['close'].iloc[0]
        
        # 급등/급락이 있었는지 확인 (최소 5%)
        if abs(price_change) > 0.05:
            # 최근 20개 캔들의 변동성 확인 (깃발/페넌트)
            consolidation = recent.iloc[-20:]
            volatility = (consolidation['high'].max() - consolidation['low'].min()) / consolidation['close'].mean()
            
            # 작은 변동성 (조정 구간)
            if volatility < 0.1:
                if price_change > 0:
                    patterns.append({
                        'pattern_type': 'bull_flag',
                        'confidence': 0.7,
                        'pole_height': float(abs(price_change)),
                        'signal': 'buy'
                    })
                else:
                    patterns.append({
                        'pattern_type': 'bear_flag',
                        'confidence': 0.7,
                        'pole_height': float(abs(price_change)),
                        'signal': 'sell'
                    })
    
    except Exception as e:
        logger.warning(f"Error detecting flag/pennant: {e}")
    
    return patterns


def detect_cup_and_handle(df: pd.DataFrame, min_cup_depth: float = 0.1) -> Optional[Dict]:
    """
    컵앤핸들 패턴을 감지합니다.
    """
    if len(df) < 50:
        return None
    
    try:
        recent = df.iloc[-100:]
        
        # 컵: U자 형태 찾기
        first_third = recent.iloc[:33]['high'].max()
        middle_third_low = recent.iloc[33:66]['low'].min()
        last_third = recent.iloc[66:]['high'].max()
        
        # 컵 깊이 확인
        cup_depth = (first_third - middle_third_low) / first_third
        
        if cup_depth >= min_cup_depth:
            # 양쪽 끝이 비슷한 높이
            if abs(first_third - last_third) / first_third < 0.05:
                # 핸들: 최근 작은 하락
                handle_data = recent.iloc[-20:]
                handle_drop = (handle_data['high'].max() - handle_data['low'].min()) / handle_data['high'].max()
                
                if 0.02 < handle_drop < 0.10:  # 2-10% 하락
                    return {
                        'pattern_type': 'cup_and_handle',
                        'confidence': 0.8,
                        'cup_depth': float(cup_depth),
                        'breakout_level': float(first_third),
                        'target_price': float(first_third + (first_third - middle_third_low)),
                        'signal': 'buy'
                    }
    
    except Exception as e:
        logger.warning(f"Error detecting cup and handle: {e}")
    
    return None


def detect_wedges(df: pd.DataFrame, window: int = 10) -> List[Dict]:
    """
    상승/하락 쐐기형 패턴을 감지합니다.
    """
    patterns = []
    
    if len(df) < window * 3:
        return patterns
    
    try:
        recent = df.iloc[-100:]
        highs = recent['high'].values
        lows = recent['low'].values
        
        high_peaks_idx = argrelextrema(highs, np.greater, order=5)[0]
        low_peaks_idx = argrelextrema(lows, np.less, order=5)[0]
        
        if len(high_peaks_idx) >= 2 and len(low_peaks_idx) >= 2:
            high_slope = np.polyfit(high_peaks_idx, highs[high_peaks_idx], 1)[0]
            low_slope = np.polyfit(low_peaks_idx, lows[low_peaks_idx], 1)[0]
            
            # 상승 쐐기: 둘 다 상승하지만 수렴
            if high_slope > 0 and low_slope > 0 and low_slope > high_slope:
                patterns.append({
                    'pattern_type': 'rising_wedge',
                    'confidence': 0.7,
                    'signal': 'sell'  # 하락 반전
                })
            
            # 하락 쐐기: 둘 다 하락하지만 수렴
            elif high_slope < 0 and low_slope < 0 and abs(low_slope) > abs(high_slope):
                patterns.append({
                    'pattern_type': 'falling_wedge',
                    'confidence': 0.7,
                    'signal': 'buy'  # 상승 반전
                })
    
    except Exception as e:
        logger.warning(f"Error detecting wedges: {e}")
    
    return patterns


def detect_rectangle(df: pd.DataFrame, tolerance: float = 0.02) -> Optional[Dict]:
    """
    직사각형/박스권 패턴을 감지합니다.
    """
    if len(df) < 20:
        return None
    
    try:
        recent = df.iloc[-50:]
        
        # 저항선과 지지선
        resistance = recent['high'].quantile(0.95)
        support = recent['low'].quantile(0.05)
        
        # 박스 내에서 거래되는지 확인
        in_range = recent[(recent['high'] <= resistance * (1 + tolerance)) &
                         (recent['low'] >= support * (1 - tolerance))]
        
        # 80% 이상이 박스 내에 있으면 박스권
        if len(in_range) / len(recent) > 0.8:
            current_price = df['close'].iloc[-1]
            
            return {
                'pattern_type': 'rectangle',
                'confidence': 0.75,
                'resistance': float(resistance),
                'support': float(support),
                'current_price': float(current_price),
                'signal': 'watch'  # 돌파/이탈 대기
            }
    
    except Exception as e:
        logger.warning(f"Error detecting rectangle: {e}")
    
    return None


def detect_gaps(df: pd.DataFrame, min_gap_pct: float = 0.01) -> List[Dict]:
    """
    갭 패턴을 감지하고 분류합니다 (돌파 갭, 계속 갭, 탈진 갭).
    """
    gaps = []
    
    if len(df) < 10:
        return gaps
    
    try:
        for i in range(1, len(df)):
            prev_close = df['close'].iloc[i-1]
            curr_open = df['open'].iloc[i]
            
            # 갭 크기
            gap_size = abs(curr_open - prev_close) / prev_close
            
            if gap_size >= min_gap_pct:
                gap_type = 'unknown'
                
                # 갭 방향
                gap_direction = 'up' if curr_open > prev_close else 'down'
                
                # 간단한 분류 (위치 기반)
                if i < len(df) * 0.3:
                    gap_type = 'breakaway'  # 초반 갭: 돌파
                elif i < len(df) * 0.7:
                    gap_type = 'continuation'  # 중반 갭: 계속
                else:
                    gap_type = 'exhaustion'  # 후반 갭: 탈진
                
                gaps.append({
                    'type': gap_type,
                    'direction': gap_direction,
                    'gap_size_pct': float(gap_size * 100),
                    'index': int(i),
                    'price_before': float(prev_close),
                    'price_after': float(curr_open),
                    'filled': bool(int(df['low'].iloc[i:].min() <= prev_close if gap_direction == 'up' 
                                  else df['high'].iloc[i:].max() >= prev_close))
                })
    
    except Exception as e:
        logger.warning(f"Error detecting gaps: {e}")
    
    return gaps


def analyze_all_geometric_patterns(df: pd.DataFrame) -> Dict:
    """
    모든 기하학적 패턴을 분석합니다.
    
    Args:
        df: OHLCV 데이터프레임
        
    Returns:
        모든 패턴 분석 결과
    """
    logger.info("Analyzing geometric patterns...")
    
    results = {
        'head_and_shoulders': detect_head_and_shoulders(df),
        'inverse_head_and_shoulders': detect_inverse_head_and_shoulders(df),
        'double_patterns': detect_double_top_bottom(df),
        'triple_patterns': detect_triple_top_bottom(df),
        'triangles': detect_triangles(df),
        'flags_pennants': detect_flag_pennant(df),
        'cup_and_handle': detect_cup_and_handle(df),
        'wedges': detect_wedges(df),
        'rectangle': detect_rectangle(df),
        'gaps': detect_gaps(df),
    }
    
    return results

