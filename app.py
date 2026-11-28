# -*- coding: utf-8 -*-
"""
FINANCELIFE - Ứng dụng quản lý tài chính cho Freelancer, Creator, Cặp đôi và Gia đình trẻ
Chạy: streamlit run app.py
"""

import io
import math
from datetime import date

import pandas as pd
import plotly.express as px
import streamlit as st

# =========================
# CẤU HÌNH TRANG & GIAO DIỆN
# =========================
st.set_page_config(
    page_title="FinanceLife | Quản lý tài chính",
    page_icon="💸",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"] { font-family: 'Be Vietnam Pro', sans-serif; }
.stApp { background: #F5F7FB; }
[data-testid="stSidebar"] { background: #101D35; }
[data-testid="stSidebar"] * { color: #F4F7FC !important; }
.hero {
    padding: 25px 28px; border-radius: 20px;
    background: linear-gradient(120deg,#101D35 0%,#174B72 58%,#1D8A83 100%);
    color: white; margin-bottom: 22px;
}
.hero h1 { color: white; font-size: 32px; margin: 0 0 6px 0; }
.hero p { color: #DCEAF5; margin: 0; }
.section-title { color:#14243D; font-size:23px; font-weight:800; margin:8px 0 4px; }
.subtle { color:#65748B; font-size:14px; }
div[data-testid="stMetric"] {
    background: white; border: 1px solid #E7ECF3; padding: 15px;
    border-radius: 15px; box-shadow: 0 3px 12px rgba(20,36,61,.04);
}
.stButton > button { border-radius: 10px; font-weight: 700; }
div[data-testid="stDataFrame"] { border-radius: 12px; }
</style>
""", unsafe_allow_html=True)

# =========================
# HÀM DÙNG CHUNG
# =========================
def vnd(value):
    try:
        return f"{float(value):,.0f} đ".replace(",", ".")
    except (TypeError, ValueError):
        return "0 đ"

def money_input(label, value=0, min_value=0, step=100000, key=None, help=None):
    return st.number_input(
        label, min_value=float(min_value), value=float(value),
        step=float(step), key=key, help=help, format="%.0f"
    )

def metric_row(items):
    cols = st.columns(len(items))
    for col, (label, value, help_text) in zip(cols, items):
        col.metric(label, value, help=help_text)

def make_excel_bytes(df, sheet_name="Du_lieu"):
    import xlsxwriter
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="xlsxwriter") as writer:
        df.to_excel(writer, index=False, sheet_name=sheet_name[:31])
        workbook = writer.book
        worksheet = writer.sheets[sheet_name[:31]]
        header = workbook.add_format({
            "bold": True, "font_color": "white", "bg_color": "#173B5E",
            "border": 0, "text_wrap": True, "valign": "vcenter"
        })
        money_fmt = workbook.add_format({"num_format": '#,##0 "đ"'})
        for col_num, col_name in enumerate(df.columns):
            worksheet.write(0, col_num, col_name, header)
            width = min(max(len(str(col_name)) + 5, 15), 35)
            worksheet.set_column(col_num, col_num, width)
            if any(word in str(col_name).lower() for word in ["chi phí", "số tiền", "đơn giá", "thành tiền", "ngân sách"]):
                worksheet.set_column(col_num, col_num, width, money_fmt)
        worksheet.freeze_panes(1, 0)
        worksheet.autofilter(0, 0, max(len(df), 1), max(len(df.columns)-1, 0))
    output.seek(0)
    return output.getvalue()

def make_docx_bytes(title, paragraphs, table_rows=None):
    from docx import Document
    from docx.shared import Pt, RGBColor, Cm
    doc = Document()
