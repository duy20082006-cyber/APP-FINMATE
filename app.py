
import streamlit as st
import pandas as pd
import numpy as np
import io
import os
from datetime import date, timedelta
from reportlab.lib.pagesizes import A4
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
)
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

# =========================================================
# 1. CẤU HÌNH TRANG WEB
# =========================================================

st.set_page_config(
    page_title="Finance Life | Personal Finance Toolkit",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS giao diện
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@300;400;500;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Be Vietnam Pro', sans-serif;
    }

    .stApp {
        background-color: #F5F7FB;
    }

    .main-title {
        font-size: 34px;
        font-weight: 800;
        color: #142B4A;
        margin-bottom: 0px;
    }

    .sub-title {
        color: #64748B;
        font-size: 15px;
        margin-bottom: 25px;
    }

    .section-title {
        font-size: 22px;
        font-weight: 700;
        color: #142B4A;
    }

    .metric-card {
        background: white;
        padding: 20px;
        border-radius: 14px;
        border: 1px solid #E2E8F0;
    }

    .metric-label {
        color: #64748B;
        font-size: 13px;
    }

    .metric-value {
        color: #142B4A;
        font-size: 24px;
        font-weight: 800;
    }

    .info-box {
        background: #EAF2FF;
        padding: 15px;
        border-radius: 10px;
        color: #1E40AF;
        margin: 10px 0;
    }

    section[data-testid="stSidebar"] {
        background-color: #142B4A;
    }

    section[data-testid="stSidebar"] * {
        color: white;
    }

    div[data-testid="stMetric"] {
        background-color: white;
        padding: 15px;
        border-radius: 12px;
        border: 1px solid #E2E8F0;
    }

    .stButton button {
        border-radius: 9px;
        font-weight: 600;
    }

