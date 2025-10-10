"""차트 생성 모듈"""
import json
from pathlib import Path
from typing import Dict, Optional

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots


def load_best_strategy(ticker: str, timeframe: str) -> Optional[Dict]:
    """최적 전략 정보 로드"""
    try:
        strategies_path = Path("data/processed/best_strategies.json")
        if strategies_path.exists():
            strategies = json.loads(strategies_path.read_text(encoding='utf-8'))
            if ticker in strategies and timeframe in strategies[ticker]:
                return strategies[ticker][timeframe]
    except:
        pass
    return None


def create_candlestick_chart(
    df: pd.DataFrame,
    ticker: str,
    timeframe: str,
    analysis: Optional[Dict] = None
) -> go.Figure:
    """캔들스틱 차트 생성 (지표 오버레이 포함)"""
    
    if df.empty:
        fig = go.Figure()
        fig.add_annotation(text="No data available", xref="paper", yref="paper",
                          x=0.5, y=0.5, showarrow=False, font_size=20)
        return fig
    
    # 최적 전략 정보 (나중에 시각화용)
    best_strategy = None
    if analysis and 'best_strategy' in analysis:
        best_strategy = analysis['best_strategy']
    
    # 서브플롯 생성 (가격 차트 + 거래량 + RSI)
    fig = make_subplots(
        rows=3, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.03,
        row_heights=[0.6, 0.2, 0.2],
        subplot_titles=(f'{ticker} - {timeframe}', 'Volume (거래량)', 'RSI (상대강도지수)')
    )
    
    # 캔들스틱
    fig.add_trace(
        go.Candlestick(
            x=df.index,
            open=df['open'],
            high=df['high'],
            low=df['low'],
            close=df['close'],
            name='가격',
            hovertext='시가/고가/저가/종가'
        ),
        row=1, col=1
    )
    
    # 이동평균선 추가 (분석 데이터에 있으면)
    if analysis and 'indicators' in analysis:
        indicators = analysis['indicators']
        mas = indicators.get('moving_averages', {})
        
        # SMA 추가
        for key, value in mas.items():
            if value and 'sma' in key:
                period = key.split('_')[1]
                # DataFrame에 해당 컬럼이 있으면 표시
                col_name = f'sma_{period}'
                if col_name in df.columns:
                    fig.add_trace(
                        go.Scatter(
                            x=df.index,
                            y=df[col_name],
                            name=f'SMA {period}',
                            line=dict(width=1),
                            hovertemplate=f'<b>SMA {period}일</b><br>' +
                                        f'{period}일 단순이동평균<br>' +
                                        '가격: %{y:.2f}<br>' +
                                        '<extra></extra>'
                        ),
                        row=1, col=1
                    )
        
        # 볼린저 밴드
        if 'bb_upper' in df.columns:
            fig.add_trace(
                go.Scatter(
                    x=df.index,
                    y=df['bb_upper'],
                    name='BB 상단',
                    line=dict(width=1, dash='dash', color='gray'),
                    opacity=0.5,
                    hovertemplate='<b>볼린저 밴드 상단</b><br>' +
                                '과매수 구간<br>' +
                                '가격: %{y:.2f}<br>' +
                                '<extra></extra>'
                ),
                row=1, col=1
            )
            fig.add_trace(
                go.Scatter(
                    x=df.index,
                    y=df['bb_lower'],
                    name='BB 하단',
                    line=dict(width=1, dash='dash', color='gray'),
                    opacity=0.5,
                    fill='tonexty',
                    fillcolor='rgba(128,128,128,0.1)',
                    hovertemplate='<b>볼린저 밴드 하단</b><br>' +
                                '과매도 구간<br>' +
                                '가격: %{y:.2f}<br>' +
                                '<extra></extra>'
                ),
                row=1, col=1
            )
    
    # 지지/저항선 표시
    if analysis and 'patterns' in analysis:
        patterns = analysis['patterns']
        sr = patterns.get('support_resistance', {})
        
        # 저항선
        for resistance in sr.get('resistance', [])[:3]:  # 상위 3개만
            fig.add_hline(
                y=resistance,
                line=dict(color='red', width=1, dash='dash'),
                row=1, col=1,
                annotation_text=f"R: {resistance:.2f}",
                annotation_position="right"
            )
        
        # 지지선
        for support in sr.get('support', [])[:3]:
            fig.add_hline(
                y=support,
                line=dict(color='green', width=1, dash='dash'),
                row=1, col=1,
                annotation_text=f"S: {support:.2f}",
                annotation_position="right"
            )
    
    # 거래량
    colors = ['red' if df['close'].iloc[i] < df['open'].iloc[i] else 'green'
              for i in range(len(df))]
    
    fig.add_trace(
        go.Bar(
            x=df.index,
            y=df['volume'],
            name='거래량',
            marker_color=colors,
            opacity=0.5,
            hovertemplate='<b>거래량</b><br>' +
                        '수량: %{y:,.0f}<br>' +
                        '높은 거래량 = 강한 추세<br>' +
                        '<extra></extra>'
        ),
        row=2, col=1
    )
    
    # RSI
    if 'rsi' in df.columns:
        # RSI 색상 (과매수/과매도 구간)
        rsi_colors = []
        for val in df['rsi']:
            if pd.isna(val):
                rsi_colors.append('gray')
            elif val > 70:
                rsi_colors.append('red')  # 과매수
            elif val < 30:
                rsi_colors.append('green')  # 과매도
            else:
                rsi_colors.append('purple')  # 중립
        
        fig.add_trace(
            go.Scatter(
                x=df.index,
                y=df['rsi'],
                name='RSI',
                line=dict(color='purple', width=2),
                hovertemplate='<b>RSI (상대강도지수)</b><br>' +
                            'RSI: %{y:.1f}<br>' +
                            '70 이상: 과매수 (매도 고려)<br>' +
                            '30 이하: 과매도 (매수 고려)<br>' +
                            '<extra></extra>'
            ),
            row=3, col=1
        )
        
        # RSI 기준선
        fig.add_hline(y=70, line=dict(color='red', width=1, dash='dash'),
                     row=3, col=1, annotation_text="과매수 (70)")
        fig.add_hline(y=30, line=dict(color='green', width=1, dash='dash'),
                     row=3, col=1, annotation_text="과매도 (30)")
    
    # 레이아웃 업데이트
    fig.update_layout(
        height=800,
        showlegend=True,
        xaxis_rangeslider_visible=False,
        hovermode='x unified'
    )
    
    fig.update_xaxes(title_text="Date", row=3, col=1)
    fig.update_yaxes(title_text="Price", row=1, col=1)
    fig.update_yaxes(title_text="Volume", row=2, col=1)
    fig.update_yaxes(title_text="RSI", row=3, col=1, range=[0, 100])
    
    # 최적 전략 기반 시각적 강조
    if best_strategy:
        strategy_name = best_strategy.get('strategy', '')
        
        # RSI 전략 - RSI 매수/매도 신호 표시
        if strategy_name == 'rsi_oversold_overbought' and 'rsi' in df.columns:
            # 과매도 구간 (매수 신호)
            oversold = df[df['rsi'] < 30]
            if not oversold.empty:
                fig.add_trace(
                    go.Scatter(
                        x=oversold.index,
                        y=oversold['rsi'],
                        mode='markers',
                        marker=dict(color='green', size=10, symbol='triangle-up'),
                        name='RSI 매수 신호',
                        hovertemplate='<b>매수 신호</b><br>RSI: %{y:.1f}<br><extra></extra>'
                    ),
                    row=3, col=1
                )
            
            # 과매수 구간 (매도 신호)
            overbought = df[df['rsi'] > 70]
            if not overbought.empty:
                fig.add_trace(
                    go.Scatter(
                        x=overbought.index,
                        y=overbought['rsi'],
                        mode='markers',
                        marker=dict(color='red', size=10, symbol='triangle-down'),
                        name='RSI 매도 신호',
                        hovertemplate='<b>매도 신호</b><br>RSI: %{y:.1f}<br><extra></extra>'
                    ),
                    row=3, col=1
                )
        
        # MA Crossover 전략 - 골든크로스/데드크로스 표시
        elif strategy_name == 'ma_crossover':
            if 'sma_20' in df.columns and 'sma_50' in df.columns:
                df_cross = df.copy()
                df_cross['sma_diff'] = df_cross['sma_20'] - df_cross['sma_50']
                df_cross['prev_diff'] = df_cross['sma_diff'].shift(1)
                
                # 골든크로스 (단기 > 장기로 전환)
                golden = df_cross[(df_cross['prev_diff'] < 0) & (df_cross['sma_diff'] > 0)]
                if not golden.empty:
                    fig.add_trace(
                        go.Scatter(
                            x=golden.index,
                            y=golden['close'],
                            mode='markers',
                            marker=dict(color='gold', size=15, symbol='star', line=dict(color='black', width=1)),
                            name='골든크로스 (매수)',
                            hovertemplate='<b>골든크로스</b><br>단기MA > 장기MA<br>가격: %{y:.2f}<br><extra></extra>'
                        ),
                        row=1, col=1
                    )
                
                # 데드크로스 (단기 < 장기로 전환)
                death = df_cross[(df_cross['prev_diff'] > 0) & (df_cross['sma_diff'] < 0)]
                if not death.empty:
                    fig.add_trace(
                        go.Scatter(
                            x=death.index,
                            y=death['close'],
                            mode='markers',
                            marker=dict(color='black', size=15, symbol='x', line=dict(color='red', width=2)),
                            name='데드크로스 (매도)',
                            hovertemplate='<b>데드크로스</b><br>단기MA < 장기MA<br>가격: %{y:.2f}<br><extra></extra>'
                        ),
                        row=1, col=1
                    )
        
        # Bollinger Bands 전략 - 밴드 터치 지점 표시
        elif strategy_name == 'bollinger_bounce':
            if 'bb_upper' in df.columns and 'bb_lower' in df.columns:
                df_bb = df.copy()
                
                # 하단 밴드 터치 (매수 신호)
                lower_touch = df_bb[df_bb['low'] <= df_bb['bb_lower'] * 1.01]  # 1% 여유
                if not lower_touch.empty:
                    fig.add_trace(
                        go.Scatter(
                            x=lower_touch.index,
                            y=lower_touch['low'],
                            mode='markers',
                            marker=dict(color='green', size=12, symbol='circle-open', line=dict(width=2)),
                            name='하단밴드 터치 (매수)',
                            hovertemplate='<b>하단 밴드 터치</b><br>반등 매수 기회<br>가격: %{y:.2f}<br><extra></extra>'
                        ),
                        row=1, col=1
                    )
                
                # 상단 밴드 터치 (매도 신호)
                upper_touch = df_bb[df_bb['high'] >= df_bb['bb_upper'] * 0.99]
                if not upper_touch.empty:
                    fig.add_trace(
                        go.Scatter(
                            x=upper_touch.index,
                            y=upper_touch['high'],
                            mode='markers',
                            marker=dict(color='red', size=12, symbol='circle-open', line=dict(width=2)),
                            name='상단밴드 터치 (매도)',
                            hovertemplate='<b>상단 밴드 터치</b><br>되돌림 매도 고려<br>가격: %{y:.2f}<br><extra></extra>'
                        ),
                        row=1, col=1
                    )
    
    return fig

