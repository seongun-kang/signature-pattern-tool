#!/usr/bin/env python3
"""데이터 연속성 확인 스크립트"""
import sys
from pathlib import Path
from datetime import timedelta

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.database.connection import get_session_factory
from src.database.models import OHLCVData
from sqlalchemy import select, func

def check_data_continuity(ticker: str, timeframe: str):
    """데이터의 연속성 확인"""
    print(f"\n{'='*80}")
    print(f"데이터 연속성 분석: {ticker} / {timeframe}")
    print(f"{'='*80}\n")
    
    session = get_session_factory()()
    
    # 전체 데이터 개수
    total_count = session.query(func.count(OHLCVData.ticker)).where(
        OHLCVData.ticker == ticker,
        OHLCVData.timeframe == timeframe
    ).scalar()
    
    print(f"총 데이터 포인트: {total_count:,}개\n")
    
    # 시작/종료 날짜
    query = select(OHLCVData).where(
        OHLCVData.ticker == ticker,
        OHLCVData.timeframe == timeframe
    ).order_by(OHLCVData.timestamp.asc())
    
    result = session.execute(query)
    records = result.scalars().all()
    
    if not records:
        print("⚠️  데이터가 없습니다!")
        return
    
    print(f"시작: {records[0].timestamp}")
    print(f"종료: {records[-1].timestamp}")
    print(f"\n기간별 데이터 분포:\n")
    
    # 월별 데이터 카운트
    from collections import defaultdict
    monthly_counts = defaultdict(int)
    
    for record in records:
        month_key = record.timestamp.strftime('%Y-%m')
        monthly_counts[month_key] += 1
    
    # 정렬 출력
    for month in sorted(monthly_counts.keys()):
        count = monthly_counts[month]
        print(f"  {month}: {count:>6,}개 {'⚠️  적음' if count < 100 else ''}")
    
    # 큰 갭 찾기
    print(f"\n\n🔍 데이터 갭 분석 (1일 이상):\n")
    gaps_found = False
    
    for i in range(1, len(records)):
        prev_time = records[i-1].timestamp
        curr_time = records[i].timestamp
        gap = curr_time - prev_time
        
        # 10분봉이면 하루 이상 갭 찾기
        if timeframe == '10m':
            threshold = timedelta(days=1)
        elif timeframe == '1h':
            threshold = timedelta(days=3)
        elif timeframe == '1D':
            threshold = timedelta(days=10)
        else:
            threshold = timedelta(days=2)
        
        if gap > threshold:
            gaps_found = True
            print(f"  {prev_time} → {curr_time}")
            print(f"  갭 크기: {gap.days}일 {gap.seconds // 3600}시간")
            print()
    
    if not gaps_found:
        print("  ✅ 큰 갭이 없습니다!")
    
    session.close()


if __name__ == '__main__':
    # AVAV, 10m 체크
    check_data_continuity('AVAV', '10m')

