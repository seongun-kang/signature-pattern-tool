"""
SQLAlchemy models for TimescaleDB tables.
"""
from datetime import datetime
from sqlalchemy import Column, String, Float, BigInteger, DateTime, Index
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class OHLCVData(Base):
    """
    OHLCV (Open, High, Low, Close, Volume) 시계열 데이터 모델.
    
    TimescaleDB hypertable로 변환되어 시계열 데이터에 최적화됩니다.
    """
    __tablename__ = "ohlcv_data"
    
    # Primary key: ticker + timestamp 조합
    ticker = Column(String(10), primary_key=True, nullable=False, comment="주식 티커 심볼")
    timestamp = Column(DateTime, primary_key=True, nullable=False, comment="타임스탬프 (UTC)")
    
    # OHLCV 데이터
    open = Column(Float, nullable=False, comment="시가")
    high = Column(Float, nullable=False, comment="고가")
    low = Column(Float, nullable=False, comment="저가")
    close = Column(Float, nullable=False, comment="종가")
    volume = Column(BigInteger, nullable=False, comment="거래량")
    
    # 추가 메타데이터
    transactions = Column(BigInteger, nullable=True, comment="거래 건수")
    vwap = Column(Float, nullable=True, comment="거래량 가중 평균가")
    
    # 데이터 수집 메타데이터
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, comment="레코드 생성 시각")
    
    # 인덱스 정의 (TimescaleDB는 자동으로 시간 기반 인덱스 생성)
    __table_args__ = (
        Index("idx_ticker_timestamp", "ticker", "timestamp"),
        {"comment": "OHLCV 시계열 데이터 (TimescaleDB hypertable)"}
    )
    
    def __repr__(self):
        return f"<OHLCVData(ticker={self.ticker}, timestamp={self.timestamp}, close={self.close})>"
    
    def to_dict(self):
        """딕셔너리로 변환"""
        return {
            "ticker": self.ticker,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "open": self.open,
            "high": self.high,
            "low": self.low,
            "close": self.close,
            "volume": self.volume,
            "transactions": self.transactions,
            "vwap": self.vwap,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

