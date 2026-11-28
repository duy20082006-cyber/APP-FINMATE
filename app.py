import uuid
from datetime import datetime, date
from io import BytesIO

import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="FINORA | Financial Toolkit",
    page_icon="💠",
    layout="wide",
    initial_sidebar_state="expanded",
)

# -------------------- STYLE --------------------
st.markdown("""
<style>
.stApp { background: linear-gradient(135deg,#f6f9fc 0%,#edf4f8 100%); }
[data-testid="stSidebar"] { background: #101f35; }
[data-testid="stSidebar"] * { color: #eef5ff !important; }
.hero {
  padding: 1.35rem 1.5rem; border-radius: 18px;
  background: linear-gradient(115deg,#12243d,#1e4960);
  color: white; margin-bottom: 1rem;
}
.hero h1 { color:white; margin:0; letter-spacing:1px; }
.hero p { color:#d5e5ee; margin:.35rem 0 0 0; }
.metric-card {
  padding:1rem; border-radius:14px; background:white;
  border:1px solid #e3ebf1; box-shadow:0 4px 14px rgba(20,36,58,.04);
}
.small-muted { color:#718096; font-size:.88rem; }
div.stButton > button { border-radius:10px; }
</style>
""", unsafe_allow_html=True)

# -------------------- SESSION DATA --------------------
# Không đăng nhập, không Database. Dữ liệu chỉ tồn tại trong phiên Streamlit hiện tại.
if "finora_history" not in st.session_state:
    st.session_state.finora_history = []

def vnd(value):
    return f"{value:,.0f} ₫".replace(",", ".")

def page_header(title, subtitle):
    st.markdown(
        f'<div class="hero"><h1>{title}</h1><p>{subtitle}</p></div>',
        unsafe_allow_html=True
    )

def save_record(tool_name: str, title: str, payload: dict):
    """Lưu tạm vào session hiện tại; không ghi ra Database hoặc ổ đĩa."""
    st.session_state.finora_history.insert(0, {
        "id": str(uuid.uuid4()),
        "tool_name": tool_name,
        "title": title,
        "payload": payload,
        "created_at": datetime.now().isoformat(timespec="seconds"),
    })
    st.success("Đã lưu tạm trong phiên sử dụng hiện tại.")

def save_button(tool, title, data, key):
    if st.button("💾 Lưu tạm kết quả", key=key, type="primary"):
        save_record(tool, title, data)

def csv_bytes(rows):
    return pd.DataFrame(rows).to_csv(
        index=False, encoding="utf-8-sig"
    ).encode("utf-8-sig")

def pdf_bytes(title, lines):
    """PDF; sử dụng DejaVuSans nếu có để hiển thị tiếng Việt."""
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    font_name = "Helvetica"
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed.ttf",
        "C:/Windows/Fonts/arial.ttf",
    ]
    for path in candidates:
        try:
            pdfmetrics.registerFont(TTFont("FinoraUnicode", path))
            font_name = "FinoraUnicode"
            break
        except Exception:
            continue

    y = height - 55
    c.setFont(font_name, 16)
    c.drawString(48, y, title[:85])
    y -= 35
    c.setFont(font_name, 9)
    for line in lines:
        chunks = [line[i:i+95] for i in range(0, len(line), 95)] or [""]
        for chunk in chunks:
            if y < 55:
                c.showPage()
                c.setFont(font_name, 9)
                y = height - 55
            c.drawString(48, y, chunk)
            y -= 16
    c.save()
    buffer.seek(0)
    return buffer.getvalue()

def docx_bytes(title, lines):
    from docx import Document
    doc = Document()
    doc.add_heading(title, 0)
    for line in lines:
        doc.add_paragraph(line)
    output = BytesIO()
    doc.save(output)
    output.seek(0)
    return output.getvalue()

