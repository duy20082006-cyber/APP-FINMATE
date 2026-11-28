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
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Be Vietnam Pro", color="#253A52"),
        margin=dict(l=10, r=10, t=55, b=10)
    )
    st.plotly_chart(fig, use_container_width=True)


# ------------------------- SIDEBAR -------------------------
PAGES = [
    "🏠 Tổng quan",
    "⏱️ Rate Calculator",
    "🧾 Thuế TNCN Freelancer",
    "🫙 Chia dòng tiền",
    "📄 Báo giá & Invoice",
    "❤️ Chia chi phí công bằng",
    "🎯 Dự trù đám cưới / sinh con",
    "🌱 Tích lũy mục tiêu chung"
]

with st.sidebar:
    st.markdown("## 💸 FINANCELIFE")
    st.caption("PERSONAL FINANCE TOOLKIT")
    st.divider()
    page = st.radio("DANH MỤC", PAGES, label_visibility="collapsed")
    st.divider()
    st.markdown("**FINANCE FOR REAL LIFE**")
    st.caption("Phiên bản 2.0")
    st.caption("Đơn vị tiền tệ: VNĐ")
    st.caption("Không tài khoản • Không Database")


# ------------------------- HERO -------------------------
st.markdown("""
<div class="hero">
    <h1>FINANCELIFE</h1>
    <p>Smart money decisions for your independent life.</p>
    <p>Quản lý tài chính thông minh cho Freelancer, Creator, Cặp đôi và Gia đình trẻ.</p>
</div>
""", unsafe_allow_html=True)


# =========================================================
# 0. OVERVIEW
# =========================================================
if page == "🏠 Tổng quan":
    heading("Chào mừng đến với FinanceLife 👋",
            "Một không gian quản lý tài chính dành cho công việc tự do và cuộc sống gia đình.")

    st.markdown("### Khám phá hệ thống công cụ")
    left, right = st.columns(2)

    with left:
        st.markdown("#### 💼 FREELANCER & CREATOR")
        st.info("**01 — Rate Calculator**\n\nTính giá giờ, giá ngày và mức phí dự án tối thiểu.")
        st.info("**02 — Thuế TNCN Freelancer**\n\nƯớc tính thuế, khấu trừ tại nguồn và chênh lệch quyết toán.")
        st.info("**03 — Income Split**\n\nPhân bổ thu nhập vào các quỹ tài chính.")
        st.info("**04 — Quote & Invoice**\n\nTạo và xem trước báo giá chuyên nghiệp.")

    with right:
        st.markdown("#### 🏡 COUPLES & YOUNG FAMILIES")
        st.success("**05 — Fair Split**\n\nChia chi phí chung theo tỷ lệ thu nhập.")
        st.success("**06 — Family Budget**\n\nDự trù chi phí đám cưới hoặc sinh con.")
        st.success("**07 — Goal Savings**\n\nLập lộ trình tích lũy mục tiêu chung.")

    st.divider()
    heading("Triết lý FinanceLife")
    a, b, c = st.columns(3)
    a.markdown("### 🎯\nChủ động\n\nKiểm soát dòng tiền và ngân sách.")
    b.markdown("### ⚖️\nCông bằng\n\nPhân chia trách nhiệm tài chính hợp lý.")
    c.markdown("### 🌱\nBền vững\n\nXây dựng mục tiêu dài hạn.")

    st.caption("Chọn công cụ ở thanh điều hướng bên trái để bắt đầu.")


