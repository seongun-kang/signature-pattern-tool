# GitHub 저장소 설정 가이드

이 프로젝트를 GitHub에 업로드하는 방법입니다.

## ⚠️ 중요: 업로드 전 확인사항

**절대로 커밋하지 말아야 할 파일:**
- ✅ `configs/settings.toml` - API 키와 비밀번호 포함 (.gitignore에 이미 추가됨)
- ✅ `.env` 파일들
- ✅ 데이터베이스 파일 (.db, .sqlite)
- ✅ 로그 파일

이 파일들은 `.gitignore`에 자동으로 제외되어 있습니다.

## 📝 단계별 GitHub 저장소 생성

### 1단계: GitHub에서 새 저장소 생성

1. https://github.com 로그인
2. 오른쪽 상단 "+" 버튼 → "New repository" 클릭
3. 저장소 정보 입력:
   - **Repository name**: `signature-pattern-tool` (또는 원하는 이름)
   - **Description**: "시계열 주식 데이터의 시그니처 패턴 탐색 툴킷"
   - **Public** 또는 **Private** 선택 (Private 추천 - 개인 프로젝트)
   - ⚠️ **"Initialize with README" 체크 해제** (이미 로컬에 있음)
   - ⚠️ **".gitignore" 추가 안 함** (이미 로컬에 있음)
4. "Create repository" 클릭

### 2단계: 로컬 Git 저장소 초기화 및 푸시

저장소를 생성하면 GitHub가 명령어를 보여줍니다. 
아래 명령어를 PowerShell에서 실행하세요:

```powershell
# 프로젝트 디렉토리로 이동
cd C:\Users\Public\signature-pattern-tool

# Git 저장소 초기화
git init

# 모든 파일 스테이징 (.gitignore가 자동으로 제외)
git add .

# 첫 커밋
git commit -m "Initial commit: Signature Pattern Explorer 프로젝트 초기 설정"

# 기본 브랜치를 main으로 설정
git branch -M main

# GitHub 저장소 연결 (YOUR_USERNAME을 본인 GitHub 아이디로 변경)
git remote add origin https://github.com/YOUR_USERNAME/signature-pattern-tool.git

# GitHub에 푸시
git push -u origin main
```

### 3단계: 업로드 확인

GitHub 저장소 페이지를 새로고침하면 모든 파일이 업로드된 것을 확인할 수 있습니다.

**확인할 것:**
- ✅ `README.md` 파일이 보이는가?
- ✅ `configs/settings.example.toml`은 있지만 `configs/settings.toml`은 **없는가**?
- ✅ 소스 코드 파일들이 정상적으로 보이는가?

## 🔒 보안 체크리스트

업로드 후 반드시 확인:

- [ ] `configs/settings.toml` 파일이 GitHub에 **없는지** 확인
- [ ] API 키가 노출되지 않았는지 확인
- [ ] `.gitignore` 파일이 제대로 작동하는지 확인

만약 실수로 API 키를 커밋했다면:
1. 즉시 Polygon.io에서 해당 API 키 삭제/재생성
2. Git 히스토리에서 제거 (복잡하므로 새 저장소 만드는 것 추천)

## 📌 향후 변경사항 푸시

이후 코드를 수정하고 GitHub에 업로드하려면:

```powershell
# 변경사항 확인
git status

# 변경된 파일 스테이징
git add .

# 커밋 (의미있는 메시지 작성)
git commit -m "기능 추가: ..."

# GitHub에 푸시
git push
```

## 🤝 다른 컴퓨터에서 사용하기

다른 컴퓨터에서 이 프로젝트를 사용하려면:

```powershell
# 저장소 복제
git clone https://github.com/YOUR_USERNAME/signature-pattern-tool.git
cd signature-pattern-tool

# 설정 파일 생성
cp configs/settings.example.toml configs/settings.toml

# 설정 파일 편집 (API 키 등 입력)
notepad configs/settings.toml

# 가상환경 및 의존성 설치
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 데이터베이스 초기화
python scripts/init_database.py
```

## ℹ️ 참고사항

- **Private 저장소 추천**: API 키나 민감한 정보가 실수로 커밋될 위험 방지
- **정기적으로 푸시**: 코드 백업 및 버전 관리
- **의미있는 커밋 메시지**: 나중에 변경 이력 추적하기 쉬움

