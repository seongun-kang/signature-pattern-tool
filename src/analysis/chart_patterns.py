"""
차트 패턴 감지 모듈.

지지/저항선, 추세선, 브레이크아웃 등 기본적인 차트 패턴을 감지합니다.
"""
from __future__ import annotations

import logging
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from scipy.signal import find_peaks, argrelextrema


def detect_support_resistance(
    df: pd.DataFrame,
    window: int = 20,
    num_levels: int = 5
) -> Dict[str, List[float]]:
    """
    지지선과 저항선을 자동으로 감지합니다.
    
    Args:
        df: OHLCV 데이터프레임
        window: 고점/저점을 찾기 위한 윈도우 크기
        num_levels: 반환할 주요 레벨의 개수
        
    Returns:
        {'support': [...], 'resistance': [...]} 형태의 딕셔너리
    """
    if len(df) < window * 2:
        return {'support': [], 'resistance': []}
    
    # 고점과 저점 찾기
    highs = df['high'].values
    lows = df['low'].values
    
    # scipy를 사용하여 극값 찾기
    high_peaks_idx = argrelextrema(highs, np.greater, order=window)[0]
    low_peaks_idx = argrelextrema(lows, np.less, order=window)[0]
    
    # 저항선 (고점들)
    resistance_levels = highs[high_peaks_idx]
    
    # 지지선 (저점들)
    support_levels = lows[low_peaks_idx]
    
    # 클러스터링: 비슷한 가격대의 레벨들을 그룹화
    resistance_clustered = _cluster_levels(resistance_levels)
    support_clustered = _cluster_levels(support_levels)
    
    # 현재 가격
    current_price = df['close'].iloc[-1]
    
    # 현재 가격 기준으로 정렬 및 필터링
    resistance_final = sorted([r for r in resistance_clustered if r > current_price])[:num_levels]
    support_final = sorted([s for s in support_clustered if s < current_price], reverse=True)[:num_levels]
    
    logging.debug("Found %d resistance levels and %d support levels", 
                 len(resistance_final), len(support_final))
    
    return {
        'support': support_final,
        'resistance': resistance_final
    }


def _cluster_levels(levels: np.ndarray, threshold_pct: float = 0.02) -> List[float]:
    """
    비슷한 가격대의 레벨들을 클러스터링합니다.
    
    Args:
        levels: 가격 레벨 배열
        threshold_pct: 클러스터링 임계값 (가격의 퍼센트)
        
    Returns:
        클러스터링된 레벨 리스트
    """
    if len(levels) == 0:
        return []
    
    levels = sorted(levels)
    clusters = []
    current_cluster = [levels[0]]
    
    for level in levels[1:]:
        # 현재 클러스터의 평균과 비교
        cluster_mean = np.mean(current_cluster)
        if abs(level - cluster_mean) / cluster_mean < threshold_pct:
            current_cluster.append(level)
        else:
            # 새 클러스터 시작
            clusters.append(np.mean(current_cluster))
            current_cluster = [level]
    
    # 마지막 클러스터 추가
    if current_cluster:
        clusters.append(np.mean(current_cluster))
    
    return clusters


def detect_trendlines(
    df: pd.DataFrame,
    window: int = 5,
    min_touches: int = 2
) -> Dict[str, Optional[Dict]]:
    """
    추세선을 자동으로 감지합니다.
    
    Args:
        df: OHLCV 데이터프레임
        window: 고점/저점을 찾기 위한 윈도우 크기
        min_touches: 유효한 추세선으로 간주하기 위한 최소 접촉 횟수
        
    Returns:
        {'uptrend': {...}, 'downtrend': {...}} 형태의 딕셔너리
    """
    if len(df) < window * 3:
        return {'uptrend': None, 'downtrend': None}
    
    # 고점과 저점의 인덱스 찾기
    highs = df['high'].values
    lows = df['low'].values
    
    high_peaks_idx = argrelextrema(highs, np.greater, order=window)[0]
    low_peaks_idx = argrelextrema(lows, np.less, order=window)[0]
    
    # 상승 추세선 (저점들을 연결)
    uptrend = _fit_trendline(df, low_peaks_idx, 'uptrend', min_touches)
    
    # 하락 추세선 (고점들을 연결)
    downtrend = _fit_trendline(df, high_peaks_idx, 'downtrend', min_touches)
    
    return {
        'uptrend': uptrend,
        'downtrend': downtrend
    }


