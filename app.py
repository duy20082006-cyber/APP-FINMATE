
import io
from datetime import date, timedelta

import pandas as pd
import streamlit as st
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle


# =====================================================
# 1. CẤU HÌNH FINORA
# =====================================================

st.set_page_config(
    page_title="FINORA | Personal Finance",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Be Vietnam Pro', sans-serif;
}

.stApp {
    background: #F5F7FB;
}

section[data-testid="stSidebar"] {
    background: #142B4A;
}

section[data-testid="stSidebar"] * {
    color: white;
}

.finora-hero {
    padding: 28px 30px;
    border-radius: 18px;
    color: white;
    background: linear-gradient(120deg, #142B4A, #2563EB);
    margin-bottom: 22px;
}

.finora-hero h1 {
    color: white;
    font-size: 36px;
    font-weight: 800;
}

.finora-hero p {
    color: #DBEAFE;
}

div[data-testid="stMetric"] {
    background: white;
    border: 1px solid #E2E8F0;
    padding: 14px;
    border-radius: 12px;
}

.stButton button {
    border-radius: 9px;
    font-weight: 600;
}
</style>
""", unsafe_allow_html=True)


# =====================================================
# 2. HÀM HỖ TRỢ
# =====================================================

def vnd(value):
    return f"{float(value):,.0f} VNĐ".replace(",", ".")


def to_number(series):
    return pd.to_numeric(
        series, errors="coerce"
    ).fillna(0).clip(lower=0)


# =====================================================
# 3. XUẤT EXCEL
# =====================================================

def make_excel(df, sheet_name="FINORA"):

    buffer = io.BytesIO()

    with pd.ExcelWriter(
        buffer,
        engine="openpyxl"
    ) as writer:

        sheet = sheet_name[:31]

        df.to_excel(
            writer,
            index=False,
            sheet_name=sheet
        )

        ws = writer.sheets[sheet]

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
                horizontal="center",
                vertical="center"
            )

        for col in ws.columns:

            max_len = max(
                len(str(cell.value or ""))
                for cell in col
            )

            ws.column_dimensions[
                get_column_letter(col[0].column)
            ].width = min(max_len + 3, 40)

    buffer.seek(0)

    return buffer.getvalue()


# =====================================================
# 4. XUẤT PDF
# =====================================================

def make_pdf(quote):

    buffer = io.BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36
    )

    styles = getSampleStyleSheet()

    normal = ParagraphStyle(
        "FinoraNormal",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=9,
        leading=14
    )

    heading = ParagraphStyle(
        "FinoraHeading",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=19,
        textColor=colors.HexColor("#142B4A")
    )

    story = [
        Paragraph("FINORA", heading),
        Paragraph("BÁO GIÁ DỊCH VỤ", heading),
        Spacer(1, 16),

        Paragraph(
            f"<b>Đơn vị:</b> {quote['company']}<br/>"
            f"<b>Khách hàng:</b> {quote['customer']}<br/>"
            f"<b>Email:</b> {quote['email']}<br/>"
            f"<b>Ngày báo giá:</b> {quote['quote_date']}<br/>"
            f"<b>Hiệu lực đến:</b> {quote['expiry']}",
            normal
        ),

        Spacer(1, 16)
    ]

    rows = [
        ["STT", "Hạng mục", "SL", "Đơn giá", "Thành tiền"]
    ]

    for idx, item in enumerate(
        quote["items"], start=1
    ):

        safe_name = (
            item["name"]
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )

        rows.append([
            str(idx),
            Paragraph(safe_name, normal),
            str(item["quantity"]),
            f"{item['price']:,.0f}",
            f"{item['total']:,.0f}"
        ])

    table = Table(
        rows,
        colWidths=[30, 190, 35, 95, 105],
        repeatRows=1
    )

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0),
         colors.HexColor("#142B4A")),

        ("TEXTCOLOR", (0, 0), (-1, 0),
         colors.white),

        ("GRID", (0, 0), (-1, -1), 0.5,
         colors.HexColor("#CBD5E1")),

        ("FONTNAME", (0, 0), (-1, -1),
         "Helvetica"),

        ("FONTSIZE", (0, 0), (-1, -1), 8),

        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),

        ("PADDING", (0, 0), (-1, -1), 7)
    ]))

    story.extend([
        table,
        Spacer(1, 16),

        Paragraph(
            f"<b>Tạm tính:</b> "
            f"{quote['subtotal']:,.0f} VNĐ<br/>"
            f"<b>VAT ({quote['vat']}%):</b> "
            f"{quote['vat_amount']:,.0f} VNĐ<br/>"
            f"<b>TỔNG THANH TOÁN:</b> "
            f"{quote['grand_total']:,.0f} VNĐ",
            normal
        ),

        Spacer(1, 16),

        Paragraph(
            f"<b>Ngân hàng:</b> {quote['bank']}<br/>"
            f"<b>Số tài khoản:</b> {quote['account']}<br/>"
            f"<b>Chủ tài khoản:</b> {quote['owner']}<br/>"
            f"<b>Ghi chú:</b> {quote['note']}",
            normal
        )
    ])

    doc.build(story)

    buffer.seek(0)

    return buffer.getvalue()


# =====================================================
# 5. XUẤT WORD
# =====================================================

def make_word(quote):

    doc = Document()

    title = doc.add_heading("FINORA", 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    subtitle = doc.add_heading(
        "BÁO GIÁ DỊCH VỤ", 1
    )
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER

    info = [
        f"Đơn vị: {quote['company']}",
        f"Khách hàng: {quote['customer']}",
        f"Email: {quote['email']}",
        f"Ngày báo giá: {quote['quote_date']}",
        f"Hiệu lực đến: {quote['expiry']}"
    ]

    for line in info:
        doc.add_paragraph(line)

    table = doc.add_table(
        rows=1,
        cols=5
    )

    table.style = "Table Grid"

    headers = [
        "STT",
        "Hạng mục",
        "SL",
        "Đơn giá",
        "Thành tiền"
    ]

    for i, label in enumerate(headers):
        table.rows[0].cells[i].text = label

    for idx, item in enumerate(
        quote["items"], start=1
    ):

        cells = table.add_row().cells

        cells[0].text = str(idx)
        cells[1].text = item["name"]
        cells[2].text = str(item["quantity"])
        cells[3].text = vnd(item["price"])
        cells[4].text = vnd(item["total"])

    doc.add_paragraph(
        f"Tạm tính: {vnd(quote['subtotal'])}"
    )

    doc.add_paragraph(
        f"VAT: {vnd(quote['vat_amount'])}"
    )

    p = doc.add_paragraph()

    p.add_run(
        f"TỔNG THANH TOÁN: "
        f"{vnd(quote['grand_total'])}"
    ).bold = True

    doc.add_heading(
        "Thông tin thanh toán",
        level=2
    )

    doc.add_paragraph(
        f"Ngân hàng: {quote['bank']}"
    )

    doc.add_paragraph(
        f"Số tài khoản: {quote['account']}"
    )

    doc.add_paragraph(
        f"Chủ tài khoản: {quote['owner']}"
    )

    doc.add_paragraph(
        f"Ghi chú: {quote['note']}"
    )

    buffer = io.BytesIO()

    doc.save(buffer)

    buffer.seek(0)

    return buffer.getvalue()


# =====================================================
# 6. MENU ĐIỀU HƯỚNG
# =====================================================

st.sidebar.markdown("# 💰 FINORA")

st.sidebar.caption(
    "PERSONAL FINANCE TOOLKIT"
)

st.sidebar.divider()

page = st.sidebar.radio(
    "DANH MỤC",
    [
        "🏠 Tổng quan",
        "💻 Freelancer Rate",
        "🧾 Thuế TNCN",
        "🏦 Chia dòng tiền",
        "📄 Báo giá & Invoice",
        "❤️ Chia tiền cặp đôi",
        "💍 Ngân sách gia đình",
        "🎯 Tích lũy mục tiêu"
    ]
)

st.sidebar.divider()

st.sidebar.caption(
    "Smart Money - Better Living"
)


# =====================================================
# 7. TRANG TỔNG QUAN
# =====================================================

if page == "🏠 Tổng quan":

    st.markdown("""
    <div class="finora-hero">
        <h1>FINORA 💰</h1>
        <p><b>Personal & Lifestyle Finance Platform</b></p>
        <p>Quản lý tài chính thông minh dành cho Freelancer,
        Creator, cặp đôi và gia đình trẻ.</p>
    </div>
    """, unsafe_allow_html=True)

    st.subheader("Bộ công cụ tài chính")

    features = [
        ("💻 Freelancer Rate",
         "Tính giá giờ, giá ngày và doanh thu mục tiêu."),

        ("🧾 Thuế TNCN",
         "Ước tính thuế và khoản đã khấu trừ."),

        ("🏦 Chia dòng tiền",
         "Phân bổ thu nhập thành các quỹ."),

        ("📄 Báo giá & Invoice",
         "Tạo và tải báo giá PDF/Word."),

        ("❤️ Chia tiền cặp đôi",
         "Chia chi phí theo tỷ lệ thu nhập."),

        ("💍 Ngân sách gia đình",
         "Dự trù đám cưới và sinh con."),

        ("🎯 Tích lũy mục tiêu",
         "Lập kế hoạch tiết kiệm chung.")
    ]

    cols = st.columns(3)

    for i, (name, desc) in enumerate(features):

        with cols[i % 3]:

            st.info(
                f"**{name}**\n\n{desc}"
            )


# =====================================================
# 8. FREELANCER RATE CALCULATOR
# =====================================================

elif page == "💻 Freelancer Rate":

    st.title("💻 Freelancer Rate Calculator")

    left, right = st.columns(2)

    with left:

        target_income = st.number_input(
            "Thu nhập mong muốn/tháng (VNĐ)",
            min_value=0,
            value=20000000,
            step=1000000
        )

        days_off = st.number_input(
            "Số ngày nghỉ/năm",
            min_value=0,
            max_value=365,
            value=30
        )

        hours_per_day = st.number_input(
            "Số giờ làm việc/ngày",
            min_value=1,
            max_value=24,
            value=8
        )

    with right:

        fixed_cost = st.number_input(
            "Chi phí cố định/tháng (VNĐ)",
            min_value=0,
            value=3000000,
            step=500000
        )

        variable_cost = st.number_input(
            "Chi phí biến đổi/tháng (VNĐ)",
            min_value=0,
            value=1000000,
            step=500000
        )

        tax_rate = st.number_input(
            "Tỷ lệ thuế dự kiến (%)",
            min_value=0.0,
            max_value=99.0,
            value=10.0
        )

    if st.button(
        "TÍNH GIÁ DỊCH VỤ",
        type="primary"
    ):

        annual_work_days = max(
            1,
            365 - 104 - days_off
        )

        monthly_work_days = (
            annual_work_days / 12
        )

        monthly_revenue = (
            target_income + fixed_cost + variable_cost
        ) / (1 - tax_rate / 100)

        daily_rate = (
            monthly_revenue / monthly_work_days
        )

        hourly_rate = (
            daily_rate / hours_per_day
        )

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Giá tối thiểu/giờ",
            vnd(hourly_rate)
        )

        c2.metric(
            "Giá tối thiểu/ngày",
            vnd(daily_rate)
        )

        c3.metric(
            "Doanh thu cần đạt/tháng",
            vnd(monthly_revenue)
        )

        result = pd.DataFrame({
            "Chỉ tiêu": [
                "Thu nhập mong muốn",
                "Chi phí cố định",
                "Chi phí biến đổi",
                "Doanh thu cần đạt",
                "Giá/ngày",
                "Giá/giờ"
            ],

            "Giá trị (VNĐ)": [
                target_income,
                fixed_cost,
                variable_cost,
                monthly_revenue,
                daily_rate,
                hourly_rate
            ]
        })

        st.download_button(
            "📥 Tải kết quả Excel",
            make_excel(result),
            "freelancer_rate.xlsx"
        )


# =====================================================
# 9. DỰ TRÙ THUẾ TNCN
# =====================================================

elif page == "🧾 Thuế TNCN":

    st.title("🧾 Freelancer Tax Estimator")

    st.warning(
        "Đây là công cụ mô phỏng tham khảo, không thay thế "
        "quyết toán thuế chính thức. Cần xác định loại thu nhập "
        "và quy định áp dụng cho từng trường hợp."
    )

    c1, c2 = st.columns(2)

    with c1:

        dependents = st.number_input(
            "Số người phụ thuộc",
            min_value=0,
            value=0
        )

        personal_deduction = st.number_input(
            "Giảm trừ bản thân/tháng (VNĐ)",
            min_value=0,
            value=11000000
        )

    with c2:

        dependent_deduction = st.number_input(
            "Giảm trừ mỗi người phụ thuộc/tháng (VNĐ)",
            min_value=0,
            value=4400000
        )

        insurance = st.number_input(
            "Bảo hiểm được giảm trừ/tháng (VNĐ)",
            min_value=0,
            value=0
        )

    st.subheader("Doanh thu hợp đồng")

    contracts = st.data_editor(
        pd.DataFrame({
            "Hợp đồng": ["Dự án 1", "Dự án 2"],
            "Doanh thu (VNĐ)": [15000000, 10000000],
            "Khấu trừ 10%": [True, True]
        }),
        num_rows="dynamic",
        use_container_width=True,
        key="tax_contracts"
    )

    other_income = st.number_input(
        "Thu nhập chịu thuế khác trong năm (VNĐ)",
        min_value=0,
        value=0
    )

    other_tax_paid = st.number_input(
        "Thuế đã khấu trừ từ nguồn khác (VNĐ)",
        min_value=0,
        value=0
    )

    estimated_rate = st.number_input(
        "Thuế suất giả định để mô phỏng (%)",
        min_value=0.0,
        max_value=100.0,
        value=10.0
    )

    if st.button("ƯỚC TÍNH THUẾ", type="primary"):

        amounts = to_number(
            contracts["Doanh thu (VNĐ)"]
        )

        annual_revenue = float(amounts.sum())

        withheld = 0.0

        for amount, is_withheld in zip(
            amounts.tolist(),
            contracts["Khấu trừ 10%"].tolist()
        ):

            if bool(is_withheld) and amount >= 2000000:

                withheld += amount * 0.10

        deductions = (
            personal_deduction
            + dependent_deduction * dependents
            + insurance
        ) * 12

        taxable_income = max(
            0,
            annual_revenue + other_income - deductions
        )

        estimated_tax = (
            taxable_income * estimated_rate / 100
        )

        total_paid = withheld + other_tax_paid

        difference = total_paid - estimated_tax

        a, b, c = st.columns(3)

        a.metric(
            "Doanh thu hợp đồng",
            vnd(annual_revenue)
        )

        b.metric(
            "Thuế ước tính",
            vnd(estimated_tax)
        )

        c.metric(
            "Đã khấu trừ",
            vnd(total_paid)
        )

        if difference > 0:

            st.success(
                f"Khoản đã khấu trừ cao hơn ước tính: "
                f"{vnd(difference)}. Việc hoàn/bù trừ "
                f"phụ thuộc điều kiện pháp luật."
            )

        elif difference < 0:

            st.error(
                f"Khoản chênh lệch có thể cần nộp thêm: "
                f"{vnd(-difference)}."
            )

        else:

            st.info(
                "Số đã khấu trừ bằng số thuế mô phỏng."
            )


# =====================================================
# 10. CHIA DÒNG TIỀN
# =====================================================

elif page == "🏦 Chia dòng tiền":

    st.title("🏦 Cash Flow Allocation")

    amount = st.number_input(
        "Số tiền vừa nhận (VNĐ)",
        min_value=0,
        value=35000000,
        step=1000000
    )

    c1, c2 = st.columns(2)

    with c1:

        tax_pct = st.slider(
            "Quỹ thuế (%)",
            0, 100, 10
        )

        reserve_pct = st.slider(
            "Quỹ dự phòng (%)",
            0, 100, 20
        )

    with c2:

        living_pct = st.slider(
            "Quỹ sinh hoạt (%)",
            0, 100, 50
        )

        reinvest_pct = st.slider(
            "Quỹ tái đầu tư (%)",
            0, 100, 20
        )

    total_pct = (
        tax_pct + reserve_pct + living_pct + reinvest_pct
    )

    st.metric(
        "Tổng tỷ lệ phân bổ",
        f"{total_pct}%"
    )

    if total_pct == 100:

        allocation = {
            "Quỹ thuế": amount * tax_pct / 100,
            "Quỹ dự phòng": amount * reserve_pct / 100,
            "Quỹ sinh hoạt": amount * living_pct / 100,
            "Quỹ tái đầu tư": amount * reinvest_pct / 100
        }

        cols = st.columns(4)

        for i, (label, value) in enumerate(
            allocation.items()
        ):

            cols[i].metric(
                label,
                vnd(value)
            )

        df = pd.DataFrame({
            "Quỹ": list(allocation.keys()),
            "Số tiền (VNĐ)": list(allocation.values())
        })

        st.bar_chart(
            df.set_index("Quỹ")
        )

        st.download_button(
            "📥 Tải bảng phân bổ Excel",
            make_excel(df),
            "cash_flow.xlsx"
        )

    else:

        st.error(
            "Tổng tỷ lệ phải bằng 100% mới có thể phân bổ."
        )


# =====================================================
# 11. BÁO GIÁ & INVOICE
# =====================================================

elif page == "📄 Báo giá & Invoice":

    st.title("📄 Quote & Invoice Generator")

    c1, c2 = st.columns(2)

    with c1:

        company = st.text_input(
            "Tên Freelancer/Công ty",
            "FINORA STUDIO"
        )

        customer = st.text_input(
            "Tên khách hàng",
            "Nguyễn Văn A"
        )

        email = st.text_input(
            "Email khách hàng",
            ""
        )

    with c2:

        quote_date = st.date_input(
            "Ngày báo giá",
            date.today()
        )

        expiry = st.date_input(
            "Ngày hết hạn",
            date.today() + timedelta(days=15)
        )

        vat = st.number_input(
            "VAT giả định (%)",
            min_value=0.0,
            max_value=100.0,
            value=8.0
        )

    st.subheader("Danh sách dịch vụ")

    items_df = st.data_editor(
        pd.DataFrame({
            "Hạng mục": [
                "Thiết kế website",
                "Thiết kế giao diện"
            ],

            "Số lượng": [1, 1],

            "Đơn giá (VNĐ)": [
                10000000,
                3000000
            ]
        }),

        num_rows="dynamic",
        use_container_width=True,
        key="invoice_items"
    )

    invoice_items = []
    subtotal = 0.0

    for _, row in items_df.iterrows():

        try:

            name = str(row["Hạng mục"]).strip()

            quantity = float(row["Số lượng"])

            price = float(row["Đơn giá (VNĐ)"])

            if name and quantity > 0 and price >= 0:

                line_total = quantity * price

                subtotal += line_total

                invoice_items.append({
                    "name": name,
                    "quantity": quantity,
                    "price": price,
                    "total": line_total
                })

        except (ValueError, TypeError):
            continue

    vat_amount = subtotal * vat / 100

    grand_total = subtotal + vat_amount

    a, b, c = st.columns(3)

    a.metric("Tạm tính", vnd(subtotal))

    b.metric("VAT", vnd(vat_amount))

    c.metric("Tổng thanh toán", vnd(grand_total))

    st.subheader("Thông tin thanh toán")

    c1, c2 = st.columns(2)

    with c1:

        bank = st.text_input(
            "Ngân hàng",
            "Vietcombank"
        )

        account = st.text_input(
            "Số tài khoản",
            ""
        )

    with c2:

        owner = st.text_input(
            "Chủ tài khoản",
            ""
        )

        note = st.text_input(
            "Ghi chú",
            "Thanh toán theo báo giá"
        )

    if invoice_items:

        quote = {
            "company": company,
            "customer": customer,
            "email": email,

            "quote_date": quote_date.strftime("%d/%m/%Y"),

            "expiry": expiry.strftime("%d/%m/%Y"),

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

        p1, p2 = st.columns(2)

        with p1:

            st.download_button(
                "📥 TẢI BÁO GIÁ PDF",
                make_pdf(quote),
                "FINORA_Bao_gia.pdf",
                "application/pdf",
                use_container_width=True
            )

        with p2:

            st.download_button(
                "📥 TẢI BÁO GIÁ WORD",
                make_word(quote),
                "FINORA_Bao_gia.docx",
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                use_container_width=True
            )

    else:

        st.info(
            "Vui lòng nhập ít nhất một hạng mục hợp lệ."
        )


# =====================================================
# 12. CHIA TIỀN CẶP ĐÔI
# =====================================================

elif page == "❤️ Chia tiền cặp đôi":

    st.title("❤️ Fair Split Calculator")

    c1, c2 = st.columns(2)

    with c1:

        income1 = st.number_input(
            "Thu nhập người thứ nhất (VNĐ)",
            min_value=0,
            value=20000000,
            step=1000000
        )

    with c2:

        income2 = st.number_input(
            "Thu nhập người thứ hai (VNĐ)",
            min_value=0,
            value=10000000,
            step=1000000
        )

    expense_df = st.data_editor(
        pd.DataFrame({
            "Khoản chi": [
                "Tiền nhà",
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
        }),

        num_rows="dynamic",
        use_container_width=True,
        key="couple_expenses"
    )

    expense_df["Số tiền (VNĐ)"] = to_number(
        expense_df["Số tiền (VNĐ)"]
    )

    total_expense = float(
        expense_df["Số tiền (VNĐ)"].sum()
    )

    total_income = income1 + income2

    if total_income > 0:

        ratio1 = income1 / total_income

        ratio2 = income2 / total_income

        result = expense_df.copy()

        result["Người thứ nhất"] = (
            result["Số tiền (VNĐ)"] * ratio1
        )

        result["Người thứ hai"] = (
            result["Số tiền (VNĐ)"] * ratio2
        )

        a, b, c = st.columns(3)

        a.metric(
            "Tổng chi phí chung",
            vnd(total_expense)
        )

        b.metric(
            "Người thứ nhất đóng",
            vnd(total_expense * ratio1)
        )

        c.metric(
            "Người thứ hai đóng",
            vnd(total_expense * ratio2)
        )

        st.bar_chart(
            pd.DataFrame(
                {
                    "Tỷ lệ (%)": [
                        ratio1 * 100,
                        ratio2 * 100
                    ]
                },

                index=[
                    "Người thứ nhất",
                    "Người thứ hai"
                ]
            )
        )

        st.dataframe(
            result,
            use_container_width=True
        )

        st.download_button(
            "📥 Tải bảng chia tiền Excel",
            make_excel(result),
            "fair_split.xlsx"
        )

    else:

        st.warning(
            "Vui lòng nhập thu nhập của ít nhất một người."
        )


# =====================================================
# 13. NGÂN SÁCH ĐÁM CƯỚI & SINH CON
# =====================================================

elif page == "💍 Ngân sách gia đình":

    st.title("💍 Wedding & Baby Budget Planner")

    budget_type = st.radio(
        "Bạn muốn lập ngân sách cho:",
        ["Đám cưới", "Sinh con"],
        horizontal=True
    )

    if budget_type == "Đám cưới":

        initial = pd.DataFrame({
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

        initial = pd.DataFrame({
            "Hạng mục": [
                "Khám thai",
                "Siêu âm và xét nghiệm",
                "Sinh thường",
                "Dự phòng sinh mổ",
                "Đồ sơ sinh",
                "Xe đẩy và nôi",
                "Sữa và bỉm",
                "Tiêm chủng",
                "Chăm sóc mẹ",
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

    budget_df = st.data_editor(
        initial,
        num_rows="dynamic",
        use_container_width=True,
        key=f"budget_{budget_type}"
    )

    budget_df["Ngân sách (VNĐ)"] = to_number(
        budget_df["Ngân sách (VNĐ)"]
    )

    total_budget = float(
        budget_df["Ngân sách (VNĐ)"].sum()
    )

    st.metric(
        "Tổng ngân sách dự kiến",
        vnd(total_budget)
    )

    if total_budget > 0:

        budget_df["Tỷ trọng (%)"] = (
            budget_df["Ngân sách (VNĐ)"]
            / total_budget * 100
        )

        st.bar_chart(
            budget_df.set_index("Hạng mục")[
                "Ngân sách (VNĐ)"
            ]
        )

    st.dataframe(
        budget_df,
        use_container_width=True
    )

    st.download_button(
        "📥 Tải ngân sách Excel",
        make_excel(budget_df, "Family Budget"),
        "family_budget.xlsx"
    )


# =====================================================
# 14. TÍCH LŨY MỤC TIÊU CHUNG
# =====================================================

elif page == "🎯 Tích lũy mục tiêu":

    st.title("🎯 Joint Saving Goal")

    c1, c2 = st.columns(2)

    with c1:

        goal_name = st.selectbox(
            "Mục tiêu",
            [
                "Sinh con",
                "Mua xe",
                "Mua nhà",
                "Du lịch",
                "Quỹ khẩn cấp",
                "Khác"
            ]
        )

        if goal_name == "Khác":

            goal_name = st.text_input(
                "Tên mục tiêu khác",
                "Mục tiêu riêng"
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

    with c2:

        months = st.number_input(
            "Thời gian tích lũy (tháng)",
            min_value=1,
            max_value=600,
            value=36
        )

        annual_interest = st.number_input(
            "Lãi suất tiết kiệm năm (%)",
            min_value=0.0,
            max_value=30.0,
            value=5.0
        )

        income1 = st.number_input(
            "Thu nhập người thứ nhất (VNĐ)",
            min_value=0,
            value=20000000,
            key="saving_income_1"
        )

        income2 = st.number_input(
            "Thu nhập người thứ hai (VNĐ)",
            min_value=0,
            value=15000000,
            key="saving_income_2"
        )

    if st.button(
        "TÍNH LỘ TRÌNH TÍCH LŨY",
        type="primary"
    ):

        remaining = max(
            0,
            goal_amount - current_saving
        )

        monthly_rate = annual_interest / 100 / 12

        if monthly_rate == 0:

            monthly_with_interest = (
                remaining / months
            )

        else:

            factor = (
                (1 + monthly_rate) ** months - 1
            ) / monthly_rate

            monthly_with_interest = max(
                0,
                (
                    goal_amount
                    - current_saving * (1 + monthly_rate) ** months
                ) / factor
            )

        monthly_without_interest = (
            remaining / months
        )

        total_income = income1 + income2

        share1 = (
            income1 / total_income
            if total_income else 0.5
        )

        share2 = (
            income2 / total_income
            if total_income else 0.5
        )

        st.subheader(
            f"Kế hoạch: {goal_name}"
        )

        a, b, c = st.columns(3)

        a.metric(
            "Mục tiêu",
            vnd(goal_amount)
        )

        b.metric(
            "Còn thiếu",
            vnd(remaining)
        )

        c.metric(
            "Thời gian",
            f"{months} tháng"
        )

        st.subheader(
            "Kịch bản không tính lãi"
        )

        a, b = st.columns(2)

        a.metric(
            "Tiết kiệm chung/tháng",
            vnd(monthly_without_interest)
        )

        b.metric(
            "Mỗi người đóng",
            f"{vnd(monthly_without_interest * share1)} / "
            f"{vnd(monthly_without_interest * share2)}"
        )

        st.subheader(
            "Kịch bản có lãi suất"
        )

        a, b = st.columns(2)

        a.metric(
            "Tiết kiệm chung/tháng",
            vnd(monthly_with_interest)
        )

        b.metric(
            "Mỗi người đóng",
            f"{vnd(monthly_with_interest * share1)} / "
            f"{vnd(monthly_with_interest * share2)}"
        )

        balance = float(current_saving)

        history = []

        for month in range(1, int(months) + 1):

            balance = (
                balance * (1 + monthly_rate)
                + monthly_with_interest
            )

            history.append({
                "Tháng": month,
                "Giá trị tích lũy (VNĐ)": balance
            })

        history_df = pd.DataFrame(history)

        st.line_chart(
            history_df.set_index("Tháng")
        )

        st.metric(
            "Giá trị dự kiến cuối kỳ",
            vnd(balance)
        )

        st.download_button(
            "📥 Tải lộ trình Excel",
            make_excel(history_df, "Saving Plan"),
            "saving_plan.xlsx"
        )


# =====================================================
# 15. FOOTER
# =====================================================

st.divider()

st.markdown("""
<div style="text-align:center;padding:18px;color:#64748B">
    <h3 style="color:#142B4A">FINORA</h3>
    Personal & Lifestyle Finance Platform<br/>
    Smart Money - Better Living
</div>
""", unsafe_allow_html=True)
