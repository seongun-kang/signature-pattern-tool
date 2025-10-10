# 스케줄러 설정

이 가이드는 Windows 작업 스케줄러와 cron(macOS / Linux)에서 일일 수집 및 주간 분석 작업을 자동화하는 방법을 요약합니다.

## Windows 작업 스케줄러
1. **작업 스케줄러**를 열고 **기본 작업 만들기**를 선택합니다.
2. 트리거를 예약합니다:
   - 데이터 수집기: 매일 06:00.
   - 패턴 분석기: 매주 일요일 03:00.
3. **작업** → **프로그램 시작**을 설정합니다:
   - 프로그램/스크립트: `powershell.exe`
   - 인수 추가: `-ExecutionPolicy Bypass -File "C:\\Users\\Public\\signature-pattern-tool\\scripts\\collect_data.ps1"`
   - 시작 위치: `C:\\Users\\Public\\signature-pattern-tool`
4. `run_analysis.ps1`에 대해 반복합니다.
5. TimescaleDB 서비스가 관리자 권한을 필요로 하는 경우 **가장 높은 수준의 권한으로 실행**을 활성화합니다.
6. 실패에 대해서는 **기록** 탭을 확인합니다.

### 샘플 PowerShell 래퍼
```powershell
# scripts/collect_data.ps1
$env:PYTHONPATH = "$PSScriptRoot\src"
python "$PSScriptRoot\collect_data.py" --log-dir "$PSScriptRoot\..\logs"

# scripts/run_analysis.ps1
$env:PYTHONPATH = "$PSScriptRoot\src"
python "$PSScriptRoot\run_analysis.py" --log-dir "$PSScriptRoot\..\logs"
```

## Cron (macOS / Linux)
```cron
# 매일 06:00 데이터 수집
0 6 * * * /usr/bin/env bash -lc 'cd /path/to/signature-pattern-tool && source .venv/bin/activate && python scripts/collect_data.py >> logs/collect.log 2>&1'

# 매주 일요일 03:00 패턴 분석
0 3 * * 0 /usr/bin/env bash -lc 'cd /path/to/signature-pattern-tool && source .venv/bin/activate && python scripts/run_analysis.py >> logs/analysis.log 2>&1'
```

## 로깅 팁
- `logs/` 아래에 로테이션 로그를 저장합니다.
- 디버깅을 단순화하기 위해 구조화된 로깅(`logging.config` 또는 `loguru`)을 사용합니다.
- 스케줄을 조정하는 데 도움이 되도록 처리된 티커 수, API 지연 시간 및 캐시 사용량과 같은 메트릭을 출력합니다.
