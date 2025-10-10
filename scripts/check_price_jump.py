#!/usr/bin/env python3
"""가격 점프 분석 스크립트"""
from __future__ import annotations

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import select
from src.database.connection import get_session_factory
from src.database.models import OHLCVData
from datetime import datetime

def main():
    import sys
    ticker = sys.argv[1] if len(sys.argv) > 1 else "GDXU"
    timeframe = sys.argv[2] if len(sys.argv) > 2 else "4h"
    
    session_factory = get_session_factory()
    with session_factory() as session:
        query = select(OHLCVData).where(
            OHLCVData.ticker == ticker,
            OHLCVData.timeframe == timeframe
        ).order_by(OHLCVData.timestamp.asc())
        
        records = session.execute(query).scalars().all()
        
        if not records:
            print(f"❌ {ticker}/{timeframe} 데이터가 없습니다.")
            return
        
        print(f"📊 {ticker} - {timeframe} 가격 분석\n")
        print(f"총 {len(records):,}개 데이터 포인트\n")
        
        # 가격 변화 분석
        prev_close = None
        big_jumps = []
        
        for record in records:
            if prev_close is not None:
                change_pct = ((record.close - prev_close) / prev_close) * 100
                
                # 50% 이상 변화면 기록
                if abs(change_pct) > 50:
                    big_jumps.append({
                        'date': record.timestamp,
                        'prev_close': prev_close,
                        'curr_close': record.close,
                        'change_pct': change_pct
                    })
            
            prev_close = record.close
        
        if big_jumps:
            print(f"🚨 큰 가격 점프 발견 ({len(big_jumps)}개):\n")
            for jump in big_jumps:
                print(f"  {jump['date']}")
                print(f"  이전 종가: ${jump['prev_close']:.2f}")
                print(f"  현재 종가: ${jump['curr_close']:.2f}")
                print(f"  변화율: {jump['change_pct']:+.2f}%")
                print()
        else:
            print("✅ 50% 이상의 큰 가격 점프가 없습니다.")
        
        # 가격 범위 출력
        print(f"\n📈 가격 범위:")
        print(f"  최저: ${min(r.low for r in records):.2f}")
        print(f"  최고: ${max(r.high for r in records):.2f}")
        print(f"  시작 종가: ${records[0].close:.2f}")
        print(f"  마지막 종가: ${records[-1].close:.2f}")

if __name__ == "__main__":
    main()

