# -*- coding: utf-8 -*-
"""
VOC 브랜드 평판 대시보드 - 보험사 홍보파트 보고용
Streamlit + Plotly + Google Gemini 2.5 Flash
삼성화재 브랜드 컬러 적용
"""

import re
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import os
from io import BytesIO
from typing import Optional, List, Tuple
from datetime import datetime

# 환경변수에서 API 키 로드 (선택)
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Gemini는 선택적 (API 키 있을 때만)
try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except Exception:
    genai = None
    GEMINI_AVAILABLE = False

# ============== 삼성화재 브랜드 컬러 ==============
BRAND_BLUE = "#003CDC"       # SFN Blue (메인)
BRAND_SPRING = "#5BC2E7"     # Spring Blue (포인트)
WARN_CORAL = "#FF6B6B"       # 경고/부정 (코랄)
WARN_RED = "#E74C3C"        # 강조 부정
BG_DARK = "#0a1628"          # 배경 다크 블루
BG_CARD = "#0d2137"
TEXT_MAIN = "#f0f6fc"
TEXT_SUB = "#b0c8e0"
TEXT_CAPTION = "#7ea8c4"


# ============== 페이지 설정 및 테마 ==============
st.set_page_config(
    page_title="VOC 브랜드 평판 대시보드",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(f"""
<style>
    .stApp {{
        background: linear-gradient(180deg, {BG_DARK} 0%, #0d2137 50%, {BG_DARK} 100%);
        color: {TEXT_MAIN};
    }}
    div[data-testid="stVerticalBlock"] > div {{
        background: {BG_CARD};
        border-radius: 12px;
        padding: 1rem 1.25rem;
        border: 1px solid rgba(0, 60, 220, 0.2);
    }}
    .insight-card {{
        background: linear-gradient(145deg, #0d2137 0%, #0a1628 100%);
        border: 1px solid rgba(91, 194, 231, 0.3);
        border-radius: 12px;
        padding: 1.25rem;
        margin: 0.5rem 0;
        box-shadow: 0 4px 12px rgba(0,0,0,0.2);
    }}
    .insight-card h4 {{
        color: {BRAND_SPRING};
        font-size: 0.85rem;
        margin-bottom: 0.5rem;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }}
    .insight-card p {{
        color: {TEXT_MAIN};
        font-size: 1rem;
        margin: 0;
        line-height: 1.5;
    }}
    .site-summary-card {{
        background: linear-gradient(145deg, #0d2137 0%, #0a1628 100%);
        border-left: 4px solid {BRAND_BLUE};
        border-radius: 8px;
        padding: 1rem 1.25rem;
        margin: 0.75rem 0;
    }}
    .site-summary-card.risk {{
        border-left-color: {WARN_CORAL};
    }}
    h1, h2, h3 {{
        color: {TEXT_MAIN} !important;
        font-weight: 600;
    }}
    p, span, div {{
        color: {TEXT_MAIN};
    }}
    [data-testid="stMetricLabel"] {{ color: {TEXT_SUB} !important; }}
    [data-testid="stMetricValue"] {{ color: {BRAND_SPRING} !important; }}
    [data-testid="stCaptionContainer"] {{ color: {TEXT_CAPTION} !important; }}
    .stMarkdown {{ color: {TEXT_MAIN} !important; }}
    label {{ color: {TEXT_SUB} !important; }}
    [data-testid="stFileUploader"] {{
        background: {BG_CARD};
        border-radius: 10px;
        border: 1px dashed rgba(91, 194, 231, 0.4);
    }}
    hr {{ border-color: rgba(91, 194, 231, 0.3) !important; }}
</style>
""", unsafe_allow_html=True)


# ============== Excel 파싱 (삼성화재 VOC) ==============
VOC_SHEET_INDEX = 1
CONTENT_COLS = ["content", "내용", "Content", "고객의견", "의견", "리뷰"]
SENTIMENT_COLS = ["sentiments", "감성점수", "감성", "sentiment", "Sentiment", "점수", "평점"]
KEYWORD_COLS = ["keywords", "키워드", "keyword", "Keyword", "주제", "카테고리", "유형"]
DATE_COLS = ["write_time", "crawl_time", "날짜", "date", "Date", "수집일", "등록일"]
CHANNEL_COLS = ["channel", "채널", "Channel", "출처"]
SITE_NAME_COLS = ["site_name", "site name", "SiteName", "사이트명", "출처사이트"]


def _find_column(df: pd.DataFrame, candidates: list) -> Optional[str]:
    for c in candidates:
        if c in df.columns:
            return c
    for col in df.columns:
        if any(k in str(col).lower() for k in ["content", "내용", "의견", "sentiments", "keywords", "site"]):
            return col
    return None


def load_voc_excel(file) -> pd.DataFrame:
    try:
        return pd.read_excel(file, sheet_name=VOC_SHEET_INDEX)
    except (ValueError, IndexError):
        return pd.read_excel(file, sheet_name=0)


def _classify_sentiment(series: pd.Series) -> pd.Series:
    """감성 수치를 긍정/부정/중립으로 분류"""
    s = pd.to_numeric(series, errors="coerce").fillna(0)
    if s.abs().max() <= 1.0:
        return pd.cut(s, bins=[-float("inf"), -0.1, 0.1, float("inf")], labels=["부정", "중립", "긍정"])
    else:
        return pd.cut(s, bins=[-float("inf"), 4, 6, float("inf")], labels=["부정", "중립", "긍정"])


def normalize_voc_data(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    content_col = _find_column(df, CONTENT_COLS)
    sentiment_col = _find_column(df, SENTIMENT_COLS)
    keyword_col = _find_column(df, KEYWORD_COLS)
    date_col = _find_column(df, DATE_COLS)
    channel_col = _find_column(df, CHANNEL_COLS)
    site_col = _find_column(df, SITE_NAME_COLS)

    if content_col:
        out["content"] = out[content_col].astype(str).str.strip()
    else:
        for col in out.columns:
            if out[col].dtype == object and out[col].astype(str).str.len().max() > 20:
                out["content"] = out[col].astype(str)
                break
        if "content" not in out.columns:
            out["content"] = ""
    if sentiment_col:
        out["sentiment"] = pd.to_numeric(out[sentiment_col], errors="coerce").fillna(0)
    else:
        out["sentiment"] = 0.0
    out["sentiment_label"] = _classify_sentiment(out["sentiment"])

    if keyword_col:
        kw_series = out[keyword_col].astype(str).str.strip()
        out["keyword"] = kw_series.replace("nan", "").replace("", "기타")
    else:
        out["keyword"] = "기타"
    if date_col:
        out["date"] = pd.to_datetime(out[date_col], errors="coerce")
    else:
        out["date"] = pd.NaT
    if channel_col:
        out["channel"] = out[channel_col].astype(str)
    else:
        out["channel"] = ""
    if site_col:
        out["site_name"] = out[site_col].astype(str).str.strip().replace("nan", "").replace("", "미분류")
    else:
        out["site_name"] = "미분류"

    out = out[out["content"].str.len() > 2].copy()
    return out


def compute_aggregates(df: pd.DataFrame) -> Tuple[Optional[float], pd.DataFrame]:
    if df.empty:
        return None, pd.DataFrame()
    sentiment = df["sentiment"].replace(0, df["sentiment"].median())
    if sentiment.abs().max() <= 1:
        brand_index = float((sentiment.mean() + 1) / 2 * 100)
    else:
        brand_index = float(sentiment.clip(0, 10).mean() / 10 * 100)
    return brand_index, pd.DataFrame()


def get_top5_site_sentiment_from_excel(df: pd.DataFrame) -> pd.DataFrame:
    """엑셀 sentiments 컬럼 기준 사이트별 긍정/부정/중립 퍼센트 (API 미사용 시 폴백)"""
    if df.empty or "site_name" not in df.columns:
        return pd.DataFrame()
    top5 = df["site_name"].value_counts().head(5).index.tolist()
    sub = df[df["site_name"].isin(top5)]
    rows = []
    for site in top5:
        s = sub[sub["site_name"] == site]["sentiment_label"].value_counts(normalize=True).mul(100)
        rows.append({
            "site_name": site,
            "긍정(%)": float(s.get("긍정", 0)),
            "부정(%)": float(s.get("부정", 0)),
            "중립(%)": float(s.get("중립", 0)),
            "건수": int((sub["site_name"] == site).sum()),
        })
    return pd.DataFrame(rows)


# ============== 시각화: Gauge (삼성화재 컬러) ==============
def render_sentiment_gauge(current: float, previous: Optional[float] = None):
    has_prev = previous is not None
    fig = go.Figure(go.Indicator(
        mode="gauge+number" + ("+delta" if has_prev else ""),
        value=current,
        delta={"reference": previous, "valueformat": ".1f", "suffix": " pt", "font": {"size": 16}} if has_prev else None,
        number={"suffix": " pt", "font": {"size": 32}},
        title={"text": "오늘의 브랜드 긍정 지수", "font": {"size": 18}},
        gauge={
            "axis": {"range": [0, 100], "tickwidth": 1, "tickcolor": TEXT_SUB},
            "bar": {"color": BRAND_BLUE},
            "bgcolor": BG_CARD,
            "borderwidth": 2,
            "bordercolor": BRAND_SPRING,
            "steps": [
                {"range": [0, 33], "color": "rgba(231, 76, 60, 0.35)"},
                {"range": [33, 66], "color": "rgba(91, 194, 231, 0.2)"},
                {"range": [66, 100], "color": "rgba(0, 60, 220, 0.35)"},
            ],
            "threshold": {"line": {"color": BRAND_SPRING, "width": 4}, "thickness": 0.75, "value": current},
        },
    ))
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"color": TEXT_MAIN, "family": "Inter, sans-serif"},
        margin=dict(l=20, r=20, t=50, b=20),
        height=280,
    )
    return fig


