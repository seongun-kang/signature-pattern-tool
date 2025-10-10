"""Period 문자열을 날짜 범위로 변환하는 유틸리티"""
from datetime import datetime, timedelta
from typing import Optional, Tuple


def parse_period_to_date_range(period: str) -> Tuple[Optional[datetime], Optional[datetime]]:
    """
    Period 문자열을 (start_date, end_date) 튜플로 변환
    
    Args:
        period: "all", "5Y", "1Y", "6M", "3M", "1M" 등
    
    Returns:
        (start_date, end_date) 튜플. "all"이면 (None, None)
    """
    period = period.upper().strip()
    now = datetime.utcnow()
    
    if period == "ALL":
        return (None, None)  # 전체 데이터
    
    # 기간 파싱
    period_map = {
        "5Y": timedelta(days=5*365),
        "1Y": timedelta(days=365),
        "6M": timedelta(days=180),
        "3M": timedelta(days=90),
        "1M": timedelta(days=30),
    }
    
    if period in period_map:
        start_date = now - period_map[period]
        return (start_date, now)
    
    # 알 수 없는 포맷이면 전체 반환
    return (None, None)


def get_data_limit_for_period(period: str, timeframe: str) -> Optional[int]:
    """
    Period와 timeframe에 따라 적절한 데이터 포인트 수 반환
    
    Args:
        period: "all", "5Y", "1Y", "6M", "3M", "1M"
        timeframe: "10m", "1h", "1D" 등
    
    Returns:
        limit 값 (None이면 무제한)
    """
    if period.upper() == "ALL":
        return None  # 무제한
    
    # 대략적인 데이터 포인트 수 계산
    # (실제로는 거래 시간만 있으므로 더 적음)
    approx_points = {
        "10m": {"5Y": 150000, "1Y": 30000, "6M": 15000, "3M": 7500, "1M": 2500},
        "30m": {"5Y": 50000, "1Y": 10000, "6M": 5000, "3M": 2500, "1M": 800},
        "1h": {"5Y": 25000, "1Y": 5000, "6M": 2500, "3M": 1250, "1M": 400},
        "2h": {"5Y": 12500, "1Y": 2500, "6M": 1250, "3M": 625, "1M": 200},
        "4h": {"5Y": 6250, "1Y": 1250, "6M": 625, "3M": 312, "1M": 100},
        "1D": {"5Y": 1250, "1Y": 250, "6M": 125, "3M": 63, "1M": 21},
        "1W": {"5Y": 260, "1Y": 52, "6M": 26, "3M": 13, "1M": 4},
    }
    
    return approx_points.get(timeframe, {}).get(period.upper(), 10000)

