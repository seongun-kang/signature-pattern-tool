# 데이터베이스 사용 가이드

SQLAlchemy ORM을 사용한 데이터베이스 조작 예제 모음입니다.

## 기본 사용법

### 데이터 삽입

```python
from datetime import datetime
from src.database import get_session, OHLCVData

# 단일 레코드 삽입
with get_session() as session:
    data = OHLCVData(
        ticker="AAPL",
        timestamp=datetime(2024, 1, 1, 9, 30, 0),
        open=150.0,
        high=152.5,
        low=149.0,
        close=151.5,
        volume=1000000,
        transactions=5000,
        vwap=151.0
    )
    session.add(data)
    # commit은 context manager가 자동으로 처리

# 여러 레코드 일괄 삽입
with get_session() as session:
    data_list = [
        OHLCVData(
            ticker="AAPL",
            timestamp=datetime(2024, 1, 2, 9, 30, 0),
            open=151.5,
            high=153.0,
            low=150.0,
            close=152.0,
            volume=1100000,
        ),
        OHLCVData(
            ticker="TSLA",
            timestamp=datetime(2024, 1, 2, 9, 30, 0),
            open=250.0,
            high=255.0,
            low=248.0,
            close=253.0,
            volume=2000000,
        ),
    ]
    session.bulk_save_objects(data_list)
```

### 데이터 조회

```python
from datetime import datetime, timedelta
from sqlalchemy import select, and_, or_
from src.database import get_session, OHLCVData

# 특정 티커의 모든 데이터
with get_session() as session:
    stmt = select(OHLCVData).where(OHLCVData.ticker == "AAPL")
    results = session.execute(stmt).scalars().all()
    for row in results:
        print(row.ticker, row.timestamp, row.close)

# 날짜 범위 조회
with get_session() as session:
    start_date = datetime(2024, 1, 1)
    end_date = datetime(2024, 1, 31)
    
    stmt = select(OHLCVData).where(
        and_(
            OHLCVData.ticker == "AAPL",
            OHLCVData.timestamp >= start_date,
            OHLCVData.timestamp < end_date
        )
    ).order_by(OHLCVData.timestamp)
    
    results = session.execute(stmt).scalars().all()

# 조건부 조회 (종가가 특정 값 이상)
with get_session() as session:
    stmt = select(OHLCVData).where(
        and_(
            OHLCVData.ticker == "AAPL",
            OHLCVData.close > 150.0
        )
    ).limit(10)
    
    results = session.execute(stmt).scalars().all()

# 여러 티커 조회
with get_session() as session:
    tickers = ["AAPL", "TSLA", "MSFT"]
    stmt = select(OHLCVData).where(
        OHLCVData.ticker.in_(tickers)
    ).order_by(OHLCVData.ticker, OHLCVData.timestamp)
    
    results = session.execute(stmt).scalars().all()
```

### Pandas DataFrame으로 변환

```python
import pandas as pd
from sqlalchemy import select
from src.database import get_session, OHLCVData, get_engine

# 방법 1: ORM 쿼리 → DataFrame
with get_session() as session:
    stmt = select(OHLCVData).where(OHLCVData.ticker == "AAPL")
    results = session.execute(stmt).scalars().all()
    
    # 딕셔너리 리스트로 변환
    data_dicts = [row.to_dict() for row in results]
    df = pd.DataFrame(data_dicts)

# 방법 2: pandas.read_sql (더 빠름)
engine = get_engine()
query = """
    SELECT ticker, timestamp, open, high, low, close, volume
    FROM ohlcv_data
    WHERE ticker = 'AAPL'
    AND timestamp >= '2024-01-01'
    ORDER BY timestamp
"""
df = pd.read_sql(query, engine)

# 타임스탬프를 인덱스로 설정
df['timestamp'] = pd.to_datetime(df['timestamp'])
df.set_index('timestamp', inplace=True)
```

### 데이터 업데이트

```python
from datetime import datetime
from sqlalchemy import select
from src.database import get_session, OHLCVData

# 특정 레코드 수정
with get_session() as session:
    stmt = select(OHLCVData).where(
        OHLCVData.ticker == "AAPL",
        OHLCVData.timestamp == datetime(2024, 1, 1, 9, 30, 0)
    )
    record = session.execute(stmt).scalar_one_or_none()
    
    if record:
        record.close = 152.0
        record.volume = 1050000
        # commit은 context manager가 자동으로 처리
```

### 데이터 삭제

```python
from datetime import datetime
from sqlalchemy import select, delete
from src.database import get_session, OHLCVData

# 특정 레코드 삭제
with get_session() as session:
    stmt = delete(OHLCVData).where(
        OHLCVData.ticker == "AAPL",
        OHLCVData.timestamp == datetime(2024, 1, 1, 9, 30, 0)
    )
    session.execute(stmt)

# 날짜 이전 데이터 삭제
with get_session() as session:
    cutoff_date = datetime(2020, 1, 1)
    stmt = delete(OHLCVData).where(
        OHLCVData.timestamp < cutoff_date
    )
    result = session.execute(stmt)
    print(f"{result.rowcount} 레코드 삭제됨")
```

## 고급 쿼리

### 집계 함수