# ============== 시각화: 사이트별 긍정/부정/중립 막대 ==============
def render_site_sentiment_bars(site_df: pd.DataFrame):
    if site_df.empty:
        return go.Figure()
    site_df = site_df.sort_values("건수", ascending=True)
    fig = go.Figure()
    fig.add_trace(go.Bar(name="긍정", y=site_df["site_name"], x=site_df["긍정(%)"], orientation="h", marker_color=BRAND_BLUE))
    fig.add_trace(go.Bar(name="중립", y=site_df["site_name"], x=site_df["중립(%)"], orientation="h", marker_color=BRAND_SPRING))
    fig.add_trace(go.Bar(name="부정", y=site_df["site_name"], x=site_df["부정(%)"], orientation="h", marker_color=WARN_CORAL))
    fig.update_layout(
        barmode="stack",
        title="사이트별 감성 비율 (빈도 상위 5개)",
        xaxis_title="비율 (%)",
        yaxis_title="",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor=BG_CARD,
        font={"color": TEXT_MAIN},
        margin=dict(l=120, r=40, t=50, b=50),
        height=320,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        xaxis=dict(range=[0, 100], gridcolor="rgba(91,194,231,0.2)"),
        yaxis=dict(gridcolor="rgba(91,194,231,0.1)"),
    )
    return fig


