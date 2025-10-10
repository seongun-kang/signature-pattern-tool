#!/usr/bin/env python3
"""데이터베이스 데이터 범위 확인 스크립트"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.database.connection import get_session_factory
from src.database.models import OHLCVData
from sqlalchemy import func

def main():
    print("데이터베이스 연결 중...")
    session = get_session_factory()()
    
    print("데이터 조회 중...")
    
    # 전체 데이터 개수 확인
    total_count = session.query(func.count(OHLCVData.ticker)).scalar()
    print(f"\n전체 데이터 포인트: {total_count:,}개\n")
    
    if total_count == 0:
        print("⚠️  데이터베이스에 데이터가 없습니다!")
        session.close()
        return
    
    result = session.query(
        OHLCVData.ticker,
        OHLCVData.timeframe,
        func.min(OHLCVData.timestamp).label('start'),
        func.max(OHLCVData.timestamp).label('end'),
        func.count(OHLCVData.ticker).label('count')
    ).group_by(OHLCVData.ticker, OHLCVData.timeframe).all()
    
    print('티커별/타임프레임별 데이터 범위:')
    print('='*82)
    print(f'{"Ticker":<10} {"Timeframe":<12} {"시작일":<20} {"종료일":<20} {"데이터 수":>10}')
    print('='*82)
    
    for r in result:
        print(f'{r.ticker:<10} {r.timeframe:<12} {str(r.start):<20} {str(r.end):<20} {r.count:>10,}')
    
    print('='*82)
    session.close()

if __name__ == '__main__':
    main()

