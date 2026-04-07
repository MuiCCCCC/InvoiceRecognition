from paddleocr import PaddleOCR
import streamlit as st

class OCREngine:
    """
    专门负责 OCR 模型的加载与推理
    实现高内聚：所有模型相关的配置（如 GPU、语言、路径）都在这里修改
    """
    def __init__(self):
        self.model = self._load_model()

    @st.cache_resource
    def _load_model(_self):
        # 修复报错：移除了 show_log 等在新版本 PaddleOCR 中会报错的参数
        # 仅保留 lang="ch"，PaddleOCR 会自动检测并使用最佳配置（如 GPU）
        return PaddleOCR(lang="ch")

    def run_ocr(self, img_rgb):
        # 统一使用 PaddleOCR 官方推荐的 ocr 接口
        # 为兼容当前版本的 PaddleOCR，这里不再显式传递 cls 参数
        # 支持直接传入 numpy 图像数组
        result = self.model.ocr(img_rgb)
        raw_texts = []
        if result and result[0]:
            if isinstance(result[0], list):
                raw_texts = [line[1][0] for line in result[0]]
            elif isinstance(result[0], dict) and 'rec_texts' in result[0]:
                raw_texts = result[0]['rec_texts']
        return raw_texts