# ============== Gemini 2.5 Flash (미지원 시 2.0 Flash로 대체) ==============
GEMINI_MODEL = "gemini-2.5-flash"
GEMINI_MODEL_FALLBACK = "gemini-2.0-flash-exp"


def _get_gemini_model(api_key: str):
    genai.configure(api_key=api_key)
    try:
        return genai.GenerativeModel(GEMINI_MODEL)
    except Exception:
        return genai.GenerativeModel(GEMINI_MODEL_FALLBACK)


def get_gemini_insights(df: pd.DataFrame, api_key: str) -> dict:
    if not GEMINI_AVAILABLE or not genai or not api_key or df.empty:
        return {"headline": "API 키를 설정하면 AI 인사이트가 생성됩니다.", "praise": "—", "risk": "—"}
    model = _get_gemini_model(api_key)
    sample = df["content"].dropna().head(30).tolist()
    text_block = "\n\n".join(str(s)[:500] for s in sample[:15])
    prompt = f"""다음은 보험사 고객 VOC 샘플입니다. 홍보 부서장 보고용 PR 관점으로만 답하세요.

VOC 샘플:
---
{text_block}
---

다음 세 가지를 각각 한 줄로만 작성하세요. 형식만 지키세요.
1) 오늘의 한 줄 헤드라인 (부서장 보고용): 
2) 오늘의 주요 칭찬 키워드 (쉼표 구분): 
3) 오늘의 주의 리스크 (한 줄): 
"""
    try:
        response = model.generate_content(prompt)
        text = response.text.strip()
        lines = [l.strip() for l in text.replace("1)", "\n1)").replace("2)", "\n2)").replace("3)", "\n3)").split("\n") if l.strip()]
        headline = praise = risk = "—"
        for line in lines:
            if line.startswith("1)") or "헤드라인" in line:
                headline = line.split(":", 1)[-1].strip() if ":" in line else line[2:].strip()
            elif line.startswith("2)") or "칭찬" in line:
                praise = line.split(":", 1)[-1].strip() if ":" in line else line[2:].strip()
            elif line.startswith("3)") or "리스크" in line:
                risk = line.split(":", 1)[-1].strip() if ":" in line else line[2:].strip()
        return {"headline": headline or "—", "praise": praise or "—", "risk": risk or "—"}
    except Exception as e:
        return {"headline": f"(AI 오류: {e})", "praise": "—", "risk": "—"}


