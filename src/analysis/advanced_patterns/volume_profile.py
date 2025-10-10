"""
거래량 프로파일 분석 모듈.

Volume Profile, POC, Value Area, HVN/LVN 등을 계산합니다.
"""
from __future__ import annotations

import logging
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


def calculate_volume_profile(df: pd.DataFrame, price_bins: int = 50) -> Dict[float, float]:
    """거래량 프로파일을 계산합니다."""
    if len(df) < 10:
        return {}
    
    try:
        # 가격 범위를 bins로 나누기
        price_min = df['low'].min()
        price_max = df['high'].max()
        
        bins = np.linspace(price_min, price_max, price_bins)
        volume_profile = {}
        
        for i in range(len(bins) - 1):
            bin_low = bins[i]
            bin_high = bins[i + 1]
            bin_mid = (bin_low + bin_high) / 2
            
            # 해당 가격대에서 거래된 거래량 합산
            in_bin = df[(df['low'] <= bin_high) & (df['high'] >= bin_low)]
            total_volume = in_bin['volume'].sum()
            
            volume_profile[float(bin_mid)] = float(total_volume)
        
        return volume_profile
    
    except Exception as e:
        logger.warning(f"Error calculating volume profile: {e}")
        return {}


def find_poc(volume_profile: Dict[float, float]) -> float:
    """Point of Control (POC)을 찾습니다."""
    if not volume_profile:
        return 0.0
    
    max_volume_price = max(volume_profile, key=volume_profile.get)
    return float(max_volume_price)


def calculate_value_area(volume_profile: Dict[float, float], value_area_pct: float = 0.70) -> Tuple[float, float]:
    """Value Area를 계산합니다."""
    if not volume_profile:
        return (0.0, 0.0)
    
    try:
        # 총 거래량
        total_volume = sum(volume_profile.values())
        target_volume = total_volume * value_area_pct
        
        # POC부터 시작하여 양쪽으로 확장
        poc = find_poc(volume_profile)
        sorted_prices = sorted(volume_profile.keys())
        
        poc_idx = min(range(len(sorted_prices)), key=lambda i: abs(sorted_prices[i] - poc))
        
        va_volume = volume_profile[sorted_prices[poc_idx]]
        va_low_idx = poc_idx
        va_high_idx = poc_idx
        
        # 70% 거래량이 포함될 때까지 확장
        while va_volume < target_volume and (va_low_idx > 0 or va_high_idx < len(sorted_prices) - 1):
            # 양쪽 중 거래량이 많은 쪽으로 확장
            add_low = volume_profile.get(sorted_prices[va_low_idx - 1], 0) if va_low_idx > 0 else 0
            add_high = volume_profile.get(sorted_prices[va_high_idx + 1], 0) if va_high_idx < len(sorted_prices) - 1 else 0
            
            if add_low > add_high and va_low_idx > 0:
                va_low_idx -= 1
                va_volume += add_low
            elif va_high_idx < len(sorted_prices) - 1:
                va_high_idx += 1
                va_volume += add_high
            else:
                break
        
        vah = sorted_prices[va_high_idx]
        val = sorted_prices[va_low_idx]
        
        return (float(vah), float(val))
    
    except Exception as e:
        logger.warning(f"Error calculating value area: {e}")
        return (0.0, 0.0)


def find_hvn_lvn(volume_profile: Dict[float, float], threshold: float = 1.5) -> Dict[str, List[float]]:
    """High Volume Node와 Low Volume Node를 찾습니다."""
    if not volume_profile:
        return {'hvn': [], 'lvn': []}
    
    try:
        avg_volume = np.mean(list(volume_profile.values()))
        
        hvn = [price for price, vol in volume_profile.items() if vol > avg_volume * threshold]
        lvn = [price for price, vol in volume_profile.items() if vol < avg_volume / threshold]
        
        return {
            'hvn': sorted(hvn),
            'lvn': sorted(lvn)
        }
    
    except Exception as e:
        logger.warning(f"Error finding HVN/LVN: {e}")
        return {'hvn': [], 'lvn': []}


def analyze_volume_profile(df: pd.DataFrame) -> Dict:
    """거래량 프로파일 분석을 수행합니다."""
    logger.info("Analyzing volume profile...")
    
    volume_profile = calculate_volume_profile(df)
    
    if not volume_profile:
        return {'error': 'insufficient_data'}
    
    poc = find_poc(volume_profile)
    vah, val = calculate_value_area(volume_profile)
    hvn_lvn = find_hvn_lvn(volume_profile)
    
    current_price = df['close'].iloc[-1]
    
    # 가격 위치 판단
    if current_price > vah:
        price_position = 'above_value_area'
    elif current_price < val:
        price_position = 'below_value_area'
    else:
        price_position = 'in_value_area'
    
    results = {
        'poc': poc,
        'value_area': {'high': vah, 'low': val},
        'hvn': hvn_lvn['hvn'][:5],  # 상위 5개
        'lvn': hvn_lvn['lvn'][:5],
        'current_price': float(current_price),
        'price_position': price_position,
    }
    
    return results
