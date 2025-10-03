from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict

import streamlit as st

DEFAULT_DATA_PATH = Path("data/processed/latest_analysis.json")


def load_data(path: Path) -> Dict[str, Any]:
    if not path.exists():
        st.warning(f"Analysis file not found at {path}. Run run_analysis.py first.")
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        st.error(f"Failed to parse analysis file: {exc}")
        return {}


def main() -> None:
    st.set_page_config(page_title="Signature Pattern Explorer", layout="wide")
    st.title("Signature Pattern Explorer")

    st.sidebar.header("Configuration")
    data_path_input = st.sidebar.text_input("Analysis JSON", value=str(DEFAULT_DATA_PATH))
    data = load_data(Path(data_path_input))

    if not data:
        st.info("Awaiting analysis data.")
        return

    tickers = sorted(data.keys())
    selected_ticker = st.sidebar.selectbox("Ticker", options=tickers)

    periods = list(data[selected_ticker].keys())
    tabs = st.tabs(periods)

    for tab, period in zip(tabs, periods):
        with tab:
            period_payload = data[selected_ticker][period]
            st.subheader(f"Period: {period}")
            st.json(period_payload)
            st.caption("Visualisations will be added once analysis modules are implemented.")


if __name__ == "__main__":
    main()
