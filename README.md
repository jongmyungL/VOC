# VOC 브랜드 평판 대시보드

보험사 홍보파트 담당자가 전날 수집된 VOC를 분석해 부서장에게 보고할 수 있는 **시각적·직관적 대시보드**입니다.

## 기능 요약

| 섹션 | 설명 |
|------|------|
| **Brand Sentiment Gauge** | 오늘의 브랜드 긍정 지수 (게이지), 전일 대비 증감 |
| **Issue Landscape** | 키워드별 언급 횟수 × 감성 × 영향도 버블 차트 |
| **PR Insight Cards** | Gemini 기반 1줄 헤드라인, 칭찬 키워드, 주의 리스크 |
| **Viral Risk Table** | 확산/논란 가능성 높은 항목 리스트 + Excel 내보내기 |

## 기술 스택

- **Framework**: Streamlit (다크/미니멀 테마)
- **Visualization**: Plotly (인터랙티브 차트)
- **AI**: Google Gemini 1.5 Flash (PR 관점 해석, 바이럴 리스크 0–10 점수)

## 실행 방법

### 1. 가상환경 및 패키지 설치

```bash
cd "c:\Users\User\Desktop\커서2"
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### 2. (선택) Gemini API 키

- [Google AI Studio](https://aistudio.google.com/app/apikey)에서 API 키 발급
- 앱 실행 후 **사이드바**에서 입력하거나, 프로젝트 루트에 `.env` 생성 후:
  ```
  GEMINI_API_KEY=your_api_key_here
  ```

### 3. 대시보드 실행

```bash
streamlit run app.py
```

브라우저에서 `http://localhost:8501` 로 접속한 뒤, **VOC 엑셀 파일**을 업로드하면 대시보드가 그려집니다.

### 4. 샘플 데이터로 테스트

```bash
python create_sample_voc.py
```

생성된 `sample_voc.xlsx` 를 대시보드에서 업로드해 보세요.

## 엑셀 양식 (삼성화재 온라인 VOC)

- **시트**: 업로드한 엑셀의 **두 번째 시트**를 사용합니다. (삼성화재_온라인VOC_공급데이터 형식 기준)
- **컬럼**: 두 번째 시트에 아래 컬럼이 있으면 자동 매핑됩니다.

| 용도 | 삼성화재 양식 컬럼 | 기타 지원 예시 |
|------|-------------------|----------------|
| 고객 의견 내용 | `content` | 내용, 고객의견, 리뷰 |
| 감성 점수 | `sentiments` | 감성점수, sentiment, 평점 |
| 키워드/주제 | `keywords` | 키워드, keyword, 주제, 카테고리 |
| 수집일 | `write_time`, `crawl_time` | 날짜, date, 수집일 |
| 채널 | `channel` | 채널, 출처 |

- **필수**: `content`(또는 내용 텍스트 컬럼)  
- 감성은 **-1~1** 또는 **0~10** 등 숫자형이면 자동 스케일  
- `keywords`가 있으면 **Issue Landscape 버블 차트**가 생성됩니다.

## 라이선스

프로젝트 내부용으로 자유롭게 수정·사용 가능합니다.
