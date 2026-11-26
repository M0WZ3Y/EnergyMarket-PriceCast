"""EnergyMarket-PriceCast — Streamlit UI (thesis 5-3).

    streamlit run app/pricecast.py            # English
    http://localhost:8501/?lang=fa            # Persian, as captured for thesis Figure 5-1

A deliberately thin shell. Every rule lives in app/forecast_service.py, which
imports no Streamlit and is unit-tested in tests/test_app.py; this file only
arranges widgets and renders results. If you find yourself writing logic here,
it belongs there instead.

Two things this UI is obliged to do and does not treat as optional:

1. **Attribution.** Energy-Charts data is CC BY 4.0. The attribution string is
   rendered on every view, sourced from configs/data.yaml.
2. **Tell the truth about accuracy.** The served model was frozen on
   2017-12-31, and the v1.1-ood result showed every trained model scoring
   rMAE > 1.0 on live 2026 data — worse than a naive forecast. Presenting
   these forecasts without saying so would misrepresent the research this tool
   demonstrates, so the warning is rendered before any chart, with figures read
   from the frozen OOD summary rather than typed in.

Language. Every visible string lives in STRINGS, keyed "en" and "fa"; the URL
parameter ?lang=fa selects Persian. The Persian view follows the thesis numeral
convention (Thesis_wiring/NUMERAL_CONVENTION.txt): integers in Persian digits,
decimals in Latin digits isolated left-to-right. Its font, Vazirmatn (SIL OFL,
app/assets/fonts), is embedded by the app so a headless browser renders it too.
"""

from __future__ import annotations

import base64
import math
import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from app.forecast_service import (
    InsufficientHistory,
    attribution,
    fetch_live_window,
    forecast_for_day,
    forecastable_days,
    history_window,
    load_cached_demo,
    load_model,
    ood_context,
    validate_uploaded_frame,
)
from app.live_service import (
    entsoe_available,
    fetch_recent,
    forecast_day,
    history_frame,
    is_in_sample,
    load_served,
    staleness_days,
    v2_context,
)

st.set_page_config(page_title="EnergyMarket-PriceCast", page_icon="⚡", layout="wide")


FONT_DIR = Path(__file__).resolve().parent / "assets" / "fonts"

