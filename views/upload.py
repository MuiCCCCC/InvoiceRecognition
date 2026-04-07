# views/upload.py
import streamlit as st
import cv2
import numpy as np
import time
import pandas as pd

def render_page(engine, db, extractor, user_id):
    st.header("⚡ 发票批量智能录入")
    st.markdown("一次拖入多张发票图片，系统自动识别关键信息并入库，无需人工逐条录入。")

    # UI 步骤展示
    step_col1, step_col2, step_col3 = st.columns(3)
    with step_col1:
        st.markdown("<span class='step-badge'>STEP 1</span> 选择待录入图片", unsafe_allow_html=True)
    with step_col2:
        st.markdown("<span class='step-badge'>STEP 2</span> 一键启动批量识别", unsafe_allow_html=True)
    with step_col3:
        st.markdown("<span class='step-badge'>STEP 3</span> 查阅结构化结果", unsafe_allow_html=True)
    
    files = st.file_uploader(
        "上传发票图像 (支持 JPG, PNG, JPEG)", 
        type=["jpg", "png", "jpeg"], 
        accept_multiple_files=True
    )
    
    if files:
        st.write(f"📂 已加入识别队列的发票: **{len(files)}** 张")
        if st.button("🚀 开始批量识别", type="primary"):
            progress_bar = st.progress(0)
            status_msg = st.empty()
            batch_results = []
            failed_files = []
            start_time = time.time()
            
            for i, file in enumerate(files):
                status_msg.text(f"正在处理 ({i+1}/{len(files)}): {file.name}")
                try:
                    # 读取图片
                    file_bytes = np.asarray(bytearray(file.read()), dtype=np.uint8)
                    img = cv2.imdecode(file_bytes, 1)
                    if img is None: raise ValueError("图像解码失败")
                    
                    # 转换颜色空间并执行 OCR
                    rgb_img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
                    raw_texts = engine.run_ocr(rgb_img)
                    
                    # 提取关键字段
                    info = extractor.extract(raw_texts)
                    
                    # 【核心修改点】将识别结果存入数据库，并传入 user_id 建立关联
                    db.add_record(info, user_id)

                    batch_results.append({
                        "文件名": file.name,
                        "金额": info.get("价税合计", "0.00"),
                        "购货单位": info.get("购货单位", "识别失败")
                    })
                except Exception as e:
                    failed_files.append({"文件名": file.name, "原因": str(e)})

                progress_bar.progress((i + 1) / len(files))
            
            duration = time.time() - start_time
            status_msg.empty()

            if batch_results:
                st.success(f"🎉 识别完成！成功入库 {len(batch_results)} 张发票，用时 {duration:.2f} 秒。")
                if failed_files:
                    st.warning(f"有 {len(failed_files)} 张发票识别异常，请检查图片质量。")
                
                # 展示本次识别的简要清单
                st.subheader("📋 本次识别清单")
                st.dataframe(pd.DataFrame(batch_results), use_container_width=True)