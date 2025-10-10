"""
JSON 직렬화 유틸리티.

numpy/pandas 타입을 Python 기본 타입으로 변환합니다.
"""
import numpy as np
import pandas as pd
from typing import Any


def convert_to_serializable(obj: Any) -> Any:
    """
    객체를 JSON 직렬화 가능한 타입으로 변환합니다.
    
    Args:
        obj: 변환할 객체
        
    Returns:
        JSON 직렬화 가능한 객체
    """
    # None
    if obj is None:
        return None
    
    # numpy bool
    if isinstance(obj, (np.bool_, bool)):
        return bool(obj)
    
    # numpy 정수
    if isinstance(obj, (np.integer, np.int64, np.int32, np.int16, np.int8)):
        return int(obj)
    
    # numpy 실수
    if isinstance(obj, (np.floating, np.float64, np.float32)):
        return float(obj)
    
    # pandas Timestamp
    if isinstance(obj, pd.Timestamp):
        return obj.isoformat()
    
    # dict
    if isinstance(obj, dict):
        return {k: convert_to_serializable(v) for k, v in obj.items()}
    
    # list, tuple
    if isinstance(obj, (list, tuple)):
        return [convert_to_serializable(item) for item in obj]
    
    # pandas Series
    if isinstance(obj, pd.Series):
        return convert_to_serializable(obj.tolist())
    
    # numpy array
    if isinstance(obj, np.ndarray):
        return convert_to_serializable(obj.tolist())
    
    # 기본 Python 타입
    if isinstance(obj, (str, int, float, bool)):
        return obj
    
    # 그 외
    return str(obj)