STRINGS = {
    "en": {
        "subtitle": "Day-ahead hourly electricity price forecasting for the German market "
        "(DE-LU) — the applied deliverable of the MSc thesis.",
        "spinner_model": "Loading the frozen model…",
        "spinner_demo": "Loading the cached demo window…",
        "spinner_live": "Fetching from Energy-Charts…",
        "spinner_entsoe": "Fetching from ENTSO-E…",
        "spinner_forecast": "Forecasting…",
        "source_label": "Data source",
        "src_demo": "Cached demo (offline)",
        "src_live": "Live Energy-Charts API",
        "src_upload": "Upload CSV",
        "src_live_entsoe": "Live ENTSO-E (v2 model, tomorrow)",
        "v2_note": "v2 model: {rung} / {model}, refitted through {fit_end}. On the {n_days}-day 2026 "
        "test window it scored rMAE {rmae:.3f} (MAE {mae:.2f} EUR/MWh) -- rMAE below 1 beats a weekly naive forecast.",
        "v2_stale": "The served model is {age} days old; run scripts/refresh_live_model.py.",
        "in_sample": "**This day is in-sample.** The served model was refitted through {fit_end} "
        "and saw this day's prices in training, so the error below is a training error, not a "
        "forecast score. Pick a day after {fit_end} for a genuine out-of-sample check.",
        "api_down_entsoe": "The ENTSO-E Transparency Platform did not answer: {exc}\n\n"
        "A 5xx status is the platform failing under load, not your network: try again in a "
        "minute. A 401 means ENTSOE_API_TOKEN is missing or wrong. Either way, **{demo}** "
        "carries on with the committed 2026 window.",
        "v2_unavailable": "Live ENTSO-E needs ENTSOE_API_TOKEN and a fitted model (scripts/refresh_live_model.py).",
        "warning": "**These forecasts are not accurate on current prices, and that is "
        "a finding, not a bug.** The model is frozen on 2017-12-31 market "
        "conditions. Evaluated on live 2026 data it scores rMAE "
        "{model_rmae:.2f} — above 1.0, meaning **worse than a naive "
        "forecast** ({naive_rmae:.2f}). The decline is consistent with the 2026 "
        "price-level shift and is not recovered by correcting the load "
        "definition alone (thesis section 5-2). The tool exists to demonstrate the "
        "pipeline, not to trade on it.",
        "warning_fallback": "The model is frozen on 2017-12-31 market conditions and is known "
        "to perform worse than a naive forecast on present-day prices.",
        "chart_title": "Day-ahead hourly prices — {day}",
        "x_title": "Hour of day",
        "y_title": "Price (EUR/MWh)",
        "legend_forecast": "Forecast",
        "legend_actual": "Actual",
        "upload_label": "CSV with columns: timestamp, price, exog_1, exog_2",
        "upload_prompt": "Upload a CSV to continue.",
        "upload_bad": "That CSV cannot be used: {exc}",
        "fetch_label": "Fetch a window ending",
        "fetch_help": "Energy-Charts publishes day-ahead prices around 13:00 CET.",
        "requesting": "Requesting {start} to {end}",
        "api_down": "The Energy-Charts API did not answer: {exc}\n\n"
        "The loader already retries connection errors, so this is the API, "
        "not your network — it drops TLS intermittently. Switch to "
        "**{demo}** to carry on with the committed 2026 window.",
        "no_days": "No day in this data can be forecast. Each target day needs itself "
        "and the previous 7 days complete — 24 hours each, with day-ahead "
        "load and renewables present. The data covers {start} to {end}.",
        "target_day": "Target day",
        "n_days": "{n} forecastable day(s) available",
        "m_forecast": "Forecast baseload (EUR/MWh)",
        "m_forecast_note": "Mean of the 24 forecast hours",
        "m_actual": "Actual baseload (EUR/MWh)",
        "m_actual_missing": "Actual",
        "m_actual_missing_value": "not published",
        "m_actual_missing_note": "This day's prices are not out yet — a genuine forecast.",
        "m_mae": "MAE (EUR/MWh)",
        "m_worst": "Worst hour: h{hour:02d} ({value:.2f})",
        "table_expander": "The 24 forecast values",
        "col_forecast": "forecast (EUR/MWh)",
        "col_actual": "actual (EUR/MWh)",
        "col_error": "error",
        "attribution": "{attribution}",
        "model_note": "Model: LightGBM, 24 independent per-hour regressors on the shared "
        "leakage-audited feature set, frozen at the end of the benchmark era "
        "(2017-12-31). Benchmark: Lago et al. (2021) via epftoolbox.",
    },
    "fa": {
        "subtitle": "پیش‌بینی ساعتی قیمت روز-پیش برق در بازار آلمان ({DE-LU})، "
        "دستاورد کاربردی پایان‌نامه کارشناسی ارشد",
        "spinner_model": "در حال بارگذاری مدل تثبیت‌شده…",
        "spinner_demo": "در حال بارگذاری داده نمایشی ذخیره‌شده…",
        "spinner_live": "در حال دریافت داده از Energy-Charts…",
        "spinner_entsoe": "در حال دریافت داده از ENTSO-E…",
        "spinner_forecast": "در حال پیش‌بینی…",
        "source_label": "منبع داده",
        "src_demo": "داده نمایشی ذخیره‌شده (برون‌خط)",
        "src_live": "رابط برنامه‌نویسی زنده Energy-Charts",
        "src_upload": "بارگذاری فایل CSV",
        "src_live_entsoe": "ENTSO-E زنده (مدل نسخه ۲، فردا)",
        "v2_note": "مدل نسخه ۲: {rung} / {model}، بازآموزی‌شده تا {fit_end}. در پنجره آزمون ۲۰۲۶ ({n_days} روز) "
        "rMAE برابر {rmae:.3f} و MAE برابر {mae:.2f} یورو/مگاوات‌ساعت به دست آورد؛ rMAE کمتر از ۱ یعنی بهتر از پیش‌بینی ساده هفتگی.",
        "v2_stale": "مدل در حال سرویس {age} روز عمر دارد؛ scripts/refresh_live_model.py را اجرا کنید.",
        "in_sample": "**این روز درون نمونه آموزشی است.** مدل در حال سرویس تا {fit_end} بازآموزی "
        "شده و قیمت‌های همین روز را در آموزش دیده است؛ پس خطای زیر خطای برازش است، نه نمره "
        "پیش‌بینی. برای سنجش واقعی، روزی پس از {fit_end} را انتخاب کنید.",
        "api_down_entsoe": "پلتفرم شفافیت ENTSO-E پاسخ نداد: {exc}\n\n"
        "کد وضعیت 5xx یعنی خطای سمت سرور این پلتفرم زیر بار است، نه شبکه شما؛ یک دقیقه "
        "بعد دوباره تلاش کنید. کد 401 یعنی ENTSOE_API_TOKEN تنظیم نشده یا نادرست است. در هر "
        "دو حالت، گزینه **{demo}** کار را با داده ثبت‌شده سال ۲۰۲۶ ادامه می‌دهد.",
        "v2_unavailable": "منبع ENTSO-E زنده به ENTSOE_API_TOKEN و یک مدل آموزش‌دیده (scripts/refresh_live_model.py) نیاز دارد.",
        "warning": "این پیش‌بینی‌ها بر قیمت‌های جاری دقیق نیستند. مدل بر شرایط بازار تا "
        "۳۱ دسامبر ۲۰۱۷ تثبیت شده است و بر داده زنده سال ۲۰۲۶ مقدار {rMAE} آن "
        "برابر {model_rmae} است، یعنی از پیش‌بینی ساده هفتگی ضعیف‌تر عمل می‌کند. "
        "این افت با جابه‌جایی سطح قیمت سال ۲۰۲۶ سازگار است و با اصلاح تعریف بار "
        "به‌تنهایی جبران نمی‌شود؛ شرح آن در بخش ۵-۲ آمده است. این ابزار برای نمایش خط "
        "لوله ساخته شده است، نه برای تصمیم‌گیری در معامله.",
        "warning_fallback": "مدل بر شرایط بازار تا ۳۱ دسامبر ۲۰۱۷ تثبیت شده است و بر "
        "قیمت‌های جاری از پیش‌بینی ساده هفتگی ضعیف‌تر عمل می‌کند.",
        "chart_title": "قیمت‌های ساعتی روز-پیش، {day}",
        "x_title": "ساعت شبانه‌روز",
        "y_title": "قیمت (یورو بر مگاوات‌ساعت)",
        "legend_forecast": "پیش‌بینی",
        "legend_actual": "قیمت محقق‌شده",
        "upload_label": "فایل CSV با ستون‌های timestamp، price، exog_1 و exog_2",
        "upload_prompt": "برای ادامه، یک فایل CSV بارگذاری کنید.",
        "upload_bad": "این فایل CSV قابل استفاده نیست: {exc}",
        "fetch_label": "پایان بازه دریافت داده",
        "fetch_help": "Energy-Charts قیمت‌های روز-پیش را حدود ساعت ۱۳ به وقت اروپای مرکزی منتشر می‌کند.",
        "requesting": "درخواست داده از {start} تا {end}",
        "api_down": "رابط برنامه‌نویسی Energy-Charts پاسخ نداد: {exc}\n\n"
        "بارگذار خطاهای اتصال را خود دوباره تلاش می‌کند، پس مشکل از سوی این رابط "
        "است و نه شبکه شما. برای ادامه با داده ثبت‌شده سال ۲۰۲۶، گزینه "
        "**{demo}** را انتخاب کنید.",
        "no_days": "هیچ روزی از این داده قابل پیش‌بینی نیست. هر روز هدف به داده کامل "
        "خود و ۷ روز پیش از آن نیاز دارد، هر روز ۲۴ ساعت، همراه با پیش‌بینی "
        "روز-پیش بار و تولید تجدیدپذیر. بازه داده از {start} تا {end} است.",
        "target_day": "روز هدف",
        "n_days": "{n} روز قابل پیش‌بینی در دسترس است",
        "m_forecast": "بار پایه پیش‌بینی‌شده (یورو بر مگاوات‌ساعت)",
        "m_forecast_note": "میانگین ۲۴ ساعت پیش‌بینی‌شده",
        "m_actual": "بار پایه محقق‌شده (یورو بر مگاوات‌ساعت)",
        "m_actual_missing": "قیمت محقق‌شده",
        "m_actual_missing_value": "منتشر نشده",
        "m_actual_missing_note": "قیمت‌های این روز هنوز منتشر نشده است؛ این یک پیش‌بینی واقعی است.",
        "m_mae": "{MAE} (یورو بر مگاوات‌ساعت)",
        "m_worst": "بدترین ساعت: ساعت {hour} ({value})",
        "table_expander": "مقادیر ۲۴ ساعت پیش‌بینی",
        "col_forecast": "پیش‌بینی (یورو بر مگاوات‌ساعت)",
        "col_actual": "قیمت محقق‌شده (یورو بر مگاوات‌ساعت)",
        "col_error": "خطا",
        "attribution": "منبع داده: {attribution}",
        "model_note": "مدل: {LightGBM} با ۲۴ رگرسور مستقل، یکی برای هر ساعت، بر مجموعه "
        "ویژگی مشترکی که از نظر نشت اطلاعات بازبینی شده است؛ تثبیت‌شده در پایان "
        "دوره بنچمارک (۳۱ دسامبر ۲۰۱۷). بنچمارک: لاگو و همکاران (۲۰۲۱) از طریق "
        "کتابخانه {epftoolbox}.",
    },
}

FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
FA_MONTHS = ("ژانویه", "فوریه", "مارس", "آوریل", "مه", "ژوئن",
             "ژوئیه", "اوت", "سپتامبر", "اکتبر", "نوامبر", "دسامبر")
FA_WEEKDAYS = ("دوشنبه", "سه‌شنبه", "چهارشنبه", "پنجشنبه", "جمعه", "شنبه", "یکشنبه")

LANG = "fa" if st.query_params.get("lang", "en") == "fa" else "en"
FA = LANG == "fa"
S = STRINGS[LANG]


def ltr(text: str) -> str:
    """Isolate a Latin token or decimal so it cannot reorder a Persian line."""
    return f"⁦{text}⁩" if FA else text


def rtl(text: str) -> str:
    """Embed a Persian string right-to-left inside the chart's SVG text."""
    return f"‫{text}‬" if FA else text


def num(value: float, decimals: int) -> str:
    """Decimals stay in Latin digits (isolated LTR in the Persian view)."""
    return ltr(f"{value:.{decimals}f}")


def integer(value: int) -> str:
    """Integers in Persian digits in the Persian view."""
    return str(value).translate(FA_DIGITS) if FA else str(value)


def day_label(day: pd.Timestamp, weekday: bool = False) -> str:
    day = pd.Timestamp(day)
    if not FA:
        return day.strftime("%Y-%m-%d (%a)" if weekday else "%Y-%m-%d")
    text = f"{integer(day.day)} {FA_MONTHS[day.month - 1]} {integer(day.year)}"
    return f"{text} ({FA_WEEKDAYS[day.dayofweek]})" if weekday else text