def get_gemini_site_sentiment_and_summaries(
    df: pd.DataFrame, site_names: List[str], api_key: str
) -> Tuple[pd.DataFrame, dict]:
    """
    사이트별로 콘텐츠를 Gemini가 읽고, 긍정/부정/중립 비율 추정 + 1줄 분위기 요약 반환.
    엑셀 sentiments 컬럼이 아닌 실제 글 내용 기반 감성 분석.
    """
    if not site_names:
        return pd.DataFrame(), {}
    if not GEMINI_AVAILABLE or not genai or not api_key:
        # API 없으면 엑셀 기준 감성 + 요약 플레이스홀더
        excel_df = get_top5_site_sentiment_from_excel(df) if "site_name" in df.columns else pd.DataFrame()
        summaries = {s: "API 키를 설정하면 콘텐츠 기반 AI 감성·요약이 표시됩니다." for s in site_names}
        return excel_df, summaries

    model = _get_gemini_model(api_key)
    rows = []
    summaries = {}
    for site in site_names:
        contents = df[df["site_name"] == site]["content"].dropna().head(25).tolist()
        text_block = "\n\n".join(f"[{i+1}] " + (str(c)[:400]) for i, c in enumerate(contents[:15]))
        cnt = int((df["site_name"] == site).sum())
        if len(text_block) < 30:
            rows.append({"site_name": site, "긍정(%)": 0, "부정(%)": 0, "중립(%)": 100, "건수": cnt})
            summaries[site] = "수집된 내용이 없습니다."
            continue
        prompt = f"""다음은 "{site}"에서 수집된 보험/서비스 관련 고객 글들입니다. 각 글의 감성(긍정/부정/중립)을 판단한 뒤 전체 비율을 퍼센트로 추정하고, 부서장 보고용으로 이 사이트의 분위기를 반드시 50자 내외로 구체적으로 요약해주세요.

고객 글:
---
{text_block}
---

반드시 아래 형식만 지키세요.
1) 긍정:X 부정:Y 중립:Z (정수 퍼센트, 합 100, 한 줄)
2) 요약: (이 사이트 VOC의 전반적인 분위기·핵심 이슈를 50자 내외로 구체적으로 한 문장. 예: "보험 청구 절차 불만과 상담 친절도에 대한 칭찬이 혼재하며, 앱 오류 문의가 다수 확인됨")"""

        try:
            response = model.generate_content(prompt)
            text = (response.text or "").strip()
            pos = neg = neu = 33
            summary = "요약 생성 실패"
            # 전체 텍스트에서 긍정/부정/중립 숫자 추출 (한 줄에 있든 여러 줄이든)
            m_pos = re.search(r"긍정\s*[:\s]*(\d+)", text, re.I)
            m_neg = re.search(r"부정\s*[:\s]*(\d+)", text, re.I)
            m_neu = re.search(r"중립\s*[:\s]*(\d+)", text, re.I)
            if m_pos:
                pos = max(0, min(100, int(m_pos.group(1))))
            if m_neg:
                neg = max(0, min(100, int(m_neg.group(1))))
            if m_neu:
                neu = max(0, min(100, int(m_neu.group(1))))
            total = pos + neg + neu
            if total != 100 and total > 0:
                pos = round(100 * pos / total)
                neg = round(100 * neg / total)
                neu = 100 - pos - neg
            pos, neg, neu = max(0, pos), max(0, neg), max(0, neu)
            if pos + neg + neu != 100:
                total = pos + neg + neu or 1
                pos = round(100 * pos / total)
                neg = round(100 * neg / total)
                neu = 100 - pos - neg

            # 요약 추출: "2)" 또는 "요약:" 뒤 50자 내외 문장 (보고용이므로 반드시 의미 있는 문장)
            if "요약:" in text or "요약 :" in text:
                parts = re.split(r"요약\s*[:\s]*", text, maxsplit=1, flags=re.I)
                if len(parts) > 1:
                    summary = parts[-1].strip().split("\n")[0].strip()[:300]
            if (not summary or summary == "요약 생성 실패" or len(summary) < 10) and "2)" in text:
                parts = re.split(r"2\)\s*", text, maxsplit=1)
                if len(parts) > 1:
                    summary = parts[-1].strip().split("\n")[0].strip()[:300]
            if not summary or summary == "요약 생성 실패" or len(summary) < 15:
                # 숫자/형식 줄 제외하고 가장 긴 의미 있는 문장 사용 (보고용이므로 빈칸 금지)
                lines = [
                    l.strip() for l in text.split("\n") if l.strip()
                    and not re.match(r"^[\d\s\)\.\-:]+$", l)
                    and "긍정" not in l[:20] and "부정" not in l[:20] and "중립" not in l[:20]
                    and len(l.strip()) >= 20
                ]
                summary = (lines[-1][:300] if lines else text.replace("1)", "").strip()[:300]) or f"{site} 게시글 기준, 고객 의견이 수집되었습니다. 상세 내용은 데이터를 참고해 주세요."
            if len(summary) < 30:
                summary = summary + f" ({site} 수집 VOC 기준)" if len(summary) < 50 else summary

            rows.append({"site_name": site, "긍정(%)": pos, "부정(%)": neg, "중립(%)": neu, "건수": cnt})
            summaries[site] = summary
        except Exception as e:
            rows.append({"site_name": site, "긍정(%)": 0, "부정(%)": 0, "중립(%)": 100, "건수": cnt})
            summaries[site] = f"오류: {str(e)[:100]}"
    return pd.DataFrame(rows), summaries


