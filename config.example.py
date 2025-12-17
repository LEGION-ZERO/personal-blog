"""
配置文件示例
复制此文件为 config.py 并修改配置
"""

# 管理员凭据
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "your_secure_password_here"  # 请修改为强密码！

# 数据库配置
DATABASE_URL = "sqlite:///./blog.db"

# 会话密钥（用于加密会话）
# 生产环境中应该使用环境变量或密钥管理服务
SESSION_SECRET_KEY = None  # 如果为 None，将自动生成随机密钥

