#!/usr/bin/env python3
"""
전략 선택 및 시그널 생성 스크립트.

백테스팅을 수행하여 각 티커와 타임프레임별 최적 전략을 선택하고,
현재 시점의 트레이딩 시그널을 생성합니다.
"""
from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

# 프로젝트 루트를 Python path에 추가
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import load_settings, SettingsError
from src.analysis.strategy_selector import run_strategy_selection
from src.analysis.signal_engine import generate_trading_signals


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="전략 선택 및 시그널 생성"
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=None,
        help="Path to settings TOML file"
    )
    parser.add_argument(
        "--skip-backtest",
        action="store_true",
        help="백테스트를 건너뛰고 기존 결과로 시그널만 생성"
    )
    parser.add_argument(
        "--log-dir",
        type=Path,
        default=Path("logs")
    )
    return parser.parse_args()


def configure_logging(log_dir: Path) -> None:
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / "strategy_selection.log"
    
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.FileHandler(log_path, encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
    )


def main() -> None:
    args = parse_args()
    configure_logging(args.log_dir)
    
    logger = logging.getLogger(__name__)
    
    try:
        settings = load_settings(args.config)
    except SettingsError as exc:
        logger.error("Configuration error: %s", exc)
        raise SystemExit(1) from exc
    
    try:
        if not args.skip_backtest:
            logger.info("=" * 60)
            logger.info("Step 1: 전략 백테스팅 및 최적 전략 선택")
            logger.info("=" * 60)
            
            best_strategies = run_strategy_selection(settings)
            
            logger.info("\n✅ 전략 선택 완료!")
            logger.info("결과: data/processed/best_strategies.json")
        else:
            logger.info("백테스트 건너뜀 (--skip-backtest)")
        
        logger.info("\n" + "=" * 60)
        logger.info("Step 2: 현재 시점 트레이딩 시그널 생성")
        logger.info("=" * 60)
        
        signals = generate_trading_signals(settings)
        
        logger.info("\n✅ 시그널 생성 완료!")
        logger.info("결과: data/processed/trading_signals.json")
        
        # 시그널 요약 출력
        logger.info("\n" + "=" * 60)
        logger.info("시그널 요약")
        logger.info("=" * 60)
        
        buy_count = 0
        sell_count = 0
        hold_count = 0
        
        for ticker, timeframes in signals.items():
            for timeframe, signal in timeframes.items():
                if signal.signal_type == 'BUY':
                    buy_count += 1
                    logger.info(
                        f"📈 {ticker:6} {timeframe:4} BUY  @ ${signal.current_price:.2f} "
                        f"(SL: ${signal.stop_loss:.2f}, TP: ${signal.take_profit[0]:.2f}) "
                        f"Confidence: {signal.confidence:.0%}"
                    )
                elif signal.signal_type == 'SELL':
                    sell_count += 1
                    logger.info(
                        f"📉 {ticker:6} {timeframe:4} SELL @ ${signal.current_price:.2f} "
                        f"(SL: ${signal.stop_loss:.2f}, TP: ${signal.take_profit[0]:.2f}) "
                        f"Confidence: {signal.confidence:.0%}"
                    )
                else:
                    hold_count += 1
        
        logger.info("\n통계:")
        logger.info(f"  매수 시그널: {buy_count}")
        logger.info(f"  매도 시그널: {sell_count}")
        logger.info(f"  관망: {hold_count}")
        
        logger.info("\n" + "=" * 60)
        logger.info("✅ 완료!")
        logger.info("=" * 60)
        logger.info("\n다음 단계:")
        logger.info("  streamlit run src/dashboard/app.py")
        
    except KeyboardInterrupt:
        logger.info("\n\n사용자에 의해 중단되었습니다.")
        sys.exit(130)
    except Exception as e:
        logger.exception(f"오류 발생: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

