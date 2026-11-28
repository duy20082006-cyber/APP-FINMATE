    items_df = st.data_editor(pd.DataFrame({
        "Hạng mục": ["Thiết kế website", "Thiết kế giao diện"],
        "Số lượng": [1, 1],
        "Đơn giá (VNĐ)": [10000000, 3000000],
    }), num_rows="dynamic", use_container_width=True, key="invoice_items")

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
                invoice_items.append({"name": name, "quantity": quantity, "price": price, "total": line_total})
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
        bank = st.text_input("Ngân hàng", "Vietcombank")
        account = st.text_input("Số tài khoản", "")
    with c2:
        owner = st.text_input("Chủ tài khoản", "")
        note = st.text_input("Ghi chú", "Thanh toán theo báo giá")

    if invoice_items:
        quote = {
            "company": company, "customer": customer, "email": email,
            "quote_date": quote_date.strftime("%d/%m/%Y"),
            "expiry": expiry.strftime("%d/%m/%Y"),
            "items": invoice_items, "subtotal": subtotal, "vat": vat,
            "vat_amount": vat_amount, "grand_total": grand_total,
            "bank": bank, "account": account, "owner": owner, "note": note,
        }
        p1, p2 = st.columns(2)
        with p1:
            st.download_button("📥 TẢI BÁO GIÁ PDF", make_pdf(quote), "FINORA_Bao_gia.pdf", "application/pdf", use_container_width=True)
        with p2:
            st.download_button("📥 TẢI BÁO GIÁ WORD", make_word(quote), "FINORA_Bao_gia.docx",
                               "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                               use_container_width=True)
    else:
        st.info("Vui lòng nhập ít nhất một hạng mục hợp lệ.")


# ---------------- Couple fair split ----------------
elif page == "❤️ Chia tiền cặp đôi":
    st.title("❤️ Fair Split Calculator")
    c1, c2 = st.columns(2)
    with c1:
        income1 = st.number_input("Thu nhập người thứ nhất (VNĐ)", min_value=0, value=20000000, step=1000000)
    with c2:
        income2 = st.number_input("Thu nhập người thứ hai (VNĐ)", min_value=0, value=10000000, step=1000000)

    expense_df = st.data_editor(pd.DataFrame({
        "Khoản chi": ["Tiền nhà", "Điện nước", "Ăn uống", "Đi lại", "Giải trí"],
        "Số tiền (VNĐ)": [8000000, 1000000, 5000000, 1000000, 2000000],
    }), num_rows="dynamic", use_container_width=True, key="couple_expenses")
    expense_df["Số tiền (VNĐ)"] = to_number(expense_df["Số tiền (VNĐ)"])
    total_expense = float(expense_df["Số tiền (VNĐ)"].sum())
    total_income = income1 + income2

    if total_income > 0:
        ratio1, ratio2 = income1 / total_income, income2 / total_income
        result = expense_df.copy()
        result["Người thứ nhất"] = result["Số tiền (VNĐ)"] * ratio1
        result["Người thứ hai"] = result["Số tiền (VNĐ)"] * ratio2
        a, b, c = st.columns(3)
        a.metric("Tổng chi phí chung", vnd(total_expense))
        b.metric("Người thứ nhất đóng", vnd(total_expense * ratio1))
        c.metric("Người thứ hai đóng", vnd(total_expense * ratio2))
        st.bar_chart(pd.DataFrame({"Tỷ lệ (%)": [ratio1 * 100, ratio2 * 100]}, index=["Người thứ nhất", "Người thứ hai"]))
        st.dataframe(result, use_container_width=True)
        st.download_button("📥 Tải bảng chia tiền Excel", make_excel(result), "fair_split.xlsx")
    else:
        st.warning("Vui lòng nhập thu nhập của ít nhất một người.")


# ---------------- Wedding / baby budget ----------------
elif page == "💍 Ngân sách gia đình":
    st.title("💍 Wedding & Baby Budget Planner")
    budget_type = st.radio("Bạn muốn lập ngân sách cho:", ["Đám cưới", "Sinh con"], horizontal=True)

    if budget_type == "Đám cưới":
        initial = pd.DataFrame({
            "Hạng mục": ["Đặt tiệc", "Trang trí", "Chụp ảnh cưới", "Trang phục", "Nhẫn cưới", "Thiệp cưới", "Makeup", "Di chuyển", "Chi phí phát sinh", "Quỹ dự phòng"],
            "Ngân sách (VNĐ)": [80000000, 10000000, 12000000, 8000000, 15000000, 3000000, 3000000, 2000000, 5000000, 10000000],
        })
    else:
        initial = pd.DataFrame({
            "Hạng mục": ["Khám thai", "Siêu âm và xét nghiệm", "Sinh thường", "Dự phòng sinh mổ", "Đồ sơ sinh", "Xe đẩy và nôi", "Sữa và bỉm", "Tiêm chủng", "Chăm sóc mẹ", "Quỹ dự phòng"],
            "Ngân sách (VNĐ)": [5000000, 5000000, 15000000, 25000000, 8000000, 7000000, 10000000, 5000000, 5000000, 10000000],
        })

    budget_df = st.data_editor(initial, num_rows="dynamic", use_container_width=True, key=f"budget_{budget_type}")
    budget_df["Ngân sách (VNĐ)"] = to_number(budget_df["Ngân sách (VNĐ)"])
    total_budget = float(budget_df["Ngân sách (VNĐ)"].sum())
    st.metric("Tổng ngân sách dự kiến", vnd(total_budget))
    if total_budget > 0:
        budget_df["Tỷ trọng (%)"] = budget_df["Ngân sách (VNĐ)"] / total_budget * 100
        st.bar_chart(budget_df.set_index("Hạng mục")["Ngân sách (VNĐ)"])
    st.dataframe(budget_df, use_container_width=True)
    st.download_button("📥 Tải ngân sách Excel", make_excel(budget_df, "Family Budget"), "family_budget.xlsx")


# ---------------- Shared saving goal ----------------
elif page == "🎯 Tích lũy mục tiêu":
    st.title("🎯 Joint Saving Goal")
    c1, c2 = st.columns(2)
    with c1:
        goal_name = st.selectbox("Mục tiêu", ["Sinh con", "Mua xe", "Mua nhà", "Du lịch", "Quỹ khẩn cấp", "Khác"])
        if goal_name == "Khác":
            goal_name = st.text_input("Tên mục tiêu khác", "Mục tiêu riêng")
        goal_amount = st.number_input("Số tiền mục tiêu (VNĐ)", min_value=0, value=500000000, step=10000000)
        current_saving = st.number_input("Số tiền hiện có (VNĐ)", min_value=0, value=50000000, step=1000000)
    with c2:
        months = st.number_input("Thời gian tích lũy (tháng)", min_value=1, max_value=600, value=36)
        annual_interest = st.number_input("Lãi suất tiết kiệm năm (%)", min_value=0.0, max_value=30.0, value=5.0)
        income1 = st.number_input("Thu nhập người thứ nhất (VNĐ)", min_value=0, value=20000000, key="saving_income_1")
        income2 = st.number_input("Thu nhập người thứ hai (VNĐ)", min_value=0, value=15000000, key="saving_income_2")

    if st.button("TÍNH LỘ TRÌNH TÍCH LŨY", type="primary"):
        remaining = max(0, goal_amount - current_saving)
        monthly_rate = annual_interest / 100 / 12
        if monthly_rate == 0:
            monthly_with_interest = remaining / months
        else:
            factor = ((1 + monthly_rate) ** months - 1) / monthly_rate
            monthly_with_interest = max(0, (goal_amount - current_saving * (1 + monthly_rate) ** months) / factor)
        monthly_without_interest = remaining / months
        total_income = income1 + income2
        share1 = income1 / total_income if total_income else 0.5
        share2 = income2 / total_income if total_income else 0.5

        st.subheader(f"Kế hoạch: {goal_name}")
        a, b, c = st.columns(3)
        a.metric("Mục tiêu", vnd(goal_amount))
        b.metric("Còn thiếu", vnd(remaining))
        c.metric("Thời gian", f"{months} tháng")

        st.subheader("Kịch bản không tính lãi")
        a, b = st.columns(2)
        a.metric("Tiết kiệm chung/tháng", vnd(monthly_without_interest))
        b.metric("Mỗi người đóng", f"{vnd(monthly_without_interest * share1)} / {vnd(monthly_without_interest * share2)}")

        st.subheader("Kịch bản có lãi suất")
        a, b = st.columns(2)
        a.metric("Tiết kiệm chung/tháng", vnd(monthly_with_interest))
        b.metric("Mỗi người đóng", f"{vnd(monthly_with_interest * share1)} / {vnd(monthly_with_interest * share2)}")

        balance = float(current_saving)
        history = []
        for month in range(1, int(months) + 1):
            balance = balance * (1 + monthly_rate) + monthly_with_interest
            history.append({"Tháng": month, "Giá trị tích lũy (VNĐ)": balance})
        history_df = pd.DataFrame(history)
        st.line_chart(history_df.set_index("Tháng"))
        st.metric("Giá trị dự kiến cuối kỳ", vnd(balance))
        st.download_button("📥 Tải lộ trình Excel", make_excel(history_df, "Saving Plan"), "saving_plan.xlsx")


st.divider()
st.markdown("""
<div style="text-align:center;padding:18px;color:#64748B">
  <h3 style="color:#142B4A">FINORA</h3>
  Personal & Lifestyle Finance Platform<br/>
  Smart Money - Better Living
</div>
""", unsafe_allow_html=True)