def show_history(tool_name):
    records = [
        item for item in st.session_state.finora_history
        if item["tool_name"] == tool_name
    ]
    if not records:
        st.info("Chưa có kết quả nào được lưu tạm trong phiên này.")
        return
    for record in records:
        with st.expander(
            f"{record['title']} · {record['created_at'].replace('T',' ')}"
        ):
            st.json(record["payload"])
            if st.button("Xóa kết quả", key=f"delete_{record['id']}"):
                st.session_state.finora_history = [
                    x for x in st.session_state.finora_history
                    if x["id"] != record["id"]
                ]
                st.rerun()

def money_input(label, default=0, key=None, help=None):
    return st.number_input(
        label, min_value=0.0, value=float(default),
        step=100000.0, format="%.0f", key=key, help=help
    )

# -------------------- TOOL 1: FREELANCER RATE --------------------
def freelancer_tool():
    page_header(
        "Freelancer Rate",
        "Tính giá dịch vụ dựa trên mục tiêu thu nhập, chi phí và công suất."
    )
    left, right = st.columns(2)
    with left:
        target = money_input("Thu nhập ròng mục tiêu mỗi tháng", 20000000, "fr_target")
        fixed = money_input("Chi phí cố định mỗi tháng", 3000000, "fr_fixed")
        variable = money_input("Chi phí biến đổi mỗi tháng", 1000000, "fr_variable")
    with right:
        tax_rate = st.number_input(
            "Tỷ lệ dự phòng thuế (%)", 0.0, 50.0, 10.0, 0.5, key="fr_tax"
        )
        hours = st.number_input(
            "Số giờ có thể tính phí mỗi tháng", 1, 300, 100, key="fr_hours"
        )
        days = st.number_input(
            "Số ngày có thể tính phí mỗi tháng", 1, 31, 15, key="fr_days"
        )

    required_revenue = (target + fixed + variable) / max(1 - tax_rate / 100, 0.01)
    hourly = required_revenue / hours
    daily = required_revenue / days

    st.divider()
    a, b, c = st.columns(3)
    a.metric("Doanh thu cần đạt", vnd(required_revenue))
    b.metric("Giá tối thiểu / giờ", vnd(hourly))
    c.metric("Giá tối thiểu / ngày", vnd(daily))
    st.caption("Mức giá tham khảo được tính theo các giả định bạn nhập.")
    payload = {
        "target_net_income": target, "fixed_cost": fixed,
        "variable_cost": variable, "tax_reserve_pct": tax_rate,
        "billable_hours": hours, "billable_days": days,
        "required_revenue": required_revenue,
        "hourly_rate": hourly, "daily_rate": daily
    }
    save_button("Freelancer Rate", "Tính giá dịch vụ", payload, "save_freelancer")
    with st.expander("Lịch sử trong phiên"): show_history("Freelancer Rate")

# -------------------- TOOL 2: TAX ESTIMATOR --------------------
def tax_tool():
    page_header(
        "Personal Tax Estimator",
        "Ước tính thuế thu nhập cá nhân theo mức thuế suất do bạn nhập."
    )
    st.warning(
        "Đây là công cụ mô phỏng ngân sách, không thay thế cách tính thuế theo "
        "quy định pháp luật. Hãy tự xác minh biểu thuế, giảm trừ và tình trạng cư trú."
    )
    gross = money_input("Tổng thu nhập chịu thuế dự kiến", 25000000, "tax_gross")
    deductions = money_input("Các khoản giảm trừ / miễn trừ bạn nhập", 11000000, "tax_deduct")
    rate = st.number_input(
        "Thuế suất giả định (%)", 0.0, 50.0, 10.0, 0.5, key="tax_rate"
    )
    taxable = max(gross - deductions, 0)
    tax = taxable * rate / 100
    net = gross - tax
    a, b, c = st.columns(3)
    a.metric("Thu nhập tính thuế mô phỏng", vnd(taxable))
    b.metric("Thuế dự kiến", vnd(tax))
    c.metric("Thu nhập sau thuế", vnd(net))
    payload = {
        "gross_income": gross, "deductions_entered": deductions,
        "assumed_tax_rate_pct": rate, "simulated_taxable_income": taxable,
        "estimated_tax": tax, "net_income": net
    }
    save_button("Tax Estimator", "Ước tính thuế cá nhân", payload, "save_tax")
    with st.expander("Lịch sử trong phiên"): show_history("Tax Estimator")

