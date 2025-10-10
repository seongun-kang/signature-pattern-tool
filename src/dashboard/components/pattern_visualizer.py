"""고급 패턴을 차트에 시각화하는 모듈"""
from typing import Dict, Optional, List
import pandas as pd
import plotly.graph_objects as go


def add_geometric_patterns_to_chart(
    fig: go.Figure, 
    df: pd.DataFrame, 
    patterns: Dict,
    row: int = 1
) -> None:
    """기하학적 패턴을 차트에 추가"""
    
    # Head & Shoulders
    if patterns.get('head_and_shoulders') and isinstance(patterns['head_and_shoulders'], list):
        for pattern in patterns['head_and_shoulders']:
            if isinstance(pattern, dict) and pattern.get('detected'):
                # 헤드앤숄더 마커 추가
                idx = pattern.get('head_index')
                if idx is not None and 0 <= idx < len(df):
                    fig.add_annotation(
                        x=df.index[idx],
                        y=df.iloc[idx]['high'],
                        text="H&S ⬇️",
                        showarrow=True,
                        arrowhead=2,
                        arrowcolor="red",
                        font=dict(size=12, color="white"),
                        bgcolor="red",
                        row=row, col=1
                    )
    
    # Inverse Head & Shoulders
    if patterns.get('inverse_head_and_shoulders') and isinstance(patterns['inverse_head_and_shoulders'], list):
        for pattern in patterns['inverse_head_and_shoulders']:
            if isinstance(pattern, dict) and pattern.get('detected'):
                idx = pattern.get('head_index')
                if idx is not None and 0 <= idx < len(df):
                    fig.add_annotation(
                        x=df.index[idx],
                        y=df.iloc[idx]['low'],
                        text="IH&S ⬆️",
                        showarrow=True,
                        arrowhead=2,
                        arrowcolor="green",
                        font=dict(size=12, color="white"),
                        bgcolor="green",
                        row=row, col=1
                    )
    
    # Double Top
    if patterns.get('double_top') and isinstance(patterns['double_top'], list):
        for pattern in patterns['double_top']:
            if isinstance(pattern, dict) and pattern.get('detected'):
                peak1_idx = pattern.get('peak1_index')
                peak2_idx = pattern.get('peak2_index')
                if peak1_idx is not None and peak2_idx is not None and 0 <= peak1_idx < len(df) and 0 <= peak2_idx < len(df):
                    # 두 고점을 선으로 연결
                    fig.add_trace(
                        go.Scatter(
                            x=[df.index[peak1_idx], df.index[peak2_idx]],
                            y=[df.iloc[peak1_idx]['high'], df.iloc[peak2_idx]['high']],
                            mode='lines+markers',
                            line=dict(color='red', width=3, dash='dash'),
                            marker=dict(size=12, symbol='x'),
                            name='Double Top',
                            showlegend=False
                        ),
                        row=row, col=1
                    )
    
    # Double Bottom
    if patterns.get('double_bottom') and isinstance(patterns['double_bottom'], list):
        for pattern in patterns['double_bottom']:
            if isinstance(pattern, dict) and pattern.get('detected'):
                trough1_idx = pattern.get('trough1_index')
                trough2_idx = pattern.get('trough2_index')
                if trough1_idx is not None and trough2_idx is not None and 0 <= trough1_idx < len(df) and 0 <= trough2_idx < len(df):
                    # 두 저점을 선으로 연결
                    fig.add_trace(
                        go.Scatter(
                            x=[df.index[trough1_idx], df.index[trough2_idx]],
                            y=[df.iloc[trough1_idx]['low'], df.iloc[trough2_idx]['low']],
                            mode='lines+markers',
                            line=dict(color='green', width=3, dash='dash'),
                            marker=dict(size=12, symbol='circle'),
                            name='Double Bottom',
                            showlegend=False
                        ),
                        row=row, col=1
                    )
    
    # Triangles (삼각수렴)
    if patterns.get('triangles') and isinstance(patterns['triangles'], list):
        for i, triangle in enumerate(patterns['triangles']):
            if isinstance(triangle, dict) and triangle.get('type'):
                # 추세선 색상 결정
                tri_type = triangle.get('type', '')
                if 'ascending' in tri_type.lower():
                    color = 'green'
                elif 'descending' in tri_type.lower():
                    color = 'red'
                else:
                    color = 'orange'
                
                # 상단 추세선
                start_idx = triangle.get('start_index', 0)
                end_idx = triangle.get('end_index', len(df) - 1)
                if 0 <= start_idx < len(df) and 0 <= end_idx < len(df):
                    upper_start = triangle.get('upper_start', df.iloc[start_idx]['high'])
                    upper_end = triangle.get('upper_end', df.iloc[end_idx]['high'])
                    lower_start = triangle.get('lower_start', df.iloc[start_idx]['low'])
                    lower_end = triangle.get('lower_end', df.iloc[end_idx]['low'])
                    
                    # 상단선
                    fig.add_trace(
                        go.Scatter(
                            x=[df.index[start_idx], df.index[end_idx]],
                            y=[upper_start, upper_end],
                            mode='lines',
                            line=dict(color=color, width=2, dash='dot'),
                            name=f"{tri_type} △",
                            showlegend=True if i == 0 else False
                        ),
                        row=row, col=1
                    )
                    
                    # 하단선
                    fig.add_trace(
                        go.Scatter(
                            x=[df.index[start_idx], df.index[end_idx]],
                            y=[lower_start, lower_end],
                            mode='lines',
                            line=dict(color=color, width=2, dash='dot'),
                            showlegend=False
                        ),
                        row=row, col=1
                    )