# =========================================================
# 1. RATE CALCULATOR
# =========================================================
elif page == "⏱️ Rate Calculator":
    heading("⏱️ Máy tính giá giờ & Báo giá dự án",
            "Tìm mức giá tối thiểu để đảm bảo mục tiêu thu nhập sau chi phí và thuế.")

    c1, c2 = st.columns(2)
    with c1:
        target_income = money_field("Thu nhập mong muốn mỗi tháng (VNĐ)", 25000000, "rate_target")
        fixed_cost = money_field("Chi phí cố định mỗi tháng (VNĐ)", 3000000, "rate_cost")
        tax = st.slider("Tỷ lệ thuế dự kiến (%)", 0, 40, 10, key="rate_tax") / 100

    with c2:
        days_off = st.number_input(
            "Tổng số ngày nghỉ trong năm (gồm cuối tuần)",
            min_value=0, max_value=300, value=104, key="rate_off"
        )
        hours_day = st.number_input(
            "Số giờ làm việc mỗi ngày", 1.0, 16.0, 6.0, .5, key="rate_hours"
        )
        billable = st.slider(
            "Tỷ lệ thời gian có thể tính phí (%)",
            10, 100, 65, key="rate_billable"
        ) / 100

    working_days_month = max(1, (365 - days_off) / 12)
    billable_hours_month = working_days_month * hours_day * billable
    revenue_needed = (target_income + fixed_cost) / max(1 - tax, .01)
    hourly_rate = revenue_needed / max(billable_hours_month, 1)
    daily_rate = hourly_rate * hours_day

    st.divider()
    metrics([
        ("Doanh thu cần đạt/tháng", money(revenue_needed), "Bao gồm thu nhập mục tiêu, chi phí và dự phòng thuế."),
        ("Giá tối thiểu/giờ", money(hourly_rate), "Dựa trên số giờ có thể tính phí."),
        ("Giá tối thiểu/ngày", money(daily_rate), "Dựa trên số giờ làm việc mỗi ngày.")
    ])

    heading("Tính giá cho một dự án")
    p1, p2 = st.columns(2)
    with p1:
        project_hours = st.number_input("Số giờ dự kiến", 1, 5000, 20, key="rate_project")
    with p2:
        contingency = st.slider("Dự phòng phát sinh (%)", 0, 100, 15, key="rate_cont") / 100

    project_price = hourly_rate * project_hours * (1 + contingency)
    st.metric("Mức báo giá đề xuất", money(project_price))
    st.caption("Công thức: Giá giờ = (Thu nhập mục tiêu + Chi phí cố định) / (1 - tỷ lệ thuế) / Số giờ tính phí bình quân tháng.")


# =========================================================
# 2. PERSONAL INCOME TAX ESTIMATOR
# =========================================================
elif page == "🧾 Thuế TNCN Freelancer":
    heading("🧾 Dự trù thuế TNCN Freelancer",
            "Theo dõi doanh thu hợp đồng và ước tính khoản thuế đã khấu trừ.")

    st.warning(
        "Đây là mô hình tham khảo. Khấu trừ 10% tại nguồn và ngưỡng 2 triệu đồng/lần chi trả "
        "chỉ là giả định đầu vào của công cụ, không mặc định áp dụng cho mọi loại hợp đồng "
        "hoặc mọi trường hợp thuế."
    )

    st.markdown("#### Danh sách hợp đồng")
    default_contracts = pd.DataFrame([
        {"Hợp đồng": "Dự án thiết kế A", "Doanh thu (VNĐ)": 12000000,
         "Ngưỡng khấu trừ (VNĐ)": 2000000, "Tỷ lệ khấu trừ (%)": 10},
        {"Hợp đồng": "Dự án nội dung B", "Doanh thu (VNĐ)": 8000000,
         "Ngưỡng khấu trừ (VNĐ)": 2000000, "Tỷ lệ khấu trừ (%)": 10}
    ])
    contracts = st.data_editor(
        default_contracts, num_rows="dynamic",
        use_container_width=True, key="pit_contracts"
    )

    gross = 0
    withheld = 0
    for _, row in contracts.iterrows():
        amount = max(0, float(row.get("Doanh thu (VNĐ)", 0) or 0))
        threshold = max(0, float(row.get("Ngưỡng khấu trừ (VNĐ)", 0) or 0))
        rate = max(0, float(row.get("Tỷ lệ khấu trừ (%)", 0) or 0)) / 100
        gross += amount
        if amount >= threshold and amount > 0:
            withheld += amount * rate

    st.markdown("#### Các khoản giảm trừ")
    a, b = st.columns(2)
    with a:
        dependents = st.number_input("Số người phụ thuộc", 0, 20, 0, key="pit_dep")
        self_deduction = money_field("Giảm trừ bản thân/tháng (VNĐ)", 11000000, "pit_self")
        dependent_deduction = money_field("Giảm trừ mỗi người phụ thuộc/tháng (VNĐ)", 4400000, "pit_dependent")
    with b:
        months = st.number_input("Số tháng có thu nhập", 1, 12, 12, key="pit_months")
        insurance = money_field("Bảo hiểm tự đóng/năm (VNĐ)", 0, "pit_insurance")
        other_deduction = money_field("Khoản giảm trừ hợp lệ khác/năm (VNĐ)", 0, "pit_other")

    effective_tax = st.slider("Thuế suất hiệu dụng ước tính (%)", 0, 35, 10, key="pit_rate") / 100
    total_deductions = (
        self_deduction * months
        + dependent_deduction * dependents * months
        + insurance + other_deduction
    )
    taxable_income = max(0, gross - total_deductions)
    estimated_tax = taxable_income * effective_tax
    balance = estimated_tax - withheld

    st.divider()
    metrics([
        ("Tổng doanh thu", money(gross), "Tổng hợp từ các hợp đồng."),
        ("Đã khấu trừ tại nguồn", money(withheld), "Theo ngưỡng và tỷ lệ nhập ở bảng hợp đồng."),
        ("Thuế ước tính", money(estimated_tax), "Theo thuế suất hiệu dụng bạn chọn.")
    ])

    if balance > 0:
        st.error(f"Ước tính cần nộp thêm: **{money(balance)}**")
    elif balance < 0:
        st.success(f"Ước tính có thể được hoàn hoặc đối trừ: **{money(abs(balance))}**")
    else:
        st.info("Thuế ước tính bằng số tiền đã khấu trừ.")

    st.caption(f"Thu nhập tính thuế mô phỏng sau giảm trừ: {money(taxable_income)}.")
    st.caption("Công cụ không thay thế việc xác định nghĩa vụ thuế chính thức theo hồ sơ và quy định hiện hành.")