# -------------------- TOOL 3: CASH FLOW --------------------
def cashflow_tool():
    page_header(
        "Cash Flow Allocation",
        "Phân bổ dòng tiền theo tỷ lệ ngân sách tùy chỉnh."
    )
    income = money_input("Tổng thu nhập thực nhận mỗi tháng", 20000000, "cf_income")
    st.write("Điều chỉnh tỷ lệ cho từng nhóm. Tổng tỷ lệ nên bằng 100%.")
    labels = [
        "Nhu cầu thiết yếu", "Tiết kiệm / đầu tư",
        "Mục tiêu tài chính", "Giải trí / linh hoạt"
    ]
    defaults = [50.0, 20.0, 20.0, 10.0]
    rates = []
    cols = st.columns(4)
    for i, col in enumerate(cols):
        with col:
            rates.append(st.number_input(
                labels[i] + " (%)", 0.0, 100.0, defaults[i], 1.0,
                key=f"cf_rate_{i}"
            ))
    total_rate = sum(rates)
    st.metric("Tổng tỷ lệ phân bổ", f"{total_rate:.1f}%")
    if abs(total_rate - 100) > 0.01:
        st.warning("Tổng tỷ lệ hiện chưa bằng 100%.")
    allocations = {
        labels[i]: income * rates[i] / 100 for i in range(4)
    }
    table = [
        {"Nhóm": labels[i], "Tỷ lệ (%)": rates[i], "Số tiền": allocations[labels[i]]}
        for i in range(4)
    ]
    st.dataframe(pd.DataFrame(table), use_container_width=True, hide_index=True)
    payload = {
        "monthly_net_income": income,
        "allocation_pct": dict(zip(labels, rates)),
        "allocation_amount": allocations, "total_pct": total_rate
    }
    save_button("Cash Flow", "Phân bổ dòng tiền", payload, "save_cashflow")
    with st.expander("Lịch sử trong phiên"): show_history("Cash Flow")

