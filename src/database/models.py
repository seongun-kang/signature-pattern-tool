"""
SQLAlchemy models for TimescaleDB tables.
"""
from datetime import datetime
from sqlalchemy import Column, String, Float, BigInteger, DateTime, Index, Integer, Text
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class OHLCVData(Base):
    """
    OHLCV (Open, High, Low, Close, Volume) 시계열 데이터 모델.
    
    TimescaleDB hypertable로 변환되어 시계열 데이터에 최적화됩니다.
    """
    __tablename__ = "ohlcv_data"
    
    # Primary key: ticker + timeframe + timestamp 조합
    ticker = Column(String(10), primary_key=True, nullable=False, comment="주식 티커 심볼")
    timeframe = Column(String(10), primary_key=True, nullable=False, comment="타임프레임 (예: 1m, 10m, 1h, 1D, 1W)")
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
        Index("idx_ticker_timeframe_timestamp", "ticker", "timeframe", "timestamp"),
        {"comment": "OHLCV 시계열 데이터 (TimescaleDB hypertable)"}
    )
    
    def __repr__(self):
        return f"<OHLCVData(ticker={self.ticker}, timeframe={self.timeframe}, timestamp={self.timestamp}, close={self.close})>"
    
    def to_dict(self):
        """딕셔너리로 변환"""
        return {
            "ticker": self.ticker,
            "timeframe": self.timeframe,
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


class BacktestResult(Base):
    """
    백테스트 결과 저장 모델.
    
    전략별 성과 메트릭을 저장합니다.
    """
    __tablename__ = "backtest_results"
    
    # Primary key
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    
    # 전략 정보
    strategy_name = Column(String(100), nullable=False, comment="전략 이름")
    ticker = Column(String(10), nullable=False, comment="티커 심볼")
    timeframe = Column(String(10), nullable=False, comment="타임프레임")
    
    # 백테스트 기간
    start_date = Column(DateTime, nullable=False, comment="백테스트 시작일")
    end_date = Column(DateTime, nullable=False, comment="백테스트 종료일")
    
    # 거래 통계
    total_trades = Column(Integer, nullable=False, default=0, comment="총 거래 횟수")
    winning_trades = Column(Integer, nullable=False, default=0, comment="수익 거래 횟수")
    losing_trades = Column(Integer, nullable=False, default=0, comment="손실 거래 횟수")
    win_rate = Column(Float, nullable=False, default=0.0, comment="승률 (%)")
    
    # 손익 메트릭
    total_profit = Column(Float, nullable=False, default=0.0, comment="총 수익 (%)")
    total_loss = Column(Float, nullable=False, default=0.0, comment="총 손실 (%)")
    net_profit = Column(Float, nullable=False, default=0.0, comment="순이익 (%)")
    profit_factor = Column(Float, nullable=False, default=0.0, comment="Profit Factor")
    
    avg_profit = Column(Float, nullable=False, default=0.0, comment="평균 수익 (%)")
    avg_loss = Column(Float, nullable=False, default=0.0, comment="평균 손실 (%)")
    avg_profit_loss = Column(Float, nullable=False, default=0.0, comment="평균 손익 (%)")
    
    # 리스크 메트릭
    max_drawdown = Column(Float, nullable=False, default=0.0, comment="최대 낙폭 ($)")
    max_drawdown_pct = Column(Float, nullable=False, default=0.0, comment="최대 낙폭 (%)")
    sharpe_ratio = Column(Float, nullable=False, default=0.0, comment="Sharpe Ratio")
    
    # 성과 메트릭
    total_return_pct = Column(Float, nullable=False, default=0.0, comment="총 수익률 (%)")
    avg_holding_period_hours = Column(Float, nullable=False, default=0.0, comment="평균 보유 기간 (시간)")
    
    # 메타데이터
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, comment="레코드 생성 시각")
    
    # 인덱스
    __table_args__ = (
        Index("idx_strategy_ticker_timeframe", "strategy_name", "ticker", "timeframe"),
        Index("idx_created_at", "created_at"),
        {"comment": "백테스트 결과 저장 테이블"}
    )
    
    def __repr__(self):
        return f"<BacktestResult(strategy={self.strategy_name}, ticker={self.ticker}, win_rate={self.win_rate:.2f}%)>"
    
    def to_dict(self):
        """딕셔너리로 변환"""
        return {
            "id": self.id,
            "strategy_name": self.strategy_name,
            "ticker": self.ticker,
            "timeframe": self.timeframe,
            "start_date": self.start_date.isoformat() if self.start_date else None,
            "end_date": self.end_date.isoformat() if self.end_date else None,
            "total_trades": self.total_trades,
            "winning_trades": self.winning_trades,
            "losing_trades": self.losing_trades,
            "win_rate": self.win_rate,
            "total_profit": self.total_profit,
            "total_loss": self.total_loss,
            "net_profit": self.net_profit,
            "profit_factor": self.profit_factor,
            "avg_profit": self.avg_profit,
            "avg_loss": self.avg_loss,
            "avg_profit_loss": self.avg_profit_loss,
            "max_drawdown": self.max_drawdown,
            "max_drawdown_pct": self.max_drawdown_pct,
            "sharpe_ratio": self.sharpe_ratio,
            "total_return_pct": self.total_return_pct,
            "avg_holding_period_hours": self.avg_holding_period_hours,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