def _fit_trendline(
    df: pd.DataFrame,
    peaks_idx: np.ndarray,
    trend_type: str,
    min_touches: int
) -> Optional[Dict]:
    """
    주어진 피크들로 추세선을 피팅합니다.
    """
    if len(peaks_idx) < min_touches:
        return None
    
    # 최근 피크들만 사용 (최대 10개)
    peaks_idx = peaks_idx[-10:]
    
    if trend_type == 'uptrend':
        y_values = df['low'].iloc[peaks_idx].values
    else:
        y_values = df['high'].iloc[peaks_idx].values
    
    x_values = peaks_idx
    
    # 선형 회귀
    try:
        slope, intercept = np.polyfit(x_values, y_values, 1)
    except:
        return None
    
    # 추세선이 얼마나 잘 맞는지 확인 (R-squared)
    y_pred = slope * x_values + intercept
    ss_res = np.sum((y_values - y_pred) ** 2)
    ss_tot = np.sum((y_values - np.mean(y_values)) ** 2)
    
    if ss_tot == 0:
        r_squared = 0
    else:
        r_squared = 1 - (ss_res / ss_tot)
    
    # 현재 추세선 값 계산
    current_idx = len(df) - 1
    current_value = slope * current_idx + intercept
    
    return {
        'slope': float(slope),
        'intercept': float(intercept),
        'r_squared': float(r_squared),
        'current_value': float(current_value),
        'touches': len(peaks_idx),
        'direction': 'up' if slope > 0 else 'down'
    }


def detect_breakouts(
    df: pd.DataFrame,
    support_resistance: Dict[str, List[float]],
    lookback: int = 20,
    threshold_pct: float = 0.01
) -> List[Dict]:
    """
    브레이크아웃(돌파)을 감지합니다.
    
    Args:
        df: OHLCV 데이터프레임
        support_resistance: 지지/저항선 정보
        lookback: 최근 몇 개의 캔들을 확인할지
        threshold_pct: 돌파 확인을 위한 임계값
        
    Returns:
        브레이크아웃 정보 리스트
    """
    if len(df) < lookback:
        return []
    
    recent_df = df.iloc[-lookback:]
    breakouts = []
    
    # 저항선 돌파 확인
    for resistance in support_resistance.get('resistance', []):
        for idx in range(len(recent_df)):
            row = recent_df.iloc[idx]
            # 종가가 저항선을 상향 돌파
            if row['close'] > resistance * (1 + threshold_pct):
                # 이전에는 저항선 아래였는지 확인
                if idx > 0 and recent_df.iloc[idx-1]['close'] < resistance:
                    breakouts.append({
                        'type': 'resistance_breakout',
                        'level': float(resistance),
                        'price': float(row['close']),
                        'timestamp': row.name if hasattr(row, 'name') else idx,
                        'volume': float(row['volume']),
                        'strength': float((row['close'] - resistance) / resistance)
                    })
                    break
    
    # 지지선 이탈 확인
    for support in support_resistance.get('support', []):
        for idx in range(len(recent_df)):
            row = recent_df.iloc[idx]
            # 종가가 지지선을 하향 이탈
            if row['close'] < support * (1 - threshold_pct):
                # 이전에는 지지선 위였는지 확인
                if idx > 0 and recent_df.iloc[idx-1]['close'] > support:
                    breakouts.append({
                        'type': 'support_breakdown',
                        'level': float(support),
                        'price': float(row['close']),
                        'timestamp': row.name if hasattr(row, 'name') else idx,
                        'volume': float(row['volume']),
                        'strength': float((support - row['close']) / support)
                    })
                    break
    
    return breakouts