# =========================================================
# 3. INCOME SPLIT
# =========================================================
elif page == "🫙 Chia dòng tiền":
    heading("🫙 Bộ chia dòng tiền tháng cao – tháng thấp",
            "Mỗi khoản thu đều có nhiệm vụ: thuế, sinh hoạt, dự phòng và phát triển công việc.")

    income = money_field("Số tiền vừa nhận (VNĐ)", 35000000, "split_income", 500000)
    method = st.radio(
        "Cách phân bổ dòng tiền",
        ["Theo tỷ lệ phần trăm", "Theo số tiền cụ thể"],
        horizontal=True
    )

    bucket_names = [
        "Quỹ nộp thuế", "Quỹ bù tháng thấp",
        "Chi phí sinh hoạt", "Tái đầu tư thiết bị",
        "Tiết kiệm / dự phòng"
    ]
    default_pct = [10, 25, 40, 15, 10]
    amounts = []

    if method == "Theo tỷ lệ phần trăm":
        cols = st.columns(5)
        percentages = []
        for i, (col, name, default) in enumerate(zip(cols, bucket_names, default_pct)):
            with col:
                percentages.append(
                    st.number_input(
                        f"{name} (%)", 0.0, 100.0, float(default),
                        1.0, key=f"split_pct_{i}"
                    )
                )
        total_pct = sum(percentages)
        amounts = [income * x / 100 for x in percentages]
        if total_pct > 100:
            st.error(f"Tổng tỷ lệ là {total_pct:.1f}%, vượt quá 100%.")
        elif total_pct < 100:
            st.info(f"Còn {100-total_pct:.1f}% chưa phân bổ: {money(income*(100-total_pct)/100)}.")
    else:
        cols = st.columns(5)
        for i, (col, name, default) in enumerate(zip(cols, bucket_names, [3500000, 8750000, 14000000, 5250000, 3500000])):
            with col:
                amounts.append(money_field(name + " (VNĐ)", default, f"split_amt_{i}"))
        if sum(amounts) > income:
            st.error("Tổng số tiền phân bổ đang vượt khoản thu.")

    result = pd.DataFrame({
        "Quỹ tài chính": bucket_names,
        "Số tiền (VNĐ)": amounts
    })
    total_allocated = sum(amounts)

    st.divider()
    metrics([
        ("Tổng tiền nhận", money(income), ""),
        ("Đã phân bổ", money(total_allocated), ""),
        ("Còn lại", money(income-total_allocated), "")
    ])
    st.dataframe(
        result.style.format({"Số tiền (VNĐ)": "{:,.0f}"}),
        use_container_width=True, hide_index=True
    )
    chart_pie(result, "Quỹ tài chính", "Số tiền (VNĐ)", "Cơ cấu phân bổ dòng tiền")


