# GitHub에 직접 올리기

## 0. Git 설치 (오류: 'git'을 찾을 수 없음)

`git` 명령이 안 먹으면 **Git이 설치되지 않은 것**입니다. 먼저 설치하세요.

1. **다운로드**: https://git-scm.com/download/win  
   → "Click here to download" 클릭해 설치 파일 받기
2. 설치 실행 후 **Next**로 진행 (기본 설정 그대로 두면 됨)
3. **"Git from the command line and also from 3rd-party software"** 옵션 선택된 상태로 설치
4. 설치 끝난 뒤 **PowerShell/터미널을 완전히 닫았다가 다시 열기**
5. `git --version` 입력해서 버전이 나오면 성공

**이미 설치했는데도 'git'을 찾을 수 없다면** (터미널을 껐다 켜도 같은 오류):
- **Cursor/VS Code**는 Git 설치 **이전에** 연 상태면 PATH를 안 가져옵니다. **Cursor를 완전히 종료했다가 다시 실행**한 뒤, 새 터미널을 열고 `git --version`을 다시 시도하세요.
- 또는 **현재 터미널에서만** PATH를 새로고침:
```powershell
$env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")
git --version
```

**또는 winget 사용 (Windows 10/11):**
```powershell
winget install --id Git.Git -e --source winget
```
설치 후 터미널 다시 열고 아래 1~2단계 진행.

---

## 1. GitHub에서 저장소 만들기
1. [github.com](https://github.com) 로그인
2. 우측 상단 **+** → **New repository**
3. **Repository name** 입력 (예: `voc-brand-dashboard`)
4. **Public** 선택
5. **Create repository** 클릭 (README 추가 안 해도 됨)

---

## 2. Git 사용자 설정 (처음 한 번만)

커밋하려면 **이름**과 **이메일**을 등록해야 합니다. 한 번만 하면 됨.

```powershell
git config --global user.name "본인이름"
git config --global user.email "본인이메일@example.com"
```

- `본인이름` → GitHub에 쓸 이름 (예: Jongmyung Lee)
- `본인이메일` → GitHub 가입 이메일 (비공개로 쓰려면 GitHub 제공 이메일 사용: 설정 → Emails에서 확인)

---

## 3. 로컬에서 푸시하기

**PowerShell에서:**

```powershell
cd "c:\Users\User\Desktop\커서2"

git init
git add .
git commit -m "VOC 브랜드 평판 대시보드"
git branch -M main
git remote add origin https://github.com/본인아이디/저장소이름.git
git push -u origin main
```

- `본인아이디` → 본인 GitHub 아이디
- `저장소이름` → 1번에서 만든 저장소 이름

---

## 4. 푸시할 때 로그인
- 브라우저가 뜨면 GitHub 로그인
- 또는 **Personal Access Token** 사용:  
  GitHub → **Settings** → **Developer settings** → **Personal access tokens** → 토큰 생성 후, 비밀번호 대신 토큰 입력

---

## 5. 올라가지 말아야 할 것
- `.env` (API 키 들어 있음) → **이미 .gitignore에 있어서 자동 제외됨**
- `venv` 폴더 → .gitignore에 있음

그대로 `git add .` 하고 푸시하면 됨.

---

## 6. 오류: "Please tell me who you are" / "src refspec main does not match any"

**원인**: Git에 **이름·이메일**이 없어서 커밋이 안 됐고, 그래서 `main` 브랜치가 없음.

**해결** — ① 사용자 설정 (본인 정보로 바꿔서 한 번만):
```powershell
git config --global user.name "본인이름"
git config --global user.email "본인이메일@example.com"
```
② 그다음 커밋 & 푸시:

**해결** (한 번에 순서대로):

```powershell
cd "c:\Users\User\Desktop\커서2"
git add .
git commit -m "VOC 브랜드 평판 대시보드"
git branch -M main
git remote add origin https://github.com/jongmyungL/VOC.git
git push -u origin main
```

이미 `remote`를 add 했으면 `git remote add`는 빼고:

```powershell
git add .
git commit -m "VOC 브랜드 평판 대시보드"
git branch -M main
git push -u origin main
```

---

## 7. 오류: "failed to push some refs"

**원인**: GitHub에서 저장소를 만들 때 "Add a README" 등을 선택하면, 원격에 이미 커밋이 있어서 로컬과 히스토리가 달라짐.

**해결** (프로젝트 폴더에서 순서대로):

```powershell
cd "c:\Users\User\Desktop\커서2"
git pull origin main --rebase
git push origin main
```

또한 GitHub 기본 브랜치가 `master`인 경우:

```powershell
git pull origin master --rebase
git push origin main
```

**`--allow-unrelated-histories` 가 필요하다고 나오면:**

```powershell
git pull origin main --allow-unrelated-histories
# 충돌 없으면 그대로 저장 (메시지 나오면 그냥 닫기)
git push origin main
```
