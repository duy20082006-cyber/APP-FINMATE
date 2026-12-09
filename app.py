import streamlit as st

def admin_login():
    st.subheader("🔐 ADMIN LOGIN")

    username = st.text_input("Tên đăng nhập")
    password = st.text_input("Mật khẩu", type="password")

    if st.button("Đăng nhập Admin", use_container_width=True):
        if (
            username == st.secrets["ADMIN_USERNAME"]
            and password == st.secrets["ADMIN_PASSWORD"]
        ):
            st.session_state["is_admin"] = True
            st.success("Đăng nhập Admin thành công!")
            st.rerun()
        else:
            st.error("Tên đăng nhập hoặc mật khẩu không đúng!")

def admin_dashboard():
    st.title("🛡️ FINLIFE ADMIN")

    st.success("Bạn đang đăng nhập với quyền quản trị.")

    if st.button("Đăng xuất Admin"):
        st.session_state["is_admin"] = False
        st.rerun()

if st.session_state.get("is_admin", False):
    admin_dashboard()
else:
    admin_login()