def detect_channels(
    df: pd.DataFrame,
    window: int = 20
) -> Optional[Dict]:
    """
    가격 채널을 감지합니다 (평행 채널).
    
    Args:
        df: OHLCV 데이터프레임
        window: 채널을 찾기 위한 윈도우 크기
        
    Returns:
        채널 정보 또는 None
    """
    if len(df) < window * 2:
        return None
    
    recent_df = df.iloc[-window:]
    
    # 고점과 저점의 선형 추세 계산
    high_trend = np.polyfit(range(len(recent_df)), recent_df['high'].values, 1)
    low_trend = np.polyfit(range(len(recent_df)), recent_df['low'].values, 1)
    
    # 채널의 폭
    high_values = np.polyval(high_trend, range(len(recent_df)))
    low_values = np.polyval(low_trend, range(len(recent_df)))
    channel_width = np.mean(high_values - low_values)
    
    # 현재 가격이 채널 내 어디에 위치하는지
    current_high = high_values[-1]
    current_low = low_values[-1]
    current_price = recent_df['close'].iloc[-1]
    
    position_pct = (current_price - current_low) / (current_high - current_low) if current_high != current_low else 0.5
    
    # 채널의 방향
    if high_trend[0] > 0 and low_trend[0] > 0:
        direction = 'ascending'
    elif high_trend[0] < 0 and low_trend[0] < 0:
        direction = 'descending'
    else:
        direction = 'horizontal'
    
    return {
        'direction': direction,
        'upper_trend': {
            'slope': float(high_trend[0]),
            'intercept': float(high_trend[1]),
            'current_value': float(current_high)
        },
        'lower_trend': {
            'slope': float(low_trend[0]),
            'intercept': float(low_trend[1]),
            'current_value': float(current_low)
        },
        'width': float(channel_width),
        'position_pct': float(position_pct)
    }


def analyze_patterns(df: pd.DataFrame) -> Dict:
    """
    모든 차트 패턴을 분석합니다.
    
    Args:
        df: OHLCV 데이터프레임
        
    Returns:
        패턴 분석 결과
    """
    logging.debug("Analyzing chart patterns for %d bars", len(df))
    
    # 지지/저항선
    support_resistance = detect_support_resistance(df)
    
    # 추세선
    trendlines = detect_trendlines(df)
    
    # 브레이크아웃
    breakouts = detect_breakouts(df, support_resistance)
    
    # 채널
    channel = detect_channels(df)
    
    return {
        'support_resistance': support_resistance,
        'trendlines': trendlines,
        'breakouts': breakouts,
        'channel': channel,
        'summary': _generate_pattern_summary(support_resistance, trendlines, breakouts, channel, df)
    }


def _generate_pattern_summary(
    support_resistance: Dict,
    trendlines: Dict,
    breakouts: List[Dict],
    channel: Optional[Dict],
    df: pd.DataFrame
) -> Dict:
    """패턴 분석 요약을 생성합니다."""
    
    current_price = df['close'].iloc[-1]
    
    summary = {
        'current_price': float(current_price),
        'nearest_support': None,
        'nearest_resistance': None,
        'trend': 'neutral',
        'recent_breakouts': len(breakouts),
        'in_channel': channel is not None
    }
    
    # 가장 가까운 지지/저항선
    supports = support_resistance.get('support', [])
    resistances = support_resistance.get('resistance', [])
    
    if supports:
        summary['nearest_support'] = float(supports[0])
        summary['support_distance_pct'] = float((current_price - supports[0]) / current_price * 100)
    
    if resistances:
        summary['nearest_resistance'] = float(resistances[0])
        summary['resistance_distance_pct'] = float((resistances[0] - current_price) / current_price * 100)
    
    # 전체 추세 판단
    uptrend = trendlines.get('uptrend')
    downtrend = trendlines.get('downtrend')
    
    if uptrend and downtrend:
        # 둘 다 있으면 R-squared가 높은 것 선택
        if uptrend.get('r_squared', 0) > downtrend.get('r_squared', 0):
            summary['trend'] = 'uptrend'
        else:
            summary['trend'] = 'downtrend'
    elif uptrend:
        summary['trend'] = 'uptrend'
    elif downtrend:
        summary['trend'] = 'downtrend'
    
    return summary

