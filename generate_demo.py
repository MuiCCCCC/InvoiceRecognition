# generate_demo.py
import sqlite3
import random
from datetime import datetime, timedelta
import os

def generate_mock_data():
    print("正在生成答辩演示数据...")
    
    # 连接数据库
    db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "database", "invoices.db")
    if not os.path.exists(db_path):
        print("❌ 找不到数据库文件，请先运行 app.py 并注册一个账号。")
        return

    conn = sqlite3.connect(db_path)
    
    # 获取系统中第一个管理员或用户的 ID
    user = conn.execute("SELECT id FROM users LIMIT 1").fetchone()
    if not user:
        print("❌ 数据库中没有用户！请先在网页端注册或登录 admin 账号。")
        return
    user_id = user[0]

    # 模拟真实的企业开票方
    vendors = ["阿里云计算有限公司", "京东世纪贸易有限公司", "滴滴出行科技有限公司", 
               "中国石油化工股份有限公司", "星巴克咖啡有限公司", "得力办公用品", 
               "顺丰速运有限公司", "美团科技有限公司", "中国联合网络通信"]

    # 生成过去 15 天的数据
    insert_count = 0
    for i in range(15, -1, -1):
        # 随机每天产生 1 到 4 张发票
        for _ in range(random.randint(1, 4)):
            # 伪造过去的时间
            fake_time = datetime.now() - timedelta(days=i, hours=random.randint(1, 8))
            date_str = fake_time.strftime("%Y-%m-%d %H:%M:%S")
            invoice_date = fake_time.strftime("%Y年%m月%d日")
            
            # 随机金额和商家
            amount = round(random.uniform(50.0, 3500.0), 2)
            vendor = random.choice(vendors)
            
            # 伪造代码和号码
            code = f"011002200{random.randint(100,999)}"
            num = f"88{random.randint(100000,999999)}"

            conn.execute("""
                INSERT INTO invoice_records 
                (user_id, invoice_code, invoice_number, invoice_date, vendor_name, total_amount, create_time) 
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (user_id, code, num, invoice_date, vendor, amount, date_str))
            
            insert_count += 1

    conn.commit()
    conn.close()
    print(f"✅ 成功插入 {insert_count} 条历史演示发票记录！")
    print("现在请刷新网页，查看震撼的图表效果吧！")

if __name__ == "__main__":
    generate_mock_data()