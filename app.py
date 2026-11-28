import os
import json
import uuid
from datetime import datetime, date
from io import BytesIO

import pandas as pd
import streamlit as st
from supabase import create_client, Client

# ============================================================
# FINORA — Cloud Database + Supabase Auth + per-user records
# ============================================================

st.set_page_config(
    page_title="FINORA | Financial Toolkit",
    page_icon="💠",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------- Theme ----------
st.markdown("""
<style>
:root { --ink:#14243a; --muted:#718096; --accent:#18a999; --gold:#f2c66d; }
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

# ---------- Supabase configuration ----------
def get_secret(name, default=None):
    try:
        return st.secrets.get(name, default)
    except Exception:
        return os.getenv(name, default)

SUPABASE_URL = get_secret("SUPABASE_URL")
SUPABASE_KEY = get_secret("SUPABASE_ANON_KEY")

@st.cache_resource
def supabase_client() -> Client:
    if not SUPABASE_URL or not SUPABASE_KEY:
        raise RuntimeError(
            "Thiếu SUPABASE_URL hoặc SUPABASE_ANON_KEY. "
            "Hãy cấu hình trong Streamlit Cloud → Settings → Secrets."
        )
    return create_client(SUPABASE_URL, SUPABASE_KEY)

def init_state():
    defaults = {
        "auth_user": None,
        "auth_session": None,
        "access_token": None,
        "refresh_token": None,
        "page": "Tổng quan",
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

init_state()

def current_client():
    """Return a Supabase client carrying the current user's access token."""
    client = supabase_client()
    token = st.session_state.get("access_token")
    if token:
        client.postgrest.auth(token)
    return client

def save_record(tool_name: str, title: str, payload: dict):
    user = st.session_state.get("auth_user")
    if not user:
        st.error("Vui lòng đăng nhập để lưu dữ liệu.")
        return False
    row = {
        "user_id": user["id"],
        "tool_name": tool_name,
        "title": title,
        "payload": payload,
        "created_at": datetime.utcnow().isoformat(),
    }
    try:
        current_client().table("finora_records").insert(row).execute()
        st.success("Đã lưu dữ liệu vào tài khoản của bạn.")
        return True
    except Exception as e:
        st.error(f"Không thể lưu dữ liệu: {e}")
        return False

def load_records(tool_name=None, limit=100):
    user = st.session_state.get("auth_user")
    if not user:
        return []
    try:
        query = current_client().table("finora_records").select(
            "id,tool_name,title,payload,created_at"
        ).eq("user_id", user["id"]).order("created_at", desc=True).limit(limit)
        if tool_name:
            query = query.eq("tool_name", tool_name)
        return query.execute().data or []
    except Exception as e:
        st.warning(f"Không tải được lịch sử: {e}")
        return []

def delete_record(record_id):
    user = st.session_state.get("auth_user")
    if not user:
        return
    try:
        current_client().table("finora_records").delete().eq(
            "id", record_id
        ).eq("user_id", user["id"]).execute()
        st.success("Đã xóa bản ghi.")
        st.rerun()
    except Exception as e:
        st.error(f"Không xóa được bản ghi: {e}")

# ---------- Formatting / export ----------
def vnd(value):
    return f"{value:,.0f} ₫".replace(",", ".")

def csv_bytes(rows):
    df = pd.DataFrame(rows)
    return df.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig")

def pdf_bytes(title, lines):
    """Create a Vietnamese-capable PDF when DejaVuSans is available."""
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
        if os.path.exists(path):
            try:
                pdfmetrics.registerFont(TTFont("FinoraUnicode", path))
                font_name = "FinoraUnicode"
                break
            except Exception:
                pass
    y = height - 55
    c.setFont(font_name, 16)
    c.drawString(48, y, title[:90])
    y -= 35
    c.setFont(font_name, 10)
    for line in lines:
        # Keep lines within page and wrap long strings.
        chunks = [line[i:i+95] for i in range(0, len(line), 95)] or [""]
        for chunk in chunks:
            if y < 55:
                c.showPage()
                c.setFont(font_name, 10)
                y = height - 55
            c.drawString(48, y, chunk)
            y -= 17
    c.save()
    buffer.seek(0)
    return buffer.getvalue()

def docx_bytes(title, lines):
    from docx import Document
    doc = Document()
    doc.add_heading(title, 0)
    for line in lines:
        doc.add_paragraph(line)
    out = BytesIO()
    doc.save(out)
    out.seek(0)
    return out.getvalue()

def money_input(label, default=0, min_value=0, key=None, help=None):
    return st.number_input(
        label, min_value=float(min_value), value=float(default),
        step=100000.0, format="%.0f", key=key, help=help
    )

def show_history(tool_name):
    records = load_records(tool_name)
    if not records:
        st.info("Chưa có dữ liệu được lưu cho công cụ này.")
        return
    for record in records:
        with st.expander(f"{record['title']} · {record['created_at'][:16].replace('T',' ')}"):
            st.json(record["payload"])
            if st.button("Xóa bản ghi", key=f"del_{record['id']}"):
                delete_record(record["id"])

# ---------- Authentication ----------
def auth_screen():
    st.markdown('<div class="hero"><h1>FINORA</h1><p>Your finance, clearly in control.</p></div>', unsafe_allow_html=True)
    st.subheader("Đăng nhập hoặc tạo tài khoản")
    tab_login, tab_signup = st.tabs(["Đăng nhập", "Đăng ký"])
    with tab_login:
        email = st.text_input("Email", key="login_email")
        password = st.text_input("Mật khẩu", type="password", key="login_password")
        if st.button("Đăng nhập", type="primary", use_container_width=True):
            try:
                result = supabase_client().auth.sign_in_with_password(
                    {"email": email.strip(), "password": password}
                )
                st.session_state.auth_user = {
                    "id": result.user.id, "email": result.user.email
                }
                st.session_state.auth_session = result.session
                st.session_state.access_token = result.session.access_token
                st.session_state.refresh_token = result.session.refresh_token
                st.rerun()
            except Exception as e:
                st.error(f"Đăng nhập thất bại: {e}")
    with tab_signup:
        name = st.text_input("Tên hiển thị", key="signup_name")
        email2 = st.text_input("Email đăng ký", key="signup_email")
        password2 = st.text_input("Mật khẩu (ít nhất 6 ký tự)", type="password", key="signup_password")
        password3 = st.text_input("Nhập lại mật khẩu", type="password", key="signup_password2")
        if st.button("Tạo tài khoản", type="primary", use_container_width=True):
            if not email2.strip() or len(password2) < 6:
                st.error("Vui lòng nhập email hợp lệ và mật khẩu tối thiểu 6 ký tự.")
            elif password2 != password3:
                st.error("Hai mật khẩu không khớp.")
            else:
                try:
                    result = supabase_client().auth.sign_up({
                        "email": email2.strip(),
                        "password": password2,
                        "options": {"data": {"display_name": name.strip()}}
                    })
                    if result.session:
                        st.session_state.auth_user = {
                            "id": result.user.id, "email": result.user.email
                        }
                        st.session_state.auth_session = result.session
                        st.session_state.access_token = result.session.access_token
                        st.session_state.refresh_token = result.session.refresh_token
                        st.rerun()
                    else:
                        st.success("Đã tạo tài khoản. Hãy kiểm tra email để xác nhận, sau đó đăng nhập.")
                except Exception as e:
                    st.error(f"Không thể tạo tài khoản: {e}")
    st.caption("Mỗi tài khoản có lịch sử và dữ liệu riêng. FINORA không dùng chung dữ liệu giữa các tài khoản.")

# ---------- Shared page components ----------
def page_header(title, subtitle):
    st.markdown(f'<div class="hero"><h1>{title}</h1><p>{subtitle}</p></div>', unsafe_allow_html=True)

def save_button(tool, title, data, key):
    if st.button("💾 Lưu vào tài khoản", key=key, type="primary"):
        save_record(tool, title, data)

# ---------- Tool 1: Freelancer pricing ----------
def freelancer_tool():
    page_header("Freelancer Rate", "Tính giá dịch vụ dựa trên mục tiêu thu nhập, chi phí và công suất.")
    c1, c2 = st.columns(2)
    with c1:
        target = money_input("Thu nhập ròng mục tiêu mỗi tháng", 20000000, key="fr_target")
        fixed = money_input("Chi phí cố định mỗi tháng", 3000000, key="fr_fixed")
        variable = money_input("Chi phí biến đổi mỗi tháng", 1000000, key="fr_variable")
    with c2:
        tax_rate = st.number_input("Tỷ lệ dự phòng thuế (%)", 0.0, 50.0, 10.0, 0.5, key="fr_tax")
        hours = st.number_input("Số giờ có thể tính phí mỗi tháng", 1, 300, 100, key="fr_hours")
        days = st.number_input("Số ngày có thể tính phí mỗi tháng", 1, 31, 15, key="fr_days")
    required_revenue = (target + fixed + variable) / max(1 - tax_rate / 100, 0.01)
    hourly = required_revenue / hours
    daily = required_revenue / days
    st.divider()
    a,b,c = st.columns(3)
    a.metric("Doanh thu cần đạt", vnd(required_revenue))
    b.metric("Giá tối thiểu / giờ", vnd(hourly))
    c.metric("Giá tối thiểu / ngày", vnd(daily))
    st.caption("Kết quả là mức giá tham khảo theo các giả định bạn nhập, không phải báo giá bắt buộc.")
    data = {"target_net_income":target,"fixed_cost":fixed,"variable_cost":variable,"tax_reserve_pct":tax_rate,"billable_hours":hours,"billable_days":days,"required_revenue":required_revenue,"hourly_rate":hourly,"daily_rate":daily}
    save_button("Freelancer Rate", "Tính giá dịch vụ", data, "save_freelancer")
    with st.expander("Lịch sử Freelancer Rate"): show_history("Freelancer Rate")

# ---------- Tool 2: Personal tax estimate ----------
def tax_tool():
    page_header("Personal Tax Estimator", "Ước tính thuế thu nhập cá nhân theo mức thuế suất do bạn nhập.")
    st.warning("Đây là công cụ mô phỏng ngân sách, không thay thế cách tính thuế theo quy định pháp luật. Hãy tự xác minh biểu thuế, giảm trừ và tình trạng cư trú áp dụng.")
    gross = money_input("Tổng thu nhập chịu thuế dự kiến", 25000000, key="tax_gross")
    deductions = money_input("Các khoản giảm trừ / miễn trừ bạn nhập", 11000000, key="tax_deduct")
    rate = st.number_input("Thuế suất giả định (%)", 0.0, 50.0, 10.0, 0.5, key="tax_rate")
    taxable = max(gross - deductions, 0)
    tax = taxable * rate / 100
    net = gross - tax
    x,y,z = st.columns(3)
    x.metric("Thu nhập tính thuế mô phỏng", vnd(taxable))
    y.metric("Thuế dự kiến", vnd(tax))
    z.metric("Thu nhập sau thuế", vnd(net))
    data = {"gross_income":gross,"deductions_entered":deductions,"assumed_tax_rate_pct":rate,"simulated_taxable_income":taxable,"estimated_tax":tax,"net_income":net}
    save_button("Tax Estimator", "Ước tính thuế cá nhân", data, "save_tax")
    with st.expander("Lịch sử Tax Estimator"): show_history("Tax Estimator")

# ---------- Tool 3: Cash flow allocation ----------
def cashflow_tool():
    page_header("Cash Flow Allocation", "Phân bổ dòng tiền theo tỷ lệ ngân sách tùy chỉnh.")
    income = money_input("Tổng thu nhập thực nhận mỗi tháng", 20000000, key="cf_income")
    st.write("Điều chỉnh tỷ lệ cho từng nhóm. Tổng tỷ lệ nên bằng 100%.")
    defaults = [50,20,20,10]
    labels = ["Nhu cầu thiết yếu","Tiết kiệm / đầu tư","Mục tiêu tài chính","Giải trí / linh hoạt"]
    cols = st.columns(4)
    rates = []
    for i, col in enumerate(cols):
        with col:
            rates.append(st.number_input(labels[i] + " (%)", 0.0, 100.0, float(defaults[i]), 1.0, key=f"cf_rate_{i}"))
    total = sum(rates)
    st.metric("Tổng tỷ lệ phân bổ", f"{total:.1f}%")
    if abs(total - 100) > 0.01: st.warning("Tổng tỷ lệ hiện chưa bằng 100%.")
    allocations = {labels[i]: income*rates[i]/100 for i in range(4)}
    st.dataframe(pd.DataFrame([{"Nhóm":k,"Tỷ lệ (%)":rates[i],"Số tiền":v} for i,(k,v) in enumerate(allocations.items())]), use_container_width=True, hide_index=True)
    data = {"monthly_net_income":income,"allocation_pct":dict(zip(labels,rates)),"allocation_amount":allocations,"total_pct":total}
    save_button("Cash Flow", "Phân bổ dòng tiền", data, "save_cashflow")
    with st.expander("Lịch sử Cash Flow"): show_history("Cash Flow")

# ---------- Tool 4: Quote / invoice ----------
def quote_tool():
    page_header("Quote & Invoice", "Tạo báo giá hoặc hóa đơn dịch vụ và xuất PDF, Word, CSV.")
    kind = st.selectbox("Loại chứng từ", ["Báo giá","Hóa đơn"])
    business = st.text_input("Tên cá nhân / doanh nghiệp", key="q_business")
    customer = st.text_input("Khách hàng", key="q_customer")
    email = st.text_input("Email khách hàng (không bắt buộc)", key="q_email")
    code = st.text_input("Mã chứng từ", value=f"FIN-{datetime.now():%Y%m%d}-{uuid.uuid4().hex[:4].upper()}")
    n = st.number_input("Số dòng dịch vụ", 1, 15, 2)
    items = []
    for i in range(int(n)):
        with st.container(border=True):
            c1,c2,c3 = st.columns([3,1,2])
            name = c1.text_input(f"Tên dịch vụ #{i+1}", key=f"q_name_{i}")
            qty = c2.number_input("Số lượng", min_value=0.0, value=1.0, step=1.0, key=f"q_qty_{i}")
            price = c3.number_input("Đơn giá (VND)", min_value=0.0, value=1000000.0, step=100000.0, key=f"q_price_{i}")
            items.append({"service":name,"quantity":qty,"unit_price":price,"amount":qty*price})
    discount_pct = st.number_input("Chiết khấu (%)",0.0,100.0,0.0,0.5,key="q_discount")
    subtotal = sum(x["amount"] for x in items)
    discount = subtotal*discount_pct/100
    total = subtotal-discount
    st.metric("Tổng thanh toán",vnd(total))
    lines = [f"Loại: {kind}",f"Mã: {code}",f"Đơn vị phát hành: {business}",f"Khách hàng: {customer}",f"Email: {email}",""]
    lines += [f"{x['service']} | SL {x['quantity']:g} | Đơn giá {vnd(x['unit_price'])} | Thành tiền {vnd(x['amount'])}" for x in items]
    lines += ["",f"Tạm tính: {vnd(subtotal)}",f"Chiết khấu: {discount_pct:.1f}% ({vnd(discount)})",f"TỔNG CỘNG: {vnd(total)}","",f"Ngày tạo: {date.today().isoformat()}"]
    payload = {"kind":kind,"document_code":code,"issuer":business,"customer":customer,"customer_email":email,"items":items,"subtotal":subtotal,"discount_pct":discount_pct,"discount":discount,"total":total,"created_date":date.today().isoformat()}
    c1,c2,c3 = st.columns(3)
    c1.download_button("⬇️ Tải PDF",pdf_bytes(f"{kind} {code}",lines),file_name=f"{code}.pdf",mime="application/pdf")
    c2.download_button("⬇️ Tải Word",docx_bytes(f"{kind} {code}",lines),file_name=f"{code}.docx",mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    c3.download_button("⬇️ Tải CSV",csv_bytes(items),file_name=f"{code}.csv",mime="text/csv")
    save_button("Quote & Invoice", f"{kind} {code}", payload, "save_quote")
    with st.expander("Lịch sử Quote & Invoice"): show_history("Quote & Invoice")

# ---------- Tool 5: Fair split ----------
def split_tool():
    page_header("Fair Split", "Chia chi phí nhóm hoặc cặp đôi theo tỷ lệ thu nhập hoặc tỷ lệ tùy chỉnh.")
    total = money_input("Tổng chi phí cần chia", 6000000, key="sp_total")
    mode = st.radio("Phương pháp chia",["Chia đều","Theo tỷ lệ tùy chỉnh","Theo thu nhập"],horizontal=True)
    count = st.number_input("Số người",2,12,2,key="sp_count")
    people=[]
    for i in range(int(count)):
        with st.container(border=True):
            c1,c2 = st.columns(2)
            name=c1.text_input(f"Tên người {i+1}",value=f"Người {i+1}",key=f"sp_name_{i}")
            if mode=="Theo thu nhập":
                weight=c2.number_input("Thu nhập tháng",0.0,1e12,10000000.0,step=500000.0,key=f"sp_weight_{i}")
            elif mode=="Theo tỷ lệ tùy chỉnh":
                weight=c2.number_input("Tỷ lệ",0.0,100000.0,1.0,step=1.0,key=f"sp_weight_{i}")
            else: weight=1.0
            people.append({"name":name,"weight":weight})
    weights=[p["weight"] for p in people]
    denom=sum(weights)
    if denom<=0: st.error("Tổng thu nhập / tỷ lệ phải lớn hơn 0."); shares=[]
    else: shares=[total*w/denom for w in weights]
    result=[{"Người":people[i]["name"],"Tỷ trọng (%)":(weights[i]/denom*100 if denom else 0),"Số tiền cần trả":shares[i]} for i in range(len(people))]
    if result: st.dataframe(pd.DataFrame(result),use_container_width=True,hide_index=True)
    payload={"total_expense":total,"method":mode,"participants":people,"result":result}
    save_button("Fair Split","Chia chi phí công bằng",payload,"save_split")
    with st.expander("Lịch sử Fair Split"): show_history("Fair Split")

# ---------- Tool 6: Wedding / baby budget ----------
def event_budget_tool():
    page_header("Life Event Budget", "Lập ngân sách đám cưới hoặc chuẩn bị đón em bé.")
    event=st.selectbox("Mục tiêu",["Đám cưới","Đón em bé","Sự kiện gia đình khác"])
    months=st.number_input("Số tháng còn lại để chuẩn bị",1,60,12,key="ev_months")
    current=money_input("Số tiền hiện có",20000000,key="ev_current")
    categories=["Địa điểm / tiệc","Trang phục","Chụp ảnh / quay phim","Trang trí","Di chuyển","Dự phòng"]
    if event=="Đón em bé":
        categories=["Khám thai / y tế","Đồ dùng cho bé","Phòng / nội thất","Sinh nở","Chăm sóc sau sinh","Dự phòng"]
    costs={}
    cols=st.columns(2)
    for i,cat in enumerate(categories):
        with cols[i%2]:
            costs[cat]=money_input(cat,5000000,key=f"ev_cost_{i}")
    total=sum(costs.values())
    gap=max(total-current,0)
    monthly=gap/months
    a,b,c=st.columns(3)
    a.metric("Tổng ngân sách",vnd(total)); b.metric("Còn thiếu",vnd(gap)); c.metric("Cần tiết kiệm / tháng",vnd(monthly))
    payload={"event":event,"months_remaining":months,"current_savings":current,"cost_breakdown":costs,"total_budget":total,"funding_gap":gap,"monthly_saving_needed":monthly}
    save_button("Life Event Budget",f"Ngân sách {event}",payload,"save_event")
    with st.expander("Lịch sử Life Event Budget"): show_history("Life Event Budget")

# ---------- Tool 7: Shared saving goal ----------
def saving_goal_tool():
    page_header("Shared Saving Goal", "Theo dõi mục tiêu tiết kiệm cá nhân, cặp đôi hoặc gia đình.")
    goal_name=st.text_input("Tên mục tiêu",value="Quỹ du lịch",key="sg_name")
    target=money_input("Số tiền mục tiêu",50000000,key="sg_target")
    current=money_input("Số tiền đã có",10000000,key="sg_current")
    monthly=money_input("Số tiền dự kiến tiết kiệm mỗi tháng",3000000,key="sg_monthly")
    remaining=max(target-current,0)
    months=(remaining/monthly) if monthly>0 else None
    progress=min(current/target*100,100) if target>0 else 0
    st.progress(progress/100)
    a,b,c=st.columns(3)
    a.metric("Tiến độ",f"{progress:.1f}%")
    b.metric("Còn thiếu",vnd(remaining))
    c.metric("Thời gian dự kiến",f"{months:.1f} tháng" if months is not None else "Chưa xác định")
    payload={"goal_name":goal_name,"target_amount":target,"current_amount":current,"monthly_contribution":monthly,"remaining":remaining,"progress_pct":progress,"estimated_months":months}
    save_button("Saving Goal",f"Mục tiêu: {goal_name}",payload,"save_goal")
    with st.expander("Lịch sử Saving Goal"): show_history("Saving Goal")

# ---------- Account database ----------
def database_page():
    page_header("My Finance Vault", "Lịch sử dữ liệu được lưu riêng cho tài khoản đang đăng nhập.")
    records=load_records(limit=500)
    if not records:
        st.info("Bạn chưa lưu dữ liệu nào. Hãy mở một công cụ và chọn “Lưu vào tài khoản”.")
        return
    df=pd.DataFrame([{
        "Ngày tạo":r["created_at"][:19].replace("T"," "),
        "Công cụ":r["tool_name"],
        "Tiêu đề":r["title"],
        "ID":r["id"],
    } for r in records])
    st.dataframe(df,use_container_width=True,hide_index=True)
    st.download_button("⬇️ Xuất lịch sử CSV",csv_bytes(df.to_dict("records")),file_name="finora_history.csv",mime="text/csv")
    selected=st.selectbox("Chọn bản ghi để xem",records,format_func=lambda r:f"{r['title']} · {r['created_at'][:16]}")
    if selected:
        st.json(selected["payload"])
        if st.button("Xóa bản ghi đang chọn",type="secondary"):
            delete_record(selected["id"])

# ---------- Main ----------
def main():
    if not SUPABASE_URL or not SUPABASE_KEY:
        st.markdown('<div class="hero"><h1>FINORA</h1><p>Cloud-powered personal finance toolkit</p></div>',unsafe_allow_html=True)
        st.error("Chưa cấu hình Supabase. Hãy thêm SUPABASE_URL và SUPABASE_ANON_KEY vào Streamlit Secrets.")
        st.code('SUPABASE_URL = "https://YOUR-PROJECT.supabase.co"\nSUPABASE_ANON_KEY = "YOUR_SUPABASE_ANON_KEY"',language="toml")
        st.stop()
    if not st.session_state.auth_user:
        auth_screen()
        return

    user=st.session_state.auth_user
    with st.sidebar:
        st.markdown("## 💠 FINORA")
        st.caption("Your finance, clearly in control.")
        st.write(f"👤 {user.get('email','')}")
        pages={
            "Tổng quan":"Tổng quan",
            "1. Freelancer Rate":"Freelancer Rate",
            "2. Tax Estimator":"Tax Estimator",
            "3. Cash Flow":"Cash Flow",
            "4. Quote & Invoice":"Quote & Invoice",
            "5. Fair Split":"Fair Split",
            "6. Life Event Budget":"Life Event Budget",
            "7. Saving Goal":"Saving Goal",
            "My Finance Vault":"My Finance Vault",
        }
        selected=st.radio("Điều hướng",list(pages.keys()),label_visibility="collapsed")
        if st.button("Đăng xuất",use_container_width=True):
            try: supabase_client().auth.sign_out()
            except Exception: pass
            for key in ["auth_user","auth_session","access_token","refresh_token"]:
                st.session_state[key]=None
            st.rerun()
        st.caption("Dữ liệu của bạn được phân tách theo tài khoản.")
    page=pages[selected]
    if page=="Tổng quan":
        page_header("Welcome to FINORA", "Bộ công cụ quản lý tài chính cho freelancer, cá nhân, cặp đôi và gia đình.")
        st.write("### 7 công cụ tài chính")
        cols=st.columns(3)
        cards=[
            ("Freelancer Rate","Định giá dịch vụ và mục tiêu doanh thu."),
            ("Tax Estimator","Ước tính nghĩa vụ thuế theo giả định."),
            ("Cash Flow","Phân bổ thu nhập và ngân sách."),
            ("Quote & Invoice","Tạo báo giá, hóa đơn PDF / Word / CSV."),
            ("Fair Split","Chia chi phí minh bạch."),
            ("Life Event Budget","Lập ngân sách cưới hoặc đón em bé."),
            ("Saving Goal","Theo dõi mục tiêu tiết kiệm."),
        ]
        for i,(name,desc) in enumerate(cards):
            with cols[i%3]:
                st.markdown(f'<div class="metric-card"><b>{name}</b><p class="small-muted">{desc}</p></div>',unsafe_allow_html=True)
                st.write("")
        records=load_records(limit=500)
        a,b=st.columns(2)
        a.metric("Bản ghi đã lưu",len(records))
        b.metric("Số công cụ đã sử dụng",len(set(r["tool_name"] for r in records)))
        st.info("Chọn một công cụ ở thanh bên trái. Sau khi tính toán, nhấn “Lưu vào tài khoản” để đồng bộ lên Cloud Database.")
    elif page=="Freelancer Rate": freelancer_tool()
    elif page=="Tax Estimator": tax_tool()
    elif page=="Cash Flow": cashflow_tool()
    elif page=="Quote & Invoice": quote_tool()
    elif page=="Fair Split": split_tool()
    elif page=="Life Event Budget": event_budget_tool()
    elif page=="Saving Goal": saving_goal_tool()
    elif page=="My Finance Vault": database_page()

if __name__=="__main__":
    main()
