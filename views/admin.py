# views/admin.py
import streamlit as st

def render_page(db):
    st.header("⚙️ 系统管理中心")
    
    tab1, tab2 = st.tabs(["👥 用户账号管理", "🗑️ 全局数据清理"])
    
    with tab1:
        users = db.get_all_users()
        st.subheader("普通注册用户列表")
        if not users.empty:
            st.dataframe(users, use_container_width=True, hide_index=True)
            
            st.divider()
            st.markdown("**注销用户账号 (连同清空其所有发票)**")
            
            # 【关键修改】：使用下拉框，绝不允许手动输入ID导致误删管理员
            user_dict = dict(zip(users['username'], users['id']))
            selected_user = st.selectbox("请选择要删除的用户", list(user_dict.keys()))
            
            if st.button("⚠️ 强制删除该用户及其数据", type="primary"):
                uid_to_delete = user_dict[selected_user]
                if db.delete_user(uid_to_delete):
                    st.success(f"已成功删除用户 {selected_user} 及其发票记录！")
                    st.rerun()
                else:
                    st.error("删除失败，请检查数据库状态。")
        else:
            st.info("系统暂无其他普通注册用户。")
            
    with tab2:
        st.subheader("危险操作区")
        st.warning("此操作将清空全系统所有用户的发票数据，但保留所有人的账号信息。")
        
        # 增加二次确认机制，防止手滑
        confirm_text = st.text_input("请输入 '确认清空' 以执行操作", placeholder="输入确认口令...")
        if st.button("🚨 清空全系统发票数据"):
            if confirm_text == '确认清空':
                if db.clear_all_invoices():
                    st.toast("全系统发票数据已清空！", icon="✅")
                    st.rerun()
            else:
                st.error("请输入正确的确认口令。")