def add_candlestick_patterns_to_chart(
    fig: go.Figure,
    df: pd.DataFrame,
    patterns: Dict,
    row: int = 1
) -> None:
    """캔들스틱 패턴을 차트에 마커로 추가"""
    
    # Doji
    if patterns.get('doji') and isinstance(patterns['doji'], list):
        doji_indices = [p.get('index') for p in patterns['doji'] if isinstance(p, dict) and p.get('detected') and p.get('index') is not None]
        if doji_indices:
            valid_indices = [idx for idx in doji_indices if 0 <= idx < len(df)]
            if valid_indices:
                doji_df = df.iloc[valid_indices]
                fig.add_trace(
                    go.Scatter(
                        x=doji_df.index,
                        y=doji_df['close'],
                        mode='markers',
                        marker=dict(symbol='diamond', size=12, color='yellow', line=dict(width=2, color='black')),
                        name='Doji 💠',
                        hovertemplate='<b>Doji</b><br>전환 신호<br><extra></extra>'
                    ),
                    row=row, col=1
                )
    
    # Hammer
    if patterns.get('hammer') and isinstance(patterns['hammer'], list):
        hammer_indices = [p.get('index') for p in patterns['hammer'] if isinstance(p, dict) and p.get('detected') and p.get('index') is not None]
        if hammer_indices:
            valid_indices = [idx for idx in hammer_indices if 0 <= idx < len(df)]
            if valid_indices:
                hammer_df = df.iloc[valid_indices]
                fig.add_trace(
                    go.Scatter(
                        x=hammer_df.index,
                        y=hammer_df['low'],
                        mode='markers',
                        marker=dict(symbol='triangle-up', size=15, color='lime'),
                        name='Hammer 🔨',
                        hovertemplate='<b>Hammer</b><br>강한 매수 신호<br><extra></extra>'
                    ),
                    row=row, col=1
                )
    
    # Shooting Star
    if patterns.get('shooting_star') and isinstance(patterns['shooting_star'], list):
        star_indices = [p.get('index') for p in patterns['shooting_star'] if isinstance(p, dict) and p.get('detected') and p.get('index') is not None]
        if star_indices:
            valid_indices = [idx for idx in star_indices if 0 <= idx < len(df)]
            if valid_indices:
                star_df = df.iloc[valid_indices]
                fig.add_trace(
                    go.Scatter(
                        x=star_df.index,
                        y=star_df['high'],
                        mode='markers',
                        marker=dict(symbol='triangle-down', size=15, color='red'),
                        name='Shooting Star ⭐',
                        hovertemplate='<b>Shooting Star</b><br>매도 신호<br><extra></extra>'
                    ),
                    row=row, col=1
                )
    
    # Bullish Engulfing
    if patterns.get('bullish_engulfing') and isinstance(patterns['bullish_engulfing'], list):
        bull_indices = [p.get('index') for p in patterns['bullish_engulfing'] if isinstance(p, dict) and p.get('detected') and p.get('index') is not None]
        if bull_indices:
            valid_indices = [idx for idx in bull_indices if 0 <= idx < len(df)]
            if valid_indices:
                bull_df = df.iloc[valid_indices]
                fig.add_trace(
                    go.Scatter(
                        x=bull_df.index,
                        y=bull_df['low'],
                        mode='markers',
                        marker=dict(symbol='star', size=18, color='green'),
                        name='Bullish Engulfing 📈',
                        hovertemplate='<b>상승 Engulfing</b><br>매수 신호<br><extra></extra>'
                    ),
                    row=row, col=1
                )
    
    # Bearish Engulfing
    if patterns.get('bearish_engulfing') and isinstance(patterns['bearish_engulfing'], list):
        bear_indices = [p.get('index') for p in patterns['bearish_engulfing'] if isinstance(p, dict) and p.get('detected') and p.get('index') is not None]
        if bear_indices:
            valid_indices = [idx for idx in bear_indices if 0 <= idx < len(df)]
            if valid_indices:
                bear_df = df.iloc[valid_indices]
                fig.add_trace(
                    go.Scatter(
                        x=bear_df.index,
                        y=bear_df['high'],
                        mode='markers',
                        marker=dict(symbol='star', size=18, color='red'),
                        name='Bearish Engulfing 📉',
                        hovertemplate='<b>하락 Engulfing</b><br>매도 신호<br><extra></extra>'
                    ),
                    row=row, col=1
                )
    
    # Morning Star
    if patterns.get('morning_star') and isinstance(patterns['morning_star'], list):
        morning_indices = [p.get('index') for p in patterns['morning_star'] if isinstance(p, dict) and p.get('detected') and p.get('index') is not None]
        if morning_indices:
            valid_indices = [idx for idx in morning_indices if 0 <= idx < len(df)]
            if valid_indices:
                morning_df = df.iloc[valid_indices]
                fig.add_trace(
                    go.Scatter(
                        x=morning_df.index,
                        y=morning_df['low'],
                        mode='markers',
                        marker=dict(symbol='star-triangle-up', size=20, color='gold'),
                        name='Morning Star 🌅',
                        hovertemplate='<b>Morning Star</b><br>상승 전환<br><extra></extra>'
                    ),
                    row=row, col=1
                )
    
    # Evening Star
    if patterns.get('evening_star') and isinstance(patterns['evening_star'], list):
        evening_indices = [p.get('index') for p in patterns['evening_star'] if isinstance(p, dict) and p.get('detected') and p.get('index') is not None]
        if evening_indices:
            valid_indices = [idx for idx in evening_indices if 0 <= idx < len(df)]
            if valid_indices:
                evening_df = df.iloc[valid_indices]
                fig.add_trace(
                    go.Scatter(
                        x=evening_df.index,
                        y=evening_df['high'],
                        mode='markers',
                        marker=dict(symbol='star-triangle-down', size=20, color='darkred'),
                        name='Evening Star 🌆',
                        hovertemplate='<b>Evening Star</b><br>하락 전환<br><extra></extra>'
                    ),
                    row=row, col=1
                )