# =========================================================
# 4. QUOTE / INVOICE BUILDER - PREVIEW ONLY
# =========================================================
elif page == "📄 Báo giá & Invoice":
    heading("📄 Tạo báo giá & Invoice",
            "Nhập thông tin khách hàng và xem trước báo giá ngay trên ứng dụng.")

    with st.form("quote_form"):
        c1, c2 = st.columns(2)
        with c1:
            provider = st.text_input("Tên Freelancer / Studio", "Your Studio")
            provider_contact = st.text_input("Email / Số điện thoại", "")
            provider_address = st.text_input("Địa chỉ", "")
            bank = st.text_input("Thông tin chuyển khoản", "")
        with c2:
            customer = st.text_input("Tên khách hàng / Công ty", "")
            customer_contact = st.text_input("Liên hệ khách hàng", "")
            quote_code = st.text_input("Mã báo giá", f"QT-{date.today():%Y%m%d}")
            valid_days = st.number_input("Hiệu lực báo giá (ngày)", 1, 90, 15)

        st.markdown("#### Hạng mục công việc")
        default_items = pd.DataFrame([
            {"Hạng mục": "Thiết kế bộ nhận diện", "Số lượng": 1, "Đơn giá (VNĐ)": 5000000},
            {"Hạng mục": "Thiết kế ấn phẩm", "Số lượng": 3, "Đơn giá (VNĐ)": 800000}
        ])
        items = st.data_editor(
            default_items, num_rows="dynamic",
            use_container_width=True, key="quote_items"
        )
        vat = st.number_input("VAT (%)", 0.0, 30.0, 0.0, .5)
        note = st.text_area(
            "Ghi chú / Điều khoản thanh toán",
            "Báo giá chưa bao gồm các hạng mục ngoài phạm vi công việc đã thống nhất."
        )
        st.form_submit_button("Cập nhật thông tin báo giá", use_container_width=True)

    safe_items = items.copy()
    if not safe_items.empty:
        safe_items["Số lượng"] = pd.to_numeric(safe_items["Số lượng"], errors="coerce").fillna(0)
        safe_items["Đơn giá (VNĐ)"] = pd.to_numeric(safe_items["Đơn giá (VNĐ)"], errors="coerce").fillna(0)
        safe_items["Thành tiền (VNĐ)"] = safe_items["Số lượng"] * safe_items["Đơn giá (VNĐ)"]
        subtotal = safe_items["Thành tiền (VNĐ)"].sum()
    else:
        subtotal = 0
        safe_items["Thành tiền (VNĐ)"] = pd.Series(dtype=float)

    vat_amount = subtotal * vat / 100
    total = subtotal + vat_amount

    st.divider()
    heading("Xem trước báo giá")
    st.markdown(f"""
    <div style="background:white;border:1px solid #E2EAF2;border-radius:16px;padding:24px;">
      <div style="font-size:22px;font-weight:800;color:#173B5E;">BÁO GIÁ DỊCH VỤ</div>
      <div style="color:#718096;font-size:13px;">Mã báo giá: {quote_code} | Ngày lập: {date.today():%d/%m/%Y}</div>
      <hr>
      <b>Đơn vị cung cấp:</b> {provider}<br>
      <b>Liên hệ:</b> {provider_contact}<br>
      <b>Địa chỉ:</b> {provider_address}<br><br>
      <b>Khách hàng:</b> {customer}<br>
      <b>Liên hệ khách hàng:</b> {customer_contact}<br>
      <b>Thông tin chuyển khoản:</b> {bank}<br>
      <b>Hiệu lực:</b> {valid_days} ngày
    </div>
    """, unsafe_allow_html=True)

    st.dataframe(safe_items, use_container_width=True, hide_index=True)
    m1, m2, m3 = st.columns(3)
    m1.metric("Tạm tính", money(subtotal))
    m2.metric(f"VAT ({vat:g}%)", money(vat_amount))
    m3.metric("Tổng thanh toán", money(total))
    st.info(f"**Ghi chú:** {note}")


