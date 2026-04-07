# views/dashboard.py
import streamlit as st
import pandas as pd

def render_page(db, user_id, role):
    st.header("📈 费用概览")
    
    # 从数据库获取统计数据
    df = db.get_dashboard_stats(user_id, role)
    
    if df.empty:
        st.info("暂无数据。请前往『发票批量录入』上传发票。")
        return

    # --- 1. 顶部核心指标 ---
    c1, c2 = st.columns(2)
    with c1:
        st.metric("累计处理发票", f"{len(df)} 张")
    with c2:
        total_sum = df['total_amount'].sum()
        st.metric("入账总金额", f"￥{total_sum:,.2f}")

    st.divider()

    # --- 2. 可视化图表区 ---
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("📊 每日报销录入趋势")
        try:
            # 转换日期格式并按天汇总
            df['日期'] = pd.to_datetime(df['create_time']).dt.date
            trend_df = df.groupby('日期')['total_amount'].sum().reset_index()
            
            # Streamlit 图表关键：必须将 X 轴字段设为 Index
            trend_df = trend_df.set_index('日期')
            
            # 绘图
            st.line_chart(trend_df)
        except Exception as e:
            st.error(f"趋势图生成失败: {e}")

    with col2:
        st.subheader("🏢 费用主要流向 (Top 5)")
        try:
            # 过滤无效销售方
            valid_df = df[~df['vendor_name'].isin(['---', '未检测', '识别失败', ''])]
            
            if not valid_df.empty:
                # 按销售方汇总金额并取前5
                vendor_df = valid_df.groupby('vendor_name')['total_amount'].sum().sort_values(ascending=False).head(5).reset_index()
                
                # Streamlit 图表关键：将销售方名称设为 Index
                vendor_df = vendor_df.set_index('vendor_name')
                
                # 绘图
                st.bar_chart(vendor_df)
            else:
                st.caption("暂无有效的销售方统计数据")
        except Exception as e:
            st.error(f"流向图生成失败: {e}")