# views/auth.py
import streamlit as st

def render_page(db):
    st.markdown("<h1 style='text-align: center;'>智票Pro 财务管理系统</h1>", unsafe_allow_html=True)
    tab1, tab2 = st.tabs(["🔐 账号登录", "📝 新用户注册"])
    
    with tab1:
        u = st.text_input("用户名", key="l_u")
        p = st.text_input("密码", type="password", key="l_p")
        if st.button("进入系统", type="primary", use_container_width=True):
            user = db.verify_login(u, p)
            if user:
                st.session_state['user'] = user
                st.rerun()
            else: 
                st.error("账号或密码错误")

    with tab2:
        # 【关键修改】：使用 st.form，并设置 clear_on_submit=True 实现提交后自动清空
        with st.form("register_form", clear_on_submit=True):
            ru = st.text_input("设置用户名")
            rp = st.text_input("设置密码", type="password")
            submitted = st.form_submit_button("提交注册", use_container_width=True)
            
            if submitted:
                if len(ru) > 0 and len(rp) > 5:
                    ok, msg = db.register_user(ru, rp)
                    if ok:
                        st.success(msg)
                    else: 
                        st.error(msg)
                else: 
                    st.warning("用户名不能为空，密码需大于5位")