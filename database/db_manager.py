import sqlite3
import pandas as pd
from datetime import datetime
import hashlib
import os
import logging

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class DBManager:
    """
    核心数据库管理模块
    支持多用户隔离（RBAC）、密码安全存储、发票数据持久化及统计分析。
    """
    def __init__(self, db_name="invoices.db"):
        # 确保数据库文件存放在当前文件所在的目录下
        current_dir = os.path.dirname(os.path.abspath(__file__))
        if not os.path.exists(current_dir):
            os.makedirs(current_dir)
            
        self.db_path = os.path.join(current_dir, db_name)
        self._init_db()

    def _get_connection(self):
        """建立数据库连接"""
        return sqlite3.connect(self.db_path)

    def _hash_password(self, password):
        """对密码进行 SHA-256 哈希加密，保障账户安全"""
        return hashlib.sha256(password.encode()).hexdigest()

    def _init_db(self):
        """初始化数据库表结构"""
        with self._get_connection() as conn:
            # 1. 用户表：存储账户、加密后的密码及角色
            conn.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    password TEXT NOT NULL,
                    role TEXT NOT NULL -- 'admin' 或 'user'
                )
            """)
            
            # 2. 发票记录表：增加 user_id 字段实现数据隔离
            conn.execute("""
                CREATE TABLE IF NOT EXISTS invoice_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    invoice_code TEXT,
                    invoice_number TEXT,
                    invoice_date TEXT,
                    vendor_name TEXT,
                    total_amount REAL,
                    create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(user_id) REFERENCES users(id)
                )
            """)
            
            # 3. 初始化默认管理员 (账号: admin, 密码: admin123)
            cursor = conn.cursor()
            cursor.execute("SELECT count(*) FROM users WHERE role='admin'")
            if cursor.fetchone()[0] == 0:
                admin_pwd = self._hash_password("admin123")
                conn.execute("INSERT INTO users (username, password, role) VALUES (?, ?, 'admin')", 
                             ("admin", admin_pwd))
            conn.commit()
            logging.info("数据库初始化完成")

    # ==================== 用户权限管理 ====================

    def verify_login(self, username, password):
        """验证登录"""
        hashed_pwd = self._hash_password(password)
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, username, role FROM users WHERE username=? AND password=?", 
                           (username, hashed_pwd))
            user = cursor.fetchone()
            if user:
                return {"id": user[0], "username": user[1], "role": user[2]}
            return None

    def register_user(self, username, password):
        """新用户注册"""
        try:
            hashed_pwd = self._hash_password(password)
            with self._get_connection() as conn:
                conn.execute("INSERT INTO users (username, password, role) VALUES (?, ?, 'user')", 
                             (username, hashed_pwd))
                conn.commit()
            return True, "注册成功"
        except sqlite3.IntegrityError:
            return False, "用户名已存在"

    def get_all_users(self):
        """管理员：获取所有普通用户列表"""
        query = "SELECT id, username, role FROM users WHERE role = 'user'"
        with self._get_connection() as conn:
            return pd.read_sql_query(query, conn)

    def delete_user(self, user_id):
        """管理员：级联删除用户及其数据，增加防误删保护"""
        try:
            with self._get_connection() as conn:
                # 【底层安全锁】：绝对不允许删除管理员账号
                role = conn.execute("SELECT role FROM users WHERE id=?", (user_id,)).fetchone()
                if role and role[0] == 'admin':
                    return False
                
                conn.execute("DELETE FROM invoice_records WHERE user_id=?", (user_id,))
                conn.execute("DELETE FROM users WHERE id=?", (user_id,))
                conn.commit()
            return True
        except Exception as e:
            logging.error(f"删除用户失败: {e}")
            return False

    def clear_all_invoices(self):
        """管理员专项接口：一键清空发票数据（不删账号）"""
        try:
            with self._get_connection() as conn:
                conn.execute("DELETE FROM invoice_records")
                conn.commit()
            return True
        except Exception as e:
            logging.error(f"清空数据失败: {e}")
            return False
    # ==================== 发票业务逻辑 ====================

    def add_record(self, info: dict, user_id: int):
        """写入结果并关联用户"""
        sql = """
            INSERT INTO invoice_records (
                user_id, invoice_code, invoice_number, invoice_date, vendor_name, total_amount
            ) VALUES (?, ?, ?, ?, ?, ?)
        """
        try:
            # 金额清洗
            amt_raw = str(info.get("价税合计", "0.00"))
            amount = float(amt_raw.replace(',', '').replace('￥', '').replace('¥', ''))
        except:
            amount = 0.0

        # 【核心修复】：兼容 extractor 提取的 "购货单位" 字段
        vendor = info.get("购货单位") or info.get("销售方") or "---"

        data = (
            user_id,
            info.get("发票代码", "---"),
            info.get("发票号码", "---"),
            info.get("开票日期", "---"),
            vendor,  # 存入正确的公司名称
            amount
        )
        
        with self._get_connection() as conn:
            conn.execute(sql, data)
            conn.commit()
    def fetch_all(self, user_id: int, role: str):
        """
        多权限数据拉取逻辑：
        - 管理员 (admin)：拉取全系统所有人的数据
        - 普通用户 (user)：仅拉取归属于自己的数据
        """
        if role == 'admin':
            # 管理员视角：增加一列显示所属用户名
            query = """
                SELECT 
                    r.id AS 序号, 
                    u.username AS 所属用户,
                    r.invoice_code AS 发票代码, 
                    r.invoice_number AS 发票号码, 
                    r.invoice_date AS 开票日期, 
                    r.vendor_name AS 销售方, 
                    r.total_amount AS 价税合计, 
                    r.create_time AS 识别时间 
                FROM invoice_records r
                JOIN users u ON r.user_id = u.id
                ORDER BY r.create_time DESC
            """
            params = ()
        else:
            # 用户视角
            query = """
                SELECT 
                    id AS 序号, 
                    invoice_code AS 发票代码, 
                    invoice_number AS 发票号码, 
                    invoice_date AS 开票日期, 
                    vendor_name AS 销售方, 
                    total_amount AS 价税合计, 
                    create_time AS 识别时间 
                FROM invoice_records 
                WHERE user_id = ?
                ORDER BY create_time DESC
            """
            params = (user_id,)

        try:
            with self._get_connection() as conn:
                return pd.read_sql_query(query, conn, params=params)
        except Exception as e:
            logging.error(f"查询失败: {e}")
            return pd.DataFrame()

    def delete_by_id(self, record_id: int):
        """根据 ID 删除单条发票记录"""
        try:
            with self._get_connection() as conn:
                conn.execute("DELETE FROM invoice_records WHERE id=?", (record_id,))
                conn.commit()
                return True
        except:
            return False

    def get_dashboard_stats(self, user_id: int, role: str):
        """
        获取仪表盘统计数据
        """
        if role == 'admin':
            query = "SELECT total_amount, create_time, vendor_name FROM invoice_records"
            params = ()
        else:
            query = "SELECT total_amount, create_time, vendor_name FROM invoice_records WHERE user_id = ?"
            params = (user_id,)

        with self._get_connection() as conn:
            return pd.read_sql_query(query, conn, params=params)