def t(key: str, **fields) -> str:
    """Look up a string; Latin placeholders like {DE-LU} become isolated tokens."""
    text = S[key]
    for token in ("DE-LU", "rMAE", "MAE", "LightGBM", "epftoolbox"):
        text = text.replace("{" + token + "}", ltr(token))
    return text.format(**fields) if fields else text


def _persian_css() -> None:
    faces = "".join(
        f"@font-face{{font-family:'Vazirmatn';font-weight:{weight};"
        f"src:url(data:font/ttf;base64,"
        f"{base64.b64encode((FONT_DIR / f'Vazirmatn-{name}.ttf').read_bytes()).decode()})"
        f" format('truetype');}}"
        for name, weight in (("Regular", 400), ("Bold", 700))
    )
    st.markdown(
        f"""<style>{faces}
        .stApp, .stApp h1, .stApp p, .stApp label, .stApp li,
        [data-testid="stMetricValue"], [data-testid="stMetricLabel"],
        [data-testid="stCaptionContainer"], [data-testid="stMarkdownContainer"],
        [data-testid="stAlertContainer"] {{
            font-family: 'Vazirmatn', Tahoma, sans-serif !important;
            letter-spacing: normal !important;
        }}
        .block-container {{ direction: rtl; text-align: right; }}
        .block-container p, [data-testid="stCaptionContainer"] {{ font-size: 18px; line-height: 1.9; }}
        [data-testid="stAlertContainer"] p {{ font-size: 19px; line-height: 2; text-align: justify; }}
        [data-testid="stMetricLabel"], [data-testid="stMetricLabel"] * {{
            font-size: 16px; white-space: normal !important;
            overflow: visible !important; text-overflow: clip !important;
        }}
        [data-testid="stMetricLabel"] {{ height: 4em !important; align-items: flex-start; }}
        [data-testid="stMetricLabel"] p {{ line-height: 1.8 !important; margin: 0; }}
        [data-testid="stMetricValue"], [data-testid="stMetricValue"] * {{
            font-size: 2.25rem !important; line-height: 1.4 !important;
        }}
        [data-testid="stColumn"] [data-testid="stCaptionContainer"] p {{ font-size: 16px; }}
        [data-testid="stPlotlyChart"] {{ direction: ltr; }}
        </style>""",
        unsafe_allow_html=True,
    )


