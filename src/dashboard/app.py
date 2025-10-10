"""Streamlit Dashboard - 메인 진입점"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict

import streamlit as st

# 프로젝트 루트를 Python path에 추가
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.analysis.indicators import calculate_indicators
from src.dashboard.components import (
    load_ohlcv_from_db,
    create_candlestick_chart,
    load_best_strategy,
    add_geometric_patterns_to_chart,
    add_candlestick_patterns_to_chart,
    add_smc_analysis_to_chart,
    add_wyckoff_analysis_to_chart,
    display_advanced_pattern_summary,
    display_pattern_based_recommendation
)

DEFAULT_DATA_PATH = Path("data/processed/latest_analysis.json")


def load_analysis_data(path: Path) -> Dict[str, Any]:
    """분석 결과 JSON 파일 로드"""
    if not path.exists():
        st.warning(f"Analysis file not found at {path}. Run run_analysis.py first.")
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        st.error(f"Failed to parse analysis file: {exc}")
        return {}


def display_basic_analysis_summary(analysis: Dict, ticker: str, timeframe: str):
    """기본 분석 결과 요약 표시 (기존 지표 및 패턴)"""
    
    if not analysis.get('data_available'):
        st.warning("분석 데이터가 없습니다.")
        return
    
    # 최적 전략 로드
    best_strategy = load_best_strategy(ticker, timeframe)
    
    if best_strategy:
        strategy_name = best_strategy.get('strategy', 'unknown')
        win_rate = best_strategy.get('win_rate', 0)
        score = best_strategy.get('score', 0)
        
        # 전략별 맞춤 설명
        strategy_explanations = {
            'rsi_oversold_overbought': {
                'title': 'RSI 과매수/과매도 전략',
                'description': f"""
                **🎯 선택된 최적 전략**: RSI 과매수/과매도
                **📈 백테스트 성과**: 승률 {win_rate:.1f}% | 신뢰도 {score:.1f}점
                
                **전략 설명**:
                - RSI가 30 이하일 때 매수 (과매도)
                - RSI가 70 이상일 때 매도 (과매수)
                
                **차트 보는 법**:
                - 🟢 아래 RSI 차트에서 **30선 아래** = 매수 기회
                - 🔴 아래 RSI 차트에서 **70선 위** = 매도 고려
                - 💡 현재 RSI 값을 확인하고 과매수/과매도 구간 체크
                """,
                'focus': 'RSI 차트를 중점적으로 확인하세요'
            },
            'ma_crossover': {
                'title': '이동평균 크로스오버 전략',
                'description': f"""
                **🎯 선택된 최적 전략**: 이동평균 크로스오버
                **📈 백테스트 성과**: 승률 {win_rate:.1f}% | 신뢰도 {score:.1f}점
                
                **전략 설명**:
                - 단기 이동평균이 장기 이동평균을 상향 돌파 → 매수 (골든크로스)
                - 단기 이동평균이 장기 이동평균을 하향 이탈 → 매도 (데드크로스)
                
                **차트 보는 법**:
                - 🟢 **SMA 20** (짧은 선)이 **SMA 50** (긴 선)을 위로 뚫으면 매수
                - 🔴 **SMA 20**이 **SMA 50**을 아래로 뚫으면 매도
                - 💡 두 선이 교차하는 지점이 중요한 매매 시점
                """,
                'focus': '이동평균선(SMA) 교차 지점을 주목하세요'
            },
            'bollinger_bounce': {
                'title': '볼린저 밴드 반등 전략',
                'description': f"""
                **🎯 선택된 최적 전략**: 볼린저 밴드 반등
                **📈 백테스트 성과**: 승률 {win_rate:.1f}% | 신뢰도 {score:.1f}점
                
                **전략 설명**:
                - 가격이 볼린저 밴드 **하단**에 닿으면 매수
                - 가격이 볼린저 밴드 **상단**에 닿으면 매도
                
                **차트 보는 법**:
                - 🟢 가격이 **회색 점선(하단)**까지 하락 → 반등 매수 기회
                - 🔴 가격이 **회색 점선(상단)**까지 상승 → 되돌림 매도 고려
                - 💡 밴드 폭이 좁아질수록 큰 변동성 예고
                """,
                'focus': '볼린저 밴드(BB Upper/Lower) 접촉 지점을 확인하세요'
            },
        }
        
        strategy_info = strategy_explanations.get(strategy_name)
        
        if strategy_info:
            st.info(strategy_info['description'])
            st.markdown(f"**💡 {strategy_info['focus']}**")
            st.markdown("---")
    
    # 기본 정보
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("데이터 포인트", f"{analysis.get('samples', 0):,}")
    
    with col2:
        price_change = analysis.get('price_change_pct', 0)
        st.metric("기간 수익률", f"{price_change:.2f}%",
                 delta=f"{price_change:.2f}%")
    
    with col3:
        indicators = analysis.get('indicators', {})
        momentum = indicators.get('momentum', {})
        rsi = momentum.get('rsi')
        if rsi:
            st.metric("현재 RSI", f"{rsi:.1f}",
                     delta="과매수" if rsi > 70 else "과매도" if rsi < 30 else "중립")
    
    with col4:
        patterns = analysis.get('patterns', {})
        pattern_summary = patterns.get('summary', {})
        trend = pattern_summary.get('trend', 'neutral')
        trend_emoji = "📈" if trend == 'uptrend' else "📉" if trend == 'downtrend' else "➡️"
        st.metric("추세", f"{trend_emoji} {trend}")
    
    # 지표 상세
    with st.expander("🔢 기술적 지표 상세"):
        indicators = analysis.get('indicators', {})
        
        # 모멘텀 지표
        st.write("**모멘텀 지표:**")
        momentum = indicators.get('momentum', {})
        
        col1, col2 = st.columns(2)
        with col1:
            if 'rsi' in momentum:
                rsi_signal = momentum.get('rsi_signal', 'neutral')
                st.write(f"- RSI: {momentum['rsi']:.2f} ({rsi_signal})")
            
            macd_data = momentum.get('macd', {})
            if macd_data and macd_data.get('value'):
                st.write(f"- MACD: {macd_data['value']:.4f}")
                st.write(f"  Signal: {macd_data.get('signal', 0):.4f}")
        
        with col2:
            stoch = momentum.get('stochastic', {})
            if stoch and stoch.get('k'):
                st.write(f"- Stochastic K: {stoch['k']:.2f}")
                st.write(f"  Stochastic D: {stoch.get('d', 0):.2f}")
        
        # 변동성 지표
        st.write("**변동성 지표:**")
        volatility = indicators.get('volatility', {})
        
        bb = volatility.get('bollinger_bands', {})
        if bb and bb.get('upper'):
            st.write(f"- 볼린저 밴드 Upper: {bb['upper']:.2f}")
            st.write(f"- 볼린저 밴드 Lower: {bb['lower']:.2f}")
            st.write(f"- BB %: {bb.get('percent', 0):.2%}")
        
        if 'atr' in volatility and volatility['atr']:
            st.write(f"- ATR: {volatility['atr']:.2f}")
    
    # 패턴 분석
    with st.expander("📈 차트 패턴 (기본)"):
        patterns = analysis.get('patterns', {})
        
        # 지지/저항
        sr = patterns.get('support_resistance', {})
        st.write("**지지/저항선:**")
        
        col1, col2 = st.columns(2)
        with col1:
            st.write("저항선:")
            for r in sr.get('resistance', [])[:5]:
                st.write(f"- ${r:.2f}")
        
        with col2:
            st.write("지지선:")
            for s in sr.get('support', [])[:5]:
                st.write(f"- ${s:.2f}")
        
        # 브레이크아웃
        breakouts = patterns.get('breakouts', [])
        if breakouts:
            st.write(f"**최근 브레이크아웃: {len(breakouts)}건**")
            for bo in breakouts[:3]:
                st.write(f"- {bo['type']}: ${bo['price']:.2f} (강도: {bo['strength']:.2%})")


def main() -> None:
    st.set_page_config(
        page_title="Signature Pattern Explorer",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    st.title("📊 Signature Pattern Explorer")
    st.markdown("---")
    
    # 사이드바 설정
    st.sidebar.header("⚙️ 설정")
    
    # 캐시 클리어 버튼
    if st.sidebar.button("🔄 캐시 클리어", help="데이터가 갱신되지 않으면 클릭하세요"):
        st.cache_data.clear()
        st.sidebar.success("캐시가 클리어되었습니다!")
        st.rerun()
    
    st.sidebar.markdown("---")
    
    # 분석 데이터 로드
    data_path_input = st.sidebar.text_input(
        "분석 JSON 경로",
        value=str(DEFAULT_DATA_PATH)
    )
    analysis_data = load_analysis_data(Path(data_path_input))
    
    if not analysis_data:
        st.info("분석 데이터를 기다리고 있습니다. `python scripts/run_analysis.py` 를 실행하세요.")
        return
    
    # 티커 선택
    tickers = sorted(analysis_data.keys())
    selected_ticker = st.sidebar.selectbox("📈 Ticker", options=tickers)
    
    if selected_ticker not in analysis_data:
        st.error(f"No data for {selected_ticker}")
        return
    
    # 타임프레임 선택 (논리적 순서로 정렬)
    timeframes_raw = list(analysis_data[selected_ticker].keys())
    
    # 타임프레임 정렬 순서 정의 (작은 것부터)
    timeframe_order = {
        # 분봉
        '1m': 1, '5m': 2, '10m': 3, '15m': 4, '30m': 5,
        # 시간봉
        '1h': 6, '2h': 7, '4h': 8,
        # 일봉 이상
        '1D': 9, '1W': 10, '1M': 11
    }
    
    timeframes = sorted(timeframes_raw, key=lambda x: timeframe_order.get(x, 999))
    selected_timeframe = st.sidebar.selectbox("⏰ Timeframe", options=timeframes)
    
    # 기간 탭 (설정 파일 순서 유지: all, 5Y, 1Y, 6M, 3M)
    periods_raw = list(analysis_data[selected_ticker][selected_timeframe].keys())
    
    # 기간 정렬 순서 정의
    period_order = {
        'all': 1, '5Y': 2, '1Y': 3, '6M': 4, '3M': 5, '1M': 6
    }
    
    periods = sorted(periods_raw, key=lambda x: period_order.get(x, 999))
    tabs = st.tabs(periods)
    
    for idx, (tab, period) in enumerate(zip(tabs, periods)):
        with tab:
            period_analysis = analysis_data[selected_ticker][selected_timeframe][period]
            
            # ✨ Period에 맞는 데이터 로드 (핵심 수정!)
            df = load_ohlcv_from_db(selected_ticker, selected_timeframe, period=period)
            
            if df.empty:
                st.warning(f"데이터베이스에 {selected_ticker}/{selected_timeframe}/{period} 데이터가 없습니다.")
                continue
            
            # 데이터 로드 정보 표시
            with st.expander("📊 로드된 데이터 정보", expanded=False):
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("데이터 포인트", f"{len(df):,}개")
                with col2:
                    st.metric("시작일", df.index[0].strftime('%Y-%m-%d'))
                with col3:
                    st.metric("종료일", df.index[-1].strftime('%Y-%m-%d'))
            
            # 지표 계산
            df = calculate_indicators(df)
            
            # 최적 전략 로드 및 추가
            best_strategy = load_best_strategy(selected_ticker, selected_timeframe)
            if best_strategy:
                period_analysis['best_strategy'] = best_strategy
            
            # 기본 분석 요약
            display_basic_analysis_summary(period_analysis, selected_ticker, selected_timeframe)
            
            st.markdown("---")
            
            # 고급 패턴 분석 요약
            display_advanced_pattern_summary(period_analysis)
            
            st.markdown("---")
            
            # 패턴 기반 추천
            display_pattern_based_recommendation(period_analysis, selected_ticker, selected_timeframe)
            
            st.markdown("---")
            
            # 차트 생성
            st.subheader("💹 가격 차트")
            fig = create_candlestick_chart(df, selected_ticker, selected_timeframe, period_analysis)
            
            # 고급 패턴 시각화 추가
            if 'advanced_patterns' in period_analysis:
                advanced = period_analysis['advanced_patterns']
                if 'geometric' in advanced:
                    add_geometric_patterns_to_chart(fig, df, advanced['geometric'])
                if 'candlestick' in advanced:
                    add_candlestick_patterns_to_chart(fig, df, advanced['candlestick'])
                if 'smc' in advanced:
                    add_smc_analysis_to_chart(fig, df, advanced['smc'])
                if 'wyckoff' in advanced:
                    add_wyckoff_analysis_to_chart(fig, df, advanced['wyckoff'])
            
            st.plotly_chart(fig, use_container_width=True, key=f"chart_{selected_ticker}_{selected_timeframe}_{period}_{idx}")
            
            # 원시 데이터 (접기)
            with st.expander("🔍 원시 분석 데이터 (JSON)"):
                st.json(period_analysis)


if __name__ == "__main__":
    main()