# -------------------- TOOL 4: QUOTE & INVOICE --------------------
def quote_tool():
    page_header(
        "Quote & Invoice",
        "Tạo báo giá hoặc hóa đơn dịch vụ và xuất PDF, Word, CSV."
    )
    kind = st.selectbox("Loại chứng từ", ["Báo giá", "Hóa đơn"])
    issuer = st.text_input("Tên cá nhân / doanh nghiệp", key="q_issuer")
    customer = st.text_input("Khách hàng", key="q_customer")
    customer_email = st.text_input("Email khách hàng (không bắt buộc)", key="q_email")
    code = st.text_input(
        "Mã chứng từ",
        value=f"FIN-{datetime.now():%Y%m%d}-{uuid.uuid4().hex[:4].upper()}",
        key="q_code"
    )
    count = st.number_input("Số dòng dịch vụ", 1, 15, 2, key="q_count")
    items = []
    for i in range(int(count)):
        with st.container(border=True):
            c1, c2, c3 = st.columns([3, 1, 2])
            service = c1.text_input(f"Tên dịch vụ #{i+1}", key=f"q_service_{i}")
            qty = c2.number_input(
                "Số lượng", min_value=0.0, value=1.0, step=1.0,
                key=f"q_qty_{i}"
            )
            price = c3.number_input(
                "Đơn giá (VND)", min_value=0.0, value=1000000.0,
                step=100000.0, key=f"q_price_{i}"
            )
            items.append({
                "service": service, "quantity": qty,
                "unit_price": price, "amount": qty * price
            })
    discount_pct = st.number_input(
        "Chiết khấu (%)", 0.0, 100.0, 0.0, 0.5, key="q_discount"
    )
    subtotal = sum(item["amount"] for item in items)
    discount = subtotal * discount_pct / 100
    total = subtotal - discount
    st.metric("Tổng thanh toán", vnd(total))

    lines = [
        f"Loại: {kind}", f"Mã: {code}", f"Đơn vị phát hành: {issuer}",
        f"Khách hàng: {customer}", f"Email: {customer_email}", ""
    ]
    lines += [
        f"{x['service']} | SL {x['quantity']:g} | Đơn giá {vnd(x['unit_price'])} | Thành tiền {vnd(x['amount'])}"
        for x in items
    ]
    lines += [
        "", f"Tạm tính: {vnd(subtotal)}",
        f"Chiết khấu: {discount_pct:.1f}% ({vnd(discount)})",
        f"TỔNG CỘNG: {vnd(total)}", "", f"Ngày tạo: {date.today().isoformat()}"
    ]
    payload = {
        "kind": kind, "document_code": code, "issuer": issuer,
        "customer": customer, "customer_email": customer_email,
        "items": items, "subtotal": subtotal, "discount_pct": discount_pct,
        "discount": discount, "total": total,
        "created_date": date.today().isoformat()
    }

    c1, c2, c3 = st.columns(3)
    c1.download_button(
        "⬇️ Tải PDF", pdf_bytes(f"{kind} {code}", lines),
        file_name=f"{code}.pdf", mime="application/pdf"
    )
    c2.download_button(
        "⬇️ Tải Word", docx_bytes(f"{kind} {code}", lines),
        file_name=f"{code}.docx",
        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )
    c3.download_button(
        "⬇️ Tải CSV", csv_bytes(items), file_name=f"{code}.csv",
        mime="text/csv"
    )
    save_button("Quote & Invoice", f"{kind} {code}", payload, "save_quote")
    with st.expander("Lịch sử trong phiên"): show_history("Quote & Invoice")

# -------------------- TOOL 5: FAIR SPLIT --------------------
def split_tool():
    page_header(
        "Fair Split",
        "Chia chi phí nhóm hoặc cặp đôi theo tỷ lệ thu nhập hoặc tỷ lệ tùy chỉnh."
    )
    total = money_input("Tổng chi phí cần chia", 6000000, "sp_total")
    mode = st.radio(
        "Phương pháp chia",
        ["Chia đều", "Theo tỷ lệ tùy chỉnh", "Theo thu nhập"],
        horizontal=True, key="sp_mode"
    )
    count = st.number_input("Số người", 2, 12, 2, key="sp_count")
    people = []
    for i in range(int(count)):
        with st.container(border=True):
            c1, c2 = st.columns(2)
            name = c1.text_input(
                f"Tên người {i+1}", value=f"Người {i+1}", key=f"sp_name_{i}"
            )
            if mode == "Theo thu nhập":
                weight = c2.number_input(
                    "Thu nhập tháng", 0.0, 1e12, 10000000.0,
                    step=500000.0, key=f"sp_weight_{i}"
                )
            elif mode == "Theo tỷ lệ tùy chỉnh":
                weight = c2.number_input(
                    "Tỷ lệ", 0.0, 100000.0, 1.0,
                    step=1.0, key=f"sp_weight_{i}"
                )
            else:
                weight = 1.0
            people.append({"name": name, "weight": weight})

    weights = [p["weight"] for p in people]
    denominator = sum(weights)
    if denominator <= 0:
        st.error("Tổng thu nhập / tỷ lệ phải lớn hơn 0.")
        result = []
    else:
        result = [
            {
                "Người": people[i]["name"],
                "Tỷ trọng (%)": weights[i] / denominator * 100,
                "Số tiền cần trả": total * weights[i] / denominator
            }
            for i in range(len(people))
        ]
        st.dataframe(pd.DataFrame(result), use_container_width=True, hide_index=True)
    payload = {
        "total_expense": total, "method": mode,
        "participants": people, "result": result
    }
    save_button("Fair Split", "Chia chi phí công bằng", payload, "save_split")
    with st.expander("Lịch sử trong phiên"): show_history("Fair Split")