# =========================================================
# 5. FAIR SPLIT
# =========================================================
elif page == "❤️ Chia chi phí công bằng":
    heading("❤️ Chia tiền sinh hoạt công bằng",
            "Tính phần đóng góp của mỗi người theo tỷ lệ thu nhập thực tế.")

    c1, c2 = st.columns(2)
    with c1:
        name_a = st.text_input("Tên người thứ nhất", "Người A", key="fair_name_a")
        income_a = money_field("Thu nhập tháng người thứ nhất (VNĐ)", 20000000, "fair_income_a")
    with c2:
        name_b = st.text_input("Tên người thứ hai", "Người B", key="fair_name_b")
        income_b = money_field("Thu nhập tháng người thứ hai (VNĐ)", 10000000, "fair_income_b")

    st.markdown("#### Danh sách chi phí chung")
    default_costs = pd.DataFrame([
        {"Khoản chi": "Tiền nhà", "Số tiền (VNĐ)": 8000000},
        {"Khoản chi": "Điện, nước, Internet", "Số tiền (VNĐ)": 1500000},
        {"Khoản chi": "Ăn uống", "Số tiền (VNĐ)": 5000000},
        {"Khoản chi": "Đi chơi / giải trí", "Số tiền (VNĐ)": 2000000}
    ])
    costs = st.data_editor(
        default_costs, num_rows="dynamic",
        use_container_width=True, key="fair_costs"
    )

    costs["Số tiền (VNĐ)"] = pd.to_numeric(
        costs["Số tiền (VNĐ)"], errors="coerce"
    ).fillna(0)
    total_cost = costs["Số tiền (VNĐ)"].sum()
    total_income = income_a + income_b
    ratio_a = income_a / total_income if total_income else 0
    ratio_b = income_b / total_income if total_income else 0
    contribution_a = total_cost * ratio_a
    contribution_b = total_cost * ratio_b

    st.divider()
    metrics([
        (f"Tỷ lệ {name_a}", f"{ratio_a:.1%}", ""),
        (f"Tỷ lệ {name_b}", f"{ratio_b:.1%}", ""),
        ("Tổng chi phí chung", money(total_cost), "")
    ])

    r1, r2 = st.columns(2)
    r1.metric(f"{name_a} cần đóng", money(contribution_a))
    r2.metric(f"{name_b} cần đóng", money(contribution_b))

    contributions = pd.DataFrame([
        {"Người": name_a, "Thu nhập (VNĐ)": income_a,
         "Tỷ lệ đóng": ratio_a, "Cần đóng (VNĐ)": contribution_a},
        {"Người": name_b, "Thu nhập (VNĐ)": income_b,
         "Tỷ lệ đóng": ratio_b, "Cần đóng (VNĐ)": contribution_b}
    ])
    st.dataframe(
        contributions.style.format({
            "Thu nhập (VNĐ)": "{:,.0f}",
            "Tỷ lệ đóng": "{:.1%}",
            "Cần đóng (VNĐ)": "{:,.0f}"
        }),
        use_container_width=True, hide_index=True
    )
    chart_pie(contributions, "Người", "Cần đóng (VNĐ)", "Tỷ trọng đóng góp của hai người")


# =========================================================
# 6. WEDDING / BABY BUDGET
# =========================================================
elif page == "🎯 Dự trù đám cưới / sinh con":
    heading("🎯 Dự trù chi phí đám cưới / sinh con",
            "Lập ngân sách cho những cột mốc quan trọng và hạn chế bỏ sót chi phí phát sinh.")

    plan = st.radio("Chọn kế hoạch", ["Đám cưới", "Sinh con"], horizontal=True)

    if plan == "Đám cưới":
        defaults = [
            ("Địa điểm / nhà hàng", 50000000),
            ("Tiệc phát sinh / thêm bàn", 8000000),
            ("Trang phục cô dâu chú rể", 12000000),
            ("Chụp ảnh / quay phim", 10000000),
            ("Trang trí / hoa tươi", 12000000),
            ("Trang điểm / làm tóc", 5000000),
            ("Thiệp / quà khách", 5000000),
            ("Di chuyển / lưu trú", 3000000),
            ("Lễ gia tiên / nghi thức", 10000000),
            ("Chi phí phát sinh khác", 10000000),
            ("Quỹ dự phòng", 15000000)
        ]
    else:
        defaults = [
            ("Khám thai định kỳ", 8000000),
            ("Xét nghiệm / siêu âm", 5000000),
            ("Vitamin / dinh dưỡng", 3000000),
            ("Sinh thường / dự phòng sinh mổ", 25000000),
            ("Phòng sinh / dịch vụ phát sinh", 10000000),
            ("Đồ sơ sinh", 10000000),
            ("Xe nôi / ghế ô tô / thiết bị", 8000000),
            ("Sữa / bỉm tháng đầu", 5000000),
            ("Chăm sóc mẹ sau sinh", 5000000),
            ("Người hỗ trợ / chăm sóc", 5000000),
            ("Quỹ dự phòng", 15000000)
        ]

    budget = pd.DataFrame(defaults, columns=["Hạng mục", "Ngân sách (VNĐ)"])
    edited = st.data_editor(
        budget, num_rows="dynamic",
        use_container_width=True, key=f"budget_{plan}"
    )
    edited["Ngân sách (VNĐ)"] = pd.to_numeric(
        edited["Ngân sách (VNĐ)"], errors="coerce"
    ).fillna(0)

    subtotal = edited["Ngân sách (VNĐ)"].sum()
    reserve_pct = st.slider("Dự phòng bổ sung (%)", 0, 50, 10, key="budget_reserve")
    reserve = subtotal * reserve_pct / 100
    total = subtotal + reserve

    st.divider()
    metrics([
        ("Tổng ngân sách hạng mục", money(subtotal), ""),
        ("Dự phòng bổ sung", money(reserve), ""),
        ("Tổng ngân sách dự kiến", money(total), "")
    ])
    chart_pie(edited, "Hạng mục", "Ngân sách (VNĐ)", f"Cơ cấu ngân sách: {plan}")
    st.caption("Các mức chi phí chỉ là ví dụ khởi tạo. Hãy điều chỉnh theo địa phương, quy mô và lựa chọn thực tế.")