# ============== PDF 내보내기 (한글 폰트) ==============
def _get_korean_font_name():
    """한글이 깨지지 않도록 시스템 한글 폰트 등록. 반환: 폰트명 또는 None."""
    try:
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        font_name = "KoreanPDF"
        candidates = [
            os.path.join(os.environ.get("WINDIR", "C:\\Windows"), "Fonts", "malgun.ttf"),
            "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",
            "/System/Library/Fonts/AppleSDGothicNeo.ttf",
        ]
        for path in candidates:
            if os.path.isfile(path):
                try:
                    pdfmetrics.registerFont(TTFont(font_name, path))
                    return font_name
                except Exception:
                    continue
        return None
    except Exception:
        return None


def build_pdf_bytes(
    brand_index: float,
    insights: dict,
    site_df: pd.DataFrame,
    site_summaries: dict,
    gauge_fig: go.Figure,
    bar_fig: go.Figure,
) -> bytes:
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import mm
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
    except ImportError:
        return b""
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=20*mm, leftMargin=20*mm, topMargin=15*mm, bottomMargin=15*mm)
    font_name = _get_korean_font_name()
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "Title", parent=styles["Heading1"], fontSize=18, textColor=colors.HexColor("#003CDC"),
        fontName=font_name or "Helvetica"
    )
    body_style = ParagraphStyle(
        "Body", parent=styles["Normal"], fontSize=10, leading=14,
        fontName=font_name or "Helvetica"
    )
    story = []
    story.append(Paragraph("VOC 브랜드 평판 대시보드 보고서", title_style))
    story.append(Paragraph(f"보고일: {datetime.now().strftime('%Y-%m-%d %H:%M')}", body_style))
    story.append(Spacer(1, 8*mm))
    story.append(Paragraph(f"<b>브랜드 긍정 지수</b>: {brand_index:.1f} pt", body_style))
    story.append(Spacer(1, 4*mm))
    story.append(Paragraph(f"<b>한 줄 헤드라인</b>: {insights.get('headline', '—')}", body_style))
    story.append(Paragraph(f"<b>주요 칭찬 키워드</b>: {insights.get('praise', '—')}", body_style))
    story.append(Paragraph(f"<b>주의 리스크</b>: {insights.get('risk', '—')}", body_style))
    story.append(Spacer(1, 8*mm))
    if not site_df.empty:
        story.append(Paragraph("<b>사이트별 감성 비율 (상위 5개)</b>", body_style))
        table_data = [["사이트명", "건수", "긍정(%)", "중립(%)", "부정(%)"]]
        for _, r in site_df.iterrows():
            table_data.append([str(r["site_name"]), int(r["건수"]), f"{r['긍정(%)']:.1f}", f"{r['중립(%)']:.1f}", f"{r['부정(%)']:.1f}"])
        t = Table(table_data, colWidths=[60*mm, 18*mm, 22*mm, 22*mm, 22*mm])
        table_font = font_name or "Helvetica"
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#003CDC")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("FONTNAME", (0, 0), (-1, -1), table_font),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ]))
        story.append(t)
        story.append(Spacer(1, 6*mm))
        story.append(Paragraph("<b>사이트별 분위기 요약 (AI)</b>", body_style))
        for site in site_df["site_name"]:
            summary = site_summaries.get(site, "—")
            story.append(Paragraph(f"• <b>{site}</b>: {summary}", body_style))
    story.append(Spacer(1, 6*mm))
    story.append(Paragraph("— 삼성화재 —", body_style))
    doc.build(story)
    buf.seek(0)
    return buf.getvalue()


