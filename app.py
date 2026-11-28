
import streamlit as st
import pandas as pd
import io
from datetime import date, timedelta
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

from reportlab.lib.pagesizes import A4
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
)
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH


# =====================================================
# 1. CẤU HÌNH
# =====================================================

st.set_page_config(
    page_title="FINORA - Personal Finance",
    page_icon="💰",
    layout="wide"
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Be Vietnam Pro', sans-serif;
}

.stApp {
    background: #F4F7FB;
}

section[data-testid="stSidebar"] {
    background: #142B4A;
}

section[data-testid="stSidebar"] * {
    color: white;
}

.hero {
    background: linear-gradient(120deg,#142B4A,#2563EB);
    padding: 30px;
    border-radius: 18px;
    color: white;
    margin-bottom: 25px;
}

.hero h1 {
    font-size: 36px;
    font-weight: 800;
}

.hero p {
    font-size: 15px;
    color: #DBEAFE;
}

div[data-testid="stMetric"] {
    background: white;
    padding: 15px;
    border-radius: 12px;
    border: 1px solid #E2E8F0;
}

.stButton button {
    border-radius: 9px;
    font-weight: 600;
}

h1, h2, h3 {
    color: #142B4A;
}
</style>
""", unsafe_allow_html=True)


def money(x):
    return f"{x:,.0f} VNĐ".replace(",", ".")


def export_excel(df, sheet="FINORA"):
    output = io.BytesIO()

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name=sheet)
        ws = writer.sheets[sheet]

        for cell in ws[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="142B4A")
            cell.alignment = Alignment(horizontal="center")

        for col in ws.columns:
            width = max(
                len(str(c.value or "")) for c in col
            )
            ws.column_dimensions[
                get_column_letter(col[0].column)
            ].width = min(width + 4, 35)

    output.seek(0)
    return output.getvalue()


# =====================================================
# 2. XUẤT PDF
# =====================================================

def export_pdf(data):
    output = io.BytesIO()

    doc = SimpleDocTemplate(
        output,
        pagesize=A4,
        rightMargin=35,
        leftMargin=35,
        topMargin=40,
        bottomMargin=40
    )

    styles = getSampleStyleSheet()

    # Font tiếng Việt
    font_paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/dejavu/DejaVuSans.ttf",
        "C:/Windows/Fonts/arial.ttf"
    ]

    font = "Helvetica"

    for path in font_paths:
        try:
            pdfmetrics.registerFont(TTFont("VNFont", path))
            font = "VNFont"
            break
        except Exception:
            continue

    normal = ParagraphStyle(
        "VNNormal",
        parent=styles["Normal"],
        fontName=font,
        fontSize=9,
        leading=15
    )

    title = ParagraphStyle(
        "VNTitle",
        parent=styles["Title"],
        fontName=font,
        fontSize=20,
        textColor=colors.HexColor("#142B4A")
    )

    story = [
        Paragraph("FINORA", title),
        Paragraph("BÁO GIÁ DỊCH VỤ", title),
        Spacer(1, 20)
    ]

    story.append(Paragraph(
        f"<b>Đơn vị:</b> {data['company']}<br/>"
        f"<b>Khách hàng:</b> {data['customer']}<br/>"
        f"<b>Email:</b> {data['email']}<br/>"
        f"<b>Ngày báo giá:</b> {data['date']}<br/>"
        f"<b>Ngày hết hạn:</b> {data['expiry']}",
        normal
    ))

    story.append(Spacer(1, 20))

    rows = [
        ["STT", "Hạng mục", "SL", "Đơn giá", "Thành tiền"]
    ]

    for i, item in enumerate(data["items"], 1):
        rows.append([
            str(i),
            Paragraph(item["name"], normal),
            str(item["quantity"]),
            f"{item['price']:,.0f}",
            f"{item['total']:,.0f}"
        ])

    table = Table(
        rows,
        colWidths=[30, 185, 35, 100, 110]
    )

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0),
         colors.HexColor("#142B4A")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5,
         colors.HexColor("#CBD5E1")),
        ("FONTNAME", (0, 0), (-1, -1), font),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("PADDING", (0, 0), (-1, -1), 8),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE")
    ]))

    story.append(table)
    story.append(Spacer(1, 20))

    story.append(Paragraph(
        f"<b>Tạm tính:</b> {data['subtotal']:,.0f} VNĐ<br/>"
        f"<b>VAT ({data['vat']}%):</b> "
        f"{data['vat_amount']:,.0f} VNĐ<br/>"
        f"<b>TỔNG THANH TOÁN:</b> "
        f"{data['total']:,.0f} VNĐ",
        normal
    ))

    story.append(Spacer(1, 20))

    story.append(Paragraph(
        f"<b>Ngân hàng:</b> {data['bank']}<br/>"
        f"<b>Số tài khoản:</b> {data['account']}<br/>"
        f"<b>Chủ tài khoản:</b> {data['owner']}<br/>"
        f"<b>Ghi chú:</b> {data['note']}",
        normal
    ))

    doc.build(story)
    output.seek(0)
    return output.getvalue()


# =====================================================
# 3. XUẤT WORD
# =====================================================

def export_word(data):
    doc = Document()

    title = doc.add_heading("FINORA", 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    subtitle = doc.add_heading("BÁO GIÁ DỊCH VỤ", 1)
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.add_paragraph(f"Đơn vị: {data['company']}")
    doc.add_paragraph(f"Khách hàng: {data['customer']}")
    doc.add_paragraph(f"Email: {data['email']}")
    doc.add_paragraph(f"Ngày báo giá: {data['date']}")
    doc.add_paragraph(f"Ngày hết hạn: {data['expiry']}")

    table = doc.add_table(rows=1, cols=5)
    table.style = "Table Grid"

    headers = [
        "STT", "Hạng mục", "SL", "Đơn giá", "Thành tiền"
    ]

    for i, h in enumerate(headers):
        table.rows[0].cells[i].text = h

    for i, item in enumerate(data["items"], 1):
        cells = table.add_row().cells
        cells[0].text = str(i)
        cells[1].text = item["name"]
        cells[2].text = str(item["quantity"])
        cells[3].text = money(item["price"])
        cells[4].text = money(item["total"])

    doc.add_paragraph(f"Tạm tính: {money(data['subtotal'])}")
    doc.add_paragraph(f"VAT: {money(data['vat_amount'])}")

    p = doc.add_paragraph()
    p.add_run(
        f"TỔNG THANH TOÁN: {money(data['total'])}"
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


# =====================================================
# 4. SIDEBAR
# =====================================================

st.sidebar.markdown("# 💰 FINORA")
st.sidebar.caption("PERSONAL FINANCE TOOLKIT")
st.sidebar.divider()

menu = st.sidebar.radio(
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
st.sidebar.caption("Smart Money - Better Living")
st.sidebar.caption("FINORA © 2026")


# =====================================================
# 5. TỔNG QUAN
# =====================================================

if menu == "🏠 Tổng quan":

    st.markdown("""
    <div class="hero">
        <h1>FINORA 💰</h1>
        <p>Personal & Lifestyle Finance Platform</p>
        <p>Quản lý tài chính thông minh dành cho Freelancer,
        Creator, cặp đôi và gia đình trẻ.</p>
    </div>
    """, unsafe_allow_html=True)

    st.subheader("Khám phá công cụ tài chính")

    cards = [
        ("💻 Freelancer", "Tính giá giờ và báo giá dự án."),
        ("🧾 Tax Calculator", "Ước tính nghĩa vụ thuế."),
        ("🏦 Cash Flow", "Phân bổ thu nhập thành các quỹ."),
        ("📄 Invoice", "Xuất báo giá PDF và Word."),
        ("❤️ Fair Split", "Chia tiền sinh hoạt công bằng."),
        ("💍 Family Budget", "Dự trù ngân sách gia đình."),
        ("🎯 Goal Saving", "Lập kế hoạch tích lũy.")
    ]

    cols = st.columns(3)

    for i, (name, desc) in enumerate(cards):
        with cols[i % 3]:
            st.info(f"**{name}**\n\n{desc}")

    st.image(
        "https://images.unsplash.com/photo-1460925895917-afdab827c52f?w=1400",
        use_container_width=True
    )


# =====================================================
# 6. FREELANCER RATE CALCULATOR
# =====================================================

elif menu == "💻 Freelancer Rate":

    st.title("💻 Freelancer Rate Calculator")

    c1, c2 = st.columns(2)

    with c1:
        income = st.number_input(
            "Thu nhập mong muốn/tháng",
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

        hours = st.number_input(
            "Giờ làm việc/ngày",
            min_value=1,
            max_value=24,
            value=8
        )

    with c2:
        fixed_cost = st.number_input(
            "Chi phí cố định/tháng",
            min_value=0,
            value=3000000
        )

        variable_cost = st.number_input(
            "Chi phí biến đổi/tháng",
            min_value=0,
            value=1000000
        )

        tax = st.number_input(
            "Tỷ lệ thuế dự kiến (%)",
            min_value=0.0,
            max_value=100.0,
            value=10.0
        )

    if st.button("TÍNH GIÁ DỊCH VỤ", type="primary"):

        work_days = max(1, 365 - 104 - days_off)
        monthly_days = work_days / 12

        required = (
            income + fixed_cost + variable_cost
        ) / max(0.0001, 1 - tax / 100)

        daily = required / monthly_days
        hourly = daily / hours

        a, b, c = st.columns(3)

        a.metric("Giá tối thiểu/giờ", money(hourly))
        b.metric("Giá tối thiểu/ngày", money(daily))
        c.metric("Doanh thu/tháng", money(required))

        df = pd.DataFrame({
            "Chỉ tiêu": [
                "Thu nhập mong muốn",
                "Chi phí cố định",
                "Chi phí biến đổi",
                "Doanh thu cần đạt",
                "Giá theo ngày",
                "Giá theo giờ"
            ],
            "Giá trị": [
                income, fixed_cost, variable_cost,
                required, daily, hourly
            ]
        })

        st.download_button(
            "📥 Tải Excel",
            export_excel(df),
            "freelancer_rate.xlsx"
        )


# =====================================================
# 7. THUẾ TNCN
# =====================================================

elif menu == "🧾 Thuế TNCN":

    st.title("🧾 Freelancer Tax Estimator")

    st.warning(
        "Công cụ ước tính tham khảo. Không phải công cụ quyết "
        "toán thuế chính thức. Cần xác định loại thu nhập và "
        "quy định thuế áp dụng cho từng trường hợp."
    )

    c1, c2 = st.columns(2)

    with c1:
        dependents = st.number_input(
            "Số người phụ thuộc",
            min_value=0,
            value=0
        )

        personal = st.number_input(
            "Giảm trừ bản thân/tháng",
            min_value=0,
            value=11000000
        )

    with c2:
        dependent = st.number_input(
            "Giảm trừ mỗi người phụ thuộc/tháng",
            min_value=0,
            value=4400000
        )

        insurance = st.number_input(
            "Bảo hiểm được giảm trừ/tháng",
            min_value=0,
            value=0
        )

    st.subheader("Doanh thu hợp đồng")

    contracts = st.data_editor(
        pd.DataFrame({
            "Hợp đồng": ["Dự án 1", "Dự án 2"],
            "Doanh thu": [15000000, 10000000],
            "Khấu trừ 10%": [True, True]
        }),
        num_rows="dynamic",
        use_container_width=True,
        key="tax_table"
    )

    other_income = st.number_input(
        "Thu nhập chịu thuế khác trong năm",
        min_value=0,
        value=0
    )

    other_withholding = st.number_input(
        "Thuế đã khấu trừ từ nguồn khác",
        min_value=0,
        value=0
    )

    rate = st.number_input(
        "Thuế suất ước tính (%)",
        min_value=0.0,
        max_value=100.0,
        value=10.0
    )

    if st.button("TÍNH THUẾ", type="primary"):

        annual_income = pd.to_numeric(
            contracts["Doanh thu"],
            errors="coerce"
        ).fillna(0).clip(lower=0).sum()

        withholding = 0

        for _, row in contracts.iterrows():
            amount = pd.to_numeric(
                row["Doanh thu"], errors="coerce"
            )

            if pd.isna(amount):
                continue

            if bool(row["Khấu trừ 10%"]) and amount >= 2000000:
                withholding += amount * 0.1

        deductions = (
            (personal + dependent * dependents + insurance) * 12
        )

        taxable = max(
            0,
            annual_income + other_income - deductions
        )

        estimated_tax = taxable * rate / 100
        paid = withholding + other_withholding
        difference = paid - estimated_tax

        a, b, c = st.columns(3)

        a.metric("Doanh thu", money(annual_income))
        b.metric("Thuế ước tính", money(estimated_tax))
        c.metric("Đã khấu trừ", money(paid))

        if difference > 0:
            st.success(
                f"Có thể được hoàn/bù trừ: {money(difference)}"
            )
        elif difference < 0:
            st.error(
                f"Có thể cần nộp thêm: {money(-difference)}"
            )
        else:
            st.info("Số thuế đã khấu trừ bằng số thuế ước tính.")


# =====================================================
# 8. CHIA DÒNG TIỀN
# =====================================================

elif menu == "🏦 Chia dòng tiền":

    st.title("🏦 Cash Flow Allocation")

    amount = st.number_input(
        "Số tiền vừa nhận (VNĐ)",
        min_value=0,
        value=35000000,
        step=1000000
    )

    c1, c2 = st.columns(2)

    with c1:
        tax = st.slider("Quỹ thuế (%)", 0, 100, 10)
        emergency = st.slider(
            "Quỹ dự phòng (%)", 0, 100, 20
        )

    with c2:
        living = st.slider(
            "Quỹ sinh hoạt (%)", 0, 100, 50
        )
        reinvest = st.slider(
            "Quỹ tái đầu tư (%)", 0, 100, 20
        )

    total = tax + emergency + living + reinvest

    st.metric("Tổng tỷ lệ", f"{total}%")

    if total == 100:

        funds = {
            "Quỹ thuế": amount * tax / 100,
            "Quỹ dự phòng": amount * emergency / 100,
            "Quỹ sinh hoạt": amount * living / 100,
            "Quỹ tái đầu tư": amount * reinvest / 100
        }

        cols = st.columns(4)

        for i, (name, value) in enumerate(funds.items()):
            cols[i].metric(name, money(value))

        df = pd.DataFrame({
            "Quỹ": list(funds.keys()),
            "Số tiền": list(funds.values())
        })

        st.bar_chart(df.set_index("Quỹ"))

        st.download_button(
            "📥 Xuất Excel",
            export_excel(df),
            "cash_flow.xlsx"
        )

    else:
        st.error("Tổng tỷ lệ phải bằng 100%.")


# =====================================================
# 9. BÁO GIÁ VÀ INVOICE
# =====================================================

elif menu == "📄 Báo giá & Invoice":

    st.title("📄 Quote & Invoice Generator")

    st.subheader("Thông tin khách hàng")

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
            "Email khách hàng"
        )

    with c2:
        quote_date = st.date_input(
            "Ngày báo giá", date.today()
        )

        expiry = st.date_input(
            "Ngày hết hạn", date.today() + timedelta(days=15)
        )

        vat = st.number_input(
            "VAT (%)",
            min_value=0.0,
            max_value=100.0,
            value=8.0
        )

    st.subheader("Danh sách dịch vụ")

    items = st.data_editor(
        pd.DataFrame({
            "Hạng mục": ["Thiết kế website", "Thiết kế giao diện"],
            "Số lượng": [1, 1],
            "Đơn giá": [10000000, 3000000]
        }),
        num_rows="dynamic",
        use_container_width=True,
        key="quote_items"
    )

    invoice_items = []
    subtotal = 0

    for _, row in items.iterrows():

        try:
            name = str(row["Hạng mục"])
            quantity = float(row["Số lượng"])
            price = float(row["Đơn giá"])

            if not name.strip() or quantity <= 0 or price < 0:
                continue

            total_item = quantity * price
            subtotal += total_item

            invoice_items.append({
                "name": name,
                "quantity": quantity,
                "price": price,
                "total": total_item
            })

        except (ValueError, TypeError):
            continue

    vat_amount = subtotal * vat / 100
    grand_total = subtotal + vat_amount

    c1, c2, c3 = st.columns(3)

    c1.metric("Tạm tính", money(subtotal))
    c2.metric("VAT", money(vat_amount))
    c3.metric("Tổng thanh toán", money(grand_total))

    st.subheader("Thông tin ngân hàng")

    c1, c2 = st.columns(2)

    with c1:
        bank = st.text_input("Ngân hàng", "Vietcombank")
        account = st.text_input("Số tài khoản")

    with c2:
        owner = st.text_input("Chủ tài khoản")
        note = st.text_input("Ghi chú")

    if invoice_items:

        data = {
            "company": company,
            "customer": customer,
            "email": email,
            "date": quote_date.strftime("%d/%m/%Y"),
            "expiry": expiry.strftime("%d/%m/%Y"),
            "items": invoice_items,
            "subtotal": subtotal,
            "vat": vat,
            "vat_amount": vat_amount,
            "total": grand_total,
            "bank": bank,
            "account": account,
            "owner": owner,
            "note": note
        }

        c1, c2 = st.columns(2)

        with c1:
            st.download_button(
                "📥 XUẤT PDF",
                export_pdf(data),
                "FINORA_Quote.pdf",
                "application/pdf",
                use_container_width=True
            )

        with c2:
            st.download_button(
                "📥 XUẤT WORD",
                export_word(data),
                "FINORA_Quote.docx",
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                use_container_width=True
            )

    else:
        st.info("Hãy nhập ít nhất một hạng mục dịch vụ hợp lệ.")


# =====================================================
# 10. FAIR SPLIT
# =====================================================

elif menu == "❤️ Chia tiền cặp đôi":

    st.title("❤️ Fair Split Calculator")

    c1, c2 = st.columns(2)

    with c1:
        income1 = st.number_input(
            "Thu nhập người thứ nhất",
            min_value=0,
            value=20000000
        )

    with c2:
        income2 = st.number_input(
            "Thu nhập người thứ hai",
            min_value=0,
            value=10000000
        )

    expenses = st.data_editor(
        pd.DataFrame({
            "Khoản chi": [
                "Tiền nhà", "Điện nước",
                "Ăn uống", "Đi lại", "Giải trí"
            ],
            "Số tiền": [
                8000000, 1000000, 5000000,
                1000000, 2000000
            ]
        }),
        num_rows="dynamic",
        use_container_width=True,
        key="fair_split"
    )

    expenses["Số tiền"] = pd.to_numeric(
        expenses["Số tiền"],
        errors="coerce"
    ).fillna(0).clip(lower=0)

    total_expense = expenses["Số tiền"].sum()
    total_income = income1 + income2

    if total_income > 0:

        ratio1 = income1 / total_income
        ratio2 = income2 / total_income

        pay1 = total_expense * ratio1
        pay2 = total_expense * ratio2

        c1, c2, c3 = st.columns(3)

        c1.metric("Tổng chi phí", money(total_expense))
        c2.metric("Người thứ nhất", money(pay1))
        c3.metric("Người thứ hai", money(pay2))

        result = expenses.copy()

        result["Người thứ nhất"] = (
            result["Số tiền"] * ratio1
        )

        result["Người thứ hai"] = (
            result["Số tiền"] * ratio2
        )

        st.subheader("Tỷ lệ đóng góp")

        st.bar_chart(pd.DataFrame({
            "Người": ["Người thứ nhất", "Người thứ hai"],
            "Tỷ lệ (%)": [ratio1 * 100, ratio2 * 100]
        }).set_index("Người"))

        st.dataframe(
            result.style.format({
                "Số tiền": "{:,.0f}",
                "Người thứ nhất": "{:,.0f}",
                "Người thứ hai": "{:,.0f}"
            }),
            use_container_width=True
        )

        st.download_button(
            "📥 Xuất Excel",
            export_excel(result),
            "fair_split.xlsx"
        )

    else:
        st.warning("Hãy nhập thu nhập của ít nhất một người.")


# =====================================================
# 11. NGÂN SÁCH ĐÁM CƯỚI VÀ SINH CON
# =====================================================

elif menu == "💍 Ngân sách gia đình":

    st.title("💍 Wedding & Baby Budget Planner")

    choice = st.radio(
        "Chọn kế hoạch",
        ["Đám cưới", "Sinh con"],
        horizontal=True
    )

    if choice == "Đám cưới":

        default = pd.DataFrame({
            "Hạng mục": [
                "Đặt tiệc",
                "Trang trí",
                "Chụp ảnh cưới",
                "Trang phục",
                "Nhẫn cưới",
                "Thiệp cưới",
                "Makeup",
                "Di chuyển",
                "Phát sinh bàn tiệc",
                "Quỹ dự phòng"
            ],
            "Ngân sách": [
                80000000, 10000000, 12000000,
                8000000, 15000000, 3000000,
                3000000, 2000000, 5000000, 10000000
            ]
        })

    else:

        default = pd.DataFrame({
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
            "Ngân sách": [
                5000000, 5000000, 15000000,
                25000000, 8000000, 7000000,
                10000000, 5000000, 5000000, 10000000
            ]
        })

    df = st.data_editor(
        default,
        num_rows="dynamic",
        use_container_width=True,
        key=f"budget_{choice}"
    )

    df["Ngân sách"] = pd.to_numeric(
        df["Ngân sách"],
        errors="coerce"
    ).fillna(0).clip(lower=0)

    total = df["Ngân sách"].sum()

    st.metric("Tổng ngân sách", money(total))

    if total > 0:
        df["Tỷ trọng (%)"] = df["Ngân sách"] / total * 100

        st.subheader("Biểu đồ tỷ trọng")

        st.bar_chart(
            df.set_index("Hạng mục")["Ngân sách"]
        )

    st.dataframe(
        df.style.format({
            "Ngân sách": "{:,.0f}",
            "Tỷ trọng (%)": "{:.2f}%"
        }),
        use_container_width=True
    )

    st.download_button(
        "📥 TẢI EXCEL",
        export_excel(df, "Family Budget"),
        "family_budget.xlsx"
    )


# =====================================================
# 12. TÍCH LŨY MỤC TIÊU
# =====================================================

elif menu == "🎯 Tích lũy mục tiêu":

    st.title("🎯 Joint Saving Goal")

    c1, c2 = st.columns(2)

    with c1:
        goal_name = st.selectbox(
            "Mục tiêu",
            ["Sinh con", "Mua xe", "Mua nhà",
             "Du lịch", "Quỹ khẩn cấp", "Khác"]
        )

        goal_amount = st.number_input(
            "Số tiền mục tiêu",
            min_value=0,
            value=500000000,
            step=10000000
        )

        current = st.number_input(
            "Số tiền hiện có",
            min_value=0,
            value=50000000
        )

    with c2:
        months = st.number_input(
            "Thời gian tích lũy (tháng)",
            min_value=1,
            max_value=600,
            value=36
        )

        interest = st.number_input(
            "Lãi suất năm (%)",
            min_value=0.0,
            max_value=30.0,
            value=5.0
        )

        income1 = st.number_input(
            "Thu nhập người thứ nhất",
            min_value=0,
            value=20000000,
            key="goal_income1"
        )

        income2 = st.number_input(
            "Thu nhập người thứ hai",
            min_value=0,
            value=15000000,
            key="goal_income2"
        )

    if st.button("TÍNH LỘ TRÌNH", type="primary"):

        remaining = max(0, goal_amount - current)
        r = interest / 100 / 12

        if r == 0:
            monthly_interest = remaining / months
        else:
            factor = ((1 + r) ** months - 1) / r

            monthly_interest = (
                goal_amount - current * (1 + r) ** months
            ) / factor

            monthly_interest = max(0, monthly_interest)

        monthly_no_interest = remaining / months

        total_income = income1 + income2

        ratio1 = income1 / total_income if total_income else 0.5
        ratio2 = income2 / total_income if total_income else 0.5

        c1, c2, c3 = st.columns(3)

        c1.metric("Mục tiêu", money(goal_amount))
        c2.metric("Còn thiếu", money(remaining))
        c3.metric("Thời gian", f"{months} tháng")

        st.subheader("Kịch bản không tính lãi")

        a, b = st.columns(2)

        a.metric(
            "Tổng tiết kiệm/tháng",
            money(monthly_no_interest)
        )

        b.metric(
            "Người thứ nhất / người thứ hai",
            f"{money(monthly_no_interest * ratio1)} / "
            f"{money(monthly_no_interest * ratio2)}"
        )

        st.subheader("Kịch bản có lãi suất")

        a, b = st.columns(2)

        a.metric(
            "Tổng tiết kiệm/tháng",
            money(monthly_interest)
        )

        b.metric(
            "Người thứ nhất / người thứ hai",
            f"{money(monthly_interest * ratio1)} / "
            f"{money(monthly_interest * ratio2)}"
        )

        balance = current
        progress = []

        for month in range(1, int(months) + 1):

            balance = balance * (1 + r) + monthly_interest

            progress.append({
                "Tháng": month,
                "Giá trị tích lũy": balance
            })

        progress_df = pd.DataFrame(progress)

        st.subheader("Tiến độ tích lũy")

        st.line_chart(
            progress_df.set_index("Tháng")
        )

        st.metric(
            "Giá trị dự kiến cuối kỳ",
            money(balance)
        )

        st.download_button(
            "📥 TẢI LỘ TRÌNH EXCEL",
            export_excel(progress_df, "Saving Plan"),
            "saving_plan.xlsx"
        )


# =====================================================
# 13. FOOTER
# =====================================================

st.divider()

st.markdown("""
<div style="text-align:center;padding:20px;color:#64748B">
    <h3 style="color:#142B4A">FINORA</h3>
    Personal & Lifestyle Finance Platform<br>
    Smart Money - Better Living<br>
    © 2026 FINORA
</div>
""", unsafe_allow_html=True)
