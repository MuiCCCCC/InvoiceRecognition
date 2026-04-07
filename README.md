# VAT-Invoice-OCR-System (增值税发票识别与管理系统)

🚀 **一款面向财务场景的、高隐私保护的离线发票识别管理方案。**

本项目是基于 **Python** 开发的工业级离线增值税发票识别系统。它不仅实现了高精度的 OCR 提取，还构建了完整的用户权限、数据可视化及历史管理模块，确保财务数据在“物理隔离”的环境下安全处理。

---

## 🌟 核心特性

* **🔒 全流程离线化**：基于物理隔离架构设计，图像处理、OCR 推理到数据库存储均在本地完成，杜绝敏感数据上云。
* **🏗️ 模块化架构**：采用清晰的层级设计（Core/Database/Views），各模块解耦，易于二次开发。
* **📊 企业级功能**：
    * **用户认证 (`auth.py`)**：内置登录与权限管理。
    * **可视化看板 (`dashboard.py`)**：发票数据自动统计与趋势展示。
    * **批量处理**：支持多张发票并发识别与自动查重。
* **🎯 高性能推理**：集成 PaddleOCR 推理框架，针对发票排版进行了正则与逻辑的双重优化。

---

## 📂 项目结构说明

根据系统功能，代码组织如下：

- **`core/`**：核心逻辑层。包含 OCR 推理引擎 (`engine.py`) 和发票数据提取逻辑 (`extractor.py`)。
- **`database/`**：数据持久化层。封装了 SQLite 的 CRUD 操作 (`db_manager.py`)。
- **`views/`**：UI 视图层。基于 Streamlit 开发的多页面应用，包含登录、看板、上传和管理模块。
- **`test/`**：自动化测试。包含对 OCR 逻辑的单元测试，确保系统稳定性。
- **`app.py`**：整个系统的启动入口。
- **`generate_demo.py`**：演示数据生成工具，方便快速预览看板功能。

---

## 🛠 技术栈

- **开发语言**: Python 3.9+
- **界面框架**: Streamlit
- **OCR 算法**: PaddleOCR (PP-OCRv4)
- **数据库**: SQLite3
- **环境管理**: Miniconda

---

##  🚀 快速开始

### 1. 环境初始化
```bash
conda create -n invoice_ocr python=3.9
conda activate invoice_ocr
pip install -r requirements.txt