# -*- coding: utf-8 -*-
import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import date

# =========================================================
# FINANCELIFE - PERSONAL FINANCE TOOLKIT
# Run: streamlit run app.py
# =========================================================

st.set_page_config(
    page_title="FINANCELIFE | Personal Finance",
    page_icon="💸",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ------------------------- STYLE -------------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {font-family:'Be Vietnam Pro',sans-serif;}
.stApp {background:#F4F7FB;}
[data-testid="stSidebar"] {background:#10223D;}
[data-testid="stSidebar"] * {color:#F5F8FC;}
[data-testid="stSidebar"] [data-testid="stRadio"] label {font-weight:600;}
[data-testid="stMetric"] {
    background:#FFFFFF; border:1px solid #E5ECF4;
    padding:17px 18px; border-radius:16px;
    box-shadow:0 4px 14px rgba(16,34,61,.045);
}
[data-testid="stMetricLabel"] {color:#62738A;font-weight:600;}
[data-testid="stMetricValue"] {color:#153B5B;font-weight:800;}
.hero {
    background:linear-gradient(115deg,#10223D 0%,#174D70 58%,#16877F 100%);
    border-radius:22px;padding:27px 30px;color:white;margin-bottom:24px;
}
.hero h1 {color:white;font-size:34px;font-weight:800;margin:0;}
.hero p {color:#D8E9F1;font-size:14px;margin:7px 0 0;}
.section-head {
    color:#142B46;font-size:25px;font-weight:800;
    margin:4px 0 5px;
}
.section-desc {color:#718096;font-size:14px;margin-bottom:20px;}
.small-label {color:#63758B;font-size:13px;}
div[data-testid="stForm"] {
    background:#FFFFFF;border:1px solid #E5ECF4;
    border-radius:16px;padding:18px;
}
.stButton>button {border-radius:10px;font-weight:700;}
div[data-testid="stDataFrame"] {border-radius:14px;overflow:hidden;}
hr {border-color:#E4EAF1;}
</style>
""", unsafe_allow_html=True)


# ------------------------- HELPERS -------------------------
def money(value):
    return f"{float(value):,.0f} đ".replace(",", ".")

def heading(title, desc=""):
    st.markdown(f'<div class="section-head">{title}</div>', unsafe_allow_html=True)
    if desc:
        st.markdown(f'<div class="section-desc">{desc}</div>', unsafe_allow_html=True)

def metrics(items):
    cols = st.columns(len(items))
    for col, (label, value, help_text) in zip(cols, items):
        col.metric(label, value, help=help_text)

def money_field(label, default=0, key=None, step=100000):
    return st.number_input(
        label, min_value=0.0, value=float(default),
        step=float(step), format="%.0f", key=key
    )

def chart_pie(df, names, values, title):
    data = df.copy()
    data[values] = pd.to_numeric(data[values], errors="coerce").fillna(0)
    data = data[data[values] > 0]
    if data.empty:
        st.info("Chưa có dữ liệu để hiển thị biểu đồ.")
        return
    fig = px.pie(data, names=names, values=values, hole=.52, title=title)
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Be Vietnam Pro", color="#253A52"),
        margin=dict(l=10, r=10, t=55, b=10),
        legend_title_text=""
    )
    st.plotly_chart(fig, use_container_width=True)

def chart_bar(df, x, y, title):
    fig = px.bar(df, x=x, y=y, title=title, text_auto=".2s")
