# 🚀 시그니처 패턴 탐색기 - 빠른 시작 가이드

## ✅ 완성된 기능

### 핵심 기능
- ✅ **데이터 수집**: Polygon.io API를 통한 다중 타임프레임 OHLCV 데이터 수집
- ✅ **기술적 지표**: RSI, MACD, 볼린저 밴드, ATR, 스토캐스틱, ADX 등 10+ 지표
- ✅ **차트 패턴**: 지지/저항선, 추세선, 브레이크아웃 자동 감지
- ✅ **전략 라이브러리**: 5개의 사전 정의된 트레이딩 전략
- ✅ **백테스팅 엔진**: 과거 데이터로 전략 성과 측정 (승률, Profit Factor, Sharpe Ratio 등)
- ✅ **전략 자동 선택**: 티커와 타임프레임별 최적 전략 자동 선택
- ✅ **실시간 시그널**: 진입가, 손절가, 익절가를 포함한 트레이딩 시그널 생성
- ✅ **인터랙티브 대시보드**: Plotly 기반 캔들스틱 차트 및 분석 결과 시각화

## 📋 사전 요구사항

- Python 3.10 이상
- Polygon.io API 키 (https://polygon.io에서 발급)

## 🔧 설치 및 설정

### 1. 프로젝트 디렉토리로 이동

```bash
# Windows PowerShell 또는 WSL/Linux
cd C:\projects\signature-pattern-tool

# 또는 상대 경로로
cd signature-pattern-tool
```

### 2. 가상환경 생성 및 활성화

```bash
# 가상환경 생성
python -m venv .venv

# 가상환경 활성화 (Windows PowerShell)
.\.venv\Scripts\Activate.ps1

# 또는 WSL/Linux
source .venv/bin/activate
```

### 3. 의존성 설치

```bash
pip install -r requirements.txt
```

### 4. 설정 파일 수정

`configs/settings.toml` 파일에서 API 키를 설정하세요:

```toml
[datasource]
api_key = "YOUR_POLYGON_API_KEY_HERE"  # 발급받은 API 키로 변경
tickers = ["TSLA", "AAPL", "MSFT"]     # 분석할 티커 목록
timeframes = ["1D", "1h", "30m"]        # 분석할 타임프레임
```

### 5. 데이터베이스 초기화

```bash
python scripts/init_database.py --drop
```

프롬프트에 `yes`를 입력하여 확인합니다.

## 🎯 사용 방법

### Step 1: 데이터 수집

```bash
# 최근 3개월 데이터 수집 (약 5-10분 소요)
python scripts/collect_data.py --backfill recent

# 또는 전체 데이터 수집 (설정 파일의 start_date부터)
python scripts/collect_data.py --backfill all
```

**참고**: Polygon.io 무료 티어는 분당 5 API 요청 제한이 있습니다. 데이터 수집 시간이 다소 걸릴 수 있습니다.

### Step 2: 패턴 분석

```bash
# 모든 티커와 타임프레임에 대해 기술적 지표 및 패턴 분석
python scripts/run_analysis.py
```

출력 파일: `data/processed/latest_analysis.json`

### Step 3: 전략 선택 및 시그널 생성

```bash
# 백테스팅 수행 → 최적 전략 선택 → 현재 시그널 생성
python scripts/run_strategy_selection.py
```

이 명령은 다음을 수행합니다:
1. 모든 전략을 과거 데이터로 백테스트
2. 티커/타임프레임별 최적 전략 선택
3. 현재 시점의 트레이딩 시그널 생성

출력 파일:
- `data/processed/best_strategies.json` - 최적 전략 매핑
- `data/processed/trading_signals.json` - 현재 트레이딩 시그널

**예시 출력**:
```
📈 TSLA   1D   BUY  @ $250.50 (SL: $245.00, TP: $260.00) Confidence: 75%
📉 AAPL   30m  SELL @ $175.20 (SL: $177.50, TP: $170.00) Confidence: 68%
```

### Step 4: 대시보드 실행

```bash
# Streamlit 대시보드 실행
streamlit run src/dashboard/app.py
```

브라우저가 자동으로 열립니다 (보통 http://localhost:8501).

## 📊 대시보드 사용법

대시보드는 다음 정보를 제공합니다:

1. **분석 요약**
   - 데이터 포인트 수
   - 기간 수익률
   - 현재 RSI
   - 추세 방향

2. **가격 차트**
   - 캔들스틱 차트
   - 이동평균선 오버레이
   - 볼린저 밴드
   - 지지/저항선
   - 거래량 차트
   - RSI 차트

3. **기술적 지표 상세**
   - 모멘텀 지표 (RSI, MACD, Stochastic)
   - 변동성 지표 (Bollinger Bands, ATR, ADX)

4. **차트 패턴**
   - 지지선/저항선 목록
   - 최근 브레이크아웃

## 🔄 일일 워크플로우

### 매일 업데이트

```bash
# 1. 최신 데이터 수집
python scripts/collect_data.py

# 2. 패턴 재분석
python scripts/run_analysis.py

# 3. 시그널 업데이트 (백테스트 스킵)
python scripts/run_strategy_selection.py --skip-backtest

# 4. 대시보드에서 확인
streamlit run src/dashboard/app.py
```

### 주간 재최적화 (추천)

```bash
# 전체 백테스팅 및 전략 재선택
python scripts/run_strategy_selection.py
```

## 📁 주요 출력 파일

| 파일 | 설명 |
|------|------|
| `data/raw/signature_patterns.db` | SQLite 데이터베이스 (OHLCV 데이터 및 백테스트 결과) |
| `data/processed/latest_analysis.json` | 기술적 지표 및 패턴 분석 결과 |
| `data/processed/best_strategies.json` | 티커/타임프레임별 최적 전략 매핑 |
| `data/processed/trading_signals.json` | 현재 트레이딩 시그널 (진입/손절/익절) |
| `logs/` | 실행 로그 파일들 |

## 🛠️ 고급 설정

### 타임프레임 커스터마이징

`configs/settings.toml`에서:

```toml
timeframes = ["10m", "30m", "1h", "2h", "4h", "1D", "1W"]
```

### 분석 기간 조정

```toml
[analysis]
periods = ["all", "5Y", "1Y", "6M", "3M", "1M"]
```

### 백테스팅 파라미터

```python
# src/analysis/strategy_selector.py에서 수정
BacktestEngine(
    initial_capital=10000.0,  # 초기 자본
    commission=0.001,          # 수수료 0.1%
    slippage=0.0005            # 슬리피지 0.05%
)
```

## 📈 전략 목록

현재 사용 가능한 5개 전략:

1. **RSI Oversold/Overbought**: RSI < 30 매수, RSI > 70 매도
2. **MA Crossover**: 이동평균 골든크로스/데드크로스
3. **Bollinger Bands Bounce**: 볼린저 밴드 상/하단 바운스
4. **MACD Crossover**: MACD와 시그널 라인 크로스오버
5. **Combined Momentum**: RSI + MACD + Stochastic 복합 전략

## 🐛 문제 해결

### API 키 에러
```
ValueError: Polygon.io API key not configured
```
→ `configs/settings.toml`에서 API 키를 확인하세요.

### 데이터 없음
```
No data available for this period
```
→ `python scripts/collect_data.py --backfill recent`를 실행하세요.

### 모듈 없음 에러
```
ModuleNotFoundError: No module named 'src'
```
→ 프로젝트 루트 디렉토리에서 명령을 실행하세요.

## 📚 더 알아보기

- [아키텍처 문서](docs/architecture-overview.md)
- [데이터베이스 사용법](docs/database-usage.md)
- [스케줄러 설정](docs/scheduler.md)

## 🎓 다음 단계

1. **더 많은 전략 추가**: `src/analysis/strategy_library.py`에 새 전략 클래스 추가
2. **커스텀 지표**: `src/analysis/indicators.py`에 지표 추가
3. **알림 설정**: 시그널 생성 시 이메일/텔레그램 알림 추가
4. **성과 추적**: 실제 거래 결과와 시그널 비교

---

**면책 조항**: 이 도구는 교육 및 연구 목적으로만 사용하세요. 실제 투자 결정은 본인의 판단과 책임 하에 하시기 바랍니다.

