#!/usr/bin/env python3
"""
데이터베이스 초기화 스크립트.

TimescaleDB 테이블 생성 및 hypertable 설정을 수행합니다.

사용법:
    python scripts/init_database.py              # 테이블 생성 (기존 유지)
    python scripts/init_database.py --drop       # 기존 테이블 삭제 후 재생성
    python scripts/init_database.py --test       # 연결 테스트만 수행
"""

import argparse
import logging
import sys
import os
from pathlib import Path

# Windows 한글 경로 인코딩 문제 해결
if sys.platform == 'win32':
    os.environ['PGCLIENTENCODING'] = 'UTF8'
    os.environ['LANG'] = 'en_US.UTF-8'

# 프로젝트 루트를 Python path에 추가
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.database import init_db, test_connection

# 로깅 설정
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
    ]
)
logger = logging.getLogger(__name__)


def main():
    """메인 함수"""
    parser = argparse.ArgumentParser(
        description="데이터베이스 초기화: 테이블 생성 및 TimescaleDB hypertable 설정"
    )
    parser.add_argument(
        "--drop",
        action="store_true",
        help="기존 테이블을 삭제하고 재생성 (주의: 데이터 손실 발생)"
    )
    parser.add_argument(
        "--test",
        action="store_true",
        help="연결 테스트만 수행하고 종료"
    )
    
    args = parser.parse_args()
    
    try:
        logger.info("=" * 60)
        logger.info("데이터베이스 초기화 스크립트 시작")
        logger.info("=" * 60)
        
        # 연결 테스트
        logger.info("\n1. 데이터베이스 연결 테스트...")
        if not test_connection():
            logger.error("✗ 데이터베이스 연결 실패!")
            logger.error("설정 파일(configs/settings.toml)의 [database] 섹션을 확인하세요.")
            sys.exit(1)
        
        if args.test:
            logger.info("\n✅ 연결 테스트 완료. 종료합니다.")
            return
        
        # 데이터베이스 초기화
        logger.info("\n2. 테이블 생성 및 초기화...")
        if args.drop:
            logger.warning("⚠️  기존 테이블 삭제 모드 활성화!")
            logger.warning("⚠️  모든 데이터가 삭제됩니다!")
            response = input("계속하시겠습니까? (yes/no): ")
            if response.lower() != "yes":
                logger.info("취소되었습니다.")
                sys.exit(0)
        
        init_db(drop_existing=args.drop)
        
        logger.info("\n" + "=" * 60)
        logger.info("✅ 데이터베이스 초기화 완료!")
        logger.info("=" * 60)
        logger.info("\n다음 단계:")
        logger.info("1. 데이터 수집: python scripts/collect_data.py --backfill all")
        logger.info("2. 패턴 분석: python scripts/run_analysis.py --force")
        logger.info("3. 대시보드 실행: streamlit run src/dashboard/app.py")
        
    except KeyboardInterrupt:
        logger.info("\n\n사용자에 의해 중단되었습니다.")
        sys.exit(130)
    except Exception as e:
        logger.exception(f"오류 발생: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

