"""분석 요약 표시 컴포넌트"""
import streamlit as st
from typing import Dict, Optional, List


def display_advanced_pattern_summary(analysis: Dict) -> None:
    """고급 패턴 분석 결과 요약"""
    
    if 'advanced_patterns' not in analysis:
        return
    
    advanced = analysis['advanced_patterns']
    
    st.subheader("🔍 고급 패턴 분석")
    
    col1, col2 = st.columns(2)
    
    # Geometric Patterns
    with col1:
        if 'geometric' in advanced:
            with st.expander("📐 기하학적 패턴", expanded=False):
                geo = advanced['geometric']
                
                detected_patterns = []
                
                # Head & Shoulders
                if geo.get('head_and_shoulders'):
                    hs_list = geo['head_and_shoulders'] if isinstance(geo['head_and_shoulders'], list) else [geo['head_and_shoulders']]
                    for hs in hs_list:
                        if isinstance(hs, dict) and hs.get('detected'):
                            detected_patterns.append("❌ Head & Shoulders (하락 전환)")
                            break
                
                # Inverse H&S
                if geo.get('inverse_head_and_shoulders'):
                    ihs_list = geo['inverse_head_and_shoulders'] if isinstance(geo['inverse_head_and_shoulders'], list) else [geo['inverse_head_and_shoulders']]
                    for ihs in ihs_list:
                        if isinstance(ihs, dict) and ihs.get('detected'):
                            detected_patterns.append("✅ Inverse H&S (상승 전환)")
                            break
                
                # Double Top
                if geo.get('double_top'):
                    dt_list = geo['double_top'] if isinstance(geo['double_top'], list) else [geo['double_top']]
                    for dt in dt_list:
                        if isinstance(dt, dict) and dt.get('detected'):
                            detected_patterns.append("❌ Double Top (저항)")
                            break
                
                # Double Bottom
                if geo.get('double_bottom'):
                    db_list = geo['double_bottom'] if isinstance(geo['double_bottom'], list) else [geo['double_bottom']]
                    for db in db_list:
                        if isinstance(db, dict) and db.get('detected'):
                            detected_patterns.append("✅ Double Bottom (지지)")
                            break
                
                # Triangles
                if geo.get('triangles') and isinstance(geo['triangles'], list):
                    for tri in geo['triangles']:
                        if isinstance(tri, dict):
                            tri_type = tri.get('type', 'unknown')
                            detected_patterns.append(f"🔺 {tri_type.title()} Triangle")
                
                # Cup & Handle
                if geo.get('cup_and_handle'):
                    ch_list = geo['cup_and_handle'] if isinstance(geo['cup_and_handle'], list) else [geo['cup_and_handle']]
                    for ch in ch_list:
                        if isinstance(ch, dict) and ch.get('detected'):
                            detected_patterns.append("☕ Cup & Handle (상승)")
                            break
                
                # Wedges
                if geo.get('rising_wedge'):
                    detected_patterns.append("📐 Rising Wedge (하락 가능)")
                if geo.get('falling_wedge'):
                    detected_patterns.append("📐 Falling Wedge (상승 가능)")
                
                if detected_patterns:
                    for pattern in detected_patterns:
                        st.write(f"- {pattern}")
                else:
                    st.info("감지된 기하학적 패턴이 없습니다.")
        
        # SMC Analysis
        if 'smc' in advanced:
            with st.expander("💰 Smart Money Concepts", expanded=False):
                smc = advanced['smc']
                
                supply_count = len(smc.get('supply_zones', [])) if isinstance(smc.get('supply_zones'), list) else 0
                demand_count = len(smc.get('demand_zones', [])) if isinstance(smc.get('demand_zones'), list) else 0
                ob_count = len(smc.get('order_blocks', [])) if isinstance(smc.get('order_blocks'), list) else 0
                
                st.write(f"- 🔴 Supply Zones (저항): **{supply_count}개**")
                st.write(f"- 🟢 Demand Zones (지지): **{demand_count}개**")
                st.write(f"- 📦 Order Blocks: **{ob_count}개**")
                
                if smc.get('liquidity_sweep'):
                    st.warning("⚠️ Liquidity Sweep 감지 - 가짜 돌파 가능성")
                
                if smc.get('fair_value_gap'):
                    fvg_list = smc['fair_value_gap'] if isinstance(smc['fair_value_gap'], list) else [smc['fair_value_gap']]
                    st.info(f"📊 Fair Value Gap: {len(fvg_list)}개 감지")
    
    # Candlestick Patterns & Wyckoff
    with col2:
        if 'candlestick' in advanced:
            with st.expander("🕯️ 캔들스틱 패턴", expanded=False):
                candle = advanced['candlestick']
                
                detected = []
                
                # Doji
                if candle.get('doji') and isinstance(candle['doji'], list):
                    if any(isinstance(d, dict) and d.get('detected') for d in candle['doji']):
                        detected.append("💠 Doji (전환 신호)")
                
                # Hammer
                if candle.get('hammer') and isinstance(candle['hammer'], list):
                    if any(isinstance(h, dict) and h.get('detected') for h in candle['hammer']):
                        detected.append("🔨 Hammer (매수 신호)")
                
                # Inverted Hammer
                if candle.get('inverted_hammer') and isinstance(candle['inverted_hammer'], list):
                    if any(isinstance(ih, dict) and ih.get('detected') for ih in candle['inverted_hammer']):
                        detected.append("🔨 Inverted Hammer")
                
                # Shooting Star
                if candle.get('shooting_star') and isinstance(candle['shooting_star'], list):
                    if any(isinstance(ss, dict) and ss.get('detected') for ss in candle['shooting_star']):
                        detected.append("⭐ Shooting Star (매도 신호)")
                
                # Engulfing
                if candle.get('bullish_engulfing') and isinstance(candle['bullish_engulfing'], list):
                    if any(isinstance(be, dict) and be.get('detected') for be in candle['bullish_engulfing']):
                        detected.append("📈 Bullish Engulfing (강한 매수)")
                
                if candle.get('bearish_engulfing') and isinstance(candle['bearish_engulfing'], list):
                    if any(isinstance(be, dict) and be.get('detected') for be in candle['bearish_engulfing']):
                        detected.append("📉 Bearish Engulfing (강한 매도)")
                
                # Harami
                if candle.get('harami'):
                    detected.append("🤰 Harami (반전)")
                
                # Morning/Evening Star
                if candle.get('morning_star') and isinstance(candle['morning_star'], list):
                    if any(isinstance(ms, dict) and ms.get('detected') for ms in candle['morning_star']):
                        detected.append("🌅 Morning Star (상승 전환)")
                
                if candle.get('evening_star') and isinstance(candle['evening_star'], list):
                    if any(isinstance(es, dict) and es.get('detected') for es in candle['evening_star']):
                        detected.append("🌆 Evening Star (하락 전환)")
                
                # Three White Soldiers / Three Black Crows
                if candle.get('three_white_soldiers'):
                    detected.append("⚪⚪⚪ Three White Soldiers (강한 상승)")
                if candle.get('three_black_crows'):
                    detected.append("⚫⚫⚫ Three Black Crows (강한 하락)")
                
                if detected:
                    for pattern in detected:
                        st.write(f"- {pattern}")
                else:
                    st.info("감지된 캔들스틱 패턴이 없습니다.")
        
        # Wyckoff
        if 'wyckoff' in advanced:
            with st.expander("📊 Wyckoff 분석", expanded=False):
                wyckoff = advanced['wyckoff']
                
                phase = wyckoff.get('phase', 'unknown')
                phase_names = {
                    'accumulation': '🟢 축적 단계 (매수 구간)',
                    'markup': '📈 상승 단계',
                    'distribution': '🔴 분산 단계 (매도 구간)',
                    'markdown': '📉 하락 단계',
                    'unknown': '❓ 불명확'
                }
                
                st.write(f"**현재 단계**: {phase_names.get(phase, phase)}")
                
                if wyckoff.get('spring') and isinstance(wyckoff['spring'], list):
                    if any(isinstance(s, dict) and s.get('detected') for s in wyckoff['spring']):
                        st.success("✅ Spring 패턴 감지 - 반등 가능성 높음")
                
                if wyckoff.get('upthrust') and isinstance(wyckoff['upthrust'], list):
                    if any(isinstance(u, dict) and u.get('detected') for u in wyckoff['upthrust']):
                        st.warning("⚠️ Upthrust 감지 - 하락 가능성")
                
                if wyckoff.get('volume_spread_analysis'):
                    vsa = wyckoff['volume_spread_analysis']
                    if isinstance(vsa, dict):
                        st.write(f"- VSA Score: {vsa.get('score', 'N/A')}")


