from __future__ import annotations

import argparse
import logging
import sys
from datetime import datetime
from pathlib import Path

# 프로젝트 루트를 Python path에 추가
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.collect.data_collector import DataCollector
from src.config import SettingsError, load_settings


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Collect OHLCV data for configured tickers")
    parser.add_argument("--config", type=Path, default=None, help="Path to settings TOML file")
    parser.add_argument("--backfill", choices=["none", "recent", "all"], default="none")
    parser.add_argument("--as-of", type=str, default=None, help="Override collection date (YYYY-MM-DD)")
    parser.add_argument("--log-dir", type=Path, default=Path("logs"))
    return parser.parse_args()


def configure_logging(log_dir: Path) -> None:
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / "collect_data.log"
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.FileHandler(log_path, encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )


def main() -> None:
    args = parse_args()
    configure_logging(args.log_dir)

    try:
        settings = load_settings(args.config)
    except SettingsError as exc:
        logging.error("Configuration error: %s", exc)
        raise SystemExit(1) from exc

    collector = DataCollector(settings=settings)

    if args.backfill != "none":
        collector.backfill(mode=args.backfill)

    as_of = None
    if args.as_of:
        as_of = datetime.strptime(args.as_of, "%Y-%m-%d")

    collector.run_daily(as_of=as_of)


if __name__ == "__main__":
    main()