@st.cache_resource(show_spinner=S["spinner_model"])
def _model():
    return load_model()


@st.cache_data(show_spinner=S["spinner_demo"])
def _demo() -> pd.DataFrame:
    return load_cached_demo()


@st.cache_data(ttl=3600, show_spinner=S["spinner_live"])
def _live(start: str, end: str) -> pd.DataFrame:
    return fetch_live_window(start, end)


@st.cache_resource(show_spinner=S["spinner_model"])
def _served():
    return load_served()


@st.cache_data(ttl=1800, show_spinner=S["spinner_entsoe"])
def _live_entsoe() -> pd.DataFrame:
    return history_frame(fetch_recent(days_back=14))


@st.cache_data
def _ood() -> dict | None:
    return ood_context()


def _accuracy_warning() -> None:
    ctx = _ood()
    if not ctx:
        st.warning(t("warning_fallback"), icon="⚠️")
    elif FA:
        # Four decimals, as in thesis table 5-1; the value is read, never typed.
        st.warning(t("warning", model_rmae=num(ctx["model_rmae"], 4)), icon="⚠️")
    else:
        st.warning(t("warning", **ctx), icon="⚠️")


def _y_ticks(values) -> list[int]:
    """Integer ticks at a round step, so the Persian view can label them itself."""
    top = max(values)
    step = next(s for s in (10, 20, 25, 50, 100, 200, 250, 500) if top / s <= 7)
    return list(range(0, int(math.ceil(top / step)) * step + 1, step))


def _chart(result, target_day: pd.Timestamp) -> go.Figure:
    hours = list(range(24))
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=hours,
            y=result.forecast.to_numpy(),
            name=rtl(t("legend_forecast")),
            mode="lines+markers",
            line=dict(width=3, color="#2b6cb0"),
        )
    )
    series = [result.forecast]
    if result.actual is not None:
        series.append(result.actual)
        fig.add_trace(
            go.Scatter(
                x=hours,
                y=result.actual.to_numpy(),
                name=rtl(t("legend_actual")),
                mode="lines+markers",
                line=dict(width=3, color="#c05621", dash="dash"),
            )
        )
    fig.update_layout(
        title=rtl(t("chart_title", day=day_label(target_day))),
        xaxis_title=rtl(t("x_title")),
        yaxis_title=rtl(t("y_title")),
        xaxis=dict(tickmode="linear", dtick=2),
        hovermode="x unified",
        height=460,
        margin=dict(t=60, b=40),
    )
    if FA:
        x_ticks = list(range(0, 25, 2))
        y_ticks = _y_ticks(pd.concat(series).to_numpy())
        axis_font = dict(family="Vazirmatn", size=16, color="#31333f")
        title_font = dict(family="Vazirmatn", size=17, color="#31333f")
        fig.update_layout(
            font=dict(family="Vazirmatn, Tahoma, sans-serif", size=16),
            title=dict(x=0.98, xanchor="right",
                       font=dict(family="Vazirmatn", size=19, weight=700)),
            xaxis=dict(tickmode="array", tickvals=x_ticks,
                       ticktext=[integer(h) for h in x_ticks], tickfont=axis_font,
                       title=dict(font=title_font)),
            yaxis=dict(tickmode="array", tickvals=y_ticks,
                       ticktext=[integer(v) for v in y_ticks], tickfont=axis_font,
                       title=dict(font=title_font)),
            legend=dict(font=dict(family="Vazirmatn", size=17, color="#31333f")),
        )
    return fig


