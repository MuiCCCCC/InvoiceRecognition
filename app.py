import streamlit as st
from database.db_manager import DBManager
from core.extractor import InvoiceExtractor
from core.engine import OCREngine
from views import dashboard, upload, management, auth, admin

st.set_page_config(page_title="智票Pro - 企业级发票中心", layout="wide")

@st.cache_resource
def init_system():
    # 保持核心引擎单例运行
    return OCREngine(), DBManager(), InvoiceExtractor()

engine, db, extractor = init_system()

def main():
    # 1. 登录拦截逻辑
    if 'user' not in st.session_state:
        auth.render_page(db)
        return

    current_user = st.session_state['user']

    # 2. 侧边栏导航
    with st.sidebar:
        st.markdown(f"### 👤 {current_user['username']}")
        
        # 【关键修改】：如果是普通用户，就不显示角色标签了
        if current_user['role'] == 'admin':
            st.caption("🛡️ 权限角色: 超级管理员")
        
        if st.button("退出登录", use_container_width=True):
            del st.session_state['user']
            st.rerun()
            
        st.divider()
        # ... 后面的菜单逻辑保持不变 ...
        menu_options = ["📈 我的费用总览", "⚡ 发票批量录入", "📂 我的数据资产"]
        if current_user['role'] == 'admin':
            menu_options.append("⚙️ 系统管理中心")
            
        mode = st.radio("功能工作台", menu_options)

    # 3. 页面路由 (严格匹配各 render_page 函数参数)
    if mode == "📈 我的费用总览":
        dashboard.render_page(db, current_user['id'], current_user['role'])
    elif mode == "⚡ 发票批量录入":
        upload.render_page(engine, db, extractor, current_user['id'])
    elif mode == "📂 我的数据资产":
        management.render_page(db, current_user['id'], current_user['role'])
    elif mode == "⚙️ 系统管理中心":
        admin.render_page(db)

if __name__ == "__main__":
    main()