"""데이터베이스에서 OHLCV 데이터 로딩"""
from datetime import datetime
from typing import Optional
import logging

import pandas as pd
import streamlit as st
from sqlalchemy import select

from src.database.connection import get_session_factory
from src.database.models import OHLCVData
from ..utils.period_parser import parse_period_to_date_range

logger = logging.getLogger(__name__)


@st.cache_data(ttl=300)  # 5분 캐시
def load_ohlcv_from_db(
    ticker: str, 
    timeframe: str, 
    period: str = "all"
) -> pd.DataFrame:
    """
    데이터베이스에서 OHLCV 데이터 로드 (Period 기반)
    
    Args:
        ticker: 티커 심볼
        timeframe: 타임프레임 (10m, 1h, 1D 등)
        period: 기간 (all, 5Y, 1Y, 6M, 3M, 1M)
    
    Returns:
        OHLCV DataFrame (timestamp가 인덱스)
    """
    try:
        session_factory = get_session_factory()
        
        # Period를 날짜 범위로 변환
        start_date, end_date = parse_period_to_date_range(period)
        
        logger.info(f"🔍 Loading data: {ticker}/{timeframe}/{period}")
        logger.info(f"   Date range: {start_date} ~ {end_date}")
        
        with session_factory() as session:
            # 기본 쿼리
            query = select(OHLCVData).where(
                OHLCVData.ticker == ticker,
                OHLCVData.timeframe == timeframe
            )
            
            # 날짜 범위 필터 추가
            if start_date:
                query = query.where(OHLCVData.timestamp >= start_date)
            if end_date:
                query = query.where(OHLCVData.timestamp <= end_date)
            
            # 시간순 정렬
            query = query.order_by(OHLCVData.timestamp.asc())
            
            # 실행
            result = session.execute(query)
            records = result.scalars().all()
            
            if not records:
                logger.warning(f"⚠️  No data found for {ticker}/{timeframe}/{period}")
                return pd.DataFrame()
            
            logger.info(f"✅ Loaded {len(records):,} records")
            logger.info(f"   First: {records[0].timestamp}")
            logger.info(f"   Last: {records[-1].timestamp}")
            
            # DataFrame 변환
            data = []
            for record in records:
                data.append({
                    'timestamp': record.timestamp,
                    'open': record.open,
                    'high': record.high,
                    'low': record.low,
                    'close': record.close,
                    'volume': record.volume,
                })
            
            df = pd.DataFrame(data)
            df.set_index('timestamp', inplace=True)
            
            return df
            
    except Exception as e:
        logger.error(f"❌ Failed to load data: {e}", exc_info=True)
        st.error(f"데이터 로드 실패: {e}")
        return pd.DataFrame()