def display_pattern_based_recommendation(analysis: Dict, ticker: str, timeframe: str) -> None:
    """패턴 기반 매매 추천"""
    
    if 'advanced_patterns' not in analysis:
        return
    
    advanced = analysis['advanced_patterns']
    
    # 신호 수집
    buy_signals = []
    sell_signals = []
    neutral_signals = []
    
    # Geometric patterns
    geo = advanced.get('geometric', {})
    if isinstance(geo, dict):
        # Inverse H&S
        if geo.get('inverse_head_and_shoulders'):
            ihs_list = geo['inverse_head_and_shoulders'] if isinstance(geo['inverse_head_and_shoulders'], list) else [geo['inverse_head_and_shoulders']]
            if any(isinstance(ihs, dict) and ihs.get('detected') for ihs in ihs_list):
                buy_signals.append("Inverse H&S 상승 전환 패턴")
        
        # H&S
        if geo.get('head_and_shoulders'):
            hs_list = geo['head_and_shoulders'] if isinstance(geo['head_and_shoulders'], list) else [geo['head_and_shoulders']]
            if any(isinstance(hs, dict) and hs.get('detected') for hs in hs_list):
                sell_signals.append("H&S 하락 전환 패턴")
        
        # Double Bottom
        if geo.get('double_bottom'):
            db_list = geo['double_bottom'] if isinstance(geo['double_bottom'], list) else [geo['double_bottom']]
            if any(isinstance(db, dict) and db.get('detected') for db in db_list):
                buy_signals.append("Double Bottom 지지 확인")
        
        # Double Top
        if geo.get('double_top'):
            dt_list = geo['double_top'] if isinstance(geo['double_top'], list) else [geo['double_top']]
            if any(isinstance(dt, dict) and dt.get('detected') for dt in dt_list):
                sell_signals.append("Double Top 저항 확인")
        
        # Cup & Handle
        if geo.get('cup_and_handle'):
            ch_list = geo['cup_and_handle'] if isinstance(geo['cup_and_handle'], list) else [geo['cup_and_handle']]
            if any(isinstance(ch, dict) and ch.get('detected') for ch in ch_list):
                buy_signals.append("Cup & Handle 상승 패턴")
    
    # Candlestick
    candle = advanced.get('candlestick', {})
    if isinstance(candle, dict):
        bullish_candles = ['hammer', 'bullish_engulfing', 'morning_star', 'three_white_soldiers']
        bearish_candles = ['shooting_star', 'bearish_engulfing', 'evening_star', 'three_black_crows']
        
        for pattern_name in bullish_candles:
            if candle.get(pattern_name):
                pattern_list = candle[pattern_name] if isinstance(candle[pattern_name], list) else [candle[pattern_name]]
                if any(isinstance(p, dict) and p.get('detected') for p in pattern_list):
                    buy_signals.append("강한 반전 캔들 패턴")
                    break
        
        for pattern_name in bearish_candles:
            if candle.get(pattern_name):
                pattern_list = candle[pattern_name] if isinstance(candle[pattern_name], list) else [candle[pattern_name]]
                if any(isinstance(p, dict) and p.get('detected') for p in pattern_list):
                    sell_signals.append("약세 반전 캔들 패턴")
                    break
    
    # SMC
    smc = advanced.get('smc', {})
    if isinstance(smc, dict):
        demand_zones = len(smc.get('demand_zones', [])) if isinstance(smc.get('demand_zones'), list) else 0
        supply_zones = len(smc.get('supply_zones', [])) if isinstance(smc.get('supply_zones'), list) else 0
        
        if demand_zones > supply_zones and demand_zones > 0:
            buy_signals.append(f"수요존 우세 ({demand_zones}개)")
        elif supply_zones > demand_zones and supply_zones > 0:
            sell_signals.append(f"공급존 우세 ({supply_zones}개)")
    
    # Wyckoff
    wyckoff = advanced.get('wyckoff', {})
    if isinstance(wyckoff, dict):
        phase = wyckoff.get('phase', '')
        if phase == 'accumulation':
            buy_signals.append("Wyckoff 축적 단계")
        elif phase == 'distribution':
            sell_signals.append("Wyckoff 분산 단계")
        
        if wyckoff.get('spring') and isinstance(wyckoff['spring'], list):
            if any(isinstance(s, dict) and s.get('detected') for s in wyckoff['spring']):
                buy_signals.append("Spring 패턴 (강한 반등)")
        
        if wyckoff.get('upthrust') and isinstance(wyckoff['upthrust'], list):
            if any(isinstance(u, dict) and u.get('detected') for u in wyckoff['upthrust']):
                sell_signals.append("Upthrust 패턴 (하락 가능)")
    
    # 종합 판단
    st.subheader("🎯 패턴 기반 종합 판단")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("매수 신호", len(buy_signals))
        if buy_signals:
            with st.expander("상세 보기"):
                for signal in buy_signals:
                    st.write(f"✅ {signal}")
    
    with col2:
        st.metric("매도 신호", len(sell_signals))
        if sell_signals:
            with st.expander("상세 보기"):
                for signal in sell_signals:
                    st.write(f"❌ {signal}")
    
    with col3:
        total_signals = len(buy_signals) + len(sell_signals)
        if total_signals == 0:
            recommendation = "중립"
            emoji = "➡️"
            color = "gray"
        elif len(buy_signals) > len(sell_signals):
            recommendation = "매수 고려"
            emoji = "📈"
            color = "green"
        elif len(sell_signals) > len(buy_signals):
            recommendation = "매도 고려"
            emoji = "📉"
            color = "red"
        else:
            recommendation = "관망"
            emoji = "⚠️"
            color = "orange"
        
        st.metric("추천", f"{emoji} {recommendation}")
    
    # 추가 설명
    if total_signals > 0:
        st.info(f"""
        **💡 패턴 분석 요약**:
        - 총 {total_signals}개의 신호가 감지되었습니다.
        - 매수 신호: {len(buy_signals)}개
        - 매도 신호: {len(sell_signals)}개
        
        ⚠️ 이 추천은 패턴 분석에만 기반하며, 실제 투자 결정 시 다른 지표와 함께 종합적으로 판단하세요.
        """)