def add_smc_analysis_to_chart(
    fig: go.Figure,
    df: pd.DataFrame,
    smc: Dict,
    row: int = 1
) -> None:
    """Smart Money Concepts 분석 추가"""
    
    # Supply Zones (저항 구역)
    if smc.get('supply_zones') and isinstance(smc['supply_zones'], list):
        for i, zone in enumerate(smc['supply_zones'][:3]):  # 상위 3개만
            if isinstance(zone, dict):
                low_price = zone.get('low', zone.get('price', 0))
                high_price = zone.get('high', zone.get('price', 0))
                
                if low_price and high_price:
                    fig.add_hrect(
                        y0=low_price, y1=high_price,
                        fillcolor="red", opacity=0.15,
                        layer="below", line_width=0,
                        annotation_text=f"Supply {i+1}" if i == 0 else "",
                        annotation_position="right",
                        row=row, col=1
                    )
    
    # Demand Zones (지지 구역)
    if smc.get('demand_zones') and isinstance(smc['demand_zones'], list):
        for i, zone in enumerate(smc['demand_zones'][:3]):
            if isinstance(zone, dict):
                low_price = zone.get('low', zone.get('price', 0))
                high_price = zone.get('high', zone.get('price', 0))
                
                if low_price and high_price:
                    fig.add_hrect(
                        y0=low_price, y1=high_price,
                        fillcolor="green", opacity=0.15,
                        layer="below", line_width=0,
                        annotation_text=f"Demand {i+1}" if i == 0 else "",
                        annotation_position="right",
                        row=row, col=1
                    )
    
    # Order Blocks
    if smc.get('order_blocks') and isinstance(smc['order_blocks'], list):
        for ob in smc['order_blocks'][:5]:  # 최근 5개만
            if isinstance(ob, dict):
                ob_type = ob.get('type', 'unknown')
                start_idx = ob.get('start_index')
                end_idx = ob.get('end_index')
                
                if start_idx is not None and end_idx is not None and 0 <= start_idx < len(df) and 0 <= end_idx < len(df):
                    color = "lightblue" if ob_type == 'bullish' else "lightsalmon"
                    fig.add_vrect(
                        x0=df.index[start_idx], x1=df.index[end_idx],
                        fillcolor=color, opacity=0.2,
                        layer="below", line_width=0,
                        row=row, col=1
                    )