# -------------------- TOOL 6: LIFE EVENT BUDGET --------------------
def event_budget_tool():
    page_header(
        "Life Event Budget",
        "Lập ngân sách đám cưới hoặc chuẩn bị đón em bé."
    )
    event = st.selectbox(
        "Mục tiêu", ["Đám cưới", "Đón em bé", "Sự kiện gia đình khác"],
        key="event_type"
    )
    months = st.number_input(
        "Số tháng còn lại để chuẩn bị", 1, 60, 12, key="ev_months"
    )
    current = money_input("Số tiền hiện có", 20000000, "ev_current")
    categories = [
        "Địa điểm / tiệc", "Trang phục", "Chụp ảnh / quay phim",
        "Trang trí", "Di chuyển", "Dự phòng"
    ]
    if event == "Đón em bé":
        categories = [
            "Khám thai / y tế", "Đồ dùng cho bé", "Phòng / nội thất",
            "Sinh nở", "Chăm sóc sau sinh", "Dự phòng"
        ]
    costs = {}
    cols = st.columns(2)
    for i, category in enumerate(categories):
        with cols[i % 2]:
            costs[category] = money_input(
                category, 5000000, key=f"ev_cost_{i}"
            )
    total = sum(costs.values())
    gap = max(total - current, 0)
    monthly = gap / months
    a, b, c = st.columns(3)
    a.metric("Tổng ngân sách", vnd(total))
    b.metric("Còn thiếu", vnd(gap))
    c.metric("Cần tiết kiệm / tháng", vnd(monthly))
    payload = {
        "event": event, "months_remaining": months,
        "current_savings": current, "cost_breakdown": costs,
        "total_budget": total, "funding_gap": gap,
        "monthly_saving_needed": monthly
    }
    save_button("Life Event Budget", f"Ngân sách {event}", payload, "save_event")
    with st.expander("Lịch sử trong phiên"): show_history("Life Event Budget")

# -------------------- TOOL 7: SAVING GOAL --------------------
def saving_goal_tool():
    page_header(
        "Shared Saving Goal",
        "Theo dõi mục tiêu tiết kiệm cá nhân, cặp đôi hoặc gia đình."
    )
    goal_name = st.text_input("Tên mục tiêu", "Quỹ du lịch", key="sg_name")
    target = money_input("Số tiền mục tiêu", 50000000, "sg_target")
    current = money_input("Số tiền đã có", 10000000, "sg_current")
    monthly = money_input(
        "Số tiền dự kiến tiết kiệm mỗi tháng", 3000000, "sg_monthly"
    )
    remaining = max(target - current, 0)
    months = remaining / monthly if monthly > 0 else None
    progress = min(current / target * 100, 100) if target > 0 else 0
    st.progress(progress / 100)
    a, b, c = st.columns(3)
    a.metric("Tiến độ", f"{progress:.1f}%")
    b.metric("Còn thiếu", vnd(remaining))
    c.metric(
        "Thời gian dự kiến",
        f"{months:.1f} tháng" if months is not None else "Chưa xác định"
    )
    payload = {
        "goal_name": goal_name, "target_amount": target,
        "current_amount": current, "monthly_contribution": monthly,
        "remaining": remaining, "progress_pct": progress,
        "estimated_months": months
    }
    save_button("Saving Goal", f"Mục tiêu: {goal_name}", payload, "save_goal")
    with st.expander("Lịch sử trong phiên"): show_history("Saving Goal")

