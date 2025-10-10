# 시그니처 패턴 탐색기

클라우드 인프라에 의존하지 않고 선택한 주식에서 반복되는 시그니처 패턴을 발견하기 위한 독립형 데스크톱 중심 툴킷입니다.

## 프로젝트 목표
- 개인 워크스테이션 또는 홈 서버에서 완전히 작동합니다.
- 여러 룩백 기간(전체 히스토리, 5년, 1년, 6개월, 커스텀)에 걸쳐 반복 가능한 기술적 패턴을 감지하고 요약합니다.
- 무거운 데이터 수집 및 분석 작업을 가벼운 대화형 대시보드와 분리합니다.

## 시스템 개요
1. **데이터 수집기 (`scripts/collect_data.py`)**
   - 작업 스케줄러 / cron을 통해 매일 실행됩니다.
   - 구성된 API(예: Polygon.io, 브로커 API)에서 OHLCV 데이터를 가져옵니다.
   - 로컬 TimescaleDB(또는 경량 설정의 경우 SQLite)에 데이터를 저장합니다.
2. **패턴 분석기 (`scripts/run_analysis.py`)**
   - 매주 실행됩니다(기본값: 일요일 03:00).
   - 각 티커 및 기간에 대한 이동평균, 수평 레벨, 지표 및 캔들스틱 패턴 요약을 계산합니다.
   - 빠른 검색을 위해 `data/processed/` 아래에 구조화된 JSON 출력을 저장합니다.
3. **로컬 대시보드 (`src/dashboard/app.py`)**
   - 사전 계산된 JSON 파일을 읽는 Streamlit UI입니다.
   - Plotly 차트 및 표 형식 요약으로 패턴을 시각화합니다.

## 디렉토리 구조
```
├─ configs/              # 구성 템플릿 및 로컬 시크릿 (실제 키는 절대 커밋하지 마세요)
├─ data/
│  ├─ raw/               # 원시 API 응답 또는 CSV 내보내기
│  └─ processed/         # 집계된 분석 결과물 (JSON)
├─ docs/                 # 프로젝트 문서 (스케줄링, 아키텍처 노트 등)
├─ scripts/              # 스케줄러용 실행 가능한 진입점
├─ src/
│  ├─ analysis/          # 분석 모듈 (이동평균, 지표, 패턴 마이닝)
│  ├─ collect/           # 데이터 수집 헬퍼 및 API 클라이언트
│  └─ dashboard/         # Streamlit 컴포넌트 및 유틸리티
└─ tests/                # 향후 단위 / 통합 테스트
```

## 시작하기

### 1. 데이터베이스 설치
- **TimescaleDB**: 시계열 데이터에 최적화 (권장)
  - Docker 사용: `docs/timescaledb-setup.md` 참조
  - Native 설치: `docs/timescaledb-setup.md` 참조
- **SQLite**: 간단한 설정, 별도 설치 불필요

### 2. 설정 파일 구성
`configs/settings.toml` 파일을 생성하고 다음을 설정합니다:
```toml
[datasource]
api_key = "YOUR_POLYGON_API_KEY"

[database]
backend = "timescaledb"  # 또는 "sqlite"
host = "localhost"
port = 5432
user = "postgres"
password = "your_password"
database = "signature_patterns"
```

### 3. Python 환경 설정
```powershell
# 가상 환경 생성 및 활성화
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 의존성 설치
pip install -r requirements.txt
```

### 4. 데이터베이스 초기화
```powershell
# 연결 테스트
python scripts/init_database.py --test

# 테이블 생성 및 TimescaleDB hypertable 설정
python scripts/init_database.py
```

### 5. 데이터 수집
```powershell
# 과거 데이터 수집 (최초 1회)
python scripts/collect_data.py --backfill all
```

### 6. 패턴 분석
```powershell
# 초기 분석 실행
python scripts/run_analysis.py --force
```

### 7. 대시보드 실행
```powershell
# Streamlit 대시보드 시작
streamlit run src/dashboard/app.py
```

## 스케줄링
- 작업 스케줄러 및 cron 예제는 `docs/scheduler.md`를 참조하세요.
- 문제 해결을 위해 로그는 `logs/`에 작성되어야 합니다(필요한 경우 디렉토리를 생성하세요).

## 다음 단계
- 설계 문서에 따라 분석 모듈을 구체화합니다.
- 중요한 계산에 대한 단위 테스트를 구현합니다.
- 사용자 피드백을 바탕으로 대시보드 레이아웃 및 패턴 설명을 반복 개선합니다.
