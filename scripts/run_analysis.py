from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

# 프로젝트 루트를 Python path에 추가
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.analysis.pattern_engine import PatternEngine
from src.config import SettingsError, load_settings


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate signature pattern artefacts")
    parser.add_argument("--config", type=Path, default=None, help="Path to settings TOML file")
    parser.add_argument("--output-dir", type=Path, default=None, help="Override output directory for JSON artefacts")
    parser.add_argument("--log-dir", type=Path, default=Path("logs"))
    return parser.parse_args()


def configure_logging(log_dir: Path) -> None:
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / "run_analysis.log"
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

    engine = PatternEngine(settings=settings)
    engine.run(output_dir=args.output_dir)


if __name__ == "__main__":
    main()
