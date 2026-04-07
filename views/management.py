# views/management.py
import streamlit as st
import pandas as pd
from datetime import datetime

# 【关键修改】：将函数参数改为接收 db, user_id, role
def render_page(db, user_id, role):
    st.header("📂 数字化财务中心")
    st.write("查看、筛选已识别的历史数据，支持一键导出 CSV 留存。")
    
    # 【关键修改】：调用 fetch_all 时传入 user_id 和 role，实现权限隔离
    df = db.fetch_all(user_id, role)
    
    if df.empty:
        st.info("数据表暂无记录。")
        return

    # 数据预处理
    df = df.set_index("序号") 
    df.index.name = "db_id"
    df.insert(0, "展示序号", range(1, len(df) + 1))

    # 搜索与筛选工具栏
    col_search, col_filter = st.columns([2, 1])
    with col_search:
        query = st.text_input("🔍 全局搜索", placeholder="输入销售方、发票号码或代码...")
    with col_filter:
        sort_options = {"录入时间": "识别时间", "开票日期": "开票日期", "金额": "价税合计"}
        sort_label = st.selectbox("排序方式", list(sort_options.keys()))
        sort_col = sort_options[sort_label]
        sort_asc = st.toggle("升序", value=False)

    display_df = df.copy()
    search_cols = [c for c in ['销售方', '发票号码', '发票代码'] if c in display_df.columns]
    
    # 执行搜索逻辑
    if query and search_cols:
        # 兼容空值搜索，防止报错
        mask = display_df[search_cols].fillna('').astype(str).apply(lambda x: x.str.contains(query, case=False)).any(axis=1)
        display_df = display_df[mask]
    
    # 执行排序逻辑
    if sort_col in display_df.columns:
        display_df = display_df.sort_values(by=sort_col, ascending=sort_asc)
    
    display_df["展示序号"] = range(1, len(display_df) + 1)
    st.subheader(f"📌 {'全系统' if role == 'admin' else '我的'}发票列表")

    if 'master_select' not in st.session_state:
        st.session_state.master_select = False

    col_sel, col_del, col_space = st.columns([1, 1, 2])
    with col_sel:
        select_all = st.checkbox("全选/反选", value=st.session_state.master_select, key="sel_all")
    with col_del:
        delete_btn = st.button("🗑️ 删除选中", type="secondary", use_container_width=True)

    editable_df = display_df.copy()
    editable_df.insert(0, "选择删除", select_all)

    # 渲染可交互数据表
    edited_df = st.data_editor(
        editable_df,
        height=450,
        width='stretch',
        hide_index=True,
        column_config={
            "选择删除": st.column_config.CheckboxColumn("选择", default=False),
            "展示序号": st.column_config.NumberColumn("序号", disabled=True),
            "价税合计": st.column_config.NumberColumn("价税合计", format="￥%.2f", disabled=True),
        },
        disabled=[c for c in editable_df.columns if c != "选择删除"],
        key="data_table"
    )

    # 执行批量删除逻辑
    if delete_btn:
        ids_to_delete = edited_df.index[edited_df["选择删除"]].tolist()
        if ids_to_delete:
            with st.spinner("清理中..."):
                success = sum(1 for rid in ids_to_delete if db.delete_by_id(int(rid)))
            if success:
                st.toast(f"成功删除 {success} 条记录", icon="✅")
                st.session_state.master_select = False
                st.rerun()
        else:
            st.warning("请先勾选需要删除的行")

    # 导出功能
    st.divider()
    export_data = display_df.copy().rename(columns={"展示序号": "序号"})
    csv_data = export_data.to_csv(index=False).encode('utf-8-sig')
    st.download_button(
        label="💾 导出当前列表为 CSV",
        data=csv_data,
        file_name=f"invoice_data_{datetime.now().strftime('%Y%m%d')}.csv",
        mime='text/csv',
        type="primary"
    )