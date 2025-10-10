"""
데이터베이스 연결 및 세션 관리.
"""
import logging
from contextlib import contextmanager
from typing import Generator
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.engine import Engine

from src.config import load_settings

logger = logging.getLogger(__name__)


def load_config():
    """설정 파일 로드 헬퍼"""
    settings = load_settings()
    return settings.raw

# 전역 변수
_engine: Engine | None = None
_SessionLocal: sessionmaker | None = None


def get_engine() -> Engine:
    """
    SQLAlchemy 엔진 싱글톤 반환.
    설정 파일에서 데이터베이스 연결 정보를 읽어 엔진을 생성합니다.
    """
    global _engine
    
    if _engine is None:
        config = load_config()
        db_config = config["database"]
        backend = db_config["backend"]
        
        if backend == "timescaledb":
            # TimescaleDB (PostgreSQL) 연결 문자열
            connection_string = (
                f"postgresql://{db_config['user']}:{db_config['password']}"
                f"@{db_config['host']}:{db_config['port']}/{db_config['database']}"
            )
            logger.info(f"TimescaleDB 연결: {db_config['host']}:{db_config['port']}/{db_config['database']}")
            
        elif backend == "sqlite":
            # SQLite 연결 문자열
            connection_string = f"sqlite:///{db_config['filepath']}"
            logger.info(f"SQLite 연결: {db_config['filepath']}")
            
        else:
            raise ValueError(f"지원하지 않는 데이터베이스 백엔드: {backend}")
        
        # 엔진 생성 옵션
        engine_options = {
            "pool_pre_ping": True,  # 연결 유효성 검사
            "pool_size": 5,
            "max_overflow": 10,
            "echo": False,  # True로 설정하면 SQL 로그 출력
        }
        
        # PostgreSQL 전용 옵션 (Windows 인코딩 문제 해결)
        if backend == "timescaledb":
            engine_options["connect_args"] = {
                "client_encoding": "utf8",
                "options": "-c client_encoding=utf8"
            }
        
        _engine = create_engine(connection_string, **engine_options)
        logger.info("데이터베이스 엔진 생성 완료")
    
    return _engine


def get_session_factory() -> sessionmaker:
    """세션 팩토리 반환"""
    global _SessionLocal
    
    if _SessionLocal is None:
        engine = get_engine()
        _SessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=engine
        )
    
    return _SessionLocal


@contextmanager
def get_session() -> Generator[Session, None, None]:
    """
    데이터베이스 세션 컨텍스트 매니저.
    
    사용 예:
        with get_session() as session:
            data = session.query(OHLCVData).filter(...).all()
            session.commit()
    """
    SessionLocal = get_session_factory()
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def init_db(drop_existing: bool = False):
    """
    데이터베이스 초기화: 테이블 생성 및 TimescaleDB hypertable 설정.
    
    Args:
        drop_existing: True인 경우 기존 테이블을 삭제하고 재생성
    """
    from .models import Base
    
    engine = get_engine()
    config = load_config()
    backend = config["database"]["backend"]
    
    logger.info("데이터베이스 초기화 시작...")
    
    # 기존 테이블 삭제 (옵션)
    if drop_existing:
        logger.warning("기존 테이블 삭제 중...")
        Base.metadata.drop_all(bind=engine)
    
    # 테이블 생성
    logger.info("테이블 생성 중...")
    Base.metadata.create_all(bind=engine)
    
    # TimescaleDB 전용: hypertable 변환
    if backend == "timescaledb":
        logger.info("TimescaleDB hypertable 설정 중...")
        with engine.connect() as conn:
            # TimescaleDB 확장 활성화 확인
            result = conn.execute(text(
                "SELECT EXISTS(SELECT 1 FROM pg_extension WHERE extname='timescaledb')"
            ))
            timescale_exists = result.scalar()
            
            if not timescale_exists:
                logger.warning("TimescaleDB 확장이 설치되지 않았습니다. 일반 PostgreSQL 테이블로 사용됩니다.")
            else:
                # ohlcv_data 테이블을 hypertable로 변환
                # 이미 hypertable인 경우 에러 방지를 위해 IF NOT EXISTS 조건 확인
                try:
                    conn.execute(text(
                        """
                        SELECT create_hypertable(
                            'ohlcv_data',
                            'timestamp',
                            chunk_time_interval => INTERVAL '1 week',
                            if_not_exists => TRUE
                        )
                        """
                    ))
                    conn.commit()
                    logger.info("✓ ohlcv_data 테이블을 hypertable로 변환 완료")
                    
                    # 압축 정책 추가 (선택사항: 오래된 데이터 자동 압축)
                    try:
                        conn.execute(text(
                            """
                            ALTER TABLE ohlcv_data SET (
                                timescaledb.compress,
                                timescaledb.compress_segmentby = 'ticker'
                            )
                            """
                        ))
                        conn.commit()
                        logger.info("✓ hypertable 압축 설정 완료")
                    except Exception as e:
                        logger.warning(f"압축 설정 실패 (무시 가능): {e}")
                        
                except Exception as e:
                    logger.error(f"Hypertable 변환 실패: {e}")
                    raise
    
    logger.info("✅ 데이터베이스 초기화 완료!")


def test_connection() -> bool:
    """
    데이터베이스 연결 테스트.
    
    Returns:
        연결 성공 시 True, 실패 시 False
    """
    try:
        engine = get_engine()
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1"))
            value = result.scalar()
            conn.commit()
            assert value == 1, "Unexpected result from database"
        logger.info("✓ 데이터베이스 연결 테스트 성공")
        return True
    except Exception as e:
        logger.error(f"✗ 데이터베이스 연결 테스트 실패: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return False

