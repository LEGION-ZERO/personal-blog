"""
初始化数据库并添加示例数据
"""
from database import init_db, SessionLocal
from models import Post
from datetime import datetime

def init_sample_data():
    """添加示例博客文章"""
    init_db()
    db = SessionLocal()
    
    try:
        # 检查是否已有数据
        if db.query(Post).count() > 0:
            print("数据库中已有数据，跳过初始化。")
            return
        
        # 创建示例文章
        sample_posts = [
            Post(
                title="欢迎来到我的博客",
                subtitle="这是我的第一篇博客文章",
                content="""欢迎来到我的个人博客！这里是我分享生活、记录成长的地方。

我热爱编程、阅读和写作，希望通过这个平台与大家分享我的想法和经验。

这个博客系统基于 FastAPI 和 StartBootstrap 构建，具有以下特点：
- 简洁美观的界面设计
- 响应式布局，支持各种设备
- 完整的博客功能
- RESTful API 接口

如果你有任何问题或建议，欢迎通过联系页面与我取得联系。""",
                author="Admin",
                created_at=datetime.utcnow()
            ),
            Post(
                title="FastAPI 学习笔记",
                subtitle="快速构建高性能 Web 应用",
                content="""FastAPI 是一个现代、快速的 Web 框架，用于构建 API。

主要特点：
- 高性能：基于 Starlette 和 Pydantic
- 自动生成 API 文档
- 类型提示支持
- 异步支持

FastAPI 非常适合构建现代化的 Web 应用和 API 服务。""",
                author="Admin",
                created_at=datetime.utcnow()
            ),
            Post(
                title="Python 编程技巧",
                subtitle="提升代码质量的实用技巧",
                content="""Python 是一门优雅且强大的编程语言。以下是一些实用的编程技巧：

1. 使用列表推导式简化代码
2. 利用装饰器增强函数功能
3. 使用上下文管理器管理资源
4. 合理使用生成器节省内存

掌握这些技巧可以让你的代码更加 Pythonic。""",
                author="Admin",
                created_at=datetime.utcnow()
            )
        ]
        
        for post in sample_posts:
            db.add(post)
        
        db.commit()
        print(f"成功添加 {len(sample_posts)} 篇示例文章！")
        
    except Exception as e:
        db.rollback()
        print(f"初始化数据时出错：{e}")
    finally:
        db.close()

if __name__ == "__main__":
    init_sample_data()

