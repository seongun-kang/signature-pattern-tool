# TimescaleDB Docker 컨테이너 설정 스크립트
# 관리자 권한으로 실행하세요

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "TimescaleDB Docker 설정 시작" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

# Docker 실행 확인
Write-Host "`n1. Docker 실행 확인 중..." -ForegroundColor Yellow
$dockerRunning = docker info 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "✗ Docker가 실행되지 않았습니다!" -ForegroundColor Red
    Write-Host "Docker Desktop을 실행한 후 다시 시도하세요." -ForegroundColor Red
    exit 1
}
Write-Host "✓ Docker 실행 중" -ForegroundColor Green

# 기존 컨테이너 확인
Write-Host "`n2. 기존 TimescaleDB 컨테이너 확인 중..." -ForegroundColor Yellow
$existingContainer = docker ps -a --filter "name=timescaledb" --format "{{.Names}}"
if ($existingContainer -eq "timescaledb") {
    Write-Host "기존 컨테이너 발견: $existingContainer" -ForegroundColor Yellow
    $response = Read-Host "기존 컨테이너를 삭제하고 새로 만드시겠습니까? (yes/no)"
    if ($response -eq "yes") {
        Write-Host "기존 컨테이너 중지 및 삭제 중..." -ForegroundColor Yellow
        docker stop timescaledb 2>$null
        docker rm timescaledb 2>$null
        Write-Host "✓ 기존 컨테이너 삭제 완료" -ForegroundColor Green
    } else {
        Write-Host "기존 컨테이너를 사용합니다." -ForegroundColor Green
        docker start timescaledb
        Write-Host "`n✅ TimescaleDB 컨테이너가 실행 중입니다!" -ForegroundColor Green
        exit 0
    }
}

# TimescaleDB 컨테이너 생성 및 실행
Write-Host "`n3. TimescaleDB 컨테이너 생성 중..." -ForegroundColor Yellow
Write-Host "설정:" -ForegroundColor Cyan
Write-Host "  - 컨테이너 이름: timescaledb" -ForegroundColor Cyan
Write-Host "  - 포트: 5432" -ForegroundColor Cyan
Write-Host "  - 데이터베이스: signature_patterns" -ForegroundColor Cyan
Write-Host "  - 사용자: postgres" -ForegroundColor Cyan
Write-Host "  - 비밀번호: postgres" -ForegroundColor Cyan

docker run -d `
    --name timescaledb `
    -p 5432:5432 `
    -e POSTGRES_PASSWORD=postgres `
    -e POSTGRES_DB=signature_patterns `
    -v timescaledb-data:/var/lib/postgresql/data `
    timescale/timescaledb:latest-pg16

if ($LASTEXITCODE -ne 0) {
    Write-Host "`n✗ 컨테이너 생성 실패!" -ForegroundColor Red
    exit 1
}

Write-Host "✓ 컨테이너 생성 완료" -ForegroundColor Green

# 컨테이너 시작 대기
Write-Host "`n4. 데이터베이스 시작 대기 중 (10초)..." -ForegroundColor Yellow
Start-Sleep -Seconds 10

# 연결 테스트
Write-Host "`n5. 데이터베이스 연결 테스트..." -ForegroundColor Yellow
$testResult = docker exec timescaledb psql -U postgres -d signature_patterns -c "SELECT 1" 2>&1
if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ 연결 테스트 성공!" -ForegroundColor Green
} else {
    Write-Host "⚠ 연결 테스트 실패 (컨테이너가 아직 시작 중일 수 있습니다)" -ForegroundColor Yellow
}

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "✅ TimescaleDB 설정 완료!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan

Write-Host "`n다음 단계:" -ForegroundColor Yellow
Write-Host '1. configs/settings.toml 파일 확인' -ForegroundColor White
Write-Host '2. python scripts/init_database.py --test (연결 테스트)' -ForegroundColor White
Write-Host '3. python scripts/init_database.py (테이블 생성)' -ForegroundColor White

Write-Host "`n유용한 명령어:" -ForegroundColor Yellow
Write-Host '  - 컨테이너 상태 확인: docker ps' -ForegroundColor White
Write-Host '  - 컨테이너 중지: docker stop timescaledb' -ForegroundColor White
Write-Host '  - 컨테이너 시작: docker start timescaledb' -ForegroundColor White
Write-Host '  - 로그 확인: docker logs timescaledb' -ForegroundColor White
Write-Host '  - DB 접속: docker exec -it timescaledb psql -U postgres -d signature_patterns' -ForegroundColor White