```python
from sqlalchemy import select, func
from src.database import get_session, OHLCVData

# 티커별 레코드 수 카운트
with get_session() as session:
    stmt = select(
        OHLCVData.ticker,
        func.count(OHLCVData.ticker).label('count')
    ).group_by(OHLCVData.ticker)
    
    results = session.execute(stmt).all()
    for ticker, count in results:
        print(f"{ticker}: {count} 레코드")

# 특정 기간의 통계
with get_session() as session:
    stmt = select(
        func.min(OHLCVData.low).label('min_low'),
        func.max(OHLCVData.high).label('max_high'),
        func.avg(OHLCVData.close).label('avg_close'),
        func.sum(OHLCVData.volume).label('total_volume')
    ).where(OHLCVData.ticker == "AAPL")
    
    result = session.execute(stmt).one()
    print(f"최저: {result.min_low}")
    print(f"최고: {result.max_high}")
    print(f"평균 종가: {result.avg_close}")
    print(f"총 거래량: {result.total_volume}")
```

### 윈도우 함수 (Moving Average 예제)

```python
from sqlalchemy import select, func, over
from src.database import get_session, OHLCVData

# 20일 이동평균 (SQL로 계산)
with get_session() as session:
    # Window 함수 정의
    window = {
        'partition_by': OHLCVData.ticker,
        'order_by': OHLCVData.timestamp,
        'rows': (-19, 0)  # 현재 행 포함 이전 20행
    }
    
    stmt = select(
        OHLCVData.ticker,
        OHLCVData.timestamp,
        OHLCVData.close,
        func.avg(OHLCVData.close).over(**window).label('ma20')
    ).where(
        OHLCVData.ticker == "AAPL"
    ).order_by(OHLCVData.timestamp)
    
    results = session.execute(stmt).all()
    for row in results:
        print(f"{row.timestamp}: Close={row.close}, MA20={row.ma20}")
```

### TimescaleDB 전용 쿼리

```python
import pandas as pd
from src.database import get_engine

engine = get_engine()

# Time bucket: 1일 단위로 집계 (OHLC)
query = """
    SELECT
        time_bucket('1 day', timestamp) AS day,
        ticker,
        first(open, timestamp) AS open,
        max(high) AS high,
        min(low) AS low,
        last(close, timestamp) AS close,
        sum(volume) AS volume
    FROM ohlcv_data
    WHERE ticker = 'AAPL'
    GROUP BY day, ticker
    ORDER BY day
"""
df = pd.read_sql(query, engine)

# 압축된 청크 정보 확인
query = """
    SELECT 
        chunk_name,
        range_start,
        range_end,
        is_compressed
    FROM timescaledb_information.chunks
    WHERE hypertable_name = 'ohlcv_data'
    ORDER BY range_start DESC
"""
chunks_df = pd.read_sql(query, engine)
print(chunks_df)
```

## 성능 최적화 팁

### 1. 대량 데이터 삽입

```python
from src.database import get_session, OHLCVData

# ❌ 느림: 한 번에 하나씩
for record in large_dataset:
    with get_session() as session:
        session.add(OHLCVData(**record))

# ✅ 빠름: 배치 삽입
with get_session() as session:
    objects = [OHLCVData(**record) for record in large_dataset]
    session.bulk_save_objects(objects)
```

### 2. 쿼리 최적화

```python
# ❌ N+1 문제
with get_session() as session:
    tickers = session.query(OHLCVData.ticker).distinct().all()
    for ticker in tickers:
        data = session.query(OHLCVData).filter(
            OHLCVData.ticker == ticker[0]
        ).all()

# ✅ 한 번에 조회
with get_session() as session:
    stmt = select(OHLCVData).order_by(
        OHLCVData.ticker,
        OHLCVData.timestamp
    )
    all_data = session.execute(stmt).scalars().all()
    
    # Python에서 그룹화
    from itertools import groupby
    grouped = groupby(all_data, key=lambda x: x.ticker)
```

### 3. 인덱스 활용

```python
# 자주 사용하는 쿼리 패턴에 대한 복합 인덱스 생성
from sqlalchemy import text
from src.database import get_engine

engine = get_engine()
with engine.connect() as conn:
    conn.execute(text(
        "CREATE INDEX IF NOT EXISTS idx_ticker_timestamp_close "
        "ON ohlcv_data (ticker, timestamp, close)"
    ))
    conn.commit()
```

## 트러블슈팅

### 연결 풀 고갈

```python
# 세션을 명시적으로 닫지 않으면 연결 풀이 고갈될 수 있음
# ❌ 잘못된 사용
session = get_session()
# ... 작업 ...
# session.close() 호출 안 함

# ✅ 올바른 사용 (context manager)
with get_session() as session:
    # ... 작업 ...
    pass  # 자동으로 닫힘
```

### Commit 실패 처리

```python
from src.database import get_session, OHLCVData

try:
    with get_session() as session:
        # 데이터 조작
        data = OHLCVData(...)
        session.add(data)
        # context manager 종료 시 자동 commit
except Exception as e:
    # 자동으로 rollback 처리됨
    print(f"오류 발생: {e}")
```

## 참고 자료

- SQLAlchemy 공식 문서: https://docs.sqlalchemy.org/
- TimescaleDB 쿼리 가이드: https://docs.timescale.com/use-timescale/latest/