# ============== 앱 메인 ==============
def main():
    st.title("📊 VOC 브랜드 평판 대시보드")

    with st.sidebar:
        st.header("설정")
        default_key = os.environ.get("GEMINI_API_KEY", "")
        api_key = st.text_input("Google Gemini API 키", value=default_key, type="password")
        if not api_key and default_key:
            api_key = default_key
        st.info("API 키가 없어도 차트·사이트별 통계는 이용 가능합니다.")
        prev_file = st.file_uploader("전일 VOC (선택)", type=["xlsx", "xls"])

    uploaded = st.file_uploader("VOC 엑셀 업로드", type=["xlsx", "xls"], key="voc_upload")
    if not uploaded:
        st.info("👆 엑셀 파일을 업로드하면 대시보드가 표시됩니다.")
        return

    with st.spinner("데이터 처리 중..."):
        df = load_voc_excel(uploaded)
    df = normalize_voc_data(df)
    if df.empty:
        st.error("유효한 VOC 데이터가 없습니다. 컬럼명을 확인해주세요.")
        return

    brand_index, _ = compute_aggregates(df)
    prev_brand = None
    if prev_file:
        try:
            prev_df = load_voc_excel(prev_file)
            prev_df = normalize_voc_data(prev_df)
            if not prev_df.empty:
                prev_brand, _ = compute_aggregates(prev_df)
        except Exception:
            pass

    report_date = datetime.now().strftime("%Y년 %m월 %d일")
    data_count = len(df)
    st.markdown(f"**{report_date}** · 수집 데이터 **{data_count:,}건**")
    st.divider()

    # 1. Brand Sentiment Gauge
    st.markdown("### 오늘의 브랜드 긍정 지수")
    fig_gauge = render_sentiment_gauge(round(brand_index, 1), prev_brand)
    st.plotly_chart(fig_gauge, use_container_width=True)
    st.divider()

    # 2. 사이트별 긍정/부정/중립 퍼센트 막대 (Gemini가 콘텐츠를 읽고 감성 분류)
    top5_sites = df["site_name"].value_counts().head(5).index.tolist() if "site_name" in df.columns else []
    with st.spinner("사이트별 감성 분석 중 (콘텐츠 기반 AI)..." if api_key else "사이트별 통계 계산 중..."):
        site_sentiment_df, site_summaries = get_gemini_site_sentiment_and_summaries(df, top5_sites, api_key)
    if not site_sentiment_df.empty:
        st.markdown("### 사이트별 감성 비율 (빈도 상위 5개)")
        st.caption("**콘텐츠 기반 Gemini 감성 분석** — 각 사이트의 고객 글을 AI가 읽고 긍정/부정/중립 비율을 추정합니다." if api_key else "엑셀 **sentiments** 컬럼 기준입니다. API 키를 설정하면 콘텐츠 기반 AI 감성 분석으로 전환됩니다.")
        st.plotly_chart(render_site_sentiment_bars(site_sentiment_df), use_container_width=True)
    else:
        st.info("site_name(사이트명) 컬럼이 있으면 사이트별 감성 막대 그래프가 표시됩니다.")
    st.divider()

    # 3. PR Insight Cards (AI)
    st.markdown("### PR Insight (AI 생성)")
    insights = get_gemini_insights(df, api_key)
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(f'<div class="insight-card"><h4>오늘의 한 줄 헤드라인</h4><p>{insights["headline"]}</p></div>', unsafe_allow_html=True)
    with c2:
        st.markdown(f'<div class="insight-card"><h4>오늘의 주요 칭찬 키워드</h4><p>{insights["praise"]}</p></div>', unsafe_allow_html=True)
    with c3:
        st.markdown(f'<div class="insight-card"><h4>오늘의 주의 리스크</h4><p>{insights["risk"]}</p></div>', unsafe_allow_html=True)
    st.divider()

    # 4. 사이트별 분위기 요약 (AI) + Excel/PDF 하단
    st.markdown("### 사이트별 분위기 요약 (AI)")
    st.caption("빈도 상위 5개 사이트의 VOC를 Gemini가 한 줄로 요약합니다.")
    for site in top5_sites:
        summary = site_summaries.get(site, "—")
        row = site_sentiment_df[site_sentiment_df["site_name"] == site]
        neg_pct = float(row["부정(%)"].iloc[0]) if len(row) else 0
        risk_class = " risk" if neg_pct > 30 else ""
        st.markdown(f'<div class="site-summary-card{risk_class}"><strong>{site}</strong><br>{summary}</div>', unsafe_allow_html=True)

    st.divider()

    # Excel / PDF 내보내기 (가장 아래)
    st.markdown("### 보고서 내보내기")
    excel_data = BytesIO()
    with pd.ExcelWriter(excel_data, engine="openpyxl") as w:
        if not site_sentiment_df.empty:
            site_sentiment_df.to_excel(w, index=False, sheet_name="사이트별감성")
        summary_tab = pd.DataFrame([{"사이트": k, "분위기 요약": v} for k, v in site_summaries.items()])
        if not summary_tab.empty:
            summary_tab.to_excel(w, index=False, sheet_name="사이트별요약")
        if site_sentiment_df.empty and summary_tab.empty:
            pd.DataFrame({"항목": ["브랜드 긍정 지수"], "값": [f"{brand_index:.1f} pt"]}).to_excel(w, index=False, sheet_name="요약")
    excel_data.seek(0)

    col1, col2, _ = st.columns([1, 1, 3])
    with col1:
        st.download_button(
            "📥 Excel 내보내기",
            data=excel_data,
            file_name=f"voc_report_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
    with col2:
        pdf_bytes = build_pdf_bytes(
            brand_index=round(brand_index, 1),
            insights=insights,
            site_df=site_sentiment_df,
            site_summaries=site_summaries,
            gauge_fig=fig_gauge,
            bar_fig=render_site_sentiment_bars(site_sentiment_df) if not site_sentiment_df.empty else go.Figure(),
        )
        if pdf_bytes:
            st.download_button(
                "📄 PDF 한 장 출력",
                data=pdf_bytes,
                file_name=f"voc_report_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf",
                mime="application/pdf",
            )
        else:
            st.caption("PDF 출력을 위해 pip install reportlab 필요")

    st.divider()
    st.caption("삼성화재 VOC 브랜드 평판 대시보드")


if __name__ == "__main__":
    main()
