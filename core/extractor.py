import re

class InvoiceExtractor:
    """
    财务信息提取模块
    设计思想：采用“语义块锚定”技术。OCR输出的是无序文本，本类通过正则表达式提取特征，
    并通过财务逻辑（如最大值即合计）实现自动纠错，解决文字粘连和识别偏差。
    """
    def __init__(self):
        # --- 核心设计 1：定义财务特征正则表达式 ---
        # 答辩点：利用固定格式过滤干扰。发票代码和号码长度固定，是极好的锚点。
        self.reg_code = r'(\d{10,12})'    # 代码：增值税发票通常为10或12位
        self.reg_number = r'(\d{8})'      # 号码：全国统一为8位
        self.reg_date = r'(\d{4}[年-]\d{1,2}[月-]\d{1,2}日?)' # 兼容多种日期格式
        self.reg_amount = r'(\d+\.\d{2})'  # 金额锚点：强制匹配两位小数，排除单价和数量干扰

    def clean_line(self, text):
        """
        数据清洗（预处理环节）
        设计思想：OCR识别密文区常有乱码，利用正则只保留汉字、字母、数字和关键符号，提高匹配率。
        """
        if not text: return ""
        return re.sub(r'[^\u4e00-\u9fa5a-zA-Z0-9\.\-\:\：]', '', text)

    def extract(self, text_list):
        """
        核心提取算法逻辑
        """
        # 1. 文本规范化
        cleaned_lines = [self.clean_line(line) for line in text_list]
        full_text = " ".join(cleaned_lines)
        
        results = {
            "发票代码": "未检测", "发票号码": "未检测", "开票日期": "未检测",
            "购货单位": "未检测", "不含税金额": "0.00", "价税合计": "0.00"
        }

        # 2. 标识提取（基于长度特征）
        # 先找代码再找号码，通过逻辑判断避免将代码的后8位识别为号码。
        all_codes = re.findall(self.reg_code, full_text)
        if all_codes:
            results["发票代码"] = all_codes[0]
            
        all_nums = re.findall(self.reg_number, full_text)
        for num in all_nums:
            if num not in results["发票代码"]: # 鲁棒性检查：确保号码不是代码的一部分
                results["发票号码"] = num
                break

        # 3. 日期提取
        date_match = re.search(self.reg_date, full_text)
        if date_match:
            results["开票日期"] = date_match.group(1).replace(" ", "")

        # 4. 语义锚定：购货单位提取
        # 设计思想：不查找固定位置，而是查找“关键词锚点”。
        for line in cleaned_lines:
            if any(k in line for k in ["公司", "中心", "学校", "厂", "店", "有限"]):
                # 剔除干扰：利用正则去掉可能粘连在公司名后的15-18位纳税人识别号
                name = re.sub(r'\d{15,}', '', line)
                # 提取主体：取冒号后面的内容，应对“购货单位：XXXX”的情况
                name = re.split(r'[:：]', name)[-1]
                if len(name) > 4: 
                    results["购货单位"] = name
                    break

        # 5. 【重难点】金额博弈算法逻辑
        # 这里是本系统的创新点。不依赖位置，而是依赖财务逻辑纠错。
        amounts = []
        # 5.1 语义定位：通过关键词（如“￥”）初步锁定金额
        for line in cleaned_lines:
            found_amt = re.search(self.reg_amount, line)
            if found_amt:
                val = float(found_amt.group(1))
                amounts.append(val)
                # 强特征匹配：如果行内包含“价税合计”，则直接锁定
                if any(k in line for k in ["价税合计", "小写", "¥", "￥"]):
                    results["价税合计"] = f"{val:.2f}"
                elif "合计" in line and "价税" not in line:
                    results["不含税金额"] = f"{val:.2f}"

        # 5.2 启发式兜底逻辑
        # 如果关键词识别失败（OCR漏字），利用“最大值即总额”的原则进行逻辑判定
        if not amounts:
            raw_nums = re.findall(r'\d+', full_text)
            potential_amts = [float(n) for n in raw_nums if 1 < len(n) < 10]
            if potential_amts: amounts = potential_amts

        if amounts:
            # 排序后，最大的一定是价税合计（财务常识）
            unique_amts = sorted(list(set(amounts)), reverse=True)
            if results["价税合计"] == "0.00":
                results["价税合计"] = f"{unique_amts[0]:.2f}"
            
            # 第二大的通常是不含税金额
            if results["不含税金额"] == "0.00":
                if len(unique_amts) > 1:
                    results["不含税金额"] = f"{unique_amts[1]:.2f}"
                else:
                    results["不含税金额"] = results["价税合计"]

        # 5.3 终极校验：通过大小关系逻辑纠错
        # 防止将税额误认为是不含税金额，确保系统输出符合会计平衡公式
        try:
            if float(results["不含税金额"]) > float(results["价税合计"]):
                results["不含税金额"], results["价税合计"] = results["价税合计"], results["不含税金额"]
        except: pass

        return results