def add_wyckoff_analysis_to_chart(
    fig: go.Figure,
    df: pd.DataFrame,
    wyckoff: Dict,
    row: int = 1
) -> None:
    """Wyckoff 분석 추가"""
    
    # Spring 패턴 (반등 신호)
    if wyckoff.get('spring') and isinstance(wyckoff['spring'], list):
        for spring in wyckoff['spring']:
            if isinstance(spring, dict) and spring.get('detected'):
                idx = spring.get('index')
                if idx is not None and 0 <= idx < len(df):
                    fig.add_annotation(
                        x=df.index[idx],
                        y=df.iloc[idx]['low'],
                        text="Spring ⬆️",
                        showarrow=True,
                        arrowhead=2,
                        arrowcolor="green",
                        font=dict(size=10, color="white"),
                        bgcolor="green",
                        row=row, col=1
                    )
    
    # Upthrust 패턴 (하락 신호)
    if wyckoff.get('upthrust') and isinstance(wyckoff['upthrust'], list):
        for upthrust in wyckoff['upthrust']:
            if isinstance(upthrust, dict) and upthrust.get('detected'):
                idx = upthrust.get('index')
                if idx is not None and 0 <= idx < len(df):
                    fig.add_annotation(
                        x=df.index[idx],
                        y=df.iloc[idx]['high'],
                        text="Upthrust ⬇️",
                        showarrow=True,
                        arrowhead=2,
                        arrowcolor="red",
                        font=dict(size=10, color="white"),
                        bgcolor="red",
                        row=row, col=1
                    )

