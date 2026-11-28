import io
import html
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import streamlit as st
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle


# =========================================================
# FINORA | PERSONAL & LIFESTYLE FINANCE
# Streamlit Community Cloud compatible
# =========================================================

st.set_page_config(
    page_title="FINORA | Personal Finance",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ------------------------- STYLE -------------------------
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;500;600;700;800&display=swap');
    html, body, [class*="css"] { font-family: 'Be Vietnam Pro', sans-serif; }
    .stApp { background: #F5F7FB; }
    section[data-testid="stSidebar"] { background: #142B4A; }
    section[data-testid="stSidebar"] * { color: #FFFFFF; }
    .finora-hero {
        padding: 30px; border-radius: 18px; color: white;
        background: linear-gradient(120deg, #142B4A, #2563EB);
        margin-bottom: 22px;
    }
    .finora-hero h1 { color: white; font-size: 38px; font-weight: 800; }
    .finora-hero p { color: #DBEAFE; margin-bottom: 5px; }
    div[data-testid="stMetric"] {
        background: white; border: 1px solid #E2E8F0;
        padding: 14px; border-radius: 12px;
    }
    .small-note { color: #64748B; font-size: 0.88rem; }
    </style>
    """,
    unsafe_allow_html=True,
)


# ------------------------- HELPERS -------------------------
def money(value):
    return f"{float(value):,.0f} VNĐ".replace(",", ".")


def clean_numeric(series):
    return pd.to_numeric(series, errors="coerce").fillna(0).clip(lower=0)


def excel_bytes(dataframe, sheet_name="FINORA"):
    output = io.BytesIO()
    sheet_name = str(sheet_name)[:31] or "FINORA"

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        dataframe.to_excel(writer, index=False, sheet_name=sheet_name)
        ws = writer.sheets[sheet_name]
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions

        for cell in ws[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="142B4A")
            cell.alignment = Alignment(horizontal="center", vertical="center")

        for column in ws.columns:
            max_length = max(len(str(cell.value or "")) for cell in column)
            ws.column_dimensions[get_column_letter(column[0].column)].width = min(max_length + 3, 42)

    output.seek(0)
    return output.getvalue()


def find_vietnamese_font():
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
        "C:/Windows/Fonts/arial.ttf",
    ]
    for candidate in candidates:
        if Path(candidate).exists():
            try:
                pdfmetrics.registerFont(TTFont("FINORA_UNICODE", candidate))
                return "FINORA_UNICODE"
            except Exception:
                pass
    return "Helvetica"


def pdf_bytes(quote):
    output = io.BytesIO()
    document = SimpleDocTemplate(
        output, pagesize=A4,
        rightMargin=34, leftMargin=34, topMargin=36, bottomMargin=36
    )

    font_name = find_vietnamese_font()
    styles = getSampleStyleSheet()
    normal = ParagraphStyle(
        "FinoraBody", parent=styles["BodyText"],
        fontName=font_name, fontSize=9, leading=14
    )
    heading = ParagraphStyle(
        "FinoraTitle", parent=styles["Title"],
        fontName=font_name, fontSize=19, leading=24,
        textColor=colors.HexColor("#142B4A"), alignment=1
    )

    def safe(value):
        return html.escape(str(value)).replace("\n", "<br/>")

    story = [
        Paragraph("FINORA", heading),
        Paragraph("BÁO GIÁ DỊCH VỤ", heading),
        Spacer(1, 18),
        Paragraph(
            f"<b>Đơn vị:</b> {safe(quote['company'])}<br/>"
            f"<b>Khách hàng:</b> {safe(quote['customer'])}<br/>"
            f"<b>Email:</b> {safe(quote['email'])}<br/>"
            f"<b>Ngày báo giá:</b> {safe(quote['quote_date'])}<br/>"
            f"<b>Hiệu lực đến:</b> {safe(quote['expiry'])}",
            normal,
        ),
        Spacer(1, 14),
    ]

    rows = [["STT", "Hạng mục", "SL", "Đơn giá", "Thành tiền"]]
    for index, item in enumerate(quote["items"], 1):
        rows.append([
            str(index),
            Paragraph(safe(item["name"]), normal),
            str(item["quantity"]),
            f"{item['price']:,.0f}",
            f"{item['total']:,.0f}",
        ])

    table = Table(rows, colWidths=[28, 190, 35, 95, 105], repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#142B4A")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("FONTNAME", (0, 0), (-1, -1), font_name),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))

    story.extend([
        table,
        Spacer(1, 16),
        Paragraph(
            f"<b>Tạm tính:</b> {quote['subtotal']:,.0f} VNĐ<br/>"
            f"<b>VAT ({quote['vat']}%):</b> {quote['vat_amount']:,.0f} VNĐ<br/>"
            f"<b>TỔNG THANH TOÁN:</b> {quote['grand_total']:,.0f} VNĐ",
            normal,
        ),
        Spacer(1, 14),
        Paragraph(
            f"<b>Ngân hàng:</b> {safe(quote['bank'])}<br/>"
            f"<b>Số tài khoản:</b> {safe(quote['account'])}<br/>"
            f"<b>Chủ tài khoản:</b> {safe(quote['owner'])}<br/>"
            f"<b>Ghi chú:</b> {safe(quote['note'])}",
            normal,
        ),
    ])

    document.build(story)
    output.seek(0)
    return output.getvalue()


def word_bytes(quote):
    doc = Document()
    title = doc.add_heading("FINORA", 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle = doc.add_heading("BÁO GIÁ DỊCH VỤ", 1)
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER

    for line in [
        f"Đơn vị: {quote['company']}",
        f"Khách hàng: {quote['customer']}",
        f"Email: {quote['email']}",
        f"Ngày báo giá: {quote['quote_date']}",
        f"Hiệu lực đến: {quote['expiry']}",
    ]:
        doc.add_paragraph(line)

    table = doc.add_table(rows=1, cols=5)
    table.style = "Table Grid"
    for i, heading in enumerate(["STT", "Hạng mục", "SL", "Đơn giá", "Thành tiền"]):
        table.rows[0].cells[i].text = heading

    for index, item in enumerate(quote["items"], 1):
        cells = table.add_row().cells
        cells[0].text = str(index)
        cells[1].text = str(item["name"])
        cells[2].text = str(item["quantity"])
        cells[3].text = money(item["price"])
        cells[4].text = money(item["total"])

    doc.add_paragraph(f"Tạm tính: {money(quote['subtotal'])}")
    doc.add_paragraph(f"VAT: {money(quote['vat_amount'])}")
    total_paragraph = doc.add_paragraph()
    total_paragraph.add_run(f"TỔNG THANH TOÁN: {money(quote['grand_total'])}").bold = True

    doc.add_heading("Thông tin thanh toán", level=2)
    doc.add_paragraph(f"Ngân hàng: {quote['bank']}")
    doc.add_paragraph(f"Số tài khoản: {quote['account']}")
    doc.add_paragraph(f"Chủ tài khoản: {quote['owner']}")
    doc.add_paragraph(f"Ghi chú: {quote['note']}")

    output = io.BytesIO()
    doc.save(output)
    output.seek(0)
    return output.getvalue()


# ------------------------- SIDEBAR -------------------------
st.sidebar.markdown("# 💰 FINORA")
st.sidebar.caption("PERSONAL FINANCE TOOLKIT")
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
        "🎯 Tích lũy mục tiêu",
    ],
)

st.sidebar.divider()
st.sidebar.caption("Smart Money - Better Living")


# =========================================================
# PAGE 1 - HOME
# =========================================================
if page == "🏠 Tổng quan":
    st.markdown(
        """
        <div class="finora-hero">
            <h1>FINORA 💰</h1>
            <p><b>PERSONAL & LIFESTYLE FINANCE PLATFORM</b></p>
            <p>Công cụ quản lý tài chính dành cho Freelancer, Creator,
            cặp đôi và gia đình trẻ.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.subheader("Khám phá các công cụ")
    cards = [
        ("💻 Freelancer Rate", "Tính giá giờ, giá ngày và doanh thu cần đạt."),
        ("🧾 Thuế TNCN", "Ước tính thuế và khoản đã khấu trừ."),
        ("🏦 Chia dòng tiền", "Phân bổ khoản thu vào các quỹ."),
        ("📄 Báo giá & Invoice", "Tạo báo giá và xuất PDF/Word."),
        ("❤️ Chia tiền cặp đôi", "Chia chi phí theo tỷ lệ thu nhập."),
        ("💍 Ngân sách gia đình", "Dự trù đám cưới và sinh con."),
        ("🎯 Tích lũy mục tiêu", "Lập kế hoạch tiết kiệm chung."),
    ]
    columns = st.columns(3)
    for index, (name, description) in enumerate(cards):
        with columns[index % 3]:
            st.info(f"**{name}**\n\n{description}")

    st.caption("Chọn công cụ tại thanh điều hướng bên trái để bắt đầu.")


# =========================================================
# PAGE 2 - FREELANCER RATE
# =========================================================
elif page == "💻 Freelancer Rate":
    st.title("💻 Freelancer Rate Calculator")
    st.write("Tính mức giá tối thiểu để đạt mục tiêu thu nhập sau chi phí và thuế.")

    left, right = st.columns(2)
    with left:
        target_income = st.number_input("Thu nhập mong muốn mỗi tháng (VNĐ)", min_value=0, value=20000000, step=1000000)
        days_off = st.number_input("Số ngày nghỉ mỗi năm", min_value=0, max_value=365, value=30)
        hours_per_day = st.number_input("Số giờ làm việc mỗi ngày", min_value=1, max_value=24, value=8)
    with right:
        fixed_cost = st.number_input("Chi phí cố định mỗi tháng (VNĐ)", min_value=0, value=3000000, step=500000)
        variable_cost = st.number_input("Chi phí biến đổi mỗi tháng (VNĐ)", min_value=0, value=1000000, step=500000)
        tax_rate = st.number_input("Tỷ lệ thuế dự kiến (%)", min_value=0.0, max_value=99.0, value=10.0)

    if st.button("TÍNH GIÁ DỊCH VỤ", type="primary"):
        annual_work_days = max(1, 365 - 104 - int(days_off))
        monthly_work_days = annual_work_days / 12
        monthly_revenue = (target_income + fixed_cost + variable_cost) / (1 - tax_rate / 100)
        daily_rate = monthly_revenue / monthly_work_days
        hourly_rate = daily_rate / hours_per_day

        a, b, c = st.columns(3)
        a.metric("Giá tối thiểu/giờ", money(hourly_rate))
        b.metric("Giá tối thiểu/ngày", money(daily_rate))
        c.metric("Doanh thu cần đạt/tháng", money(monthly_revenue))

        result = pd.DataFrame({
            "Chỉ tiêu": ["Thu nhập mong muốn", "Chi phí cố định", "Chi phí biến đổi", "Doanh thu cần đạt", "Giá/ngày", "Giá/giờ"],
            "Giá trị (VNĐ)": [target_income, fixed_cost, variable_cost, monthly_revenue, daily_rate, hourly_rate],
        })
        st.download_button("📥 Tải kết quả Excel", excel_bytes(result, "Freelancer Rate"), "freelancer_rate.xlsx")


# =========================================================
# PAGE 3 - PERSONAL INCOME TAX ESTIMATE
# =========================================================
elif page == "🧾 Thuế TNCN":
    st.title("🧾 Freelancer Tax Estimator")
    st.warning(
        "Đây là mô hình ước tính đơn giản, không phải công cụ quyết toán thuế chính thức. "
        "Thuế thực tế phụ thuộc loại hợp đồng, tình trạng cư trú, loại thu nhập và quy định hiện hành."
    )

    col1, col2 = st.columns(2)
    with col1:
        dependents = st.number_input("Số người phụ thuộc", min_value=0, value=0)
        personal_deduction = st.number_input("Giảm trừ bản thân/tháng (VNĐ)", min_value=0, value=11000000)
    with col2:
        dependent_deduction = st.number_input("Giảm trừ mỗi người phụ thuộc/tháng (VNĐ)", min_value=0, value=4400000)
        insurance = st.number_input("Bảo hiểm được giảm trừ/tháng (VNĐ)", min_value=0, value=0)

    st.subheader("Doanh thu hợp đồng")
    contracts = st.data_editor(
        pd.DataFrame({
            "Hợp đồng": ["Dự án 1", "Dự án 2"],
            "Doanh thu (VNĐ)": [15000000, 10000000],
            "Khấu trừ 10%": [True, True],
        }),
        num_rows="dynamic",
        use_container_width=True,
        key="tax_contract_editor",
    )

    other_income = st.number_input("Thu nhập chịu thuế khác trong năm (VNĐ)", min_value=0, value=0)
    other_tax_paid = st.number_input("Thuế đã khấu trừ từ nguồn khác (VNĐ)", min_value=0, value=0)
    assumed_rate = st.number_input("Thuế suất giả định để mô phỏng (%)", min_value=0.0, max_value=100.0, value=10.0)

    if st.button("ƯỚC TÍNH THUẾ", type="primary"):
        amounts = clean_numeric(contracts["Doanh thu (VNĐ)"])
        annual_revenue = float(amounts.sum())
        withholding = 0.0

        for amount, checked in zip(amounts.tolist(), contracts["Khấu trừ 10%"].tolist()):
            if bool(checked) and amount >= 2000000:
                withholding += amount * 0.10

        deductions = (personal_deduction + dependent_deduction * dependents + insurance) * 12
        taxable_income = max(0.0, annual_revenue + other_income - deductions)
        estimated_tax = taxable_income * assumed_rate / 100
        tax_paid = withholding + other_tax_paid
        difference = tax_paid - estimated_tax

        a, b, c = st.columns(3)
        a.metric("Doanh thu hợp đồng", money(annual_revenue))
        b.metric("Thuế ước tính", money(estimated_tax))
        c.metric("Đã khấu trừ", money(tax_paid))

        if difference > 0:
            st.success(f"Đã khấu trừ cao hơn mức mô phỏng: {money(difference)}. Việc hoàn thuế phụ thuộc điều kiện thực tế.")
        elif difference < 0:
            st.error(f"Chênh lệch có thể cần nộp thêm: {money(abs(difference))}.")
        else:
            st.info("Số thuế đã khấu trừ bằng số thuế mô phỏng.")


# =========================================================
# PAGE 4 - CASH FLOW ALLOCATION
# =========================================================
elif page == "🏦 Chia dòng tiền":
    st.title("🏦 Cash Flow Allocation")
    amount = st.number_input("Số tiền vừa nhận (VNĐ)", min_value=0, value=35000000, step=1000000)

    st.write("Chọn tỷ lệ cho ba quỹ đầu tiên. Phần còn lại tự động vào quỹ tái đầu tư.")
    col1, col2, col3 = st.columns(3)
    with col1:
        tax_pct = st.slider("Quỹ thuế (%)", 0, 100, 10)
    with col2:
        reserve_pct = st.slider("Quỹ dự phòng (%)", 0, 100, 20)
    with col3:
        living_pct = st.slider("Quỹ sinh hoạt (%)", 0, 100, 50)

    used_pct = tax_pct + reserve_pct + living_pct
    reinvest_pct = 100 - used_pct

    if reinvest_pct < 0:
        st.error("Tổng tỷ lệ của ba quỹ đầu tiên vượt quá 100%. Hãy giảm một tỷ lệ.")
    else:
        allocation = {
            "Quỹ thuế": amount * tax_pct / 100,
            "Quỹ dự phòng": amount * reserve_pct / 100,
            "Quỹ sinh hoạt": amount * living_pct / 100,
            "Quỹ tái đầu tư": amount * reinvest_pct / 100,
        }

        a, b, c, d = st.columns(4)
        a.metric("Quỹ thuế", money(allocation["Quỹ thuế"]))
        b.metric("Quỹ dự phòng", money(allocation["Quỹ dự phòng"]))
        c.metric("Quỹ sinh hoạt", money(allocation["Quỹ sinh hoạt"]))
        d.metric("Quỹ tái đầu tư", money(allocation["Quỹ tái đầu tư"]))

        allocation_df = pd.DataFrame({
            "Quỹ": list(allocation.keys()),
            "Tỷ lệ (%)": [tax_pct, reserve_pct, living_pct, reinvest_pct],
            "Số tiền (VNĐ)": list(allocation.values()),
        })
        st.bar_chart(allocation_df.set_index("Quỹ")["Số tiền (VNĐ)"])
        st.dataframe(allocation_df, use_container_width=True)
        st.download_button("📥 Xuất Excel", excel_bytes(allocation_df, "Cash Flow"), "cash_flow.xlsx")


# =========================================================
# PAGE 5 - QUOTE / INVOICE
# =========================================================
elif page == "📄 Báo giá & Invoice":
    st.title("📄 Quote & Invoice Generator")
    st.write("Điền thông tin khách hàng, dịch vụ và thông tin thanh toán để xuất báo giá.")

    col1, col2 = st.columns(2)
    with col1:
        company = st.text_input("Tên Freelancer/Công ty", "FINORA STUDIO")
        customer = st.text_input("Tên khách hàng", "")
        email = st.text_input("Email khách hàng", "")
    with col2:
        quote_date = st.date_input("Ngày báo giá", date.today())
        expiry = st.date_input("Ngày hết hạn", date.today() + timedelta(days=15))
        vat = st.number_input("VAT (%)", min_value=0.0, max_value=100.0, value=8.0)

    st.subheader("Danh sách dịch vụ")
    items_df = st.data_editor(
        pd.DataFrame({
            "Hạng mục": ["Thiết kế website", "Thiết kế giao diện"],
            "Số lượng": [1, 1],
            "Đơn giá (VNĐ)": [10000000, 3000000],
        }),
        num_rows="dynamic",
        use_container_width=True,
        key="quote_item_editor",
    )

    items = []
    subtotal = 0.0
    for _, row in items_df.iterrows():
        try:
            name = str(row["Hạng mục"]).strip()
            quantity = float(row["Số lượng"])
            price = float(row["Đơn giá (VNĐ)"])
            if name and quantity > 0 and price >= 0:
                line_total = quantity * price
                subtotal += line_total
                items.append({
                    "name": name,
                    "quantity": quantity,
                    "price": price,
                    "total": line_total,
                })
        except (TypeError, ValueError, KeyError):
            continue

    vat_amount = subtotal * vat / 100
    grand_total = subtotal + vat_amount

    a, b, c = st.columns(3)
    a.metric("Tạm tính", money(subtotal))
    b.metric("VAT", money(vat_amount))
    c.metric("Tổng thanh toán", money(grand_total))

    st.subheader("Thông tin thanh toán")
    col1, col2 = st.columns(2)
    with col1:
        bank = st.text_input("Ngân hàng", "Vietcombank")
        account = st.text_input("Số tài khoản", "")
    with col2:
        owner = st.text_input("Chủ tài khoản", "")
        note = st.text_input("Ghi chú", "Thanh toán theo báo giá")

    if items:
        quote = {
            "company": company,
            "customer": customer,
            "email": email,
            "quote_date": quote_date.strftime("%d/%m/%Y"),
            "expiry": expiry.strftime("%d/%m/%Y"),
            "items": items,
            "subtotal": subtotal,
            "vat": vat,
            "vat_amount": vat_amount,
            "grand_total": grand_total,
            "bank": bank,
            "account": account,
            "owner": owner,
            "note": note,
        }

        col1, col2 = st.columns(2)
        with col1:
            st.download_button(
                "📥 TẢI BÁO GIÁ PDF",
                data=pdf_bytes(quote),
                file_name="FINORA_Bao_gia.pdf",
                mime="application/pdf",
                use_container_width=True,
            )
        with col2:
            st.download_button(
                "📥 TẢI BÁO GIÁ WORD",
                data=word_bytes(quote),
                file_name="FINORA_Bao_gia.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                use_container_width=True,
            )
    else:
        st.info("Hãy nhập ít nhất một hạng mục dịch vụ hợp lệ.")


# =========================================================
# PAGE 6 - FAIR SPLIT
# =========================================================
elif page == "❤️ Chia tiền cặp đôi":
    st.title("❤️ Fair Split Calculator")
    st.write("Chia chi phí chung theo tỷ lệ thu nhập của hai người.")

    col1, col2 = st.columns(2)
    with col1:
        income1 = st.number_input("Thu nhập người thứ nhất (VNĐ)", min_value=0, value=20000000, step=1000000)
    with col2:
        income2 = st.number_input("Thu nhập người thứ hai (VNĐ)", min_value=0, value=10000000, step=1000000)

    expenses = st.data_editor(
        pd.DataFrame({
            "Khoản chi": ["Tiền nhà", "Điện nước", "Ăn uống", "Đi lại", "Giải trí"],
            "Số tiền (VNĐ)": [8000000, 1000000, 5000000, 1000000, 2000000],
        }),
        num_rows="dynamic",
        use_container_width=True,
        key="fair_split_editor",
    )

    expenses["Số tiền (VNĐ)"] = clean_numeric(expenses["Số tiền (VNĐ)"])
    total_expense = float(expenses["Số tiền (VNĐ)"].sum())
    total_income = income1 + income2

    if total_income <= 0:
        st.warning("Hãy nhập thu nhập của ít nhất một người.")
    else:
        share1 = income1 / total_income
        share2 = income2 / total_income

        result = expenses.copy()
        result["Người thứ nhất đóng"] = result["Số tiền (VNĐ)"] * share1
        result["Người thứ hai đóng"] = result["Số tiền (VNĐ)"] * share2

        a, b, c = st.columns(3)
        a.metric("Tổng chi phí chung", money(total_expense))
        b.metric(f"Người thứ nhất ({share1:.0%})", money(total_expense * share1))
        c.metric(f"Người thứ hai ({share2:.0%})", money(total_expense * share2))

        st.bar_chart(pd.DataFrame(
            {"Tỷ lệ đóng góp (%)": [share1 * 100, share2 * 100]},
            index=["Người thứ nhất", "Người thứ hai"],
        ))
        st.dataframe(result, use_container_width=True)
        st.download_button("📥 Xuất Excel", excel_bytes(result, "Fair Split"), "fair_split.xlsx")


# =========================================================
# PAGE 7 - WEDDING / BABY BUDGET
# =========================================================
elif page == "💍 Ngân sách gia đình":
    st.title("💍 Wedding & Baby Budget Planner")
    budget_type = st.radio("Chọn kế hoạch", ["Đám cưới", "Sinh con"], horizontal=True)

    if budget_type == "Đám cưới":
        default_budget = pd.DataFrame({
            "Hạng mục": [
                "Đặt tiệc", "Trang trí", "Chụp ảnh cưới", "Trang phục",
                "Nhẫn cưới", "Thiệp cưới", "Makeup", "Di chuyển",
                "Chi phí phát sinh", "Quỹ dự phòng",
            ],
            "Ngân sách (VNĐ)": [
                80000000, 10000000, 12000000, 8000000, 15000000,
                3000000, 3000000, 2000000, 5000000, 10000000,
            ],
        })
    else:
        default_budget = pd.DataFrame({
            "Hạng mục": [
                "Khám thai", "Siêu âm và xét nghiệm", "Sinh thường",
                "Dự phòng sinh mổ", "Đồ sơ sinh", "Xe đẩy và nôi",
                "Sữa và bỉm", "Tiêm chủng", "Chăm sóc mẹ", "Quỹ dự phòng",
            ],
            "Ngân sách (VNĐ)": [
                5000000, 5000000, 15000000, 25000000, 8000000,
                7000000, 10000000, 5000000, 5000000, 10000000,
            ],
        })

    budget = st.data_editor(
        default_budget,
        num_rows="dynamic",
        use_container_width=True,
        key=f"budget_editor_{budget_type}",
    )

    budget["Ngân sách (VNĐ)"] = clean_numeric(budget["Ngân sách (VNĐ)"])
    total_budget = float(budget["Ngân sách (VNĐ)"].sum())
    st.metric("Tổng ngân sách dự kiến", money(total_budget))

    if total_budget > 0:
        budget["Tỷ trọng (%)"] = budget["Ngân sách (VNĐ)"] / total_budget * 100
        st.subheader("Tỷ trọng ngân sách")
        st.bar_chart(budget.set_index("Hạng mục")["Ngân sách (VNĐ)"])

    st.dataframe(budget, use_container_width=True)
    st.download_button("📥 TẢI NGÂN SÁCH EXCEL", excel_bytes(budget, "Family Budget"), "family_budget.xlsx")


# =========================================================
# PAGE 8 - SHARED SAVING GOAL
# =========================================================
elif page == "🎯 Tích lũy mục tiêu":
    st.title("🎯 Joint Saving Goal")
    st.write("Tính số tiền cần tiết kiệm hàng tháng và phân bổ theo tỷ lệ thu nhập.")

    col1, col2 = st.columns(2)
    with col1:
        goal_name = st.selectbox("Mục tiêu", ["Sinh con", "Mua xe", "Mua nhà", "Du lịch", "Quỹ khẩn cấp", "Khác"])
        if goal_name == "Khác":
            goal_name = st.text_input("Tên mục tiêu riêng", "Mục tiêu của chúng tôi")
        goal_amount = st.number_input("Số tiền mục tiêu (VNĐ)", min_value=0, value=500000000, step=10000000)
        current_saving = st.number_input("Số tiền hiện có (VNĐ)", min_value=0, value=50000000, step=1000000)
    with col2:
        months = st.number_input("Thời gian tích lũy (tháng)", min_value=1, max_value=600, value=36)
        annual_interest = st.number_input("Lãi suất tiết kiệm giả định/năm (%)", min_value=0.0, max_value=30.0, value=5.0)
        income1 = st.number_input("Thu nhập người thứ nhất (VNĐ)", min_value=0, value=20000000, step=1000000, key="goal_income_one")
        income2 = st.number_input("Thu nhập người thứ hai (VNĐ)", min_value=0, value=15000000, step=1000000, key="goal_income_two")

    if st.button("TÍNH LỘ TRÌNH TÍCH LŨY", type="primary"):
        remaining = max(0.0, float(goal_amount - current_saving))
        monthly_rate = annual_interest / 100 / 12

        if remaining == 0:
            monthly_no_interest = 0.0
            monthly_with_interest = 0.0
        else:
            monthly_no_interest = remaining / months
            if monthly_rate == 0:
                monthly_with_interest = monthly_no_interest
            else:
                factor = ((1 + monthly_rate) ** months - 1) / monthly_rate
                future_current = current_saving * ((1 + monthly_rate) ** months)
                monthly_with_interest = max(0.0, (goal_amount - future_current) / factor)

        total_income = income1 + income2
        share1 = income1 / total_income if total_income > 0 else 0.5
        share2 = income2 / total_income if total_income > 0 else 0.5

        st.subheader(f"Kế hoạch: {goal_name}")
        a, b, c = st.columns(3)
        a.metric("Mục tiêu", money(goal_amount))
        b.metric("Còn thiếu hiện tại", money(remaining))
        c.metric("Thời gian", f"{months} tháng")

        st.subheader("Không tính lãi")
        a, b = st.columns(2)
        a.metric("Tiết kiệm chung/tháng", money(monthly_no_interest))
        b.metric("Mỗi người/tháng", f"{money(monthly_no_interest * share1)} / {money(monthly_no_interest * share2)}")

        st.subheader("Có lãi suất giả định")
        a, b = st.columns(2)
        a.metric("Tiết kiệm chung/tháng", money(monthly_with_interest))
        b.metric("Mỗi người/tháng", f"{money(monthly_with_interest * share1)} / {money(monthly_with_interest * share2)}")

        balance = float(current_saving)
        history = []
        for month in range(1, int(months) + 1):
            balance = balance * (1 + monthly_rate) + monthly_with_interest
            history.append({"Tháng": month, "Giá trị tích lũy (VNĐ)": balance})

        history_df = pd.DataFrame(history)
        st.line_chart(history_df.set_index("Tháng"))
        st.metric("Giá trị dự kiến cuối kỳ", money(balance))
        st.download_button("📥 TẢI LỘ TRÌNH EXCEL", excel_bytes(history_df, "Saving Plan"), "saving_plan.xlsx")


# ------------------------- FOOTER -------------------------
st.divider()
st.markdown(
    """
    <div style="text-align:center;padding:18px;color:#64748B">
        <h3 style="color:#142B4A">FINORA</h3>
        Personal & Lifestyle Finance Platform<br/>
        Smart Money - Better Living
    </div>
    """,
    unsafe_allow_html=True,
)
