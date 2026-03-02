# VOC 대시보드 배포 가이드 (GitHub + Streamlit Cloud)

## 1. GitHub 저장소 만들기

### 1-1. GitHub 웹에서 새 저장소 생성
1. [github.com](https://github.com) 로그인
2. 우측 상단 **+** → **New repository**
3. **Repository name**: 예) `voc-brand-dashboard`
4. **Public** 선택
5. **Add a README file** 체크 해도 됨 (로컬에서 푸시할 거면 비워두고 생성해도 됨)
6. **Create repository** 클릭

### 1-2. 로컬 프로젝트를 Git으로 올리기

**터미널(PowerShell)에서 프로젝트 폴더로 이동 후:**

```powershell
cd "c:\Users\User\Desktop\커서2"
```

**Git 초기화 (이미 되어 있으면 생략):**
```powershell
git init
```

**`.gitignore` 생성** (가상환경, 시크릿, 캐시 제외):
```
venv/
.env
__pycache__/
*.pyc
.pytest_cache/
.streamlit/secrets.toml
*.xlsx
```

**커밋 & 푸시:**
```powershell
git add .
git commit -m "VOC 브랜드 평판 대시보드 초기 버전"
git branch -M main
git remote add origin https://github.com/내아이디/voc-brand-dashboard.git
git push -u origin main
```
→ `내아이디`를 본인 GitHub 사용자명으로, `voc-brand-dashboard`를 방금 만든 저장소 이름으로 바꾸세요.

- GitHub에 로그인된 상태에서 푸시 시 브라우저 인증 또는 **Personal Access Token** 사용 가능합니다.
- 토큰 생성: GitHub → **Settings** → **Developer settings** → **Personal access tokens** → **Generate new token** (repo 권한 체크)

---

## 2. Streamlit Cloud에 배포

### 2-1. Streamlit Cloud 접속
1. [share.streamlit.io](https://share.streamlit.io) 접속
2. **Sign in with GitHub** 로그인

### 2-2. 새 앱 배포
1. **New app** 클릭
2. **Repository**: `내아이디/voc-brand-dashboard` 선택
3. **Branch**: `main`
4. **Main file path**: `app.py` (진입점 파일)
5. **Advanced settings** 펼치기:
   - **Python version**: 3.11 권장
   - **Secrets** (필수 아님, Gemini API 키 쓸 때만):

```
GEMINI_API_KEY = "여기에_API_키_붙여넣기"
```

6. **Deploy!** 클릭

### 2-3. 배포 후
- 빌드·실행 로그가 뜨고, 끝나면 **Your app is live!** 와 함께 URL이 생성됩니다.
- 예: `https://voc-brand-dashboard-xxxxx.streamlit.app`
- 이 URL을 부서장에게 공유하면 됩니다.

---

## 3. 주의사항

| 항목 | 설명 |
|------|------|
| **`.env` 올리지 않기** | API 키가 들어 있으면 GitHub에 올리지 말고, Streamlit Cloud **Secrets**에만 입력 |
| **엑셀 파일** | 대시보드는 업로드 방식이므로 서버에 엑셀을 넣을 필요 없음. 사용자가 브라우저에서 업로드 |
| **한글 PDF** | Streamlit Cloud 서버(리눅스)에는 맑은고딕이 없을 수 있음. PDF 한글이 깨지면 나중에 프로젝트에 `NanumGothic.ttf`를 포함하고 코드에서 해당 폰트 경로 사용하도록 수정 가능 |

---

## 4. 이후 수정 반영하기

코드 수정 후 같은 저장소에 푸시하면 Streamlit Cloud가 자동으로 재배포합니다.

```powershell
cd "c:\Users\User\Desktop\커서2"
git add .
git commit -m "기능 수정 설명"
git push origin main
```

배포 상태는 [share.streamlit.io](https://share.streamlit.io) 대시보드에서 확인할 수 있습니다.
