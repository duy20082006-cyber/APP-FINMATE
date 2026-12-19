# -*- coding: utf-8 -*-
"""
FINLIFE
Streamlit + Neon PostgreSQL + Personal Profile Code + Gemini AI + Smooth Performance Optimizations v3.3.4
Run: streamlit run app.py
"""

import os
import html
import re
import uuid
import sqlite3
import json
import secrets
import hashlib
import unicodedata
from datetime import date, datetime, timedelta

import pandas as pd
from pandas.io.formats.style import Styler as _PandasStyler
import plotly.express as px
import plotly.io as pio
import streamlit as st

try:
    from google import genai
except ImportError:
    genai = None

GEMINI_MODEL = "gemini-3.5-flash-lite"

# Global dark-fintech chart defaults (also applies to direct px.line/px.bar calls).
pio.templates.default = "plotly_dark"

# =========================================================
# PAGE CONFIG / THEME
# =========================================================

st.set_page_config(
    page_title="FINLIFE",
    page_icon="💸",
    layout="wide",
    initial_sidebar_state="expanded",
)


def fl_date_picker(label: str, value: date, key: str) -> date:
    """Reliable dark date selector built from native selectboxes (no white portal popover)."""
    import calendar as _calendar
    st.markdown(f"<div class='fl-date-label'>▦ {html.escape(label)}</div>", unsafe_allow_html=True)
    today = date.today()
    years = list(range(today.year - 8, today.year + 16))
    month_names = ["Tháng 01", "Tháng 02", "Tháng 03", "Tháng 04", "Tháng 05", "Tháng 06",
                   "Tháng 07", "Tháng 08", "Tháng 09", "Tháng 10", "Tháng 11", "Tháng 12"]
    c_day, c_month, c_year = st.columns([1, 1.45, 1.25])
    year_state = f"{key}_year"
    month_state = f"{key}_month"
    day_state = f"{key}_day"
    if year_state not in st.session_state: st.session_state[year_state] = value.year
    if month_state not in st.session_state: st.session_state[month_state] = value.month
    if day_state not in st.session_state: st.session_state[day_state] = value.day
    with c_month:
        month = st.selectbox("Tháng", list(range(1, 13)), index=list(range(1, 13)).index(st.session_state[month_state]),
                             format_func=lambda m: month_names[m-1], key=month_state, label_visibility="collapsed")
    with c_year:
        year = st.selectbox("Năm", years, index=years.index(st.session_state[year_state]), key=year_state, label_visibility="collapsed")
    max_day = _calendar.monthrange(year, month)[1]
    valid_days = list(range(1, max_day + 1))
    if st.session_state.get(day_state) not in valid_days:
        st.session_state[day_state] = min(int(st.session_state.get(day_state, value.day)), max_day)
    with c_day:
        day_value = st.selectbox("Ngày", valid_days, index=valid_days.index(st.session_state[day_state]),
                                 format_func=lambda d: f"Ngày {d:02d}", key=day_state, label_visibility="collapsed")
    return date(int(year), int(month), int(day_value))


# =========================================================
# GLOBAL RENDERING NORMALIZER — V5
# Force every Plotly chart and dataframe to use the same
# dark fintech visual system, including Pandas Styler tables.
# =========================================================
_FL_ORIGINAL_PLOTLY_CHART = st.plotly_chart
_FL_ORIGINAL_DATAFRAME = st.dataframe
_FL_ORIGINAL_TABLE = st.table

def _fl_style_dataframe(data):
    """Apply readable navy styling while preserving existing Styler formats."""
    header_bg = "#1C3154"
    body_bg = "#101D36"
    alt_bg = "#142442"
    border = "#344D78"
    text = "#EAF2FF"
    muted = "#C4D4EC"
    if isinstance(data, _PandasStyler):
        styler = data
    elif isinstance(data, pd.DataFrame):
        styler = data.style
    else:
        return data
    try:
        styler = styler.set_table_styles([
            {"selector": "table", "props": [
                ("background-color", body_bg), ("color", text),
                ("border-collapse", "separate"), ("border-spacing", "0"),
                ("border", f"1px solid {border}"), ("border-radius", "12px"),
                ("overflow", "hidden"), ("width", "100%"),
                ("font-family", "Be Vietnam Pro, sans-serif"),
                ("font-size", "13px")
            ]},
            {"selector": "thead th", "props": [
                ("background-color", header_bg), ("color", "#F4F8FF"),
                ("font-weight", "700"), ("padding", "12px 14px"),
                ("border-bottom", f"1px solid {border}"),
                ("text-align", "left")
            ]},
            {"selector": "tbody td", "props": [
                ("background-color", body_bg), ("color", text),
                ("padding", "10px 14px"),
                ("border-bottom", f"1px solid rgba(91,119,163,.25)")
            ]},
            {"selector": "tbody tr:nth-child(even) td", "props": [
                ("background-color", alt_bg)
            ]},
            {"selector": "tbody tr:hover td", "props": [
                ("background-color", "#20385F"), ("color", "#FFFFFF")
            ]},
            {"selector": "caption", "props": [
                ("caption-side", "top"), ("color", muted),
                ("font-weight", "600"), ("padding", "8px 0")
            ]}
        ], overwrite=False)
        styler = styler.set_properties(**{
            "color": text,
            "border-color": border,
        })
        return styler
    except Exception:
        return data

def _fl_plotly_chart(figure_or_data, *args, **kwargs):
    """Apply consistent transparent dark styling to all Plotly figures."""
    try:
        fig = figure_or_data
        if hasattr(fig, "update_layout"):
            fig.update_layout(
                template="plotly_dark",
                paper_bgcolor="#0B1728",
                plot_bgcolor="#10213D",
                font=dict(family="Be Vietnam Pro, sans-serif", color="#DCEAFF", size=12),
                title=dict(font=dict(color="#F4F8FF", size=17), x=0.02, xanchor="left"),
                legend=dict(font=dict(color="#DCEAFF")),
                margin=dict(l=18, r=18, t=58, b=28),
                hoverlabel=dict(
                    bgcolor="#172B4B", bordercolor="#5B83BD",
                    font=dict(color="#FFFFFF", family="Be Vietnam Pro, sans-serif")
                ),
            )
            fig.update_xaxes(
                showgrid=True, gridcolor="rgba(133,164,210,.16)",
                zerolinecolor="rgba(133,164,210,.28)",
                linecolor="rgba(133,164,210,.35)",
                tickfont=dict(color="#BFD1EA"),
                title_font=dict(color="#DCEAFF")
            )
            fig.update_yaxes(
                showgrid=True, gridcolor="rgba(133,164,210,.16)",
                zerolinecolor="rgba(133,164,210,.28)",
                linecolor="rgba(133,164,210,.35)",
                tickfont=dict(color="#BFD1EA"),
                title_font=dict(color="#DCEAFF")
            )
        kwargs.setdefault("config", {"displayModeBar": False, "responsive": True, "scrollZoom": False})
        return _FL_ORIGINAL_PLOTLY_CHART(fig, *args, **kwargs)
    except Exception:
        return _FL_ORIGINAL_PLOTLY_CHART(figure_or_data, *args, **kwargs)


def _fl_render_html_table(data, *, hide_index=False):
    """Render read-only data tables with deterministic dark styling inside the table markup."""
    if isinstance(data, _PandasStyler):
        styler = data
    elif isinstance(data, pd.DataFrame):
        styler = data.style
    else:
        return False
    try:
        if hide_index:
            styler = styler.hide(axis="index")
        styler = styler.set_table_attributes('class="fl-data-table"')
        styler = styler.set_table_styles([
            {"selector": "table", "props": [
                ("width", "100%"), ("border-collapse", "separate"),
                ("border-spacing", "0"), ("background-color", "#101D36"),
                ("color", "#EAF2FF"), ("border", "1px solid #3A5685"),
                ("border-radius", "13px"), ("overflow", "hidden"),
                ("font-family", "Be Vietnam Pro, sans-serif"),
                ("font-size", "13px")
            ]},
            {"selector": "thead th", "props": [
                ("background-color", "#1C3154"), ("color", "#F4F8FF"),
                ("font-weight", "700"), ("padding", "12px 14px"),
                ("border-bottom", "1px solid #3A5685"), ("text-align", "left")
            ]},
            {"selector": "tbody th", "props": [
                ("background-color", "#142442"), ("color", "#DCEAFF"),
                ("font-weight", "600"), ("padding", "10px 14px"),
                ("border-bottom", "1px solid rgba(91,119,163,.28)")
            ]},
            {"selector": "tbody td", "props": [
                ("background-color", "#101D36"), ("color", "#EAF2FF"),
                ("padding", "10px 14px"),
                ("border-bottom", "1px solid rgba(91,119,163,.28)")
            ]},
            {"selector": "tbody tr:nth-child(even) td", "props": [
                ("background-color", "#172A49")
            ]},
            {"selector": "tbody tr:hover td", "props": [
                ("background-color", "#24436E"), ("color", "#FFFFFF")
            ]}
        ], overwrite=True)
        html_table = styler.to_html()
        st.markdown(
            '<div class="fl-table-scroll">' + html_table + '</div>',
            unsafe_allow_html=True
        )
        return True
    except Exception:
        return False

def _fl_dataframe(data=None, *args, **kwargs):
    """Use lightweight native grids for large tables; keep branded HTML for small tables."""
    hide_index = bool(kwargs.get("hide_index", False))
    try:
        frame = data.data if isinstance(data, _PandasStyler) else data
        rows, cols = frame.shape if isinstance(frame, pd.DataFrame) else (0, 0)
    except Exception:
        rows, cols = (0, 0)

    # Serializing a large Pandas Styler to HTML on every Streamlit rerun is
    # expensive and creates a large browser DOM. Native grids virtualize rows.
    if rows <= 60 and cols <= 12 and _fl_render_html_table(data, hide_index=hide_index):
        return None

    native_kwargs = dict(kwargs)
    if hide_index:
        native_kwargs["hide_index"] = True
    return _FL_ORIGINAL_DATAFRAME(data, *args, **native_kwargs)

def _fl_table(data=None, *args, **kwargs):
    try:
        frame = data.data if isinstance(data, _PandasStyler) else data
        rows, cols = frame.shape if isinstance(frame, pd.DataFrame) else (0, 0)
    except Exception:
        rows, cols = (0, 0)
    if rows <= 60 and cols <= 12 and _fl_render_html_table(data, hide_index=False):
        return None
    return _FL_ORIGINAL_TABLE(data, *args, **kwargs)

st.plotly_chart = _fl_plotly_chart
st.dataframe = _fl_dataframe
st.table = _fl_table

# Editable grids: call Streamlit's native DeltaGenerator method directly.
# Do not pass `theme`: st.data_editor does not expose a theme parameter.
# Adapt width arguments across Streamlit versions to avoid TypeError after
# upgrades (older versions use use_container_width; newer versions use width).
def fl_data_editor(data=None, *args, **kwargs):
    # Use Streamlit's public API. Never monkey-patch st.data_editor and never
    # inject a theme argument: supported Streamlit versions do not expose it.
    native_editor = st.data_editor
    kwargs.pop("theme", None)

    try:
        import inspect
        params = inspect.signature(native_editor).parameters
    except (TypeError, ValueError):
        params = {}

    # Streamlit versions differ: older versions use use_container_width,
    # newer versions use width="stretch".
    if "use_container_width" in kwargs and params:
        fill = kwargs.pop("use_container_width")
        if "use_container_width" not in params and "width" in params:
            kwargs.setdefault("width", "stretch" if fill else "content")

    # Drop only arguments unsupported by the installed Streamlit version.
    if params:
        accepts_extra = any(
            parameter.kind == inspect.Parameter.VAR_KEYWORD
            for parameter in params.values()
        )
        if not accepts_extra:
            kwargs = {key: value for key, value in kwargs.items() if key in params}

    return native_editor(data, *args, **kwargs)

st.markdown("""
<style>
/* Compact, readable replacement date selector (native selectboxes; no portal calendar). */
.nav-current {display:flex;flex-direction:column;gap:4px;padding:10px 12px;margin:8px 0 12px;border:1px solid rgba(120,170,230,.28);border-radius:12px;background:linear-gradient(135deg,rgba(28,55,91,.78),rgba(13,29,52,.9));}
.nav-current span {font-size:10px;letter-spacing:.12em;color:#91acd0;font-weight:800;}
.nav-current strong {font-size:12px;line-height:1.45;color:#f2f7ff;overflow-wrap:anywhere;}
.nav-current-dot {width:7px;height:7px;border-radius:50%;background:#42d7a1;box-shadow:0 0 10px rgba(66,215,161,.8);}
.fl-date-label { color:#EAF3FF !important; font-weight:700; font-size:.88rem; margin:0 0 .35rem 0; letter-spacing:.01em; }
.stApp [data-testid="stSelectbox"] [data-baseweb="select"] > div { min-height:42px !important; border-radius:10px !important; }
.stApp [data-testid="stSelectbox"] [data-baseweb="select"] span,
.stApp [data-testid="stSelectbox"] [data-baseweb="select"] div { color:#F4F8FF !important; -webkit-text-fill-color:#F4F8FF !important; }
.stApp [data-baseweb="popover"] [role="option"] { color:#F4F8FF !important; -webkit-text-fill-color:#F4F8FF !important; }
@import url('https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"] {font-family:'Be Vietnam Pro',sans-serif;}
.stApp {background:#F3F6FA;}
[data-testid="stSidebar"] {background:#0B1728;}
[data-testid="stSidebar"] * {color:#F4F8FC;}
[data-testid="stSidebar"] [data-testid="stButton"] > button {
  width:100%; min-height:42px; border-radius:12px; text-align:left;
  justify-content:flex-start; padding:8px 13px; margin:2px 0;
  background:#17263B; border:1px solid #344760; color:#F4F8FC;
  font-weight:600; transition:all .15s ease;
}
[data-testid="stSidebar"] [data-testid="stButton"] > button:hover {
  background:#243A56; border-color:#D7B56D; color:#FFFFFF;
}
[data-testid="stSidebar"] [data-testid="stButton"] > button[kind="primary"],
[data-testid="stSidebar"] [data-testid="stButton"] > button[data-testid="baseButton-primary"] {
  background:linear-gradient(110deg,#F0DDA7,#D5B16A); color:#10223D;
  border-color:#F4E6BE; font-weight:800;
}
[data-testid="stSidebar"] [data-testid="stButton"] > button[kind="primary"] p,
[data-testid="stSidebar"] [data-testid="stButton"] > button[data-testid="baseButton-primary"] p {color:#10223D;}
.nav-kicker {font-size:10px;letter-spacing:2px;color:#AFC2D8;font-weight:800;margin:15px 0 7px;}
.page-guide {background:#FFFFFF;border:1px solid #E2EAF2;border-left:4px solid #D5B16A;border-radius:13px;padding:13px 16px;margin:8px 0 18px;}
.page-guide strong {color:#173B59;}
.page-guide .guide-label {font-size:11px;font-weight:800;letter-spacing:.6px;color:#718096;text-transform:uppercase;margin-bottom:3px;}
.profile-code {background:#FFF8E5;border:1px solid #E8D39D;border-radius:14px;padding:14px 16px;}
[data-testid="stMetric"] {
 background:white;border:1px solid #E5ECF3;padding:16px 18px;border-radius:16px;
 box-shadow:0 4px 14px rgba(16,34,61,.04);
}
[data-testid="stMetricLabel"] {color:#64748B;font-weight:600;}
[data-testid="stMetricValue"] {color:#153B5B;font-weight:800;}
.hero {
 background:linear-gradient(115deg,#10223D 0%,#174D70 58%,#16877F 100%);
 border-radius:22px;padding:25px 29px;color:white;margin-bottom:22px;
}
.hero h1 {color:white;font-size:32px;font-weight:800;margin:0;}
.hero p {color:#D8E9F1;font-size:14px;margin:6px 0 0;}
.section-head {color:#142B46;font-size:25px;font-weight:800;margin:3px 0 5px;}
.section-desc {color:#718096;font-size:14px;margin-bottom:18px;}
div[data-testid="stForm"] {background:white;border:1px solid #E5ECF4;border-radius:15px;padding:16px;}
.stButton>button {border-radius:10px;font-weight:700;}
div[data-testid="stDataFrame"] {border-radius:13px;overflow:hidden;}
hr {border-color:#E4EAF1;}

/* NEO FUTURE FINTECH THEME */
.stApp {background:radial-gradient(circle at 8% 0%,#182b58 0%,#0b1228 42%,#070d1c 100%); color:#eaf3ff;}
[data-testid="stHeader"] {background:rgba(7,13,28,.88);}
[data-testid="stSidebar"] {background:linear-gradient(180deg,#111b3a 0%,#0b1228 100%);border-right:1px solid #273c70;}
[data-testid="stSidebar"] * {color:#eaf3ff;}
[data-testid="stSidebar"] [data-testid="stButton"] > button {background:linear-gradient(120deg,#18284d,#121e3c);border:1px solid #344c82;color:#eaf3ff;box-shadow:0 5px 18px rgba(0,0,0,.18);}
[data-testid="stSidebar"] [data-testid="stButton"] > button:hover {background:linear-gradient(120deg,#263c78,#183e62);border-color:#54d9ff;box-shadow:0 0 16px rgba(63,193,255,.2);}
[data-testid="stSidebar"] [data-testid="stButton"] > button[kind="primary"], [data-testid="stSidebar"] [data-testid="stButton"] > button[data-testid="baseButton-primary"] {background:linear-gradient(110deg,#8c4dff,#347bff);border-color:#9b83ff;color:#fff;}
[data-testid="stMetric"] {background:linear-gradient(145deg,rgba(26,43,82,.96),rgba(14,25,52,.96));border:1px solid #344d83;border-radius:17px;box-shadow:0 10px 28px rgba(0,0,0,.24),inset 0 1px rgba(255,255,255,.04);}
[data-testid="stMetricLabel"], [data-testid="stMetricValue"] {color:#edf6ff;}
.hero {background:linear-gradient(115deg,#171d48 0%,#263b80 48%,#087f9a 100%);border:1px solid #5966bb;box-shadow:0 12px 35px rgba(35,104,255,.18);}
.page-guide {background:linear-gradient(120deg,rgba(25,43,82,.96),rgba(15,33,64,.96));border:1px solid #3a548b;border-left:4px solid #48d9ff;color:#eaf3ff;}
.page-guide strong,.section-head {color:#f1f7ff;}
.page-guide .guide-label,.section-desc,.nav-kicker {color:#8fb8e9;}
input,textarea,[data-baseweb="select"]>div {background-color:#101d3a!important;color:#eef6ff!important;border-color:#354d80!important;}
[data-testid="stForm"], [data-testid="stExpander"] {background:rgba(16,29,58,.72);border:1px solid #304779;border-radius:16px;}
[data-testid="stDataFrame"] {border:1px solid #304779;border-radius:14px;}
.stButton>button {border:1px solid #4262a0;}
[data-testid="stAlert"] {border-radius:13px;}
.neon-card {background:linear-gradient(145deg,rgba(30,47,91,.94),rgba(12,25,53,.96));border:1px solid #3d5a96;border-radius:18px;padding:16px 18px;box-shadow:0 12px 30px rgba(0,0,0,.22),inset 0 1px rgba(255,255,255,.05);}
.neon-kicker {color:#77dfff;font-size:11px;font-weight:800;letter-spacing:1.4px;text-transform:uppercase;}
.neon-value {font-size:27px;font-weight:800;color:#fff;}
.neon-glow {text-shadow:0 0 18px rgba(77,206,255,.5);}


/* PROFILE ACCESS - HIGH CONTRAST + FINANCIAL MOTION */
.profile-access-hero{position:relative;overflow:hidden;isolation:isolate;min-height:220px;padding:30px 34px;margin:8px 0 26px;border-radius:24px;border:1px solid rgba(123,151,255,.62);background:linear-gradient(112deg,#101b43 0%,#1d3470 48%,#087f91 100%);box-shadow:0 18px 55px rgba(0,0,0,.28),0 0 35px rgba(50,160,255,.12)}
.profile-access-hero:before{content:"";position:absolute;inset:-40%;background:repeating-linear-gradient(115deg,transparent 0 38px,rgba(255,255,255,.035) 39px 40px);transform:translateX(-18%);animation:marketSweep 15s linear infinite;z-index:-1}
.profile-access-hero:after{content:"";position:absolute;width:380px;height:380px;right:-75px;top:-205px;border:1px solid rgba(118,232,255,.28);border-radius:50%;box-shadow:0 0 0 24px rgba(118,232,255,.035),0 0 0 52px rgba(118,232,255,.025);animation:orbitPulse 5s ease-in-out infinite}
.profile-access-hero h1{color:#fff!important;font-size:clamp(30px,3.3vw,43px)!important;font-weight:800!important;letter-spacing:-1px;margin:0 0 8px!important;text-shadow:0 4px 22px rgba(0,0,0,.25)}
.profile-access-hero .eyebrow{color:#a9f0ff;font-size:11px;letter-spacing:2.2px;font-weight:800;margin-bottom:12px}
.profile-access-hero .lead{color:#f0f7ff!important;font-size:15px;line-height:1.7;max-width:690px;margin:0}
.profile-access-hero .hero-bottom{display:flex;gap:9px;flex-wrap:wrap;margin-top:20px}
.profile-access-hero .hero-pill{border:1px solid rgba(213,236,255,.3);background:rgba(7,18,47,.28);color:#f3f8ff;padding:7px 11px;border-radius:999px;font-size:11px;font-weight:700;backdrop-filter:blur(8px)}
.profile-access-hero .sparkline{position:absolute;right:35px;bottom:24px;width:220px;height:74px;opacity:.9}.profile-access-hero .sparkline svg{width:100%;height:100%;overflow:visible}
.profile-access-hero .sparkline path{fill:none;stroke:#7df4e3;stroke-width:3;stroke-linecap:round;stroke-dasharray:420;stroke-dashoffset:420;animation:drawTrend 3.5s ease forwards,trendGlow 2.8s ease-in-out 3.5s infinite alternate}
.profile-access-hero .coin{position:absolute;border-radius:50%;display:grid;place-items:center;font-weight:900;color:#fff4c8;border:1px solid rgba(255,230,153,.75);background:linear-gradient(145deg,rgba(255,216,105,.28),rgba(171,111,24,.12));box-shadow:inset 0 0 12px rgba(255,232,157,.2),0 0 22px rgba(255,210,90,.14)}
.profile-access-hero .coin.one{width:43px;height:43px;right:26%;top:24px;animation:floatCoin 5s ease-in-out infinite}.profile-access-hero .coin.two{width:29px;height:29px;right:17%;top:92px;font-size:12px;animation:floatCoin 6s ease-in-out -2s infinite}.profile-access-hero .coin.three{width:22px;height:22px;right:34%;top:112px;font-size:10px;animation:floatCoin 4.5s ease-in-out -1s infinite}
@keyframes marketSweep{to{transform:translateX(18%)}}@keyframes orbitPulse{0%,100%{transform:scale(.96);opacity:.55}50%{transform:scale(1.04);opacity:1}}@keyframes floatCoin{0%,100%{transform:translateY(0) rotate(-8deg)}50%{transform:translateY(-13px) rotate(9deg)}}@keyframes drawTrend{to{stroke-dashoffset:0}}@keyframes trendGlow{from{filter:drop-shadow(0 0 2px #7df4e3)}to{filter:drop-shadow(0 0 9px #7df4e3)}}
@media(prefers-reduced-motion:reduce){.profile-access-hero:before,.profile-access-hero:after,.profile-access-hero .coin,.profile-access-hero .sparkline path{animation:none!important}}
.st-key-profile_access_layout{position:relative}.st-key-profile_access_layout h3{color:#f4f8ff!important;font-weight:800!important}.st-key-profile_access_layout p,.st-key-profile_access_layout li{color:#e5efff!important}
.st-key-profile_access_layout [data-testid="stCaptionContainer"] p{color:#c5d5ef!important;opacity:1!important}.st-key-profile_access_layout [data-testid="stRadio"] label,.st-key-profile_access_layout [data-testid="stRadio"] p,.st-key-profile_access_layout [data-testid="stWidgetLabel"] p{color:#f3f7ff!important;opacity:1!important}
.st-key-profile_access_layout [data-testid="stForm"]{background:linear-gradient(145deg,rgba(24,40,78,.98),rgba(12,24,51,.98))!important;border:1px solid #49669e!important;border-radius:19px!important;box-shadow:0 16px 38px rgba(0,0,0,.24),inset 0 1px rgba(255,255,255,.05);padding:22px!important}
.st-key-profile_access_layout [data-testid="stTextInput"] label,.st-key-profile_access_layout [data-testid="stTextInput"] label p{color:#f3f7ff!important;font-weight:700!important;opacity:1!important}.st-key-profile_access_layout input{background:#0b1732!important;color:#fff!important;border:1px solid #5874aa!important}.st-key-profile_access_layout input::placeholder{color:#9eb0d0!important;opacity:1!important}
.st-key-profile_access_layout [data-testid="stFormSubmitButton"] button{background:linear-gradient(105deg,#7656ef,#287fe8)!important;color:white!important;border:1px solid #9d91ff!important;border-radius:12px!important;min-height:46px!important;box-shadow:0 7px 22px rgba(83,102,255,.24);transition:transform .2s,box-shadow .2s}.st-key-profile_access_layout [data-testid="stFormSubmitButton"] button:hover{transform:translateY(-2px);box-shadow:0 10px 28px rgba(83,150,255,.4)}
.st-key-profile_access_layout [data-testid="stRadio"] [role="radiogroup"]{gap:12px}
.profile-intro-card{background:linear-gradient(145deg,rgba(24,42,82,.84),rgba(11,24,52,.9));border:1px solid #3d578b;border-radius:18px;padding:20px 22px;margin:2px 0 14px;box-shadow:0 12px 30px rgba(0,0,0,.18)}.profile-intro-card h3{margin:0 0 12px;color:#fff;font-size:21px}.profile-intro-card .intro-item{display:flex;align-items:flex-start;gap:10px;color:#e8f2ff;margin:10px 0;font-size:14px;line-height:1.55}.profile-intro-card .intro-icon{width:27px;height:27px;flex:0 0 27px;display:grid;place-items:center;border-radius:9px;background:rgba(78,151,255,.16);border:1px solid rgba(116,184,255,.25)}
.profile-info-note{background:rgba(39,117,177,.16);border:1px solid rgba(103,184,255,.38);border-radius:13px;padding:13px 15px;color:#e8f4ff;font-size:13px;line-height:1.6;margin:12px 0}.profile-small-note{color:#c5d5ef;font-size:12px;line-height:1.65;margin-top:11px}
@media(max-width:800px){.profile-access-hero{padding:24px 21px;min-height:235px}.profile-access-hero .sparkline{right:14px;bottom:12px;width:145px;opacity:.5}.profile-access-hero .coin.one{right:18%;top:20px}.profile-access-hero .coin.two{right:9%;top:88px}}


/* =========================================================
   FINLIFE — GLOBAL CONTRAST & CONSISTENT UI PATCH
   ========================================================= */
:root {
  --fl-bg: #080f20;
  --fl-panel: #111d38;
  --fl-panel-2: #152545;
  --fl-border: #344b78;
  --fl-text: #f3f7ff;
  --fl-muted: #b7c7e2;
  --fl-cyan: #69dcff;
  --fl-blue: #4c8dff;
  --fl-violet: #8b68ff;
  --fl-amber: #e8bd70;
}
html, body, [class*="css"], [data-testid="stAppViewContainer"] {
  color: var(--fl-text) !important;
}
.stApp {
  background:
    radial-gradient(ellipse at 8% 5%, rgba(42,77,153,.34), transparent 42%),
    radial-gradient(ellipse at 92% 16%, rgba(0,139,161,.20), transparent 36%),
    linear-gradient(145deg,#080f20 0%,#0b1530 54%,#091326 100%) !important;
  color: var(--fl-text) !important;
}
/* Subtle financial data-stream motion behind every page */
.stApp::before {
  content:"";
  position:fixed;
  inset:0;
  z-index:0;
  pointer-events:none;
  opacity:.25;
  background-image:
    radial-gradient(circle at 12% 22%, rgba(105,220,255,.75) 0 1px, transparent 2px),
    radial-gradient(circle at 78% 32%, rgba(232,189,112,.55) 0 1px, transparent 2px),
    radial-gradient(circle at 56% 82%, rgba(105,220,255,.55) 0 1px, transparent 2px),
    repeating-linear-gradient(115deg, transparent 0 72px, rgba(120,166,235,.045) 73px 74px);
  background-size: 420px 420px, 560px 560px, 490px 490px, auto;
  animation: flMarketDrift 34s linear infinite;
}
@keyframes flMarketDrift {
  from { background-position: 0 0, 0 0, 0 0, 0 0; }
  to { background-position: 90px -65px, -80px 75px, 60px 100px, 0 0; }
}
/* Rich ambient motion: aurora ribbons, floating light orbs and twinkling stars */
.stApp::after {
  content:"";
  position:fixed;
  inset:-18%;
  z-index:0;
  pointer-events:none;
  opacity:.58;
  background:
    radial-gradient(ellipse 34% 25% at 12% 28%, rgba(44,126,255,.19), transparent 72%),
    radial-gradient(ellipse 28% 34% at 78% 22%, rgba(0,220,205,.16), transparent 72%),
    radial-gradient(ellipse 30% 28% at 62% 82%, rgba(132,83,255,.15), transparent 72%),
    radial-gradient(circle at 18% 70%, rgba(119,226,255,.65) 0 1px, transparent 2px),
    radial-gradient(circle at 42% 18%, rgba(255,218,140,.65) 0 1px, transparent 2px),
    radial-gradient(circle at 72% 62%, rgba(119,226,255,.7) 0 1px, transparent 2px),
    radial-gradient(circle at 88% 38%, rgba(255,218,140,.55) 0 1px, transparent 2px);
  background-size: 145% 145%, 150% 150%, 155% 155%, 230px 230px, 310px 310px, 270px 270px, 360px 360px;
  filter:saturate(1.15);
  animation:flAuroraFloat 24s ease-in-out infinite alternate, flStarDrift 48s linear infinite;
}
@keyframes flAuroraFloat {
  0% { transform:translate3d(-2%,1%,0) scale(1); filter:hue-rotate(0deg) saturate(1.05); }
  50% { transform:translate3d(2%,-1.5%,0) scale(1.045); filter:hue-rotate(14deg) saturate(1.25); }
  100% { transform:translate3d(-1%,2%,0) scale(1.02); filter:hue-rotate(-10deg) saturate(1.15); }
}
@keyframes flStarDrift {
  from { background-position:0 0,0 0,0 0,0 0,0 0,0 0,0 0; }
  to { background-position:0 0,0 0,0 0,130px -90px,-110px 120px,90px 150px,-140px -100px; }
}
/* Slow luminous sweep across the page, kept subtle behind content */
.stApp [data-testid="stAppViewContainer"]::before {
  content:"";
  position:fixed;
  inset:0;
  z-index:0;
  pointer-events:none;
  opacity:.12;
  background:linear-gradient(112deg,transparent 0%,rgba(105,220,255,.12) 42%,rgba(141,111,255,.10) 50%,transparent 62%);
  transform:translateX(-110%);
  animation:flLightSweep 18s ease-in-out infinite;
}
@keyframes flLightSweep {
  0%,18% { transform:translateX(-110%); }
  72%,100% { transform:translateX(110%); }
}
.profile-access-hero {
  background-size:200% 200% !important;
  animation:flHeroGradient 14s ease-in-out infinite alternate, flPageIn .75s ease both;
}
@keyframes flHeroGradient {
  0% { background-position:0% 45%; }
  100% { background-position:100% 55%; }
}
.profile-access-hero .hero-pill {transition:transform .25s ease,background .25s ease,border-color .25s ease;}
.profile-access-hero .hero-pill:hover {transform:translateY(-3px);background:rgba(45,117,180,.38);border-color:rgba(125,244,227,.7);}
@media (prefers-reduced-motion: reduce) {
  .stApp::before, .stApp::after, [data-testid="stAppViewContainer"]::before, .profile-access-hero { animation:none !important; }
  *, *::before, *::after { scroll-behavior:auto !important; }
}
/* Keep Streamlit content above the decorative background */
[data-testid="stAppViewContainer"] > .main,
[data-testid="stMain"], [data-testid="stSidebar"] {
  position:relative;
  z-index:1;
}
/* Global headings and prose: no low-contrast inherited navy/grey text */
.stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5,
.stApp [data-testid="stMarkdownContainer"] h1,
.stApp [data-testid="stMarkdownContainer"] h2,
.stApp [data-testid="stMarkdownContainer"] h3,
.stApp [data-testid="stMarkdownContainer"] h4 {
  color:#f4f7ff !important;
  font-weight:750 !important;
}
.stApp p, .stApp li, .stApp label,
.stApp [data-testid="stMarkdownContainer"] p,
.stApp [data-testid="stWidgetLabel"] p,
.stApp [data-testid="stCaptionContainer"] p {
  color:#e1eaff !important;
  opacity:1 !important;
}
.stApp [data-testid="stCaptionContainer"] p,
.stApp small, .stApp .section-desc {
  color:#b7c7e2 !important;
  opacity:1 !important;
}
.stApp a { color:#83dfff !important; }
.stApp hr { border-color:#34496f !important; }
/* Forms, expanders, cards, containers */
.stApp [data-testid="stForm"],
.stApp [data-testid="stExpander"],
.stApp [data-testid="stPopover"],
.stApp [data-testid="stVerticalBlockBorderWrapper"] > div {
  background:linear-gradient(145deg,rgba(19,34,65,.96),rgba(12,24,48,.97)) !important;
  border-color:#344b78 !important;
  color:#f3f7ff !important;
}
.stApp [data-testid="stExpander"] summary,
.stApp [data-testid="stExpander"] summary p,
.stApp [data-testid="stExpander"] summary span {
  color:#f4f7ff !important;
  opacity:1 !important;
  font-weight:700 !important;
}
/* Inputs/selects: readable text on dark controls */
.stApp input, .stApp textarea,
.stApp [data-baseweb="select"] > div,
.stApp [data-baseweb="input"] > div,
.stApp [data-baseweb="textarea"] > div {
  background:#101d3a !important;
  color:#f6f9ff !important;
  border-color:#49628f !important;
}
.stApp input::placeholder, .stApp textarea::placeholder {
  color:#9fb2d4 !important;
  opacity:1 !important;
}
.stApp [data-baseweb="select"] *, .stApp [role="listbox"] *,
.stApp [role="option"] {
  color:#f3f7ff !important;
}
.stApp [data-baseweb="popover"] [role="listbox"] {
  background:#142443 !important;
  border:1px solid #49628f !important;
}
/* Buttons use one restrained blue-violet primary, no washed-out white buttons */
.stApp .stButton > button,
.stApp [data-testid="stFormSubmitButton"] button,
.stApp [data-testid="stDownloadButton"] button {
  background:linear-gradient(110deg,#263e70,#1a315b) !important;
  color:#f5f8ff !important;
  border:1px solid #49669d !important;
  border-radius:11px !important;
  font-weight:700 !important;
  min-height:40px;
  transition:transform .18s ease, box-shadow .18s ease, border-color .18s ease;
}
.stApp .stButton > button:hover,
.stApp [data-testid="stFormSubmitButton"] button:hover {
  border-color:#70dfff !important;
  box-shadow:0 7px 20px rgba(40,135,255,.20);
  transform:translateY(-1px);
}
.stApp button[kind="primary"],
.stApp [data-testid="baseButton-primary"],
.stApp [data-testid="stFormSubmitButton"] button[kind="primary"] {
  background:linear-gradient(105deg,#7655ed,#287fe8) !important;
  color:#fff !important;
  border-color:#9c8cff !important;
}
/* Sidebar labels, expander titles, and active navigation */
[data-testid="stSidebar"] {
  background:linear-gradient(180deg,#111d3b 0%,#0a1429 100%) !important;
  border-right:1px solid #2e4675 !important;
}
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] span,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] summary,
[data-testid="stSidebar"] summary p {
  color:#eaf2ff !important;
  opacity:1 !important;
}
[data-testid="stSidebar"] [data-testid="stExpander"] {
  background:#101e3b !important;
  border:1px solid #415b8e !important;
  border-radius:12px !important;
  margin:8px 0 !important;
}
[data-testid="stSidebar"] [data-testid="stExpander"] summary {
  background:#142443 !important;
  color:#f5f8ff !important;
  border-radius:10px !important;
}
[data-testid="stSidebar"] [data-testid="stExpander"] summary:hover {
  background:#1b3158 !important;
}
/* Alerts: replace loud pale-yellow blocks with a restrained dark status system */
.stApp [data-testid="stAlert"] {
  border-radius:13px !important;
  border:1px solid #425a83 !important;
  background:#142442 !important;
  color:#f2f6ff !important;
}
.stApp [data-testid="stAlert"] p,
.stApp [data-testid="stAlert"] span {
  color:#f2f6ff !important;
  opacity:1 !important;
}
.stApp [data-testid="stAlert"][kind="warning"],
.stApp [data-testid="stAlert"][data-testid*="warning"] {
  background:#332a19 !important;
  border-color:#8b6a35 !important;
}
.stApp [data-testid="stAlert"][kind="warning"] p,
.stApp [data-testid="stAlert"][kind="warning"] span {
  color:#ffe8b5 !important;
}
.stApp [data-testid="stAlert"][kind="success"] {
  background:#102f2c !important;
  border-color:#287d70 !important;
}
.stApp [data-testid="stAlert"][kind="error"] {
  background:#351d2a !important;
  border-color:#94506a !important;
}
/* Metrics and tables */
.stApp [data-testid="stMetric"] {
  background:linear-gradient(145deg,#17294c,#101e39) !important;
  border:1px solid #3b5687 !important;
  border-radius:15px !important;
  box-shadow:0 8px 24px rgba(0,0,0,.16) !important;
}
.stApp [data-testid="stMetricLabel"],
.stApp [data-testid="stMetricValue"],
.stApp [data-testid="stMetricDelta"] {
  color:#f4f7ff !important;
}
.stApp [data-testid="stDataFrame"],
.stApp [data-testid="stTable"] {
  background:#101d38 !important;
  border:1px solid #3b5687 !important;
  border-radius:12px !important;
  color:#f3f7ff !important;
}
.stApp [data-testid="stDataFrame"] * {
  color:#eaf2ff !important;
}
/* Reusable dashboard chips/cards */
.neon-chip {
  display:inline-flex;
  align-items:center;
  border:1px solid rgba(118,178,255,.38);
  background:rgba(18,43,82,.72);
  color:#eaf5ff !important;
  padding:7px 11px;
  border-radius:999px;
  font-size:11px;
  font-weight:700;
}
.neon-card {
  background:linear-gradient(145deg,rgba(24,42,82,.97),rgba(12,24,49,.98)) !important;
  border:1px solid #405b91 !important;
  border-radius:17px;
  box-shadow:0 12px 28px rgba(0,0,0,.20);
}
.profile-intro-card, .profile-info-note {
  color:#eef5ff !important;
}
.profile-intro-card b, .profile-intro-card strong,
.profile-info-note b, .profile-info-note strong {
  color:#ffffff !important;
}
/* Dashboard motion: gentle rise-in, avoid flashing */
.neon-card { animation:flCardEnter .55s ease both; }
@keyframes flCardEnter {
  from { opacity:.65; transform:translateY(8px); }
  to { opacity:1; transform:translateY(0); }
}
/* Profile form section headings */
.stApp [data-testid="stForm"] h1,
.stApp [data-testid="stForm"] h2,
.stApp [data-testid="stForm"] h3,
.stApp [data-testid="stForm"] h4,
.stApp [data-testid="stForm"] [data-testid="stMarkdownContainer"] h4 {
  color:#f3f7ff !important;
}
/* Chat assistant text */
.stApp [data-testid="stChatMessage"],
.stApp [data-testid="stChatMessage"] p,
.stApp [data-testid="stChatMessage"] span {
  color:#f0f5ff !important;
}


/* =========================================================
   FINLIFE — ALERT / MESSAGE CONTRAST HOTFIX
   Streamlit st.info / st.warning / st.success / st.error
   ========================================================= */

/* Streamlit 1.5x+ alert wrappers: force every layer to dark surfaces */
.stApp [data-testid="stAlert"],
.stApp [data-testid="stAlert"] > div,
.stApp [data-testid="stAlert"] [role="alert"],
.stApp [data-testid="stAlert"] [data-baseweb="notification"],
.stApp [role="alert"],
.stApp [data-baseweb="notification"] {
  background:#142442 !important;
  background-color:#142442 !important;
  border:1px solid #46618f !important;
  border-radius:12px !important;
  color:#f7faff !important;
  -webkit-text-fill-color:#f7faff !important;
  opacity:1 !important;
}

/* Prevent pale inherited backgrounds and faint text inside alerts */
.stApp [data-testid="stAlert"] *,
.stApp [data-testid="stAlert"] p,
.stApp [data-testid="stAlert"] span,
.stApp [data-testid="stAlert"] div,
.stApp [data-testid="stAlert"] [data-testid="stMarkdownContainer"] *,
.stApp [role="alert"] *,
.stApp [data-baseweb="notification"] * {
  color:#f7faff !important;
  -webkit-text-fill-color:#f7faff !important;
  opacity:1 !important;
  text-shadow:none !important;
}
.stApp [data-testid="stAlert"] svg,
.stApp [role="alert"] svg {
  color:#9bdcff !important;
  fill:currentColor !important;
}

/* Warning: restrained amber surface with readable warm-white text */
.stApp [data-testid="stAlert"]:has(svg[ data-testid*="warning"]),
.stApp [data-testid="stAlert"]:has([data-testid*="warning"]),
.stApp [data-testid="stAlert"][kind="warning"],
.stApp [role="alert"]:has(svg[aria-label*="warning"]) {
  background:#382d19 !important;
  background-color:#382d19 !important;
  border-color:#9a7539 !important;
}
.stApp [data-testid="stAlert"]:has(svg[ data-testid*="warning"]) *,
.stApp [data-testid="stAlert"]:has([data-testid*="warning"]) *,
.stApp [data-testid="stAlert"][kind="warning"] *,
.stApp [role="alert"]:has(svg[aria-label*="warning"]) * {
  color:#fff0c9 !important;
  -webkit-text-fill-color:#fff0c9 !important;
}

/* Success: deep teal */
.stApp [data-testid="stAlert"]:has(svg[aria-label*="success"]),
.stApp [data-testid="stAlert"][kind="success"],
.stApp [role="alert"]:has(svg[aria-label*="success"]) {
  background:#12342f !important;
  background-color:#12342f !important;
  border-color:#328879 !important;
}
.stApp [data-testid="stAlert"]:has(svg[aria-label*="success"]) *,
.stApp [data-testid="stAlert"][kind="success"] *,
.stApp [role="alert"]:has(svg[aria-label*="success"]) * {
  color:#d8fff2 !important;
  -webkit-text-fill-color:#d8fff2 !important;
}

/* Error: deep burgundy */
.stApp [data-testid="stAlert"]:has(svg[aria-label*="error"]),
.stApp [data-testid="stAlert"][kind="error"],
.stApp [role="alert"]:has(svg[aria-label*="error"]) {
  background:#3a202b !important;
  background-color:#3a202b !important;
  border-color:#a65370 !important;
}
.stApp [data-testid="stAlert"]:has(svg[aria-label*="error"]) *,
.stApp [data-testid="stAlert"][kind="error"] *,
.stApp [role="alert"]:has(svg[aria-label*="error"]) * {
  color:#ffe8ef !important;
  -webkit-text-fill-color:#ffe8ef !important;
}

/* Info: blue */
.stApp [data-testid="stAlert"]:has(svg[aria-label*="info"]),
.stApp [data-testid="stAlert"][kind="info"],
.stApp [role="alert"]:has(svg[aria-label*="info"]) {
  background:#142e4c !important;
  background-color:#142e4c !important;
  border-color:#3979a9 !important;
}

/* Keep code/message panels consistent; profile access code itself remains legible */
.stApp .profile-code,
.stApp [data-testid="stCode"],
.stApp [data-testid="stCode"] > div {
  background:#132340 !important;
  border:1px solid #49658f !important;
  color:#f5f8ff !important;
}
.stApp .profile-code *,
.stApp [data-testid="stCode"] *,
.stApp pre, .stApp code {
  color:#f5f8ff !important;
  -webkit-text-fill-color:#f5f8ff !important;
}

/* Replace remaining light guide panels with dark cards */
.stApp .page-guide,
.stApp .profile-intro-card,
.stApp .profile-info-note {
  background:#142442 !important;
  border:1px solid #405b89 !important;
  border-left:4px solid #58c9ed !important;
  color:#edf5ff !important;
}
.stApp .page-guide *,
.stApp .profile-intro-card *,
.stApp .profile-info-note * {
  color:#edf5ff !important;
  -webkit-text-fill-color:#edf5ff !important;
}

/* Ensure no translucent inherited text on cards */
.stApp [data-testid="stAlert"] p,
.stApp [data-testid="stAlert"] [data-testid="stMarkdownContainer"] p {
  font-size:14px !important;
  line-height:1.55 !important;
  font-weight:500 !important;
}


/* =========================================================
   FINLIFE — FULL APP READABILITY + SAFE MOTION LAYER
   Targets Streamlit + BaseWeb controls (inputs, date, uploader,
   selectbox, number_input, alerts, tables, sidebar, chat).
   ========================================================= */
:root {
  color-scheme: dark;
  --fl-bg:#081326;
  --fl-surface:#111f3b;
  --fl-surface-2:#17294a;
  --fl-border:#405b88;
  --fl-text:#f4f7ff;
  --fl-muted:#c0cee5;
  --fl-cyan:#69d8f5;
  --fl-blue:#4d8df2;
  --fl-amber:#f0c77c;
}
html, body, [data-testid="stAppViewContainer"], .stApp {
  background:#081326 !important;
  color:var(--fl-text) !important;
  font-family:'Be Vietnam Pro',sans-serif !important;
}
.stApp {
  background:
    radial-gradient(ellipse at 5% 0%,rgba(47,83,158,.28),transparent 42%),
    radial-gradient(ellipse at 95% 8%,rgba(0,139,158,.16),transparent 35%),
    linear-gradient(145deg,#081326 0%,#0b1730 55%,#09172a 100%) !important;
  isolation:isolate;
}
/* Ambient financial motion: slow lines + tiny data points, behind all content */
.stApp::before {
  content:"";
  position:fixed;
  inset:-12%;
  z-index:-1;
  pointer-events:none;
  opacity:.24;
  background-image:
    radial-gradient(circle,rgba(102,218,255,.78) 0 1.4px,transparent 2.5px),
    radial-gradient(circle,rgba(240,199,124,.58) 0 1.2px,transparent 2.4px),
    repeating-linear-gradient(118deg,transparent 0 86px,rgba(130,174,235,.055) 87px 88px);
  background-size:360px 320px,520px 440px,auto;
  background-position:0 0,120px 80px,0 0;
  animation:flDataFlow 48s linear infinite;
}
@keyframes flDataFlow {
  0% { background-position:0 0,120px 80px,0 0; }
  100% { background-position:160px -110px,-90px 150px,0 0; }
}
@media (prefers-reduced-motion:reduce) {
  .stApp::before { animation:none !important; }
  .stApp *, .stApp *::before, .stApp *::after {
    animation-duration:.01ms !important;
    animation-iteration-count:1 !important;
    transition-duration:.01ms !important;
  }
}

/* Typography: all common text inherits a high-contrast foreground */
.stApp, .stApp p, .stApp li, .stApp label, .stApp span,
.stApp div, .stApp [data-testid="stMarkdownContainer"],
.stApp [data-testid="stWidgetLabel"],
.stApp [data-testid="stCaptionContainer"] {
  color:var(--fl-text);
}
.stApp h1,.stApp h2,.stApp h3,.stApp h4,.stApp h5,.stApp h6,
.stApp [data-testid="stMarkdownContainer"] h1,
.stApp [data-testid="stMarkdownContainer"] h2,
.stApp [data-testid="stMarkdownContainer"] h3,
.stApp [data-testid="stMarkdownContainer"] h4 {
  color:#f7f9ff !important;
  -webkit-text-fill-color:#f7f9ff !important;
  font-weight:750 !important;
}
.stApp p,.stApp li,.stApp label,
.stApp [data-testid="stWidgetLabel"] *,
.stApp [data-testid="stMarkdownContainer"] p,
.stApp [data-testid="stMarkdownContainer"] li {
  color:#eaf1ff !important;
  -webkit-text-fill-color:#eaf1ff !important;
  opacity:1 !important;
}
.stApp [data-testid="stCaptionContainer"] *,
.stApp small,.stApp .stCaption {
  color:#c0cee5 !important;
  -webkit-text-fill-color:#c0cee5 !important;
  opacity:1 !important;
}
.stApp a { color:#8cddff !important; }
.stApp hr { border-color:#354d77 !important; }

/* Every standard input: dark field and bright entered text */
.stApp input,
.stApp textarea,
.stApp [data-baseweb="input"] input,
.stApp [data-baseweb="textarea"] textarea,
.stApp [data-testid="stTextInput"] input,
.stApp [data-testid="stNumberInput"] input,
.stApp [data-testid="stDateInput"] input,
.stApp [data-testid="stTimeInput"] input {
  background:#101e3b !important;
  background-color:#101e3b !important;
  color:#f7faff !important;
  -webkit-text-fill-color:#f7faff !important;
  caret-color:#72ddff !important;
  border-color:#536d9b !important;
  opacity:1 !important;
}
.stApp input::placeholder,
.stApp textarea::placeholder {
  color:#aebfda !important;
  -webkit-text-fill-color:#aebfda !important;
  opacity:1 !important;
}
.stApp [data-baseweb="input"] > div,
.stApp [data-baseweb="textarea"] > div,
.stApp [data-testid="stTextInput"] [data-baseweb="input"] > div,
.stApp [data-testid="stNumberInput"] [data-baseweb="input"] > div,
.stApp [data-testid="stDateInput"] [data-baseweb="input"] > div,
.stApp [data-testid="stTimeInput"] [data-baseweb="input"] > div {
  background:#101e3b !important;
  background-color:#101e3b !important;
  border:1px solid #536d9b !important;
  border-radius:9px !important;
  box-shadow:none !important;
}
.stApp [data-baseweb="input"] > div:focus-within,
.stApp [data-baseweb="textarea"] > div:focus-within {
  border-color:#71dfff !important;
  box-shadow:0 0 0 2px rgba(105,216,245,.16) !important;
}

/* Selectbox / multiselect: both closed control and opened menu */
.stApp [data-baseweb="select"] > div,
.stApp [data-testid="stSelectbox"] [data-baseweb="select"] > div,
.stApp [data-testid="stMultiSelect"] [data-baseweb="select"] > div {
  background:#101e3b !important;
  background-color:#101e3b !important;
  border:1px solid #536d9b !important;
  color:#f7faff !important;
}
.stApp [data-baseweb="select"] *,
.stApp [data-baseweb="select"] input {
  color:#f7faff !important;
  -webkit-text-fill-color:#f7faff !important;
}
.stApp [data-baseweb="popover"],
.stApp [data-baseweb="menu"],
.stApp [role="listbox"],
.stApp [role="option"] {
  background:#142442 !important;
  color:#f7faff !important;
}
.stApp [role="option"] * {
  color:#f7faff !important;
  -webkit-text-fill-color:#f7faff !important;
}
.stApp [aria-selected="true"] {
  background:#25436e !important;
}

/* Number input +/- steppers and icon buttons */
.stApp [data-testid="stNumberInput"] button,
.stApp [data-testid="stDateInput"] button,
.stApp [data-testid="stTimeInput"] button {
  background:#1a2d50 !important;
  color:#f7faff !important;
  border-color:#536d9b !important;
}
.stApp [data-testid="stNumberInput"] button svg,
.stApp [data-testid="stDateInput"] button svg,
.stApp [data-testid="stTimeInput"] button svg {
  color:#eaf3ff !important;
  fill:currentColor !important;
}

/* Calendar popover */
.stApp [data-baseweb="calendar"],
.stApp [data-baseweb="calendar"] *,
.stApp [data-baseweb="datepicker"],
.stApp [data-baseweb="datepicker"] * {
  background-color:#142442 !important;
  color:#f3f7ff !important;
}
.stApp [data-baseweb="calendar"] button:hover {
  background:#2b4d7d !important;
}

/* File uploader — screenshot showed pale dropzone and nearly invisible upload label */
.stApp [data-testid="stFileUploader"],
.stApp [data-testid="stFileUploader"] > section,
.stApp [data-testid="stFileUploaderDropzone"],
.stApp [data-testid="stFileUploaderDropzone"] > div {
  background:#142442 !important;
  background-color:#142442 !important;
  border:1px solid #49658f !important;
  border-radius:11px !important;
  color:#f4f7ff !important;
}
.stApp [data-testid="stFileUploaderDropzone"] *,
.stApp [data-testid="stFileUploader"] p,
.stApp [data-testid="stFileUploader"] span,
.stApp [data-testid="stFileUploader"] small {
  color:#eaf2ff !important;
  -webkit-text-fill-color:#eaf2ff !important;
  opacity:1 !important;
}
.stApp [data-testid="stFileUploader"] button,
.stApp [data-testid="stFileUploaderDropzone"] button {
  background:#263f6b !important;
  color:#ffffff !important;
  -webkit-text-fill-color:#ffffff !important;
  border:1px solid #6385bc !important;
  border-radius:9px !important;
}
.stApp [data-testid="stFileUploader"] button:hover {
  background:#315487 !important;
  border-color:#75dcff !important;
}

/* Alerts — dark, readable, subtle semantic colors */
.stApp [data-testid="stAlert"],
.stApp [data-testid="stAlert"] > div,
.stApp [data-testid="stAlert"] [role="alert"],
.stApp [role="alert"] {
  background:#142442 !important;
  background-color:#142442 !important;
  border:1px solid #46618f !important;
  border-radius:12px !important;
  color:#f7faff !important;
  -webkit-text-fill-color:#f7faff !important;
  opacity:1 !important;
}
.stApp [data-testid="stAlert"] *,
.stApp [data-testid="stAlert"] p,
.stApp [data-testid="stAlert"] span,
.stApp [data-testid="stAlert"] div,
.stApp [role="alert"] * {
  color:#f7faff !important;
  -webkit-text-fill-color:#f7faff !important;
  opacity:1 !important;
  text-shadow:none !important;
}
.stApp [data-testid="stAlert"]:has(svg[aria-label*="warning"]),
.stApp [data-testid="stAlert"][kind="warning"] {
  background:#382d19 !important;
  background-color:#382d19 !important;
  border-color:#9a7539 !important;
}
.stApp [data-testid="stAlert"]:has(svg[aria-label*="warning"]) *,
.stApp [data-testid="stAlert"][kind="warning"] * {
  color:#fff0c9 !important;
  -webkit-text-fill-color:#fff0c9 !important;
}
.stApp [data-testid="stAlert"]:has(svg[aria-label*="success"]),
.stApp [data-testid="stAlert"][kind="success"] {
  background:#12342f !important;
  background-color:#12342f !important;
  border-color:#328879 !important;
}
.stApp [data-testid="stAlert"]:has(svg[aria-label*="success"]) *,
.stApp [data-testid="stAlert"][kind="success"] * {
  color:#d8fff2 !important;
  -webkit-text-fill-color:#d8fff2 !important;
}
.stApp [data-testid="stAlert"]:has(svg[aria-label*="error"]),
.stApp [data-testid="stAlert"][kind="error"] {
  background:#3a202b !important;
  background-color:#3a202b !important;
  border-color:#a65370 !important;
}
.stApp [data-testid="stAlert"]:has(svg[aria-label*="error"]) *,
.stApp [data-testid="stAlert"][kind="error"] * {
  color:#ffe8ef !important;
  -webkit-text-fill-color:#ffe8ef !important;
}

/* Forms, cards, expanders, tabs */
.stApp [data-testid="stForm"],
.stApp [data-testid="stExpander"],
.stApp [data-testid="stVerticalBlockBorderWrapper"] > div,
.stApp [data-testid="stTabs"] [role="tabpanel"] {
  background:rgba(17,31,59,.94) !important;
  border-color:#405b88 !important;
  color:#f4f7ff !important;
}
.stApp [data-testid="stExpander"] summary,
.stApp [data-testid="stExpander"] summary *,
.stApp [data-testid="stTabs"] button,
.stApp [data-testid="stTabs"] button * {
  color:#f4f7ff !important;
  -webkit-text-fill-color:#f4f7ff !important;
  opacity:1 !important;
}
.stApp [data-testid="stTabs"] button[aria-selected="true"] {
  border-bottom-color:#6bdcff !important;
}

/* Buttons: one consistent blue primary system */
.stApp .stButton > button,
.stApp [data-testid="stFormSubmitButton"] button,
.stApp [data-testid="stDownloadButton"] button {
  background:linear-gradient(110deg,#263f70,#1a315b) !important;
  color:#ffffff !important;
  -webkit-text-fill-color:#ffffff !important;
  border:1px solid #5574a8 !important;
  border-radius:10px !important;
  font-weight:700 !important;
  transition:transform .18s ease, box-shadow .18s ease, border-color .18s ease;
}
.stApp .stButton > button:hover,
.stApp [data-testid="stFormSubmitButton"] button:hover {
  border-color:#70dfff !important;
  box-shadow:0 7px 20px rgba(40,135,255,.20);
  transform:translateY(-1px);
}
.stApp button[kind="primary"],
.stApp [data-testid="baseButton-primary"] {
  background:linear-gradient(105deg,#7655ed,#287fe8) !important;
  color:#ffffff !important;
  -webkit-text-fill-color:#ffffff !important;
  border-color:#9c8cff !important;
}

/* Sidebar menu */
[data-testid="stSidebar"] {
  background:linear-gradient(180deg,#111d3b 0%,#0a1429 100%) !important;
  border-right:1px solid #2e4675 !important;
}
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] span,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] summary,
[data-testid="stSidebar"] summary * {
  color:#eaf2ff !important;
  -webkit-text-fill-color:#eaf2ff !important;
  opacity:1 !important;
}

/* Dataframes, tables, metrics and chat */
.stApp [data-testid="stMetric"] {
  background:linear-gradient(145deg,#17294c,#101e39) !important;
  border:1px solid #3b5687 !important;
  border-radius:15px !important;
}
.stApp [data-testid="stMetricLabel"] *,
.stApp [data-testid="stMetricValue"] *,
.stApp [data-testid="stMetricDelta"] * {
  color:#f4f7ff !important;
  -webkit-text-fill-color:#f4f7ff !important;
}
.stApp [data-testid="stDataFrame"],
.stApp [data-testid="stTable"] {
  background:#101d38 !important;
  border:1px solid #3b5687 !important;
  border-radius:12px !important;
}
.stApp [data-testid="stChatMessage"],
.stApp [data-testid="stChatMessage"] * {
  color:#f0f5ff !important;
  -webkit-text-fill-color:#f0f5ff !important;
}

/* Gentle movement for cards and panels; no flashing or rapid motion */
.stApp [data-testid="stMetric"],
.stApp [data-testid="stForm"],
.stApp [data-testid="stVerticalBlockBorderWrapper"] {
  animation:flPanelIn .38s ease both;
}
@keyframes flPanelIn {
  from { opacity:.82; transform:translateY(5px); }
  to { opacity:1; transform:translateY(0); }
}
.stApp [data-testid="stMetric"]:hover {
  border-color:#5f9dd4 !important;
  box-shadow:0 8px 24px rgba(34,117,190,.13);
  transition:box-shadow .2s ease,border-color .2s ease;
}


/* =========================================================
   FINLIFE — V9 GLOBAL BACKGROUND: NEO FUTURE D
   Aurora + glass-orbit network + financial pulse line.
   Balanced motion; decorative layers never intercept clicks.
   ========================================================= */
.stApp {
  position:relative !important;
  isolation:isolate !important;
  overflow-x:hidden !important;
  background:
    radial-gradient(ellipse at 8% 12%, rgba(56,104,202,.34), transparent 38%),
    radial-gradient(ellipse at 91% 15%, rgba(0,184,190,.25), transparent 34%),
    radial-gradient(ellipse at 55% 94%, rgba(119,76,213,.23), transparent 40%),
    linear-gradient(128deg,#071326 0%,#0b1b38 35%,#082b3b 68%,#111735 100%) !important;
  background-size:160% 160% !important;
  animation:flNeoAurora 34s ease-in-out infinite alternate !important;
}
@keyframes flNeoAurora {
  0% { background-position:0% 0%; }
  50% { background-position:65% 38%; }
  100% { background-position:100% 100%; }
}
/* Layer 1: fine data particles, diagonal glass grid and connected nodes. */
.stApp::before {
  content:"";
  position:fixed;
  inset:-8%;
  z-index:0;
  pointer-events:none;
  opacity:.34;
  background-image:
    radial-gradient(circle at 12% 18%,rgba(105,226,255,.92) 0 1.5px,transparent 3px),
    radial-gradient(circle at 76% 24%,rgba(176,151,255,.78) 0 1.5px,transparent 3px),
    radial-gradient(circle at 44% 74%,rgba(105,226,255,.78) 0 1.3px,transparent 3px),
    radial-gradient(circle at 88% 82%,rgba(239,199,124,.68) 0 1.2px,transparent 3px),
    repeating-linear-gradient(118deg,transparent 0 82px,rgba(131,190,255,.045) 83px 84px),
    linear-gradient(32deg,transparent 0 49.8%,rgba(83,195,229,.055) 50%,transparent 50.2% 100%);
  background-size:430px 390px,560px 480px,500px 460px,620px 540px,auto,100% 100%;
  animation:flNetworkDrift 42s linear infinite;
}
@keyframes flNetworkDrift {
  0% { background-position:0 0,0 0,0 0,0 0,0 0,0 0; transform:translate3d(0,0,0); }
  100% { background-position:110px -75px,-90px 80px,65px 105px,-70px -55px,0 0,0 0; transform:translate3d(0,-5px,0); }
}
/* Layer 2: blurred aurora ribbons, orbit rings and a subtle market pulse. */
.stApp::after {
  content:"";
  position:fixed;
  inset:0;
  z-index:0;
  pointer-events:none;
  opacity:.25;
  background-image:
    radial-gradient(ellipse at 18% 38%,rgba(36,150,255,.22),transparent 34%),
    radial-gradient(ellipse at 82% 58%,rgba(0,210,190,.18),transparent 32%),
    radial-gradient(circle at 82% 16%,transparent 0 92px,rgba(105,220,255,.13) 93px 94px,transparent 95px 122px,rgba(105,220,255,.07) 123px 124px,transparent 125px),
    url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='1200' height='420' viewBox='0 0 1200 420'%3E%3Cpath d='M0 300 L120 270 L210 288 L310 220 L410 245 L510 176 L610 198 L710 130 L810 158 L910 92 L1010 116 L1200 42' fill='none' stroke='%2375e8ee' stroke-width='3' stroke-linecap='round' stroke-linejoin='round' stroke-dasharray='9 13' opacity='.42'/%3E%3Cpath d='M0 300 L120 270 L210 288 L310 220 L410 245 L510 176 L610 198 L710 130 L810 158 L910 92 L1010 116 L1200 42' fill='none' stroke='%2385a9ff' stroke-width='13' stroke-linecap='round' opacity='.07'/%3E%3C/svg%3E");
  background-repeat:no-repeat,no-repeat,no-repeat,repeat-x;
  background-size:100% 100%,100% 100%,520px 520px,900px 315px;
  background-position:center,center,right -95px top -120px,left 0 bottom 3%;
  animation:flFinancePulse 27s ease-in-out infinite alternate;
}
@keyframes flFinancePulse {
  0% { background-position:center,center,right -115px top -130px,left -30px bottom 3%; opacity:.17; }
  50% { opacity:.29; }
  100% { background-position:center,center,right -55px top -90px,left -180px bottom 5%; opacity:.23; }
}
/* Content always sits above the animated decoration. */
.stApp > header,
[data-testid="stAppViewContainer"] > .main,
[data-testid="stMain"],
[data-testid="stSidebar"] {
  position:relative;
  z-index:1;
}
/* Restrained glass-card hover gives feedback without moving whole layouts. */
.stApp [data-testid="stMetric"],
.stApp [data-testid="stForm"],
.stApp .neon-card {
  transition:border-color .22s ease,box-shadow .22s ease,background-color .22s ease;
}
.stApp [data-testid="stMetric"]:hover,
.stApp .neon-card:hover {
  border-color:rgba(105,220,255,.58) !important;
  box-shadow:0 12px 32px rgba(0,0,0,.22),0 0 20px rgba(65,190,255,.10) !important;
}
@media (max-width:760px) {
  .stApp::before { opacity:.20; animation-duration:58s; }
  .stApp::after { opacity:.13; background-size:100% 100%,100% 100%,360px 360px,620px 220px; }
  .stApp { animation-duration:48s !important; }
}
@media (prefers-reduced-motion:reduce) {
  .stApp,.stApp::before,.stApp::after {
    animation:none !important;
    transition:none !important;
  }
}

/* Explicit code display for the profile access code: no Streamlit code-block theme. */
.stApp .fl-profile-code-display {
  display:flex !important;
  flex-direction:column !important;
  gap:9px !important;
  width:100% !important;
  box-sizing:border-box !important;
  padding:16px 18px !important;
  margin:10px 0 !important;
  border:1px solid #6689c2 !important;
  border-left:5px solid #69dcf5 !important;
  border-radius:12px !important;
  background:#0c1931 !important;
  color:#ffffff !important;
  box-shadow:0 8px 24px rgba(0,0,0,.18), inset 0 0 22px rgba(74,132,210,.08) !important;
}
.stApp .fl-profile-code-display .fl-profile-code-label {
  color:#91dfff !important;
  -webkit-text-fill-color:#91dfff !important;
  font-size:11px !important;
  font-weight:800 !important;
  letter-spacing:1.3px !important;
}
.stApp .fl-profile-code-display code {
  display:block !important;
  color:#ffffff !important;
  -webkit-text-fill-color:#ffffff !important;
  background:transparent !important;
  font-family:ui-monospace,SFMono-Regular,Consolas,monospace !important;
  font-size:clamp(16px,2vw,21px) !important;
  font-weight:800 !important;
  letter-spacing:1.1px !important;
  line-height:1.5 !important;
  overflow-wrap:anywhere !important;
  text-shadow:0 0 12px rgba(105,220,245,.18) !important;
}

/* Strong, scoped override for date input's white BaseWeb wrapper and text. */
html body .stApp [data-testid="stDateInput"] [data-baseweb="input"],
html body .stApp [data-testid="stDateInput"] [data-baseweb="input"] > div,
html body .stApp [data-testid="stDateInput"] [data-baseweb="input"] > div > div {
  background:#101e3b !important;
  background-color:#101e3b !important;
  border-color:#6680aa !important;
  color:#f7faff !important;
}
html body .stApp [data-testid="stDateInput"] input,
html body .stApp [data-testid="stDateInput"] input:focus {
  background:#101e3b !important;
  background-color:#101e3b !important;
  color:#ffffff !important;
  -webkit-text-fill-color:#ffffff !important;
  caret-color:#7ce3ff !important;
  opacity:1 !important;
}
html body .stApp [data-testid="stDateInput"] input::placeholder {
  color:#bdcbe0 !important;
  -webkit-text-fill-color:#bdcbe0 !important;
  opacity:1 !important;
}
html body .stApp [data-testid="stDateInput"] button {
  background:#1a3158 !important;
  color:#ffffff !important;
  border-left:1px solid #6680aa !important;
}
html body .stApp [data-testid="stDateInput"] button svg {
  color:#ffffff !important;
  fill:#ffffff !important;
}

/* Ensure file uploader and its dropzone never revert to pale text on pale surface. */
html body .stApp [data-testid="stFileUploader"],
html body .stApp [data-testid="stFileUploader"] section,
html body .stApp [data-testid="stFileUploaderDropzone"] {
  background:#132440 !important;
  background-color:#132440 !important;
  color:#f4f7ff !important;
}
html body .stApp [data-testid="stFileUploader"] *,
html body .stApp [data-testid="stFileUploaderDropzone"] * {
  color:#f4f7ff !important;
  -webkit-text-fill-color:#f4f7ff !important;
  opacity:1 !important;
}
html body .stApp [data-testid="stFileUploader"] button {
  background:#284675 !important;
  color:#ffffff !important;
  -webkit-text-fill-color:#ffffff !important;
  border:1px solid #7094ca !important;
}

/* Success and warning panels: prevent inherited light text on light surfaces. */
html body .stApp [data-testid="stAlert"],
html body .stApp [data-testid="stAlert"] > div,
html body .stApp [data-testid="stAlert"] [data-testid="stMarkdownContainer"] {
  background:#142442 !important;
  background-color:#142442 !important;
  color:#f6f9ff !important;
  -webkit-text-fill-color:#f6f9ff !important;
}
html body .stApp [data-testid="stAlert"] *,
html body .stApp [data-testid="stAlert"] p,
html body .stApp [data-testid="stAlert"] span {
  color:#f6f9ff !important;
  -webkit-text-fill-color:#f6f9ff !important;
  opacity:1 !important;
}

/* Reduced-motion accessibility. */
@media (prefers-reduced-motion: reduce) {
  .stApp, .stApp::before { animation:none !important; }
}


/* =========================================================
   FINLIFE — V3 UI CONSISTENCY PATCH
   Focus states, calendar, legacy login, native tables,
   Plotly, and restrained fintech background animation.
   ========================================================= */

/* Animated deep-space fintech background, behind app content. */
.stApp {
  background:
    radial-gradient(ellipse at 12% 16%,rgba(38,111,204,.27),transparent 36%),
    radial-gradient(ellipse at 88% 12%,rgba(0,174,183,.20),transparent 33%),
    radial-gradient(ellipse at 60% 92%,rgba(111,77,205,.18),transparent 40%),
    linear-gradient(130deg,#071326 0%,#0b1932 42%,#0a2233 72%,#101735 100%) !important;
  background-size:180% 180% !important;
  animation:flV3Background 38s ease-in-out infinite alternate !important;
}
@keyframes flV3Background {
  0% { background-position:0% 0%; }
  50% { background-position:65% 35%; }
  100% { background-position:100% 100%; }
}
.stApp::before {
  content:"";
  position:fixed;
  inset:0;
  z-index:0;
  pointer-events:none;
  opacity:.34;
  background-image:
    radial-gradient(circle at 8% 22%,rgba(99,220,255,.85) 0 1.4px,transparent 3px),
    radial-gradient(circle at 28% 78%,rgba(255,210,125,.65) 0 1.3px,transparent 3px),
    radial-gradient(circle at 68% 30%,rgba(99,220,255,.7) 0 1.5px,transparent 3px),
    radial-gradient(circle at 88% 76%,rgba(161,139,255,.7) 0 1.5px,transparent 3px);
  background-size:100% 100%;
  animation:flV3Particles 26s ease-in-out infinite alternate;
}
@keyframes flV3Particles {
  from { transform:translate3d(0,8px,0); opacity:.22; }
  to { transform:translate3d(0,-12px,0); opacity:.48; }
}
[data-testid="stAppViewContainer"] > .main,
[data-testid="stSidebar"],
[data-testid="stHeader"] {
  position:relative;
  z-index:1;
}

/* Force text input surfaces to remain dark even while focused/invalid/autofilled. */
html body .stApp input,
html body .stApp input:focus,
html body .stApp input:active,
html body .stApp input:focus-visible,
html body .stApp textarea,
html body .stApp textarea:focus,
html body .stApp [data-baseweb="input"] input,
html body .stApp [data-baseweb="textarea"] textarea {
  background:#101e3b !important;
  background-color:#101e3b !important;
  color:#F7FAFF !important;
  -webkit-text-fill-color:#F7FAFF !important;
  caret-color:#72E2FF !important;
  opacity:1 !important;
}
html body .stApp input::placeholder,
html body .stApp textarea::placeholder {
  color:#B8C9E2 !important;
  -webkit-text-fill-color:#B8C9E2 !important;
  opacity:1 !important;
}
html body .stApp input:-webkit-autofill,
html body .stApp input:-webkit-autofill:hover,
html body .stApp input:-webkit-autofill:focus {
  -webkit-text-fill-color:#F7FAFF !important;
  -webkit-box-shadow:0 0 0 1000px #101e3b inset !important;
  box-shadow:0 0 0 1000px #101e3b inset !important;
  caret-color:#72E2FF !important;
}
html body .stApp [data-baseweb="input"] > div,
html body .stApp [data-baseweb="input"] > div:focus-within,
html body .stApp [data-baseweb="textarea"] > div,
html body .stApp [data-baseweb="textarea"] > div:focus-within {
  background:#101e3b !important;
  background-color:#101e3b !important;
  border:1px solid #6685B6 !important;
  box-shadow:none !important;
}
html body .stApp [data-testid="stTextInput"] input:focus {
  background:#101e3b !important;
  color:#ffffff !important;
  -webkit-text-fill-color:#ffffff !important;
}

/* Login / create-profile forms, including old-account migration expander. */
html body .stApp [data-testid="stForm"] {
  background:linear-gradient(145deg,#142442,#101d38) !important;
  border:1px solid #466493 !important;
  border-radius:16px !important;
  color:#F2F7FF !important;
}
html body .stApp [data-testid="stForm"] *,
html body .stApp [data-testid="stExpander"] * {
  opacity:1 !important;
}
html body .stApp [data-testid="stForm"] label,
html body .stApp [data-testid="stForm"] [data-testid="stWidgetLabel"] *,
html body .stApp [data-testid="stExpander"] summary,
html body .stApp [data-testid="stExpander"] summary * {
  color:#F0F6FF !important;
  -webkit-text-fill-color:#F0F6FF !important;
}
html body .stApp [data-testid="stForm"] [data-testid="stCaptionContainer"] * {
  color:#C4D3E9 !important;
  -webkit-text-fill-color:#C4D3E9 !important;
}

/* Date input: BaseWeb uses nested wrappers; style every level and calendar icon. */
html body .stApp [data-testid="stDateInput"] *,
html body .stApp [data-testid="stDateInput"] [data-baseweb="input"],
html body .stApp [data-testid="stDateInput"] [data-baseweb="input"] > div,
html body .stApp [data-testid="stDateInput"] [data-baseweb="input"] > div > div {
  background:#101e3b !important;
  background-color:#101e3b !important;
  color:#F7FAFF !important;
  -webkit-text-fill-color:#F7FAFF !important;
}
html body .stApp [data-testid="stDateInput"] input,
html body .stApp [data-testid="stDateInput"] input:focus {
  color:#FFFFFF !important;
  -webkit-text-fill-color:#FFFFFF !important;
  background:#101e3b !important;
  background-color:#101e3b !important;
  opacity:1 !important;
}
html body .stApp [data-testid="stDateInput"] input::placeholder {
  color:#B8C9E2 !important;
  -webkit-text-fill-color:#B8C9E2 !important;
}
html body .stApp [data-testid="stDateInput"] button,
html body .stApp [data-testid="stDateInput"] button:hover {
  background:#1D355D !important;
  color:#FFFFFF !important;
  border-left:1px solid #6685B6 !important;
}
html body .stApp [data-testid="stDateInput"] button svg {
  color:#FFFFFF !important;
  fill:#FFFFFF !important;
}
/* Popover calendar / date picker. */
html body .stApp [data-baseweb="calendar"],
html body .stApp [data-baseweb="calendar"] *,
html body .stApp [data-baseweb="datepicker"],
html body .stApp [data-baseweb="datepicker"] * {
  background-color:#142442 !important;
  color:#F2F7FF !important;
  -webkit-text-fill-color:#F2F7FF !important;
}
html body .stApp [data-baseweb="calendar"] button:hover {
  background:#2D4D7C !important;
}

/* Native HTML tables and Streamlit dataframe outer surfaces. */
html body .stApp [data-testid="stTable"],
html body .stApp [data-testid="stTable"] table,
html body .stApp [data-testid="stTable"] thead,
html body .stApp [data-testid="stTable"] tbody,
html body .stApp [data-testid="stTable"] tr,
html body .stApp [data-testid="stTable"] th,
html body .stApp [data-testid="stTable"] td {
  background:#12213D !important;
  color:#EDF4FF !important;
  -webkit-text-fill-color:#EDF4FF !important;
  border-color:#344D76 !important;
}
html body .stApp [data-testid="stTable"] th {
  background:#1B3155 !important;
  color:#9DE8FF !important;
  font-weight:800 !important;
}
html body .stApp [data-testid="stDataFrame"] {
  background:#101E3B !important;
  border:1px solid #3D5B89 !important;
  border-radius:12px !important;
  overflow:hidden !important;
}

/* Plotly containers: remove white iframe/container appearance and align with theme. */
html body .stApp [data-testid="stPlotlyChart"],
html body .stApp [data-testid="stPlotlyChart"] > div,
html body .stApp [data-testid="stPlotlyChart"] .js-plotly-plot,
html body .stApp [data-testid="stPlotlyChart"] .plot-container,
html body .stApp [data-testid="stPlotlyChart"] .svg-container {
  background:transparent !important;
  background-color:transparent !important;
}
html body .stApp [data-testid="stPlotlyChart"] .modebar {
  background:rgba(14,29,54,.82) !important;
  border-radius:8px !important;
}
html body .stApp [data-testid="stPlotlyChart"] .modebar-btn path {
  fill:#C9D9F1 !important;
}

/* Unified fintech panel motion, subtle and non-distracting. */
html body .stApp [data-testid="stMetric"],
html body .stApp [data-testid="stForm"],
html body .stApp [data-testid="stExpander"] {
  transition:transform .22s ease,border-color .22s ease,box-shadow .22s ease !important;
}
html body .stApp [data-testid="stMetric"]:hover,
html body .stApp [data-testid="stForm"]:hover {
  border-color:#5F9BCB !important;
  box-shadow:0 10px 28px rgba(25,137,213,.13) !important;
}
@media (prefers-reduced-motion:reduce) {
  .stApp { animation:none !important; }
  .stApp::before { animation:none !important; }
  .stApp *, .stApp *::before, .stApp *::after {
    animation-duration:.01ms !important;
    animation-iteration-count:1 !important;
    transition-duration:.01ms !important;
  }
}


/* =========================================================
   V4 HOTFIX — STREAMLIT 1.67 DATE PICKER PORTAL + MOTION
   The calendar popup is portalled outside the date widget in
   some Streamlit/BaseWeb builds, so selectors intentionally
   target body-level BaseWeb elements, not only .stApp.
   ========================================================= */

/* Date field itself: hard override all nested BaseWeb surfaces. */
html body div[data-testid="stDateInput"],
html body div[data-testid="stDateInput"] [data-baseweb="input"],
html body div[data-testid="stDateInput"] [data-baseweb="input"] > div,
html body div[data-testid="stDateInput"] [data-baseweb="input"] > div > div,
html body div[data-testid="stDateInput"] [data-baseweb="input"] input {
  background:#101F3C !important;
  background-color:#101F3C !important;
  color:#F7FAFF !important;
  -webkit-text-fill-color:#F7FAFF !important;
  opacity:1 !important;
}
html body div[data-testid="stDateInput"] input::placeholder {
  color:#B9CBE4 !important;
  -webkit-text-fill-color:#B9CBE4 !important;
  opacity:1 !important;
}
html body div[data-testid="stDateInput"] [data-baseweb="input"] > div {
  border:1px solid #6D91C4 !important;
  border-radius:10px !important;
  box-shadow:0 0 0 1px rgba(91,185,230,.08) !important;
}
html body div[data-testid="stDateInput"] button {
  background:#1B355B !important;
  color:#F7FAFF !important;
  border-left:1px solid #6D91C4 !important;
}
html body div[data-testid="stDateInput"] button svg {
  color:#DFF6FF !important;
  fill:#DFF6FF !important;
}

/* Calendar popover is often rendered in a portal at document body level.
   Give the popup a dark panel and force readable contrast on every label. */
html body [data-baseweb="popover"],
html body [data-baseweb="popover"] > div,
html body [data-baseweb="popover"] [data-baseweb="calendar"],
html body [data-baseweb="calendar"],
html body [data-baseweb="datepicker"],
html body [role="dialog"] [data-baseweb="calendar"] {
  background:#132442 !important;
  background-color:#132442 !important;
  color:#F3F7FF !important;
  -webkit-text-fill-color:#F3F7FF !important;
  border-color:#45658F !important;
}
html body [data-baseweb="popover"] [data-baseweb="calendar"] *,
html body [data-baseweb="calendar"] *,
html body [data-baseweb="datepicker"] * {
  color:#EAF2FF !important;
  -webkit-text-fill-color:#EAF2FF !important;
  opacity:1 !important;
}
/* Calendar header, month/year selectors, weekday labels. */
html body [data-baseweb="calendar"] [role="heading"],
html body [data-baseweb="calendar"] [role="heading"] *,
html body [data-baseweb="calendar"] [aria-label*="month"],
html body [data-baseweb="calendar"] [aria-label*="year"],
html body [data-baseweb="calendar"] [aria-label*="Month"],
html body [data-baseweb="calendar"] [aria-label*="Year"] {
  color:#FFFFFF !important;
  -webkit-text-fill-color:#FFFFFF !important;
  font-weight:700 !important;
}
html body [data-baseweb="calendar"] button,
html body [data-baseweb="calendar"] button *,
html body [data-baseweb="calendar"] [role="button"],
html body [data-baseweb="calendar"] [role="button"] * {
  background:transparent !important;
  color:#DCEBFF !important;
  -webkit-text-fill-color:#DCEBFF !important;
}
html body [data-baseweb="calendar"] button:hover,
html body [data-baseweb="calendar"] [role="button"]:hover {
  background:#294A77 !important;
  color:#FFFFFF !important;
  -webkit-text-fill-color:#FFFFFF !important;
  border-radius:8px !important;
}
/* Selected day and current day get distinct but restrained accents. */
html body [data-baseweb="calendar"] [aria-selected="true"],
html body [data-baseweb="calendar"] button[aria-pressed="true"] {
  background:#3979E8 !important;
  color:#FFFFFF !important;
  -webkit-text-fill-color:#FFFFFF !important;
  border-radius:9px !important;
  font-weight:800 !important;
}
html body [data-baseweb="calendar"] [aria-current="date"] {
  color:#75E5FF !important;
  -webkit-text-fill-color:#75E5FF !important;
  font-weight:800 !important;
  box-shadow:inset 0 -2px 0 #75E5FF !important;
}
html body [data-baseweb="calendar"] [aria-disabled="true"],
html body [data-baseweb="calendar"] button:disabled {
  color:#7185A4 !important;
  -webkit-text-fill-color:#7185A4 !important;
  opacity:.72 !important;
}
html body [data-baseweb="calendar"] svg {
  fill:#DCEBFF !important;
  color:#DCEBFF !important;
}
html body [data-baseweb="popover"] {
  border:1px solid #5576A5 !important;
  border-radius:14px !important;
  box-shadow:0 18px 48px rgba(0,0,0,.48) !important;
  overflow:hidden !important;
}

/* Make the moving background visibly occupy the whole viewport.
   Two independent layers: slow gradient drift + floating data points. */
html body .stApp {
  min-height:100vh !important;
  position:relative !important;
  isolation:isolate !important;
  background:
    radial-gradient(ellipse at 12% 18%,rgba(43,119,224,.34),transparent 37%),
    radial-gradient(ellipse at 86% 18%,rgba(0,190,202,.25),transparent 34%),
    radial-gradient(ellipse at 62% 88%,rgba(123,91,224,.23),transparent 39%),
    linear-gradient(128deg,#071326 0%,#0C1C38 38%,#092638 70%,#111735 100%) !important;
  background-size:220% 220% !important;
  animation:flV4Aurora 24s ease-in-out infinite alternate !important;
}
@keyframes flV4Aurora {
  0% { background-position:0% 15%; }
  50% { background-position:55% 65%; }
  100% { background-position:100% 20%; }
}
html body .stApp::before {
  content:"" !important;
  position:fixed !important;
  inset:0 !important;
  z-index:0 !important;
  pointer-events:none !important;
  opacity:.5 !important;
  background-image:
    radial-gradient(circle,rgba(100,225,255,.95) 0 1.5px,transparent 3px),
    radial-gradient(circle,rgba(255,213,139,.82) 0 1.4px,transparent 3px),
    radial-gradient(circle,rgba(167,145,255,.8) 0 1.6px,transparent 3.2px),
    repeating-linear-gradient(120deg,transparent 0 112px,rgba(130,181,245,.045) 113px 114px);
  background-size:310px 270px,430px 370px,570px 490px,auto;
  background-position:0 0,110px 90px,220px 160px,0 0;
  animation:flV4DataParticles 34s linear infinite !important;
}
@keyframes flV4DataParticles {
  from { background-position:0 0,110px 90px,220px 160px,0 0; }
  to { background-position:190px -130px,-120px 210px,300px -160px,0 0; }
}
html body::after {
  content:"" !important;
  position:fixed !important;
  width:42vw !important;
  height:42vw !important;
  min-width:260px !important;
  min-height:260px !important;
  right:-15vw !important;
  top:18vh !important;
  z-index:0 !important;
  pointer-events:none !important;
  border-radius:50% !important;
  background:radial-gradient(circle,rgba(27,179,213,.10) 0%,rgba(73,115,222,.045) 42%,transparent 70%) !important;
  filter:blur(8px) !important;
  animation:flV4Glow 19s ease-in-out infinite alternate !important;
}
@keyframes flV4Glow {
  from { transform:translate3d(0,20px,0) scale(.88); opacity:.55; }
  to { transform:translate3d(-18vw,-24px,0) scale(1.12); opacity:1; }
}
/* Keep all interactive app content above ambient layers. */
html body [data-testid="stAppViewContainer"] > .main,
html body [data-testid="stSidebar"],
html body [data-testid="stHeader"],
html body [data-testid="stToolbar"] {
  position:relative !important;
  z-index:1 !important;
}
/* Subtle entrance/hover motion for cards and action buttons. */
html body .stApp [data-testid="stMetric"],
html body .stApp [data-testid="stForm"],
html body .stApp [data-testid="stVerticalBlockBorderWrapper"] {
  transition:transform .24s ease,border-color .24s ease,box-shadow .24s ease !important;
}
html body .stApp [data-testid="stMetric"]:hover,
html body .stApp [data-testid="stVerticalBlockBorderWrapper"]:hover {
  transform:translateY(-2px) !important;
  border-color:#5BC9EA !important;
  box-shadow:0 12px 28px rgba(28,147,211,.13) !important;
}
html body .stApp button[kind="primary"]:hover,
html body .stApp button[data-testid="baseButton-primary"]:hover {
  filter:brightness(1.12) !important;
  transform:translateY(-1px) !important;
}
@media (prefers-reduced-motion:reduce) {
  html body .stApp,html body .stApp::before,html body .stApp::after {
    animation:none !important;
  }
  html body .stApp * {
    transition:none !important;
  }
}


/* =========================================================
   V5 — UNIFIED DARK DATA VISUALIZATION & COMPACT LAYOUT
   ========================================================= */
html body .stApp,
html body [data-testid="stAppViewContainer"] {
  background:
    radial-gradient(ellipse at 12% 8%,rgba(46,93,173,.22),transparent 38%),
    radial-gradient(ellipse at 88% 18%,rgba(0,172,190,.13),transparent 34%),
    linear-gradient(145deg,#071326 0%,#0b1730 55%,#091426 100%) !important;
  color:#F1F6FF !important;
}
/* Plotly iframe/container should never show a white card behind the chart. */
html body [data-testid="stPlotlyChart"],
html body [data-testid="stPlotlyChart"] > div,
html body [data-testid="stPlotlyChart"] iframe {
  background:transparent !important;
  border:1px solid rgba(77,111,166,.42) !important;
  border-radius:15px !important;
  overflow:hidden !important;
}
/* Streamlit data editor/dataframe wrappers. Pandas Styler content is dark too. */
html body [data-testid="stDataFrame"],
html body [data-testid="stTable"],
html body [data-testid="stDataFrame"] > div,
html body [data-testid="stTable"] > div {
  background:#101D36 !important;
  border:1px solid #3A5685 !important;
  border-radius:13px !important;
  overflow:hidden !important;
  color:#EAF2FF !important;
}
html body [data-testid="stDataFrame"] *,
html body [data-testid="stTable"] * {
  color:#EAF2FF !important;
}
html body .stApp iframe[title="st.dataframe"] {
  color-scheme:dark !important;
  background:#101D36 !important;
}
/* Compact table typography and comfortable row spacing. */
html body .stApp table {
  background:#101D36 !important;
  color:#EAF2FF !important;
  border-color:#344D78 !important;
  border-radius:12px !important;
}
html body .stApp table th {
  background:#1C3154 !important;
  color:#F4F8FF !important;
  font-weight:700 !important;
  padding:11px 13px !important;
}
html body .stApp table td {
  background:#101D36 !important;
  color:#EAF2FF !important;
  padding:10px 13px !important;
  border-color:rgba(91,119,163,.28) !important;
}
html body .stApp table tr:nth-child(even) td {background:#142442 !important;}
html body .stApp table tr:hover td {background:#20385F !important;color:#fff !important;}
/* Reduce text overload: consistent muted helper copy and section spacing. */
html body .stApp [data-testid="stCaptionContainer"] p,
html body .stApp small {color:#AFC2DF !important;opacity:1 !important;}
html body .stApp h1,html body .stApp h2,html body .stApp h3,
html body .stApp h4 {color:#F3F7FF !important;letter-spacing:-.25px;}
html body .stApp [data-testid="stAlert"] {
  background:#142442 !important;
  border:1px solid #3B5A8A !important;
  color:#EAF2FF !important;
}
html body .stApp [data-testid="stAlert"] * {color:#EAF2FF !important;}
html body .stApp [data-testid="stExpander"] {
  background:rgba(17,31,57,.88) !important;
  border:1px solid #344D78 !important;
  border-radius:13px !important;
}
html body .stApp [data-testid="stExpander"] summary,
html body .stApp [data-testid="stExpander"] summary * {color:#EDF4FF !important;}
/* Compact section dividers instead of long blocks of prose. */
.fl-section-note {
  color:#B9CBE4;background:rgba(26,48,82,.62);
  border:1px solid rgba(77,116,171,.42);border-left:3px solid #55CFEF;
  border-radius:10px;padding:10px 13px;font-size:12px;line-height:1.55;
  margin:5px 0 14px;
}
.fl-table-caption {
  color:#B9CBE4;font-size:12px;margin:4px 0 8px;
}
.fl-empty-state {
  border:1px dashed #5575A8;background:rgba(22,42,73,.68);
  color:#DCEAFF;border-radius:14px;padding:18px 20px;text-align:center;
}


/* =========================================================
   V6 FINAL VISUAL OVERRIDES — consistent tables + chart canvas
   ========================================================= */
html, body, .stApp, [data-testid="stAppViewContainer"] {
  background:#081326 !important;
  color:#EDF4FF !important;
}
html body .stApp [data-testid="stPlotlyChart"],
html body .stApp [data-testid="stPlotlyChart"] > div,
html body .stApp [data-testid="stPlotlyChart"] .js-plotly-plot,
html body .stApp [data-testid="stPlotlyChart"] .plot-container,
html body .stApp [data-testid="stPlotlyChart"] .svg-container {
  background:#0B1728 !important;
  background-color:#0B1728 !important;
}
html body .stApp .fl-table-scroll {
  width:100% !important;
  overflow-x:auto !important;
  border:1px solid #3A5685 !important;
  border-radius:13px !important;
  background:#101D36 !important;
  box-shadow:0 8px 24px rgba(0,0,0,.16) !important;
  margin:6px 0 14px !important;
}
html body .stApp .fl-table-scroll table,
html body .stApp table.fl-data-table {
  width:100% !important;
  min-width:520px !important;
  border-collapse:separate !important;
  border-spacing:0 !important;
  background:#101D36 !important;
  color:#EAF2FF !important;
}
html body .stApp .fl-table-scroll thead th {
  background:#1C3154 !important;
  color:#F4F8FF !important;
  font-weight:700 !important;
  padding:12px 14px !important;
  border-bottom:1px solid #3A5685 !important;
}
html body .stApp .fl-table-scroll tbody td,
html body .stApp .fl-table-scroll tbody th {
  background:#101D36 !important;
  color:#EAF2FF !important;
  padding:10px 14px !important;
  border-bottom:1px solid rgba(91,119,163,.28) !important;
}
html body .stApp .fl-table-scroll tbody tr:nth-child(even) td {
  background:#172A49 !important;
}
html body .stApp .fl-table-scroll tbody tr:hover td {
  background:#24436E !important;
  color:#FFFFFF !important;
}
html body .stApp .fl-table-scroll table * {
  opacity:1 !important;
  -webkit-text-fill-color:currentColor !important;
}



/* =========================================================
   V7 HOTFIX — readable date picker + dark expander + ambient motion
   ========================================================= */
/* Streamlit date picker popup (BaseWeb calendar) */
html body .stApp [data-baseweb="popover"]:has([data-baseweb="calendar"]),
html body .stApp [data-baseweb="popover"] [data-baseweb="calendar"],
html body .stApp [data-baseweb="calendar"] {
  background:#101d36 !important;
  background-color:#101d36 !important;
  color:#f4f7ff !important;
  border:1px solid #5473a8 !important;
  border-radius:14px !important;
  box-shadow:0 18px 48px rgba(0,0,0,.48) !important;
}
html body .stApp [data-baseweb="calendar"] *,
html body .stApp [data-baseweb="calendar"] button,
html body .stApp [data-baseweb="calendar"] [role="gridcell"] {
  color:#edf4ff !important;
  -webkit-text-fill-color:#edf4ff !important;
  opacity:1 !important;
}
html body .stApp [data-baseweb="calendar"] button {
  background:transparent !important;
  border:1px solid transparent !important;
  border-radius:8px !important;
}
html body .stApp [data-baseweb="calendar"] button:hover {
  background:#24436e !important;
  border-color:#64d9ff !important;
}
html body .stApp [data-baseweb="calendar"] [aria-selected="true"],
html body .stApp [data-baseweb="calendar"] [aria-pressed="true"] {
  background:linear-gradient(120deg,#7655ed,#287fe8) !important;
  color:#ffffff !important;
  -webkit-text-fill-color:#ffffff !important;
  border:1px solid #9c8cff !important;
  font-weight:800 !important;
}
html body .stApp [data-baseweb="calendar"] [aria-disabled="true"] {
  color:#7184a4 !important;
  -webkit-text-fill-color:#7184a4 !important;
  opacity:.8 !important;
}
html body .stApp [data-baseweb="calendar"] [role="columnheader"],
html body .stApp [data-baseweb="calendar"] [role="row"] > div {
  color:#9fdfff !important;
  -webkit-text-fill-color:#9fdfff !important;
  font-weight:700 !important;
}
html body .stApp [data-baseweb="calendar"] select,
html body .stApp [data-baseweb="calendar"] [role="combobox"] {
  background:#172b4c !important;
  color:#f4f7ff !important;
  border-color:#496a9d !important;
}
/* Date input itself */
html body .stApp [data-testid="stDateInput"] input {
  background:#101d3a !important;
  color:#f6f9ff !important;
  -webkit-text-fill-color:#f6f9ff !important;
  border:1px solid #49628f !important;
  border-radius:10px !important;
}
html body .stApp [data-testid="stDateInput"] button {
  color:#eaf4ff !important;
  background:#1b3155 !important;
  border-color:#49628f !important;
}
/* Expander: remove white header/content strips and force readable label */
html body .stApp [data-testid="stExpander"],
html body .stApp [data-testid="stExpander"] > details,
html body .stApp [data-testid="stExpander"] details {
  background:linear-gradient(145deg,#142442,#0e1b33) !important;
  border:1px solid #49638f !important;
  border-radius:14px !important;
  overflow:visible !important;
}
html body .stApp [data-testid="stExpander"] summary,
html body .stApp [data-testid="stExpander"] summary:hover,
html body .stApp [data-testid="stExpander"] details > summary {
  background:linear-gradient(110deg,#1a3155,#142442) !important;
  color:#f5f8ff !important;
  -webkit-text-fill-color:#f5f8ff !important;
  border-radius:12px !important;
  opacity:1 !important;
}
html body .stApp [data-testid="stExpander"] summary *,
html body .stApp [data-testid="stExpander"] summary p,
html body .stApp [data-testid="stExpander"] summary span,
html body .stApp [data-testid="stExpander"] summary svg {
  color:#f5f8ff !important;
  fill:#f5f8ff !important;
  -webkit-text-fill-color:#f5f8ff !important;
  opacity:1 !important;
}
html body .stApp [data-testid="stExpander"] [data-testid="stExpanderDetails"],
html body .stApp [data-testid="stExpander"] details > div {
  background:#101d36 !important;
  color:#eaf2ff !important;
  border-top:1px solid #344f7e !important;
}
/* Richer, slow-moving ambient background on every page; content remains above it */
.stApp::after {
  content:"";
  position:fixed;
  inset:-18%;
  z-index:0;
  pointer-events:none;
  opacity:.34;
  background:
    radial-gradient(ellipse at 18% 28%,rgba(54,126,255,.19),transparent 34%),
    radial-gradient(ellipse at 82% 22%,rgba(0,221,210,.13),transparent 31%),
    radial-gradient(ellipse at 65% 82%,rgba(135,82,255,.16),transparent 36%),
    linear-gradient(120deg,transparent 35%,rgba(87,184,255,.035) 50%,transparent 65%);
  background-size:130% 130%,120% 120%,140% 140%,200% 100%;
  animation:flAmbientAurora 28s ease-in-out infinite alternate;
}
@keyframes flAmbientAurora {
  0% { transform:translate3d(-1.5%,0,0) scale(1); filter:hue-rotate(0deg); }
  50% { transform:translate3d(1.5%,-1%,0) scale(1.035); }
  100% { transform:translate3d(-.5%,1.5%,0) scale(1.02); filter:hue-rotate(18deg); }
}
/* Keep the animation behind all app content and make it subtle on smaller screens */
@media (max-width:768px) {
  .stApp::after { opacity:.22; animation-duration:36s; }
}
@media (prefers-reduced-motion:reduce) {
  .stApp::after { animation:none !important; }
}


@media (prefers-reduced-motion: reduce) {
  html body .stApp, html body .stApp::before, html body .stApp::after,
  html body .stApp * { animation:none !important; transition:none !important; scroll-behavior:auto !important; }
}

/* V9 FINAL CASCADE — selected Neo Future D theme wins over legacy CSS layers. */
html body .stApp {
  position:relative !important; isolation:isolate !important; overflow-x:hidden !important;
  background:
    radial-gradient(ellipse at 8% 12%, rgba(56,104,202,.34), transparent 38%),
    radial-gradient(ellipse at 91% 15%, rgba(0,184,190,.25), transparent 34%),
    radial-gradient(ellipse at 55% 94%, rgba(119,76,213,.23), transparent 40%),
    linear-gradient(128deg,#071326 0%,#0b1b38 35%,#082b3b 68%,#111735 100%) !important;
  background-size:160% 160% !important;
  animation:flNeoAurora 34s ease-in-out infinite alternate !important;
}
@keyframes flNeoAurora {0%{background-position:0% 0%}50%{background-position:65% 38%}100%{background-position:100% 100%}}
html body .stApp::before {
  content:"" !important; position:fixed !important; inset:-8% !important; z-index:0 !important;
  pointer-events:none !important; opacity:.34 !important;
  background-image:
    radial-gradient(circle at 12% 18%,rgba(105,226,255,.92) 0 1.5px,transparent 3px),
    radial-gradient(circle at 76% 24%,rgba(176,151,255,.78) 0 1.5px,transparent 3px),
    radial-gradient(circle at 44% 74%,rgba(105,226,255,.78) 0 1.3px,transparent 3px),
    radial-gradient(circle at 88% 82%,rgba(239,199,124,.68) 0 1.2px,transparent 3px),
    repeating-linear-gradient(118deg,transparent 0 82px,rgba(131,190,255,.045) 83px 84px),
    linear-gradient(32deg,transparent 0 49.8%,rgba(83,195,229,.055) 50%,transparent 50.2% 100%) !important;
  background-size:430px 390px,560px 480px,500px 460px,620px 540px,auto,100% 100% !important;
  animation:flNetworkDrift 42s linear infinite !important;
}
@keyframes flNetworkDrift {0%{background-position:0 0,0 0,0 0,0 0,0 0,0 0}100%{background-position:110px -75px,-90px 80px,65px 105px,-70px -55px,0 0,0 0}}
html body::after {
  content:"" !important; position:fixed !important; inset:0 !important; z-index:0 !important;
  pointer-events:none !important; opacity:.25 !important;
  background-image:
    radial-gradient(ellipse at 18% 38%,rgba(36,150,255,.22),transparent 34%),
    radial-gradient(ellipse at 82% 58%,rgba(0,210,190,.18),transparent 32%),
    radial-gradient(circle at 82% 16%,transparent 0 92px,rgba(105,220,255,.13) 93px 94px,transparent 95px 122px,rgba(105,220,255,.07) 123px 124px,transparent 125px),
    url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='1200' height='420' viewBox='0 0 1200 420'%3E%3Cpath d='M0 300 L120 270 L210 288 L310 220 L410 245 L510 176 L610 198 L710 130 L810 158 L910 92 L1010 116 L1200 42' fill='none' stroke='%2375e8ee' stroke-width='3' stroke-linecap='round' stroke-linejoin='round' stroke-dasharray='9 13' opacity='.42'/%3E%3Cpath d='M0 300 L120 270 L210 288 L310 220 L410 245 L510 176 L610 198 L710 130 L810 158 L910 92 L1010 116 L1200 42' fill='none' stroke='%2385a9ff' stroke-width='13' stroke-linecap='round' opacity='.07'/%3E%3C/svg%3E");
  background-repeat:no-repeat,no-repeat,no-repeat,repeat-x !important;
  background-size:100% 100%,100% 100%,520px 520px,900px 315px !important;
  background-position:center,center,right -95px top -120px,left 0 bottom 3% !important;
  animation:flFinancePulse 27s ease-in-out infinite alternate !important;
}
@keyframes flFinancePulse {0%{background-position:center,center,right -115px top -130px,left -30px bottom 3%;opacity:.17}50%{opacity:.29}100%{background-position:center,center,right -55px top -90px,left -180px bottom 5%;opacity:.23}}
html body [data-testid="stAppViewContainer"] > .main, html body [data-testid="stMain"],
html body [data-testid="stSidebar"], html body [data-testid="stHeader"] {position:relative !important;z-index:1 !important}
html body .stApp [data-testid="stMetric"], html body .stApp .neon-card {transition:border-color .22s ease,box-shadow .22s ease !important}
html body .stApp [data-testid="stMetric"]:hover, html body .stApp .neon-card:hover {border-color:rgba(105,220,255,.58) !important;box-shadow:0 12px 32px rgba(0,0,0,.22),0 0 20px rgba(65,190,255,.10) !important}
@media(max-width:760px){html body .stApp::before{opacity:.20 !important;animation-duration:58s !important}html body .stApp::after{opacity:.13 !important;background-size:100% 100%,100% 100%,360px 360px,620px 220px !important}html body .stApp{animation-duration:48s !important}}
@media(prefers-reduced-motion:reduce){html body .stApp,html body .stApp::before,html body .stApp::after{animation:none !important;transition:none !important}html body .stApp *{transition:none !important}}


/* FINLIFE 2.6 — Futuristic Fintech / Dynamic Aurora background */
html, body, [data-testid="stAppViewContainer"] { background:#071326 !important; }
[data-testid="stAppViewContainer"] { position:relative; isolation:isolate; }
/* Broad aurora ribbons and ambient light fields */
[data-testid="stAppViewContainer"]::before {
  content:""; position:fixed; inset:-28%; z-index:-1; pointer-events:none;
  background:
    radial-gradient(ellipse 38% 24% at 12% 25%, rgba(25,143,255,.34) 0%, rgba(25,143,255,.10) 42%, transparent 74%),
    radial-gradient(ellipse 34% 30% at 82% 18%, rgba(0,224,211,.27) 0%, rgba(0,174,190,.08) 48%, transparent 76%),
    radial-gradient(ellipse 42% 27% at 70% 82%, rgba(132,86,255,.25) 0%, rgba(88,91,220,.07) 48%, transparent 76%),
    radial-gradient(ellipse 28% 22% at 20% 88%, rgba(0,191,174,.19) 0%, transparent 74%),
    linear-gradient(125deg,#071326 0%,#0b1c39 46%,#08182e 100%);
  background-size:150% 150%,155% 155%,160% 160%,150% 150%,100% 100%;
  filter:saturate(1.22);
  animation:finlifeAuroraFlow 19s ease-in-out infinite alternate;
  will-change:background-position,filter;
}
/* Floating particles, fine digital grid, and luminous network traces */
[data-testid="stAppViewContainer"]::after {
  content:""; position:fixed; inset:0; z-index:-1; pointer-events:none; opacity:.42;
  background-image:
    radial-gradient(circle,rgba(132,232,255,.85) 0 1px,transparent 2px),
    radial-gradient(circle,rgba(255,218,139,.75) 0 1px,transparent 2px),
    radial-gradient(circle,rgba(164,143,255,.72) 0 1.2px,transparent 2.4px),
    repeating-linear-gradient(125deg,transparent 0 92px,rgba(107,178,255,.055) 93px 94px),
    linear-gradient(115deg,transparent 0 48%,rgba(81,207,255,.075) 49%,transparent 50% 100%);
  background-size:230px 230px,310px 310px,390px 390px,auto,100% 100%;
  background-position:20px 30px,120px 70px,40px 160px,center,center;
  mask-image:linear-gradient(180deg,rgba(0,0,0,.85),rgba(0,0,0,.32));
  animation:finlifeParticleDrift 34s linear infinite,finlifeNetworkPulse 8s ease-in-out infinite alternate;
}
@keyframes finlifeAuroraFlow {
  0% {background-position:0% 15%,100% 0%,45% 100%,0% 70%,0 0;filter:hue-rotate(0deg) saturate(1.12);transform:translate3d(-1%,0,0) scale(1)}
  50% {background-position:18% 35%,78% 22%,70% 68%,25% 50%,0 0;filter:hue-rotate(10deg) saturate(1.3);transform:translate3d(1%,-.6%,0) scale(1.025)}
  100% {background-position:35% 5%,55% 38%,25% 45%,55% 20%,0 0;filter:hue-rotate(-8deg) saturate(1.2);transform:translate3d(-.5%,.8%,0) scale(1.015)}
}
@keyframes finlifeParticleDrift {
  from {background-position:20px 30px,120px 70px,40px 160px,center,center}
  to {background-position:170px -130px,-80px 230px,210px -100px,center,center}
}
@keyframes finlifeNetworkPulse {from{opacity:.25}to{opacity:.48}}
/* Additional soft light sweep across the page */
[data-testid="stAppViewContainer"] > .main::before {
  content:"";position:fixed;inset:0;z-index:0;pointer-events:none;opacity:.22;
  background:linear-gradient(112deg,transparent 0%,rgba(87,220,255,.13) 43%,rgba(143,111,255,.12) 51%,transparent 64%);
  transform:translateX(-115%);animation:finlifeLightSweep 16s ease-in-out infinite;
}
@keyframes finlifeLightSweep {0%,20%{transform:translateX(-115%)}75%,100%{transform:translateX(115%)}}
@media (max-width:760px) {
  [data-testid="stAppViewContainer"]::before {opacity:.82;animation-duration:28s}
  [data-testid="stAppViewContainer"]::after {opacity:.24;animation-duration:48s,12s;background-size:260px 260px,340px 340px,420px 420px,auto,100% 100%}
}
@media (prefers-reduced-motion:reduce) {
  [data-testid="stAppViewContainer"]::before,[data-testid="stAppViewContainer"]::after,[data-testid="stAppViewContainer"] > .main::before {animation:none!important;}
}
</style>
""", unsafe_allow_html=True)

# =========================================================
# TURSO CLOUD DATABASE + LOCAL SQLITE FALLBACK + CLOUDINARY
# =========================================================
import bcrypt
import cloudinary
import cloudinary.uploader
from cloudinary.utils import cloudinary_url

ALLOWED_TABLES = {
    "users", "profiles", "transactions", "budgets", "goals",
    "freelancer_clients", "freelancer_projects",
    "calendar_events", "saving_challenges", "tool_records",
    "debt_accounts", "financial_habits", "habit_logs"
}

PERSONAL_TABLES = {
    "profiles", "transactions", "budgets", "goals", "freelancer_clients",
    "freelancer_projects", "calendar_events", "saving_challenges", "tool_records",
    "debt_accounts", "financial_habits", "habit_logs"
}

def require_authenticated_user():
    uid = st.session_state.get("user_id")
    if not st.session_state.get("authenticated") or not uid:
        raise PermissionError("Phiên đăng nhập không hợp lệ. Vui lòng đăng nhập lại.")
    return str(uid)


def _read_secret(name, default=None):
    """Read a credential from environment variables or Streamlit Secrets safely."""
    value = os.getenv(name)
    if value is not None and str(value).strip():
        return str(value).strip().strip('"').strip("'")
    try:
        # Streamlit Secrets behaves like a mapping. Keep this lookup tolerant of
        # an absent secrets.toml while never printing credential values.
        value = st.secrets.get(name, default)
        if value is None:
            return default
        cleaned = str(value).strip()
        return cleaned if cleaned else default
    except Exception:
        return default


TURSO_DATABASE_URL = _read_secret("TURSO_DATABASE_URL")
TURSO_AUTH_TOKEN = _read_secret("TURSO_AUTH_TOKEN")
# Neon/PostgreSQL is the recommended persistent store for Streamlit Community Cloud.
# DATABASE_URL is the standard Neon connection string; NEON_DATABASE_URL is accepted too.
DATABASE_URL = _read_secret("DATABASE_URL") or _read_secret("NEON_DATABASE_URL")
CLOUDINARY_CLOUD_NAME = _read_secret("CLOUDINARY_CLOUD_NAME")
CLOUDINARY_API_KEY = _read_secret("CLOUDINARY_API_KEY")
CLOUDINARY_API_SECRET = _read_secret("CLOUDINARY_API_SECRET")

TURSO_CONFIG_INCOMPLETE = bool(TURSO_DATABASE_URL) != bool(TURSO_AUTH_TOKEN)
USE_NEON = bool(DATABASE_URL)
USE_TURSO = bool(TURSO_DATABASE_URL and TURSO_AUTH_TOKEN) and not USE_NEON
DB_BACKEND = "neon" if USE_NEON else ("turso" if USE_TURSO else "sqlite")
LOCAL_DB_PATH = os.path.abspath(
    os.getenv(
        "FINANCELIFE_DB_PATH",
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "financelife_local.db")
    )
)


@st.cache_resource(show_spinner=False)
def _get_neon_pool(database_url):
    """Create one reusable, thread-safe PostgreSQL connection pool per Neon URL."""
    try:
        from psycopg.rows import dict_row
        from psycopg_pool import ConnectionPool
    except ImportError as exc:
        raise RuntimeError(
            "Thiếu psycopg hoặc psycopg-pool. Hãy kiểm tra requirements.txt và triển khai lại."
        ) from exc
    # Neon transaction poolers reject search_path when sent as a libpq startup
    # option. Set it once when each physical connection enters the pool instead.
    def configure_connection(conn):
        conn.execute("SET search_path TO public")
        conn.commit()

    # Keep the pool bounded; reuse idle connections to avoid repeated TLS/auth
    # handshakes during normal navigation. Neon Free may still cold-start after
    # its own autosuspend window.
    return ConnectionPool(
        conninfo=database_url,
        min_size=0,
        max_size=5,
        timeout=30,
        max_idle=180,
        max_lifetime=1800,
        reconnect_timeout=30,
        configure=configure_connection,
        kwargs={
            "row_factory": dict_row,
            "connect_timeout": 20,
            "keepalives": 1,
            "keepalives_idle": 30,
            "keepalives_interval": 10,
            "keepalives_count": 3,
        },
        open=True,
    )


def _reset_neon_pool():
    """Close and discard the cached pool so an Admin retry can reconnect cleanly."""
    try:
        pool = _get_neon_pool(DATABASE_URL)
        pool.close(timeout=2)
    except Exception:
        pass
    try:
        _get_neon_pool.clear()
    except Exception:
        pass


def db_connection():
    """Use pooled Neon connections; retain Turso and local SQLite compatibility."""
    if USE_NEON:
        last_error = None
        # One short retry helps when Neon Free is waking from autosuspend.
        for attempt in range(2):
            try:
                pool = _get_neon_pool(DATABASE_URL)
                return pool.getconn(timeout=30)
            except Exception as exc:
                last_error = exc
                if attempt == 0:
                    import time as _time
                    _time.sleep(1.0)
        raise RuntimeError(
            "Không lấy được kết nối từ Neon sau khi chờ tối đa 30 giây. "
            "Hãy kiểm tra Neon có đang Active, DATABASE_URL có đúng và project còn hạn mức. "
            "Chi tiết: " + str(last_error)[:240]
        ) from last_error

    if USE_TURSO:
        try:
            import turso_serverless
        except ImportError as exc:
            raise RuntimeError(
                "Chưa cài turso-serverless. Hãy kiểm tra requirements.txt và triển khai lại."
            ) from exc
        try:
            return turso_serverless.connect(TURSO_DATABASE_URL, auth_token=TURSO_AUTH_TOKEN)
        except Exception as exc:
            raise RuntimeError(
                "Đã khai báo Turso nhưng không kết nối được. Hãy kiểm tra URL, Auth Token "
                "và quyền truy cập database. Ứng dụng không tự chuyển sang SQLite."
            ) from exc

    db_dir = os.path.dirname(LOCAL_DB_PATH)
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)
    conn = sqlite3.connect(LOCAL_DB_PATH, timeout=30, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 30000")
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA synchronous = NORMAL")
    return conn


def db_release(conn):
    """Return Neon connections to the shared pool; close non-pooled connections."""
    if conn is None:
        return
    if USE_NEON:
        try:
            _get_neon_pool(DATABASE_URL).putconn(conn)
            return
        except Exception:
            pass
    try:
        conn.close()
    except Exception:
        pass


def _adapt_schema_sql(query):
    """Translate the small SQLite-specific schema fragment used by FINLIFE to PostgreSQL."""
    query = str(query)
    if DB_BACKEND == "neon":
        query = query.replace(
            "lower(hex(randomblob(16)))",
            "replace(gen_random_uuid()::text, '-', '')"
        )
    return query


def _normalise_sql(query):
    """Normalize SQL placeholders and date expressions for the selected backend."""
    query = str(query)
    query = re.sub(r"\bNOW\(\)", "CURRENT_TIMESTAMP", query, flags=re.IGNORECASE)
    if DB_BACKEND == "neon":
        # The app's SQL layer uses SQLite-style '?' placeholders; psycopg uses '%s'.
        query = query.replace("?", "%s")
        # PostgreSQL uses CAST(... AS DATE), not SQLite's date(value) helper.
        query = re.sub(r"\bdate\(([^()]+)\)", r"CAST(\1 AS DATE)", query, flags=re.IGNORECASE)
    else:
        query = query.replace("%s", "?")
    return query

def _decode_row(row, description=None):
    """Convert SQLite/libSQL/Turso DB-API rows into dictionaries."""
    if row is None:
        return None
    if isinstance(row, dict):
        item = dict(row)
    elif hasattr(row, "keys"):
        item = {key: row[key] for key in row.keys()}
    else:
        columns = []
        if description:
            columns = [col[0] if isinstance(col, (tuple, list)) else getattr(col, "name", str(col))
                       for col in description]
        item = dict(zip(columns, row)) if columns else {}
    if isinstance(item.get("payload"), str):
        try:
            item["payload"] = json.loads(item["payload"])
        except (TypeError, ValueError):
            pass
    return item



@st.cache_data(ttl=30, max_entries=768, show_spinner=False)
def _cached_select_query(query, params_json, user_scope, backend_key, database_key):
    """Cache read-only SELECT results briefly, partitioned by user and database."""
    params = json.loads(params_json)
    return db_execute(query, params, "all")


def _clear_finlife_read_cache():
    """Invalidate cached reads after any successful database mutation."""
    try:
        _cached_select_query.clear()
    except Exception:
        pass


def db_execute(query, params=None, fetch="none"):
    conn = db_connection()
    try:
        values = []
        for value in (params or []):
            if isinstance(value, (dict, list)):
                values.append(json.dumps(value, ensure_ascii=False))
            else:
                values.append(value)
        cur = conn.execute(_normalise_sql(query), values)
        if fetch == "one":
            result = _decode_row(cur.fetchone(), getattr(cur, "description", None))
        elif fetch == "all":
            result = [
                _decode_row(row, getattr(cur, "description", None))
                for row in cur.fetchall()
            ]
        else:
            result = getattr(cur, "rowcount", 0)
        command_match = re.match(r"\s*(INSERT|UPDATE|DELETE|REPLACE|CREATE|ALTER|DROP|TRUNCATE)\b", str(query), flags=re.IGNORECASE)
        if command_match:
            conn.commit()
            _clear_finlife_read_cache()
        # Read-only statements do not need an explicit commit. psycopg-pool
        # resets/rolls back the read transaction when the connection is returned.
        return result
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass
        raise
    finally:
        db_release(conn)


def db_select(table, columns="*", filters=None, order=None, limit=500):
    if table not in ALLOWED_TABLES:
        raise ValueError("Bảng dữ liệu không được phép.")
    if columns == "*":
        select_sql = "*"
    else:
        col_names = [x.strip() for x in columns.split(",")]
        if any(not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", x) for x in col_names):
            raise ValueError("Tên cột không hợp lệ.")
        select_sql = ", ".join(f'"{x}"' for x in col_names)
    query = f'SELECT {select_sql} FROM "{table}"'
    clauses, values = [], []
    if table in PERSONAL_TABLES:
        clauses.append("user_id = ?")
        values.append(require_authenticated_user())
    for method, args in (filters or []):
        if method != "eq" or len(args) != 2:
            raise ValueError("Bộ lọc chỉ hỗ trợ phép so sánh bằng.")
        col, value = args
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", col):
            raise ValueError("Tên cột lọc không hợp lệ.")
        clauses.append(f'"{col}" = ?')
        values.append(value)
    if clauses:
        query += " WHERE " + " AND ".join(clauses)
    if order:
        col, desc = order
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", col):
            raise ValueError("Tên cột sắp xếp không hợp lệ.")
        query += f' ORDER BY "{col}" {"DESC" if desc else "ASC"}'
    query += " LIMIT ?"
    values.append(max(1, min(int(limit), 2000)))
    # Explicit user scope is part of the cache key. This prevents a result read
    # for one FINLIFE profile from being reused for another profile.
    user_scope = str(st.session_state.get("user_id") or "__anonymous__")
    database_key = DATABASE_URL or TURSO_DATABASE_URL or LOCAL_DB_PATH
    params_json = json.dumps(values, ensure_ascii=False, default=str)
    return _cached_select_query(query, params_json, user_scope, DB_BACKEND, database_key)


def db_insert(table, payload):
    if table not in ALLOWED_TABLES:
        raise ValueError("Bảng dữ liệu không được phép.")
    if not payload:
        raise ValueError("Dữ liệu thêm đang trống.")
    # Copy first so caller-owned dictionaries are never mutated.
    payload = dict(payload)
    if table in PERSONAL_TABLES:
        current_uid = require_authenticated_user()
        if "user_id" in payload and str(payload["user_id"]) != current_uid:
            raise PermissionError("Không thể tạo dữ liệu cho tài khoản khác.")
        # Inject the authenticated owner BEFORE deriving SQL columns.
        payload["user_id"] = current_uid
    elif table != "users" and "user_id" in payload:
        raise PermissionError("Không được phép tạo dữ liệu ở bảng này.")
    cols = list(payload.keys())
    if any(not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", c) for c in cols):
        raise ValueError("Tên cột không hợp lệ.")
    quoted_cols = ", ".join(f'"{c}"' for c in cols)
    placeholders = ", ".join("?" for _ in cols)
    query = f'INSERT INTO "{table}" ({quoted_cols}) VALUES ({placeholders}) RETURNING *'
    values = [json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v for v in payload.values()]
    row = db_execute(query, values, "one")
    return [row] if row else []


def db_update(table, row_id, payload):
    if table not in ALLOWED_TABLES:
        raise ValueError("Bảng dữ liệu không được phép.")
    payload = dict(payload)
    if table == "users":
        where_sql = "id = ?"
        where_vals = [row_id]
    elif table in PERSONAL_TABLES:
        current_uid = require_authenticated_user()
        if "user_id" in payload and str(payload["user_id"]) != current_uid:
            raise PermissionError("Không thể chuyển dữ liệu sang hồ sơ khác.")
        # Ownership is enforced in WHERE; never allow it in SET.
        payload.pop("user_id", None)
        where_sql = "id = ? AND user_id = ?"
        where_vals = [row_id, current_uid]
    else:
        raise PermissionError("Không được phép cập nhật bảng này.")
    cols = list(payload.keys())
    if not cols or any(not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", c) for c in cols):
        raise ValueError("Dữ liệu cập nhật không hợp lệ.")
    sets = ", ".join(f'"{c}" = ?' for c in cols)
    query = f'UPDATE "{table}" SET {sets} WHERE {where_sql} RETURNING *'
    vals = [json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v for v in payload.values()]
    row = db_execute(query, vals + where_vals, "one")
    return [row] if row else []


def db_delete(table, row_id):
    if table not in ALLOWED_TABLES:
        raise ValueError("Bảng dữ liệu không được phép.")
    if table == "users":
        where = "id = ?"
        params = [row_id]
    elif table in PERSONAL_TABLES:
        where = "id = ? AND user_id = ?"
        params = [row_id, require_authenticated_user()]
    else:
        raise PermissionError("Không được phép xóa dữ liệu ở bảng này.")
    return db_execute(f'DELETE FROM "{table}" WHERE {where}', params)

def money(v):
    try:
        return f"{float(v):,.0f} đ".replace(",", ".")
    except Exception:
        return "0 đ"

def heading(title, desc=""):
    st.markdown(f'<div class="section-head">{title}</div>', unsafe_allow_html=True)
    if desc:
        st.markdown(f'<div class="section-desc">{desc}</div>', unsafe_allow_html=True)

def metrics(items):
    cols = st.columns(len(items))
    for col, (label, value, help_text) in zip(cols, items):
        col.metric(label, value, help=help_text)

def safe_float(value, default=0):
    try:
        return float(value or 0)
    except (ValueError, TypeError):
        return float(default)

def notify_error(prefix, exc):
    st.error(f"{prefix}: {str(exc)}")
    st.caption("Kiểm tra DATABASE_URL (Neon), cấu hình Turso nếu sử dụng, hoặc SQLite cục bộ khi chạy thử.")

def configure_cloudinary():
    if CLOUDINARY_CLOUD_NAME and CLOUDINARY_API_KEY and CLOUDINARY_API_SECRET:
        cloudinary.config(
            cloud_name=CLOUDINARY_CLOUD_NAME,
            api_key=CLOUDINARY_API_KEY,
            api_secret=CLOUDINARY_API_SECRET,
            secure=True
        )
        return True
    return False

def upload_private_image(uploaded, folder="images"):
    if uploaded is None:
        return None
    if uploaded.size > 5 * 1024 * 1024:
        st.error("Ảnh vượt quá giới hạn 5 MB.")
        return None
    if uploaded.type not in {"image/png", "image/jpeg", "image/webp"}:
        st.error("Chỉ chấp nhận PNG, JPG hoặc WEBP.")
        return None
    if not configure_cloudinary():
        st.error("Chưa cấu hình Cloudinary. Ảnh không được tải lên.")
        return None
    result = cloudinary.uploader.upload(
        uploaded.getvalue(),
        folder=f"financelife/{st.session_state.user_id}/{folder}",
        resource_type="image",
        type="authenticated",
        overwrite=False,
        unique_filename=True
    )
    return result.get("public_id")

def signed_image_url(public_id):
    if not public_id or not configure_cloudinary():
        return None
    try:
        url, _ = cloudinary_url(
            public_id, secure=True, type="authenticated",
            sign_url=True, resource_type="image"
        )
        return url
    except Exception:
        return None

def image_preview(public_id, width=220):
    url = signed_image_url(public_id)
    if url:
        st.image(url, width=width)

def insert_owned(table, fields):
    """Save a personal record under the currently signed-in account only."""
    payload = dict(fields)
    payload["user_id"] = st.session_state.user_id
    return db_insert(table, payload)


def load_active_profile(user_id=None):
    """Return the current profile's saved baseline inputs, or an empty mapping."""
    target_uid = str(user_id or st.session_state.get("user_id") or "")
    if not target_uid:
        return {}
    rows = db_select("profiles", filters=[("eq", ("user_id", target_uid))], limit=1)
    return rows[0] if rows else {}


def suggest_category_budgets(profile):
    """Create editable category estimates from the user's own profile amounts."""
    income = safe_float(profile.get("monthly_income"))
    fixed_pool = safe_float(profile.get("fixed_expenses"))
    flexible_pool = safe_float(profile.get("variable_budget"))
    if income > 0:
        if fixed_pool <= 0:
            fixed_pool = income * 0.50
        if flexible_pool <= 0:
            flexible_pool = income * 0.30
    essential_weights = {
        "Ăn uống": 0.30, "Nhà ở": 0.35, "Di chuyển": 0.10,
        "Sức khỏe": 0.05, "Giáo dục": 0.05, "Hóa đơn": 0.15,
    }
    flexible_weights = {
        "Mua sắm": 0.35, "Giải trí": 0.30, "Du lịch": 0.20, "Khác": 0.15,
    }
    result = {cat: fixed_pool * weight for cat, weight in essential_weights.items()}
    result.update({cat: flexible_pool * weight for cat, weight in flexible_weights.items()})
    family_support = safe_float(profile.get("family_support_monthly"))
    if family_support > 0:
        result["Hỗ trợ gia đình"] = family_support
    return result, fixed_pool, flexible_pool, max(0.0, income - fixed_pool - flexible_pool - family_support)


def save_tool_record(tool_key, title, payload):
    return insert_owned("tool_records", {
        "tool_key": tool_key, "title": title, "payload": payload
    })

def plot_pie(df, names, values, title):
    if df.empty:
        st.info("Chưa có dữ liệu để hiển thị.")
        return
    d = df.copy()
    d[values] = pd.to_numeric(d[values], errors="coerce").fillna(0)
    d = d[d[values] > 0]
    if d.empty:
        st.info("Chưa có dữ liệu lớn hơn 0 để vẽ biểu đồ.")
        return
    fig = px.pie(d, names=names, values=values, hole=.5, title=title)
    fig.update_layout(
        template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(9,20,42,0.72)",
        font=dict(family="Be Vietnam Pro", color="#EAF3FF"),
        title_font=dict(color="#F5F8FF", size=17),
        margin=dict(l=8,r=8,t=50,b=8), legend_title_text="",
    )
    st.plotly_chart(fig, use_container_width=True)

def plot_line(df, x, y, title):
    fig = px.line(df, x=x, y=y, markers=True, title=title)
    fig.update_layout(
        template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(9,20,42,0.72)",
        font=dict(family="Be Vietnam Pro", color="#EAF3FF"),
        title_font=dict(color="#F5F8FF", size=17),
        xaxis=dict(gridcolor="rgba(135,170,220,.16)", zerolinecolor="rgba(135,170,220,.2)"),
        yaxis=dict(gridcolor="rgba(135,170,220,.16)", zerolinecolor="rgba(135,170,220,.2)"),
        margin=dict(l=8,r=8,t=50,b=8),
    )
    st.plotly_chart(fig, use_container_width=True)

def load_ai_chat_history(limit=40):
    """Load chat messages only for the active personal profile."""
    rows = db_select(
        "tool_records", filters=[("eq", ("tool_key", "ai_chat_message"))],
        order=("created_at", True), limit=limit
    )
    messages = []
    for row in reversed(rows):
        payload = row.get("payload") or {}
        role = payload.get("role")
        content = payload.get("content")
        if role in {"user", "assistant"} and isinstance(content, str) and content.strip():
            messages.append({"role": role, "content": content})
    return messages

def save_ai_chat_message(role, content):
    """Persist a chat message in tool_records; insert_owned applies the active user_id."""
    return insert_owned("tool_records", {
        "tool_key": "ai_chat_message",
        "title": f"Chat {role} {datetime.now().strftime('%Y-%m-%d %H:%M:%S.%f')}",
        "payload": {"role": role, "content": str(content)},
        "created_at": datetime.now().isoformat(timespec="microseconds"),
    })

def clear_ai_chat_history():
    rows = db_select("tool_records", filters=[("eq", ("tool_key", "ai_chat_message"))], limit=500)
    for row in rows:
        db_delete("tool_records", row["id"])


def get_api_key():
    """Read Gemini API key from Streamlit Secrets or environment."""
    return _read_secret("GOOGLE_API_KEY", default="") or ""


def get_ai_client():
    api_key = get_api_key()
    if not api_key or genai is None:
        return None
    return genai.Client(api_key=api_key)


def build_gemini_financial_context(profile, transactions, budgets, goals):
    """Build a minimized financial context for the currently authenticated profile."""
    safe_profile_fields = (
        "monthly_income", "fixed_expenses", "variable_budget",
        "family_support_monthly", "monthly_debt_payment", "debt_balance",
        "savings_balance", "emergency_fund", "dependents",
        "children_count", "family_status", "income_source",
        "expense_source", "financial_priority",
    )
    safe_profile = {k: profile.get(k) for k in safe_profile_fields if k in (profile or {})}
    safe_transactions = []
    for row in (transactions or [])[:80]:
        safe_transactions.append({
            "date": row.get("transaction_date"),
            "type": row.get("kind"),
            "category": row.get("category"),
            "amount": safe_float(row.get("amount")),
        })
    safe_budgets = []
    for row in (budgets or [])[:40]:
        safe_budgets.append({
            "month": row.get("budget_month"),
            "category": row.get("category"),
            "planned_amount": safe_float(row.get("planned_amount")),
        })
    safe_goals = []
    for row in (goals or [])[:20]:
        safe_goals.append({
            "name": str(row.get("name") or "")[:100],
            "goal_type": row.get("goal_type"),
            "target_amount": safe_float(row.get("target_amount")),
            "saved_amount": safe_float(row.get("saved_amount")),
            "due_date": row.get("due_date"),
            "status": row.get("status"),
        })
    return {
        "profile_financial_summary": safe_profile,
        "recent_transactions": safe_transactions,
        "budgets": safe_budgets,
        "saving_goals": safe_goals,
        "currency": "VND",
        "today": date.today().isoformat(),
    }


def generate_gemini_financial_reply(question, profile, transactions, budgets, goals, history=None):
    """Generate a Vietnamese answer using Gemini and only current-profile financial data."""
    client = get_ai_client()
    if client is None:
        if genai is None:
            raise RuntimeError("Thiếu thư viện google-genai. Hãy triển khai lại requirements.txt.")
        raise RuntimeError("Chưa cấu hình GOOGLE_API_KEY trong Streamlit Secrets.")

    context = build_gemini_financial_context(profile or {}, transactions or [], budgets or [], goals or [])
    conversation = []
    for item in (history or [])[-10:]:
        role = "Người dùng" if item.get("role") == "user" else "Trợ lý"
        content = str(item.get("content") or "")[:1500]
        if content:
            conversation.append(f"{role}: {content}")

    system_prompt = (
        "Bạn là FINLIFE Gemini AI, trợ lý tài chính cá nhân nói tiếng Việt. "
        "Trả lời thân thiện, rõ ràng, có cấu trúc và ưu tiên số liệu trong ngữ cảnh. "
        "Đơn vị tiền là VND. Không tự bịa dữ liệu hoặc giao dịch; nếu thiếu dữ liệu, hãy nói rõ. "
        "Phân biệt giao dịch thực tế với số liệu người dùng khai báo trong hồ sơ. "
        "Không yêu cầu mật khẩu, mã hồ sơ, OTP hoặc API key. "
        "Không tự ý tạo, sửa hoặc xóa giao dịch; bạn chỉ phân tích và đề xuất. "
        "Không khẳng định là chuyên gia tư vấn đầu tư, thuế hoặc pháp lý; khi nói về đầu tư phải nêu rủi ro và không cam kết lợi nhuận. "
        "Chỉ sử dụng dữ liệu tài chính được cung cấp trong ngữ cảnh; không suy đoán dữ liệu cá nhân khác."
    )
    prompt = (
        f"{system_prompt}\n\n"
        f"DỮ LIỆU TÀI CHÍNH CỦA HỒ SƠ ĐANG ĐĂNG NHẬP (JSON):\n"
        f"{json.dumps(context, ensure_ascii=False, default=str)}\n\n"
        f"LỊCH SỬ HỘI THOẠI GẦN ĐÂY:\n{chr(10).join(conversation) if conversation else 'Chưa có.'}\n\n"
        f"CÂU HỎI HIỆN TẠI: {str(question)[:2500]}\n\n"
        "Hãy trả lời trực tiếp bằng tiếng Việt. Nếu có phép tính, trình bày kết quả và giả định ngắn gọn."
    )
    try:
        response = client.models.generate_content(model=GEMINI_MODEL, contents=prompt)
    except Exception as exc:
        raise RuntimeError(f"Gemini API không phản hồi: {str(exc)[:300]}") from exc
    answer = getattr(response, "text", None)
    if not answer or not str(answer).strip():
        raise RuntimeError("Gemini không trả về nội dung. Vui lòng thử lại sau.")
    return str(answer).strip()


def normalize_chat_text(value):
    """Normalize Vietnamese text so the local intent matcher is accent-insensitive."""
    value = unicodedata.normalize("NFD", str(value or "").lower())
    value = "".join(ch for ch in value if unicodedata.category(ch) != "Mn")
    return value.replace("đ", "d")


def generate_local_financial_reply(question, profile, transactions, budgets, goals):
    """Generate a transparent, rule-based reply from the active profile's own data.

    This is not a generative AI model and does not call any external API.
    """
    today = date.today()
    month_key = today.strftime("%Y-%m")
    month_rows = [
        row for row in (transactions or [])
        if str(row.get("transaction_date") or "").startswith(month_key)
    ]
    month_income = sum(
        safe_float(row.get("amount")) for row in month_rows
        if str(row.get("kind") or "").lower() == "income"
    )
    month_expense = sum(
        safe_float(row.get("amount")) for row in month_rows
        if str(row.get("kind") or "").lower() == "expense"
    )
    expense_by_category = {}
    income_by_category = {}
    for row in month_rows:
        kind = str(row.get("kind") or "").lower()
        category = str(row.get("category") or "Khác")
        amount = safe_float(row.get("amount"))
        if kind == "expense":
            expense_by_category[category] = expense_by_category.get(category, 0.0) + amount
        elif kind == "income":
            income_by_category[category] = income_by_category.get(category, 0.0) + amount

    declared_income = safe_float(profile.get("monthly_income"))
    fixed_expenses = safe_float(profile.get("fixed_expenses"))
    variable_budget = safe_float(profile.get("variable_budget"))
    family_support = safe_float(profile.get("family_support_monthly"))
    debt_payment = safe_float(profile.get("monthly_debt_payment"))
    debt_balance = safe_float(profile.get("debt_balance"))
    savings_balance = safe_float(profile.get("savings_balance"))
    emergency_fund = safe_float(profile.get("emergency_fund"))
    dependents = int(safe_float(profile.get("dependents")))
    children = int(safe_float(profile.get("children_count")))
    family_status = str(profile.get("family_status") or "Chưa khai báo")
    obligations = fixed_expenses + family_support + debt_payment

    # Profile values are shown as estimates, never silently counted as real transactions.
    actual_balance = month_income - month_expense
    category_lines = sorted(expense_by_category.items(), key=lambda item: item[1], reverse=True)
    budget_lines = []
    for row in budgets or []:
        category = str(row.get("category") or "Khác")
        planned = safe_float(row.get("planned_amount"))
        spent = expense_by_category.get(category, 0.0)
        remaining = planned - spent
        budget_lines.append((category, planned, spent, remaining))
    budget_total = sum(line[1] for line in budget_lines)

    goal_lines = []
    for goal in goals or []:
        target = safe_float(goal.get("target_amount"))
        saved = safe_float(goal.get("saved_amount"))
        remaining = max(target - saved, 0)
        progress = (saved / target * 100) if target > 0 else 0
        goal_lines.append((str(goal.get("name") or "Mục tiêu"), target, saved, remaining, progress))

    question_norm = normalize_chat_text(question)

    def common_summary():
        lines = [f"**Tình hình tài chính tháng {today.strftime('%m/%Y')} của hồ sơ hiện tại**"]
        lines.append(f"- Thu nhập đã ghi nhận: **{money(month_income)}**.")
        lines.append(f"- Chi tiêu đã ghi nhận: **{money(month_expense)}**.")
        lines.append(f"- Dòng tiền thực tế tạm tính: **{money(actual_balance)}**.")
        if not month_rows:
            lines.append("- Bạn chưa ghi nhận giao dịch trong tháng này; các số thực tế hiện bằng 0, không có nghĩa là bạn không có thu nhập hoặc chi phí.")
        if declared_income > 0:
            lines.append(f"- Thu nhập bình quân khai báo trong hồ sơ: **{money(declared_income)}/tháng** (mức tham khảo, không cộng vào giao dịch thực tế).")
        lines.append(f"- Nghĩa vụ định kỳ đã khai báo (chi phí cố định + hỗ trợ gia đình + trả nợ): **{money(obligations)}/tháng**.")
        if savings_balance or emergency_fund:
            lines.append(f"- Tiết kiệm hiện có: **{money(savings_balance)}**; quỹ dự phòng: **{money(emergency_fund)}**.")
        return "\n".join(lines)

    if any(term in question_norm for term in ["xin chao", "chao ban", "hello", "ban oi"]) or question_norm.strip() in {"hi", "hey"} or question_norm.strip().startswith("hi "):
        return (
            "Chào bạn! Mình là **Trợ lý tài chính FINLIFE**. Khi Gemini chưa được cấu hình, mình có thể trả lời một số câu hỏi cơ bản bằng quy tắc nội bộ.\n\n"
            "Bạn có thể hỏi về tổng quan tài chính, thu nhập, chi tiêu, ngân sách, tiết kiệm, nợ hoặc nghĩa vụ gia đình. Ví dụ: **‘Tháng này tôi chi nhiều nhất vào khoản nào?’**"
        )

    if any(term in question_norm for term in ["ngan sach", "vuot muc", "han muc", "con lai bao nhieu", "budget"]):
        if budget_lines:
            lines = ["**Tình hình ngân sách tháng hiện tại**"]
            for category, planned, spent, remaining in budget_lines:
                if remaining < 0:
                    status = f"đã vượt {money(abs(remaining))}"
                else:
                    status = f"còn {money(remaining)}"
                lines.append(f"- **{category}:** đã chi {money(spent)} / hạn mức {money(planned)}; {status}.")
            lines.append(f"\nTổng hạn mức đã lưu: **{money(budget_total)}**. Số liệu chi tiêu lấy từ các giao dịch bạn đã ghi trong tháng.")
            return "\n".join(lines)
        if declared_income > 0:
            return (
                "Bạn chưa lưu ngân sách cho tháng này. Dựa trên thu nhập bình quân đã khai báo "
                f"({money(declared_income)}/tháng), quy tắc tham khảo 50/30/20 tương ứng là: "
                f"50% nhu cầu thiết yếu **{money(declared_income * .5)}**, "
                f"30% mong muốn cá nhân **{money(declared_income * .3)}**, "
                f"20% tiết kiệm/trả nợ **{money(declared_income * .2)}**.\n\n"
                "Đây chỉ là mốc tham khảo. Hãy ưu tiên điều chỉnh theo chi phí cố định, khoản trả nợ và hỗ trợ gia đình trong hồ sơ."
            )
        return "Mình chưa thấy ngân sách đã lưu hoặc thu nhập khai báo. Bạn hãy cập nhật Hồ sơ cá nhân, sau đó mở mục Ngân sách cá nhân để tạo hạn mức."

    if any(term in question_norm for term in ["chi tieu", "khoan chi", "chi nhieu", "tieu nhieu", "danh muc chi", "tieu tien"]):
        if not category_lines:
            return f"{common_summary()}\n\nBạn chưa ghi nhận khoản chi nào trong tháng {today.strftime('%m/%Y')}. Hãy nhập chi tiêu ở mục **Chi tiêu của tôi** để mình xác định danh mục chi lớn nhất."
        top_category, top_amount = category_lines[0]
        lines = [f"**Phân tích chi tiêu tháng {today.strftime('%m/%Y')}**", f"- Tổng chi đã ghi nhận: **{money(month_expense)}**.", f"- Danh mục chi nhiều nhất: **{top_category} – {money(top_amount)}**.", "- Chi tiết theo danh mục:"]
        for category, amount in category_lines[:8]:
            share = amount / month_expense * 100 if month_expense else 0
            lines.append(f"  - {category}: {money(amount)} ({share:.1f}% tổng chi).")
        lines.append("\nGợi ý: kiểm tra các khoản chi lặp lại trong danh mục lớn nhất trước khi cắt giảm các nhu cầu thiết yếu.")
        return "\n".join(lines)

    if any(term in question_norm for term in ["tiet kiem", "muc tieu", "de danh", "tich luy"]):
        if not goal_lines:
            target_based_income = declared_income or month_income
            suggestion = f"Nếu dùng 20% thu nhập làm mốc tham khảo, số tiền tiết kiệm là {money(target_based_income * .2)}/tháng." if target_based_income > 0 else "Bạn hãy khai báo thu nhập và tạo mục tiêu tiết kiệm để hệ thống tính số tiền cần dành ra."
            return f"Tiền tiết kiệm hiện có trong hồ sơ: **{money(savings_balance)}**.\n\nBạn chưa tạo mục tiêu tiết kiệm nào. {suggestion}"
        lines = ["**Tiến độ mục tiêu tiết kiệm**"]
        for name, target, saved, remaining, progress in goal_lines[:10]:
            lines.append(f"- **{name}:** đã có {money(saved)}/{money(target)} ({progress:.1f}%); còn thiếu {money(remaining)}.")
        if declared_income > 0:
            lines.append(f"\nThu nhập bình quân trong hồ sơ là {money(declared_income)}/tháng. Hãy chọn mức tiết kiệm phù hợp sau khi trừ chi phí thiết yếu, hỗ trợ gia đình và trả nợ.")
        return "\n".join(lines)

    if any(term in question_norm for term in ["gia dinh", "co con", "nguoi phu thuoc", "ho tro gia dinh", "con cai"]):
        family_lines = ["**Các nghĩa vụ gia đình trong hồ sơ**", f"- Tình trạng gia đình: **{family_status}**.", f"- Số con: **{children}**.", f"- Số người phụ thuộc: **{dependents}**.", f"- Khoản hỗ trợ gia đình đã khai báo: **{money(family_support)}/tháng**.", f"- Chi phí cố định: **{money(fixed_expenses)}/tháng**.", f"- Trả nợ định kỳ: **{money(debt_payment)}/tháng**.", f"- Tổng nghĩa vụ định kỳ đã khai báo: **{money(obligations)}/tháng**."]
        if declared_income > 0:
            ratio = obligations / declared_income * 100
            family_lines.append(f"- Các nghĩa vụ này tương đương **{ratio:.1f}% thu nhập bình quân**.")
            if ratio >= 70:
                family_lines.append("\nTỷ lệ nghĩa vụ đang ở mức cao so với thu nhập khai báo. Bạn nên rà soát các khoản không thiết yếu và giữ lại quỹ dự phòng trước khi đặt mục tiêu chi tiêu mới.")
            elif ratio >= 45:
                family_lines.append("\nNghĩa vụ chiếm phần đáng kể thu nhập. Nên ưu tiên lập ngân sách cho các khoản bắt buộc trước, rồi mới phân bổ phần còn lại.")
            else:
                family_lines.append("\nTheo dữ liệu khai báo, nghĩa vụ định kỳ chưa chiếm phần lớn thu nhập. Hãy tiếp tục đối chiếu với chi tiêu thực tế hàng tháng.")
        return "\n".join(family_lines)

    if any(term in question_norm for term in ["no", "vay", "tra no", "du no"]):
        lines = ["**Tình hình nợ cá nhân**", f"- Tổng dư nợ khai báo: **{money(debt_balance)}**.", f"- Khoản trả nợ mỗi tháng: **{money(debt_payment)}**."]
        if declared_income > 0:
            debt_ratio = debt_payment / declared_income * 100
            lines.append(f"- Khoản trả nợ tương đương **{debt_ratio:.1f}% thu nhập bình quân**.")
            if debt_ratio > 35:
                lines.append("\nKhoản trả nợ đang chiếm tỷ trọng tương đối cao. Hãy ưu tiên đảm bảo khoản trả tối thiểu đúng hạn và hạn chế phát sinh nợ mới.")
            else:
                lines.append("\nHãy tiếp tục theo dõi tỷ lệ trả nợ so với thu nhập và tránh vay thêm khi dòng tiền chưa ổn định.")
        else:
            lines.append("\nBạn hãy khai báo thu nhập bình quân để FINANCELIFE tính tỷ lệ trả nợ trên thu nhập.")
        return "\n".join(lines)

    if any(term in question_norm for term in ["quy du phong", "khan cap", "du phong"]):
        monthly_need = fixed_expenses + family_support + debt_payment
        target_low = monthly_need * 3
        target_high = monthly_need * 6
        return (
            "**Đánh giá quỹ dự phòng**\n"
            f"- Quỹ dự phòng hiện có: **{money(emergency_fund)}**.\n"
            f"- Nghĩa vụ thiết yếu ước tính mỗi tháng (chi phí cố định + hỗ trợ gia đình + trả nợ): **{money(monthly_need)}**.\n"
            f"- Mốc tham khảo 3–6 tháng: **{money(target_low)} – {money(target_high)}**.\n\n"
            "Đây là mức tham khảo để lập kế hoạch, không phải yêu cầu bắt buộc. Nếu thu nhập không ổn định hoặc có người phụ thuộc, bạn có thể ưu tiên mục tiêu dự phòng cao hơn."
        )

    if any(term in question_norm for term in ["50/30/20", "phan bo", "chia thu nhap", "phan chia thu nhap"]):
        income_base = declared_income or month_income
        if income_base <= 0:
            return "Mình chưa có thu nhập bình quân trong hồ sơ hoặc giao dịch thu trong tháng. Hãy khai báo thu nhập để tính phân bổ 50/30/20."
        essential = income_base * .5
        wants = income_base * .3
        saving_debt = income_base * .2
        return (
            f"**Phân bổ tham khảo trên thu nhập {money(income_base)}/tháng**\n"
            f"- 50% nhu cầu thiết yếu: **{money(essential)}**.\n"
            f"- 30% mong muốn cá nhân: **{money(wants)}**.\n"
            f"- 20% tiết kiệm/trả nợ: **{money(saving_debt)}**.\n\n"
            f"Hồ sơ hiện khai báo chi phí cố định {money(fixed_expenses)}, hỗ trợ gia đình {money(family_support)} và trả nợ {money(debt_payment)} mỗi tháng. "
            "Nếu tổng các khoản bắt buộc vượt mốc 50%, hãy điều chỉnh tỷ lệ theo hoàn cảnh thực tế thay vì cố áp dụng máy móc."
        )

    if any(term in question_norm for term in ["thu nhap", "nguon thu", "kiem duoc bao nhieu"]):
        source = str(profile.get("income_source") or "Chưa khai báo")
        stability = str(profile.get("income_stability") or "Chưa khai báo")
        lines = ["**Thông tin thu nhập của hồ sơ**", f"- Thu nhập bình quân khai báo: **{money(declared_income)}/tháng**.", f"- Nguồn thu: **{source}**.", f"- Mức độ ổn định: **{stability}**.", f"- Tổng thu thực tế đã ghi nhận trong tháng: **{money(month_income)}**."]
        if not any(row.get("kind") == "income" for row in month_rows):
            lines.append("\nBạn chưa ghi nhận giao dịch thu nhập trong tháng. Số bình quân trong hồ sơ chỉ là thông tin nền.")
        return "\n".join(lines)

    # Default response: useful overview plus suggested questions within the implemented scope.
    suggestions = [
        "Tháng này tôi chi nhiều nhất vào khoản nào?",
        "Ngân sách tháng này còn bao nhiêu?",
        "Tôi nên phân bổ thu nhập theo 50/30/20 thế nào?",
        "Quỹ dự phòng của tôi nên ở mức bao nhiêu?",
        "Các khoản hỗ trợ gia đình chiếm bao nhiêu thu nhập?",
        "Tiến độ mục tiêu tiết kiệm của tôi ra sao?",
    ]
    return (
        f"{common_summary()}\n\n"
        "Mình hiện trả lời theo các nhóm nội dung đã lập trình sẵn, không tự tạo kiến thức ngoài dữ liệu. "
        "Bạn thử hỏi một trong các câu sau nhé:\n" + "\n".join(f"- {item}" for item in suggestions)
    )

PROFILE_CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # 32 chars; 16 chars = 80 bits


SESSION_TIMEOUT_MINUTES = 30

def clear_login_session():
    for key in list(st.session_state.keys()):
        del st.session_state[key]

def start_login_session(user_id):
    now = datetime.utcnow().isoformat(timespec="seconds")
    st.session_state.session_user_id = str(user_id)
    st.session_state.session_started_at = now
    st.session_state.last_activity_at = now

def login_session_expired():
    last = st.session_state.get("last_activity_at")
    if not last:
        return True
    try:
        return datetime.utcnow() - datetime.fromisoformat(str(last)) >= timedelta(minutes=SESSION_TIMEOUT_MINUTES)
    except (TypeError, ValueError):
        return True

def generate_profile_code():
    """Create a one-time personal-profile access code (80 bits of randomness)."""
    raw = "".join(secrets.choice(PROFILE_CODE_ALPHABET) for _ in range(16))
    return "FL-" + "-".join(raw[i:i + 4] for i in range(0, 16, 4))


def profile_code_lookup_key(code):
    """Validate a profile code and convert it to a one-way database lookup key."""
    compact = re.sub(r"[^A-Z0-9]", "", str(code or "").upper())
    if compact.startswith("FL"):
        compact = compact[2:]
    if len(compact) != 16 or any(ch not in PROFILE_CODE_ALPHABET for ch in compact):
        raise ValueError(
            "Mã hồ sơ không hợp lệ. Mã thật được FINANCELIFE tạo tự động và có dạng "
            "FL-ABCD-EFGH-JKLM-NPQR. Chuỗi FL-XXXX-... chỉ là ví dụ, không phải mã sử dụng được."
        )
    digest = hashlib.sha256(("FINANCELIFE-PROFILE-V1:" + compact).encode("utf-8")).hexdigest()
    # Reuse the existing users.email unique column without storing the real access code.
    return f"profile-{digest}@financelife.local"


def _activate_profile(user, code=None):
    st.session_state.user_id = str(user["id"])
    st.session_state.display_name = (user.get("display_name") or "Người dùng FINLIFE").strip()
    st.session_state.authenticated = True
    start_login_session(user["id"])
    st.session_state.current_page = "🏠 Dashboard"
    if code:
        st.session_state.profile_code_reveal = code
    else:
        # Never carry a newly issued code into a different existing profile.
        st.session_state.pop("profile_code_reveal", None)
    st.rerun()


def profile_display_name_exists(display_name, exclude_user_id=None):
    """Check display names case-insensitively, ignoring surrounding/repeated spaces."""
    cleaned = " ".join(str(display_name or "").split())
    if not cleaned:
        return False
    sql = "SELECT id FROM users WHERE lower(trim(display_name)) = lower(trim(%s))"
    params = [cleaned]
    if exclude_user_id is not None:
        sql += " AND id <> %s"
        params.append(str(exclude_user_id))
    return db_execute(sql + " LIMIT 1", params, "one") is not None


def create_personal_profile(display_name):
    # Always initialize the currently selected backend before the first users query.
    # This is intentionally not cached: DATABASE_URL may be added/changed in Secrets
    # between Streamlit reruns, and a cached SQLite initialization must not mask Neon.
    ensure_database_schema_once()
    display_name = " ".join(str(display_name or "").split())
    if len(display_name) < 2:
        raise ValueError("Vui lòng nhập tên hồ sơ từ 2 ký tự trở lên.")
    if profile_display_name_exists(display_name):
        raise ValueError("Tên hồ sơ này đã được sử dụng. Vui lòng chọn tên khác.")
    code = generate_profile_code()
    lookup_key = profile_code_lookup_key(code)
    # password_hash remains populated only for compatibility with databases created
    # by earlier email/password versions. The new flow never authenticates with it.
    internal_hash = "PROFILE_ONLY$" + secrets.token_urlsafe(48)
    rows = db_insert("users", {
        "email": lookup_key,
        "password_hash": internal_hash,
        "display_name": display_name,
    })
    if not rows:
        raise RuntimeError("Không tạo được hồ sơ. Vui lòng thử lại.")
    return rows[0], code


def open_personal_profile(code):
    # Ensure tables exist in the active backend before looking up a profile.
    ensure_database_schema_once()
    lookup_key = profile_code_lookup_key(code)
    user = db_execute(
        "SELECT id,display_name FROM users WHERE email=%s",
        [lookup_key], "one"
    )
    return user


def issue_new_profile_code(user_id):
    """Rotate the active profile code. The previous code stops working immediately."""
    code = generate_profile_code()
    lookup_key = profile_code_lookup_key(code)
    db_execute("UPDATE users SET email=%s WHERE id=%s", [lookup_key, str(user_id)])
    return code


def authenticate_legacy_user(email, password):
    """Only used once to move an old email/password account to a profile code."""
    normalized = str(email or "").strip().lower()
    user = db_execute(
        "SELECT id,email,password_hash,display_name FROM users WHERE email=%s",
        [normalized], "one"
    )
    if (not user or not user.get("password_hash")
            or str(user["password_hash"]).startswith("PROFILE_ONLY$")):
        return None
    try:
        valid = bcrypt.checkpw(str(password).encode("utf-8"), user["password_hash"].encode("utf-8"))
    except Exception:
        valid = False
    return user if valid else None


def migrate_legacy_account_to_profile(email, password):
    user = authenticate_legacy_user(email, password)
    if not user:
        raise ValueError("Email hoặc mật khẩu cũ không chính xác.")
    code = generate_profile_code()
    lookup_key = profile_code_lookup_key(code)
    internal_hash = "PROFILE_ONLY$" + secrets.token_urlsafe(48)
    db_execute(
        "UPDATE users SET email=%s,password_hash=%s WHERE id=%s",
        [lookup_key, internal_hash, user["id"]]
    )
    updated = db_execute(
        "SELECT id,display_name FROM users WHERE id=%s",
        [user["id"]], "one"
    )
    return updated, code

# =========================================================
# AUTOMATIC DATABASE SCHEMA INITIALIZATION (Neon / Turso / SQLite)
# Tables are created/updated by app.py so the GitHub project needs only 3 files.
# =========================================================
SQLITE_SCHEMA_SQL = r"""

CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    display_name TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS profiles (
    id TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    user_id TEXT NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    display_name TEXT NOT NULL DEFAULT '',
    avatar_path TEXT,
    age_range TEXT,
    occupation TEXT,
    income_source TEXT,
    income_stability TEXT,
    dependents INTEGER NOT NULL DEFAULT 0,
    family_status TEXT NOT NULL DEFAULT 'Chưa khai báo',
    children_count INTEGER NOT NULL DEFAULT 0,
    family_support_monthly REAL NOT NULL DEFAULT 0,
    monthly_income REAL NOT NULL DEFAULT 0,
    fixed_expenses REAL NOT NULL DEFAULT 0,
    variable_budget REAL NOT NULL DEFAULT 0,
    monthly_debt_payment REAL NOT NULL DEFAULT 0,
    debt_balance REAL NOT NULL DEFAULT 0,
    savings_balance REAL NOT NULL DEFAULT 0,
    emergency_fund REAL NOT NULL DEFAULT 0,
    financial_priority TEXT,
    goal_horizon TEXT,
    risk_profile TEXT,
    profile_note TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS transactions (
    id TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN ('income','expense')),
    amount REAL NOT NULL DEFAULT 0 CHECK (amount >= 0),
    category TEXT NOT NULL DEFAULT 'Khác',
    transaction_date TEXT NOT NULL DEFAULT CURRENT_DATE,
    note TEXT NOT NULL DEFAULT '',
    receipt_path TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS budgets (
    id TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    budget_month TEXT NOT NULL,
    category TEXT NOT NULL,
    planned_amount REAL NOT NULL DEFAULT 0 CHECK (planned_amount >= 0),
    note TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (user_id, budget_month, category)
);

CREATE TABLE IF NOT EXISTS goals (
    id TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    goal_type TEXT NOT NULL DEFAULT 'Khác',
    target_amount REAL NOT NULL DEFAULT 0 CHECK (target_amount >= 0),
    saved_amount REAL NOT NULL DEFAULT 0 CHECK (saved_amount >= 0),
    due_date TEXT,
    image_path TEXT,
    note TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS freelancer_clients (
    id TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    contact TEXT NOT NULL DEFAULT '',
    note TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS freelancer_projects (
    id TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    client_id TEXT REFERENCES freelancer_clients(id) ON DELETE SET NULL,
    name TEXT NOT NULL,
    project_value REAL NOT NULL DEFAULT 0 CHECK (project_value >= 0),
    paid_amount REAL NOT NULL DEFAULT 0 CHECK (paid_amount >= 0),
    deadline TEXT,
    status TEXT NOT NULL DEFAULT 'Mới',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS calendar_events (
    id TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    event_date TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'Khác',
    amount REAL NOT NULL DEFAULT 0,
    note TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS saving_challenges (
    id TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    target_amount REAL NOT NULL DEFAULT 0 CHECK (target_amount >= 0),
    saved_amount REAL NOT NULL DEFAULT 0 CHECK (saved_amount >= 0),
    start_date TEXT NOT NULL DEFAULT CURRENT_DATE,
    end_date TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Đang tham gia',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS tool_records (
    id TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    tool_key TEXT NOT NULL,
    title TEXT NOT NULL,
    payload TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS debt_accounts (
    id TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    lender TEXT NOT NULL DEFAULT '',
    original_amount REAL NOT NULL DEFAULT 0 CHECK (original_amount >= 0),
    current_balance REAL NOT NULL DEFAULT 0 CHECK (current_balance >= 0),
    annual_interest_rate REAL NOT NULL DEFAULT 0 CHECK (annual_interest_rate >= 0),
    monthly_payment REAL NOT NULL DEFAULT 0 CHECK (monthly_payment >= 0),
    due_day INTEGER NOT NULL DEFAULT 1,
    start_date TEXT,
    note TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'Đang trả',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS financial_habits (
    id TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'Quản lý tiền',
    target_per_week INTEGER NOT NULL DEFAULT 5,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS habit_logs (
    id TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    habit_id TEXT NOT NULL REFERENCES financial_habits(id) ON DELETE CASCADE,
    log_date TEXT NOT NULL DEFAULT CURRENT_DATE,
    completed INTEGER NOT NULL DEFAULT 1,
    note TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(user_id, habit_id, log_date)
);

CREATE INDEX IF NOT EXISTS idx_debts_user ON debt_accounts(user_id);
CREATE INDEX IF NOT EXISTS idx_habits_user ON financial_habits(user_id);
CREATE INDEX IF NOT EXISTS idx_habit_logs_user_date ON habit_logs(user_id, log_date DESC);

CREATE INDEX IF NOT EXISTS idx_transactions_user_date ON transactions(user_id, transaction_date DESC);
CREATE INDEX IF NOT EXISTS idx_budgets_user_month ON budgets(user_id, budget_month);
CREATE INDEX IF NOT EXISTS idx_goals_user ON goals(user_id);
CREATE INDEX IF NOT EXISTS idx_clients_user ON freelancer_clients(user_id);
CREATE INDEX IF NOT EXISTS idx_projects_user ON freelancer_projects(user_id);
CREATE INDEX IF NOT EXISTS idx_calendar_user_date ON calendar_events(user_id, event_date);
CREATE INDEX IF NOT EXISTS idx_challenges_user ON saving_challenges(user_id);
CREATE INDEX IF NOT EXISTS idx_tool_records_user_created ON tool_records(user_id, created_at DESC);

CREATE TABLE IF NOT EXISTS admin_audit_logs (
    id TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    action TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_admin_audit_created ON admin_audit_logs(created_at DESC);

"""


def initialize_database_schema():
    """Create FINLIFE tables in the active backend, explicitly using PostgreSQL public schema."""
    conn = db_connection()
    try:
        if DB_BACKEND == "sqlite":
            conn.execute("PRAGMA journal_mode = WAL")
        elif DB_BACKEND == "neon":
            # Neon roles may have a different default search_path. Pin all FINLIFE
            # tables to public so CREATE TABLE and later SELECT use the same schema.
            conn.execute("CREATE SCHEMA IF NOT EXISTS public")
            conn.execute("SET search_path TO public")
            conn.execute(_adapt_schema_sql("""CREATE TABLE IF NOT EXISTS public.users (
                id TEXT PRIMARY KEY DEFAULT (replace(gen_random_uuid()::text, '-', '')),
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                display_name TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )"""))
        for statement in SQLITE_SCHEMA_SQL.split(";"):
            statement = statement.strip()
            if statement:
                conn.execute(_adapt_schema_sql(statement))
        conn.commit()
        return True
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass
        raise
    finally:
        db_release(conn)


def migrate_local_sqlite_to_neon_once():
    """One-time, non-destructive import of an existing local SQLite DB into an empty Neon DB.

    This only runs when DATABASE_URL is configured and the local DB file is present.
    It never overwrites rows in Neon. If Neon already has users, it skips migration.
    """
    if DB_BACKEND != "neon" or not os.path.isfile(LOCAL_DB_PATH):
        return {"status": "not_needed", "copied": 0}

    source = sqlite3.connect(LOCAL_DB_PATH, timeout=30)
    source.row_factory = sqlite3.Row
    target = db_connection()
    tables = [
        "users", "profiles", "transactions", "budgets", "goals",
        "freelancer_clients", "freelancer_projects", "calendar_events",
        "saving_challenges", "tool_records", "debt_accounts",
        "financial_habits", "habit_logs", "admin_audit_logs"
    ]
    copied = 0
    try:
        target.execute("""CREATE TABLE IF NOT EXISTS finlife_migrations (
            migration_key TEXT PRIMARY KEY,
            completed_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
            rows_copied INTEGER NOT NULL DEFAULT 0
        )""")
        done = target.execute(
            "SELECT migration_key FROM finlife_migrations WHERE migration_key=%s",
            ("sqlite_to_neon_v1",)
        ).fetchone()
        if done:
            return {"status": "already_done", "copied": 0}

        existing_users = target.execute("SELECT COUNT(*) AS n FROM users").fetchone()["n"]
        if int(existing_users or 0) > 0:
            target.execute(
                "INSERT INTO finlife_migrations(migration_key, rows_copied) VALUES (%s,%s) ON CONFLICT DO NOTHING",
                ("sqlite_to_neon_v1_skipped_nonempty", 0)
            )
            target.commit()
            return {"status": "skipped_nonempty", "copied": 0}

        source_tables = {r[0] for r in source.execute(
            "SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        for table in tables:
            if table not in source_tables:
                continue
            rows = source.execute(f'SELECT * FROM "{table}"').fetchall()
            if not rows:
                continue
            columns = [d[0] for d in source.execute(f'SELECT * FROM "{table}" LIMIT 0').description]
            col_sql = ", ".join(f'"{c}"' for c in columns)
            placeholders = ", ".join(["%s"] * len(columns))
            insert_sql = f'INSERT INTO "{table}" ({col_sql}) VALUES ({placeholders}) ON CONFLICT DO NOTHING'
            for row in rows:
                target.execute(insert_sql, tuple(row[c] for c in columns))
                copied += 1
        target.execute(
            "INSERT INTO finlife_migrations(migration_key, rows_copied) VALUES (%s,%s) ON CONFLICT DO NOTHING",
            ("sqlite_to_neon_v1", copied)
        )
        target.commit()
        return {"status": "completed", "copied": copied}
    except Exception:
        target.rollback()
        raise
    finally:
        source.close()
        db_release(target)


def ensure_profile_family_columns():
    """Add family-context fields to older profile databases without losing existing data."""
    required_columns = {
        "family_status": "TEXT NOT NULL DEFAULT 'Chưa khai báo'",
        "children_count": "INTEGER NOT NULL DEFAULT 0",
        "family_support_monthly": "REAL NOT NULL DEFAULT 0",
    }
    try:
        if DB_BACKEND == "neon":
            rows = db_execute(
                "SELECT column_name AS name FROM information_schema.columns "
                "WHERE table_schema = current_schema() AND table_name = %s",
                ["profiles"], "all"
            )
        else:
            rows = db_execute("PRAGMA table_info(profiles)", fetch="all")
        existing = {str(row.get("name")) for row in rows}
    except Exception:
        existing = set()
    for column, definition in required_columns.items():
        if column in existing:
            continue
        try:
            db_execute(f'ALTER TABLE profiles ADD COLUMN "{column}" {definition}')
        except Exception as exc:
            # Another app worker may have applied the migration concurrently.
            if "duplicate column" not in str(exc).lower() and "already exists" not in str(exc).lower():
                raise

def ensure_budgets_table():
    """Repair older databases where the budgets table was not created."""
    db_execute(_adapt_schema_sql("""CREATE TABLE IF NOT EXISTS budgets (
        id TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
        user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        budget_month TEXT NOT NULL,
        category TEXT NOT NULL,
        planned_amount REAL NOT NULL DEFAULT 0 CHECK (planned_amount >= 0),
        note TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        UNIQUE (user_id, budget_month, category)
    )"""))
    db_execute("CREATE INDEX IF NOT EXISTS idx_budgets_user_month ON budgets(user_id, budget_month)")
    # A lightweight read verifies that the table exists before the app renders any page.
    db_execute("SELECT id, user_id, budget_month, category, planned_amount FROM budgets LIMIT 0", fetch="all")


@st.cache_resource(show_spinner=False)
def _ensure_schema_cached(backend_key, database_key):
    """Initialize schema once per configured backend/database, not on every rerun."""
    initialize_database_schema()
    migrate_local_sqlite_to_neon_once()
    ensure_budgets_table()
    ensure_profile_family_columns()
    return True


def ensure_database_schema_once():
    # Including backend and database identity prevents a cached SQLite success from
    # being reused after switching to Neon (or to another Neon project).
    database_key = DATABASE_URL or TURSO_DATABASE_URL or LOCAL_DB_PATH
    return _ensure_schema_cached(DB_BACKEND, database_key)

# =========================================================
# PERSONAL PROFILE ACCESS (NO REGULAR EMAIL/PASSWORD LOGIN)
# =========================================================
def profile_access_screen():
    with st.container(key="profile_access_layout"):
        st.markdown("""
        <div class="profile-access-hero">
          <div class="eyebrow">SMART PERSONAL FINANCE • YOUR MONEY, YOUR PLAN</div>
          <h1>FINLIFE</h1>
          <p class="lead">Quản lý dòng tiền, xây dựng mục tiêu và đưa ra quyết định tài chính tốt hơn — tất cả trong một không gian cá nhân.</p>
          <div class="hero-bottom"><span class="hero-pill">✦ Theo dõi thu – chi</span><span class="hero-pill">↗ Phân tích dòng tiền</span><span class="hero-pill">◎ Lập kế hoạch cá nhân</span></div>
          <div class="coin one">₫</div><div class="coin two">↗</div><div class="coin three">+</div>
          <div class="sparkline"><svg viewBox="0 0 220 74" aria-hidden="true"><path d="M4 61 L29 52 L48 56 L72 35 L91 42 L116 23 L137 31 L162 13 L183 20 L214 3"/></svg></div>
        </div>
        """, unsafe_allow_html=True)
        left,right=st.columns([1.04,.96],gap="large")
        with left:
            st.markdown("""
            <div class="profile-intro-card"><h3>✨ Tài chính cá nhân, rõ ràng hơn mỗi ngày</h3>
            <div class="intro-item"><span class="intro-icon">💰</span><span><b>Ghi nhận thu nhập và chi tiêu</b><br>Biết tiền đến từ đâu và đang được sử dụng như thế nào.</span></div>
            <div class="intro-item"><span class="intro-icon">📊</span><span><b>Kiểm soát ngân sách</b><br>Theo dõi hạn mức và nhận biết danh mục có nguy cơ vượt chi.</span></div>
            <div class="intro-item"><span class="intro-icon">🎯</span><span><b>Tiến gần mục tiêu</b><br>Lập kế hoạch tiết kiệm, theo dõi tiến độ và ưu tiên mục tiêu.</span></div>
            <div class="intro-item"><span class="intro-icon">📈</span><span><b>Hiểu sức khỏe tài chính</b><br>Xem báo cáo, dự báo dòng tiền và nhận gợi ý điều chỉnh.</span></div></div>
            <div class="profile-info-note">🔐 <b>Dữ liệu được lưu trực tuyến theo từng hồ sơ:</b> Khi đăng xuất hoặc đóng trình duyệt, giao dịch và kế hoạch vẫn được giữ nguyên. Dùng lại mã hồ sơ để tiếp tục.</div>
            <div class="profile-small-note">Bạn chỉ cần tạo hồ sơ một lần. Hãy lưu mã truy cập FINLIFE cấp; lần sau chọn “Mở hồ sơ đã có” và nhập mã đó.</div>
            """,unsafe_allow_html=True)
        with right:
            st.markdown("### Bắt đầu sử dụng")
            st.caption("Chọn một thao tác bên dưới để tiếp tục.")
            mode=st.radio(
                "Bạn muốn làm gì?",
                ["Tạo hồ sơ mới", "Mở hồ sơ đã có", "Đăng nhập Admin"],
                horizontal=True,
                key="profile_access_mode",
            )
            if mode=="Đăng nhập Admin":
                with st.form("finlife_admin_login_form"):
                    st.markdown("**Khu vực quản trị FINLIFE**")
                    admin_password=st.text_input("Mật khẩu Admin",type="password",placeholder="Nhập mật khẩu quản trị")
                    admin_submitted=st.form_submit_button("Đăng nhập Admin",type="primary",use_container_width=True)
                if admin_submitted:
                    # Admin password is configured only through Streamlit Secrets.
                    configured_admin_password = _read_secret("ADMIN_PASSWORD")
                    if not configured_admin_password:
                        st.error("Chưa cấu hình ADMIN_PASSWORD. Hãy thêm ADMIN_PASSWORD trong Streamlit Cloud → App settings → Secrets.")
                    elif secrets.compare_digest(str(admin_password).strip(), str(configured_admin_password).strip()):
                        # Authenticate locally from Streamlit Secrets first. Do not make
                        # the login button wait for Neon or an audit INSERT to complete.
                        st.session_state["is_admin"] = True
                        st.session_state["admin_login_at"] = datetime.utcnow().isoformat(timespec="seconds")
                        st.rerun()
                    else:
                        # Failed-login feedback must also be independent of database health.
                        st.error("Mật khẩu Admin không chính xác.")
            elif mode=="Tạo hồ sơ mới":
                with st.form("create_personal_profile_form"):
                    st.markdown("**Tạo hồ sơ mới**")
                    name=st.text_input("Tên hồ sơ",placeholder="Ví dụ: Nguyễn Minh Anh")
                    st.caption("Bạn có thể dùng tên thật hoặc tên gọi riêng.")
                    submitted=st.form_submit_button("✦  Tạo hồ sơ cá nhân",type="primary",use_container_width=True)
                if submitted:
                    try:
                        ensure_database_schema_once()
                        db_execute("SELECT 1 AS ok", fetch="one")
                        user,code=create_personal_profile(name)
                        _activate_profile(user,code)
                    except Exception as exc:
                        notify_error("Không tạo được hồ sơ",exc)
            elif mode=="Mở hồ sơ đã có":
                with st.form("open_personal_profile_form"):
                    st.markdown("**Đăng nhập hồ sơ đã có**")
                    code=st.text_input("Mã truy cập của bạn",placeholder="FL-XXXX-XXXX-XXXX-XXXX",help="Nhập mã FINLIFE đã cấp khi tạo hồ sơ.")
                    submitted=st.form_submit_button("Đăng nhập và tiếp tục",type="primary",use_container_width=True)
                if submitted:
                    try:
                        ensure_database_schema_once()
                        db_execute("SELECT 1 AS ok", fetch="one")
                        user=open_personal_profile(code)
                        if user:_activate_profile(user)
                        else:st.error("Không tìm thấy hồ sơ. Hãy kiểm tra lại mã bạn đã nhập.")
                    except Exception as exc:st.error(str(exc))
            else:
                st.caption("Đăng nhập quản trị viên.")
            st.markdown('<div class="profile-small-note">💡 <b>Mẹo:</b> Sau khi tạo hồ sơ, hãy sao chép mã được cấp và lưu ở nơi an toàn. Nếu đang ở trong hồ sơ nhưng mất mã, bạn có thể cấp lại mã trong thanh bên.</div>',unsafe_allow_html=True)


@st.cache_data(ttl=45, max_entries=256, show_spinner=False)
def _cached_admin_read(query, params_json, fetch, backend_key, database_key):
    params = json.loads(params_json)
    return db_execute(query, params, fetch=fetch)

def _admin_query(query, params=None, fetch="all"):
    """Run and briefly cache read-only admin queries; never cache mutations."""
    try:
        params_json = json.dumps(params or [], ensure_ascii=False, default=str)
        result = _cached_admin_read(
            str(query), params_json, fetch, DB_BACKEND,
            DATABASE_URL or TURSO_DATABASE_URL or LOCAL_DB_PATH
        )
        if fetch == "one":
            return result or {}
        return result or []
    except Exception:
        return {} if fetch == "one" else []


def _admin_count(table_name):
    # Table names are internal constants, never user input.
    row = _admin_query(f"SELECT COUNT(*) AS n FROM {table_name}", fetch="one")
    return int(row.get("n") or 0)


def admin_dashboard():
    """Read-only administration console. Personal notes, access codes and transaction titles are not exposed."""

    # Admin-only visual refresh: Aurora fintech style, without changing admin logic.
    st.markdown("""
    <style>
    /* Admin page visual layer */
    .stApp:has(.finlife-admin-shell) [data-testid="stMainBlockContainer"] {
        max-width: 100% !important;
        padding-top: 1.2rem !important;
    }
    .finlife-admin-shell {
        position: relative;
        overflow: hidden;
        padding: 26px 30px;
        margin: 0 0 22px 0;
        border: 1px solid rgba(110, 190, 235, .28);
        border-radius: 22px;
        background:
          radial-gradient(circle at 85% 18%, rgba(72, 194, 220, .22), transparent 28%),
          radial-gradient(circle at 8% 100%, rgba(110, 100, 220, .20), transparent 35%),
          linear-gradient(120deg, rgba(17, 43, 78, .96), rgba(9, 28, 51, .96));
        box-shadow: 0 16px 42px rgba(0, 0, 0, .20);
    }
    .finlife-admin-kicker {
        color: #85d9e8; font-size: .76rem; font-weight: 750;
        letter-spacing: .13em; text-transform: uppercase; margin-bottom: 8px;
    }
    .finlife-admin-title {
        color: #f1f7ff; font-size: clamp(1.55rem, 2.5vw, 2.25rem);
        line-height: 1.15; font-weight: 850; margin: 0;
    }
    .finlife-admin-subtitle {
        color: rgba(224, 239, 255, .76); font-size: .92rem;
        margin-top: 9px; max-width: 760px;
    }
    .finlife-admin-chip {
        display: inline-flex; align-items: center; gap: 7px;
        margin-top: 16px; padding: 7px 12px; border-radius: 999px;
        color: #c7f5ec; font-size: .76rem; font-weight: 700;
        background: rgba(45, 180, 151, .13);
        border: 1px solid rgba(100, 220, 190, .24);
    }
    [data-testid="stMetric"] {
        padding: 16px 18px !important;
        border-radius: 16px !important;
        border: 1px solid rgba(112, 169, 220, .25) !important;
        background: linear-gradient(145deg, rgba(26, 55, 91, .78), rgba(14, 34, 63, .84)) !important;
        box-shadow: 0 8px 24px rgba(0,0,0,.12) !important;
        min-height: 105px;
    }
    [data-testid="stMetricLabel"] { color: #c5d9ef !important; font-weight: 650 !important; }
    [data-testid="stMetricValue"] { color: #f3f8ff !important; font-weight: 850 !important; }
    [data-testid="stMetricDelta"] { font-weight: 700 !important; }
    .stApp [data-testid="stSelectbox"] > label,
    .stApp [data-testid="stTextInput"] > label { color: #d8e8fa !important; font-weight: 700 !important; }
    .stApp [data-testid="stSelectbox"] div[data-baseweb="select"] > div {
        border-radius: 11px !important;
        border-color: rgba(132, 184, 225, .42) !important;
        background: rgba(15, 34, 62, .78) !important;
    }
    .stApp [data-testid="stAlert"] { border-radius: 14px !important; }
    .stApp [data-testid="stDataFrame"],
    .stApp [data-testid="stTable"] {
        border: 1px solid rgba(112, 169, 220, .22) !important;
        border-radius: 14px !important;
        overflow: hidden;
    }
    .stApp div[data-testid="stPlotlyChart"] {
        padding: 10px 12px 4px 12px;
        border: 1px solid rgba(112, 169, 220, .20);
        border-radius: 16px;
        background: rgba(13, 31, 57, .42);
    }
    .stApp h2, .stApp h3 { color: #eaf4ff !important; font-weight: 800 !important; }
    .stApp [data-testid="stButton"] button,
    .stApp [data-testid="stDownloadButton"] button {
        border-radius: 11px !important;
        font-weight: 700 !important;
        transition: transform .16s ease, box-shadow .16s ease;
    }
    .stApp [data-testid="stButton"] button:hover,
    .stApp [data-testid="stDownloadButton"] button:hover {
        transform: translateY(-1px);
        box-shadow: 0 7px 20px rgba(40, 170, 210, .18);
    }
    @media (max-width: 760px) {
        .finlife-admin-shell { padding: 20px; border-radius: 17px; }
        [data-testid="stMetric"] { padding: 12px !important; min-height: 90px; }
    }
    </style>
    """, unsafe_allow_html=True)

    st.markdown("""
    <section class="finlife-admin-shell">
      <div class="finlife-admin-kicker">FINLIFE · ADMIN CONSOLE</div>
      <div class="finlife-admin-title">Trung tâm quản trị</div>
      <div class="finlife-admin-subtitle">Theo dõi hoạt động, phân tích tài chính và kiểm tra sức khỏe hệ thống trong một không gian quản trị thống nhất.</div>
      <div class="finlife-admin-chip">● Hệ thống quản trị · Chế độ chỉ đọc</div>
    </section>
    """, unsafe_allow_html=True)
    st.caption("Thống kê tổng hợp • Chỉ đọc dữ liệu nghiệp vụ")
    top_left, top_right = st.columns([5, 1])
    with top_right:
        if st.button("Đăng xuất Admin", key="finlife_admin_logout", use_container_width=True):
            # Logout is local and must remain responsive even when Neon is unavailable.
            st.session_state.pop("is_admin", None)
            st.session_state.pop("admin_login_at", None)
            st.rerun()

    try:
        with st.spinner("Đã xác thực Admin. Đang kết nối cơ sở dữ liệu và tải bảng điều khiển..."):
            ensure_database_schema_once()
            started = datetime.now()
            db_execute("SELECT 1 AS ok", fetch="one")
            db_latency_ms = (datetime.now() - started).total_seconds() * 1000
    except Exception as exc:
        st.error("FINLIFE ADMIN chưa kết nối được cơ sở dữ liệu.")
        st.warning(
            "Neon Free có thể đang khởi động lại sau thời gian không hoạt động. "
            "Ứng dụng đã chờ kết nối và thử lại. Hãy thử kết nối lại sau vài giây."
        )
        st.caption(f"Chi tiết kỹ thuật: {type(exc).__name__}: {str(exc)[:300]}")
        col_retry, col_help = st.columns([1, 3])
        with col_retry:
            if st.button("↻ Thử kết nối lại", key="admin_retry_neon", use_container_width=True):
                _reset_neon_pool()
                st.rerun()
        with col_help:
            st.caption("Nếu lỗi lặp lại, kiểm tra Neon Dashboard → Branch production → Compute có trạng thái Active và kiểm tra DATABASE_URL trong Streamlit Secrets.")
        return

    # Date filter shared by analytics sections: forward-looking window from today.
    f1, f2, f3 = st.columns([1, 1, 1.4])
    today = date.today()
    period_days = {"7 ngày tới": 7, "30 ngày tới": 30, "90 ngày tới": 90, "6 tháng tới": 183, "12 tháng tới": 365}
    with f1:
        period = st.selectbox(
            "Khoảng thời gian",
            list(period_days.keys()),
            index=4,
            key="admin_period",
            help="Khoảng thời gian tính từ hôm nay trở đi; phù hợp để xem các khoản thu/chi dự kiến nếu ứng dụng có lưu ngày tương lai.",
        )
    start_date = today
    end_date = today + timedelta(days=period_days[period])
    with f2:
        st.metric("Từ ngày", start_date.strftime("%d/%m/%Y"))
    with f3:
        st.metric("Đến ngày", end_date.strftime("%d/%m/%Y"))
    st.caption("Đang xem khoảng thời gian tương lai. Giao dịch thực tế đã phát sinh trong quá khứ sẽ không nằm trong khoảng lọc này.")
    date_clause = " AND date(transaction_date) >= date(?) AND date(transaction_date) <= date(?)"
    date_params = [start_date.isoformat(), end_date.isoformat()]

    users_n = _admin_count("users")
    profiles_n = _admin_count("profiles")
    tx_total = _admin_query("SELECT COUNT(*) AS n FROM transactions WHERE 1=1" + date_clause, date_params, "one").get("n", 0)
    income_row = _admin_query("SELECT COALESCE(SUM(amount),0) AS n FROM transactions WHERE kind='income'" + date_clause, date_params, "one")
    expense_row = _admin_query("SELECT COALESCE(SUM(amount),0) AS n FROM transactions WHERE kind='expense'" + date_clause, date_params, "one")
    income_total = safe_float(income_row.get("n"))
    expense_total = safe_float(expense_row.get("n"))
    active_users = _admin_query("SELECT COUNT(DISTINCT user_id) AS n FROM transactions WHERE 1=1" + date_clause, date_params, "one").get("n", 0)
    new_users = _admin_query("SELECT COUNT(*) AS n FROM users WHERE date(created_at) >= date(?) AND date(created_at) <= date(?)", [start_date.isoformat(), end_date.isoformat()], "one").get("n", 0)

    st.subheader("Tổng quan hệ thống")
    k1,k2,k3,k4 = st.columns(4)
    k1.metric("Tài khoản", f"{users_n:,}")
    k2.metric("Hồ sơ", f"{profiles_n:,}")
    k3.metric("Giao dịch trong kỳ", f"{int(tx_total or 0):,}")
    k4.metric("Người dùng có giao dịch", f"{int(active_users or 0):,}")
    k5,k6,k7,k8 = st.columns(4)
    k5.metric("Người dùng mới", f"{int(new_users or 0):,}")
    k6.metric("Tổng thu", money(income_total))
    k7.metric("Tổng chi", money(expense_total))
    k8.metric("Dòng tiền ròng", money(income_total-expense_total), delta=money(income_total-expense_total))

    admin_sections = ["📊 Tổng quan", "👥 Người dùng", "💰 Tài chính", "🧩 Tính năng", "🖥️ Hệ thống", "📁 Báo cáo", "🔐 Bảo mật"]
    admin_section = st.selectbox("Khu vực quản trị", admin_sections, key="admin_section")

    if admin_section == "📊 Tổng quan":
            st.subheader("Xu hướng giao dịch")
            trend = _admin_query("""SELECT date(transaction_date) AS ngay,
                SUM(CASE WHEN kind='income' THEN amount ELSE 0 END) AS thu,
                SUM(CASE WHEN kind='expense' THEN amount ELSE 0 END) AS chi,
                COUNT(*) AS so_giao_dich
                FROM transactions WHERE 1=1""" + date_clause + " GROUP BY date(transaction_date) ORDER BY ngay", date_params)
            if trend:
                trend_df = pd.DataFrame(trend)
                trend_df["ngay"] = pd.to_datetime(trend_df["ngay"], errors="coerce")
                st.plotly_chart(px.line(trend_df, x="ngay", y=["thu", "chi"], markers=True, title="Thu nhập và chi tiêu theo ngày"), use_container_width=True)
                st.plotly_chart(px.bar(trend_df, x="ngay", y="so_giao_dich", title="Số giao dịch theo ngày"), use_container_width=True)
            else:
                st.info("Chưa có dữ liệu giao dịch trong khoảng thời gian đã chọn.")
            c1,c2 = st.columns(2)
            c1.metric("Mục tiêu tiết kiệm", _admin_count("goals"))
            c2.metric("Thử thách tiết kiệm", _admin_count("saving_challenges"))

    if admin_section == "👥 Người dùng":
            st.subheader("Quản lý và mức độ hoạt động tài khoản")
            user_rows = _admin_query("""SELECT u.display_name AS ten_hien_thi, date(u.created_at) AS ngay_tao,
                COUNT(DISTINCT t.id) AS so_giao_dich,
                MAX(date(t.transaction_date)) AS giao_dich_gan_nhat
                FROM users u LEFT JOIN transactions t ON t.user_id=u.id
                GROUP BY u.id, u.display_name, u.created_at ORDER BY u.created_at DESC LIMIT 500""")
            if user_rows:
                users_df = pd.DataFrame(user_rows)
                search_user = st.text_input("Tìm theo tên hiển thị", key="admin_user_search")
                if search_user.strip():
                    users_df = users_df[users_df["ten_hien_thi"].fillna("").str.contains(search_user.strip(), case=False, na=False)]
                st.caption("Chỉ hiển thị tên, ngày tạo và số liệu hoạt động; không hiển thị email, mã truy cập hoặc ghi chú cá nhân.")
                st.dataframe(users_df, use_container_width=True, hide_index=True)
            else:
                st.info("Chưa có tài khoản để hiển thị.")

    if admin_section == "💰 Tài chính":
            st.subheader("Phân tích thu – chi")
            c1,c2 = st.columns(2)
            c1.metric("Tổng thu trong kỳ", money(income_total))
            c2.metric("Tổng chi trong kỳ", money(expense_total))
            category_rows = _admin_query("""SELECT category AS danh_muc, kind AS loai, SUM(amount) AS tong_tien, COUNT(*) AS so_lan
                FROM transactions WHERE 1=1""" + date_clause + " GROUP BY category, kind ORDER BY tong_tien DESC", date_params)
            if category_rows:
                category_df = pd.DataFrame(category_rows)
                st.plotly_chart(px.bar(category_df, x="danh_muc", y="tong_tien", color="loai", barmode="group", title="Giá trị theo danh mục"), use_container_width=True)
                st.dataframe(category_df, use_container_width=True, hide_index=True)
            debt_row = _admin_query("SELECT COALESCE(SUM(current_balance),0) AS balance, COUNT(*) AS n FROM debt_accounts", fetch="one")
            goal_row = _admin_query("SELECT COALESCE(SUM(target_amount),0) AS target, COALESCE(SUM(saved_amount),0) AS saved, COUNT(*) AS n FROM goals", fetch="one")
            b1,b2,b3 = st.columns(3)
            b1.metric("Dư nợ được ghi nhận", money(safe_float(debt_row.get("balance"))))
            b2.metric("Tổng mục tiêu", int(goal_row.get("n") or 0))
            b3.metric("Đã tích lũy cho mục tiêu", money(safe_float(goal_row.get("saved"))))

    if admin_section == "🧩 Tính năng":
            st.subheader("Mức độ sử dụng các công cụ")
            feature_tables = {
                "Expense Tracker": ("transactions", "Giao dịch"),
                "Ngân sách": ("budgets", "Ngân sách"),
                "Dream Goals": ("goals", "Mục tiêu"),
                "Freelancer Clients": ("freelancer_clients", "Khách hàng freelancer"),
                "Freelancer Projects": ("freelancer_projects", "Dự án freelancer"),
                "Financial Calendar": ("calendar_events", "Sự kiện lịch"),
                "Saving Challenge": ("saving_challenges", "Thử thách tiết kiệm"),
                "AI / Công cụ tài chính": ("tool_records", "Lượt lưu công cụ"),
                "Debt Management": ("debt_accounts", "Hồ sơ khoản nợ"),
                "Financial Habit Tracker": ("financial_habits", "Thói quen tài chính"),
                "Habit Logs": ("habit_logs", "Lượt ghi nhận thói quen"),
            }
            feature_data = [{"Tính năng": label, "Số bản ghi": _admin_count(table)} for label, (table, _) in feature_tables.items()]
            feature_df = pd.DataFrame(feature_data).sort_values("Số bản ghi", ascending=False)
            st.plotly_chart(px.bar(feature_df, x="Tính năng", y="Số bản ghi", title="Mức độ sử dụng tính năng"), use_container_width=True)
            st.dataframe(feature_df, use_container_width=True, hide_index=True)
            st.caption("Số liệu là số bản ghi hiện có trong cơ sở dữ liệu, không phải số người dùng duy nhất.")

    if admin_section == "🖥️ Hệ thống":
            st.subheader("Sức khỏe vận hành")
            health1,health2,health3 = st.columns(3)
            health1.metric("Database", "Kết nối tốt", delta="Online")
            health2.metric("Độ trễ truy vấn", f"{db_latency_ms:.1f} ms")
            health3.metric("Bản ghi giao dịch", f"{_admin_count('transactions'):,}")
            table_names = ["users", "profiles", "transactions", "budgets", "goals", "calendar_events", "saving_challenges", "tool_records", "debt_accounts", "financial_habits", "habit_logs"]
            table_health = pd.DataFrame([{"Bảng dữ liệu": name, "Số bản ghi": _admin_count(name), "Trạng thái": "Sẵn sàng"} for name in table_names])
            st.dataframe(table_health, use_container_width=True, hide_index=True)
            st.info("Streamlit Community Cloud không cung cấp đầy đủ chỉ số CPU/RAM hoặc uptime tiến trình qua app. Màn hình này chỉ báo cáo trạng thái truy vấn và dữ liệu mà ứng dụng có thể kiểm tra.")

    if admin_section == "📁 Báo cáo":
            st.subheader("Xuất báo cáo")
            report_rows = _admin_query("""SELECT date(transaction_date) AS ngay, kind AS loai, category AS danh_muc,
                SUM(amount) AS tong_tien, COUNT(*) AS so_giao_dich
                FROM transactions WHERE 1=1""" + date_clause + " GROUP BY date(transaction_date), kind, category ORDER BY ngay DESC", date_params)
            if report_rows:
                report_df = pd.DataFrame(report_rows)
                st.dataframe(report_df, use_container_width=True, hide_index=True)
                st.download_button("⬇️ Tải báo cáo giao dịch (CSV)", report_df.to_csv(index=False).encode("utf-8-sig"), file_name=f"finlife_report_{today.isoformat()}.csv", mime="text/csv", use_container_width=True)
            else:
                st.info("Chưa có dữ liệu để xuất báo cáo.")
            summary_df = pd.DataFrame([{"Chỉ số": "Tài khoản", "Giá trị": users_n}, {"Chỉ số": "Hồ sơ", "Giá trị": profiles_n}, {"Chỉ số": "Giao dịch trong kỳ", "Giá trị": int(tx_total or 0)}, {"Chỉ số": "Tổng thu", "Giá trị": income_total}, {"Chỉ số": "Tổng chi", "Giá trị": expense_total}, {"Chỉ số": "Dòng tiền ròng", "Giá trị": income_total-expense_total}])
            st.download_button("⬇️ Tải báo cáo tổng quan (CSV)", summary_df.to_csv(index=False).encode("utf-8-sig"), file_name=f"finlife_summary_{today.isoformat()}.csv", mime="text/csv", use_container_width=True)

    if admin_section == "🔐 Bảo mật":
            st.subheader("Bảo mật và quyền riêng tư")
            st.success("Admin đang ở chế độ chỉ đọc. Không có thao tác xóa, sửa hoặc xem mã truy cập hồ sơ.")
            st.markdown("**Các giới hạn hiện tại**")
            st.markdown("- Không hiển thị email, mã hồ sơ, mật khẩu băm hoặc ghi chú cá nhân.\n- Không hiển thị tiêu đề, nội dung ghi chú hoặc chứng từ giao dịch riêng lẻ.\n- Các báo cáo tài chính chỉ ở dạng tổng hợp theo thời gian và danh mục.\n- Nhật ký đăng nhập Admin chưa được lưu bền vững; có thể bổ sung bảng audit riêng ở giai đoạn tiếp theo.")
            st.subheader("Nhật ký truy cập Admin")
            audit_rows = _admin_query("SELECT action AS thao_tac, created_at AS thoi_gian FROM admin_audit_logs ORDER BY created_at DESC LIMIT 100")
            if audit_rows:
                st.dataframe(pd.DataFrame(audit_rows), use_container_width=True, hide_index=True)
            else:
                st.info("Chưa có nhật ký Admin.")
            st.caption("Mật khẩu Admin được quản lý trong Streamlit Secrets bằng biến ADMIN_PASSWORD; không lưu mật khẩu mặc định trong mã nguồn.")



    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False

    # Streamlit updates this timestamp on user interactions/reruns. Stored finance data
    # lives in Turso and is not tied to this temporary browser session.
    if st.session_state.get("authenticated"):
        active_uid = str(st.session_state.get("user_id") or "")
        session_uid = str(st.session_state.get("session_user_id") or "")
        if not active_uid or active_uid != session_uid or login_session_expired():
            clear_login_session()
            st.session_state.authenticated = False
            st.info("Phiên đăng nhập đã hết hạn do không hoạt động. Dữ liệu vẫn được lưu; hãy đăng nhập lại bằng mã hồ sơ.")
            profile_access_screen()
            st.stop()
        st.session_state.last_activity_at = datetime.utcnow().isoformat(timespec="seconds")

    if not st.session_state.authenticated:
        profile_access_screen()
        st.stop()

    # Initialize and verify the database only after a profile has been opened.
    try:
        ensure_database_schema_once()
        db_execute("SELECT 1 AS ok", fetch="one")
    except Exception as e:
        st.error("Không thể kết nối cơ sở dữ liệu cho hồ sơ hiện tại.")
        st.caption("Kiểm tra App → Settings → Secrets. Để lưu dữ liệu lâu dài trên Streamlit Cloud, hãy khai báo DATABASE_URL của Neon. Nếu dùng Turso, cần cả TURSO_DATABASE_URL và TURSO_AUTH_TOKEN.")
        st.caption(
            "Backend hiện tại: " + {"neon": "Neon PostgreSQL", "turso": "Turso", "sqlite": "SQLite cục bộ"}.get(DB_BACKEND, DB_BACKEND)
        )
        st.code(f"{type(e).__name__}: {e}")
        if st.button("Thử kết nối lại", key="retry_database_connection"):
            st.rerun()
        st.stop()

    # Confirm that the profile still exists before loading private data.
    try:
        current_user = db_execute(
            "SELECT id,display_name FROM users WHERE id=%s",
            [st.session_state.user_id], "one"
        )
        if not current_user:
            st.session_state.authenticated = False
            st.rerun()
        st.session_state.display_name = current_user.get("display_name") or st.session_state.get("display_name") or "Người dùng FINLIFE"
    except Exception as exc:
        st.session_state.authenticated = False
        st.warning("Không mở được hồ sơ hiện tại. Vui lòng nhập lại mã hồ sơ.")
        st.caption(f"Chi tiết kỹ thuật: {type(exc).__name__}: {exc}")
        if st.button("Quay lại màn hình hồ sơ"):
            st.rerun()
        st.stop()


# =========================================================
# FINLIFE VIEWPORT / ADMIN LAYOUT FIX
# Must execute BEFORE Admin routing (Admin calls st.stop()).
# =========================================================
st.markdown(r"""
<style>
/* Prevent page-level horizontal overflow without clipping vertical content. */
html, body, #root, .stApp,
[data-testid="stAppViewContainer"],
[data-testid="stMain"],
[data-testid="stMainBlockContainer"] {
  width: 100% !important;
  max-width: 100% !important;
  min-width: 0 !important;
  box-sizing: border-box !important;
}
html, body {
  margin: 0 !important;
  padding: 0 !important;
  overflow-x: hidden !important;
  background: #071326 !important;
}
#root, #root > div, .stApp,
[data-testid="stAppViewContainer"] {
  overflow-x: clip !important;
}
/* Use the full available viewport instead of a narrow centered content column. */
[data-testid="stMainBlockContainer"],
[data-testid="stMain"] > div,
.stApp .block-container {
  width: 100% !important;
  max-width: none !important;
  margin-left: auto !important;
  margin-right: auto !important;
  padding-left: clamp(18px, 2.4vw, 42px) !important;
  padding-right: clamp(18px, 2.4vw, 42px) !important;
  box-sizing: border-box !important;
}
/* Keep Streamlit's scrollable page behavior; do not constrain page height. */
[data-testid="stAppViewContainer"],
[data-testid="stMain"],
[data-testid="stMainBlockContainer"] {
  height: auto !important;
  min-height: 100vh !important;
  overflow-y: visible !important;
}
/* Correct the oversized Aurora pseudo-element that extended beyond the viewport. */
html body::before {
  inset: 0 !important;
  max-width: 100vw !important;
  max-height: 100vh !important;
  overflow: hidden !important;
  pointer-events: none !important;
}
html body::after {
  inset: 0 !important;
  max-width: 100vw !important;
  max-height: 100vh !important;
  pointer-events: none !important;
}
/* Do not let decorative layers create a second horizontal scrollbar. */
#root::before, #root::after,
.stApp::before, .stApp::after,
[data-testid="stAppViewContainer"]::before,
[data-testid="stAppViewContainer"]::after {
  max-width: 100vw !important;
  pointer-events: none !important;
}
/* Keep tables independently scrollable if their columns need more width. */
[data-testid="stDataFrame"],
[data-testid="stTable"] {
  max-width: 100% !important;
}
/* Responsive padding */
@media (max-width: 760px) {
  [data-testid="stMainBlockContainer"],
  [data-testid="stMain"] > div,
  .stApp .block-container {
    padding-left: 14px !important;
    padding-right: 14px !important;
  }
}
</style>
""", unsafe_allow_html=True)


# Admin routing must run at module level, before the personal-profile gate.
# Otherwise a successful Admin login is sent back to the profile access screen.
if st.session_state.get("is_admin"):
    admin_dashboard()
    st.stop()

# Authentication boundary: do not render the personal sidebar or any private
# navigation when no profile is active. Keep this at module level, before NAV_GROUPS.
if not st.session_state.get("authenticated") or not st.session_state.get("user_id"):
    st.session_state["authenticated"] = False
    profile_access_screen()
    st.stop()

# =========================================================
# PERSONAL NAVIGATION – vertical button menu like the reference image
# =========================================================
NAV_GROUPS = [
    ("QUẢN LÝ THU CHI", [
        ("＋  Ghi nhận thu nhập", "💰 Ghi nhận thu nhập"),
        ("－  Ghi nhận chi tiêu", "🧾 Ghi nhận chi tiêu"),
        ("▤  Lịch sử thu – chi", "📚 Lịch sử thu – chi"),
        ("↻  Thu chi định kỳ", "🔁 Thu chi định kỳ"),
    ]),
    ("KẾ HOẠCH TÀI CHÍNH", [
        ("✦  Kế hoạch tổng hợp", "🧭 Kế hoạch tài chính tổng hợp"),
        ("▦  Ngân sách cá nhân", "📊 Ngân sách cá nhân"),
        ("◎  Mục tiêu tiết kiệm", "🌈 Dream Goals"),
        ("🎯  Ưu tiên mục tiêu", "🎯 Goal Priority Planner"),
        ("▣  Quản lý khoản nợ", "💳 Debt Manager"),
        ("◉  Quỹ dự phòng & tài sản ròng", "🛟 Quỹ dự phòng & tài sản ròng"),
        ("▣  Lịch tài chính", "📅 Financial Calendar"),
        ("♧  Thử thách tiết kiệm", "🏆 Saving Challenge"),
        ("✓  Thói quen tài chính", "🔥 Financial Habits"),
    ]),
    ("PHÂN TÍCH & BÁO CÁO", [
        ("🔔  Trung tâm cảnh báo", "🔔 Financial Alert Center"),
        ("🗓️  Đánh giá tháng", "🗓️ Monthly Auto Review"),
        ("◈  Sức khỏe tài chính", "💠 Financial Health Score"),
        ("⌁  Dự báo dòng tiền", "🔮 Cashflow Forecast"),
        ("▤  Báo cáo hàng tháng", "📑 Monthly Report"),
        ("⌁  Phân tích tài chính", "🤖 Phân tích tình hình tài chính"),
        ("◉  Mô phỏng What-if", "🧪 What-if Simulator"),
    ]),
    ("CÔNG CỤ CHUYÊN BIỆT", [
        ("▣  Công việc Freelancer", "💼 Freelancer Workspace"),
        ("∑  Tổng quan 7 công cụ", "— 7 CÔNG CỤ TÀI CHÍNH —"),
        ("◷  Tính giá dịch vụ", "⏱️ Rate Calculator"),
        ("▤  Ước tính thuế cá nhân", "🧾 Thuế TNCN Freelancer"),
        ("⇄  Phân bổ thu nhập", "🫙 Chia dòng tiền"),
        ("▧  Báo giá & Invoice", "📄 Báo giá & Invoice"),
        ("％  Quy tắc 50/30/20", "⚖️ Personal Budget Split"),
        ("▱  Dự trù chi phí", "🎯 Personal Expense Plan"),
        ("↗  Tính tiền tiết kiệm", "🌱 Goal Savings Calculator"),
    ]),
    ("CÁ NHÂN & HỖ TRỢ", [
        ("◉  Hồ sơ tài chính cá nhân", "👤 Hồ sơ tài chính cá nhân"),
        ("✧  Trợ lý tài chính", "💬 Trợ lý tài chính"),
        ("？  Hướng dẫn sử dụng", "📘 Giới thiệu & Hướng dẫn"),
    ]),
]

with st.sidebar:
    st.markdown("## 💸 FINLIFE")
    st.markdown('<div class="nav-kicker">QUẢN LÝ TÀI CHÍNH CÁ NHÂN</div>', unsafe_allow_html=True)
    st.caption(f"Xin chào, {st.session_state.get('display_name') or 'bạn'}")
    selected_page = st.session_state.get("current_page", "🏠 Dashboard")
    page = selected_page
    st.markdown(
        '<div class="nav-current"><span class="nav-current-dot"></span><span>ĐANG MỞ</span><strong>'
        + html.escape(str(page)) + '</strong></div>',
        unsafe_allow_html=True,
    )

    # Keep frequent destinations visible and provide a quick menu search.
    if st.button("⌂  Trang chủ", key="nav_home", type="primary" if page == "🏠 Dashboard" else "secondary", use_container_width=True):
        st.session_state.current_page = "🏠 Dashboard"
        st.rerun()
    if st.button("⚡  Nhập giao dịch nhanh", key="nav_quick_transaction", type="primary" if page == "⚡ Smart Transaction Input" else "secondary", use_container_width=True):
        st.session_state.current_page = "⚡ Smart Transaction Input"
        st.rerun()

    nav_query = st.text_input(
        "Tìm chức năng",
        placeholder="Ví dụ: ngân sách, mục tiêu, báo cáo...",
        key="nav_search_query",
        label_visibility="collapsed",
    ).strip().casefold()
    if nav_query:
        st.caption("Kết quả tìm kiếm trong menu")
    group_for_page = {target: title for title, items in NAV_GROUPS for _, target in items}
    active_group = group_for_page.get(page)
    visible_count = 0
    for group_title, items in NAV_GROUPS:
        filtered_items = [
            (label, target) for label, target in items
            if not nav_query or nav_query in label.casefold() or nav_query in target.casefold() or nav_query in group_title.casefold()
        ]
        if not filtered_items:
            continue
        visible_count += len(filtered_items)
        with st.expander(group_title, expanded=bool(nav_query) or (active_group == group_title)):
            for label, target in filtered_items:
                if st.button(
                    label,
                    key="nav_" + re.sub(r"[^a-zA-Z0-9]+", "_", target),
                    type="primary" if page == target else "secondary",
                    use_container_width=True,
                ):
                    # Do not mutate nav_search_query after its text_input has
                    # been instantiated in this rerun; Streamlit raises
                    # StreamlitWidgetAlreadyInstantiatedError in that case.
                    st.session_state.current_page = target
                    st.rerun()
    if nav_query and visible_count == 0:
        st.info("Không tìm thấy chức năng phù hợp. Thử từ khóa ngắn hơn.")

    st.divider()
    with st.expander("Tài khoản & bảo mật", expanded=False):
        st.caption("Mỗi mã hồ sơ chỉ mở dữ liệu tài chính riêng của hồ sơ đó. Hãy giữ mã ở nơi an toàn.")
        st.caption("Tự động đăng xuất sau 30 phút không thao tác. Dữ liệu trên Turso không bị xóa khi đăng xuất.")
        if st.button("↪  Đăng xuất", key="switch_profile", use_container_width=True):
            clear_login_session()
            st.rerun()
        st.caption("Mã hồ sơ là chìa khóa truy cập. Nếu cần, bạn có thể cấp lại mã; mã cũ sẽ ngừng hoạt động.")
        if st.button("Cấp lại mã hồ sơ", key="rotate_profile_code", use_container_width=True):
            try:
                st.session_state.profile_code_reveal = issue_new_profile_code(st.session_state.user_id)
                st.rerun()
            except Exception as exc:
                st.error(f"Không cấp lại được mã: {exc}")

# Defensive authentication boundary: Streamlit can rerun this section after a
# session reset or when the profile-access branch has not populated user_id.
# Never access the attribute-style key directly before validating it.
if not st.session_state.get("authenticated") or not st.session_state.get("user_id"):
    st.session_state["authenticated"] = False
    profile_access_screen()
    st.stop()

uid = str(st.session_state.get("user_id"))
try:
    active_profile = load_active_profile(uid)
except Exception as exc:
    active_profile = {}
    st.warning(f"Chưa tải được thông tin hồ sơ: {type(exc).__name__}: {exc}")
profile_income = safe_float(active_profile.get("monthly_income"))
profile_fixed_expenses = safe_float(active_profile.get("fixed_expenses"))
profile_variable_budget = safe_float(active_profile.get("variable_budget"))
profile_savings = safe_float(active_profile.get("savings_balance"))
profile_updated_key = str(active_profile.get("updated_at") or "not-updated").replace(" ", "_").replace(":", "-")

# Display the generated code prominently. The code is created when a profile is created,
# not by the user typing a code of their own.
if st.session_state.get("profile_code_reveal"):
    with st.container(border=True):
        st.success("Hồ sơ đã được tạo/cấp lại mã thành công. Đây là mã bạn dùng để mở hồ sơ trong những lần tiếp theo:")
        profile_code_safe = html.escape(str(st.session_state.profile_code_reveal))
        st.markdown(
            f'<div class="fl-profile-code-display" role="group" aria-label="Mã truy cập hồ sơ">'
            f'<span class="fl-profile-code-label">MÃ TRUY CẬP HỒ SƠ</span>'
            f'<code>{profile_code_safe}</code></div>',
            unsafe_allow_html=True,
        )
        st.caption("Bạn hãy bôi đen mã ở trên và nhấn Ctrl + C để sao chép, sau đó lưu ở nơi an toàn.")
        st.warning("Hãy sao chép và lưu mã này ở nơi an toàn. Nếu mất mã, bạn có thể cấp mã mới ở thanh bên; mã cũ sẽ ngừng hoạt động.")
        if st.button("Tôi đã lưu mã hồ sơ", type="primary", key="confirm_profile_code_saved"):
            st.session_state.pop("profile_code_reveal", None)
            st.rerun()

# Compact global context: keep the page focused and make details available on demand.
st.caption(f"FINLIFE  ·  Xin chào {st.session_state.get('display_name') or 'bạn'}")
if active_profile:
    with st.expander("Thông tin hồ sơ đang sử dụng · Xem khi cần", expanded=False):
        st.caption(f"Hồ sơ: {active_profile.get('display_name') or st.session_state.get('display_name')}")
        c1, c2, c3 = st.columns(3)
        c1.metric("Thu nhập bình quân", money(profile_income))
        c2.metric("Chi phí cố định", money(profile_fixed_expenses))
        c3.metric("Ngân sách linh hoạt", money(profile_variable_budget))
        st.caption("Đây là số liệu ước tính trong hồ sơ. Báo cáo thực tế chỉ tính các giao dịch bạn đã lưu, tránh cộng trùng.")
else:
    st.warning("Bạn chưa khai báo hồ sơ nền. Hãy hoàn thành Hồ sơ tài chính cá nhân để các công cụ có thể tự điền dữ liệu phù hợp.")

PAGE_GUIDES = {
    "🏠 Dashboard": ("Hệ thống tự lấy giao dịch, ngân sách và mục tiêu đã lưu; không cần nhập lại ở trang này.", "Hiển thị riêng số liệu thực tế từ giao dịch và số liệu ước tính từ hồ sơ để tránh nhầm lẫn."),
    "⚡ Smart Transaction Input": ("Chọn mẫu giao dịch, nhập số tiền và ngày phát sinh; có thể sửa danh mục trước khi lưu.", "Tự gợi ý tên và danh mục để ghi nhận thu chi nhanh hơn; dữ liệu chỉ được lưu khi bạn xác nhận."),
    "🔔 Financial Alert Center": ("Không cần nhập lại dữ liệu; hệ thống đọc ngân sách, khoản nợ và hồ sơ hiện tại.", "Tập trung cảnh báo vượt ngân sách, khoản nợ sắp đến hạn và quỹ dự phòng còn thiếu."),
    "🎯 Goal Priority Planner": ("Các mục tiêu đã lưu, thời hạn, số tiền cần đạt và khả năng dòng tiền.", "Xếp thứ tự mục tiêu theo độ cấp thiết, tiến độ và khả năng thực hiện; bạn vẫn có quyền quyết định."),
    "🗓️ Monthly Auto Review": ("Giao dịch và ngân sách của tháng hiện tại và tháng trước.", "Tự tổng kết thu chi, so sánh biến động và đưa ra một số hành động thực tế cho tháng tới."),
    "🧭 Kế hoạch tài chính tổng hợp": ("Dùng hồ sơ, giao dịch, ngân sách, khoản nợ và mục tiêu đã lưu.", "Một kế hoạch tháng gồm dòng tiền dự kiến, ngân sách gợi ý, quỹ dự phòng, mục tiêu tiết kiệm và việc cần ưu tiên."),
    "🛟 Quỹ dự phòng & tài sản ròng": ("Khai báo tài sản, tiền mặt/tiền gửi, khoản đầu tư và nghĩa vụ nợ.", "Tổng tài sản, tổng nợ, tài sản ròng và số tháng quỹ dự phòng có thể trang trải chi phí thiết yếu."),
    "🔁 Thu chi định kỳ": ("Khai báo khoản lương, tiền thuê, hóa đơn, học phí hoặc khoản trả nợ lặp lại.", "Lịch thu chi dự kiến; bạn xác nhận từng khoản để tạo giao dịch thực tế, tránh ghi trùng."),
    "👤 Hồ sơ tài chính cá nhân": ("Khai báo một lần các mức bình quân, tình trạng gia đình, số con, người phụ thuộc và khoản hỗ trợ gia đình nếu có.", "Tự điền dữ liệu nền cho các công cụ và phân tích nghĩa vụ tài chính cá nhân phù hợp với hoàn cảnh gia đình."),
    "💰 Ghi nhận thu nhập": ("Tên khoản thu, số tiền, nguồn thu và ngày nhận.", "Tổng thu theo tháng, theo nguồn thu và dòng tiền cá nhân."),
    "🧾 Ghi nhận chi tiêu": ("Tên khoản chi, số tiền, danh mục và ngày chi.", "Tổng chi theo tháng, theo danh mục và mức sử dụng ngân sách."),
    "📚 Lịch sử thu – chi": ("Khoảng thời gian, loại giao dịch hoặc danh mục muốn xem.", "Danh sách giao dịch và tổng thu – chi theo bộ lọc."),
    "📊 Ngân sách cá nhân": ("Không cần nhập lại thu nhập. Hệ thống lấy dữ liệu hồ sơ để gợi ý hạn mức cho các danh mục.", "So sánh chi tiêu thực tế với ngân sách bạn xác nhận hoặc chỉnh sửa."),
    "🌈 Dream Goals": ("Tên mục tiêu, số tiền cần đạt, số tiền đã có và ngày dự kiến.", "Tỷ lệ hoàn thành, số tiền còn thiếu và mức tiết kiệm cần đạt."),
    "📅 Financial Calendar": ("Ngày đến hạn, loại sự kiện, số tiền và ghi chú.", "Danh sách việc tài chính sắp tới để bạn chủ động chuẩn bị."),
    "🏆 Saving Challenge": ("Tên thử thách, số tiền mục tiêu và thời gian thực hiện.", "Tiến độ thực hiện thử thách tiết kiệm."),
    "💼 Freelancer Workspace": ("Khách hàng, dự án, giá trị công việc và khoản đã nhận.", "Tổng giá trị dự án, doanh thu đã nhận và khoản còn phải thu."),
    "💠 Financial Health Score": ("Hồ sơ, thu nhập, giao dịch, khoản nợ và quỹ dự phòng.", "Điểm sức khỏe tài chính 0–100 cùng các thành phần và lý do ảnh hưởng."),
    "🔮 Cashflow Forecast": ("Thu nhập, chi tiêu, khoản nợ và dữ liệu giao dịch gần đây.", "Dự báo dòng tiền 6 tháng theo xu hướng hoặc dữ liệu nền, có ghi rõ giả định."),
    "💳 Debt Manager": ("Tên khoản nợ, dư nợ hiện tại, lãi suất, khoản trả và ngày đến hạn.", "Tổng dư nợ, nghĩa vụ trả hàng tháng và ước tính thời gian trả nợ."),
    "📑 Monthly Report": ("Tháng báo cáo và các giao dịch đã ghi nhận.", "Bản tổng kết thu, chi, số dư, danh mục chi tiêu và tiến độ ngân sách."),
    "🧪 What-if Simulator": ("Các giả định thay đổi thu nhập, chi tiêu và khoản trả nợ.", "Mô phỏng dòng tiền còn lại theo các kịch bản, không thay đổi dữ liệu thật."),
    "🔥 Financial Habits": ("Thói quen tài chính và ngày bạn hoàn thành.", "Chuỗi ngày, tỷ lệ hoàn thành tuần và tiến độ xây dựng thói quen."),
    "🤖 Phân tích tình hình tài chính": ("Hồ sơ, thu nhập, chi tiêu, ngân sách, nợ, tiết kiệm và thông tin gia đình.", "Tỷ lệ chi tiêu, thặng dư ước tính, quỹ dự phòng và gợi ý hành động theo quy tắc."),
    "💬 Trợ lý tài chính": ("Câu hỏi của bạn về thu nhập, chi tiêu, ngân sách, tiết kiệm, nợ hoặc nghĩa vụ gia đình.", "Gemini AI phân tích dữ liệu tài chính của hồ sơ đang mở khi đã cấu hình GOOGLE_API_KEY; nếu chưa cấu hình, ứng dụng thông báo để bạn biết."),
    "⏱️ Rate Calculator": ("Thu nhập mong muốn, số giờ làm việc, chi phí và ngày làm việc.", "Giá dịch vụ gợi ý theo giờ, ngày và dự án."),
    "🧾 Thuế TNCN Freelancer": ("Doanh thu, khoản giảm trừ và các giả định cần thiết.", "Số thuế ước tính và thu nhập còn lại theo dữ liệu nhập."),
    "🫙 Chia dòng tiền": ("Số tiền nhận được và tỷ lệ hoặc số tiền muốn phân bổ.", "Số tiền dành cho từng quỹ cá nhân."),
    "📄 Báo giá & Invoice": ("Tên dịch vụ, số lượng, đơn giá và thuế (nếu có).", "Thành tiền và tổng giá trị báo giá."),
    "⚖️ Personal Budget Split": ("Tổng thu nhập cá nhân trong kỳ.", "Số tiền tham khảo theo nhóm nhu cầu, mong muốn và tiết kiệm/trả nợ."),
    "🎯 Personal Expense Plan": ("Danh sách khoản chi dự kiến và mức dự phòng.", "Tổng chi phí ước tính cho kế hoạch."),
    "🌱 Goal Savings Calculator": ("Số tiền mục tiêu, số tiền hiện có và thời gian còn lại.", "Số tiền cần tiết kiệm mỗi tháng để đạt mục tiêu."),
    "— 7 CÔNG CỤ TÀI CHÍNH —": ("Chọn công cụ phù hợp và nhập các thông tin được yêu cầu.", "Kết quả tính toán theo công thức của từng công cụ."),
    "📘 Giới thiệu & Hướng dẫn": ("Không cần nhập dữ liệu.", "Xem cách sử dụng, quy trình tính toán và ý nghĩa từng mục."),
}
if page in PAGE_GUIDES and page != "📘 Giới thiệu & Hướng dẫn":
    guide_input, guide_result = PAGE_GUIDES[page]
    st.markdown(
        f'<div class="page-guide"><div class="guide-label">Bạn khai báo</div><div>{guide_input}</div>'
        f'<div class="guide-label" style="margin-top:9px">FINLIFE tính toán</div><div><strong>{guide_result}</strong></div></div>',
        unsafe_allow_html=True,
    )

# =========================================================
# GIỚI THIỆU VÀ HƯỚNG DẪN SỬ DỤNG
# =========================================================
if page == "📘 Giới thiệu & Hướng dẫn":
    heading("FINLIFE là gì?", "Ứng dụng giúp mỗi người tự ghi chép và hiểu rõ tình hình tài chính của chính mình.")
    st.markdown("### 1. Mục tiêu của ứng dụng")
    st.write("FINLIFE là sổ quản lý tài chính cá nhân. Mỗi người tạo một hồ sơ cá nhân bằng mã hồ sơ riêng, tự nhập các khoản thu nhập, chi tiêu, ngân sách, khoản nợ và mục tiêu tiết kiệm. Hệ thống chỉ lấy dữ liệu của hồ sơ đang mở để tính toán và đưa ra kết quả tương ứng.")

    st.markdown("### 2. Bạn cần nhập những thông tin nào?")
    input_sections = [
        ["Hồ sơ cá nhân", "Nghề nghiệp, thu nhập, chi phí, nợ, tiết kiệm, tình trạng gia đình, số con, người phụ thuộc và khoản hỗ trợ gia đình nếu có."],
        ["Thu nhập", "Mỗi khoản tiền nhận được: lương, làm thêm, kinh doanh, freelance hoặc nguồn thu khác."],
        ["Chi tiêu", "Mỗi khoản tiền đã sử dụng: ăn uống, nhà ở, đi lại, học tập, mua sắm, giải trí và các khoản khác."],
        ["Ngân sách", "Số tiền tối đa bạn dự định chi trong tháng cho từng danh mục."],
        ["Mục tiêu tiết kiệm cá nhân", "Tên mục tiêu, số tiền cần có, số tiền đã dành dụm và thời hạn mong muốn."],
        ["Công việc cá nhân", "Thông tin khách hàng, dự án, giá trị công việc và số tiền đã nhận nếu bạn làm Freelancer."],
        ["Chatbox trợ lý tài chính", "Câu hỏi được Gemini AI phân tích dựa trên dữ liệu tài chính cần thiết của hồ sơ đang mở khi đã cấu hình GOOGLE_API_KEY."],
    ]
    st.table(pd.DataFrame(input_sections, columns=["Phân mục", "Thông tin người dùng tự nhập"]))

    st.markdown("### 3. Hệ thống đưa ra kết quả như thế nào?")
    result_sections = [
        ["Tổng quan tháng", "Tổng thu nhập, tổng chi tiêu, số tiền còn lại và tiến độ mục tiêu."],
        ["Theo dõi ngân sách", "So sánh ngân sách bạn đặt ra với số tiền đã chi thực tế ở từng danh mục."],
        ["Phân tích cá nhân", "Tính tỷ lệ chi tiêu, thặng dư ước tính, quỹ dự phòng và chỉ ra danh mục chi lớn."],
        ["Gợi ý hành động", "Đưa ra gợi ý dựa trên thu nhập, chi tiêu, khoản nợ, tình trạng gia đình, số người phụ thuộc, quỹ dự phòng và mục tiêu."],
        ["Chatbox trợ lý tài chính", "Trả lời linh hoạt bằng Gemini AI dựa trên dữ liệu tài chính của hồ sơ đang mở."],
    ]
    st.table(pd.DataFrame(result_sections, columns=["Kết quả", "Cách hệ thống sử dụng dữ liệu"]))

    st.markdown("### 4. Quy trình sử dụng đơn giản")
    steps = [
        ("Bước 1 – Tạo hồ sơ", "Tạo hồ sơ cá nhân và lưu lại mã hồ sơ được cấp."),
        ("Bước 2 – Khai báo hồ sơ", "Nhập tình hình tài chính, tình trạng gia đình, người phụ thuộc và khoản hỗ trợ gia đình nếu có."),
        ("Bước 3 – Ghi chép mỗi ngày", "Thêm khoản thu nhập và chi tiêu ngay khi phát sinh."),
        ("Bước 4 – Lập kế hoạch", "Đặt ngân sách tháng và mục tiêu tiết kiệm."),
        ("Bước 5 – Xem kết quả", "Mở Tổng quan hoặc Phân tích tài chính để xem báo cáo được tính từ dữ liệu đã nhập."),
        ("Bước 6 – Hỏi trợ lý tài chính", "Mở Chatbox trợ lý tài chính và đặt câu hỏi; thêm GOOGLE_API_KEY trong Streamlit Secrets để sử dụng Gemini AI."),
    ]
    for title, detail in steps:
        with st.container(border=True):
            st.markdown(f"**{title}**")
            st.write(detail)

    st.markdown("### 5. Dữ liệu cá nhân được tách như thế nào?")
    st.info("Ví dụ: hồ sơ A chỉ nhìn thấy giao dịch, ngân sách và mục tiêu do A nhập. Hồ sơ B chỉ nhìn thấy dữ liệu do B nhập. Khi mở hồ sơ, hệ thống lấy user_id tương ứng để lọc dữ liệu trước khi hiển thị hoặc tính toán.")
    st.caption("Luồng xử lý: Người dùng nhập dữ liệu → Streamlit nhận dữ liệu → Python tính toán theo user_id → cơ sở dữ liệu lưu trữ → FINLIFE hiển thị kết quả riêng cho hồ sơ đó.")

    st.markdown("### 6. Công nghệ sử dụng")
    tech = [
        ["Streamlit", "Xây dựng giao diện web và biểu mẫu nhập liệu."],
        ["Python", "Kiểm tra dữ liệu và thực hiện công thức tính toán."],
        ["Pandas", "Tổng hợp thu nhập, chi tiêu và ngân sách."],
        ["Plotly", "Trực quan hóa kết quả bằng biểu đồ."],
        [
            "Neon PostgreSQL" if USE_NEON else ("Turso Cloud" if USE_TURSO else "SQLite cục bộ"),
            "Lưu dữ liệu trên PostgreSQL độc lập với môi trường Streamlit."
            if USE_NEON else ("Lưu trữ trực tuyến dữ liệu riêng của từng hồ sơ cá nhân."
            if USE_TURSO else
            "Lưu dữ liệu trong tệp SQLite của môi trường đang chạy; Streamlit Community Cloud không bảo đảm file cục bộ tồn tại lâu dài."),
        ],
        ["Bộ quy tắc Python", "Phân loại câu hỏi phổ biến và tạo phản hồi dựa trên dữ liệu tài chính của hồ sơ đang mở; không cần API key."],
        ["Mã hồ sơ", "Mã truy cập ngẫu nhiên; cơ sở dữ liệu chỉ lưu khóa tra cứu đã băm."],
    ]
    st.table(pd.DataFrame(tech, columns=["Công nghệ", "Vai trò"]))

    st.markdown("### 7. Đoạn giới thiệu để trình bày với giảng viên")
    storage_description = (
        "Dữ liệu được lưu trong Neon PostgreSQL và phân tách theo từng hồ sơ."
        if USE_NEON else ("Dữ liệu được lưu trong Turso Cloud và phân tách theo từng hồ sơ."
        if USE_TURSO else
        "Dữ liệu hiện được lưu trong SQLite cục bộ; Streamlit Community Cloud không bảo đảm lưu trữ bền vững cho file cục bộ. Hãy cấu hình DATABASE_URL để dùng Neon PostgreSQL." )
    )
    st.info("FINLIFE là ứng dụng quản lý tài chính cá nhân được xây dựng bằng Python và Streamlit. Mỗi người tạo hồ sơ riêng bằng mã truy cập và tự nhập hồ sơ, thu nhập, chi tiêu, ngân sách và mục tiêu tiết kiệm. Dựa trên dữ liệu của hồ sơ đang mở, hệ thống tự động tổng hợp thu – chi, so sánh ngân sách với chi tiêu thực tế, tính số tiền còn lại và đưa ra nhận xét tài chính. " + storage_description + " Mỗi hồ sơ chỉ xem được dữ liệu của chính mình.")
    st.caption("Mục Phân tích tài chính sử dụng công thức Python. Chatbox có thể sử dụng Gemini AI khi cấu hình GOOGLE_API_KEY; dữ liệu tài chính cần thiết của hồ sơ đang mở sẽ được gửi đến Google để tạo câu trả lời.")

# =========================================================
# PERSONAL FINANCIAL PLAN + EMERGENCY FUND/NET WORTH + RECURRING ITEMS
# =========================================================
if page == "🧭 Kế hoạch tài chính tổng hợp":
    heading("Kế hoạch tài chính của tôi", "Một trang tổng hợp từ hồ sơ và dữ liệu đã nhập. Đây là kế hoạch tham khảo, có thể điều chỉnh theo thực tế.")
    tx = db_select("transactions", order=("transaction_date", True), limit=2000)
    debts = db_select("debt_accounts", limit=300)
    goals = db_select("goals", limit=300)
    month = date.today().strftime("%Y-%m")
    mtx = [x for x in tx if str(x.get("transaction_date", "")).startswith(month)]
    actual_income = sum(safe_float(x.get("amount")) for x in mtx if x.get("kind") == "income")
    actual_expense = sum(safe_float(x.get("amount")) for x in mtx if x.get("kind") == "expense")
    baseline_income = profile_income
    baseline_cost = profile_fixed_expenses + profile_variable_budget + safe_float(active_profile.get("family_support_monthly"))
    debt_monthly = sum(safe_float(x.get("monthly_payment")) for x in debts) or safe_float(active_profile.get("monthly_debt_payment"))
    planned_surplus = baseline_income - baseline_cost - debt_monthly
    st.markdown("#### 1. Bức tranh tài chính từ hồ sơ")
    metrics([("Thu nhập nền/tháng", money(baseline_income), "Mức bình quân khai báo"), ("Chi phí & hỗ trợ", money(baseline_cost), "Mức dự kiến từ hồ sơ"), ("Trả nợ/tháng", money(debt_monthly), "Từ danh sách nợ hoặc hồ sơ"), ("Dư địa dự kiến", money(planned_surplus), "Thu nhập trừ chi phí và trả nợ")])
    st.markdown("#### 2. Kết quả thực tế trong tháng")
    metrics([("Thu đã ghi", money(actual_income), "Giao dịch thực tế"), ("Chi đã ghi", money(actual_expense), "Giao dịch thực tế"), ("Dòng tiền thực tế", money(actual_income-actual_expense), "Không cộng số ước tính từ hồ sơ")])
    if baseline_income <= 0:
        st.warning("Hãy hoàn thành hồ sơ và khai báo thu nhập để tạo kế hoạch cá nhân.")
    else:
        essentials = profile_fixed_expenses + safe_float(active_profile.get("family_support_monthly")) + debt_monthly
        flexible = profile_variable_budget
        reserve_target = essentials * 3
        reserve_now = safe_float(active_profile.get("emergency_fund"))
        saving_capacity = max(0, planned_surplus)
        st.markdown("#### 3. Kế hoạch đề xuất tháng này")
        plan_rows = [
            {"Hạng mục":"Chi phí thiết yếu + hỗ trợ gia đình + trả nợ", "Số tiền/tháng":essentials, "Căn cứ":"Hồ sơ và khoản nợ"},
            {"Hạng mục":"Chi linh hoạt", "Số tiền/tháng":flexible, "Căn cứ":"Ngân sách linh hoạt đã khai báo"},
            {"Hạng mục":"Tiết kiệm / mục tiêu", "Số tiền/tháng":saving_capacity, "Căn cứ":"Phần dư dự kiến, cần xác nhận theo dòng tiền thực tế"},
        ]
        st.dataframe(pd.DataFrame(plan_rows).style.format({"Số tiền/tháng":"{:,.0f} đ"}), use_container_width=True, hide_index=True)
        st.markdown("#### 4. Việc nên ưu tiên")
        actions=[]
        if planned_surplus < 0: actions.append("Rà soát chi phí và nghĩa vụ nợ vì ngân sách dự kiến đang âm.")
        if reserve_target > 0 and reserve_now < reserve_target: actions.append(f"Tăng dần quỹ dự phòng hướng tới {money(reserve_target)} (mốc tham khảo 3 tháng chi phí thiết yếu).")
        if not goals: actions.append("Tạo ít nhất một mục tiêu tiết kiệm có số tiền và thời hạn cụ thể.")
        if len(mtx) < 5: actions.append("Ghi nhận giao dịch thường xuyên để các báo cáo phản ánh sát thực tế hơn.")
        if not actions: actions.append("Duy trì ngân sách hiện tại và kiểm tra chênh lệch thực tế vào cuối tháng.")
        for i,a in enumerate(actions,1): st.write(f"{i}. {a}")
        st.caption("Kế hoạch được tạo từ dữ liệu hiện có; không tự tạo giao dịch và không tự chuyển tiền. Hãy điều chỉnh các giả định trước khi áp dụng.")
        if st.button("Lưu bản kế hoạch tháng", key="save_integrated_plan"):
            save_tool_record("integrated_monthly_plan", f"Kế hoạch {month}", {"month":month,"baseline_income":baseline_income,"baseline_cost":baseline_cost,"debt_monthly":debt_monthly,"planned_surplus":planned_surplus,"actions":actions})
            st.success("Đã lưu bản kế hoạch vào hồ sơ của bạn.")

elif page == "🛟 Quỹ dự phòng & tài sản ròng":
    heading("Quỹ dự phòng & tài sản ròng", "Theo dõi số tiền dự phòng và bức tranh tài sản trừ nợ. Các số liệu ở đây là do bạn khai báo.")
    assets = db_select("tool_records", filters=[("eq",("tool_key","net_worth_snapshot"))], order=("created_at",True), limit=1)
    latest = assets[0].get("payload",{}) if assets else {}
    c1,c2=st.columns(2)
    with c1:
        cash=st.number_input("Tiền mặt và tiền gửi (VNĐ)",min_value=0.0,value=safe_float(latest.get("cash",profile_savings)),step=500000.0)
        investments=st.number_input("Đầu tư/tài sản tài chính (VNĐ)",min_value=0.0,value=safe_float(latest.get("investments",0)),step=500000.0)
        other_assets=st.number_input("Tài sản khác (VNĐ)",min_value=0.0,value=safe_float(latest.get("other_assets",0)),step=500000.0)
    with c2:
        other_debts=st.number_input("Khoản nợ khác chưa khai báo (VNĐ)",min_value=0.0,value=safe_float(latest.get("other_debts",0)),step=500000.0)
        essential_monthly=st.number_input("Chi phí thiết yếu/tháng (VNĐ)",min_value=0.0,value=max(0.0,profile_fixed_expenses+safe_float(active_profile.get("family_support_monthly"))),step=250000.0)
        reserve=st.number_input("Quỹ dự phòng hiện có (VNĐ)",min_value=0.0,value=safe_float(active_profile.get("emergency_fund")),step=500000.0)
    debt_rows=db_select("debt_accounts",limit=300)
    debt_total=sum(safe_float(x.get("current_balance")) for x in debt_rows)+safe_float(active_profile.get("debt_balance"))+other_debts
    # Avoid double-counting profile debt if detailed debt records exist.
    if debt_rows and safe_float(active_profile.get("debt_balance"))>0: debt_total=sum(safe_float(x.get("current_balance")) for x in debt_rows)+other_debts
    total_assets=cash+investments+other_assets
    net_worth=total_assets-debt_total
    months_covered=reserve/essential_monthly if essential_monthly>0 else 0
    reserve_goal=essential_monthly*3
    metrics([("Tổng tài sản",money(total_assets),"Tiền + đầu tư + tài sản khác"),("Tổng nợ",money(debt_total),"Khoản nợ chi tiết và nợ khác"),("Tài sản ròng",money(net_worth),"Tổng tài sản trừ tổng nợ"),("Quỹ dự phòng",f"{months_covered:.1f} tháng","Theo chi phí thiết yếu khai báo")])
    st.progress(min(1.0,reserve/reserve_goal) if reserve_goal else 0.0,text=f"Mục tiêu dự phòng 3 tháng: {money(reserve_goal)} • Đạt {reserve/reserve_goal:.0%}" if reserve_goal else "Hãy nhập chi phí thiết yếu để tính mục tiêu dự phòng.")
    if st.button("Lưu cập nhật tài sản ròng",type="primary",key="save_net_worth"):
        save_tool_record("net_worth_snapshot","Cập nhật tài sản ròng",{"cash":cash,"investments":investments,"other_assets":other_assets,"other_debts":other_debts,"essential_monthly":essential_monthly,"emergency_fund":reserve,"total_assets":total_assets,"total_debt":debt_total,"net_worth":net_worth})
        st.success("Đã lưu số liệu tài sản ròng riêng cho hồ sơ hiện tại.")
    st.caption("Nếu số dư tiền mặt đã nằm trong tiết kiệm ở hồ sơ, hãy dùng cùng một con số, không cộng lặp ở mục tài sản khác.")

elif page == "🔁 Thu chi định kỳ":
    heading("Thu chi định kỳ", "Khai báo các khoản lặp lại một lần. Mỗi kỳ bạn xác nhận phát sinh để tạo giao dịch thực tế, tránh ghi trùng.")
    with st.form(f"recurring_form_{uid}"):
        c1,c2=st.columns(2)
        with c1:
            recurring_title=st.text_input("Tên khoản định kỳ",placeholder="Ví dụ: Lương, tiền thuê nhà, Internet")
            recurring_kind=st.selectbox("Loại",["income","expense"],format_func=lambda x:"Thu nhập" if x=="income" else "Chi tiêu")
            recurring_amount=st.number_input("Số tiền mỗi kỳ (VNĐ)",min_value=0.0,step=100000.0)
        with c2:
            recurring_category=st.selectbox("Danh mục",["Lương","Freelance","Nhà ở","Ăn uống","Điện nước","Internet/điện thoại","Học tập","Trả nợ","Hỗ trợ gia đình","Khác"])
            recurring_day=st.number_input("Ngày dự kiến trong tháng",1,28,1)
            recurring_note=st.text_input("Ghi chú")
        add_recurring=st.form_submit_button("Lưu khoản định kỳ",type="primary")
    if add_recurring and recurring_title.strip() and recurring_amount>0:
        save_tool_record("recurring_item",recurring_title.strip(),{"title":recurring_title.strip(),"kind":recurring_kind,"amount":recurring_amount,"category":recurring_category,"day":int(recurring_day),"note":recurring_note,"active":True})
        st.success("Đã lưu khoản định kỳ."); st.rerun()
    recurring=db_select("tool_records",filters=[("eq",("tool_key","recurring_item"))],order=("created_at",True),limit=300)
    if recurring:
        st.markdown("#### Các khoản định kỳ đã khai báo")
        for item in recurring:
            payload=item.get("payload",{})
            with st.container(border=True):
                st.write(f"**{payload.get('title',item.get('title'))}** · {('Thu' if payload.get('kind')=='income' else 'Chi')} · {money(payload.get('amount'))}/tháng · ngày {payload.get('day')}")
                period=f"{date.today():%Y-%m}-{int(payload.get('day',1)):02d}"
                exists=db_select("transactions",filters=[("eq",("title",payload.get("title"))), ("eq",("transaction_date",period))],limit=1)
                if exists:
                    st.success("Khoản này đã được ghi nhận trong kỳ hiện tại.")
                elif st.button("Xác nhận phát sinh kỳ này",key=f"confirm_rec_{item.get('id')}_{period}"):
                    db_insert("transactions",{"user_id":uid,"title":payload.get("title"),"kind":payload.get("kind"),"amount":payload.get("amount"),"category":payload.get("category"),"transaction_date":period,"note":payload.get("note","Khoản định kỳ")})
                    st.success("Đã tạo giao dịch thực tế."); st.rerun()
    else: st.info("Chưa có khoản thu/chi định kỳ nào.")

# =========================================================
# ANALYTICS ADVANCED — dashboard-only, read-only aggregation
# Uses the active profile's existing user_id; no schema migration.
# =========================================================
@st.cache_data(ttl=60, max_entries=96, show_spinner=False)
def _cached_analytics_rows(table, current_uid, backend_key, database_key, max_rows):
    if table not in PERSONAL_TABLES:
        raise PermissionError("Analytics chỉ được đọc các bảng dữ liệu cá nhân.")
    return db_execute(
        f'SELECT * FROM "{table}" WHERE user_id = ? ORDER BY id DESC LIMIT ?',
        [current_uid, int(max_rows)], "all"
    ) or []

def analytics_fetch_all(table, batch_size=1000):
    """Read a bounded recent window for analytics; avoids unbounded full-table scans."""
    current_uid = require_authenticated_user()
    return _cached_analytics_rows(
        table, current_uid, DB_BACKEND, DATABASE_URL or TURSO_DATABASE_URL or LOCAL_DB_PATH,
        min(max(int(batch_size) * 3, 1000), 5000)
    )




# =========================================================
# DASHBOARD
# =========================================================
if page == "🏠 Dashboard":
    current_month = date.today().strftime("%Y-%m")
    display_name = st.session_state.get("display_name") or "bạn"
    st.markdown(
        '<div class="neon-card dashboard-hero" style="margin-bottom:16px;padding:26px 28px;position:relative;overflow:hidden">'
        '<div style="display:flex;align-items:center;justify-content:space-between;gap:20px;flex-wrap:wrap">'
        '<div style="max-width:760px">'
        '<div class="neon-kicker">FINLIFE · PERSONAL FINANCE MANAGEMENT</div>'
        '<div class="neon-value neon-glow" style="font-size:clamp(27px,4vw,40px);margin:8px 0">Chào mừng quay trở lại!</div>'
        '<div style="color:#d8e8ff;font-size:17px;font-weight:650">Chào ' + html.escape(str(display_name)) + ' 👋</div>'
        '<div style="color:#a9c5e9;font-size:14px;line-height:1.7;margin-top:8px">FINLIFE giúp bạn quản lý thu nhập, kiểm soát chi tiêu, lập ngân sách và xây dựng kế hoạch tài chính cá nhân từ chính dữ liệu bạn cung cấp.</div>'
        '</div><div style="font-size:64px;filter:drop-shadow(0 0 20px rgba(70,210,255,.55))">💠</div></div>'
        '<div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:18px">'
        '<span class="neon-chip">✦ Theo dõi tài chính</span><span class="neon-chip">⌁ Phân tích dòng tiền</span><span class="neon-chip">◎ Lập kế hoạch cá nhân</span>'
        '</div></div>',
        unsafe_allow_html=True,
    )
    st.markdown("### Bắt đầu với FINANCELIFE")
    st.caption("Bạn không cần sử dụng tất cả chức năng cùng lúc. Hãy làm theo 3 bước dưới đây; hệ thống sẽ tự tổng hợp dữ liệu đã lưu để cập nhật các phần phân tích.")
    step_cols = st.columns(3)
    steps = [
        ("01 · Khai báo", "Hoàn thiện hồ sơ tài chính, thu nhập, chi phí, gia đình và mục tiêu.", "👤 Hồ sơ tài chính cá nhân", "Mở hồ sơ cá nhân"),
        ("02 · Ghi nhận", "Dùng biểu mẫu nhanh để ghi khoản thu hoặc chi thực tế khi phát sinh.", "⚡ Smart Transaction Input", "Nhập giao dịch nhanh"),
        ("03 · Theo dõi", "Xem ngân sách, kế hoạch, điểm sức khỏe và dự báo tài chính của bạn.", "🧭 Kế hoạch tài chính tổng hợp", "Xem kế hoạch"),
    ]
    for col, (title, desc, target, button_label) in zip(step_cols, steps):
        with col:
            st.markdown(f'<div class="neon-card dashboard-step-card" style="min-height:160px;padding:18px"><div class="neon-kicker">{title}</div><div style="color:#d8e8ff;font-size:13px;line-height:1.7;margin-top:10px">{desc}</div></div>', unsafe_allow_html=True)
            if st.button(button_label, key="home_step_"+re.sub(r"[^a-zA-Z0-9]+", "_", target), use_container_width=True):
                st.session_state.current_page = target
                st.rerun()
    st.markdown("### Bức tranh tài chính của bạn")
    heading("Tổng quan tài chính tháng này", "Các chỉ số bên dưới giúp bạn hiểu tháng này mình đã thu bao nhiêu, chi bao nhiêu và còn lại bao nhiêu. Số liệu hồ sơ là dự kiến; giao dịch đã lưu là thực tế.")
    try:
        tx = db_select("transactions", order=("transaction_date", True), limit=2000)
        goals = db_select("goals", order=("created_at", True))
        budgets = db_select("budgets", filters=[("eq", ("budget_month", current_month))], limit=300)
        tdf = pd.DataFrame(tx)
        if not tdf.empty:
            tdf["amount"] = pd.to_numeric(tdf["amount"], errors="coerce").fillna(0)
            month_df = tdf[tdf["transaction_date"].astype(str).str.startswith(current_month)]
            income = float(month_df.loc[month_df["kind"] == "income", "amount"].sum())
            expenses = float(month_df.loc[month_df["kind"] == "expense", "amount"].sum())
        else:
            month_df = pd.DataFrame(columns=["transaction_date", "title", "kind", "category", "amount"])
            income = expenses = 0.0
        balance = income - expenses
        savings_target = sum(safe_float(g.get("target_amount")) for g in goals)
        savings_saved = sum(safe_float(g.get("saved_amount")) for g in goals)
        st.markdown("#### A. Kết quả từ giao dịch thực tế")
        metrics([
            ("Thu nhập đã ghi nhận", money(income), "Tổng các giao dịch thu nhập bạn đã lưu trong tháng."),
            ("Chi tiêu đã ghi nhận", money(expenses), "Tổng các giao dịch chi tiêu bạn đã lưu trong tháng."),
            ("Dòng tiền thực tế còn lại", money(balance), "Thu nhập ghi nhận trừ chi tiêu ghi nhận."),
            ("Mục tiêu tiết kiệm", f"{len(goals)} mục tiêu", "Số mục tiêu bạn đã tạo."),
        ])
        st.caption(f"Kỳ báo cáo: {date.today():%m/%Y}. Dữ liệu thực tế chỉ tăng khi bạn lưu từng khoản thu hoặc chi.")

        st.markdown("#### B. Thông tin nền từ hồ sơ cá nhân")
        if active_profile:
            metrics([
                ("Thu nhập bình quân/tháng", money(profile_income), "Bạn khai báo trong Hồ sơ cá nhân; dùng làm số mặc định cho công cụ."),
                ("Chi phí cố định/tháng", money(profile_fixed_expenses), "Mức dự kiến trong hồ sơ, chưa phải giao dịch đã ghi nhận."),
                ("Ngân sách linh hoạt/tháng", money(profile_variable_budget), "Mức dự kiến trong hồ sơ."),
                ("Tiết kiệm hiện có", money(profile_savings), "Số dư tiết kiệm bạn khai báo trong hồ sơ."),
            ])
        else:
            st.warning("Chưa có hồ sơ nền. Chọn Hồ sơ cá nhân để khai báo một lần.")

        if profile_income > 0 and income == 0 and expenses == 0:
            st.info("Bạn đã khai báo thu nhập trong hồ sơ, nhưng chưa ghi nhận giao dịch thực tế trong tháng. FINLIFE không tự cộng số dự kiến vào giao dịch để tránh tính trùng.")

        left, right = st.columns([1.15, .85])
        with left:
            if not month_df.empty:
                by_kind = month_df.groupby("kind", as_index=False)["amount"].sum()
                by_kind["kind"] = by_kind["kind"].map({"income": "Thu nhập", "expense": "Chi tiêu"}).fillna(by_kind["kind"])
                plot_pie(by_kind, "kind", "amount", "Tỷ trọng thu nhập và chi tiêu tháng này")
            else:
                st.info("Chưa có giao dịch thực tế trong tháng. Vào Thu nhập của tôi hoặc Chi tiêu của tôi để ghi nhận khoản đã phát sinh.")
        with right:
            st.markdown("#### Nhận xét nhanh")
            if income > 0:
                expense_ratio = expenses / income
                st.metric("Tỷ lệ chi tiêu / thu nhập thực tế", f"{expense_ratio:.1%}")
                if balance < 0:
                    st.error("Chi tiêu đã ghi nhận cao hơn thu nhập đã ghi nhận trong tháng.")
                elif expense_ratio >= .8:
                    st.warning("Bạn đang sử dụng phần lớn thu nhập đã ghi nhận. Hãy xem lại các khoản chi linh hoạt.")
                else:
                    st.success("Dòng tiền đã ghi nhận đang dương.")
            elif profile_income > 0:
                st.metric("Tỷ lệ chi tiêu so với thu nhập hồ sơ", f"{expenses / profile_income:.1%}")
                st.caption("Chỉ số tạm tính: dùng thu nhập bình quân trong hồ sơ và chi tiêu thực tế đã ghi nhận.")
            else:
                st.info("Khai báo thu nhập trong Hồ sơ cá nhân hoặc ghi nhận thu nhập để hệ thống tính tỷ lệ.")
            if savings_target > 0:
                progress = min(savings_saved / savings_target, 1)
                st.metric("Tiến độ mục tiêu tiết kiệm", f"{progress:.1%}")
                st.progress(progress)
            else:
                st.caption("Bạn chưa tạo mục tiêu tiết kiệm.")

        st.markdown("#### C. Ngân sách tháng này")
        if budgets:
            planned = sum(safe_float(b.get("planned_amount")) for b in budgets)
            budget_categories = {str(b.get("category", "")) for b in budgets}
            budgeted_actual = 0.0
            if not month_df.empty:
                budgeted_actual = float(month_df.loc[
                    (month_df["kind"] == "expense") & month_df["category"].astype(str).isin(budget_categories),
                    "amount"
                ].sum())
            c1, c2, c3 = st.columns(3)
            c1.metric("Ngân sách đã lập", money(planned))
            c2.metric("Đã chi trong danh mục", money(budgeted_actual))
            c3.metric("Còn lại", money(planned - budgeted_actual))
            if planned > 0:
                st.progress(min(budgeted_actual / planned, 1.0))
        else:
            st.info("Bạn chưa lưu ngân sách cho tháng này. Vào Ngân sách cá nhân; FINLIFE sẽ gợi ý mức ban đầu từ hồ sơ của bạn.")

        if not month_df.empty:
            st.markdown("#### Giao dịch gần đây")
            show = month_df.sort_values("transaction_date", ascending=False).head(8)
            cols = [c for c in ["transaction_date", "title", "kind", "category", "amount"] if c in show.columns]
            st.dataframe(show[cols], use_container_width=True, hide_index=True)
        st.markdown("#### Bắt đầu nhanh – 3 việc quan trọng")
        quick_cols = st.columns(3)
        with quick_cols[0]:
            st.markdown("**⚡ Ghi nhận ngay**")
            st.caption("Nhập khoản thu hoặc chi mới bằng mẫu có sẵn.")
            if st.button("Nhập giao dịch nhanh", key="home_quick_tx", use_container_width=True):
                st.session_state.current_page = "⚡ Smart Transaction Input"; st.rerun()
        with quick_cols[1]:
            st.markdown("**🔔 Kiểm tra cảnh báo**")
            st.caption("Xem ngân sách, khoản nợ và quỹ dự phòng.")
            if st.button("Xem cảnh báo", key="home_alerts", use_container_width=True):
                st.session_state.current_page = "🔔 Financial Alert Center"; st.rerun()
        with quick_cols[2]:
            st.markdown("**🗓️ Nhìn lại tháng**")
            st.caption("Xem kết quả và điều chỉnh kế hoạch tháng sau.")
            if st.button("Đánh giá tháng", key="home_review", use_container_width=True):
                st.session_state.current_page = "🗓️ Monthly Auto Review"; st.rerun()
        st.markdown("#### FINLIFE giúp bạn làm gì?")
        purpose_cols = st.columns(3)
        purpose_cols[0].markdown("**💰 Quản lý**\n\nGhi nhận thu nhập, chi tiêu và các khoản định kỳ.")
        purpose_cols[1].markdown("**📊 Hiểu rõ**\n\nTheo dõi ngân sách, nợ, tiết kiệm và sức khỏe tài chính.")
        purpose_cols[2].markdown("**🎯 Chủ động**\n\nLập kế hoạch, dự báo dòng tiền và theo dõi mục tiêu.")
        st.caption("Lưu ý: FINLIFE hỗ trợ quản lý và lập kế hoạch dựa trên dữ liệu bạn nhập; các con số dự báo là ước tính, không phải cam kết về kết quả tài chính.")

        if tx:
            with st.expander("Xem tổng hợp từ tất cả giao dịch đã ghi nhận"):
                all_income = float(tdf.loc[tdf["kind"] == "income", "amount"].sum())
                all_expenses = float(tdf.loc[tdf["kind"] == "expense", "amount"].sum())
                metrics([
                    ("Tổng thu từ trước đến nay", money(all_income), "Tất cả giao dịch thu nhập đã lưu."),
                    ("Tổng chi từ trước đến nay", money(all_expenses), "Tất cả giao dịch chi tiêu đã lưu."),
                    ("Chênh lệch lũy kế", money(all_income - all_expenses), "Tổng thu trừ tổng chi từ trước đến nay."),
                ])

        # ANALYTICS ADVANCED — explicitly opt-in because it aggregates multiple tables.
        st.markdown("---")
        heading("Analytics Advanced", "Phân tích chuyên sâu chỉ tải khi bạn chủ động mở để Dashboard phản hồi nhanh hơn.")
        show_advanced_analytics = st.checkbox("Mở phân tích chuyên sâu", value=False, key="show_advanced_analytics")
        if show_advanced_analytics:
            with st.expander("Bộ lọc thời gian", expanded=False):
                    default_start = date.today().replace(day=1) - timedelta(days=365)
                    filter_cols = st.columns(2)
                    with filter_cols[0]:
                        analytics_start = fl_date_picker("Từ ngày", value=default_start, key="analytics_start_date")
                    with filter_cols[1]:
                        analytics_end = fl_date_picker("Đến ngày", value=date.today(), key="analytics_end_date")
            if analytics_start > analytics_end:
                st.warning("Ngày bắt đầu phải nhỏ hơn hoặc bằng ngày kết thúc.")
            else:
                with st.spinner("Đang tổng hợp dữ liệu hồ sơ..."):
                    a_tx_rows = analytics_fetch_all("transactions")
                    a_budget_rows = analytics_fetch_all("budgets")
                    a_goal_rows = analytics_fetch_all("goals")
                    a_debt_rows = analytics_fetch_all("debt_accounts")
                    a_tx = pd.DataFrame(a_tx_rows)
                if not a_tx.empty:
                    a_tx["amount"] = pd.to_numeric(a_tx.get("amount"), errors="coerce").fillna(0)
                    a_tx["transaction_date"] = pd.to_datetime(a_tx.get("transaction_date"), errors="coerce")
                    a_tx = a_tx.dropna(subset=["transaction_date"])
                    a_tx = a_tx[(a_tx["transaction_date"].dt.date >= analytics_start) & (a_tx["transaction_date"].dt.date <= analytics_end)]
                else:
                    a_tx = pd.DataFrame(columns=["transaction_date", "kind", "amount", "category", "title"])
                a_income = float(a_tx.loc[a_tx.get("kind", pd.Series(dtype=str)) == "income", "amount"].sum()) if not a_tx.empty else 0.0
                a_expense = float(a_tx.loc[a_tx.get("kind", pd.Series(dtype=str)) == "expense", "amount"].sum()) if not a_tx.empty else 0.0
                a_net = a_income - a_expense
                a_saving_rate = (a_net / a_income) if a_income > 0 else 0.0
                a_spend_ratio = (a_expense / a_income) if a_income > 0 else 0.0
                a_goal_target = sum(safe_float(g.get("target_amount")) for g in a_goal_rows)
                a_goal_saved = sum(safe_float(g.get("saved_amount")) for g in a_goal_rows)
                a_debt_total = sum(safe_float(d.get("remaining_balance", d.get("current_balance", d.get("balance", 0)))) for d in a_debt_rows)
                a_budget_month = analytics_end.strftime("%Y-%m")
                a_budgets = [b for b in a_budget_rows if str(b.get("budget_month", "")) == a_budget_month]
                a_planned = sum(safe_float(b.get("planned_amount")) for b in a_budgets)
                a_budget_cats = {str(b.get("category", "")) for b in a_budgets}
                a_budget_actual = float(a_tx.loc[(a_tx.get("kind", pd.Series(dtype=str)) == "expense") & a_tx.get("category", pd.Series(dtype=str)).astype(str).isin(a_budget_cats), "amount"].sum()) if a_budgets and not a_tx.empty else 0.0
                a_util = a_budget_actual / a_planned if a_planned > 0 else 0.0
                k1,k2,k3,k4 = st.columns(4)
                k1.metric("Tổng thu", money(a_income))
                k2.metric("Tổng chi", money(a_expense))
                k3.metric("Dòng tiền ròng", money(a_net), delta=f"{a_net:,.0f} đ")
                k4.metric("Tỷ lệ tiết kiệm", f"{a_saving_rate:.1%}" if a_income > 0 else "Chưa đủ dữ liệu")
                k5,k6,k7,k8 = st.columns(4)
                k5.metric("Tỷ lệ chi tiêu", f"{a_spend_ratio:.1%}" if a_income > 0 else "Chưa đủ dữ liệu")
                k6.metric("Ngân sách tháng cuối kỳ", money(a_planned))
                k7.metric("Đã sử dụng ngân sách", f"{a_util:.1%}" if a_planned > 0 else "Chưa có ngân sách")
                k8.metric("Tiến độ mục tiêu", f"{a_goal_saved/a_goal_target:.1%}" if a_goal_target > 0 else "Chưa có mục tiêu")
                st.caption(f"Khoảng dữ liệu: {analytics_start:%d/%m/%Y} – {analytics_end:%d/%m/%Y} · {len(a_tx):,} giao dịch · Dữ liệu chỉ thuộc hồ sơ đang đăng nhập.")

                left_a, right_a = st.columns(2)
                if not a_tx.empty and "category" in a_tx.columns:
                    a_exp_cat = a_tx[a_tx["kind"] == "expense"].groupby("category", dropna=False, as_index=False)["amount"].sum().sort_values("amount", ascending=False)
                    a_exp_cat["category"] = a_exp_cat["category"].fillna("Chưa phân loại").astype(str)
                    with left_a:
                        st.markdown("#### Cơ cấu chi tiêu")
                        if not a_exp_cat.empty:
                            fig_cat = px.pie(a_exp_cat, names="category", values="amount", hole=.55)
                            st.plotly_chart(fig_cat, use_container_width=True)
                        else: st.info("Chưa có giao dịch chi tiêu trong khoảng thời gian này.")
                    a_tx["month"] = a_tx["transaction_date"].dt.to_period("M").astype(str)
                    a_monthly = a_tx.pivot_table(index="month", columns="kind", values="amount", aggfunc="sum", fill_value=0).reset_index()
                    for col in ["income", "expense"]:
                        if col not in a_monthly.columns: a_monthly[col] = 0.0
                    a_monthly = a_monthly.rename(columns={"month":"Tháng", "income":"Thu nhập", "expense":"Chi tiêu"})
                    with right_a:
                        st.markdown("#### Xu hướng thu – chi")
                        fig_month = px.bar(a_monthly, x="Tháng", y=["Thu nhập", "Chi tiêu"], barmode="group")
                        st.plotly_chart(fig_month, use_container_width=True)
                else:
                    a_exp_cat = pd.DataFrame(columns=["category", "amount"])
                    a_monthly = pd.DataFrame(columns=["Tháng", "Thu nhập", "Chi tiêu"])
                    st.info("Chưa có giao dịch hợp lệ để phân tích biểu đồ.")

                st.markdown("#### Phân tích ngân sách")
                if a_planned > 0:
                    st.progress(min(max(a_util, 0.0), 1.0))
                    st.write(f"Đã chi {money(a_budget_actual)} / {money(a_planned)} · Còn lại {money(a_planned-a_budget_actual)}")
                    if a_util >= 1: st.error("Bạn đã sử dụng hết hoặc vượt ngân sách.")
                    elif a_util >= .9: st.warning("Bạn đã sử dụng ít nhất 90% ngân sách.")
                    elif a_util >= .7: st.info("Bạn đã sử dụng ít nhất 70% ngân sách.")
                else:
                    st.caption("Chưa có ngân sách cho tháng kết thúc trong bộ lọc.")

                st.markdown("#### Tài sản, nợ và mục tiêu")
                w1,w2,w3 = st.columns(3)
                w1.metric("Tiết kiệm khai báo trong hồ sơ", money(profile_savings), help="Số dư do người dùng khai báo; không phải tổng tài sản được hệ thống tự xác minh.")
                w2.metric("Dư nợ theo dữ liệu khoản nợ", money(a_debt_total), help="Tổng từ các trường số dư khoản nợ có sẵn.")
                w3.metric("Tiến độ mục tiêu", f"{a_goal_saved/a_goal_target:.1%}" if a_goal_target > 0 else "Chưa có mục tiêu")
                if a_goal_rows:
                    goal_view = pd.DataFrame([{"Mục tiêu":g.get("title", "Mục tiêu"), "Đã tiết kiệm":safe_float(g.get("saved_amount")), "Mục tiêu":safe_float(g.get("target_amount")), "Tiến độ":(safe_float(g.get("saved_amount"))/safe_float(g.get("target_amount")) if safe_float(g.get("target_amount"))>0 else 0)} for g in a_goal_rows])
                    st.dataframe(goal_view.style.format({"Đã tiết kiệm":"{:,.0f} đ", "Mục tiêu":"{:,.0f} đ", "Tiến độ":"{:.1%}"}), use_container_width=True, hide_index=True)

                st.markdown("#### Dự báo dòng tiền 30 / 60 / 90 ngày")
                if not a_tx.empty:
                    recent_cutoff = pd.Timestamp.today().normalize() - pd.Timedelta(days=90)
                    recent_tx = a_tx[a_tx["transaction_date"] >= recent_cutoff].copy()
                    if not recent_tx.empty:
                        recent_tx["month"] = recent_tx["transaction_date"].dt.to_period("M").astype(str)
                        monthly_recent = recent_tx.pivot_table(index="month", columns="kind", values="amount", aggfunc="sum", fill_value=0)
                        forecast_income = float(monthly_recent["income"].mean()) if "income" in monthly_recent else 0.0
                        forecast_expense = float(monthly_recent["expense"].mean()) if "expense" in monthly_recent else 0.0
                        forecast_source = "Trung bình các tháng có giao dịch trong 90 ngày gần đây"
                    else:
                        forecast_income, forecast_expense = profile_income, profile_fixed_expenses + profile_variable_budget
                        forecast_source = "Dữ liệu hồ sơ do chưa có giao dịch trong 90 ngày gần đây"
                else:
                    forecast_income, forecast_expense = profile_income, profile_fixed_expenses + profile_variable_budget
                    forecast_source = "Dữ liệu hồ sơ do chưa có giao dịch trong khoảng lọc"
                forecast_debt = sum(safe_float(d.get("monthly_payment")) for d in a_debt_rows)
                forecast_net_month = forecast_income - forecast_expense - forecast_debt
                forecast_rows = []
                for days in (30,60,90):
                    forecast_rows.append({"Kỳ dự báo":"30 ngày" if days==30 else f"{days} ngày", "Thu nhập dự kiến":forecast_income*days/30, "Chi phí dự kiến":forecast_expense*days/30, "Trả nợ dự kiến":forecast_debt*days/30, "Dòng tiền ròng dự kiến":forecast_net_month*days/30})
                forecast_df = pd.DataFrame(forecast_rows)
                st.caption(f"Nguồn: {forecast_source}. Đây là ước tính tuyến tính theo dữ liệu hiện có, không phải cam kết kết quả.")
                st.dataframe(forecast_df.style.format({c:"{:,.0f} đ" for c in forecast_df.columns if c != "Kỳ dự báo"}), use_container_width=True, hide_index=True)

                st.markdown("#### Trung tâm xuất báo cáo")
                summary_rows = [("Tổng thu", money(a_income)), ("Tổng chi", money(a_expense)), ("Dòng tiền ròng", money(a_net)), ("Tỷ lệ tiết kiệm", f"{a_saving_rate:.1%}" if a_income>0 else "N/A"), ("Tiết kiệm hồ sơ", money(profile_savings)), ("Dư nợ", money(a_debt_total)), ("Giao dịch", f"{len(a_tx):,}")]
                summary_df = pd.DataFrame(summary_rows, columns=["Chỉ số", "Giá trị"])
                st.download_button(
                    "Tải CSV giao dịch",
                    a_tx.to_csv(index=False).encode("utf-8-sig"),
                    "finlife_analytics_transactions.csv",
                    "text/csv",
                    use_container_width=True,
                )
    except Exception as e:
        notify_error("Không tải được Tổng quan tài chính", e)

    # =========================================================
# SMART EXPENSE TRACKER
# =========================================================
elif page in {"💰 Ghi nhận thu nhập", "🧾 Ghi nhận chi tiêu"}:
    is_income = page == "💰 Ghi nhận thu nhập"
    kind = "income" if is_income else "expense"
    section_title = "Ghi nhận thu nhập cá nhân" if is_income else "Ghi nhận chi tiêu cá nhân"
    heading(section_title, "Mỗi khoản bạn nhập sẽ được lưu trong hồ sơ riêng và dùng để cập nhật báo cáo tài chính của bạn.")
    categories = (
        ["Lương", "Freelance", "Kinh doanh", "Hoa hồng", "Thưởng", "Đầu tư", "Trợ cấp", "Nguồn thu khác"]
        if is_income else
        ["Ăn uống", "Nhà ở", "Di chuyển", "Mua sắm", "Giải trí", "Sức khỏe", "Giáo dục", "Hóa đơn", "Du lịch", "Khác"]
    )
    if is_income and profile_income > 0:
        st.info(f"Bạn đã khai báo thu nhập bình quân {money(profile_income)} mỗi tháng trong Hồ sơ cá nhân. Số tiền này được điền sẵn bên dưới; hãy kiểm tra và lưu khi khoản thu thực sự phát sinh.")
    elif not is_income and profile_fixed_expenses > 0:
        st.info(f"Trong Hồ sơ cá nhân, bạn khai báo chi phí cố định khoảng {money(profile_fixed_expenses)}/tháng. Đây là số ước tính tổng, không phải giao dịch chi tiết; nhập từng khoản thực tế ở đây để tránh tính trùng.")
    source_category_map = {
        "Lương cố định": "Lương", "Freelance / dự án": "Freelance",
        "Kinh doanh": "Kinh doanh", "Hoa hồng": "Hoa hồng",
    }
    default_category = source_category_map.get(active_profile.get("income_source"), categories[0]) if is_income else categories[0]
    default_title = ("Thu nhập tháng theo hồ sơ" if is_income and profile_income > 0 else "")
    default_amount = profile_income if is_income and profile_income > 0 else 0.0
    form_revision = profile_updated_key
    with st.form("transaction_form_" + kind, clear_on_submit=True):
        c1, c2 = st.columns(2)
        with c1:
            title = st.text_input("Tên khoản thu" if is_income else "Tên khoản chi", value=default_title, placeholder="Ví dụ: Lương tháng 11" if is_income else "Ví dụ: Tiền ăn trưa", key=f"tx_title_{kind}_{form_revision}")
            amount = st.number_input("Số tiền (VNĐ)", min_value=0.0, value=float(default_amount), step=50000.0, format="%.0f", key=f"tx_amount_{kind}_{form_revision}")
        with c2:
            category = st.selectbox("Nguồn thu" if is_income else "Nhóm chi tiêu", categories, index=categories.index(default_category) if default_category in categories else 0, key=f"tx_category_{kind}_{form_revision}")
            tx_date = fl_date_picker("Ngày phát sinh", date.today(), "transaction_date_entry")
        note = st.text_area("Ghi chú (không bắt buộc)", height=70)
        receipt = st.file_uploader("Ảnh chứng từ (không bắt buộc, PNG/JPG/WEBP)", type=["png", "jpg", "jpeg", "webp"], key="transaction_receipt_" + kind)
        submitted = st.form_submit_button("Lưu khoản thu nhập" if is_income else "Lưu khoản chi tiêu", type="primary", use_container_width=True)
    if submitted:
        if not title.strip() or amount <= 0:
            st.error("Vui lòng nhập tên khoản và số tiền lớn hơn 0.")
        else:
            try:
                receipt_path = upload_private_image(receipt, "receipts") if receipt else None
                insert_owned("transactions", {
                    "title": title.strip(), "kind": kind, "amount": amount,
                    "category": category, "transaction_date": tx_date.isoformat(),
                    "note": note, "receipt_path": receipt_path
                })
                st.success("Đã lưu khoản thu nhập của bạn." if is_income else "Đã lưu khoản chi tiêu của bạn.")
                st.rerun()
            except Exception as e:
                notify_error("Không lưu được dữ liệu", e)
    st.divider()
    try:
        rows = db_select("transactions", filters=[("eq", ("kind", kind))], order=("transaction_date", True), limit=500)
        if rows:
            df = pd.DataFrame(rows)
            df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0)
            total = float(df["amount"].sum())
            st.metric("Tổng thu đã ghi nhận" if is_income else "Tổng chi đã ghi nhận", money(total))
            st.dataframe(df[["transaction_date", "title", "category", "amount", "note"]], use_container_width=True, hide_index=True)
            ids = {f"{r['transaction_date']} • {r['title']} • {money(r['amount'])}": r["id"] for r in rows}
            selected_tx = st.selectbox("Chọn khoản để xóa", ["—"] + list(ids.keys()), key="delete_tx_" + kind)
            if selected_tx != "—" and st.button("Xóa khoản đã chọn", key="delete_tx_btn_" + kind):
                try:
                    db_delete("transactions", ids[selected_tx])
                    st.success("Đã xóa khoản đã chọn.")
                    st.rerun()
                except Exception as e:
                    notify_error("Không xóa được", e)
        else:
            st.info("Bạn chưa ghi nhận khoản nào trong phân mục này.")
    except Exception as e:
        notify_error("Không tải được dữ liệu", e)

elif page == "📚 Lịch sử thu – chi":
    heading("Lịch sử thu – chi của tôi", "Xem tất cả các giao dịch bạn đã tự nhập. Bạn có thể lọc theo loại và theo tháng.")
    try:
        rows = db_select("transactions", order=("transaction_date", True), limit=2000)
        if rows:
            df = pd.DataFrame(rows)
            df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0)
            df["Loại"] = df["kind"].map({"income": "Thu nhập", "expense": "Chi tiêu"})
            month_options = sorted(df["transaction_date"].astype(str).str[:7].dropna().unique().tolist(), reverse=True)
            f1, f2 = st.columns(2)
            with f1:
                selected_kind = st.selectbox("Loại giao dịch", ["Tất cả", "Thu nhập", "Chi tiêu"])
            with f2:
                selected_month = st.selectbox("Tháng", ["Tất cả"] + month_options)
            view = df.copy()
            if selected_kind != "Tất cả":
                view = view[view["Loại"] == selected_kind]
            if selected_month != "Tất cả":
                view = view[view["transaction_date"].astype(str).str.startswith(selected_month)]
            in_total = float(view.loc[view["kind"] == "income", "amount"].sum())
            out_total = float(view.loc[view["kind"] == "expense", "amount"].sum())
            metrics([("Tổng thu trong bộ lọc", money(in_total), ""), ("Tổng chi trong bộ lọc", money(out_total), ""), ("Chênh lệch", money(in_total - out_total), "")])
            st.dataframe(view[["transaction_date", "title", "Loại", "category", "amount", "note"]], use_container_width=True, hide_index=True)
        else:
            st.info("Chưa có dữ liệu. Hãy bắt đầu bằng cách ghi nhận thu nhập hoặc chi tiêu.")
    except Exception as e:
        notify_error("Không tải được lịch sử giao dịch", e)

# =========================================================
# PERSONAL MONTHLY BUDGET
# =========================================================
elif page == "📊 Ngân sách cá nhân":
    heading("Ngân sách cá nhân theo tháng", "FINLIFE lấy thu nhập, chi phí cố định và ngân sách linh hoạt từ Hồ sơ cá nhân để gợi ý hạn mức ban đầu. Bạn chỉ cần kiểm tra và điều chỉnh.")
    month_date = fl_date_picker("Tháng áp dụng", date.today().replace(day=1), "personal_budget_month")
    budget_month = month_date.strftime("%Y-%m")
    categories = ["Ăn uống", "Nhà ở", "Di chuyển", "Mua sắm", "Giải trí", "Sức khỏe", "Giáo dục", "Hóa đơn", "Du lịch", "Hỗ trợ gia đình", "Khác"]
    try:
        old_rows = db_select("budgets", filters=[("eq", ("budget_month", budget_month))], order=("category", False), limit=300)
        old_map = {r.get("category"): safe_float(r.get("planned_amount")) for r in old_rows}
        suggested_map, suggested_fixed, suggested_flexible, suggested_savings = suggest_category_budgets(active_profile)
        if old_rows:
            default_map = old_map
            st.success("Đang hiển thị ngân sách bạn đã lưu cho tháng này. Bạn có thể sửa trực tiếp.")
        elif profile_income > 0 or profile_fixed_expenses > 0 or profile_variable_budget > 0:
            default_map = suggested_map
            st.info(
                f"Đã lấy dữ liệu từ Hồ sơ cá nhân: thu nhập {money(profile_income)}, "
                f"chi phí cố định {money(profile_fixed_expenses)}, ngân sách linh hoạt {money(profile_variable_budget)}. "
                "Các tỷ lệ chia nhỏ theo danh mục chỉ là gợi ý ban đầu; bạn có thể sửa theo thực tế."
            )
        else:
            default_map = {cat: 0.0 for cat in categories}
            st.warning("Bạn chưa khai báo thu nhập/chi phí trong Hồ sơ cá nhân. Hãy hoàn thiện hồ sơ để FINANCELIFE tự gợi ý ngân sách.")

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Thu nhập hồ sơ", money(profile_income))
        c2.metric("Quỹ chi thiết yếu gợi ý", money(suggested_fixed))
        c3.metric("Quỹ chi linh hoạt gợi ý", money(suggested_flexible))
        c4.metric("Phần còn lại cho tiết kiệm/trả nợ", money(suggested_savings))
        st.caption("Mặc định: chi phí cố định và ngân sách linh hoạt lấy từ hồ sơ. Nếu bạn chưa nhập hai mục này, hệ thống tạm gợi ý lần lượt 50% và 30% thu nhập; phần còn lại là mức tham khảo cho tiết kiệm/trả nợ.")
        profile_family_support = safe_float(active_profile.get("family_support_monthly"))
        if profile_income > 0 and suggested_fixed + suggested_flexible + profile_family_support > profile_income:
            st.warning("Tổng chi phí cố định và ngân sách linh hoạt trong hồ sơ đang cao hơn thu nhập bình quân. Hãy điều chỉnh hai mức này hoặc giảm ngân sách từng danh mục trước khi lưu.")

        st.markdown("#### 1. Kiểm tra ngân sách gợi ý")
        st.caption("Bạn không cần nhập lại thu nhập. Điều chỉnh trực tiếp từng hạn mức bên dưới; các mục được chia thành hai cột để dễ quan sát.")
        budget_mode = "saved" if old_rows else "suggested"
        edited_budget_values = {}
        # Native controls replace the embedded white Glide grid while keeping
        # every amount editable and preserving the existing save calculation.
        for row_start in range(0, len(categories), 2):
            left_cat = categories[row_start]
            right_cat = categories[row_start + 1] if row_start + 1 < len(categories) else None
            left_col, right_col = st.columns(2, gap="medium")
            with left_col:
                with st.container(border=True):
                    st.markdown(f"<div class='fl-budget-category'>{html.escape(str(left_cat))}</div>", unsafe_allow_html=True)
                    left_key = re.sub(r"[^a-zA-Z0-9_]+", "_", str(left_cat)).strip("_").lower()
                    edited_budget_values[left_cat] = st.number_input(
                        "Ngân sách dự kiến (VNĐ)", min_value=0.0,
                        value=float(max(0, safe_float(default_map.get(left_cat)))),
                        step=100000.0, format="%.0f",
                        key=f"budget_input_{budget_month}_{profile_updated_key}_{budget_mode}_{left_key}",
                        label_visibility="collapsed",
                    )
            if right_cat is not None:
                with right_col:
                    with st.container(border=True):
                        st.markdown(f"<div class='fl-budget-category'>{html.escape(str(right_cat))}</div>", unsafe_allow_html=True)
                        right_key = re.sub(r"[^a-zA-Z0-9_]+", "_", str(right_cat)).strip("_").lower()
                        edited_budget_values[right_cat] = st.number_input(
                            "Ngân sách dự kiến (VNĐ)", min_value=0.0,
                            value=float(max(0, safe_float(default_map.get(right_cat)))),
                            step=100000.0, format="%.0f",
                            key=f"budget_input_{budget_month}_{profile_updated_key}_{budget_mode}_{right_key}",
                            label_visibility="collapsed",
                        )
        editor = pd.DataFrame([
            {"Danh mục": cat, "Ngân sách dự kiến (VNĐ)": max(0.0, safe_float(edited_budget_values.get(cat)))}
            for cat in categories
        ])
        editor["Ngân sách dự kiến (VNĐ)"] = pd.to_numeric(editor["Ngân sách dự kiến (VNĐ)"], errors="coerce").fillna(0).clip(lower=0)
        total_budget_input = float(editor["Ngân sách dự kiến (VNĐ)"].sum())
        st.metric("Tổng hạn mức chi tiêu dự kiến", money(total_budget_input))
        if st.button("Lưu ngân sách cho tháng này", type="primary", use_container_width=True):
            try:
                db_execute("DELETE FROM budgets WHERE user_id=%s AND budget_month=%s", [uid, budget_month])
                for _, row in editor.iterrows():
                    amount_value = safe_float(row["Ngân sách dự kiến (VNĐ)"])
                    if amount_value > 0:
                        insert_owned("budgets", {
                            "budget_month": budget_month,
                            "category": str(row["Danh mục"]),
                            "planned_amount": amount_value,
                            "note": "Tự gợi ý từ hồ sơ và được người dùng xác nhận/chỉnh sửa" if not old_rows else "Ngân sách cá nhân đã cập nhật",
                        })
                st.success("Đã lưu ngân sách. Trang chủ sẽ tự cập nhật khi bạn quay lại.")
                st.rerun()
            except Exception as e:
                notify_error("Không lưu được ngân sách", e)

        st.markdown("#### 2. So sánh với chi tiêu thực tế")
        saved_budgets = db_select("budgets", filters=[("eq", ("budget_month", budget_month))], order=("category", False), limit=300)
        all_tx = db_select("transactions", filters=[("eq", ("kind", "expense"))], order=("transaction_date", True), limit=2000)
        actual_by_category = {}
        for tx_row in all_tx:
            if str(tx_row.get("transaction_date", "")).startswith(budget_month):
                cat = tx_row.get("category") or "Khác"
                actual_by_category[cat] = actual_by_category.get(cat, 0.0) + safe_float(tx_row.get("amount"))
        if saved_budgets:
            comparison = []
            for item in saved_budgets:
                planned = safe_float(item.get("planned_amount"))
                actual = actual_by_category.get(item.get("category"), 0.0)
                comparison.append({
                    "Danh mục": item.get("category"),
                    "Ngân sách (VNĐ)": planned,
                    "Đã chi (VNĐ)": actual,
                    "Còn lại (VNĐ)": planned - actual,
                    "Mức sử dụng (%)": round((actual / planned * 100), 1) if planned else 0,
                    "Đánh giá": "Vượt ngân sách" if actual > planned else ("Đã sử dụng hết" if planned > 0 and actual == planned else "Trong ngân sách"),
                })
            comp_df = pd.DataFrame(comparison)
            total_planned = float(comp_df["Ngân sách (VNĐ)"].sum())
            total_actual = float(comp_df["Đã chi (VNĐ)"].sum())
            metrics([
                ("Tổng ngân sách", money(total_planned), f"Tháng {budget_month}"),
                ("Đã chi thực tế", money(total_actual), "Chỉ tính giao dịch chi đã nhập trong tháng và danh mục tương ứng."),
                ("Còn lại", money(total_planned - total_actual), "Âm nếu chi vượt hạn mức."),
            ])
            st.dataframe(comp_df, use_container_width=True, hide_index=True)
            chart = comp_df.melt(id_vars=["Danh mục"], value_vars=["Ngân sách (VNĐ)", "Đã chi (VNĐ)"], var_name="Loại", value_name="Số tiền")
            fig = px.bar(chart, x="Danh mục", y="Số tiền", color="Loại", barmode="group", title=f"Ngân sách và chi tiêu thực tế – {budget_month}")
            fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(family="Be Vietnam Pro"), margin=dict(l=8, r=8, t=50, b=8))
            st.plotly_chart(fig, use_container_width=True)
            overspent = comp_df[comp_df["Đánh giá"] == "Vượt ngân sách"]
            if not overspent.empty:
                st.warning("Một số danh mục đã vượt ngân sách. Hãy xem các khoản chi thực tế trong danh mục đó.")
            else:
                st.success("Các danh mục hiện vẫn trong hạn mức bạn đã đặt.")
        else:
            st.info("Bạn đang xem mức gợi ý. Nhấn ‘Lưu ngân sách cho tháng này’ để FINANCELIFE bắt đầu so sánh với các khoản chi thực tế.")
    except Exception as e:
        notify_error("Không xử lý được ngân sách cá nhân", e)

# =========================================================
# DREAM GOALS
# =========================================================
elif page == "🌈 Dream Goals":
    heading("Mục tiêu tiết kiệm cá nhân", "Đặt mục tiêu, nhập số tiền đang có và theo dõi số tiền còn cần tích lũy.")
    with st.form("goal_form", clear_on_submit=True):
        c1,c2 = st.columns(2)
        with c1:
            goal_name = st.text_input("Tên mục tiêu", placeholder="Mua căn hộ đầu tiên")
            goal_type = st.selectbox("Loại mục tiêu", ["Học tập","Thiết bị cá nhân","Du lịch","Nhà ở","Phương tiện","Sức khỏe","Quỹ khẩn cấp","Khác"])
            target_amount = st.number_input("Số tiền mục tiêu (VNĐ)", min_value=0.0, step=1000000.0, format="%.0f")
        with c2:
            saved_amount = st.number_input("Số tiền hiện có (VNĐ)", min_value=0.0, step=500000.0, format="%.0f")
            due_date = fl_date_picker("Ngày mong muốn đạt mục tiêu", date.today()+timedelta(days=365), "goal_due_date")
            goal_image = st.file_uploader("Ảnh truyền cảm hứng (PNG/JPG/WEBP, tối đa 5MB)", type=["png","jpg","jpeg","webp"], key="goal_image")
        goal_note = st.text_area("Ghi chú")
        save_goal = st.form_submit_button("Tạo mục tiêu", type="primary", use_container_width=True)
    if save_goal:
        if not goal_name.strip() or target_amount <= 0:
            st.error("Nhập tên mục tiêu và số tiền mục tiêu hợp lệ.")
        else:
            try:
                path = upload_private_image(goal_image, "goals") if goal_image else None
                insert_owned("goals", {
                    "name":goal_name.strip(),"goal_type":goal_type,"target_amount":target_amount,
                    "saved_amount":saved_amount,"due_date":due_date.isoformat(),
                    "image_path":path,"note":goal_note
                })
                st.success("Đã tạo mục tiêu.")
                st.rerun()
            except Exception as e:
                notify_error("Không tạo được mục tiêu",e)
    st.divider()
    try:
        goals = db_select("goals", filters=[("eq",("user_id",uid))], order=("created_at",True))
        if goals:
            cols = st.columns(2)
            for i,g in enumerate(goals):
                with cols[i%2]:
                    with st.container(border=True):
                        if g.get("image_path"):
                            image_preview(g["image_path"], 300)
                        st.markdown(f"### {g['name']}")
                        st.caption(f"{g.get('goal_type','Mục tiêu')} • Hạn: {g.get('due_date','Chưa đặt')}")
                        target = safe_float(g.get("target_amount"))
                        saved = safe_float(g.get("saved_amount"))
                        progress = min(saved/target,1) if target else 0
                        st.progress(progress)
                        st.write(f"**{money(saved)} / {money(target)}** ({progress:.1%})")
                        with st.form(f"update_goal_{g['id']}"):
                            new_saved = st.number_input("Cập nhật số tiền đã có", min_value=0.0, value=saved, step=500000.0, key=f"goal_saved_{g['id']}")
                            if st.form_submit_button("Cập nhật tiến độ"):
                                db_update("goals",g["id"],{"saved_amount":new_saved})
                                st.rerun()
                        if st.button("Xóa mục tiêu", key=f"del_goal_{g['id']}"):
                            db_delete("goals",g["id"])
                            st.rerun()
        else:
            st.info("Bạn chưa tạo mục tiêu nào.")
    except Exception as e:
        notify_error("Không tải được mục tiêu",e)

# =========================================================
# FREELANCER WORKSPACE
# =========================================================
elif page == "💼 Freelancer Workspace":
    heading("Quản lý công việc và thu nhập Freelancer", "Tự ghi thông tin khách hàng, dự án, giá trị hợp đồng và khoản tiền bạn đã nhận. Dữ liệu chỉ hiển thị trong hồ sơ của bạn.")
    tab1,tab2 = st.tabs(["Khách hàng","Dự án"])
    with tab1:
        with st.form("client_form",clear_on_submit=True):
            name = st.text_input("Tên khách hàng / doanh nghiệp")
            contact = st.text_input("Email / số điện thoại")
            note = st.text_area("Ghi chú khách hàng")
            add_client = st.form_submit_button("Lưu khách hàng",type="primary")
        if add_client:
            try:
                insert_owned("freelancer_clients",{"name":name,"contact":contact,"note":note})
                st.success("Đã lưu khách hàng.")
                st.rerun()
            except Exception as e:
                notify_error("Không lưu được khách hàng",e)
        clients = db_select("freelancer_clients",filters=[("eq",("user_id",uid))],order=("created_at",True))
        if clients:
            st.dataframe(pd.DataFrame(clients)[["name","contact","note"]],use_container_width=True,hide_index=True)
    with tab2:
        client_options = {"Chưa gắn khách hàng":None}
        for c in clients:
            client_options[c["name"]] = c["id"]
        with st.form("project_form",clear_on_submit=True):
            project_name = st.text_input("Tên dự án")
            client_name = st.selectbox("Khách hàng",list(client_options.keys()))
            value = st.number_input("Giá trị dự án (VNĐ)",min_value=0.0,step=500000.0)
            paid = st.number_input("Đã nhận (VNĐ)",min_value=0.0,step=500000.0)
            deadline = fl_date_picker("Deadline", date.today()+timedelta(days=14), "freelance_deadline")
            status = st.selectbox("Trạng thái",["Mới","Đang thực hiện","Chờ thanh toán","Hoàn thành","Đã hủy"])
            add_project = st.form_submit_button("Lưu dự án",type="primary")
        if add_project:
            try:
                insert_owned("freelancer_projects",{
                    "name":project_name,"client_id":client_options[client_name],
                    "project_value":value,"paid_amount":paid,
                    "deadline":deadline.isoformat(),"status":status
                })
                st.success("Đã lưu dự án.")
                st.rerun()
            except Exception as e:
                notify_error("Không lưu được dự án",e)
        projects = db_select("freelancer_projects",filters=[("eq",("user_id",uid))],order=("created_at",True))
        if projects:
            d = pd.DataFrame(projects)
            d["remaining"] = d.apply(lambda r:max(0,safe_float(r.get("project_value"))-safe_float(r.get("paid_amount"))),axis=1)
            metrics([("Tổng giá trị dự án",money(d.project_value.sum()),""),("Còn phải thu",money(d.remaining.sum()),"")])
            st.dataframe(d[["name","project_value","paid_amount","remaining","deadline","status"]],use_container_width=True,hide_index=True)

# =========================================================
# FINANCIAL CALENDAR
# =========================================================
elif page == "📅 Financial Calendar":
    heading("Lịch tài chính cá nhân", "Ghi lại ngày cần thanh toán, ngày nhận tiền, ngày nộp thuế và các mốc quan trọng.")
    with st.form("calendar_form",clear_on_submit=True):
        title = st.text_input("Tên sự kiện",placeholder="Thanh toán tiền thuê nhà")
        due = fl_date_picker("Ngày đến hạn", date.today()+timedelta(days=7), "debt_due_date")
        category = st.selectbox("Loại",["Thanh toán","Nhận thu nhập","Nộp thuế","Bảo hiểm","Mục tiêu","Khác"])
        amount = st.number_input("Số tiền liên quan (VNĐ)",min_value=0.0,step=100000.0)
        note = st.text_area("Ghi chú")
        add_event = st.form_submit_button("Thêm sự kiện",type="primary")
    if add_event:
        try:
            insert_owned("calendar_events",{"title":title,"event_date":due.isoformat(),"category":category,"amount":amount,"note":note})
            st.success("Đã thêm sự kiện.")
            st.rerun()
        except Exception as e:
            notify_error("Không thêm được sự kiện",e)
    try:
        events = db_select("calendar_events",filters=[("eq",("user_id",uid))],order=("event_date",True))
        if events:
            today = date.today()
            for ev in events:
                due_date = date.fromisoformat(ev["event_date"])
                days = (due_date-today).days
                if 0 <= days <= 7:
                    st.warning(f"⏰ {ev['title']} — còn {days} ngày ({due_date:%d/%m/%Y})")
            st.dataframe(pd.DataFrame(events)[["event_date","title","category","amount","note"]],use_container_width=True,hide_index=True)
        else:
            st.info("Chưa có sự kiện nào.")
    except Exception as e:
        notify_error("Không tải được lịch",e)

# =========================================================
# SAVING CHALLENGE
# =========================================================
elif page == "🏆 Saving Challenge":
    heading("Thử thách tiết kiệm cá nhân", "Đặt một mục tiêu tiết kiệm trong khoảng thời gian cụ thể và cập nhật số tiền đã dành dụm.")
    with st.form("challenge_form",clear_on_submit=True):
        title = st.text_input("Tên thử thách",placeholder="Tiết kiệm 5 triệu trong 30 ngày")
        target = st.number_input("Mục tiêu tiết kiệm (VNĐ)",min_value=0.0,step=100000.0)
        start = fl_date_picker("Ngày bắt đầu", date.today(), "period_start")
        end = fl_date_picker("Ngày kết thúc", date.today()+timedelta(days=30), "period_end")
        add = st.form_submit_button("Tạo thử thách",type="primary")
    if add:
        try:
            insert_owned("saving_challenges",{"name":title,"target_amount":target,"saved_amount":0,"start_date":start.isoformat(),"end_date":end.isoformat(),"status":"Đang tham gia"})
            st.success("Đã tạo thử thách.")
            st.rerun()
        except Exception as e:
            notify_error("Không tạo được thử thách",e)
    try:
        challenges = db_select("saving_challenges",filters=[("eq",("user_id",uid))],order=("created_at",True))
        for ch in challenges:
            with st.container(border=True):
                target = safe_float(ch["target_amount"])
                saved = safe_float(ch["saved_amount"])
                progress = min(saved/target,1) if target else 0
                st.markdown(f"### 🏅 {ch['name']}")
                st.progress(progress)
                st.write(f"{money(saved)} / {money(target)} — {progress:.1%}")
                with st.form(f"challenge_update_{ch['id']}"):
                    add_amount = st.number_input("Số tiền tiết kiệm thêm (VNĐ)",min_value=0.0,step=50000.0,key=f"challenge_amt_{ch['id']}")
                    if st.form_submit_button("Ghi nhận tiết kiệm"):
                        db_update("saving_challenges",ch["id"],{"saved_amount":saved+add_amount})
                        st.rerun()
    except Exception as e:
        notify_error("Không tải được thử thách",e)

# =========================================================
# FINANCIAL ANALYSIS PAGE - RULE-BASED
# =========================================================
elif page == "🤖 Phân tích tình hình tài chính":
    heading(
        "Phân tích tình hình tài chính",
        "Tổng hợp hồ sơ cá nhân và giao dịch đã ghi nhận. Các kết quả được ghi rõ nguồn dữ liệu để bạn dễ đối chiếu."
    )
    st.info(
        "FINLIFE chỉ phân tích những thông tin bạn đã khai báo hoặc ghi nhận. "
        "Khi dữ liệu chưa đủ, hệ thống sẽ thông báo thay vì tự kết luận hoặc đưa ra khuyến nghị thiếu căn cứ."
    )
    try:
        profile_rows = db_select("profiles", filters=[("eq", ("user_id", uid))], limit=1)
        profile = profile_rows[0] if profile_rows else {}

        rows = db_select(
            "transactions",
            filters=[("eq", ("user_id", uid))],
            order=("transaction_date", True),
            limit=2000,
        )
        d = pd.DataFrame(rows)
        today_ts = pd.Timestamp.today().normalize()
        cutoff = today_ts - pd.Timedelta(days=89)
        recent = pd.DataFrame()
        tracking_days = 0
        recent_record_count = 0
        has_90_day_history = False
        monthly_income_tx = 0.0
        monthly_expense_tx = 0.0
        category_df = pd.DataFrame(columns=["category", "amount", "monthly_avg"])

        if not d.empty:
            d["amount"] = pd.to_numeric(d.get("amount"), errors="coerce").fillna(0)
            d["transaction_date"] = pd.to_datetime(d.get("transaction_date"), errors="coerce")
            d = d.dropna(subset=["transaction_date"])
            recent = d[(d["transaction_date"] >= cutoff) & (d["transaction_date"] <= today_ts)]
            if not recent.empty:
                recent_record_count = int(len(recent))
                first_record = recent["transaction_date"].min().normalize()
                tracking_days = min(90, max(1, int((today_ts - first_record).days) + 1))
                # Cần thời gian quan sát đủ dài và có một lượng giao dịch tối thiểu.
                # Điều này tránh suy luận xu hướng từ một hoặc hai bản ghi rời rạc.
                has_90_day_history = tracking_days >= 90 and recent_record_count >= 5

        if has_90_day_history:
            monthly_income_tx = float(recent.loc[recent["kind"] == "income", "amount"].sum()) / 3
            monthly_expense_tx = float(recent.loc[recent["kind"] == "expense", "amount"].sum()) / 3
            category_df = recent[recent["kind"] == "expense"].groupby("category", as_index=False)["amount"].sum()
            if not category_df.empty:
                category_df["monthly_avg"] = category_df["amount"] / 3
                category_df = category_df.sort_values("monthly_avg", ascending=False)

        # Dữ liệu nền trong hồ sơ được dùng khi chưa có lịch sử giao dịch đủ 90 ngày.
        declared_income = safe_float(profile.get("monthly_income"))
        fixed_cost = safe_float(profile.get("fixed_expenses"))
        family_support = safe_float(profile.get("family_support_monthly"))
        debt_payment = safe_float(profile.get("monthly_debt_payment"))
        debt_balance = safe_float(profile.get("debt_balance"))
        savings = safe_float(profile.get("savings_balance"))
        emergency = safe_float(profile.get("emergency_fund"))
        dependents = int(safe_float(profile.get("dependents")))
        children_count = int(safe_float(profile.get("children_count")))
        family_status = profile.get("family_status") or "Chưa khai báo"

        monthly_income = monthly_income_tx if has_90_day_history and monthly_income_tx > 0 else declared_income
        if has_90_day_history and monthly_expense_tx > 0:
            recorded_family_support = 0.0
            family_rows = category_df[category_df["category"].astype(str) == "Hỗ trợ gia đình"] if not category_df.empty else pd.DataFrame()
            if not family_rows.empty:
                recorded_family_support = safe_float(family_rows["amount"].sum()) / 3
            monthly_expense = monthly_expense_tx + max(0.0, family_support - recorded_family_support)
            expense_source = "giao dịch trong 90 ngày"
        else:
            monthly_expense = fixed_cost + family_support
            expense_source = "hồ sơ cá nhân (ước tính)"

        income_source = "giao dịch trong 90 ngày" if has_90_day_history and monthly_income_tx > 0 else "hồ sơ cá nhân (ước tính)"
        monthly_obligations = monthly_expense + debt_payment
        monthly_surplus = monthly_income - monthly_obligations
        expense_ratio = monthly_obligations / monthly_income if monthly_income > 0 else None
        emergency_months = emergency / monthly_obligations if emergency > 0 and monthly_obligations > 0 else None
        priority = profile.get("financial_priority") or ""
        if priority == "Chưa chọn":
            priority = ""

        st.markdown("### Tóm tắt tình hình tài chính")
        c1, c2, c3 = st.columns(3)
        c1.metric("Thu nhập bình quân/tháng", money(monthly_income))
        c2.metric("Chi phí và trả nợ/tháng", money(monthly_obligations))
        c3.metric("Chênh lệch thu – chi", money(monthly_surplus))
        c1, c2, c3 = st.columns(3)
        c1.metric("Tiền tiết kiệm đã khai báo", money(savings))
        c2.metric("Dư nợ còn lại", money(debt_balance))
        c3.metric("Quỹ dự phòng", f"{emergency_months:.1f} tháng" if emergency_months is not None else "Chưa có số liệu")
        st.caption(
            f"Nguồn thu nhập: {income_source} • Nguồn chi phí: {expense_source}. "
            "Tiền tiết kiệm chung và quỹ dự phòng riêng được hiển thị tách biệt; hệ thống không tự coi toàn bộ tiền tiết kiệm là quỹ khẩn cấp."
        )

        st.markdown("### Nhận xét dựa trên dữ liệu đã khai báo")
        findings = []
        if monthly_income <= 0:
            findings.append(("info", "Chưa có dữ liệu thu nhập", "Hãy nhập thu nhập bình quân trong Hồ sơ cá nhân hoặc ghi nhận các khoản thu thực tế."))
        elif expense_ratio is not None:
            if expense_ratio >= 0.9:
                findings.append(("warning", "Tỷ lệ chi phí và trả nợ cao", f"Các khoản chi phí và trả nợ đang tương đương {expense_ratio:.1%} thu nhập theo dữ liệu hiện có. Bạn nên rà soát các khoản chi linh hoạt."))
            elif expense_ratio >= 0.7:
                findings.append(("warning", "Cần theo dõi dòng tiền", f"Chi phí và trả nợ đang chiếm {expense_ratio:.1%} thu nhập. Nên theo dõi ngân sách thường xuyên để tránh phát sinh thiếu hụt."))
            else:
                findings.append(("success", "Dòng tiền hiện có phần chênh lệch dương", f"Chi phí và trả nợ đang chiếm {expense_ratio:.1%} thu nhập. Phần chênh lệch ước tính là {money(monthly_surplus)}/tháng, trước các khoản chưa được ghi nhận."))

        if emergency_months is None:
            findings.append(("info", "Chưa có số liệu quỹ dự phòng riêng", "Hồ sơ chưa ghi nhận số tiền dành riêng cho tình huống khẩn cấp. Nếu bạn có khoản dự phòng, hãy nhập tại Hồ sơ cá nhân. Không nên mặc định toàn bộ tiền tiết kiệm là quỹ dự phòng."))
        elif emergency_months < 1:
            findings.append(("warning", "Quỹ dự phòng hiện còn mỏng", f"Số dư quỹ dự phòng đã khai báo tương đương khoảng {emergency_months:.1f} tháng chi phí và trả nợ."))
        elif emergency_months < 3:
            findings.append(("info", "Có thể tiếp tục xây dựng quỹ dự phòng", f"Quỹ dự phòng hiện tương đương khoảng {emergency_months:.1f} tháng chi phí và trả nợ. Mốc 3–6 tháng chỉ là tham khảo, cần điều chỉnh theo hoàn cảnh."))
        else:
            findings.append(("success", "Quỹ dự phòng đã có nền tảng", f"Quỹ dự phòng hiện tương đương khoảng {emergency_months:.1f} tháng chi phí và trả nợ."))

        if monthly_income > 0 and (debt_balance > 0 or debt_payment > 0):
            debt_ratio = debt_payment / monthly_income
            findings.append((
                "warning" if debt_ratio > 0.35 else "info",
                "Khoản nợ cần theo dõi",
                f"Dư nợ đã khai báo là {money(debt_balance)}; khoản trả nợ định kỳ là {money(debt_payment)}/tháng, tương đương {debt_ratio:.1%} thu nhập."
            ))
        if dependents > 0 or children_count > 0 or family_support > 0:
            findings.append((
                "info", "Nghĩa vụ gia đình đã khai báo",
                f"Tình trạng: {family_status}; số con: {children_count}; người phụ thuộc: {dependents}; hỗ trợ gia đình: {money(family_support)}/tháng. Hãy ghi nhận các khoản phát sinh thực tế để theo dõi chính xác."
            ))
        if priority:
            findings.append(("info", "Mục tiêu ưu tiên", f"Hồ sơ đang đặt ưu tiên: {priority}. Bạn có thể dùng mục tiêu này để định hướng kế hoạch tiết kiệm."))

        for level, title, message in findings:
            if level == "success":
                st.success(f"**{title}:** {message}")
            elif level == "warning":
                st.warning(f"**{title}:** {message}")
            else:
                st.info(f"**{title}:** {message}")

        if not has_90_day_history:
            st.info(
                f"Trong 90 ngày gần nhất, dữ liệu hiện trải dài khoảng {tracking_days} ngày với {recent_record_count} giao dịch. "
                "Chưa đủ thời gian hoặc số lượng bản ghi để tính bình quân 90 ngày đáng tin cậy; các chỉ số thu – chi đang tạm dùng số liệu khai báo trong hồ sơ. "
                "Hãy tiếp tục ghi nhận giao dịch để báo cáo thực tế hơn."
            )
        elif not category_df.empty:
            st.markdown("### Danh mục chi tiêu trong 90 ngày")
            top = category_df.iloc[0]
            st.write(
                f"Trong các khoản chi đã ghi nhận, **{top['category']}** là danh mục có tổng chi cao nhất, "
                f"bình quân khoảng **{money(top['monthly_avg'])}/tháng**."
            )
            plot_pie(category_df, "category", "amount", "Cơ cấu chi tiêu đã ghi nhận trong 90 ngày")
        else:
            st.info("Đã có lịch sử giao dịch 90 ngày nhưng chưa có khoản chi tiêu được ghi nhận để phân tích danh mục.")

        st.markdown("### Việc nên làm tiếp theo")
        next_steps = []
        if not has_90_day_history:
            next_steps.append("Tiếp tục nhập các khoản thu và chi thực tế. Khi dữ liệu trải dài đủ 90 ngày, FINLIFE mới hiển thị xu hướng chi tiêu theo danh mục.")
        if monthly_income <= 0:
            next_steps.append("Bổ sung thu nhập bình quân trong Hồ sơ cá nhân để hệ thống có cơ sở tính tỷ lệ ngân sách.")
        elif monthly_surplus <= 0:
            next_steps.append("Rà soát chi phí cố định, khoản hỗ trợ gia đình và lịch trả nợ; kiểm tra xem các số liệu trong hồ sơ có cần cập nhật không.")
        else:
            next_steps.append(f"Chênh lệch thu – chi đang ước tính {money(monthly_surplus)}/tháng. Bạn hãy chủ động đặt số tiền muốn dành cho tiết kiệm hoặc mục tiêu, thay vì áp dụng một tỷ lệ cố định cho mọi người.")
        if emergency_months is None:
            next_steps.append("Nếu có quỹ dự phòng riêng, cập nhật số tiền đó trong Hồ sơ cá nhân để tính số tháng có thể trang trải chi phí.")
        if priority:
            next_steps.append(f"Theo dõi tiến độ mục tiêu ưu tiên: {priority} trong mục Mục tiêu tiết kiệm.")
        for idx, step in enumerate(next_steps, start=1):
            st.markdown(f"**{idx}.** {step}")

        st.caption("Muốn đặt câu hỏi cụ thể về các con số này? Hãy dùng mục **Trợ lý tài chính** ở thanh điều hướng. Phần phân tích hiện tại chỉ tính toán từ dữ liệu, không tự tạo tư vấn khi thiếu thông tin.")
        if st.button("Lưu báo cáo phân tích", type="primary"):
            try:
                save_tool_record(
                    "ai_financial_analysis",
                    f"Báo cáo tài chính {date.today().strftime('%d/%m/%Y')}",
                    {
                        "monthly_income": float(monthly_income),
                        "monthly_expense": float(monthly_expense),
                        "debt_payment": float(debt_payment),
                        "debt_balance": float(debt_balance),
                        "savings_balance": float(savings),
                        "emergency_fund": float(emergency),
                        "emergency_months": float(emergency_months) if emergency_months is not None else None,
                        "monthly_surplus": float(monthly_surplus),
                        "expense_ratio": float(expense_ratio) if expense_ratio is not None else None,
                        "dependents": int(dependents),
                        "family_status": family_status,
                        "children_count": int(children_count),
                        "family_support_monthly": float(family_support),
                        "financial_priority": priority,
                        "income_source": income_source,
                        "expense_source": expense_source,
                        "tracking_days": int(tracking_days),
                        "has_90_day_history": bool(has_90_day_history),
                        "findings": [{"level": level, "title": title, "detail": message} for level, title, message in findings],
                        "next_steps": next_steps,
                    }
                )
                st.success("Đã lưu báo cáo vào lịch sử hồ sơ của bạn.")
            except Exception as e:
                notify_error("Không lưu được báo cáo phân tích", e)

        st.markdown("### Lịch sử báo cáo đã lưu")
        saved_analyses = db_select(
            "tool_records",
            filters=[("eq", ("tool_key", "ai_financial_analysis"))],
            order=("created_at", True),
            limit=10,
        )
        if saved_analyses:
            for saved in saved_analyses:
                with st.expander(f"{saved.get('title', 'Báo cáo tài chính')} • {saved.get('created_at', '')}"):
                    payload = saved.get("payload") or {}
                    st.write(
                        f"Thu nhập: {money(payload.get('monthly_income'))} • "
                        f"Chi phí: {money(payload.get('monthly_expense'))} • "
                        f"Chênh lệch thu – chi: {money(payload.get('monthly_surplus'))}"
                    )
                    st.caption(
                        f"Nguồn thu nhập: {payload.get('income_source', 'Không rõ')} • "
                        f"Nguồn chi phí: {payload.get('expense_source', 'Không rõ')}"
                    )
                    for item in payload.get("findings", []):
                        st.write(f"**{item.get('title', '')}:** {item.get('detail', '')}")
                    for idx, step in enumerate(payload.get("next_steps", []), start=1):
                        st.write(f"{idx}. {step}")
        else:
            st.caption("Bạn chưa lưu báo cáo nào.")
        st.caption("Kết quả mang tính tham khảo, được tính từ dữ liệu bạn khai báo và giao dịch đã nhập; không thay thế tư vấn đầu tư, thuế hoặc tín dụng chuyên nghiệp.")
    except Exception as e:
        notify_error("Không phân tích được hồ sơ tài chính", e)

elif page == "💬 Trợ lý tài chính":
    heading(
        "Chatbox trợ lý tài chính AI",
        "Trò chuyện với Gemini để phân tích thu nhập, chi tiêu, ngân sách, tiết kiệm, nợ và mục tiêu tài chính của hồ sơ hiện tại."
    )
    if get_api_key() and genai is not None:
        st.success(f"Gemini AI đang được bật • Model: {GEMINI_MODEL}")
        st.caption(
            "Dữ liệu tài chính cần thiết của hồ sơ đang mở sẽ được gửi đến Google Gemini để tạo câu trả lời. "
            "Email, mật khẩu, mã truy cập hồ sơ và thông tin xác thực không được đưa vào ngữ cảnh gửi đi."
        )
    elif not get_api_key():
        st.warning(
            "Chưa cấu hình GOOGLE_API_KEY. Hãy thêm GOOGLE_API_KEY trong Streamlit Cloud → App settings → Secrets "
            "để bật Gemini AI. Trong lúc chưa cấu hình, chatbot sẽ dùng trợ lý quy tắc nội bộ."
        )
    else:
        st.error("Chưa cài thư viện google-genai. Hãy kiểm tra requirements.txt và chờ Streamlit triển khai lại.")

    st.caption("Lịch sử trò chuyện được lưu riêng theo hồ sơ đang mở. Bạn có thể xóa lịch sử bất cứ lúc nào.")

    try:
        chat_history = load_ai_chat_history(limit=50)
        if chat_history:
            for message in chat_history:
                with st.chat_message(message["role"]):
                    st.markdown(message["content"])
        else:
            with st.chat_message("assistant"):
                st.markdown(
                    "Xin chào! Mình là **FINLIFE Gemini AI**. Mình có thể giúp bạn phân tích thu nhập, "
                    "chi tiêu, ngân sách, tiết kiệm, khoản nợ và mục tiêu tài chính dựa trên dữ liệu hồ sơ đang mở.\n\n"
                    "Ví dụ: **Dựa trên dữ liệu tháng này, tôi nên điều chỉnh khoản chi nào?**"
                )

        prompt = st.chat_input("Nhập câu hỏi tài chính của bạn...")
        if prompt:
            prompt = prompt.strip()
            if not prompt:
                st.warning("Bạn hãy nhập câu hỏi trước khi gửi.")
            elif len(prompt) > 2500:
                st.warning("Câu hỏi hơi dài. Vui lòng rút gọn dưới 2.500 ký tự.")
            else:
                try:
                    profile = active_profile or {}
                    # db_select applies the active profile's ownership filter.
                    transactions = db_select("transactions", order=("transaction_date", True), limit=300)
                    current_month = date.today().strftime("%Y-%m")
                    budgets = db_select("budgets", filters=[("eq", ("budget_month", current_month))], limit=200)
                    goals = db_select("goals", order=("created_at", True), limit=50)

                    if get_api_key() and genai is not None:
                        with st.spinner("FINLIFE Gemini AI đang phân tích dữ liệu của bạn..."):
                            answer = generate_gemini_financial_reply(
                                prompt, profile, transactions, budgets, goals, history=chat_history
                            )
                    else:
                        answer = generate_local_financial_reply(
                            prompt, profile, transactions, budgets, goals
                        )

                    save_ai_chat_message("user", prompt)
                    save_ai_chat_message("assistant", answer)
                    st.rerun()
                except Exception as exc:
                    notify_error("Không tạo được câu trả lời", exc)

        st.divider()
        left_chat, right_chat = st.columns([1, 3])
        with left_chat:
            if st.button("Xóa lịch sử chat", key=f"clear_ai_chat_{uid}", use_container_width=True):
                try:
                    clear_ai_chat_history()
                    st.success("Đã xóa lịch sử trò chuyện của hồ sơ hiện tại.")
                    st.rerun()
                except Exception as exc:
                    notify_error("Không xóa được lịch sử chat", exc)
        with right_chat:
            st.caption("Gợi ý: phân tích chi tiêu • lập ngân sách • kế hoạch tiết kiệm • quản lý nợ • quỹ dự phòng.")
    except Exception as exc:
        notify_error("Không tải được chatbox trợ lý tài chính", exc)

# =========================================================
# NEO FUTURE FINANCIAL FEATURES
# =========================================================
elif page == "💠 Financial Health Score":
    heading("Financial Health Score", "Điểm sức khỏe tài chính 0–100 được tính minh bạch từ dữ liệu của hồ sơ hiện tại.")
    try:
        tx_rows = db_select("transactions", order=("transaction_date", True), limit=2000)
        debts = db_select("debt_accounts", order=("created_at", False), limit=300)
        budgets_now = db_select("budgets", filters=[("eq", ("budget_month", date.today().strftime("%Y-%m")))], limit=300)
        df = pd.DataFrame(tx_rows)
        if not df.empty:
            df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0)
            df["transaction_date"] = pd.to_datetime(df["transaction_date"], errors="coerce")
            month_df = df[df["transaction_date"].dt.strftime("%Y-%m") == date.today().strftime("%Y-%m")]
            inc = float(month_df.loc[month_df.kind == "income", "amount"].sum())
            exp = float(month_df.loc[month_df.kind == "expense", "amount"].sum())
        else:
            month_df = pd.DataFrame(); inc = exp = 0.0
        income_base = inc if inc > 0 else profile_income
        expense_base = exp if len(month_df) else (profile_fixed_expenses + profile_variable_budget + safe_float(active_profile.get("family_support_monthly")))
        debt_balance_total = sum(safe_float(d.get("current_balance")) for d in debts)
        debt_payment = sum(safe_float(d.get("monthly_payment")) for d in debts)
        if not debts:
            debt_balance_total = safe_float(active_profile.get("debt_balance"))
            debt_payment = safe_float(active_profile.get("monthly_debt_payment"))
        emergency = safe_float(active_profile.get("emergency_fund"))
        # Transparent weighted score: cashflow 30, reserve 25, debt burden 20, budget discipline 15, data completeness 10.
        cash_score = 15 if income_base <= 0 else max(0, min(30, 30 * (1 - max(0, expense_base) / max(income_base, 1))))
        monthly_essential = max(1, safe_float(active_profile.get("fixed_expenses")) + safe_float(active_profile.get("family_support_monthly")))
        reserve_months = emergency / monthly_essential
        reserve_score = min(25, reserve_months / 6 * 25)
        debt_ratio = debt_payment / max(income_base, 1)
        debt_score = 20 if debt_payment <= 0 else max(0, 20 * (1 - min(debt_ratio / .5, 1)))
        planned = sum(safe_float(b.get("planned_amount")) for b in budgets_now)
        actual_budget_exp = exp
        budget_score = 12 if planned <= 0 else max(0, 15 * (1 - max(0, actual_budget_exp - planned) / max(planned, 1)))
        completeness = sum([bool(active_profile), income_base > 0, len(tx_rows) >= 5, bool(debts) or safe_float(active_profile.get("debt_balance")) > 0, emergency > 0])
        data_score = completeness / 5 * 10
        score = round(cash_score + reserve_score + debt_score + budget_score + data_score)
        score = max(0, min(100, score))
        a,b = st.columns([1,2])
        with a:
            st.markdown(f'<div class="neon-card" style="text-align:center"><div class="neon-kicker">FINANCIAL HEALTH SCORE</div><div class="neon-value neon-glow" style="font-size:64px">{score}<span style="font-size:22px">/100</span></div><div style="color:#80ddff">{"Rất tốt" if score>=80 else "Khá ổn" if score>=65 else "Cần cải thiện" if score>=45 else "Cần chú ý"}</div></div>', unsafe_allow_html=True)
            st.progress(score/100)
        with b:
            st.markdown("#### Các thành phần điểm")
            st.markdown('<div class="fl-table-caption">Điểm được chia theo 5 nhóm tiêu chí, tổng tối đa 100 điểm.</div>', unsafe_allow_html=True)
            parts = pd.DataFrame([{"Tiêu chí":"Dòng tiền", "Điểm":round(cash_score,1),"Tối đa":30},{"Tiêu chí":"Quỹ dự phòng", "Điểm":round(reserve_score,1),"Tối đa":25},{"Tiêu chí":"Nghĩa vụ nợ", "Điểm":round(debt_score,1),"Tối đa":20},{"Tiêu chí":"Ngân sách", "Điểm":round(budget_score,1),"Tối đa":15},{"Tiêu chí":"Độ đầy đủ dữ liệu", "Điểm":round(data_score,1),"Tối đa":10}])
            st.dataframe(parts, use_container_width=True, hide_index=True)
        with st.expander("Cách tính điểm sức khỏe tài chính"):
            st.caption("Trọng số: dòng tiền 30%, quỹ dự phòng 25%, nghĩa vụ nợ 20%, ngân sách 15%, độ đầy đủ dữ liệu 10%. Đây là chỉ số tham khảo nội bộ, không phải xếp hạng tín dụng.")
        if reserve_months < 1: st.warning("Quỹ dự phòng đang dưới 1 tháng chi phí thiết yếu. Hãy bổ sung số dư quỹ nếu bạn có nhưng chưa khai báo.")
        if debt_ratio > .35: st.warning("Khoản trả nợ hàng tháng đang chiếm tỷ trọng cao so với thu nhập được dùng để tính.")
        if len(tx_rows) < 5: st.info("Điểm hiện tại có độ tin cậy hạn chế vì bạn chưa có ít nhất 5 giao dịch. Hãy tiếp tục ghi chép để kết quả sát thực tế hơn.")
    except Exception as exc: notify_error("Không tính được Financial Health Score", exc)

elif page == "🔮 Cashflow Forecast":
    heading("Dự báo dòng tiền 6 tháng", "Dự báo tham khảo từ trung bình giao dịch gần đây hoặc thông tin nền trong hồ sơ.")
    try:
        tx_rows=db_select("transactions",order=("transaction_date",True),limit=2000)
        df=pd.DataFrame(tx_rows)
        if not df.empty:
            df["amount"]=pd.to_numeric(df["amount"],errors="coerce").fillna(0)
            df["transaction_date"]=pd.to_datetime(df["transaction_date"],errors="coerce")
            df=df.dropna(subset=["transaction_date"])
            df["month"]=df.transaction_date.dt.to_period("M").astype(str)
            recent=df[df.transaction_date >= (pd.Timestamp.today().normalize()-pd.Timedelta(days=90))]
        else: recent=pd.DataFrame()
        if not recent.empty:
            monthly=recent.pivot_table(index="month",columns="kind",values="amount",aggfunc="sum",fill_value=0)
            avg_income=float(monthly["income"].mean()) if "income" in monthly else 0
            avg_expense=float(monthly["expense"].mean()) if "expense" in monthly else 0
            source="Trung bình các tháng có giao dịch trong 90 ngày gần đây"
        else:
            avg_income=profile_income
            avg_expense=profile_fixed_expenses+profile_variable_budget+safe_float(active_profile.get("family_support_monthly"))
            source="Ước tính từ hồ sơ cá nhân; chưa có đủ giao dịch thực tế"
        debts=db_select("debt_accounts",limit=300)
        debt_pay=sum(safe_float(x.get("monthly_payment")) for x in debts) if debts else safe_float(active_profile.get("monthly_debt_payment"))
        avg_expense=max(0,avg_expense)
        st.info(f"Nguồn dữ liệu: {source}. Dự báo giả định thu nhập và chi phí bình quân giữ nguyên, chưa tính sự kiện bất thường hoặc lạm phát.")
        metrics([("Thu nhập bình quân dùng dự báo",money(avg_income),""),("Chi phí bình quân dùng dự báo",money(avg_expense),""),("Khoản trả nợ/tháng",money(debt_pay),"Được trừ riêng nếu chưa bao gồm trong chi phí hồ sơ.")])
        start_balance=safe_float(active_profile.get("savings_balance"))
        months=[]; running=start_balance
        for i in range(1,7):
            m=(pd.Timestamp.today().to_period("M")+i).strftime("%Y-%m")
            net=avg_income-avg_expense-debt_pay
            running += net
            months.append({"Tháng":m,"Thu nhập dự báo":avg_income,"Chi phí dự báo":avg_expense,"Trả nợ":debt_pay,"Dòng tiền ròng":net,"Số dư lũy kế ước tính":running})
        fdf=pd.DataFrame(months)
        st.markdown("#### Lộ trình dòng tiền 6 tháng")
        st.markdown('<div class="fl-section-note">Biểu đồ thể hiện số dư dự kiến sau khi cộng dòng tiền ròng từng tháng. Các con số là ước tính theo dữ liệu hiện có.</div>', unsafe_allow_html=True)
        if fdf["Số dư lũy kế ước tính"].abs().sum() == 0:
            st.markdown('<div class="fl-empty-state"><b>Chưa có dữ liệu để tạo đường dự báo có ý nghĩa</b><br/>Hãy khai báo thu nhập, chi phí hoặc ghi nhận giao dịch thực tế. Biểu đồ sẽ tự cập nhật khi có dữ liệu.</div>', unsafe_allow_html=True)
        else:
            fig = px.area(
                fdf, x="Tháng", y="Số dư lũy kế ước tính",
                markers=True, title="Số dư lũy kế dự báo",
                line_shape="spline"
            )
            fig.update_traces(
                line=dict(color="#62D9FF", width=3),
                marker=dict(size=8, color="#9A8CFF", line=dict(color="#EAF6FF", width=1)),
                fillcolor="rgba(54,151,220,.14)",
                hovertemplate="%{x}<br>Số dư dự kiến: %{y:,.0f} đ<extra></extra>"
            )
            st.plotly_chart(fig, use_container_width=True)
        with st.expander("Xem bảng dự báo chi tiết", expanded=False):
            st.dataframe(fdf.style.format({c:"{:,.0f} đ" for c in fdf.columns if c!="Tháng"}),use_container_width=True,hide_index=True)
        st.download_button("Tải dự báo CSV",fdf.to_csv(index=False).encode("utf-8-sig"),"financelife_cashflow_forecast.csv","text/csv")
    except Exception as exc: notify_error("Không dự báo được dòng tiền",exc)

elif page == "💳 Debt Manager":
    heading("Quản lý khoản nợ", "Theo dõi từng khoản vay, dư nợ, lãi suất, lịch trả và nghĩa vụ hàng tháng.")
    with st.form(f"debt_add_{uid}"):
        c1,c2=st.columns(2)
        with c1:
            debt_name=st.text_input("Tên khoản nợ",placeholder="Ví dụ: Vay mua laptop")
            lender=st.text_input("Ngân hàng / người cho vay",placeholder="Không bắt buộc")
            original=st.number_input("Số tiền vay ban đầu (VNĐ)",min_value=0.0,step=1000000.0)
            balance=st.number_input("Dư nợ hiện tại (VNĐ)",min_value=0.0,step=500000.0)
        with c2:
            rate=st.number_input("Lãi suất năm (%)",min_value=0.0,max_value=100.0,step=.5)
            payment=st.number_input("Khoản trả hàng tháng (VNĐ)",min_value=0.0,step=250000.0)
            due=st.number_input("Ngày đến hạn hàng tháng",1,31,10)
            start=fl_date_picker("Ngày bắt đầu", date.today(), "report_period_start")
        note=st.text_input("Ghi chú")
        submitted=st.form_submit_button("＋ Thêm khoản nợ",type="primary",use_container_width=True)
    if submitted:
        if not debt_name.strip(): st.error("Hãy nhập tên khoản nợ.")
        else:
            try:
                insert_owned("debt_accounts",{"name":debt_name.strip(),"lender":lender.strip(),"original_amount":original,"current_balance":balance,"annual_interest_rate":rate,"monthly_payment":payment,"due_day":int(due),"start_date":start.isoformat(),"note":note,"status":"Đang trả"})
                st.success("Đã thêm khoản nợ."); st.rerun()
            except Exception as exc: notify_error("Không lưu được khoản nợ",exc)
    try:
        debts=db_select("debt_accounts",order=("created_at",True),limit=300)
        total=sum(safe_float(d.get("current_balance")) for d in debts); monthly=sum(safe_float(d.get("monthly_payment")) for d in debts)
        metrics([("Tổng dư nợ",money(total),""),("Nghĩa vụ trả hàng tháng",money(monthly),""),("Số khoản nợ",str(len(debts)),"")])
        for debt in debts:
            with st.expander(f"{debt.get('name')} • Dư nợ {money(debt.get('current_balance'))}"):
                c1,c2=st.columns(2)
                with c1:
                    new_balance=st.number_input("Cập nhật dư nợ (VNĐ)",min_value=0.0,value=safe_float(debt.get("current_balance")),step=250000.0,key=f"debt_bal_{debt['id']}")
                    new_payment=st.number_input("Khoản trả/tháng",min_value=0.0,value=safe_float(debt.get("monthly_payment")),step=100000.0,key=f"debt_pay_{debt['id']}")
                with c2:
                    annual_rate=safe_float(debt.get("annual_interest_rate"))
                    st.write(f"Lãi suất: {annual_rate:.2f}%/năm")
                    st.write(f"Ngày đến hạn: ngày {debt.get('due_day',1)} hàng tháng")
                    monthly_rate=annual_rate/1200
                    if new_payment <= new_balance*monthly_rate and new_balance > 0 and monthly_rate > 0:
                        st.warning("Khoản trả hiện tại chưa đủ bù lãi ước tính mỗi tháng.")
                    elif new_payment > 0 and new_balance > 0:
                        if monthly_rate == 0:
                            payoff_months=new_balance/new_payment
                        else:
                            ratio=1-monthly_rate*new_balance/new_payment
                            payoff_months=(-__import__("math").log(ratio)/__import__("math").log(1+monthly_rate)) if ratio>0 else None
                        if payoff_months:
                            st.caption(f"Thời gian trả hết ước tính: khoảng {int(__import__('math').ceil(payoff_months))} tháng, giả định lãi suất và khoản trả không đổi.")
                if st.button("Lưu cập nhật",key=f"save_debt_{debt['id']}"):
                    db_update("debt_accounts",debt["id"],{"current_balance":new_balance,"monthly_payment":new_payment}); st.success("Đã cập nhật."); st.rerun()
                if st.button("Xóa khoản nợ",key=f"del_debt_{debt['id']}"):
                    db_delete("debt_accounts",debt["id"]); st.rerun()
        if not debts: st.info("Chưa có khoản nợ nào. Nếu không có nợ, bạn không cần thêm dữ liệu.")
    except Exception as exc: notify_error("Không tải được khoản nợ",exc)

elif page == "📑 Monthly Report":
    heading("Báo cáo tài chính hàng tháng", "Tổng hợp giao dịch thực tế, ngân sách và tiến độ mục tiêu trong tháng bạn chọn.")
    report_month=fl_date_picker("Chọn tháng báo cáo", date.today().replace(day=1), "monthly_report_month").strftime("%Y-%m")
    try:
        rows=db_select("transactions",order=("transaction_date",True),limit=2000)
        df=pd.DataFrame(rows)
        if not df.empty:
            df["amount"]=pd.to_numeric(df["amount"],errors="coerce").fillna(0)
            mdf=df[df.transaction_date.astype(str).str.startswith(report_month)]
            inc=float(mdf.loc[mdf.kind=="income","amount"].sum()); exp=float(mdf.loc[mdf.kind=="expense","amount"].sum())
        else: mdf=pd.DataFrame(); inc=exp=0.0
        budgets=db_select("budgets",filters=[("eq",("budget_month",report_month))],limit=300)
        planned=sum(safe_float(x.get("planned_amount")) for x in budgets)
        goals=db_select("goals",limit=300)
        metrics([("Tổng thu",money(inc),"Giao dịch thực tế"),("Tổng chi",money(exp),"Giao dịch thực tế"),("Dòng tiền ròng",money(inc-exp),"Thu trừ chi"),("Ngân sách đã lập",money(planned),"")])
        if not mdf.empty:
            expenses_df=mdf[mdf.kind=="expense"]
            if not expenses_df.empty:
                by_cat=expenses_df.groupby("category",as_index=False).amount.sum().sort_values("amount",ascending=False)
                st.plotly_chart(px.bar(by_cat,x="category",y="amount",title="Chi tiêu theo danh mục"),use_container_width=True)
                st.dataframe(by_cat.style.format({"amount":"{:,.0f} đ"}),use_container_width=True,hide_index=True)
            st.markdown("#### Giao dịch trong kỳ")
            st.dataframe(mdf[[c for c in ["transaction_date","title","kind","category","amount","note"] if c in mdf.columns]],use_container_width=True,hide_index=True)
        else: st.info("Chưa có giao dịch thực tế trong tháng này. Báo cáo chưa thể kết luận xu hướng chi tiêu.")
        st.markdown("#### Mục tiêu tiết kiệm đang theo dõi")
        if goals:
            gdf=pd.DataFrame(goals); gdf["Tiến độ"]=(pd.to_numeric(gdf.saved_amount,errors="coerce").fillna(0)/pd.to_numeric(gdf.target_amount,errors="coerce").replace(0,1)).clip(0,1)
            st.dataframe(gdf[["name","target_amount","saved_amount","Tiến độ"]].style.format({"target_amount":"{:,.0f} đ","saved_amount":"{:,.0f} đ","Tiến độ":"{:.1%}"}),use_container_width=True,hide_index=True)
        report_payload=mdf.to_csv(index=False).encode("utf-8-sig") if not mdf.empty else b""
        st.download_button("Tải giao dịch báo cáo CSV",report_payload,f"financelife_report_{report_month}.csv","text/csv",disabled=mdf.empty)
    except Exception as exc: notify_error("Không tạo được báo cáo tháng",exc)

elif page == "🧪 What-if Simulator":
    heading("What-if Simulator", "Thử thay đổi các giả định để xem dòng tiền có thể biến động ra sao. Mô phỏng không sửa dữ liệu đã lưu.")
    baseline_income=profile_income
    baseline_expense=profile_fixed_expenses+profile_variable_budget+safe_float(active_profile.get("family_support_monthly"))
    debt_pay= safe_float(active_profile.get("monthly_debt_payment"))
    debts=db_select("debt_accounts",limit=300)
    if debts: debt_pay=sum(safe_float(d.get("monthly_payment")) for d in debts)
    if baseline_income<=0:
        st.warning("Hãy khai báo thu nhập bình quân trong hồ sơ trước khi mô phỏng.")
    else:
        st.caption(f"Kịch bản cơ sở lấy từ hồ sơ: thu nhập {money(baseline_income)}, chi phí {money(baseline_expense)}, trả nợ {money(debt_pay)} mỗi tháng.")
        c1,c2=st.columns(2)
        with c1:
            income_change=st.slider("Thay đổi thu nhập (%)",-50,100,0,5)
            expense_change=st.slider("Thay đổi chi phí (%)",-50,100,0,5)
        with c2:
            extra_payment=st.number_input("Trả nợ thêm mỗi tháng (VNĐ)",min_value=0.0,value=0.0,step=250000.0)
            months=st.slider("Thời gian mô phỏng (tháng)",1,24,6)
        new_income=baseline_income*(1+income_change/100)
        new_expense=baseline_expense*(1+expense_change/100)
        net=new_income-new_expense-debt_pay-extra_payment
        metrics([("Thu nhập giả định",money(new_income),""),("Chi phí giả định",money(new_expense),""),("Dòng tiền ròng/tháng",money(net),"Sau khoản trả nợ"),("Tích lũy thay đổi trong kỳ",money(net*months),f"{months} tháng, chưa tính lãi suất")])
        if net<0: st.error("Kịch bản này tạo dòng tiền âm. Hãy thử giảm chi phí hoặc điều chỉnh mức trả nợ thêm.")
        else: st.success("Kịch bản này có dòng tiền dương theo các giả định bạn chọn.")
        scen=pd.DataFrame([{"Kịch bản":"Hiện tại","Thu nhập":baseline_income,"Chi phí":baseline_expense,"Trả nợ":debt_pay,"Dòng tiền":baseline_income-baseline_expense-debt_pay},{"Kịch bản":"Giả định","Thu nhập":new_income,"Chi phí":new_expense,"Trả nợ":debt_pay+extra_payment,"Dòng tiền":net}])
        st.plotly_chart(px.bar(scen,x="Kịch bản",y="Dòng tiền",color="Kịch bản",title="So sánh dòng tiền hiện tại và giả định"),use_container_width=True)

elif page == "🔥 Financial Habits":
    heading("Financial Habit Tracker", "Xây dựng thói quen tài chính nhỏ, đều đặn và có thể đo lường.")
    with st.form(f"habit_add_{uid}"):
        c1,c2=st.columns([2,1])
        with c1: habit_name=st.text_input("Tên thói quen",placeholder="Ví dụ: Ghi lại chi tiêu mỗi ngày")
        with c2:
            habit_category=st.selectbox("Nhóm",["Ghi chép","Tiết kiệm","Kiểm soát chi tiêu","Học tập tài chính"])
            target_week=st.number_input("Mục tiêu lần/tuần",1,7,5)
        add_habit=st.form_submit_button("＋ Tạo thói quen",type="primary",use_container_width=True)
    if add_habit:
        if habit_name.strip():
            insert_owned("financial_habits",{"name":habit_name.strip(),"category":habit_category,"target_per_week":int(target_week)})
            st.success("Đã tạo thói quen."); st.rerun()
        else: st.error("Hãy nhập tên thói quen.")
    try:
        habits=db_select("financial_habits",order=("created_at",False),limit=200)
        logs=db_select("habit_logs",order=("log_date",True),limit=1000)
        week_start=(date.today()-timedelta(days=date.today().weekday())).isoformat()
        week_logs=[x for x in logs if str(x.get("log_date",""))>=week_start and safe_float(x.get("completed"))==1]
        weekly_target=sum(int(safe_float(h.get("target_per_week"))) for h in habits)
        completion_rate=min(1.0,len(week_logs)/weekly_target) if weekly_target else 0.0
        metrics([("Thói quen đang theo dõi",str(len(habits)),""),("Lần hoàn thành tuần này",str(len(week_logs)),""),("Tiến độ mục tiêu tuần",f"{completion_rate:.0%}","")])
        if weekly_target:
            st.progress(completion_rate, text="Tiến độ hoàn thành mục tiêu thói quen tuần này")
        for h in habits:
            with st.container(border=True):
                st.markdown(f"**{h.get('name')}** · {h.get('category')} · mục tiêu {h.get('target_per_week')} lần/tuần")
                done_today=any(x.get("habit_id")==h.get("id") and x.get("log_date")==date.today().isoformat() and safe_float(x.get("completed"))==1 for x in logs)
                if done_today: st.success("Bạn đã hoàn thành hôm nay.")
                elif st.button("✓ Đánh dấu hoàn thành hôm nay",key=f"habit_done_{h['id']}"):
                    try:
                        db_insert("habit_logs",{"user_id":uid,"habit_id":h["id"],"log_date":date.today().isoformat(),"completed":1,"note":""})
                        st.rerun()
                    except Exception as exc:
                        if "unique" in str(exc).lower(): st.info("Thói quen đã được đánh dấu hôm nay.")
                        else: notify_error("Không lưu được nhật ký thói quen",exc)
                recent=[x for x in logs if x.get("habit_id")==h.get("id") and safe_float(x.get("completed"))==1]
                st.caption(f"Đã hoàn thành {len(recent)} lần tổng cộng.")
        if not habits: st.info("Chưa có thói quen. Hãy tạo thói quen đầu tiên ở phía trên.")
    except Exception as exc: notify_error("Không tải được thói quen tài chính",exc)

# =========================================================
# ORIGINAL 7 FINANCIAL TOOLS
# =========================================================
elif page == "— 7 CÔNG CỤ TÀI CHÍNH —":
    heading("7 công cụ tính toán tài chính", "Nhập các thông tin cần thiết để nhận kết quả tham khảo. Bạn có thể lưu kết quả vào lịch sử hồ sơ cá nhân.")
    st.info("Chọn nhóm **Phân tích và tính toán** ở menu bên trái, sau đó chọn một trong bảy công cụ. Mỗi công cụ có phần giải thích đầu trang để bạn biết cần nhập gì và đọc kết quả như thế nào.")

elif page == "⏱️ Rate Calculator":
    heading("Tính giá dịch vụ Freelancer", "Ước tính mức giá theo giờ và báo giá dự án dựa trên thu nhập mong muốn, chi phí và thời gian làm việc.")
    st.info("Cách hiểu: hệ thống ước tính doanh thu cần có để đạt thu nhập mong muốn sau chi phí và thuế, sau đó chia cho số giờ có thể tính phí.")
    c1,c2 = st.columns(2)
    with c1:
        target = st.number_input("Thu nhập mong muốn/tháng (VNĐ)", min_value=0.0, value=profile_income if profile_income > 0 else 25000000.0, step=500000.0, key=f"rate_target_{uid}_{profile_updated_key}")
        fixed = st.number_input("Chi phí cố định/tháng (VNĐ)", min_value=0.0, value=profile_fixed_expenses, step=100000.0, key=f"rate_fixed_{uid}_{profile_updated_key}")
        tax = st.slider("Tỷ lệ thuế dự kiến (%)",0,40,10)/100
    with c2:
        off = st.number_input("Ngày nghỉ/năm (gồm cuối tuần)",0,300,104)
        hours = st.number_input("Giờ làm/ngày",1.0,16.0,6.0)
        billable = st.slider("Tỷ lệ giờ tính phí (%)",10,100,65)/100
    available = max(1,((365-off)/12)*hours*billable)
    monthly_revenue = (target+fixed)/max(1-tax,.01)
    hourly = monthly_revenue/available
    metrics([("Doanh thu cần đạt",money(monthly_revenue),""),("Giá tối thiểu/giờ",money(hourly),""),("Giá tối thiểu/ngày",money(hourly*hours),"")])
    proj_hours = st.number_input("Số giờ dự án",1,5000,20)
    extra = st.slider("Dự phòng phát sinh (%)",0,100,15)
    suggested_quote = hourly*proj_hours*(1+extra/100)
    st.metric("Báo giá đề xuất",money(suggested_quote))
    if st.button("Lưu kết quả tính giá", key="save_rate_tool"):
        try:
            save_tool_record("rate_calculator","Tính giá Freelancer",{
                "target_income":target,"fixed_cost":fixed,"tax_rate":tax,
                "days_off":off,"hours_per_day":hours,"billable_ratio":billable,
                "hourly_rate":hourly,"daily_rate":hourly*hours,
                "project_hours":proj_hours,"suggested_quote":suggested_quote
            })
            st.success("Đã lưu kết quả.")
        except Exception as e: notify_error("Không lưu được",e)

elif page == "🧾 Thuế TNCN Freelancer":
    heading("Ước tính thuế thu nhập cá nhân", "Nhập doanh thu và các giả định của bạn để ước tính số thuế. Kết quả chỉ dùng để tham khảo.")
    st.info("Cách hiểu: nhập doanh thu, khoản giảm trừ, bảo hiểm và thuế suất giả định. Công cụ tính thu nhập tính thuế rồi ước tính số thuế tương ứng; cần đối chiếu quy định hiện hành cho trường hợp thực tế.")
    st.warning("Giả định khấu trừ tại nguồn theo ngưỡng và tỷ lệ do bạn nhập; không thay thế quyết toán thuế.")
    tax_default = profile_income if profile_income > 0 else 0.0
    st.caption("Doanh thu được gợi ý từ thu nhập bình quân trong hồ sơ nếu bạn đã khai báo; hãy thay bằng doanh thu freelance chịu thuế thực tế.")
    contracts = fl_data_editor(pd.DataFrame([
        {"Hợp đồng":"Thu nhập freelance (điều chỉnh theo thực tế)","Doanh thu":tax_default,"Ngưỡng khấu trừ":2000000,"Tỷ lệ (%)":10}
    ]),num_rows="dynamic",use_container_width=True,key=f"tax_contracts_tool_{uid}_{profile_updated_key}")
    gross=0; withheld=0
    for _,r in contracts.iterrows():
        amount=safe_float(r.get("Doanh thu")); threshold=safe_float(r.get("Ngưỡng khấu trừ")); rate=safe_float(r.get("Tỷ lệ (%)"))/100
        gross+=amount
        if amount>=threshold and amount>0: withheld+=amount*rate
    a,b=st.columns(2)
    with a:
        deps=st.number_input("Số người phụ thuộc",0,20,0)
        self_d=st.number_input("Giảm trừ bản thân/tháng",min_value=0.0,value=11000000.0,step=500000.0)
        dep_d=st.number_input("Giảm trừ/người phụ thuộc/tháng",min_value=0.0,value=4400000.0,step=100000.0)
    with b:
        months=st.number_input("Số tháng có thu nhập",1,12,12)
        insurance=st.number_input("Bảo hiểm tự đóng/năm",min_value=0.0,value=0.0,step=100000.0)
        rate=st.slider("Thuế suất hiệu dụng (%)",0,35,10)/100
    taxable=max(0,gross-self_d*months-dep_d*deps*months-insurance)
    tax_due=taxable*rate
    metrics([("Doanh thu",money(gross),""),("Đã khấu trừ",money(withheld),""),("Thuế ước tính",money(tax_due),"")])
    diff=tax_due-withheld
    if diff>0: st.error(f"Ước tính cần nộp thêm: {money(diff)}")
    elif diff<0: st.success(f"Ước tính có thể được hoàn/đối trừ: {money(-diff)}")
    else: st.info("Thuế ước tính bằng số đã khấu trừ.")
    if st.button("Lưu kết quả ước tính thuế",key="save_tax_tool"):
        try:
            save_tool_record("pit_estimator",f"Ước tính thuế {date.today().year}",{
                "gross_income":gross,"withheld_tax":withheld,"taxable_income":taxable,
                "estimated_tax":tax_due,"additional_or_refund":diff
            })
            st.success("Đã lưu kết quả thuế.")
        except Exception as e: notify_error("Không lưu được",e)

elif page == "🫙 Chia dòng tiền":
    heading("Phân bổ khoản thu nhập", "Chia số tiền vừa nhận thành các quỹ như sinh hoạt, thuế, tiết kiệm và tái đầu tư.")
    st.info("Cách dùng: nhập số tiền vừa nhận, chọn chia theo tỷ lệ phần trăm hoặc số tiền cụ thể. Tổng phần đã phân bổ không nên vượt quá khoản tiền nhận được.")
    income=st.number_input("Khoản tiền vừa nhận (VNĐ)", min_value=0.0, value=profile_income if profile_income > 0 else 0.0, step=500000.0, key=f"income_split_amount_{uid}_{profile_updated_key}")
    if profile_income > 0:
        st.caption(f"Đã tự điền mức thu nhập bình quân trong hồ sơ: {money(profile_income)}. Hãy sửa thành khoản tiền thực tế vừa nhận nếu khác.")
    labels=["Quỹ thuế","Quỹ tháng thấp","Sinh hoạt","Tái đầu tư","Tiết kiệm"]
    mode=st.radio("Phân bổ theo",["Tỷ lệ (%)","Số tiền"],horizontal=True)
    if mode=="Tỷ lệ (%)":
        defaults=[10,25,40,15,10]; cols=st.columns(5); vals=[]
        for i,(col,label,default) in enumerate(zip(cols,labels,defaults)):
            with col: vals.append(st.number_input(label+" (%)",0.0,100.0,float(default),1.0,key=f"income_split_{i}"))
        amounts=[income*x/100 for x in vals]
        if sum(vals)>100: st.error("Tổng tỷ lệ vượt 100%.")
    else:
        cols=st.columns(5); amounts=[]
        for i,(col,label) in enumerate(zip(cols,labels)):
            with col:
                amounts.append(st.number_input(label+" (VNĐ)",min_value=0.0,value=0.0,step=100000.0,key=f"income_amt_{i}"))
    df=pd.DataFrame({"Quỹ":labels,"Số tiền":amounts})
    metrics([("Tổng nhận",money(income),""),("Đã phân bổ",money(sum(amounts)),""),("Còn lại",money(income-sum(amounts)),"")])
    st.dataframe(df,use_container_width=True,hide_index=True)
    plot_pie(df,"Quỹ","Số tiền","Cơ cấu phân bổ")
    if st.button("Lưu phương án phân bổ",key="save_split_tool"):
        try:
            save_tool_record("income_split","Phân bổ dòng tiền",{
                "received_amount":income,
                "allocations":dict(zip(labels,[float(x) for x in amounts]))
            })
            st.success("Đã lưu phương án phân bổ.")
        except Exception as e: notify_error("Không lưu được",e)

elif page == "📄 Báo giá & Invoice":
    heading("Lập báo giá cho khách hàng", "Nhập hạng mục, số lượng và đơn giá để tính tổng tiền cần báo cho khách hàng.")
    st.info("Cách dùng: điền thông tin người bán và khách hàng, cập nhật từng hạng mục. Hệ thống tính thành tiền, VAT và tổng thanh toán.")
    a,b=st.columns(2)
    with a:
        provider=st.text_input("Tên cá nhân / đơn vị cung cấp dịch vụ","Tên studio của bạn")
        customer=st.text_input("Khách hàng")
        contact=st.text_input("Thông tin liên hệ")
    with b:
        code=st.text_input("Mã báo giá",f"QT-{date.today():%Y%m%d}")
        bank=st.text_input("Thông tin chuyển khoản")
        vat=st.number_input("VAT (%)",0.0,30.0,0.0,.5)
    items=fl_data_editor(pd.DataFrame([
        {"Hạng mục":"Thiết kế bộ nhận diện","Số lượng":1,"Đơn giá":5000000},
        {"Hạng mục":"Thiết kế ấn phẩm","Số lượng":3,"Đơn giá":800000}
    ]),num_rows="dynamic",use_container_width=True,key="quote_items_tool")
    items["Số lượng"]=pd.to_numeric(items["Số lượng"],errors="coerce").fillna(0)
    items["Đơn giá"]=pd.to_numeric(items["Đơn giá"],errors="coerce").fillna(0)
    items["Thành tiền"]=items["Số lượng"]*items["Đơn giá"]
    subtotal=items["Thành tiền"].sum(); vat_amt=subtotal*vat/100
    st.markdown(f"**{provider}**  \nKhách hàng: {customer}  \nLiên hệ: {contact}  \nMã: {code}  \nChuyển khoản: {bank}")
    st.dataframe(items,use_container_width=True,hide_index=True)
    metrics([("Tạm tính",money(subtotal),""),("VAT",money(vat_amt),""),("Tổng thanh toán",money(subtotal+vat_amt),"")])
    if st.button("Lưu báo giá vào lịch sử",key="save_quote_tool"):
        try:
            save_tool_record("quote",code,{
                "provider":provider,"customer":customer,"contact":contact,"bank":bank,
                "items":items.to_dict(orient="records"),"vat_percent":vat,
                "subtotal":float(subtotal),"vat_amount":float(vat_amt),
                "total":float(subtotal+vat_amt)
            })
            st.success("Đã lưu báo giá.")
        except Exception as e: notify_error("Không lưu được báo giá",e)

elif page == "⚖️ Personal Budget Split":
    heading("Phân bổ ngân sách cá nhân 50/30/20", "Tính cách chia thu nhập hàng tháng thành ba nhóm: nhu cầu thiết yếu, mong muốn cá nhân và tiết kiệm/trả nợ.")
    st.info("Quy tắc tham khảo: 50% cho nhu cầu thiết yếu, 30% cho mong muốn cá nhân và 20% cho tiết kiệm hoặc trả nợ. Bạn có thể thay đổi tỷ lệ để phù hợp với tình hình thực tế.")
    monthly_income = st.number_input(
        "Thu nhập thực nhận mỗi tháng (VNĐ)", min_value=0.0,
        value=profile_income if profile_income > 0 else 0.0,
        step=500000.0, format="%.0f", key=f"split_503020_income_{uid}_{profile_updated_key}"
    )
    if profile_income > 0:
        st.caption(f"Tự lấy thu nhập bình quân từ Hồ sơ cá nhân: {money(profile_income)}. Bạn có thể thay đổi nếu thu nhập tháng này khác mức bình quân.")
    else:
        st.warning("Bạn chưa khai báo thu nhập trong Hồ sơ cá nhân; nhập số tiền bên dưới hoặc cập nhật hồ sơ để tự điền ở lần sau.")
    c1, c2, c3 = st.columns(3)
    with c1:
        essential_pct = st.number_input("Nhu cầu thiết yếu (%)", min_value=0.0, max_value=100.0, value=50.0, step=1.0)
    with c2:
        personal_pct = st.number_input("Mong muốn cá nhân (%)", min_value=0.0, max_value=100.0, value=30.0, step=1.0)
    with c3:
        saving_pct = st.number_input("Tiết kiệm / trả nợ (%)", min_value=0.0, max_value=100.0, value=20.0, step=1.0)
    total_pct = essential_pct + personal_pct + saving_pct
    if abs(total_pct - 100) > 0.001:
        st.warning(f"Tổng tỷ lệ hiện tại là {total_pct:.1f}%. Hãy điều chỉnh để tổng bằng 100%.")
    else:
        budget = pd.DataFrame([
            {"Nhóm ngân sách": "Nhu cầu thiết yếu", "Tỷ lệ": essential_pct, "Ngân sách đề xuất": monthly_income * essential_pct / 100},
            {"Nhóm ngân sách": "Mong muốn cá nhân", "Tỷ lệ": personal_pct, "Ngân sách đề xuất": monthly_income * personal_pct / 100},
            {"Nhóm ngân sách": "Tiết kiệm / trả nợ", "Tỷ lệ": saving_pct, "Ngân sách đề xuất": monthly_income * saving_pct / 100},
        ])
        metrics([
            ("Thiết yếu", money(monthly_income * essential_pct / 100), f"{essential_pct:.0f}% thu nhập"),
            ("Mong muốn", money(monthly_income * personal_pct / 100), f"{personal_pct:.0f}% thu nhập"),
            ("Tiết kiệm / trả nợ", money(monthly_income * saving_pct / 100), f"{saving_pct:.0f}% thu nhập"),
        ])
        st.dataframe(budget, use_container_width=True, hide_index=True)
        plot_pie(budget, "Nhóm ngân sách", "Ngân sách đề xuất", "Phân bổ thu nhập cá nhân")
        st.caption("Đây là tỷ lệ tham khảo. Người dùng nên điều chỉnh dựa trên chi phí thực tế, nợ phải trả và mục tiêu cá nhân.")
        if st.button("Lưu phương án ngân sách cá nhân", key="save_personal_budget"):
            try:
                save_tool_record("personal_budget_50_30_20", "Phân bổ ngân sách cá nhân", {
                    "monthly_income": float(monthly_income),
                    "essential_percent": float(essential_pct),
                    "personal_percent": float(personal_pct),
                    "saving_percent": float(saving_pct),
                    "budget": budget.to_dict(orient="records"),
                })
                st.success("Đã lưu phương án vào lịch sử hồ sơ của bạn.")
            except Exception as e:
                notify_error("Không lưu được phương án", e)

elif page == "🎯 Personal Expense Plan":
    heading("Dự trù chi phí mục tiêu cá nhân", "Lập danh sách các khoản tiền bạn dự kiến cần chi cho một kế hoạch cá nhân và tính tổng ngân sách cần chuẩn bị.")
    plan_name = st.text_input("Tên kế hoạch", value="Kế hoạch cá nhân của tôi", placeholder="Ví dụ: Du lịch, học tập, mua laptop, chuyển nhà")
    flexible_default = profile_variable_budget if profile_variable_budget > 0 else 0.0
    defaults = pd.DataFrame([
        {"Khoản chi": "Chi phí linh hoạt theo hồ sơ", "Dự toán (VNĐ)": flexible_default},
        {"Khoản chi": "Chi phí phát sinh", "Dự toán (VNĐ)": 0},
    ])
    st.caption("Đã gợi ý ngân sách linh hoạt từ hồ sơ cá nhân. Bạn có thể thêm hoặc sửa các khoản theo kế hoạch cụ thể.")
    costs = fl_data_editor(defaults, num_rows="dynamic", use_container_width=True, key="personal_expense_plan_editor")
    costs["Dự toán (VNĐ)"] = pd.to_numeric(costs["Dự toán (VNĐ)"], errors="coerce").fillna(0).clip(lower=0)
    reserve = st.slider("Tỷ lệ dự phòng (%)", 0, 50, 10)
    subtotal = float(costs["Dự toán (VNĐ)"].sum())
    contingency = subtotal * reserve / 100
    total = subtotal + contingency
    metrics([("Tổng các khoản", money(subtotal), "Tổng chi phí bạn đã nhập"), ("Khoản dự phòng", money(contingency), f"{reserve}% dự phòng"), ("Ngân sách cần chuẩn bị", money(total), "Tổng dự toán")])
    if not costs.empty:
        plot_pie(costs, "Khoản chi", "Dự toán (VNĐ)", f"Cơ cấu chi phí: {plan_name}")
    if st.button("Lưu kế hoạch chi phí cá nhân", key="save_personal_expense_plan"):
        try:
            save_tool_record("personal_expense_plan", f"Dự trù: {plan_name}", {
                "plan_name": plan_name,
                "items": costs.to_dict(orient="records"),
                "reserve_percent": int(reserve),
                "subtotal": subtotal,
                "total": total,
            })
            st.success("Đã lưu kế hoạch vào hồ sơ cá nhân của bạn.")
        except Exception as e:
            notify_error("Không lưu được kế hoạch", e)

elif page == "🌱 Goal Savings Calculator":
    heading("Tính số tiền tiết kiệm mỗi tháng", "Tính khoản cần dành ra hàng tháng để đạt mục tiêu trong thời gian bạn lựa chọn.")
    st.info("Cách tính: lấy số tiền mục tiêu trừ số tiền đã có, sau đó ước tính khoản góp đều mỗi tháng theo thời gian và lãi suất giả định.")
    a,b=st.columns(2)
    with a:
        goal=st.number_input("Số tiền mục tiêu",min_value=0.0,value=500000000.0,step=5000000.0)
        current=st.number_input("Số tiền hiện có", min_value=0.0, value=profile_savings, step=1000000.0, key=f"goal_calc_current_{uid}_{profile_updated_key}")
    with b:
        months=st.number_input("Thời gian (tháng)",1,600,36)
        rate=st.number_input("Lãi suất giả định (%/năm)",0.0,30.0,4.0,.5)/100
    remaining=max(0,goal-current); r=rate/12
    monthly=remaining/months if r==0 else (remaining*r/((1+r)**months-1) if remaining else 0)
    metrics([("Còn thiếu",money(remaining),""),("Cần góp/tháng",money(monthly),""),("Tổng góp trong kỳ",money(monthly*months),"")])
    balance=current; rows=[{"Tháng":0,"Số dư":balance}]
    for m in range(1,int(months)+1):
        balance=balance*(1+r)+monthly; rows.append({"Tháng":m,"Số dư":balance})
    plot_line(pd.DataFrame(rows),"Tháng","Số dư","Lộ trình tích lũy")
    if st.button("Lưu lộ trình tích lũy",key="save_goal_savings_tool"):
        try:
            save_tool_record("goal_savings","Lộ trình tích lũy",{
                "target":goal,"current":current,"months":months,
                "annual_rate":rate,"monthly_contribution":float(monthly)
            })
            st.success("Đã lưu lộ trình.")
        except Exception as e: notify_error("Không lưu được",e)

# =========================================================
# SMART TRANSACTION INPUT – quick templates, one-confirmation workflow
# =========================================================
elif page == "⚡ Smart Transaction Input":
    heading("Nhập giao dịch nhanh", "Ghi nhận một khoản thu hoặc chi trong vài giây. Chọn mẫu để hệ thống tự điền tên và danh mục; bạn chỉ cần kiểm tra số tiền rồi xác nhận.")
    templates = {
        "Ăn uống": ("expense", "Ăn uống", "Bữa ăn"),
        "Di chuyển": ("expense", "Di chuyển", "Xăng xe / đi lại"),
        "Mua sắm": ("expense", "Mua sắm", "Mua sắm cá nhân"),
        "Hóa đơn": ("expense", "Hóa đơn", "Thanh toán hóa đơn"),
        "Lương": ("income", "Lương", "Lương tháng"),
        "Freelance": ("income", "Freelance", "Thu nhập dự án"),
        "Khác": ("expense", "Khác", "Giao dịch khác"),
    }
    chosen_template = st.selectbox("Chọn mẫu giao dịch", list(templates), key="quick_tx_template")
    t_kind, t_category, t_title = templates[chosen_template]
    with st.form("quick_transaction_form", clear_on_submit=True):
        a,b = st.columns(2)
        with a:
            quick_kind = st.radio("Loại giao dịch", ["Chi tiêu", "Thu nhập"], index=0 if t_kind == "expense" else 1, horizontal=True)
            quick_title = st.text_input("Tên giao dịch", value=t_title)
            quick_amount = st.number_input("Số tiền (VNĐ)", min_value=0.0, value=0.0, step=10000.0, format="%.0f")
        with b:
            quick_categories = ["Ăn uống", "Nhà ở", "Di chuyển", "Mua sắm", "Giải trí", "Sức khỏe", "Giáo dục", "Hóa đơn", "Du lịch", "Lương", "Freelance", "Kinh doanh", "Hoa hồng", "Thưởng", "Khác"]
            quick_category = st.selectbox("Danh mục", quick_categories, index=quick_categories.index(t_category) if t_category in quick_categories else 0)
            quick_date = fl_date_picker("Ngày phát sinh", date.today(), "quick_tx_date")
            quick_note = st.text_input("Ghi chú (không bắt buộc)")
        quick_save = st.form_submit_button("Lưu giao dịch", type="primary", use_container_width=True)
    if quick_save:
        if not quick_title.strip() or quick_amount <= 0:
            st.error("Nhập tên giao dịch và số tiền lớn hơn 0 trước khi lưu.")
        else:
            try:
                insert_owned("transactions", {"title": quick_title.strip(), "kind": "income" if quick_kind == "Thu nhập" else "expense", "amount": quick_amount, "category": quick_category, "transaction_date": quick_date.isoformat(), "note": quick_note})
                st.success("Đã lưu giao dịch. Các báo cáo và cảnh báo sẽ tự cập nhật.")
                st.rerun()
            except Exception as e:
                notify_error("Không lưu được giao dịch", e)
    st.caption("Lưu ý: mẫu chỉ giúp điền nhanh, không tự tạo giao dịch. FINANCELIFE chỉ ghi dữ liệu sau khi bạn nhấn Lưu giao dịch.")
    try:
        recent = db_select("transactions", order=("transaction_date", True), limit=5)
        if recent:
            st.markdown("#### 5 giao dịch gần đây")
            rdf = pd.DataFrame(recent)
            rdf["Loại"] = rdf["kind"].map({"income":"Thu nhập", "expense":"Chi tiêu"})
            st.dataframe(rdf[["transaction_date", "title", "Loại", "category", "amount"]], use_container_width=True, hide_index=True)
    except Exception as e:
        notify_error("Không tải được giao dịch gần đây", e)

# =========================================================
# FINANCIAL ALERT CENTER – actionable alerts from saved data
# =========================================================
elif page == "🔔 Financial Alert Center":
    heading("Trung tâm cảnh báo tài chính", "Một nơi tổng hợp những việc bạn nên chú ý. Cảnh báo được tạo từ dữ liệu đã lưu, không tự thay đổi giao dịch hay ngân sách.")
    today = date.today(); month_key = today.strftime("%Y-%m")
    alerts = []
    try:
        txs = db_select("transactions", limit=2000)
        budgets_now = db_select("budgets", filters=[("eq", ("budget_month", month_key))], limit=500)
        debt_rows = db_select("debt_accounts", limit=500)
        df = pd.DataFrame(txs)
        if not df.empty:
            df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0)
            df = df[df["transaction_date"].astype(str).str.startswith(month_key)]
        spent_by_cat = df[df["kind"] == "expense"].groupby("category")["amount"].sum().to_dict() if not df.empty else {}
        for bgt in budgets_now:
            cap = safe_float(bgt.get("planned_amount")); used = safe_float(spent_by_cat.get(bgt.get("category"), 0))
            ratio = used / cap if cap > 0 else 0
            if cap > 0 and ratio >= 1:
                alerts.append(("critical", "Đã vượt ngân sách", f"{bgt.get('category')}: đã chi {money(used)}, vượt hạn mức {money(cap)}."))
            elif cap > 0 and ratio >= .8:
                alerts.append(("warning", "Sắp chạm ngân sách", f"{bgt.get('category')}: đã dùng {ratio:.0%} ngân sách ({money(used)} / {money(cap)})."))
        due_soon = []
        for d in debt_rows:
            due_day = int(safe_float(d.get("due_day"), 1) or 1)
            due_day = max(1, min(due_day, 28))
            due_date = today.replace(day=due_day)
            if due_date < today:
                next_month = (today.replace(day=1) + timedelta(days=32)).replace(day=1)
                due_date = next_month.replace(day=min(due_day, 28))
            days = (due_date - today).days
            if safe_float(d.get("current_balance")) > 0 and 0 <= days <= 7:
                due_soon.append((d.get("name") or "Khoản nợ", days, safe_float(d.get("monthly_payment"))))
        for name, days, payment in due_soon:
            alerts.append(("warning", "Khoản nợ sắp đến hạn", f"{name}: còn {days} ngày; khoản trả định kỳ khai báo {money(payment)}."))
        reserve = safe_float(active_profile.get("emergency_fund"))
        essentials = safe_float(active_profile.get("fixed_expenses")) + safe_float(active_profile.get("family_support_monthly")) + safe_float(active_profile.get("monthly_debt_payment"))
        target_reserve = essentials * 3
        if essentials > 0 and reserve < target_reserve:
            alerts.append(("warning", "Quỹ dự phòng chưa đạt mốc 3 tháng", f"Hiện có {money(reserve)}; mốc tham khảo 3 tháng nghĩa vụ thiết yếu là {money(target_reserve)}."))
        if not budgets_now:
            alerts.append(("info", "Chưa có ngân sách tháng này", "Tạo ngân sách để FINANCELIFE có thể theo dõi mức sử dụng và cảnh báo sớm."))
        if not alerts:
            st.success("Chưa phát hiện cảnh báo từ dữ liệu hiện có. Hãy tiếp tục cập nhật giao dịch để kết quả sát thực tế hơn.")
        else:
            for level, title, detail in alerts:
                if level == "critical": st.error(f"**{title}** — {detail}")
                elif level == "warning": st.warning(f"**{title}** — {detail}")
                else: st.info(f"**{title}** — {detail}")
        st.markdown("#### Việc nên làm tiếp theo")
        st.write("1. Mở Ngân sách cá nhân để điều chỉnh hạn mức nếu cần.\n2. Kiểm tra khoản nợ và lịch đến hạn.\n3. Ưu tiên bổ sung quỹ dự phòng từ phần dòng tiền còn lại.")
        st.caption("Cảnh báo dựa trên dữ liệu bạn đã nhập; ngày đến hạn hoặc số dư không được khai báo sẽ không thể tạo cảnh báo chính xác.")
    except Exception as e:
        notify_error("Không tổng hợp được cảnh báo", e)

# =========================================================
# GOAL PRIORITY PLANNER – transparent and user-overridable ranking
# =========================================================
elif page == "🎯 Goal Priority Planner":
    heading("Ưu tiên mục tiêu tài chính", "FINANCELIFE gợi ý thứ tự dựa trên thời hạn, tiến độ và dòng tiền. Đây là gợi ý hỗ trợ ra quyết định, bạn có thể thay đổi thứ tự theo hoàn cảnh thực tế.")
    try:
        goals = db_select("goals", order=("due_date", False), limit=500)
        txs = db_select("transactions", limit=2000)
        txdf = pd.DataFrame(txs)
        this_month = date.today().strftime("%Y-%m")
        if not txdf.empty:
            txdf["amount"] = pd.to_numeric(txdf["amount"], errors="coerce").fillna(0)
            txdf = txdf[txdf["transaction_date"].astype(str).str.startswith(this_month)]
            inc = float(txdf.loc[txdf["kind"] == "income", "amount"].sum())
            exp = float(txdf.loc[txdf["kind"] == "expense", "amount"].sum())
            surplus = inc - exp
        else:
            surplus = profile_income - profile_fixed_expenses - profile_variable_budget - safe_float(active_profile.get("family_support_monthly")) - safe_float(active_profile.get("monthly_debt_payment"))
        if not goals:
            st.info("Bạn chưa có mục tiêu nào. Hãy tạo mục tiêu trong mục Mục tiêu tiết kiệm; trang này sẽ tự xếp hạng sau khi có dữ liệu.")
        else:
            scored=[]
            for g in goals:
                target=max(0,safe_float(g.get("target_amount"))); saved=max(0,safe_float(g.get("saved_amount")))
                progress=min(saved/target,1) if target else 0
                due=str(g.get("due_date") or "")[:10]
                days=None
                try: days=(date.fromisoformat(due)-date.today()).days if due else None
                except Exception: pass
                urgency=30 if days is not None and days <= 30 else 20 if days is not None and days <= 90 else 10 if days is not None and days <= 365 else 0
                importance=20 if any(k in str(g.get("goal_type","")).lower() for k in ["khẩn", "học", "nợ", "nhà", "sức khỏe"]) else 10
                feasibility=20 if surplus > 0 and target-saved <= surplus*12 else 5 if surplus > 0 else 0
                score=urgency+importance+feasibility+progress*20
                scored.append({"Mục tiêu":g.get("name"),"Loại":g.get("goal_type"),"Tiến độ":f"{progress:.0%}","Còn thiếu":target-saved,"Hạn hoàn thành":due or "Chưa đặt", "Điểm ưu tiên":round(score),"_id":g.get("id")})
            ranked=sorted(scored,key=lambda x:x["Điểm ưu tiên"],reverse=True)
            for i,g in enumerate(ranked,1):
                with st.container(border=True):
                    c1,c2=st.columns([4,1]); c1.markdown(f"**{i}. {g['Mục tiêu']}**")
                    c1.caption(f"{g['Loại'] or 'Mục tiêu cá nhân'} • Tiến độ {g['Tiến độ']} • Hạn: {g['Hạn hoàn thành']}")
                    c2.metric("Điểm gợi ý",g["Điểm ưu tiên"])
                    c1.write(f"Số tiền còn thiếu: {money(g['Còn thiếu'])}")
            st.caption("Điểm ưu tiên là quy tắc tham khảo (thời hạn 30%, mức độ thiết yếu 20%, khả năng dòng tiền 20%, tiến độ 20% và phần còn lại theo tính cấp thiết). Không phải đánh giá tuyệt đối; hãy ưu tiên nghĩa vụ thiết yếu và tình huống cá nhân trước.")
            st.metric("Dòng tiền tháng ước tính / đã ghi nhận", money(surplus), help="Dùng giao dịch thực tế tháng này; nếu chưa có giao dịch thì dùng mức nền hồ sơ.")
    except Exception as e:
        notify_error("Không xếp hạng được mục tiêu", e)

# =========================================================
# MONTHLY AUTO REVIEW – current month vs previous month
# =========================================================
elif page == "🗓️ Monthly Auto Review":
    heading("Đánh giá tài chính tháng", "Tự động tổng kết tháng hiện tại, so sánh với tháng trước và đưa ra gợi ý điều chỉnh. Báo cáo chỉ dựa trên giao dịch thực tế đã lưu.")
    try:
        rows=db_select("transactions",order=("transaction_date",True),limit=2000)
        df=pd.DataFrame(rows)
        current=date.today().replace(day=1)
        previous=(current-timedelta(days=1)).replace(day=1)
        def month_summary(frame, key):
            part=frame[frame["transaction_date"].astype(str).str.startswith(key)] if not frame.empty else pd.DataFrame()
            income=float(part.loc[part["kind"]=="income","amount"].sum()) if not part.empty else 0.0
            expense=float(part.loc[part["kind"]=="expense","amount"].sum()) if not part.empty else 0.0
            return income,expense,income-expense,part
        if not df.empty:
            df["amount"]=pd.to_numeric(df["amount"],errors="coerce").fillna(0)
        ci,ce,cb,cdf=month_summary(df,current.strftime("%Y-%m"))
        pi,pe,pb,pdf=month_summary(df,previous.strftime("%Y-%m"))
        metrics([("Thu tháng này",money(ci),"Giao dịch thu đã ghi nhận."),("Chi tháng này",money(ce),"Giao dịch chi đã ghi nhận."),("Dòng tiền ròng",money(cb),"Thu trừ chi thực tế."),("Tháng trước",money(pb),"Dòng tiền ròng tháng trước.")])
        if not cdf.empty:
            st.markdown("#### Cơ cấu chi tiêu tháng này")
            cat=cdf[cdf["kind"]=="expense"].groupby("category",as_index=False)["amount"].sum().sort_values("amount",ascending=False)
            if not cat.empty: st.dataframe(cat,use_container_width=True,hide_index=True)
        st.markdown("#### Nhận xét và đề xuất cho tháng tới")
        recommendations=[]
        if cb<0: recommendations.append("Dòng tiền tháng này đang âm: rà soát chi tiêu không thiết yếu và xác định khoản có thể hoãn.")
        elif ci>0 and ce/ci>=.8: recommendations.append("Tỷ lệ chi/thu từ 80% trở lên: đặt giới hạn cho 1–2 nhóm chi linh hoạt lớn nhất.")
        elif ci>0: recommendations.append("Dòng tiền đang dương: chuyển một phần thặng dư sang quỹ dự phòng hoặc mục tiêu quan trọng.")
        else: recommendations.append("Chưa có giao dịch thu thực tế trong tháng: hãy cập nhật giao dịch để báo cáo phản ánh đúng tình hình.")
        if pi>0 and ci<pi: recommendations.append("Thu nhập ghi nhận thấp hơn tháng trước: kiểm tra các nguồn thu biến động và chuẩn bị ngân sách thận trọng.")
        if pe>0 and ce>pe: recommendations.append("Chi tiêu cao hơn tháng trước: xem nhóm danh mục tăng mạnh trước khi điều chỉnh toàn bộ ngân sách.")
        for rec in recommendations: st.info(rec)
        st.caption(f"Kỳ so sánh: {current.strftime('%m/%Y')} với {previous.strftime('%m/%Y')}. Nếu tháng chưa kết thúc, số liệu tháng này là tạm thời và có thể thay đổi khi bạn thêm giao dịch.")
        if st.button("Tải báo cáo tháng dạng CSV",type="secondary"):
            export=cdf[[c for c in ["transaction_date","title","kind","category","amount","note"] if c in cdf.columns]]
            st.download_button("Tải CSV",export.to_csv(index=False).encode("utf-8-sig"),file_name=f"financelife_review_{current.strftime('%Y_%m')}.csv",mime="text/csv")
    except Exception as e:
        notify_error("Không tạo được đánh giá tháng",e)

# =========================================================
# PROFILE
# =========================================================
elif page == "⚙️ Hồ sơ & Tài khoản" or page == "👤 Hồ sơ tài chính cá nhân":
    heading("Hồ sơ tài chính cá nhân", "Khai báo thông tin nền một lần. Các công cụ như ngân sách, 50/30/20 và tính giá dịch vụ sẽ tự lấy số liệu ở đây làm mặc định.")
    st.info("Hồ sơ lưu các mức bình quân/ước tính (ví dụ thu nhập trung bình và chi phí cố định). Bạn không cần nhập lại các mức này ở từng công cụ. Riêng giao dịch thu – chi là khoản thực tế theo ngày, nên cần ghi nhận riêng để báo cáo không bị tính trùng.")
    profile_rows=db_select("profiles",filters=[("eq",("user_id",uid))],limit=1)
    profile=profile_rows[0] if profile_rows else {}
    if profile:
        metrics([
            ("Thu nhập bình quân", money(profile.get("monthly_income")), "Được dùng làm mặc định cho công cụ tính toán."),
            ("Chi phí cố định", money(profile.get("fixed_expenses")), "Dùng làm dữ liệu nền cho ngân sách."),
            ("Tiết kiệm hiện có", money(profile.get("savings_balance")), "Được dùng làm số dư ban đầu cho công cụ tiết kiệm."),
        ])
    with st.form("profile_form"):
        st.markdown("#### 1. Thông tin cơ bản")
        c1,c2=st.columns(2)
        with c1:
            display=st.text_input("Tên hiển thị",value=profile.get("display_name",""))
            age_range=st.selectbox("Nhóm tuổi",["Chưa chọn","Dưới 22","22–25","26–30","31–40","41–50","Trên 50"],index=["Chưa chọn","Dưới 22","22–25","26–30","31–40","41–50","Trên 50"].index(profile.get("age_range") or "Chưa chọn"))
            occupation=st.selectbox("Nghề nghiệp",["Chưa chọn","Sinh viên","Nhân viên văn phòng","Freelancer","Creator","Kinh doanh tự do","Chủ doanh nghiệp","Nội trợ","Khác"],index=["Chưa chọn","Sinh viên","Nhân viên văn phòng","Freelancer","Creator","Kinh doanh tự do","Chủ doanh nghiệp","Nội trợ","Khác"].index(profile.get("occupation") or "Chưa chọn"))
        with c2:
            income_source=st.selectbox("Nguồn thu nhập chính",["Chưa chọn","Lương cố định","Freelance / dự án","Kinh doanh","Hoa hồng","Nhiều nguồn thu","Chưa có thu nhập"],index=["Chưa chọn","Lương cố định","Freelance / dự án","Kinh doanh","Hoa hồng","Nhiều nguồn thu","Chưa có thu nhập"].index(profile.get("income_source") or "Chưa chọn"))
            income_stability=st.selectbox("Độ ổn định thu nhập",["Chưa chọn","Ổn định","Biến động nhẹ","Biến động mạnh","Theo mùa / dự án"],index=["Chưa chọn","Ổn định","Biến động nhẹ","Biến động mạnh","Theo mùa / dự án"].index(profile.get("income_stability") or "Chưa chọn"))
            dependents=st.number_input("Số người phụ thuộc tài chính",0,20,int(safe_float(profile.get("dependents"))))
        st.markdown("#### 2. Tình trạng gia đình")
        family_options=["Chưa lập gia đình","Đã lập gia đình","Đang sống cùng gia đình/người thân","Khác","Không muốn cung cấp"]
        current_family=profile.get("family_status") or "Chưa lập gia đình"
        if current_family not in family_options:
            current_family="Chưa lập gia đình"
        family_status=st.selectbox("Bạn đã có gia đình chưa? / Tình trạng gia đình",family_options,index=family_options.index(current_family),help="Thông tin này giúp điều chỉnh phân tích chi phí và nghĩa vụ tài chính cá nhân; không tạo tài khoản chung với người thân.")
        family_cols=st.columns(2)
        with family_cols[0]:
            children_count=st.number_input("Số con (nếu có)",0,15,int(safe_float(profile.get("children_count"))),help="Chỉ dùng làm bối cảnh phân tích, không bắt buộc.")
        with family_cols[1]:
            family_support_monthly=st.number_input("Khoản đóng góp/hỗ trợ gia đình mỗi tháng (VNĐ)",min_value=0.0,value=safe_float(profile.get("family_support_monthly")),step=250000.0,help="Nhập riêng khoản hỗ trợ gia đình; không tính trùng trong chi phí thiết yếu bên dưới.")
        st.markdown("#### 3. Thu nhập và nghĩa vụ tài chính (VNĐ)")
        c1,c2,c3=st.columns(3)
        with c1:
            monthly_income=st.number_input("Thu nhập trung bình/tháng",min_value=0.0,value=safe_float(profile.get("monthly_income")),step=500000.0)
            fixed_expenses=st.number_input("Chi phí thiết yếu cá nhân/tháng (chưa gồm hỗ trợ gia đình)",min_value=0.0,value=safe_float(profile.get("fixed_expenses")),step=250000.0)
        with c2:
            variable_budget=st.number_input("Ngân sách chi linh hoạt/tháng",min_value=0.0,value=safe_float(profile.get("variable_budget")),step=250000.0)
            monthly_debt_payment=st.number_input("Khoản trả nợ/tháng",min_value=0.0,value=safe_float(profile.get("monthly_debt_payment")),step=250000.0)
        with c3:
            debt_balance=st.number_input("Tổng dư nợ hiện tại",min_value=0.0,value=safe_float(profile.get("debt_balance")),step=1000000.0)
            savings_balance=st.number_input("Tiền tiết kiệm hiện có",min_value=0.0,value=safe_float(profile.get("savings_balance")),step=1000000.0)
        emergency_fund=st.number_input("Quỹ dự phòng riêng hiện có",min_value=0.0,value=safe_float(profile.get("emergency_fund")),step=500000.0)
        st.caption("Khoản hỗ trợ gia đình được khai báo riêng ở phần trên. Vì vậy, khi nhập chi phí thiết yếu bên dưới, không cộng lại khoản hỗ trợ gia đình để tránh tính trùng.")
        st.markdown("#### 4. Mục tiêu và khẩu vị tài chính")
        c1,c2=st.columns(2)
        with c1:
            financial_priority=st.selectbox("Mục tiêu ưu tiên",["Chưa chọn","Ổn định chi tiêu","Trả hết nợ","Tạo quỹ khẩn cấp","Mua nhà","Mua xe","Học tập / phát triển nghề nghiệp","Mục tiêu cá nhân khác","Đầu tư dài hạn","Nghỉ hưu sớm"],index=["Chưa chọn","Ổn định chi tiêu","Trả hết nợ","Tạo quỹ khẩn cấp","Mua nhà","Mua xe","Học tập / phát triển nghề nghiệp","Mục tiêu cá nhân khác","Đầu tư dài hạn","Nghỉ hưu sớm"].index(profile.get("financial_priority") or "Chưa chọn"))
            goal_horizon=st.selectbox("Thời hạn mục tiêu",["Chưa chọn","Dưới 1 năm","1–3 năm","3–5 năm","Trên 5 năm"],index=["Chưa chọn","Dưới 1 năm","1–3 năm","3–5 năm","Trên 5 năm"].index(profile.get("goal_horizon") or "Chưa chọn"))
        with c2:
            risk_profile=st.selectbox("Khẩu vị rủi ro",["Chưa chọn","Thận trọng","Cân bằng","Tăng trưởng"],index=["Chưa chọn","Thận trọng","Cân bằng","Tăng trưởng"].index(profile.get("risk_profile") or "Chưa chọn"))
        st.markdown("#### 5. Ảnh cá nhân và ghi chú (không bắt buộc)")
        st.caption("Bạn có thể bỏ qua toàn bộ mục này và vẫn lưu hồ sơ bình thường. Ảnh đại diện và ghi chú đều không bắt buộc.")
        avatar=st.file_uploader("Ảnh đại diện (không bắt buộc · PNG/JPG/WEBP)",type=["png","jpg","jpeg","webp"],accept_multiple_files=False)
        profile_note=st.text_area("Thông tin bổ sung (không bắt buộc)",value=profile.get("profile_note",""),placeholder="Bạn có thể để trống mục này...")
        save=st.form_submit_button("Lưu hồ sơ tài chính",type="primary",use_container_width=True)
    if save:
        try:
            display = " ".join(str(display or "").split())
            if len(display) < 2:
                raise ValueError("Tên hồ sơ phải có ít nhất 2 ký tự.")
            if profile_display_name_exists(display, exclude_user_id=uid):
                raise ValueError("Tên hồ sơ này đã được tài khoản khác sử dụng. Vui lòng chọn tên khác.")
            avatar_path=upload_private_image(avatar,"avatars") if avatar else profile.get("avatar_path")
            payload={
                "user_id":uid,"display_name":display,"avatar_path":avatar_path,
                "age_range":None if age_range=="Chưa chọn" else age_range,
                "occupation":None if occupation=="Chưa chọn" else occupation,
                "income_source":None if income_source=="Chưa chọn" else income_source,
                "income_stability":None if income_stability=="Chưa chọn" else income_stability,
                "dependents":dependents,"family_status":family_status,
                "children_count":children_count,"family_support_monthly":family_support_monthly,
                "monthly_income":monthly_income,
                "fixed_expenses":fixed_expenses,"variable_budget":variable_budget,
                "monthly_debt_payment":monthly_debt_payment,"debt_balance":debt_balance,
                "savings_balance":savings_balance,"emergency_fund":emergency_fund,
                "financial_priority":None if financial_priority=="Chưa chọn" else financial_priority,
                "goal_horizon":None if goal_horizon=="Chưa chọn" else goal_horizon,
                "risk_profile":None if risk_profile=="Chưa chọn" else risk_profile,
                "profile_note":profile_note
            }
            if profile:
                db_execute("""UPDATE profiles SET display_name=%s, avatar_path=%s, age_range=%s,
                    occupation=%s,income_source=%s,income_stability=%s,dependents=%s,
                    family_status=%s,children_count=%s,family_support_monthly=%s,
                    monthly_income=%s,fixed_expenses=%s,variable_budget=%s,
                    monthly_debt_payment=%s,debt_balance=%s,savings_balance=%s,
                    emergency_fund=%s,financial_priority=%s,goal_horizon=%s,
                    risk_profile=%s,profile_note=%s,updated_at=NOW()
                    WHERE user_id=%s""",
                    [display,avatar_path,payload["age_range"],payload["occupation"],payload["income_source"],
                     payload["income_stability"],dependents,family_status,children_count,family_support_monthly,
                     monthly_income,fixed_expenses,variable_budget,monthly_debt_payment,debt_balance,savings_balance,
                     emergency_fund,payload["financial_priority"],payload["goal_horizon"],payload["risk_profile"],profile_note,uid])
            else:
                db_insert("profiles",payload)
            db_execute("UPDATE users SET display_name=%s WHERE id=%s", [display, uid])
            st.session_state.display_name = display or st.session_state.get("display_name", "")
            st.success("Đã lưu hồ sơ tài chính riêng cho bạn.")
            st.rerun()
        except Exception as e:
            notify_error("Không lưu được hồ sơ",e)
    if profile.get("avatar_path"):
        image_preview(profile["avatar_path"],150)
    st.caption("Bạn đang chỉnh sửa hồ sơ cá nhân hiện tại. Dùng nút ‘Đổi hồ sơ’ ở thanh bên để mở hồ sơ khác.")
    st.caption("Thông tin hồ sơ chỉ phục vụ phân tích cho hồ sơ cá nhân hiện tại.")

st.divider()
st.caption("FINLIFE • Quản lý tài chính cá nhân • Streamlit + Turso Cloud (khi đã cấu hình Secrets)")

st.markdown("""
<style>
/* V10 — coherent dark budget cards and native inputs. */
html body .stApp .fl-budget-category {
  color:#F3F8FF !important; font-size:.96rem !important; font-weight:700 !important;
  letter-spacing:.01em !important; margin:0 0 .55rem 0 !important;
}
html body .stApp [data-testid="stVerticalBlockBorderWrapper"]:has(.fl-budget-category) {
  background:linear-gradient(145deg,rgba(20,39,70,.94),rgba(12,27,51,.96)) !important;
  border:1px solid rgba(92,139,197,.55) !important; border-radius:14px !important;
}
html body .stApp [data-testid="stNumberInput"] input {
  background:#0D1B34 !important; color:#F4F8FF !important;
  -webkit-text-fill-color:#F4F8FF !important; border:1px solid #49658F !important;
}
html body .stApp [data-testid="stNumberInput"] button {
  background:#1B345B !important; color:#EAF4FF !important; border-color:#49658F !important;
}
@media (max-width:700px) { html body .stApp .fl-budget-category {font-size:.9rem !important;} }

</style>
""", unsafe_allow_html=True)





st.markdown("""
<style>
/* V13 BACKDROP: fixed decorative canvas sits behind every app element */
html, body, #root {
  min-height:100% !important;
  background:#081326 !important;
}
html body {
  position:relative !important;
  isolation:isolate !important;
}
html body .stApp {
  min-height:100vh !important;
  position:relative !important;
  z-index:2 !important;
  overflow-x:clip !important;
  background:transparent !important;
}
html body [data-testid="stAppViewContainer"],
html body [data-testid="stMain"],
html body [data-testid="stMain"] > div {
  background:transparent !important;
}
/* Motion is a fixed BODY-level canvas: visible, stationary, and behind app content. */
html body::before {
  content:"" !important;
  position:fixed !important;
  inset:0 !important;
  z-index:0 !important;
  pointer-events:none !important;
  opacity:.72 !important;
  background:
    radial-gradient(circle at 8% 18%,rgba(98,220,255,.95) 0 1.8px,transparent 3.8px),
    radial-gradient(circle at 24% 72%,rgba(111,156,255,.85) 0 1.5px,transparent 3.6px),
    radial-gradient(circle at 48% 32%,rgba(0,224,211,.78) 0 1.8px,transparent 3.8px),
    radial-gradient(circle at 72% 78%,rgba(184,139,255,.8) 0 1.7px,transparent 3.6px),
    radial-gradient(circle at 91% 24%,rgba(245,199,111,.72) 0 1.5px,transparent 3.5px),
    repeating-linear-gradient(118deg,transparent 0 118px,rgba(112,181,255,.055) 119px 120px),
    linear-gradient(115deg,transparent 0 42%,rgba(0,205,221,.055) 50%,transparent 58%);
  background-size:460px 420px,560px 520px,520px 460px,620px 540px,680px 500px,auto,220% 100%;
  animation:flV13Particles 24s linear infinite,flV13Aurora 28s ease-in-out infinite alternate !important;
}
/* Slow glowing financial-network lines and soft light orbs. */
html body::after {
  content:"" !important;
  position:fixed !important;
  inset:-12% !important;
  z-index:0 !important;
  pointer-events:none !important;
  opacity:.42 !important;
  background:
    radial-gradient(ellipse at 15% 30%,rgba(44,120,255,.24),transparent 34%),
    radial-gradient(ellipse at 82% 24%,rgba(0,220,205,.20),transparent 32%),
    radial-gradient(ellipse at 64% 82%,rgba(142,91,255,.20),transparent 38%),
    linear-gradient(145deg,transparent 46%,rgba(80,190,255,.10) 49.8%,rgba(80,190,255,.02) 50.2%,transparent 54%),
    linear-gradient(35deg,transparent 40%,rgba(0,210,220,.08) 49.8%,rgba(0,210,220,.015) 50.2%,transparent 60%);
  background-size:130% 130%,120% 120%,145% 145%,180% 180%,190% 190%;
  animation:flV13Network 22s ease-in-out infinite alternate !important;
}
@keyframes flV13Particles {
  0% { background-position:0 0,0 0,0 0,0 0,0 0,0 0,0% 50%; }
  50% { background-position:90px -70px,-80px 100px,70px 90px,110px -80px,-60px 70px,0 0,55% 50%; }
  100% { background-position:180px -140px,-160px 200px,140px 180px,220px -160px,-120px 140px,0 0,100% 50%; }
}
@keyframes flV13Aurora {
  0% { filter:hue-rotate(0deg); }
  100% { filter:hue-rotate(15deg); }
}
@keyframes flV13Network {
  0% { transform:translate3d(-1%,0,0) scale(1); }
  50% { transform:translate3d(1%,-.7%,0) scale(1.025); }
  100% { transform:translate3d(-.5%,1%,0) scale(1.015); }
}
/* Explicitly keep Streamlit chrome, content, sidebar and widgets above the canvas. */
html body [data-testid="stHeader"],
html body [data-testid="stMain"],
html body [data-testid="stSidebar"],
html body [data-testid="stBottom"],
html body [data-testid="stStatusWidget"],
html body [data-testid="stToolbar"] {
  position:relative !important;
  z-index:2 !important;
}
html body [data-testid="stMain"],
html body [data-testid="stMain"] > div,
html body [data-testid="stSidebar"],
html body [data-testid="stSidebar"] > div,
html body [data-testid="stVerticalBlock"],
html body [data-testid="stHorizontalBlock"] {
  background-color:transparent !important;
}
/* Give text-bearing panels a stable opaque glass surface, so backdrop never washes text out. */
html body .stApp [data-testid="stVerticalBlockBorderWrapper"] {
  background:rgba(15,30,55,.94) !important;
  border-color:rgba(91,132,190,.62) !important;
}
@media (max-width:768px) {
  html body::before {opacity:.48 !important;animation-duration:38s,40s !important;}
  html body::after {opacity:.25 !important;animation-duration:32s !important;}
}
@media (prefers-reduced-motion:reduce) {
  html body::before,html body::after {animation:none !important;}
}
</style>
""", unsafe_allow_html=True)

st.markdown("""

<style>
/* V12 — unified editable tables: keep editability, remove white default grid */
html body .stApp [data-testid="stDataEditor"] {
  border:1px solid #3A5685 !important;
  border-radius:13px !important;
  overflow:hidden !important;
  background:#101D36 !important;
  box-shadow:0 8px 24px rgba(0,0,0,.16) !important;
}
html body .stApp [data-testid="stDataEditor"] > div,
html body .stApp [data-testid="stDataEditor"] [role="grid"],
html body .stApp [data-testid="stDataEditor"] [role="rowgroup"] {
  background:#101D36 !important;
  color:#EAF2FF !important;
}
html body .stApp [data-testid="stDataEditor"] [role="columnheader"] {
  background:#1C3154 !important;
  color:#F4F8FF !important;
  font-weight:700 !important;
  border-color:#3A5685 !important;
}
html body .stApp [data-testid="stDataEditor"] [role="gridcell"] {
  background:#101D36 !important;
  color:#EAF2FF !important;
  border-color:rgba(91,119,163,.30) !important;
}
html body .stApp [data-testid="stDataEditor"] [role="row"]:nth-child(even) [role="gridcell"] {
  background:#172A49 !important;
}
html body .stApp [data-testid="stDataEditor"] [role="gridcell"]:focus,
html body .stApp [data-testid="stDataEditor"] [role="gridcell"]:focus-within {
  outline:2px solid #65BFFF !important;
  outline-offset:-2px !important;
}
html body .stApp [data-testid="stDataEditor"] input,
html body .stApp [data-testid="stDataEditor"] textarea,
html body .stApp [data-testid="stDataEditor"] [contenteditable="true"] {
  color:#F4F8FF !important;
  caret-color:#65DFFF !important;
  background:#142442 !important;
}
html body .stApp [data-testid="stDataEditor"] svg {
  color:#BFD5F4 !important;
  fill:currentColor !important;
}
html body .stApp .fl-table-scroll {
  width:100% !important;
  overflow-x:auto !important;
  border:1px solid #3A5685 !important;
  border-radius:13px !important;
  background:#101D36 !important;
  box-shadow:0 8px 24px rgba(0,0,0,.14) !important;
}
html body .stApp table.fl-data-table,
html body .stApp .fl-table-scroll table {
  width:100% !important;
  min-width:520px !important;
  border-collapse:separate !important;
  border-spacing:0 !important;
  background:#101D36 !important;
  color:#EAF2FF !important;
}
html body .stApp .fl-table-scroll thead th {
  background:#1C3154 !important;
  color:#F4F8FF !important;
  border-bottom:1px solid #3A5685 !important;
  padding:12px 14px !important;
  font-weight:700 !important;
}
html body .stApp .fl-table-scroll tbody td,
html body .stApp .fl-table-scroll tbody th {
  background:#101D36 !important;
  color:#EAF2FF !important;
  border-bottom:1px solid rgba(91,119,163,.30) !important;
  padding:11px 14px !important;
}
html body .stApp .fl-table-scroll tbody tr:nth-child(even) td,
html body .stApp .fl-table-scroll tbody tr:nth-child(even) th {
  background:#172A49 !important;
}
html body .stApp .fl-table-scroll tbody tr:hover td,
html body .stApp .fl-table-scroll tbody tr:hover th {
  background:#24436E !important;
  color:#FFFFFF !important;
}

/* UI/UX Phase 2 — dashboard polish; presentation-only, no data or workflow changes. */
.dashboard-hero {
  border-radius:22px !important;
  padding:clamp(20px,3vw,32px) !important;
  background:
    radial-gradient(circle at 88% 18%,rgba(54,205,235,.20),transparent 28%),
    radial-gradient(circle at 12% 100%,rgba(126,95,235,.16),transparent 34%),
    linear-gradient(135deg,rgba(25,48,91,.98),rgba(9,25,51,.98)) !important;
  border:1px solid rgba(116,177,235,.48) !important;
  box-shadow:0 18px 42px rgba(0,0,0,.24),inset 0 1px rgba(255,255,255,.07) !important;
}
.dashboard-step-card {
  min-height:160px !important;
  height:auto !important;
  display:flex;
  flex-direction:column;
  justify-content:flex-start;
  border-radius:17px !important;
  background:linear-gradient(150deg,rgba(24,48,91,.96),rgba(11,26,53,.98)) !important;
  border:1px solid rgba(105,151,213,.38) !important;
  box-shadow:0 10px 24px rgba(0,0,0,.17) !important;
}
.dashboard-step-card + div [data-testid="stButton"] > button {
  width:100%;
  min-height:42px;
  border-radius:12px !important;
  font-weight:750 !important;
}
.stApp [data-testid="stMetric"] {
  min-width:0;
  padding:14px 16px !important;
  border-radius:17px !important;
  background:linear-gradient(145deg,rgba(27,48,87,.97),rgba(12,27,53,.98)) !important;
  border:1px solid rgba(103,151,215,.42) !important;
  box-shadow:0 9px 24px rgba(0,0,0,.17),inset 0 1px rgba(255,255,255,.035) !important;
}
.stApp [data-testid="stMetricLabel"] {
  font-size:.82rem !important;
  line-height:1.45 !important;
  color:#b9cde8 !important;
}
.stApp [data-testid="stMetricValue"] {
  font-size:clamp(1.15rem,2vw,1.65rem) !important;
  line-height:1.25 !important;
  overflow-wrap:anywhere !important;
}
.stApp [data-testid="stMetricDelta"] {
  font-size:.76rem !important;
}
.stApp [data-testid="stMain"] h3,
.stApp [data-testid="stMain"] h4 {
  letter-spacing:-.015em;
}
.stApp [data-testid="stMain"] hr {
  border-color:rgba(119,161,216,.25) !important;
  margin:1.4rem 0 !important;
}
@media (max-width:900px) {
  .dashboard-hero {padding:20px !important;}
  .dashboard-hero .neon-value {font-size:clamp(24px,5vw,34px) !important;}
  .dashboard-step-card {min-height:unset !important;}
  .stApp [data-testid="stMetric"] {padding:12px !important;}
}
@media (max-width:600px) {
  .dashboard-hero {border-radius:16px !important;}
  .dashboard-hero > div {gap:10px !important;}
  .dashboard-hero > div > div:last-child {font-size:42px !important;}
  .stApp [data-testid="stMetricLabel"] {font-size:.74rem !important;}
  .stApp [data-testid="stMetricValue"] {font-size:1.05rem !important;}
}

</style>

""", unsafe_allow_html=True)


st.markdown("""
<style>
/* Visual stability fix: keep financial content readable during reruns and chart rendering. */
html body .stApp,
html body .stApp [data-testid="stAppViewContainer"],
html body .stApp [data-testid="stMain"],
html body .stApp [data-testid="stMainBlockContainer"],
html body .stApp [data-testid="stVerticalBlock"],
html body .stApp [data-testid="stHorizontalBlock"],
html body .stApp [data-testid="stMetric"],
html body .stApp [data-testid="stPlotlyChart"],
html body .stApp [data-testid="stDataFrame"],
html body .stApp [data-testid="stDataEditor"] {
  filter:none !important;
}
html body .stApp [data-testid="stMain"],
html body .stApp [data-testid="stMain"] > div,
html body .stApp [data-testid="stMainBlockContainer"],
html body .stApp [data-testid="stPlotlyChart"],
html body .stApp [data-testid="stMetric"] {
  opacity:1 !important;
}
/* Streamlit can mark the app busy during widget reruns; do not fade the page. */
html body .stApp[aria-busy="true"],
html body .stApp[aria-busy="true"] [data-testid="stMain"],
html body .stApp[aria-busy="true"] [data-testid="stMainBlockContainer"],
html body .stApp [data-testid="stAppViewContainer"][aria-busy="true"],
html body .stApp [data-testid="stAppViewContainer"][aria-busy="true"] [data-testid="stMain"] {
  opacity:1 !important;
  filter:none !important;
}
/* Keep the summary metrics and Plotly chart readable together. */
html body .stApp [data-testid="stMetric"] *,
html body .stApp [data-testid="stPlotlyChart"] *,
html body .stApp [data-testid="stAlert"] * {
  opacity:1 !important;
}
/* Remove entrance fades from content cards; ambient Neo Future background remains. */
html body .stApp .neon-card,
html body .stApp .dashboard-step-card,
html body .stApp .dashboard-hero {
  animation:none !important;
  opacity:1 !important;
  filter:none !important;
}
</style>
""", unsafe_allow_html=True)


# =========================================================
# FINLIFE 2.3 — COMPACT, LIVELY ACCESS SCREEN
# Presentation-only CSS: keeps existing profile/Admin logic intact.
# =========================================================
st.markdown("""
<style>
/* Cleaner page rhythm */
.stApp [data-testid="stMainBlockContainer"] {padding-top:1.25rem !important; padding-bottom:2.2rem !important; max-width:1440px !important;}
.st-key-profile_access_layout {animation: flPageIn .65s cubic-bezier(.2,.75,.25,1) both;}
.st-key-profile_access_layout [data-testid="stHorizontalBlock"] {gap:clamp(16px,2.4vw,30px) !important; align-items:stretch !important;}

/* Compact animated hero */
.profile-access-hero {min-height:190px !important; padding:25px 30px !important; margin:4px 0 20px !important; border-radius:22px !important;}
.profile-access-hero h1 {font-size:clamp(30px,3vw,39px) !important; margin-bottom:6px !important;}
.profile-access-hero .lead {max-width:650px !important; font-size:14px !important; line-height:1.6 !important;}
.profile-access-hero .hero-bottom {margin-top:15px !important;}
.profile-access-hero .hero-pill {transition:transform .25s ease, background .25s ease, border-color .25s ease;}
.profile-access-hero .hero-pill:hover {transform:translateY(-3px);background:rgba(65,190,230,.18);border-color:rgba(125,235,255,.7);}

/* Left feature panel */
.profile-intro-card {height:calc(100% - 2px); min-height:280px; padding:20px 22px !important; border-radius:18px !important; background:linear-gradient(145deg,rgba(25,46,86,.94),rgba(11,25,51,.96)) !important; box-shadow:0 14px 34px rgba(0,0,0,.18),inset 0 1px rgba(255,255,255,.055) !important; transition:transform .28s ease,border-color .28s ease,box-shadow .28s ease;}
.profile-intro-card:hover {transform:translateY(-3px);border-color:#54d9ff;box-shadow:0 18px 38px rgba(0,0,0,.24),0 0 22px rgba(65,200,255,.09) !important;}
.profile-intro-card h3 {font-size:19px !important; margin-bottom:14px !important;}
.profile-intro-card .intro-item {font-size:13px !important; line-height:1.48 !important; margin:11px 0 !important;}
.profile-intro-card .intro-icon {transition:transform .3s ease,box-shadow .3s ease;}
.profile-intro-card .intro-item:hover .intro-icon {transform:rotate(-7deg) scale(1.1);box-shadow:0 0 16px rgba(76,190,255,.2);}
.profile-info-note {padding:11px 14px !important; font-size:12px !important; margin:11px 0 !important;}
.profile-small-note {font-size:11px !important; line-height:1.55 !important;}

/* Right access panel */
.st-key-profile_access_layout [data-testid="stRadio"] {margin:4px 0 12px !important;}
.st-key-profile_access_layout [data-testid="stRadio"] > div {gap:10px 16px !important; flex-wrap:wrap !important;}
.st-key-profile_access_layout [data-testid="stRadio"] label {font-size:12px !important; font-weight:650 !important;}
.st-key-profile_access_layout [data-testid="stForm"] {padding:17px 18px !important; border-radius:17px !important; background:linear-gradient(145deg,rgba(22,41,76,.96),rgba(12,25,50,.98)) !important; border:1px solid rgba(103,151,213,.55) !important; box-shadow:0 12px 30px rgba(0,0,0,.18) !important; transition:border-color .25s ease,box-shadow .25s ease;}
.st-key-profile_access_layout [data-testid="stForm"]:hover {border-color:rgba(89,211,255,.72) !important;box-shadow:0 14px 34px rgba(0,0,0,.23),0 0 20px rgba(61,185,255,.08) !important;}
.st-key-profile_access_layout [data-testid="stForm"] label {font-size:12px !important;font-weight:700 !important;}
.st-key-profile_access_layout [data-testid="stTextInput"] input {min-height:43px !important;border-radius:10px !important;}
.st-key-profile_access_layout [data-testid="stFormSubmitButton"] button {min-height:43px !important;border-radius:11px !important;font-size:13px !important;letter-spacing:.01em;transition:transform .2s ease,box-shadow .2s ease !important;}
.st-key-profile_access_layout [data-testid="stFormSubmitButton"] button:hover {transform:translateY(-2px);box-shadow:0 8px 22px rgba(53,151,255,.22) !important;}
.st-key-profile_access_layout [data-testid="stExpander"] {margin-top:12px !important;}

/* Soft motion, never interfere with form interaction */
@keyframes flPageIn {from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:translateY(0)}}
@keyframes flCardIn {from{opacity:0;transform:translateY(9px)}to{opacity:1;transform:translateY(0)}}
.st-key-profile_access_layout .profile-intro-card {animation:flCardIn .65s .08s both;}
.st-key-profile_access_layout .profile-info-note {animation:flCardIn .65s .18s both;}
.st-key-profile_access_layout [data-testid="stForm"] {animation:flCardIn .65s .14s both;}

/* Responsive layout: stack columns and hide decorative sparkline on narrow screens */
@media (max-width:900px) {
  .profile-access-hero {min-height:175px !important;padding:22px 23px !important;}
  .profile-access-hero .sparkline {width:145px !important;opacity:.42 !important;right:18px !important;}
  .profile-intro-card {min-height:unset !important;}
}
@media (max-width:640px) {
  .stApp [data-testid="stMainBlockContainer"] {padding-left:1rem !important;padding-right:1rem !important;}
  .profile-access-hero {min-height:unset !important;padding:21px 19px !important;border-radius:17px !important;}
  .profile-access-hero .eyebrow {font-size:9px !important;letter-spacing:1.3px !important;}
  .profile-access-hero h1 {font-size:30px !important;}
  .profile-access-hero .lead {font-size:13px !important;max-width:100% !important;}
  .profile-access-hero .sparkline {display:none !important;}
  .profile-access-hero .coin.one {right:10px !important;top:14px !important;opacity:.55;}
  .profile-access-hero .coin.two,.profile-access-hero .coin.three {display:none !important;}
  .profile-intro-card {padding:17px !important;}
  .st-key-profile_access_layout [data-testid="stRadio"] > div {gap:8px 12px !important;}
}
@media (prefers-reduced-motion:reduce) {
  .st-key-profile_access_layout *, .profile-access-hero:before,.profile-access-hero:after {animation:none !important;transition:none !important;scroll-behavior:auto !important;}
}
</style>
""", unsafe_allow_html=True)


# =========================================================
# FINLIFE 2.6.1 — VISIBLE AURORA BACKDROP HOTFIX
# Stronger page-level layers: visible behind transparent Streamlit content.
# =========================================================
st.markdown("""
<style>
html, body, #root { background:#071326 !important; }
html body .stApp,
html body [data-testid="stAppViewContainer"],
html body [data-testid="stMain"],
html body [data-testid="stMainBlockContainer"] {
  background:transparent !important;
}
/* Put two fixed visual layers on BODY itself so Streamlit container stacking
   cannot bury the aurora behind its own background. */
html body::before {
  content:"" !important;
  position:fixed !important;
  inset:-18% !important;
  z-index:0 !important;
  pointer-events:none !important;
  opacity:.92 !important;
  background:
    radial-gradient(ellipse 48% 38% at 12% 22%, rgba(0,145,255,.34) 0%, rgba(0,145,255,.13) 44%, transparent 76%),
    radial-gradient(ellipse 42% 34% at 82% 18%, rgba(0,225,210,.29) 0%, rgba(0,190,210,.10) 48%, transparent 78%),
    radial-gradient(ellipse 48% 38% at 72% 82%, rgba(130,85,255,.27) 0%, rgba(95,75,220,.09) 48%, transparent 78%),
    radial-gradient(ellipse 38% 32% at 18% 86%, rgba(0,205,190,.22) 0%, transparent 76%),
    linear-gradient(125deg,#071326 0%,#0a1b35 48%,#07172d 100%) !important;
  background-size:150% 150%,155% 155%,160% 160%,150% 150%,100% 100% !important;
  background-position:0% 20%,100% 0%,70% 100%,0% 80%,center !important;
  filter:saturate(1.28) !important;
  animation:finlife261Aurora 18s ease-in-out infinite alternate !important;
  will-change:background-position,filter,transform;
}
html body::after {
  content:"" !important;
  position:fixed !important;
  inset:0 !important;
  z-index:0 !important;
  pointer-events:none !important;
  opacity:.58 !important;
  background-image:
    radial-gradient(circle,rgba(127,235,255,.95) 0 1.5px,transparent 3px),
    radial-gradient(circle,rgba(255,218,145,.82) 0 1.4px,transparent 3px),
    radial-gradient(circle,rgba(179,153,255,.88) 0 1.5px,transparent 3px),
    repeating-linear-gradient(125deg,transparent 0 105px,rgba(111,190,255,.075) 106px 107px),
    linear-gradient(112deg,transparent 0 43%,rgba(78,220,255,.12) 49%,rgba(160,120,255,.10) 52%,transparent 61%);
  background-size:240px 240px,320px 320px,410px 410px,auto,220% 100% !important;
  background-position:20px 30px,110px 70px,40px 160px,center,-120% 50% !important;
  animation:finlife261Particles 30s linear infinite,finlife261Sweep 17s ease-in-out infinite !important;
  will-change:background-position,opacity;
}
/* Ensure the app content and all controls remain above the decorative layers. */
html body .stApp {position:relative !important;z-index:1 !important;isolation:isolate !important;}
html body [data-testid="stHeader"],
html body [data-testid="stMain"],
html body [data-testid="stSidebar"],
html body [data-testid="stBottom"],
html body [data-testid="stStatusWidget"],
html body [data-testid="stToolbar"] {position:relative !important;z-index:2 !important;}
@keyframes finlife261Aurora {
  0% {background-position:0% 18%,100% 0%,72% 100%,0% 80%,center;filter:saturate(1.18) hue-rotate(0deg);transform:translate3d(-1%,0,0) scale(1)}
  50% {background-position:24% 40%,72% 24%,48% 70%,28% 48%,center;filter:saturate(1.42) hue-rotate(9deg);transform:translate3d(1%,-.6%,0) scale(1.025)}
  100% {background-position:42% 4%,48% 42%,20% 38%,60% 18%,center;filter:saturate(1.3) hue-rotate(-7deg);transform:translate3d(-.5%,.7%,0) scale(1.015)}
}
@keyframes finlife261Particles {
  0% {background-position:20px 30px,110px 70px,40px 160px,center,-120% 50%}
  100% {background-position:190px -150px,-100px 250px,220px -130px,center,120% 50%}
}
@keyframes finlife261Sweep {
  0%,18% {opacity:.34}
  50% {opacity:.66}
  82%,100% {opacity:.40}
}
@media(max-width:760px) {
  html body::before {opacity:.70 !important;animation-duration:28s !important;}
  html body::after {opacity:.34 !important;animation-duration:42s,22s !important;background-size:280px 280px,360px 360px,440px 440px,auto,220% 100% !important;}
}
@media(prefers-reduced-motion:reduce) {
  html body::before,html body::after {animation:none !important;}
}

/* =========================================================
   FINLIFE 2.7 — VISIBLE AURORA LAYERS (STACKING FIX)
   The previous layers used z-index:-1 inside an opaque Streamlit
   container, so they were painted behind the container background.
   These layers are now attached to .stApp at z-index:0, while the
   actual Streamlit content is explicitly lifted above them.
   ========================================================= */
html, body, [data-testid="stAppViewContainer"] {
  background: transparent !important;
}
html body .stApp {
  position: relative !important;
  isolation: isolate !important;
  min-height: 100vh !important;
  overflow-x: hidden !important;
  background:
    radial-gradient(ellipse at 10% 12%, rgba(26,112,225,.30), transparent 38%),
    radial-gradient(ellipse at 88% 20%, rgba(0,190,190,.22), transparent 36%),
    radial-gradient(ellipse at 62% 92%, rgba(116,72,220,.20), transparent 42%),
    linear-gradient(135deg,#071326 0%,#0b1b36 48%,#07182a 100%) !important;
}
/* Aurora ribbons: visibly moving broad light fields */
html body .stApp::before {
  content: "" !important;
  position: fixed !important;
  inset: -24% !important;
  z-index: 0 !important;
  display: block !important;
  pointer-events: none !important;
  opacity: .88 !important;
  background:
    radial-gradient(ellipse 42% 25% at 14% 32%, rgba(22,151,255,.34), transparent 72%),
    radial-gradient(ellipse 38% 30% at 78% 24%, rgba(0,224,211,.30), transparent 72%),
    radial-gradient(ellipse 40% 27% at 60% 78%, rgba(135,85,255,.27), transparent 74%),
    radial-gradient(ellipse 30% 24% at 28% 86%, rgba(0,190,180,.20), transparent 72%),
    linear-gradient(115deg, transparent 28%, rgba(61,177,255,.075) 43%, rgba(124,104,255,.09) 51%, transparent 68%);
  background-size: 145% 145%, 155% 155%, 150% 150%, 160% 160%, 220% 220%;
  filter: blur(16px) saturate(1.35);
  transform: translate3d(0,0,0);
  animation: fl27Aurora 18s ease-in-out infinite alternate !important;
  will-change: transform, background-position, filter;
}
/* Particle field, moving grid, and diagonal light beam */
html body .stApp::after {
  content: "" !important;
  position: fixed !important;
  inset: 0 !important;
  z-index: 0 !important;
  display: block !important;
  pointer-events: none !important;
  opacity: .62 !important;
  background-image:
    radial-gradient(circle, rgba(125,231,255,.95) 0 1.5px, transparent 2.8px),
    radial-gradient(circle, rgba(255,218,145,.86) 0 1.2px, transparent 2.7px),
    radial-gradient(circle, rgba(178,151,255,.88) 0 1.5px, transparent 3px),
    repeating-linear-gradient(118deg, transparent 0 86px, rgba(133,190,255,.055) 87px 88px),
    linear-gradient(112deg, transparent 0%, transparent 38%, rgba(93,219,255,.12) 48%, rgba(151,116,255,.10) 52%, transparent 63%, transparent 100%);
  background-size: 250px 230px, 330px 300px, 430px 390px, auto, 240% 100%;
  background-position: 0 0, 100px 80px, 220px 130px, center, -130% 0;
  animation: fl27Particles 32s linear infinite, fl27Beam 13s ease-in-out infinite !important;
  will-change: background-position, opacity;
}
@keyframes fl27Aurora {
  0% { transform: translate3d(-2.5%,1%,0) scale(1); background-position: 0% 20%,100% 0%,45% 100%,0% 70%,0% 0%; filter:blur(16px) hue-rotate(0deg) saturate(1.25); }
  50% { transform: translate3d(2%, -1.5%,0) scale(1.06); background-position: 28% 48%,72% 32%,75% 58%,30% 35%,55% 0%; filter:blur(20px) hue-rotate(15deg) saturate(1.55); }
  100% { transform: translate3d(-1%,2%,0) scale(1.035); background-position: 60% 5%,45% 65%,20% 35%,75% 20%,100% 0%; filter:blur(17px) hue-rotate(-12deg) saturate(1.38); }
}
@keyframes fl27Particles {
  from { background-position: 0 0,100px 80px,220px 130px,center,-130% 0; }
  to { background-position: 190px -150px,-120px 210px,310px -180px,center,130% 0; }
}
@keyframes fl27Beam {
  0%,18% { opacity:.34; }
  55% { opacity:.68; }
  100% { opacity:.42; }
}
/* Keep every real control and page section above the animated layers. */
html body .stApp > header,
html body .stApp [data-testid="stAppViewContainer"],
html body .stApp [data-testid="stAppViewContainer"] > .main,
html body .stApp [data-testid="stMain"],
html body .stApp [data-testid="stSidebar"],
html body .stApp [data-testid="stHeader"],
html body .stApp [data-testid="stToolbar"] {
  position: relative !important;
  z-index: 1 !important;
}
html body .stApp [data-testid="stAppViewContainer"] {
  background: transparent !important;
}
/* Keep the login panels legible while allowing ambient light around them. */
html body .stApp .profile-intro-card,
html body .stApp .profile-info-note,
html body .stApp [data-testid="stForm"],
html body .stApp .neon-card {
  backdrop-filter: blur(5px);
}
@media (max-width: 760px) {
  html body .stApp::before { opacity: .66 !important; filter: blur(18px) saturate(1.25); animation-duration: 26s !important; }
  html body .stApp::after { opacity: .36 !important; animation-duration: 48s,18s !important; }
}
@media (prefers-reduced-motion: reduce) {
  html body .stApp::before, html body .stApp::after { animation: none !important; }
}

</style>
""", unsafe_allow_html=True)


# =========================================================
# FINLIFE 2.9 — HIGH-VISIBILITY AURORA MOTION OVERRIDE
# Stronger animated color ribbons and moving light particles.
# =========================================================
st.markdown("""
<style>
html body .stApp {
  background:
    radial-gradient(ellipse at 8% 8%, rgba(20,92,190,.34), transparent 42%),
    radial-gradient(ellipse at 92% 16%, rgba(0,157,166,.28), transparent 38%),
    radial-gradient(ellipse at 55% 100%, rgba(104,54,190,.24), transparent 44%),
    linear-gradient(130deg,#061126 0%,#0a1933 48%,#071d2b 100%) !important;
}
html body .stApp::before {
  content:"" !important;
  position:fixed !important;
  inset:-32% -24% !important;
  z-index:0 !important;
  display:block !important;
  pointer-events:none !important;
  opacity:1 !important;
  mix-blend-mode:screen !important;
  background:
    radial-gradient(ellipse 48% 30% at 14% 28%, rgba(0,145,255,.48) 0%, rgba(0,145,255,.20) 42%, transparent 76%),
    radial-gradient(ellipse 44% 34% at 82% 22%, rgba(0,235,215,.40) 0%, rgba(0,190,200,.16) 45%, transparent 76%),
    radial-gradient(ellipse 46% 31% at 62% 82%, rgba(145,82,255,.38) 0%, rgba(115,70,220,.14) 48%, transparent 78%),
    radial-gradient(ellipse 34% 26% at 24% 88%, rgba(0,210,190,.28) 0%, transparent 76%),
    linear-gradient(112deg, transparent 24%, rgba(50,170,255,.10) 39%, rgba(150,105,255,.16) 51%, rgba(0,220,205,.10) 60%, transparent 76%);
  background-size:155% 155%,160% 160%,155% 155%,165% 165%,240% 240%;
  filter:blur(22px) saturate(1.65);
  animation:fl29AuroraRibbon 13s ease-in-out infinite alternate !important;
  will-change:transform,background-position,filter;
}
html body .stApp::after {
  content:"" !important;
  position:fixed !important;
  inset:0 !important;
  z-index:0 !important;
  display:block !important;
  pointer-events:none !important;
  opacity:.82 !important;
  background-image:
    radial-gradient(circle,rgba(125,235,255,.98) 0 1.7px,transparent 3px),
    radial-gradient(circle,rgba(255,218,145,.92) 0 1.4px,transparent 3px),
    radial-gradient(circle,rgba(185,155,255,.95) 0 1.6px,transparent 3px),
    repeating-linear-gradient(118deg,transparent 0 86px,rgba(133,190,255,.07) 87px 88px),
    linear-gradient(110deg,transparent 0%,transparent 34%,rgba(90,220,255,.18) 47%,rgba(165,112,255,.17) 52%,transparent 66%,transparent 100%);
  background-size:230px 210px,310px 280px,410px 370px,auto,260% 100%;
  background-position:0 0,100px 80px,220px 130px,center,-140% 0;
  animation:fl29ParticleDrift 26s linear infinite,fl29LightSweep 10s ease-in-out infinite !important;
  will-change:background-position,opacity;
}
@keyframes fl29AuroraRibbon {
  0% { transform:translate3d(-3%,1%,0) scale(1); background-position:0% 25%,100% 0%,40% 100%,0% 80%,0% 0%; filter:blur(22px) hue-rotate(0deg) saturate(1.55); }
  50% { transform:translate3d(2%,-2%,0) scale(1.08); background-position:35% 55%,65% 30%,78% 55%,35% 25%,55% 0%; filter:blur(27px) hue-rotate(18deg) saturate(1.9); }
  100% { transform:translate3d(-1%,2%,0) scale(1.04); background-position:70% 5%,35% 75%,15% 25%,80% 15%,100% 0%; filter:blur(23px) hue-rotate(-15deg) saturate(1.7); }
}
@keyframes fl29ParticleDrift {
  from { background-position:0 0,100px 80px,220px 130px,center,-140% 0; }
  to { background-position:220px -170px,-150px 240px,360px -200px,center,140% 0; }
}
@keyframes fl29LightSweep {
  0%,15% { opacity:.42; }
  55% { opacity:.88; }
  100% { opacity:.52; }
}
/* Keep Streamlit content above the decorative background layers. */
html body .stApp [data-testid="stAppViewContainer"],
html body .stApp [data-testid="stAppViewContainer"] > .main,
html body .stApp [data-testid="stMain"],
html body .stApp [data-testid="stSidebar"],
html body .stApp [data-testid="stHeader"],
html body .stApp [data-testid="stToolbar"] {
  position:relative !important;
  z-index:1 !important;
  background-color:transparent !important;
}
@media (max-width:760px) {
  html body .stApp::before { opacity:.78 !important; filter:blur(24px) saturate(1.5); }
  html body .stApp::after { opacity:.58 !important; }
}
@media (prefers-reduced-motion:reduce) {
  html body .stApp::before,html body .stApp::after { animation:none !important; }
}
</style>
""", unsafe_allow_html=True)

# =========================================================
# FINLIFE 3.0 — FULL-PAGE AMBIENT AURORA BACKGROUND
# Background is attached to BODY (not .stApp cards), so it remains
# visible in the page gutters and empty spaces while every content
# panel stays above it with its own solid/translucent surface.
# =========================================================
st.markdown("""
<style>
/* Keep the actual page shell transparent so the body-level canvas can show. */
html, body {
  min-height: 100% !important;
  background: #071326 !important;
}
body {
  position: relative !important;
  isolation: isolate !important;
  background:
    radial-gradient(ellipse at 8% 8%, rgba(31,91,177,.30), transparent 38%),
    radial-gradient(ellipse at 92% 14%, rgba(0,143,157,.22), transparent 34%),
    radial-gradient(ellipse at 52% 100%, rgba(88,54,160,.20), transparent 42%),
    linear-gradient(135deg,#071326 0%,#0a1930 48%,#071426 100%) !important;
}
/* Aurora color clouds — visible around cards, not painted over their text. */
body::before {
  content: "" !important;
  position: fixed !important;
  inset: -22vh -18vw !important;
  z-index: 0 !important;
  display: block !important;
  pointer-events: none !important;
  opacity: .92 !important;
  background:
    radial-gradient(ellipse 38% 28% at 12% 24%, rgba(0,151,255,.34) 0%, rgba(0,151,255,.12) 48%, transparent 76%),
    radial-gradient(ellipse 34% 30% at 86% 22%, rgba(0,224,205,.30) 0%, rgba(0,190,205,.10) 48%, transparent 76%),
    radial-gradient(ellipse 40% 30% at 68% 82%, rgba(137,82,255,.28) 0%, rgba(115,70,220,.10) 50%, transparent 78%),
    radial-gradient(ellipse 30% 24% at 22% 88%, rgba(0,203,190,.20) 0%, transparent 76%);
  background-size: 150% 150%, 160% 160%, 155% 155%, 165% 165%;
  filter: blur(34px) saturate(1.45);
  transform: translate3d(0,0,0);
  animation: flBodyAurora 25s ease-in-out infinite alternate !important;
  will-change: transform, background-position, filter;
}
/* Fine particles, faint digital mesh and a slow diagonal light trail. */
body::after {
  content: "" !important;
  position: fixed !important;
  inset: 0 !important;
  z-index: 0 !important;
  display: block !important;
  pointer-events: none !important;
  opacity: .42 !important;
  background-image:
    radial-gradient(circle, rgba(126,229,255,.92) 0 1.25px, transparent 2.8px),
    radial-gradient(circle, rgba(255,218,148,.78) 0 1px, transparent 2.6px),
    radial-gradient(circle, rgba(185,157,255,.86) 0 1.2px, transparent 2.8px),
    repeating-linear-gradient(125deg, transparent 0 112px, rgba(120,174,245,.035) 113px 114px),
    linear-gradient(112deg, transparent 0%, transparent 39%, rgba(76,206,255,.11) 48%, rgba(155,116,255,.09) 53%, transparent 64%, transparent 100%);
  background-size: 260px 240px, 340px 310px, 430px 390px, auto, 260% 100%;
  background-position: 0 0, 100px 60px, 230px 130px, center, -145% 0;
  animation: flBodyParticles 42s linear infinite, flBodyLightSweep 18s ease-in-out infinite !important;
  will-change: background-position, opacity;
}
@keyframes flBodyAurora {
  0% {
    transform: translate3d(-2.5%,1%,0) scale(1);
    background-position: 0% 20%,100% 0%,35% 100%,0% 80%;
    filter: blur(34px) hue-rotate(0deg) saturate(1.35);
  }
  50% {
    transform: translate3d(2%,-1.5%,0) scale(1.055);
    background-position: 35% 48%,68% 30%,78% 58%,35% 28%;
    filter: blur(39px) hue-rotate(13deg) saturate(1.6);
  }
  100% {
    transform: translate3d(-1%,2%,0) scale(1.025);
    background-position: 68% 8%,35% 72%,18% 28%,78% 16%;
    filter: blur(35px) hue-rotate(-11deg) saturate(1.45);
  }
}
@keyframes flBodyParticles {
  from { background-position: 0 0,100px 60px,230px 130px,center,-145% 0; }
  to { background-position: 180px -145px,-120px 190px,300px -170px,center,145% 0; }
}
@keyframes flBodyLightSweep {
  0%,18% { opacity: .28; }
  55% { opacity: .52; }
  100% { opacity: .32; }
}
/* Lift Streamlit's root above the background; keep shell layers transparent. */
#root {
  position: relative !important;
  z-index: 1 !important;
  min-height: 100vh !important;
  background: transparent !important;
}
html body #root .stApp,
html body #root [data-testid="stAppViewContainer"],
html body #root [data-testid="stMain"],
html body #root [data-testid="stAppViewContainer"] > .main,
html body #root [data-testid="stMainBlockContainer"],
html body #root .block-container {
  background: transparent !important;
}
/* Keep the sidebar legible while allowing the page-wide glow around it. */
html body #root [data-testid="stSidebar"] {
  background: linear-gradient(180deg,rgba(13,27,54,.97),rgba(7,18,37,.98)) !important;
  border-right: 1px solid rgba(91,135,203,.32) !important;
}
/* Content surfaces retain stronger contrast than the animated backdrop. */
html body #root [data-testid="stForm"],
html body #root [data-testid="stExpander"],
html body #root .neon-card,
html body #root .profile-intro-card,
html body #root .profile-info-note,
html body #root [data-testid="stMetric"],
html body #root [data-testid="stVerticalBlockBorderWrapper"] > div {
  backdrop-filter: blur(8px);
}
@media (max-width: 760px) {
  body::before { opacity: .72 !important; filter: blur(38px) saturate(1.3); animation-duration: 32s !important; }
  body::after { opacity: .25 !important; animation-duration: 55s,24s !important; }
}
@media (prefers-reduced-motion: reduce) {
  body::before, body::after { animation: none !important; }
}


/* =========================================================
   FINLIFE 3.1 — VISIBLE FULL-PAGE AURORA LAYER FIX
   Background is attached to #root, not the Streamlit app shell.
   This avoids shell backgrounds covering the animated layers.
   ========================================================= */
html, body, #root {
  min-height:100% !important;
  background:#071326 !important;
}
#root {
  position:relative !important;
  isolation:isolate !important;
  min-height:100vh !important;
  background:transparent !important;
}
/* Remove competing pseudo backgrounds from earlier iterations. */
body::before, body::after { content:none !important; display:none !important; }
/* Two dedicated, fixed layers behind every app panel. */
#root::before {
  content:"" !important;
  position:fixed !important;
  inset:-18vh -16vw !important;
  z-index:0 !important;
  display:block !important;
  pointer-events:none !important;
  opacity:1 !important;
  background:
    radial-gradient(ellipse 44% 34% at 12% 22%,rgba(0,145,255,.38),transparent 72%),
    radial-gradient(ellipse 42% 36% at 88% 18%,rgba(0,220,205,.34),transparent 72%),
    radial-gradient(ellipse 42% 34% at 70% 86%,rgba(130,75,255,.30),transparent 74%),
    radial-gradient(ellipse 34% 28% at 20% 88%,rgba(0,205,190,.24),transparent 74%),
    radial-gradient(ellipse 55% 45% at 50% 50%,rgba(35,75,160,.17),transparent 78%);
  background-size:150% 150%,160% 160%,155% 155%,165% 165%,130% 130%;
  filter:blur(30px) saturate(1.65);
  transform:translate3d(0,0,0);
  animation:fl31Aurora 19s ease-in-out infinite alternate !important;
  will-change:transform,background-position,filter;
}
#root::after {
  content:"" !important;
  position:fixed !important;
  inset:0 !important;
  z-index:0 !important;
  display:block !important;
  pointer-events:none !important;
  opacity:.66 !important;
  background-image:
    radial-gradient(circle,rgba(133,235,255,.98) 0 1.5px,transparent 3.2px),
    radial-gradient(circle,rgba(255,220,151,.90) 0 1.25px,transparent 3px),
    radial-gradient(circle,rgba(187,165,255,.92) 0 1.4px,transparent 3px),
    repeating-linear-gradient(125deg,transparent 0 96px,rgba(130,185,255,.055) 97px 98px),
    linear-gradient(112deg,transparent 0%,transparent 38%,rgba(72,218,255,.16) 48%,rgba(164,124,255,.13) 53%,transparent 65%,transparent 100%);
  background-size:230px 210px,310px 280px,390px 350px,auto,260% 100%;
  background-position:0 0,100px 60px,230px 130px,center,-150% 0;
  animation:fl31Particles 30s linear infinite,fl31Sweep 14s ease-in-out infinite !important;
  will-change:background-position,opacity;
}
@keyframes fl31Aurora {
  0% { transform:translate3d(-3%,1%,0) scale(1); background-position:0% 15%,100% 0%,70% 100%,0% 80%,50% 50%; filter:blur(30px) hue-rotate(0deg) saturate(1.5); }
  50% { transform:translate3d(2%,-2%,0) scale(1.07); background-position:35% 55%,65% 35%,85% 55%,35% 25%,65% 45%; filter:blur(36px) hue-rotate(18deg) saturate(1.85); }
  100% { transform:translate3d(-1%,2%,0) scale(1.035); background-position:70% 5%,30% 75%,15% 25%,80% 15%,35% 60%; filter:blur(32px) hue-rotate(-13deg) saturate(1.7); }
}
@keyframes fl31Particles {
  from { background-position:0 0,100px 60px,230px 130px,center,-150% 0; }
  to { background-position:210px -170px,-160px 210px,330px -190px,center,150% 0; }
}
@keyframes fl31Sweep {
  0%,15% { opacity:.42; }
  55% { opacity:.78; }
  100% { opacity:.48; }
}
/* Put Streamlit's actual interface above the animated background. */
#root > .stApp,
#root [data-testid="stAppViewContainer"],
#root [data-testid="stMain"],
#root [data-testid="stHeader"],
#root [data-testid="stToolbar"] {
  position:relative !important;
  z-index:1 !important;
  background:transparent !important;
}
#root .stApp { isolation:isolate !important; }
#root [data-testid="stAppViewContainer"] > .main,
#root [data-testid="stMainBlockContainer"],
#root .block-container {
  position:relative !important;
  z-index:1 !important;
  background:transparent !important;
}
/* Preserve readable surfaces; only the page canvas becomes transparent. */
#root [data-testid="stForm"],
#root [data-testid="stExpander"],
#root .neon-card,
#root .profile-intro-card,
#root .profile-info-note,
#root [data-testid="stMetric"],
#root [data-testid="stVerticalBlockBorderWrapper"] > div {
  backdrop-filter:blur(9px) saturate(1.08);
}
@media (max-width:760px) {
  #root::before { opacity:.82 !important; filter:blur(34px) saturate(1.5); animation-duration:25s !important; }
  #root::after { opacity:.42 !important; animation-duration:42s,18s !important; }
}
@media (prefers-reduced-motion:reduce) {
  #root::before,#root::after { animation:none !important; }
}

</style>
""", unsafe_allow_html=True)


# =========================================================
# FINLIFE 3.2 — VISIBLE FULL-PAGE AURORA (FINAL OVERRIDE)
# Uses BODY-level fixed layers so Streamlit containers cannot cover them.
# Decorative layers remain behind the app and never intercept interaction.
# =========================================================
st.markdown(r"""
<style>
html, body {
  min-height:100% !important;
  background:#071326 !important;
}
html body {
  position:relative !important;
  isolation:isolate !important;
  overflow-x:hidden !important;
  background:
    radial-gradient(ellipse at 50% 0%, rgba(21,62,111,.42), transparent 58%),
    linear-gradient(135deg,#071326 0%,#0a1b35 48%,#08172c 100%) !important;
}
/* Make Streamlit's page shells transparent; content cards retain their own fills. */
html body #root {
  position:relative !important;
  z-index:1 !important;
  min-height:100vh !important;
  background:transparent !important;
}
html body #root > .stApp,
html body #root .stApp,
html body #root [data-testid="stAppViewContainer"],
html body #root [data-testid="stMain"],
html body #root [data-testid="stMainBlockContainer"],
html body #root [data-testid="stAppViewContainer"] > .main,
html body #root .block-container {
  background:transparent !important;
}
/* Layer 1: broad, unmistakable aurora ribbons. */
html body::before {
  content:"" !important;
  position:fixed !important;
  inset:-32vh -24vw !important;
  z-index:0 !important;
  display:block !important;
  pointer-events:none !important;
  opacity:.88 !important;
  background:
    radial-gradient(ellipse 38% 26% at 14% 28%,rgba(22,126,255,.48),transparent 74%),
    radial-gradient(ellipse 34% 30% at 78% 20%,rgba(0,225,211,.38),transparent 73%),
    radial-gradient(ellipse 42% 30% at 68% 78%,rgba(111,72,255,.34),transparent 74%),
    radial-gradient(ellipse 36% 28% at 22% 82%,rgba(0,184,210,.30),transparent 72%),
    linear-gradient(118deg,transparent 20%,rgba(34,139,255,.13) 38%,rgba(0,232,219,.16) 48%,rgba(144,92,255,.14) 58%,transparent 76%);
  background-size:150% 150%,160% 160%,155% 155%,165% 165%,240% 240%;
  background-position:0% 10%,100% 0%,75% 100%,0% 80%,-120% 0%;
  filter:blur(42px) saturate(1.55);
  transform:translate3d(0,0,0);
  animation:finlife32Aurora 17s ease-in-out infinite alternate !important;
  will-change:transform,background-position,filter;
}
/* Layer 2: visible moving stars, fine fintech grid and a traveling light beam. */
html body::after {
  content:"" !important;
  position:fixed !important;
  inset:0 !important;
  z-index:0 !important;
  display:block !important;
  pointer-events:none !important;
  opacity:.68 !important;
  background-image:
    radial-gradient(circle,rgba(125,235,255,.98) 0 1.7px,transparent 3.6px),
    radial-gradient(circle,rgba(255,218,145,.95) 0 1.5px,transparent 3.4px),
    radial-gradient(circle,rgba(186,164,255,.92) 0 1.6px,transparent 3.5px),
    repeating-linear-gradient(125deg,transparent 0 82px,rgba(117,190,255,.065) 83px 84px),
    linear-gradient(108deg,transparent 0%,transparent 35%,rgba(75,220,255,.20) 47%,rgba(169,125,255,.17) 53%,transparent 67%,transparent 100%);
  background-size:220px 205px,290px 265px,370px 340px,auto,260% 100%;
  background-position:0 0,90px 55px,210px 125px,center,-150% 0;
  animation:finlife32Stars 25s linear infinite,finlife32Beam 12s ease-in-out infinite !important;
  will-change:background-position,opacity;
}
@keyframes finlife32Aurora {
  0% {transform:translate3d(-3%,1%,0) scale(1);background-position:0% 10%,100% 0%,75% 100%,0% 80%,-120% 0%;filter:blur(42px) hue-rotate(0deg) saturate(1.5);}
  50% {transform:translate3d(2%,-2%,0) scale(1.08);background-position:38% 55%,62% 35%,88% 52%,34% 25%,30% 50%;filter:blur(48px) hue-rotate(22deg) saturate(1.9);}
  100% {transform:translate3d(-1%,2%,0) scale(1.04);background-position:72% 5%,28% 75%,15% 25%,82% 15%,140% 100%;filter:blur(44px) hue-rotate(-14deg) saturate(1.7);}
}
@keyframes finlife32Stars {
  from {background-position:0 0,90px 55px,210px 125px,center,-150% 0;}
  to {background-position:230px -190px,-170px 230px,350px -210px,center,150% 0;}
}
@keyframes finlife32Beam {
  0%,12% {opacity:.42;}
  55% {opacity:.78;}
  100% {opacity:.48;}
}
/* Explicit stacking: every app element stays above the decorative canvas. */
html body #root > .stApp,
html body #root [data-testid="stAppViewContainer"],
html body #root [data-testid="stMain"],
html body #root [data-testid="stHeader"],
html body #root [data-testid="stToolbar"],
html body #root [data-testid="stSidebar"] {
  position:relative !important;
  z-index:1 !important;
}
/* Preserve contrast on cards and form surfaces. */
html body #root .profile-intro-card,
html body #root .profile-info-note,
html body #root [data-testid="stForm"],
html body #root [data-testid="stExpander"],
html body #root [data-testid="stMetric"],
html body #root [data-testid="stVerticalBlockBorderWrapper"] > div {
  backdrop-filter:blur(10px) saturate(1.08);
}
@media (max-width:760px) {
  html body::before {opacity:.72 !important;filter:blur(38px) saturate(1.45);animation-duration:22s !important;}
  html body::after {opacity:.48 !important;animation-duration:34s,15s !important;}
}
@media (prefers-reduced-motion:reduce) {
  html body::before,html body::after {animation:none !important;}
}
</style>
""", unsafe_allow_html=True)


# =========================================================
# FINLIFE 3.3 PERFORMANCE MODE
# Preserve the Aurora color palette while removing expensive stacked animations,
# backdrop filters and large transition effects that can make Streamlit feel laggy.
# =========================================================
st.markdown(r"""
<style>
/* Static deep-navy / aurora canvas: no continuously repainting background layers. */
html, body, #root, .stApp,
[data-testid="stAppViewContainer"],
[data-testid="stMain"],
[data-testid="stMainBlockContainer"] {
  background-color:#071326 !important;
  background-image:
    radial-gradient(ellipse at 15% 0%, rgba(22,126,255,.18), transparent 42%),
    radial-gradient(ellipse at 88% 12%, rgba(0,190,190,.12), transparent 38%),
    linear-gradient(135deg,#071326 0%,#0a1b35 52%,#08172c 100%) !important;
  background-attachment:fixed !important;
}
/* Disable all decorative motion (including older duplicated CSS layers). */
html body::before, html body::after,
#root::before, #root::after,
.stApp::before, .stApp::after,
[data-testid="stAppViewContainer"]::before,
[data-testid="stAppViewContainer"]::after {
  animation:none !important;
  transition:none !important;
  filter:none !important;
  will-change:auto !important;
  opacity:.18 !important;
}
html body *, html body *::before, html body *::after {
  scroll-behavior:auto !important;
}
/* Backdrop blur forces costly repaints; use solid translucent surfaces instead. */
[data-testid="stForm"], [data-testid="stExpander"],
[data-testid="stMetric"], [data-testid="stVerticalBlockBorderWrapper"] > div,
.profile-intro-card, .profile-info-note, .neon-card {
  -webkit-backdrop-filter:none !important;
  backdrop-filter:none !important;
}
/* Keep hover feedback subtle and inexpensive. */
.stButton > button, [data-testid="stDownloadButton"] button {
  transition:background-color .12s ease, border-color .12s ease !important;
}
@media (prefers-reduced-motion: no-preference) {
  .stApp, .stApp * { animation-duration:0s !important; }
}
</style>
""", unsafe_allow_html=True)


# =========================================================
# FINLIFE 3.3.1 DEEP PERFORMANCE MODE
# =========================================================
st.markdown(r"""
<style>
/* Keep the Aurora palette but avoid continuously repainting decorative layers. */
[data-testid="stAppViewContainer"]::before,
[data-testid="stAppViewContainer"]::after,
[data-testid="stAppViewContainer"] > .main::before,
.stApp::before, .stApp::after, body::before, body::after {
  animation: none !important;
  transition: none !important;
  will-change: auto !important;
}
/* Remove costly blur/shadow effects on low-powered devices. */
*, *::before, *::after { scroll-behavior: auto !important; }
[data-testid="stVerticalBlockBorderWrapper"],
[data-testid="stForm"], [data-testid="stExpander"] {
  backdrop-filter: none !important;
  -webkit-backdrop-filter: none !important;
}
/* Keep controls responsive without large animated transforms. */
.stButton > button, [data-testid="stDownloadButton"] button {
  transition: background-color .10s linear, border-color .10s linear !important;
  transform: none !important;
}
</style>
""", unsafe_allow_html=True)



# =========================================================
# FINLIFE 3.3.2 — HOME / FULL PAGE SCROLL RESTORE
# Final override: keep one predictable vertical scroll area.
# =========================================================
st.markdown(r"""
<style>
/* The browser viewport must remain the outer frame, not a clipped content box. */
html, body, #root {
  min-height: 100% !important;
  height: auto !important;
  overflow-x: hidden !important;
  overflow-y: auto !important;
  overscroll-behavior-y: auto !important;
}

/* Streamlit app shell grows with the page; never crop long home-page content. */
html body #root,
html body #root > div,
html body #root .stApp,
html body #root [data-testid="stAppViewContainer"] {
  height: auto !important;
  min-height: 100vh !important;
  max-height: none !important;
  overflow-x: clip !important;
  overflow-y: visible !important;
}

/* Main content is not a fixed-height panel and must not create a nested scrollbar. */
html body #root [data-testid="stMain"],
html body #root [data-testid="stMain"] > div,
html body #root [data-testid="stMainBlockContainer"],
html body #root .main,
html body #root .block-container {
  height: auto !important;
  min-height: 0 !important;
  max-height: none !important;
  overflow-x: clip !important;
  overflow-y: visible !important;
  overscroll-behavior: auto !important;
}

/* Preserve normal document flow and avoid sticky/fixed content covering the page. */
html body #root [data-testid="stMainBlockContainer"] {
  padding-bottom: max(3rem, env(safe-area-inset-bottom)) !important;
  scroll-margin-top: 1rem !important;
}

/* Smooth, accessible manual scrolling; no forced snap that can hide sections. */
html {
  scroll-behavior: smooth !important;
  scroll-padding-top: 1rem !important;
}
@media (prefers-reduced-motion: reduce) {
  html { scroll-behavior: auto !important; }
}

/* Keep data tables independently scrollable only when their own width requires it. */
html body #root [data-testid="stDataFrame"],
html body #root [data-testid="stTable"] {
  max-width: 100% !important;
}

/* On small screens, preserve full content width and bottom breathing room. */
@media (max-width: 760px) {
  html body #root [data-testid="stMainBlockContainer"],
  html body #root .block-container {
    padding-left: 14px !important;
    padding-right: 14px !important;
    padding-bottom: max(3.5rem, env(safe-area-inset-bottom)) !important;
  }
}
</style>
""", unsafe_allow_html=True)



# =========================================================
# FINLIFE 3.3.3 — GLOBAL DOCUMENT SCROLL POLICY
# Applies to every route/page, including Admin and dashboards.
# =========================================================
st.markdown(r"""
<style>
/* One browser-level vertical scroll for the entire Streamlit app. */
html {
  height: auto !important;
  min-height: 100% !important;
  overflow-x: hidden !important;
  overflow-y: auto !important;
  scroll-behavior: smooth !important;
  overscroll-behavior-y: auto !important;
}
body, #root {
  height: auto !important;
  min-height: 100% !important;
  max-height: none !important;
  overflow-x: hidden !important;
  overflow-y: visible !important;
}

/* All Streamlit shells must expand with content on every page. */
#root > div,
#root .stApp,
#root [data-testid="stAppViewContainer"],
#root [data-testid="stApp"],
#root [data-testid="stMain"],
#root [data-testid="stMain"] > div,
#root [data-testid="stMainBlockContainer"],
#root .main,
#root .block-container,
#root [data-testid="stVerticalBlock"],
#root [data-testid="stHorizontalBlock"] {
  height: auto !important;
  min-height: 0 !important;
  max-height: none !important;
  overflow-y: visible !important;
  box-sizing: border-box !important;
}

/* App viewport occupies at least the screen, then grows for long content. */
#root .stApp,
#root [data-testid="stAppViewContainer"] {
  min-height: 100vh !important;
  overflow-x: clip !important;
}
#root [data-testid="stMain"],
#root [data-testid="stMain"] > div,
#root [data-testid="stMainBlockContainer"],
#root .main,
#root .block-container {
  min-height: 100vh !important;
  overflow-x: clip !important;
  padding-bottom: max(4rem, env(safe-area-inset-bottom)) !important;
}

/* Sidebar can scroll internally when its navigation exceeds screen height. */
#root [data-testid="stSidebar"],
#root [data-testid="stSidebar"] > div:first-child {
  max-height: 100vh !important;
  overflow-y: auto !important;
  overscroll-behavior: contain !important;
}

/* Only data grids/tables may have their own horizontal scrolling. */
#root [data-testid="stDataFrame"],
#root [data-testid="stTable"] {
  max-width: 100% !important;
}

/* Prevent content blocks from imposing fixed viewport heights. */
#root [data-testid="stVerticalBlockBorderWrapper"],
#root [data-testid="stExpander"],
#root [data-testid="stForm"] {
  max-height: none !important;
}

/* Avoid sticky/fixed page sections obscuring content while scrolling. */
#root [data-testid="stMain"] [style*="position: fixed"],
#root [data-testid="stMain"] [style*="position:fixed"] {
  max-height: none;
}

/* Respect reduced-motion preference. */
@media (prefers-reduced-motion: reduce) {
  html { scroll-behavior: auto !important; }
}
@media (max-width: 760px) {
  #root [data-testid="stMainBlockContainer"],
  #root .block-container {
    padding-left: 14px !important;
    padding-right: 14px !important;
    padding-bottom: max(4rem, env(safe-area-inset-bottom)) !important;
  }
}
</style>
""", unsafe_allow_html=True)



# =========================================================
# FINLIFE 3.3.4 — UNIFORM FULL-WIDTH BACKGROUND FIX
# Final global override for login, home, every page and Admin.
# Remove stacked oversized pseudo-elements that cause a right-side band.
# =========================================================
st.markdown(r"""
<style>
/* Make the document and Streamlit root use the full browser width. */
html, body, #root,
#root > div, #root .stApp,
#root [data-testid="stAppViewContainer"],
#root [data-testid="stMain"] {
  width: 100% !important;
  max-width: 100% !important;
  min-width: 0 !important;
  margin-left: 0 !important;
  margin-right: 0 !important;
  box-sizing: border-box !important;
}
html, body {
  min-height: 100% !important;
  height: auto !important;
  overflow-x: hidden !important;
  overflow-y: auto !important;
  background: #08172d !important;
}
/* One consistent background across the whole app, no iframe-like color seam. */
html body,
html body #root,
html body #root > div,
html body #root .stApp,
html body #root [data-testid="stAppViewContainer"],
html body #root [data-testid="stMain"],
html body #root [data-testid="stMain"] > div {
  background-color: #08172d !important;
  background-image:
    radial-gradient(ellipse at 12% 8%, rgba(22, 92, 164, .24), transparent 42%),
    radial-gradient(ellipse at 88% 12%, rgba(0, 128, 143, .16), transparent 40%),
    linear-gradient(135deg, #08172d 0%, #0a1b34 52%, #08172d 100%) !important;
  background-repeat: no-repeat !important;
  background-size: cover !important;
  background-attachment: fixed !important;
}
/* Disable every old decorative pseudo-layer: several generations were stacked. */
html body::before, html body::after,
html body #root::before, html body #root::after,
html body #root .stApp::before, html body #root .stApp::after,
html body #root [data-testid="stAppViewContainer"]::before,
html body #root [data-testid="stAppViewContainer"]::after {
  content: none !important;
  display: none !important;
  animation: none !important;
  filter: none !important;
  transform: none !important;
  box-shadow: none !important;
  pointer-events: none !important;
}
/* Keep all page content above the single background and allow full-page scrolling. */
html body #root .stApp,
html body #root [data-testid="stAppViewContainer"],
html body #root [data-testid="stMain"],
html body #root [data-testid="stMain"] > div,
html body #root [data-testid="stMainBlockContainer"],
html body #root .block-container {
  height: auto !important;
  min-height: 100vh !important;
  max-height: none !important;
  overflow-x: clip !important;
  overflow-y: visible !important;
  position: relative !important;
  z-index: 1 !important;
}
/* Remove old centered max-width limit responsible for mismatched page backgrounds. */
html body #root [data-testid="stMainBlockContainer"],
html body #root .stApp [data-testid="stMainBlockContainer"],
html body #root .block-container {
  width: 100% !important;
  max-width: none !important;
  margin-left: auto !important;
  margin-right: auto !important;
  box-sizing: border-box !important;
}
/* Preserve table horizontal scroll, not whole-page horizontal overflow. */
html body #root [data-testid="stDataFrame"],
html body #root [data-testid="stTable"] {
  max-width: 100% !important;
}
/* Sidebar remains above the background and scrolls if its menu is long. */
html body #root [data-testid="stSidebar"] {
  position: relative !important;
  z-index: 2 !important;
  max-height: 100vh !important;
  overflow-y: auto !important;
}
@media (max-width: 760px) {
  html body #root [data-testid="stMainBlockContainer"],
  html body #root .block-container {
    padding-left: 14px !important;
    padding-right: 14px !important;
  }
}
</style>
""", unsafe_allow_html=True)



# =========================================================
# FINLIFE 3.3.5 — FINAL VIEWPORT SCROLL + SINGLE BACKGROUND
# Correct Streamlit scroll owner and eliminate nested background seams.
# Applies globally: profile access/login, home, feature pages and Admin.
# =========================================================
st.markdown(r"""
<style>
/* ---------- SINGLE BACKGROUND SOURCE: BODY ONLY ---------- */
html {
  width: 100% !important;
  min-height: 100% !important;
  overflow: hidden !important; /* scrolling is handled by Streamlit's app viewport */
  background: #08172d !important;
}
body {
  width: 100% !important;
  min-height: 100% !important;
  margin: 0 !important;
  background:
    radial-gradient(ellipse at 12% 8%, rgba(22,92,164,.22), transparent 42%),
    radial-gradient(ellipse at 88% 12%, rgba(0,128,143,.14), transparent 40%),
    linear-gradient(135deg,#08172d 0%,#0a1b34 52%,#08172d 100%) !important;
  background-color: #08172d !important;
  background-attachment: fixed !important;
  overflow: hidden !important;
}
/* All nested Streamlit surfaces are transparent: no repeated gradient repaint/seams. */
#root, #root > div, #root .stApp,
#root [data-testid="stAppViewContainer"],
#root [data-testid="stMain"],
#root [data-testid="stMain"] > div,
#root [data-testid="stMainBlockContainer"],
#root .block-container {
  background: transparent !important;
  background-color: transparent !important;
  background-image: none !important;
  box-sizing: border-box !important;
  width: 100% !important;
  max-width: 100% !important;
  min-width: 0 !important;
}
/* Remove all historical stacked pseudo-element backgrounds. */
body::before, body::after,
#root::before, #root::after,
#root .stApp::before, #root .stApp::after,
#root [data-testid="stAppViewContainer"]::before,
#root [data-testid="stAppViewContainer"]::after {
  content: none !important;
  display: none !important;
  animation: none !important;
  filter: none !important;
  transform: none !important;
  pointer-events: none !important;
}

/* ---------- RESTORE THE CORRECT STREAMLIT SCROLL CONTAINER ---------- */
/* Streamlit pins the app viewport to the browser; it must own vertical scrolling. */
#root .stApp,
#root [data-testid="stAppViewContainer"] {
  position: relative !important;
  height: 100vh !important;
  min-height: 100vh !important;
  max-height: 100vh !important;
  overflow-x: hidden !important;
  overflow-y: auto !important;
  overscroll-behavior-y: contain !important;
  -webkit-overflow-scrolling: touch !important;
}
/* Main and content blocks must expand naturally; they must not become nested scrollboxes. */
#root [data-testid="stMain"],
#root [data-testid="stMain"] > div,
#root [data-testid="stMainBlockContainer"],
#root .main,
#root .block-container {
  position: relative !important;
  height: auto !important;
  min-height: 0 !important;
  max-height: none !important;
  overflow: visible !important;
  flex: 0 0 auto !important;
}
/* Ensure the actual content block can grow past one viewport. */
#root [data-testid="stMainBlockContainer"],
#root .block-container {
  width: 100% !important;
  max-width: none !important;
  padding-bottom: max(4rem, env(safe-area-inset-bottom)) !important;
  box-sizing: border-box !important;
}

/* Sidebar may scroll independently when the navigation is taller than the screen. */
#root [data-testid="stSidebar"],
#root [data-testid="stSidebar"] > div:first-child {
  max-height: 100vh !important;
  overflow-y: auto !important;
  overscroll-behavior: contain !important;
}

/* Tables retain local horizontal scrolling; the page itself does not scroll sideways. */
#root [data-testid="stDataFrame"],
#root [data-testid="stTable"] {
  max-width: 100% !important;
}

/* Visible scrollbar on desktop; subtle styling without hiding it. */
#root [data-testid="stAppViewContainer"] {
  scrollbar-width: thin;
  scrollbar-color: rgba(112,165,215,.55) rgba(8,23,45,.25);
}
#root [data-testid="stAppViewContainer"]::-webkit-scrollbar {
  width: 10px;
}
#root [data-testid="stAppViewContainer"]::-webkit-scrollbar-track {
  background: rgba(8,23,45,.22);
}
#root [data-testid="stAppViewContainer"]::-webkit-scrollbar-thumb {
  background: rgba(112,165,215,.48);
  border-radius: 99px;
  border: 2px solid rgba(8,23,45,.35);
}
@media (max-width: 760px) {
  #root [data-testid="stMainBlockContainer"],
  #root .block-container {
    padding-left: 14px !important;
    padding-right: 14px !important;
    padding-bottom: max(4rem, env(safe-area-inset-bottom)) !important;
  }
}
@media (prefers-reduced-motion: reduce) {
  #root [data-testid="stAppViewContainer"] { scroll-behavior: auto !important; }
}
</style>
""", unsafe_allow_html=True)



# =========================================================
# FINLIFE V4 — DEFINITIVE VIEWPORT / BACKGROUND NORMALIZATION
# One scroll owner, identical background paint on every shell.
# Global: login, home, all modules and Admin.
# =========================================================
st.markdown(r"""
<style>
/* Same background on every outer layer prevents transparent/opaque seams. */
html, body, #root, #root > div, #root .stApp,
#root [data-testid="stAppViewContainer"],
#root [data-testid="stApp"],
#root [data-testid="stMain"],
#root [data-testid="stMain"] > div {
  background-color: #08172d !important;
  background-image:
    radial-gradient(ellipse at 12% 8%, rgba(22,92,164,.20), transparent 42%),
    radial-gradient(ellipse at 88% 12%, rgba(0,128,143,.13), transparent 40%),
    linear-gradient(135deg,#08172d 0%,#0a1b34 52%,#08172d 100%) !important;
  background-repeat: no-repeat !important;
  background-size: cover !important;
  background-attachment: scroll !important;
  box-sizing: border-box !important;
}
html, body, #root, #root > div, #root .stApp,
#root [data-testid="stAppViewContainer"],
#root [data-testid="stMain"] {
  width: 100% !important;
  max-width: 100% !important;
  min-width: 0 !important;
  margin: 0 !important;
}
html, body {
  height: 100% !important;
  overflow: hidden !important;
}

/* Disable every decorative pseudo-layer, including legacy Aurora layers. */
html::before, html::after,
body::before, body::after,
#root::before, #root::after,
#root > div::before, #root > div::after,
#root .stApp::before, #root .stApp::after,
#root [data-testid="stAppViewContainer"]::before,
#root [data-testid="stAppViewContainer"]::after,
#root [data-testid="stMain"]::before,
#root [data-testid="stMain"]::after {
  content: none !important;
  display: none !important;
  animation: none !important;
  filter: none !important;
  transform: none !important;
  pointer-events: none !important;
}

/* Streamlit's viewport is the sole vertical scroll container. */
#root .stApp,
#root [data-testid="stAppViewContainer"] {
  height: 100vh !important;
  min-height: 100vh !important;
  max-height: 100vh !important;
  overflow-x: hidden !important;
  overflow-y: auto !important;
  overscroll-behavior-y: contain !important;
  -webkit-overflow-scrolling: touch !important;
  scrollbar-gutter: stable;
}

/* Inner content expands to its natural height; never clips login or Admin content. */
#root [data-testid="stMain"],
#root [data-testid="stMain"] > div,
#root [data-testid="stMainBlockContainer"],
#root [data-testid="stMainBlockContainer"] > div,
#root .main,
#root .block-container {
  height: auto !important;
  min-height: 0 !important;
  max-height: none !important;
  overflow: visible !important;
  flex: 0 0 auto !important;
  box-sizing: border-box !important;
}

/* Content fills the viewport; remove legacy 1440px cap without changing card widths. */
#root [data-testid="stMainBlockContainer"],
#root .block-container {
  width: 100% !important;
  max-width: none !important;
  margin-left: auto !important;
  margin-right: auto !important;
  padding-bottom: max(4rem, env(safe-area-inset-bottom)) !important;
}

/* Sidebar is separately scrollable only if its own navigation exceeds the viewport. */
#root [data-testid="stSidebar"] {
  max-height: 100vh !important;
  overflow-y: auto !important;
  overscroll-behavior: contain !important;
}

/* Tables may scroll inside their own frame; the page never needs horizontal scrolling. */
#root [data-testid="stDataFrame"],
#root [data-testid="stTable"] {
  max-width: 100% !important;
}

@media (max-width: 760px) {
  #root [data-testid="stMainBlockContainer"],
  #root .block-container {
    padding-left: 14px !important;
    padding-right: 14px !important;
    padding-bottom: max(4rem, env(safe-area-inset-bottom)) !important;
  }
}
@media (prefers-reduced-motion: reduce) {
  #root [data-testid="stAppViewContainer"] { scroll-behavior: auto !important; }
}
</style>
""", unsafe_allow_html=True)
