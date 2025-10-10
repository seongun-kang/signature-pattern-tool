# TimescaleDB 설치 및 설정 가이드

이 문서는 Windows 환경에서 TimescaleDB를 설치하고 설정하는 방법을 설명합니다.

## 개요

TimescaleDB는 PostgreSQL 기반의 시계열 데이터베이스로, 대용량 시계열 데이터를 효율적으로 저장하고 조회할 수 있습니다.

## 방법 1: Docker 사용 (권장)

Docker를 사용하면 가장 빠르고 간편하게 TimescaleDB를 설치할 수 있습니다.

### 1단계: Docker Desktop 설치

1. https://www.docker.com/products/docker-desktop/ 에서 Docker Desktop for Windows 다운로드
2. 설치 후 재부팅
3. Docker Desktop 실행 및 WSL2 백엔드 활성화 확인

### 2단계: TimescaleDB 컨테이너 실행

```powershell
# TimescaleDB 컨테이너 실행
docker run -d `
  --name timescaledb `
  -p 5432:5432 `
  -e POSTGRES_PASSWORD=postgres `
  -e POSTGRES_DB=signature_patterns `
  -v timescaledb-data:/var/lib/postgresql/data `
  timescale/timescaledb:latest-pg16

# 실행 확인
docker ps

# 로그 확인
docker logs timescaledb
```

### 3단계: 데이터베이스 확인

```powershell
# 컨테이너 접속
docker exec -it timescaledb psql -U postgres -d signature_patterns

# TimescaleDB 확장 활성화 확인
\dx

# 종료
\q
```

### Docker 관리 명령어

```powershell
# 컨테이너 중지
docker stop timescaledb

# 컨테이너 시작
docker start timescaledb

# 컨테이너 재시작
docker restart timescaledb

# 컨테이너 삭제 (데이터는 볼륨에 유지됨)
docker rm timescaledb

# 데이터까지 완전히 삭제
docker volume rm timescaledb-data
```

---

## 방법 2: Native 설치 (고급)

Docker를 사용하지 않고 Windows에 직접 설치하는 방법입니다.

### 1단계: PostgreSQL 설치

1. https://www.postgresql.org/download/windows/ 방문
2. PostgreSQL 16.x 다운로드 (Installer by EDB)
3. 설치 중:
   - 비밀번호 설정 (예: `postgres`)
   - 포트: `5432` (기본값)
   - Locale: `Korean, Korea` 또는 `C`
   - pgAdmin 4 및 Command Line Tools 포함 설치

### 2단계: TimescaleDB 확장 설치

1. https://docs.timescale.com/self-hosted/latest/install/installation-windows/ 방문
2. TimescaleDB Windows 설치 프로그램 다운로드
3. PostgreSQL 설치 경로 선택 후 설치

### 3단계: 데이터베이스 생성

```powershell
# psql 실행 (Start Menu에서 "SQL Shell (psql)" 검색)
# 또는 PowerShell에서:
& "C:\Program Files\PostgreSQL\16\bin\psql.exe" -U postgres
```

```sql
-- 데이터베이스 생성
CREATE DATABASE signature_patterns;

-- 연결
\c signature_patterns

-- TimescaleDB 확장 활성화
CREATE EXTENSION IF NOT EXISTS timescaledb;

-- 확인
\dx

-- 종료
\q
```

### 4단계: 서비스 확인

```powershell
# PostgreSQL 서비스 상태 확인
Get-Service postgresql*

# 서비스 시작
Start-Service postgresql-x64-16

# 서비스 중지
Stop-Service postgresql-x64-16
```

---

## 설정 파일 수정

`configs/settings.toml` 파일을 다음과 같이 수정하세요:

```toml
[database]
backend = "timescaledb"
host = "localhost"
port = 5432
user = "postgres"
password = "여기에_설정한_비밀번호"  # 예: "postgres"
database = "signature_patterns"
filepath = ""  # TimescaleDB 사용 시 비워둠
```

---

## 데이터베이스 초기화

설정이 완료되면 다음 명령어로 테이블을 생성하고 hypertable을 설정합니다:

```powershell
# 가상환경 활성화
.\.venv\Scripts\Activate.ps1

# 연결 테스트
python scripts/init_database.py --test

# 테이블 생성 및 hypertable 설정
python scripts/init_database.py

# 또는 PowerShell 래퍼 사용
.\scripts\init_database.ps1
```

---

## 문제 해결

### 연결 오류: "connection refused"

```powershell
# PostgreSQL/Docker 서비스 실행 확인
docker ps  # Docker 사용 시
Get-Service postgresql*  # Native 설치 시

# 포트 확인
netstat -an | Select-String "5432"
```

### 비밀번호 오류: "authentication failed"

1. `settings.toml`의 비밀번호가 올바른지 확인
2. PostgreSQL 비밀번호 재설정:

```sql
-- psql에서 실행
ALTER USER postgres PASSWORD 'new_password';
```

### TimescaleDB 확장 오류

```sql
-- psql에서 확인
\dx

-- TimescaleDB 확장이 없으면 재설치 필요
-- 또는 일반 PostgreSQL로 사용 가능 (hypertable 기능 제외)
```

### Docker 컨테이너가 시작되지 않음

```powershell
# 로그 확인
docker logs timescaledb

# 기존 컨테이너 제거 후 재생성
docker rm -f timescaledb
docker volume rm timescaledb-data
# 위의 docker run 명령어 다시 실행
```

---

## 성능 튜닝 (선택사항)

### Docker 메모리 설정

`docker run` 명령어에 메모리 옵션 추가:

```powershell
docker run -d `
  --name timescaledb `
  -p 5432:5432 `
  -e POSTGRES_PASSWORD=postgres `
  -e POSTGRES_DB=signature_patterns `
  -m 2g `  # 메모리 제한
  --cpus=2 `  # CPU 제한
  -v timescaledb-data:/var/lib/postgresql/data `
  timescale/timescaledb:latest-pg16
```

### PostgreSQL 설정 최적화

```sql
-- 공유 메모리 증가 (대용량 데이터 처리 시)
ALTER SYSTEM SET shared_buffers = '512MB';
ALTER SYSTEM SET effective_cache_size = '2GB';

-- 설정 재로드
SELECT pg_reload_conf();
```

---

## 백업 및 복원

### 백업

```powershell
# Docker 사용 시
docker exec timescaledb pg_dump -U postgres signature_patterns > backup.sql

# Native 설치 시
& "C:\Program Files\PostgreSQL\16\bin\pg_dump.exe" -U postgres signature_patterns > backup.sql
```

### 복원

```powershell
# Docker 사용 시
cat backup.sql | docker exec -i timescaledb psql -U postgres signature_patterns

# Native 설치 시
& "C:\Program Files\PostgreSQL\16\bin\psql.exe" -U postgres signature_patterns < backup.sql
```

---

## 참고 자료

- TimescaleDB 공식 문서: https://docs.timescale.com/
- PostgreSQL 공식 문서: https://www.postgresql.org/docs/
- Docker 공식 문서: https://docs.docker.com/