</style>
""", unsafe_allow_html=True)


def vnd(value):
    """Định dạng tiền VNĐ."""
    return f"{value:,.0f} VNĐ".replace(",", ".")


def metric(label, value):
    st.metric(label, value)


# =========================================================
# 2. CÁC HÀM XUẤT FILE
# =========================================================

def create_excel(df, sheet_name="Finance Life"):
    output = io.BytesIO()

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name=sheet_name)

        ws = writer.sheets[sheet_name]

        for cell in ws[1]:
            cell.font = Font(
                bold=True,
                color="FFFFFF"
            )
            cell.fill = PatternFill(
                "solid",
                fgColor="142B4A"
            )
            cell.alignment = Alignment(
                horizontal="center"
            )

        for column in ws.columns:
            max_length = max(
                len(str(cell.value or ""))
                for cell in column
            )
            ws.column_dimensions[
                get_column_letter(column[0].column)
            ].width = min(max_length + 4, 35)

    output.seek(0)
    return output.getvalue()


def create_invoice_pdf(data):
    output = io.BytesIO()

    doc = SimpleDocTemplate(
        output,
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40
    )

    styles = getSampleStyleSheet()

    # Hỗ trợ font tiếng Việt nếu tìm thấy DejaVu
    font_paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/dejavu/DejaVuSans.ttf",
        "C:/Windows/Fonts/arial.ttf"
    ]

    font_name = "Helvetica"

    for path in font_paths:
        if os.path.exists(path):
            pdfmetrics.registerFont(
                TTFont("VietnamFont", path)
            )
            font_name = "VietnamFont"
            break

    title_style = ParagraphStyle(
        "VietnamTitle",
        parent=styles["Title"],
        fontName=font_name,
        fontSize=20,
        textColor=colors.HexColor("#142B4A")
    )

    normal_style = ParagraphStyle(
        "VietnamNormal",
        parent=styles["Normal"],
        fontName=font_name,
        fontSize=10,
        leading=16
    )

    story = []

    story.append(
        Paragraph("BÁO GIÁ DỊCH VỤ", title_style)
    )

    story.append(Spacer(1, 20))

    story.append(
        Paragraph(
            f"<b>Đơn vị:</b> {data['company']}<br/>"
            f"<b>Khách hàng:</b> {data['customer']}<br/>"
            f"<b>Email:</b> {data['email']}<br/>"
            f"<b>Ngày báo giá:</b> {data['date']}<br/>"
            f"<b>Ngày hết hạn:</b> {data['expiry']}",
            normal_style
        )
    )

    story.append(Spacer(1, 20))

    table_data = [
        ["STT", "Hạng mục", "Số lượng", "Đơn giá", "Thành tiền"]
    ]

    for i, item in enumerate(data["items"], 1):
        table_data.append([
            str(i),
            item["name"],
            str(item["quantity"]),
            f"{item['price']:,.0f}",
            f"{item['total']:,.0f}"
        ])

    table = Table(
        table_data,
        colWidths=[35, 175, 55, 90, 100]
    )

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0),
         colors.HexColor("#142B4A")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5,
         colors.HexColor("#CBD5E1")),
        ("FONTNAME", (0, 0), (-1, -1), font_name),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("ALIGN", (2, 1), (-1, -1), "RIGHT"),
        ("PADDING", (0, 0), (-1, -1), 8),
    ]))

    story.append(table)
    story.append(Spacer(1, 20))

    story.append(
        Paragraph(
            f"<b>Tạm tính:</b> {data['subtotal']:,.0f} VNĐ<br/>"
            f"<b>VAT ({data['vat']}%):</b> "
            f"{data['vat_amount']:,.0f} VNĐ<br/>"
            f"<b>TỔNG THANH TOÁN:</b> "
            f"{data['grand_total']:,.0f} VNĐ",
            normal_style
        )
    )

    story.append(Spacer(1, 20))

    story.append(
        Paragraph(
            f"<b>Thông tin ngân hàng:</b> {data['bank']}<br/>"
            f"<b>Số tài khoản:</b> {data['account']}<br/>"
            f"<b>Chủ tài khoản:</b> {data['owner']}<br/>"
            f"<b>Ghi chú:</b> {data['note']}",
            normal_style
        )
    )

    doc.build(story)
    output.seek(0)

    return output.getvalue()


def create_invoice_word(data):
    doc = Document()

    title = doc.add_heading(
        "BÁO GIÁ DỊCH VỤ",
        0
    )
    title.alignment = 1

    doc.add_paragraph(
        f"Đơn vị: {data['company']}"
    )
    doc.add_paragraph(
        f"Khách hàng: {data['customer']}"
    )
    doc.add_paragraph(
        f"Email: {data['email']}"
    )
    doc.add_paragraph(
        f"Ngày báo giá: {data['date']}"
    )
    doc.add_paragraph(
        f"Ngày hết hạn: {data['expiry']}"
    )

    table = doc.add_table(
        rows=1,
        cols=5
    )
    table.style = "Table Grid"

    headers = [
        "STT",
        "Hạng mục",
        "Số lượng",
        "Đơn giá",
        "Thành tiền"
    ]

    for i, h in enumerate(headers):
        table.rows[0].cells[i].text = h

    for i, item in enumerate(data["items"], 1):
        cells = table.add_row().cells
        cells[0].text = str(i)
        cells[1].text = item["name"]
        cells[2].text = str(item["quantity"])
        cells[3].text = vnd(item["price"])
        cells[4].text = vnd(item["total"])

    doc.add_paragraph("")
    doc.add_paragraph(
        f"Tạm tính: {vnd(data['subtotal'])}"
    )
    doc.add_paragraph(
        f"VAT ({data['vat']}%): {vnd(data['vat_amount'])}"
    )

    total = doc.add_paragraph()
    total.add_run(
        f"TỔNG THANH TOÁN: {vnd(data['grand_total'])}"
    ).bold = True

    doc.add_heading("Thông tin thanh toán", level=2)
    doc.add_paragraph(f"Ngân hàng: {data['bank']}")
    doc.add_paragraph(f"Số tài khoản: {data['account']}")
    doc.add_paragraph(f"Chủ tài khoản: {data['owner']}")
    doc.add_paragraph(f"Ghi chú: {data['note']}")

    output = io.BytesIO()
    doc.save(output)
    output.seek(0)

    return output.getvalue()


# =========================================================
# 3. HEADER VÀ MENU
# =========================================================

st.sidebar.markdown("# 💰 FINANCE LIFE")
st.sidebar.caption("PERSONAL FINANCE TOOLKIT")
st.sidebar.divider()

menu = st.sidebar.radio(
    "DANH MỤC CÔNG CỤ",
    [
        "🏠 Tổng quan",
        "💻 Freelancer & Creator",
        "🧾 Dự trù thuế TNCN",
        "🏦 Chia dòng tiền",
        "📄 Báo giá & Invoice",
        "❤️ Chia tiền cặp đôi",
        "💍 Ngân sách gia đình",
        "🎯 Tích lũy mục tiêu"
    ]
)

st.sidebar.divider()
st.sidebar.caption("Finance Life © 2026")
st.sidebar.caption("Smart Money - Better Life")


# =========================================================
# 4. TRANG TỔNG QUAN
# =========================================================

if menu == "🏠 Tổng quan":

    st.markdown(
        '<div class="main-title">FINANCE LIFE 💰</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="sub-title">'
        'Quản lý tài chính thông minh dành cho Freelancer, '
        'Creator, cặp đôi và gia đình trẻ.'
        '</div>',
        unsafe_allow_html=True
    )

    st.image(
        "https://images.unsplash.com/photo-1460925895917-afdab827c52f?w=1400",
        use_container_width=True
    )

    st.markdown("## Khám phá các công cụ")

    cols = st.columns(3)

    cards = [
        ("💻 Freelancer", "Tính giá giờ, thuế và báo giá."),
        ("🏦 Cash Flow", "Phân bổ thu nhập thành các quỹ."),
        ("📄 Invoice", "Tạo báo giá chuyên nghiệp."),
        ("❤️ Fair Split", "Chia sẻ chi phí công bằng."),
        ("💍 Family Budget", "Dự trù chi phí gia đình."),
        ("🎯 Goal Saving", "Lập kế hoạch tích lũy chung.")
    ]

    for i, (title, description) in enumerate(cards):
        with cols[i % 3]:
            st.markdown(
                f"""
                <div class="metric-card" style="margin-bottom:15px">
                    <h3>{title}</h3>
                    <p style="color:#64748B">{description}</p>
                </div>
                """,
                unsafe_allow_html=True
            )

    st.info(
        "Chọn một công cụ ở thanh menu bên trái để bắt đầu."
    )


# =========================================================
# 5. FREELANCER RATE CALCULATOR
# =========================================================

elif menu == "💻 Freelancer & Creator":

    st.title("💻 Freelancer Rate Calculator")
    st.caption(
        "Tính mức giá tối thiểu để đảm bảo thu nhập và lợi nhuận."
    )

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Thông tin thu nhập")

        target_income = st.number_input(
            "Thu nhập mong muốn mỗi tháng (VNĐ)",
            min_value=0,
            value=20000000,
            step=1000000
        )

        yearly_days_off = st.number_input(
            "Số ngày nghỉ mỗi năm",
            min_value=0,
            max_value=365,
            value=30
        )

        working_hours = st.number_input(
            "Số giờ làm việc mỗi ngày",
            min_value=1,
            max_value=24,
            value=8
        )

    with col2:
        st.subheader("Chi phí hoạt động")

        monthly_cost = st.number_input(
            "Chi phí cố định mỗi tháng",
            min_value=0,
            value=3000000,
            step=500000
        )

        variable_cost = st.number_input(
            "Chi phí biến đổi mỗi tháng",
            min_value=0,
            value=1000000,
            step=500000
        )

        tax_rate = st.number_input(
            "Tỷ lệ thuế dự kiến (%)",
            min_value=0.0,
            max_value=100.0,
            value=10.0,
            step=1.0
        )

    if st.button(
        "TÍNH GIÁ DỊCH VỤ",
        type="primary",
        use_container_width=True
    ):

        working_days = max(
            1,
            365 - yearly_days_off - 104
        )

        monthly_working_days = working_days / 12

        total_monthly_cost = (
            target_income + monthly_cost + variable_cost
        )

        tax_multiplier = max(
            0.0001,
            1 - tax_rate / 100
        )

        required_revenue = (
            total_monthly_cost / tax_multiplier
        )

        daily_rate = (
            required_revenue / monthly_working_days
        )

        hourly_rate = (
            daily_rate / working_hours
        )

        st.divider()
        st.subheader("Kết quả tính toán")

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Giá tối thiểu / giờ",
            vnd(hourly_rate)
        )

        c2.metric(
            "Giá tối thiểu / ngày",
            vnd(daily_rate)
        )

        c3.metric(
            "Doanh thu cần đạt / tháng",
            vnd(required_revenue)
        )

        st.success(
            f"Bạn nên báo giá tối thiểu "
            f"{vnd(hourly_rate)} mỗi giờ."
        )

        df = pd.DataFrame({
            "Chỉ tiêu": [
                "Thu nhập mong muốn",
                "Chi phí cố định",
                "Chi phí biến đổi",
                "Doanh thu cần đạt",
                "Giá tối thiểu mỗi ngày",
                "Giá tối thiểu mỗi giờ"
            ],
            "Giá trị (VNĐ)": [
                target_income,
                monthly_cost,
                variable_cost,
                required_revenue,
                daily_rate,
                hourly_rate
            ]
        })

        st.download_button(
            "📥 Tải kết quả Excel",
            create_excel(df),
            "freelancer_rate.xlsx",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )


# =========================================================
# 6. DỰ TRÙ THUẾ TNCN FREELANCER
# =========================================================

elif menu == "🧾 Dự trù thuế TNCN":

    st.title("🧾 Freelancer Tax Estimator")

    st.warning(
        "Đây là công cụ ước tính tham khảo, không thay thế "
        "việc quyết toán thuế chính thức. Thuế thực tế phụ thuộc "
        "vào loại hợp đồng, tình trạng cư trú, nguồn thu nhập "
        "và quy định áp dụng tại kỳ tính thuế."
    )

    st.subheader("1. Thông tin cá nhân")

    col1, col2 = st.columns(2)

    with col1:
        dependents = st.number_input(
            "Số người phụ thuộc",
            min_value=0,
            value=0
        )

        insurance = st.number_input(
            "Bảo hiểm được tính giảm trừ mỗi tháng (VNĐ)",
            min_value=0,
            value=0,
            step=100000
        )

    with col2:
        personal_deduction = st.number_input(
            "Giảm trừ bản thân mỗi tháng (VNĐ)",
            min_value=0,
            value=11000000,
            step=500000
        )

        dependent_deduction = st.number_input(
            "Giảm trừ mỗi người phụ thuộc/tháng (VNĐ)",
            min_value=0,
            value=4400000,
            step=100000
        )

    st.subheader("2. Doanh thu hợp đồng")

    default_contracts = pd.DataFrame({
        "Tên hợp đồng": ["Dự án thiết kế", "Dự án Marketing"],
        "Doanh thu (VNĐ)": [15000000, 10000000],
        "Khấu trừ 10% tại nguồn": [True, True]
    })

    contracts = st.data_editor(
        default_contracts,
        num_rows="dynamic",
        use_container_width=True,
        key="tax_contracts"
    )

    annual_income = pd.to_numeric(
        contracts["Doanh thu (VNĐ)"],
        errors="coerce"
    ).fillna(0).sum()

    withholding = 0

    for _, row in contracts.iterrows():
        amount = pd.to_numeric(
            row["Doanh thu (VNĐ)"],
            errors="coerce"
        )

        if pd.isna(amount):
            amount = 0

        if (
            bool(row["Khấu trừ 10% tại nguồn"])
            and amount >= 2000000
        ):
            withholding += amount * 0.10

    st.subheader("3. Ước tính thuế quyết toán")

    col1, col2 = st.columns(2)

    with col1:
        other_income = st.number_input(
            "Thu nhập chịu thuế khác trong năm (VNĐ)",
            min_value=0,
            value=0,
            step=1000000
        )

        deductible_expenses = st.number_input(
            "Chi phí được phép khấu trừ trong năm (VNĐ)",
            min_value=0,
            value=0,
            step=1000000
        )

    with col2:
        effective_tax_rate = st.number_input(
            "Thuế suất ước tính trên thu nhập tính thuế (%)",
            min_value=0.0,
            max_value=100.0,
            value=10.0,
            step=0.5
        )

        other_withholding = st.number_input(
            "Thuế đã khấu trừ từ nguồn thu khác (VNĐ)",
            min_value=0,
            value=0,
            step=100000
        )

    if st.button(
        "ƯỚC TÍNH THUẾ",
        type="primary",
        use_container_width=True
    ):

        annual_deductions = (
            personal_deduction * 12
            + dependent_deduction * dependents * 12
            + insurance * 12
        )

        taxable_income = max(
            0,
            annual_income
            + other_income
            - deductible_expenses
            - annual_deductions
        )

        estimated_tax = (
            taxable_income * effective_tax_rate / 100
        )

        total_withholding = (
            withholding + other_withholding
        )

        difference = (
            total_withholding - estimated_tax
        )

        a, b, c = st.columns(3)

        a.metric(
            "Tổng doanh thu",
            vnd(annual_income + other_income)
        )

        b.metric(
            "Thuế ước tính",
            vnd(estimated_tax)
        )

        c.metric(
            "Đã khấu trừ",
            vnd(total_withholding)
        )

        st.divider()

        if difference > 0:
            st.success(
                f"Thuế đã khấu trừ cao hơn mức ước tính "
                f"{vnd(difference)}. Có thể phát sinh khoản "
                f"được hoàn hoặc bù trừ nếu đáp ứng điều kiện."
            )
        elif difference < 0:
            st.error(
                f"Bạn có thể cần nộp thêm khoảng "
                f"{vnd(abs(difference))}."
            )
        else:
            st.info("Số thuế ước tính bằng số đã khấu trừ.")

        st.caption(
            "Lưu ý: Không mặc định mọi khoản thu nhập Freelancer "
            "đều được áp dụng cùng một mức thuế hoặc cùng cơ chế "
            "giảm trừ. Cần xác định đúng bản chất thu nhập trước "
            "khi quyết toán."
        )


# =========================================================
# 7. CASH FLOW - CHIA DÒNG TIỀN
# =========================================================

elif menu == "🏦 Chia dòng tiền":

    st.title("🏦 Cash Flow Allocation")
    st.caption(
        "Phân bổ tiền nhận được thành các quỹ tài chính."
    )

    amount = st.number_input(
        "Số tiền vừa nhận được (VNĐ)",
        min_value=0,
        value=35000000,
        step=1000000
    )

    st.subheader("Thiết lập tỷ lệ các quỹ")

    c1, c2 = st.columns(2)

    with c1:
        tax = st.slider(
            "Quỹ nộp thuế (%)",
            0, 100, 10
        )

        emergency = st.slider(
            "Quỹ dự phòng tháng thấp điểm (%)",
            0, 100, 20
        )

    with c2:
        living = st.slider(
            "Quỹ sinh hoạt (%)",
            0, 100, 50
        )

        reinvest = st.slider(
            "Quỹ tái đầu tư (%)",
            0, 100, 20
        )

    total_percent = tax + emergency + living + reinvest

    st.metric(
        "Tổng tỷ lệ phân bổ",
        f"{total_percent}%"
    )

    if total_percent == 100:

        funds = {
            "Quỹ nộp thuế": amount * tax / 100,
            "Quỹ dự phòng": amount * emergency / 100,
            "Quỹ sinh hoạt": amount * living / 100,
            "Quỹ tái đầu tư": amount * reinvest / 100
        }

        st.divider()
        st.subheader("Kết quả phân bổ")

        cols = st.columns(4)

        for i, (name, value) in enumerate(funds.items()):
            cols[i].metric(
                name,
                vnd(value)
            )

        chart_df = pd.DataFrame({
            "Quỹ": list(funds.keys()),
            "Số tiền": list(funds.values())
        })

        st.bar_chart(
            chart_df.set_index("Quỹ")
        )

        st.download_button(
            "📥 Xuất kế hoạch phân bổ Excel",
            create_excel(chart_df),
            "cash_flow.xlsx",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

    else:
        st.error(
            f"Tổng tỷ lệ đang là {total_percent}%. "
            "Hãy điều chỉnh để tổng bằng 100%."
        )


# =========================================================
# 8. QUOTE / INVOICE GENERATOR
# =========================================================

elif menu == "📄 Báo giá & Invoice":

    st.title("📄 Quote & Invoice Generator")
    st.caption(
        "Tạo báo giá chuyên nghiệp cho khách hàng."
    )

    st.subheader("1. Thông tin người báo giá")

    col1, col2 = st.columns(2)

    with col1:
        company = st.text_input(
            "Tên Freelancer / Công ty",
            "Finance Life Studio"
        )

        customer = st.text_input(
            "Tên khách hàng",
            "Nguyễn Văn A"
        )

        email = st.text_input(
            "Email khách hàng",
            "customer@gmail.com"
        )

    with col2:
        quote_date = st.date_input(
            "Ngày báo giá",
            value=date.today()
        )

        expiry_date = st.date_input(
            "Ngày hết hạn báo giá",
            value=date.today() + timedelta(days=15)
        )

        vat = st.number_input(
            "Thuế VAT (%)",
            min_value=0.0,
            max_value=100.0,
            value=8.0,
            step=1.0
        )

    st.subheader("2. Danh sách dịch vụ")

    default_items = pd.DataFrame({
        "Hạng mục": [
            "Thiết kế website",
            "Thiết kế giao diện"
        ],
        "Số lượng": [1, 1],
        "Đơn giá": [10000000, 3000000]
    })

    items_df = st.data_editor(
        default_items,
        num_rows="dynamic",
        use_container_width=True,
        key="invoice_items"
    )

    subtotal = 0
    invoice_items = []

    for _, row in items_df.iterrows():

        name = str(row["Hạng mục"])

        try:
            quantity = float(row["Số lượng"])
            price = float(row["Đơn giá"])
        except (ValueError, TypeError):
            continue

        if not name.strip() or quantity <= 0 or price < 0:
            continue

        total = quantity * price
        subtotal += total

        invoice_items.append({
            "name": name,
            "quantity": quantity,
            "price": price,
            "total": total
        })

    vat_amount = subtotal * vat / 100
    grand_total = subtotal + vat_amount

    st.divider()
    st.subheader("3. Tổng giá trị báo giá")

    c1, c2, c3 = st.columns(3)

    c1.metric("Tạm tính", vnd(subtotal))
    c2.metric("VAT", vnd(vat_amount))
    c3.metric("Tổng thanh toán", vnd(grand_total))

    st.subheader("4. Thông tin chuyển khoản")

    col1, col2 = st.columns(2)

    with col1:
        bank = st.text_input(
            "Ngân hàng",
            "Vietcombank"
        )

        account = st.text_input(
            "Số tài khoản",
            "0123456789"
        )

    with col2:
        owner = st.text_input(
            "Chủ tài khoản",
            "NGUYEN VAN A"
        )

        note = st.text_input(
            "Ghi chú",
            "Thanh toán theo báo giá"
        )

    if invoice_items:

        invoice_data = {
            "company": company,
            "customer": customer,
            "email": email,
            "date": quote_date.strftime("%d/%m/%Y"),
            "expiry": expiry_date.strftime("%d/%m/%Y"),
            "items": invoice_items,
            "subtotal": subtotal,
            "vat": vat,
            "vat_amount": vat_amount,
            "grand_total": grand_total,
            "bank": bank,
            "account": account,
            "owner": owner,
            "note": note
        }

        st.divider()

        col1, col2 = st.columns(2)

        with col1:
            st.download_button(
                "📥 XUẤT FILE PDF",
                data=create_invoice_pdf(invoice_data),
                file_name="Bao_gia_Finance_Life.pdf",
                mime="application/pdf",
                use_container_width=True
            )

        with col2:
            st.download_button(
                "📥 XUẤT FILE WORD",
                data=create_invoice_word(invoice_data),
                file_name="Bao_gia_Finance_Life.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                use_container_width=True
            )

    else:
        st.info("Vui lòng nhập ít nhất một hạng mục hợp lệ.")


# =========================================================
# 9. FAIR SPLIT - CHIA TIỀN CẶP ĐÔI
# =========================================================

elif menu == "❤️ Chia tiền cặp đôi":

    st.title("❤️ Fair Split Calculator")
    st.caption(
        "Chia chi phí sinh hoạt dựa trên tỷ lệ thu nhập."
    )

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Người thứ nhất")

        income1 = st.number_input(
            "Thu nhập hàng tháng (VNĐ)",
            min_value=0,
            value=20000000,
            step=1000000,
            key="income1"
        )

    with col2:
        st.subheader("Người thứ hai")

        income2 = st.number_input(
            "Thu nhập hàng tháng (VNĐ)",
            min_value=0,
            value=10000000,
            step=1000000,
            key="income2"
        )

    st.subheader("Các khoản chi chung")

    default_expenses = pd.DataFrame({
        "Khoản chi": [
            "Tiền thuê nhà",
            "Điện nước",
            "Ăn uống",
            "Đi lại",
            "Giải trí"
        ],
        "Số tiền (VNĐ)": [
            8000000,
            1000000,
            5000000,
            1000000,
            2000000
        ]
    })

    expenses = st.data_editor(
        default_expenses,
        num_rows="dynamic",
        use_container_width=True,
        key="split_expenses"
    )

    total_expense = pd.to_numeric(
        expenses["Số tiền (VNĐ)"],
        errors="coerce"
    ).fillna(0).sum()

    total_income = income1 + income2

    st.divider()

    if total_income > 0:

        ratio1 = income1 / total_income
        ratio2 = income2 / total_income

        pay1 = total_expense * ratio1
        pay2 = total_expense * ratio2

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Tổng chi phí chung",
            vnd(total_expense)
        )

        c2.metric(
            "Người thứ nhất đóng",
            vnd(pay1)
        )

        c3.metric(
            "Người thứ hai đóng",
            vnd(pay2)
        )

        st.subheader("Tỷ lệ đóng góp")

        chart_df = pd.DataFrame({
            "Người": ["Người thứ nhất", "Người thứ hai"],
            "Tỷ lệ": [ratio1 * 100, ratio2 * 100]
        })

        st.bar_chart(
            chart_df.set_index("Người")
        )

        result_df = pd.DataFrame({
            "Khoản chi": expenses["Khoản chi"],
            "Tổng chi phí": pd.to_numeric(
                expenses["Số tiền (VNĐ)"],
                errors="coerce"
            ).fillna(0),
        })

        result_df["Người thứ nhất"] = (
            result_df["Tổng chi phí"] * ratio1
        )

        result_df["Người thứ hai"] = (
            result_df["Tổng chi phí"] * ratio2
        )

        st.subheader("Chi tiết phân chia")

        st.dataframe(
            result_df.style.format({
                "Tổng chi phí": "{:,.0f}",
                "Người thứ nhất": "{:,.0f}",
                "Người thứ hai": "{:,.0f}"
            }),
            use_container_width=True
        )

        st.download_button(
            "📥 Tải bảng chia tiền Excel",
            create_excel(result_df),
            "fair_split.xlsx",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

    else:
        st.warning(
            "Vui lòng nhập thu nhập của ít nhất một người."
        )


# =========================================================
# 10. WEDDING / BABY BUDGET
# =========================================================

elif menu == "💍 Ngân sách gia đình":

    st.title("💍 Wedding & Baby Budget Planner")

    budget_type = st.radio(
        "Bạn muốn lập kế hoạch cho:",
        ["Đám cưới", "Sinh con"],
        horizontal=True
    )

    if budget_type == "Đám cưới":

        default_budget = pd.DataFrame({
            "Hạng mục": [
                "Đặt tiệc",
                "Trang trí",
                "Chụp ảnh cưới",
                "Trang phục",
                "Nhẫn cưới",
                "Thiệp cưới",
                "Makeup",
                "Di chuyển",
                "Chi phí phát sinh",
                "Quỹ dự phòng"
            ],
            "Ngân sách (VNĐ)": [
                80000000,
                10000000,
                12000000,
                8000000,
                15000000,
                3000000,
                3000000,
                2000000,
                5000000,
                10000000
            ]
        })

    else:

        default_budget = pd.DataFrame({
            "Hạng mục": [
                "Khám thai",
                "Siêu âm và xét nghiệm",
                "Chi phí sinh thường",
                "Dự phòng sinh mổ",
                "Đồ sơ sinh",
                "Xe đẩy và nôi",
                "Sữa và bỉm",
                "Tiêm chủng",
                "Chi phí chăm sóc mẹ",
                "Quỹ dự phòng"
            ],
            "Ngân sách (VNĐ)": [
                5000000,
                5000000,
                15000000,
                25000000,
                8000000,
                7000000,
                10000000,
                5000000,
                5000000,
                10000000
            ]
        })

    st.info(
        "Bạn có thể chỉnh sửa trực tiếp từng khoản chi "
        "hoặc thêm các hạng mục mới."
    )

    budget_df = st.data_editor(
        default_budget,
        num_rows="dynamic",
        use_container_width=True,
        key=f"budget_{budget_type}"
    )

    budget_df["Ngân sách (VNĐ)"] = pd.to_numeric(
        budget_df["Ngân sách (VNĐ)"],
        errors="coerce"
    ).fillna(0).clip(lower=0)

    total_budget = budget_df["Ngân sách (VNĐ)"].sum()

    st.divider()

    c1, c2 = st.columns(2)

    c1.metric(
        "Tổng ngân sách dự kiến",
        vnd(total_budget)
    )

    c2.metric(
        "Số hạng mục",
        len(budget_df)
    )

    st.subheader("Biểu đồ tỷ trọng chi phí")

    chart_data = budget_df[
        budget_df["Ngân sách (VNĐ)"] > 0
    ].set_index("Hạng mục")

    st.bar_chart(
        chart_data["Ngân sách (VNĐ)"]
    )

    if total_budget > 0:
        budget_df["Tỷ trọng (%)"] = (
            budget_df["Ngân sách (VNĐ)"]
            / total_budget * 100
        )

    st.subheader("Bảng ngân sách chi tiết")

    st.dataframe(
        budget_df.style.format({
            "Ngân sách (VNĐ)": "{:,.0f}",
            "Tỷ trọng (%)": "{:.2f}%"
        }),
        use_container_width=True
    )

    st.download_button(
        "📥 TẢI NGÂN SÁCH EXCEL",
        create_excel(
            budget_df,
            sheet_name="Family Budget"
        ),
        f"{budget_type}_budget.xlsx",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True
    )


# =========================================================
# 11. GOAL SAVING - TÍCH LŨY MỤC TIÊU CHUNG
# =========================================================

elif menu == "🎯 Tích lũy mục tiêu":

    st.title("🎯 Joint Saving Goal")
    st.caption(
        "Lập kế hoạch tiết kiệm cho mục tiêu chung."
    )

    col1, col2 = st.columns(2)

    with col1:

        goal_name = st.selectbox(
            "Mục tiêu tài chính",
            [
                "Sinh con",
                "Mua xe",
                "Mua nhà",
                "Du lịch",
                "Quỹ khẩn cấp",
                "Mục tiêu khác"
            ]
        )

        if goal_name == "Mục tiêu khác":
            goal_name = st.text_input(
                "Tên mục tiêu"
            )

        goal_amount = st.number_input(
            "Số tiền mục tiêu (VNĐ)",
            min_value=0,
            value=500000000,
            step=10000000
        )

        current_saving = st.number_input(
            "Số tiền hiện có (VNĐ)",
            min_value=0,
            value=50000000,
            step=1000000
        )

    with col2:

        months = st.number_input(
            "Thời gian tích lũy (tháng)",
            min_value=1,
            max_value=600,
            value=36
        )

        monthly_interest = st.number_input(
            "Lãi suất tiết kiệm năm (%)",
            min_value=0.0,
            max_value=30.0,
            value=5.0,
            step=0.5
        )

        income1 = st.number_input(
            "Thu nhập người thứ nhất (VNĐ)",
            min_value=0,
            value=20000000,
            step=1000000,
            key="saving_income1"
        )

        income2 = st.number_input(
            "Thu nhập người thứ hai (VNĐ)",
            min_value=0,
            value=15000000,
            step=1000000,
            key="saving_income2"
        )

    if st.button(
        "TÍNH LỘ TRÌNH TÍCH LŨY",
        type="primary",
        use_container_width=True
    ):

        remaining = max(
            0,
            goal_amount - current_saving
        )

        monthly_rate = monthly_interest / 100 / 12

        # Không có lãi suất
        if monthly_rate == 0:

            monthly_no_interest = remaining / months

            monthly_with_interest = monthly_no_interest

            final_value = (
                current_saving
                + monthly_no_interest * months
            )

        else:

            factor = (
                (1 + monthly_rate) ** months - 1
            ) / monthly_rate

            # Tiền gửi đều cuối mỗi tháng
            monthly_with_interest = (
                remaining
                - current_saving * (
                    (1 + monthly_rate) ** months - 1
                )
            ) / factor

            monthly_with_interest = max(
                0,
                monthly_with_interest
            )

            monthly_no_interest = remaining / months

            final_value = (
                current_saving
                * (1 + monthly_rate) ** months
                + monthly_with_interest * factor
            )

        total_income = income1 + income2

        if total_income > 0:
            ratio1 = income1 / total_income
            ratio2 = income2 / total_income
        else:
            ratio1 = 0.5
            ratio2 = 0.5

        st.divider()

        st.subheader(
            f"Kế hoạch tích lũy: {goal_name}"
        )

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Mục tiêu",
            vnd(goal_amount)
        )

        c2.metric(
            "Số tiền còn thiếu",
            vnd(remaining)
        )

        c3.metric(
            "Thời gian",
            f"{months} tháng"
        )

        st.subheader("Hai kịch bản tích lũy")

        col1, col2 = st.columns(2)

        with col1:
            st.markdown("### Không tính lãi")
            st.metric(
                "Tổng tiết kiệm/tháng",
                vnd(monthly_no_interest)
            )

            st.caption(
                "Người thứ nhất: "
                + vnd(monthly_no_interest * ratio1)
            )

            st.caption(
                "Người thứ hai: "
                + vnd(monthly_no_interest * ratio2)
            )

        with col2:
            st.markdown("### Có gửi tiết kiệm")
            st.metric(
                "Tổng tiết kiệm/tháng",
                vnd(monthly_with_interest)
            )

            st.caption(
                "Người thứ nhất: "
                + vnd(monthly_with_interest * ratio1)
            )

            st.caption(
                "Người thứ hai: "
                + vnd(monthly_with_interest * ratio2)
            )

        st.success(
            f"Giá trị dự kiến sau {months} tháng: "
            f"{vnd(final_value)}"
        )

        # Tạo bảng tiến độ tích lũy
        balances = []
        balance = current_saving

        for month in range(1, int(months) + 1):

            balance = (
                balance * (1 + monthly_rate)
                + monthly_with_interest
            )

            balances.append({
                "Tháng": month,
                "Số dư dự kiến": balance
            })

        progress_df = pd.DataFrame(balances)

        st.subheader("Biểu đồ tiến độ tích lũy")

        st.line_chart(
            progress_df.set_index("Tháng")
        )

        st.download_button(
            "📥 TẢI LỘ TRÌNH EXCEL",
            create_excel(
                progress_df,
                "Saving Plan"
            ),
            "saving_plan.xlsx",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )


# =========================================================
# 12. FOOTER
# =========================================================

st.divider()

st.markdown(
    """
    <div style="text-align:center; color:#64748B; padding:15px">
        <b>FINANCE LIFE © 2026</b><br>
        Smart Money - Better Life<br>
        Personal Finance Toolkit
    </div>
    """,
    unsafe_allow_html=True
)