# =========================================================
# 7. SHARED SAVINGS GOAL
# =========================================================
elif page == "🌱 Tích lũy mục tiêu chung":
    heading("🌱 Lộ trình tích lũy mục tiêu chung",
            "Lập kế hoạch tiết kiệm cho mua nhà, mua xe, sinh con hoặc những mục tiêu lớn.")

    c1, c2 = st.columns(2)
    with c1:
        goal_name = st.text_input("Tên mục tiêu", "Quỹ mua nhà", key="goal_name")
        target = money_field("Số tiền mục tiêu (VNĐ)", 500000000, "goal_target", 5000000)
        current = money_field("Số tiền hiện có (VNĐ)", 50000000, "goal_current", 1000000)
    with c2:
        months = st.number_input("Thời gian tích lũy (tháng)", 1, 600, 36, key="goal_months")
        annual_rate = st.number_input(
            "Lãi suất giả định (%/năm)", 0.0, 30.0, 4.0, .5, key="goal_rate"
        ) / 100
        ratio_a = st.slider("Tỷ lệ đóng góp của người A (%)", 0, 100, 50, key="goal_ratio")

    remaining = max(0, target - current)
    monthly_rate = annual_rate / 12

    if remaining == 0:
        monthly_contribution = 0
    elif monthly_rate == 0:
        monthly_contribution = remaining / months
    else:
        monthly_contribution = (
            remaining * monthly_rate /
            ((1 + monthly_rate) ** months - 1)
        )

    a_contribution = monthly_contribution * ratio_a / 100
    b_contribution = monthly_contribution - a_contribution
    completion = min(current / target, 1) if target > 0 else 0

    st.divider()
    metrics([
        ("Số tiền còn thiếu", money(remaining), ""),
        ("Tổng cần góp mỗi tháng", money(monthly_contribution), ""),
        ("Tiến độ hiện tại", f"{completion:.1%}", "")
    ])

    c1, c2 = st.columns(2)
    c1.metric("Người A góp mỗi tháng", money(a_contribution))
    c2.metric("Người B góp mỗi tháng", money(b_contribution))

    st.progress(completion)
    st.markdown(f"**Tiến độ mục tiêu {goal_name}: {completion:.1%}**")

    balance = current
    timeline = [{"Tháng": 0, "Số dư dự kiến (VNĐ)": balance}]
    for month in range(1, int(months) + 1):
        balance = balance * (1 + monthly_rate) + monthly_contribution
        timeline.append({
            "Tháng": month,
            "Số dư dự kiến (VNĐ)": balance
        })

    timeline_df = pd.DataFrame(timeline)
    fig = px.line(
        timeline_df, x="Tháng", y="Số dư dự kiến (VNĐ)",
        markers=True, title=f"Lộ trình tích lũy: {goal_name}"
    )
    fig.add_hline(
        y=target, line_dash="dash",
        annotation_text="Mục tiêu tài chính"
    )
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Be Vietnam Pro"),
        margin=dict(l=10, r=10, t=55, b=10)
    )
    st.plotly_chart(fig, use_container_width=True)

    st.caption(
        "Giả định tiền được góp vào cuối mỗi tháng, lãi suất cố định và ghép lãi hàng tháng. "
        "Lợi suất thực tế không được đảm bảo; nếu có đầu tư, giá trị có thể tăng hoặc giảm."
    )


# ------------------------- FOOTER -------------------------
st.divider()
st.caption(
    "FINANCELIFE • Smart money decisions for real life. "
    "Các kết quả chỉ mang tính tham khảo, không thay thế tư vấn thuế, pháp lý hoặc đầu tư."
)