def _load_data(source: str):
    """Return (frame, error_message). Exactly one is None."""
    if source == "demo":
        return _demo(), None

    if source == "upload":
        uploaded = st.sidebar.file_uploader(t("upload_label"), type="csv")
        if uploaded is None:
            return None, t("upload_prompt")
        try:
            return validate_uploaded_frame(uploaded), None
        except ValueError as exc:
            return None, t("upload_bad", exc=exc)

    if source == "live_entsoe":
        if not entsoe_available():
            return None, t("v2_unavailable")
        try:
            return _live_entsoe(), None
        except Exception as exc:  # noqa: BLE001 -- message is already token-redacted
            return None, t("api_down_entsoe", exc=exc, demo=t("src_demo"))

    # Live
    default_target = pd.Timestamp.now('UTC').normalize().tz_localize(None)
    requested = st.sidebar.date_input(
        t("fetch_label"), value=default_target.date(), help=t("fetch_help"),
    )
    start, end = history_window(pd.Timestamp(requested))
    st.sidebar.caption(t("requesting", start=day_label(start), end=day_label(end)))
    try:
        return _live(start, end), None
    except Exception as exc:  # noqa: BLE001 — surfaced verbatim, see below
        return None, t("api_down", exc=exc, demo=t("src_demo"))


def main() -> None:
    if FA:
        _persian_css()
    st.title("⚡ EnergyMarket-PriceCast")
    st.caption(t("subtitle"))

    source = st.sidebar.radio(
        t("source_label"), ["demo", "live", "live_entsoe", "upload"], index=0,
        format_func=lambda key: t(f"src_{key}"),
    )
    st.sidebar.divider()

    v2 = source == "live_entsoe" and entsoe_available()
    if v2:
        served = _served()
        ctx = v2_context(served)
        if ctx:
            st.info(t("v2_note", rung=served.rung, model=served.model, fit_end=served.fit_end, **ctx))
        if staleness_days(served) > 7:
            st.warning(t("v2_stale", age=staleness_days(served)))
    else:
        _accuracy_warning()

    frame, error = _load_data(source)
    if error:
        st.info(error)
        st.caption(t("attribution", attribution=ltr(attribution())))
        return

    days = forecastable_days(frame)
    if len(days) == 0:
        st.error(t("no_days", start=day_label(frame.index.min()),
                   end=day_label(frame.index.max())))
        st.caption(t("attribution", attribution=ltr(attribution())))
        return

    target = st.sidebar.selectbox(
        t("target_day"),
        options=list(days),
        index=len(days) - 1,
        format_func=lambda d: day_label(d, weekday=True),
    )
    st.sidebar.caption(t("n_days", n=integer(len(days))))

    try:
        with st.spinner(t("spinner_forecast")):
            result = (forecast_day(frame, target, _served()) if v2
                      else forecast_for_day(frame, target, _model()))
    except InsufficientHistory as exc:
        st.error(str(exc))
        st.caption(t("attribution", attribution=ltr(attribution())))
        return
    except FileNotFoundError as exc:
        st.error(str(exc))
        st.caption(t("attribution", attribution=ltr(attribution())))
        return

    st.plotly_chart(_chart(result, pd.Timestamp(target)), width="stretch")

    # A refit runs through the latest scoreable day, so the default view is in-sample.
    if v2 and result.actual is not None and is_in_sample(pd.Timestamp(target), _served()):
        st.warning(t("in_sample", fit_end=day_label(_served().fit_end)), icon="⚠️")

    left, mid, right = st.columns(3)
    left.metric(t("m_forecast"), f"{result.forecast.mean():.2f}")
    left.caption(t("m_forecast_note"))

    if result.actual is None:
        mid.metric(t("m_actual_missing"), t("m_actual_missing_value"))
        mid.caption(t("m_actual_missing_note"))
    else:
        errors = (result.forecast - result.actual).abs()
        worst = int(errors.idxmax().lstrip("h"))
        mid.metric(t("m_actual"), f"{result.actual.mean():.2f}")
        right.metric(t("m_mae"), f"{errors.mean():.2f}")
        right.caption(
            t("m_worst", hour=integer(worst), value=num(errors.max(), 2)) if FA
            else t("m_worst", hour=worst, value=errors.max())
        )

    with st.expander(t("table_expander")):
        table = result.forecast.to_frame(t("col_forecast"))
        if result.actual is not None:
            table[t("col_actual")] = result.actual
            table[t("col_error")] = result.forecast - result.actual
        st.dataframe(table, width="stretch")

    st.divider()
    st.caption(t("attribution", attribution=ltr(attribution())))
    st.caption(t("model_note"))


if __name__ == "__main__":
    main()