# -------------------- TEMPORARY HISTORY --------------------
def history_page():
    page_header(
        "Session History",
        "Xem các kết quả bạn đã lưu tạm trong phiên Streamlit hiện tại."
    )
    history = st.session_state.finora_history
    if not history:
        st.info("Chưa có kết quả nào được lưu.")
        return
    rows = [
        {
            "Thời gian": r["created_at"].replace("T", " "),
            "Công cụ": r["tool_name"], "Tiêu đề": r["title"]
        }
        for r in history
    ]
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    st.download_button(
        "⬇️ Xuất lịch sử CSV", csv_bytes(rows),
        file_name="finora_session_history.csv", mime="text/csv"
    )
    selected = st.selectbox(
        "Chọn kết quả để xem",
        history,
        format_func=lambda r: f"{r['title']} · {r['created_at'].replace('T',' ')}"
    )
    if selected:
        st.json(selected["payload"])
        if st.button("Xóa kết quả đang chọn", key="history_delete"):
            st.session_state.finora_history = [
                r for r in history if r["id"] != selected["id"]
            ]
            st.rerun()
    if st.button("Xóa toàn bộ lịch sử phiên", type="secondary"):
        st.session_state.finora_history = []
        st.rerun()

# -------------------- APP --------------------
def main():
    with st.sidebar:
        st.markdown("## 💠 FINORA")
        st.caption("Your finance, clearly in control.")
        pages = {
            "Tổng quan": "Tổng quan",
            "1. Freelancer Rate": "Freelancer Rate",
            "2. Tax Estimator": "Tax Estimator",
            "3. Cash Flow": "Cash Flow",
            "4. Quote & Invoice": "Quote & Invoice",
            "5. Fair Split": "Fair Split",
            "6. Life Event Budget": "Life Event Budget",
            "7. Saving Goal": "Saving Goal",
            "Lịch sử phiên": "Session History",
        }
        selected = st.radio("Điều hướng", list(pages.keys()))
        st.divider()
        st.caption("Không đăng nhập · Không Database")
        st.caption("Kết quả lưu tạm chỉ tồn tại trong phiên hiện tại.")

    page = pages[selected]
    if page == "Tổng quan":
        page_header(
            "Welcome to FINORA",
            "Bộ công cụ quản lý tài chính cho freelancer, cá nhân, cặp đôi và gia đình."
        )
        st.write("### 7 công cụ tài chính")
        cards = [
            ("Freelancer Rate", "Định giá dịch vụ và mục tiêu doanh thu."),
            ("Tax Estimator", "Ước tính thuế theo giả định người dùng nhập."),
            ("Cash Flow", "Phân bổ thu nhập và ngân sách."),
            ("Quote & Invoice", "Tạo báo giá, hóa đơn PDF / Word / CSV."),
            ("Fair Split", "Chia chi phí minh bạch."),
            ("Life Event Budget", "Lập ngân sách cưới hoặc đón em bé."),
            ("Saving Goal", "Theo dõi mục tiêu tiết kiệm.")
        ]
        cols = st.columns(3)
        for i, (name, description) in enumerate(cards):
            with cols[i % 3]:
                st.markdown(
                    f'<div class="metric-card"><b>{name}</b>'
                    f'<p class="small-muted">{description}</p></div>',
                    unsafe_allow_html=True
                )
                st.write("")
        a, b = st.columns(2)
        a.metric("Kết quả đã lưu tạm", len(st.session_state.finora_history))
        b.metric(
            "Công cụ đã sử dụng",
            len(set(x["tool_name"] for x in st.session_state.finora_history))
        )
        st.info(
            "Chọn công cụ ở thanh bên trái. Bạn có thể lưu tạm kết quả trong "
            "phiên và tải dữ liệu ra CSV."
        )
    elif page == "Freelancer Rate":
        freelancer_tool()
    elif page == "Tax Estimator":
        tax_tool()
    elif page == "Cash Flow":
        cashflow_tool()
    elif page == "Quote & Invoice":
        quote_tool()
    elif page == "Fair Split":
        split_tool()
    elif page == "Life Event Budget":
        event_budget_tool()
    elif page == "Saving Goal":
        saving_goal_tool()
    elif page == "Session History":
        history_page()

if __name__ == "__main__":
    main()
