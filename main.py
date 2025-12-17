from fastapi import FastAPI, Request, Form, Depends, HTTPException, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware
from jinja2 import Environment, FileSystemLoader
from sqlalchemy.orm import Session
from typing import Optional
from pydantic import BaseModel
from datetime import datetime
import os
import secrets
from urllib.parse import quote

from database import init_db, get_db
from models import Post, ContactMessage, Comment, Admin

# 初始化FastAPI应用
app = FastAPI(title="个人博客", description="基于FastAPI的个人博客系统")

# 添加会话中间件（使用随机密钥）
app.add_middleware(SessionMiddleware, secret_key=secrets.token_urlsafe(32))

# 默认管理员凭据（首次运行时创建）
DEFAULT_ADMIN_USERNAME = "admin"
DEFAULT_ADMIN_PASSWORD = "admin123"

# 挂载静态文件
app.mount("/static", StaticFiles(directory="static"), name="static")

# 初始化Jinja2模板
jinja_env = Environment(loader=FileSystemLoader("templates"))


def render_template(template_name: str, request: Request, **kwargs):
    """渲染模板的辅助函数"""
    template = jinja_env.get_template(template_name)
    return HTMLResponse(template.render(request=request, **kwargs))

# 初始化数据库
init_db()


def init_admin_user():
    """初始化管理员用户（如果不存在）"""
    from database import SessionLocal
    db = SessionLocal()
    try:
        admin = db.query(Admin).filter(Admin.username == DEFAULT_ADMIN_USERNAME).first()
        if not admin:
            admin = Admin(
                username=DEFAULT_ADMIN_USERNAME,
                password=DEFAULT_ADMIN_PASSWORD
            )
            db.add(admin)
            db.commit()
            print(f"已创建默认管理员账户: {DEFAULT_ADMIN_USERNAME}")
    except Exception as e:
        print(f"初始化管理员账户时出错: {e}")
        db.rollback()
    finally:
        db.close()


# 初始化管理员账户
init_admin_user()


# ========== 身份验证 ==========

def check_login(request: Request) -> bool:
    """检查用户是否已登录"""
    return request.session.get("authenticated", False)


def require_login(request: Request, redirect_to_login: bool = True):
    """要求用户登录，未登录则重定向到登录页或抛出异常"""
    if not check_login(request):
        if redirect_to_login:
            raise HTTPException(
                status_code=status.HTTP_307_TEMPORARY_REDIRECT,
                headers={"Location": "/login"}
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="需要登录"
            )


# Pydantic模型用于API
class PostCreate(BaseModel):
    title: str
    subtitle: Optional[str] = None
    content: str
    category: Optional[str] = None
    author: str = "Admin"


class PostUpdate(BaseModel):
    title: Optional[str] = None
    subtitle: Optional[str] = None
    content: Optional[str] = None
    category: Optional[str] = None
    author: Optional[str] = None


# ========== 页面路由 ==========

@app.get("/", response_class=HTMLResponse)
async def index(
    request: Request,
    page: int = 1,
    category: Optional[str] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """首页 - 显示博客文章列表（支持分页、分类筛选和搜索）"""
    posts_per_page = 5
    
    # 构建查询
    query = db.query(Post)
    
    # 分类筛选
    if category:
        query = query.filter(Post.category == category)
    
    # 搜索功能（标题或内容）
    if search:
        search_term = f"%{search}%"
        query = query.filter(
            (Post.title.like(search_term)) | (Post.content.like(search_term))
        )
    
    # 获取总数
    total_posts = query.count()
    total_pages = (total_posts + posts_per_page - 1) // posts_per_page if total_posts > 0 else 1
    
    # 确保页码在有效范围内
    page = max(1, min(page, total_pages))
    
    # 计算偏移量
    offset = (page - 1) * posts_per_page
    
    # 获取当前页的文章
    posts = query.order_by(Post.created_at.desc()).offset(offset).limit(posts_per_page).all()
    
    # 获取所有分类（用于分类筛选）
    all_categories = db.query(Post.category).distinct().filter(Post.category.isnot(None)).all()
    categories = [cat[0] for cat in all_categories if cat[0]]
    
    return render_template(
        "index.html",
        request,
        posts=posts,
        current_page=page,
        total_pages=total_pages,
        total_posts=total_posts,
        has_next=page < total_pages,
        has_prev=page > 1,
        categories=categories,
        current_category=category,
        search_term=search
    )


@app.get("/post/{post_id}", response_class=HTMLResponse)
async def post_detail(request: Request, post_id: int, db: Session = Depends(get_db)):
    """文章详情页"""
    post = db.query(Post).filter(Post.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="文章不存在")
    
    # 获取该文章的所有顶级评论（不包括回复）
    comments = db.query(Comment).filter(
        Comment.post_id == post_id,
        Comment.parent_id == None
    ).order_by(Comment.created_at.desc()).all()
    
    # 为每个评论加载回复
    for comment in comments:
        comment.replies_list = db.query(Comment).filter(
            Comment.parent_id == comment.id
        ).order_by(Comment.created_at.asc()).all()
    
    is_admin = check_login(request)
    return render_template("post.html", request, post=post, comments=comments, is_admin=is_admin)


@app.get("/about", response_class=HTMLResponse)
async def about(request: Request):
    """关于页面"""
    return render_template("about.html", request)


@app.get("/contact", response_class=HTMLResponse)
async def contact_get(request: Request):
    """联系页面 - GET请求"""
    return render_template("contact.html", request)


@app.post("/contact", response_class=HTMLResponse)
async def contact_post(
    request: Request,
    name: str = Form(...),
    email: str = Form(...),
    phone: Optional[str] = Form(None),
    message: str = Form(...),
    db: Session = Depends(get_db)
):
    """处理联系表单提交"""
    try:
        contact_message = ContactMessage(
            name=name,
            email=email,
            phone=phone,
            message=message
        )
        db.add(contact_message)
        db.commit()
        return render_template(
            "contact.html",
            request,
            message="消息发送成功！我会尽快回复您。",
            message_type="success"
        )
    except Exception as e:
        db.rollback()
        return render_template(
            "contact.html",
            request,
            message=f"发送失败：{str(e)}",
            message_type="error"
        )


# ========== 评论相关路由 ==========

@app.post("/post/{post_id}/comment", response_class=HTMLResponse)
async def add_comment(
    request: Request,
    post_id: int,
    author_name: str = Form(...),
    email: Optional[str] = Form(None),
    content: str = Form(...),
    db: Session = Depends(get_db)
):
    """添加评论（游客）"""
    post = db.query(Post).filter(Post.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="文章不存在")
    
    try:
        comment = Comment(
            post_id=post_id,
            parent_id=None,  # 顶级评论
            author_name=author_name,
            email=email,
            content=content,
            is_admin=0
        )
        db.add(comment)
        db.commit()
        db.refresh(comment)
        
        # 重定向回文章页面
        return RedirectResponse(url=f"/post/{post_id}#comment-{comment.id}", status_code=status.HTTP_302_FOUND)
    except Exception as e:
        db.rollback()
        # 获取评论用于显示
        comments = db.query(Comment).filter(
            Comment.post_id == post_id,
            Comment.parent_id == None
        ).order_by(Comment.created_at.desc()).all()
        for comment in comments:
            comment.replies_list = db.query(Comment).filter(
                Comment.parent_id == comment.id
            ).order_by(Comment.created_at.asc()).all()
        
        is_admin = check_login(request)
        return render_template(
            "post.html",
            request,
            post=post,
            comments=comments,
            is_admin=is_admin,
            message=f"评论提交失败：{str(e)}",
            message_type="error"
        )


@app.post("/post/{post_id}/comment/{comment_id}/reply", response_class=HTMLResponse)
async def reply_comment(
    request: Request,
    post_id: int,
    comment_id: int,
    content: str = Form(...),
    db: Session = Depends(get_db)
):
    """管理员回复评论"""
    if not check_login(request):
        return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)
    
    post = db.query(Post).filter(Post.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="文章不存在")
    
    parent_comment = db.query(Comment).filter(Comment.id == comment_id).first()
    if not parent_comment:
        raise HTTPException(status_code=404, detail="评论不存在")
    
    try:
        reply = Comment(
            post_id=post_id,
            parent_id=comment_id,
            author_name="管理员",
            email=None,
            content=content,
            is_admin=1
        )
        db.add(reply)
        db.commit()
        db.refresh(reply)
        
        # 重定向回文章页面
        return RedirectResponse(url=f"/post/{post_id}#comment-{comment_id}", status_code=status.HTTP_302_FOUND)
    except Exception as e:
        db.rollback()
        # 获取评论用于显示
        comments = db.query(Comment).filter(
            Comment.post_id == post_id,
            Comment.parent_id == None
        ).order_by(Comment.created_at.desc()).all()
        for comment in comments:
            comment.replies_list = db.query(Comment).filter(
                Comment.parent_id == comment.id
            ).order_by(Comment.created_at.asc()).all()
        
        return render_template(
            "post.html",
            request,
            post=post,
            comments=comments,
            is_admin=True,
            message=f"回复失败：{str(e)}",
            message_type="error"
        )


# ========== 登录/登出路由 ==========

@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    """登录页面"""
    # 如果已登录，重定向到管理后台
    if check_login(request):
        return RedirectResponse(url="/admin", status_code=status.HTTP_302_FOUND)
    
    # 从查询参数获取消息（用于密码修改成功后的提示）
    message = request.query_params.get("message")
    message_type = request.query_params.get("message_type", "info")
    
    return render_template("login.html", request, message=message, message_type=message_type)


@app.post("/login", response_class=HTMLResponse)
async def login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    """处理登录"""
    admin = db.query(Admin).filter(Admin.username == username).first()
    if admin and admin.password == password:
        request.session["authenticated"] = True
        request.session["username"] = username
        request.session["admin_id"] = admin.id
        return RedirectResponse(url="/admin", status_code=status.HTTP_302_FOUND)
    else:
        return render_template(
            "login.html",
            request,
            message="用户名或密码错误！",
            message_type="error"
        )


@app.get("/logout")
async def logout(request: Request):
    """登出"""
    request.session.clear()
    return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)


# ========== 管理后台路由 ==========

@app.get("/admin", response_class=HTMLResponse)
async def admin(request: Request, db: Session = Depends(get_db)):
    """管理后台 - 显示创建表单和文章列表"""
    if not check_login(request):
        return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)
    posts = db.query(Post).order_by(Post.created_at.desc()).all()
    # 获取留言总数和评论总数
    total_messages = db.query(ContactMessage).count()
    total_comments = db.query(Comment).count()
    # 获取所有分类（用于下拉提示）
    all_categories = db.query(Post.category).distinct().filter(Post.category.isnot(None)).all()
    categories = [cat[0] for cat in all_categories if cat[0]]
    return render_template("admin.html", request, posts=posts, total_messages=total_messages, total_comments=total_comments, categories=categories)


@app.post("/admin/create", response_class=HTMLResponse)
async def admin_create(
    request: Request,
    title: str = Form(...),
    subtitle: Optional[str] = Form(None),
    content: str = Form(...),
    category: Optional[str] = Form(None),
    author: str = Form("Admin"),
    db: Session = Depends(get_db)
):
    """创建新文章"""
    if not check_login(request):
        return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)
    try:
        db_post = Post(
            title=title,
            subtitle=subtitle,
            content=content,
            category=category if category else None,
            author=author
        )
        db.add(db_post)
        db.commit()
        db.refresh(db_post)
        posts = db.query(Post).order_by(Post.created_at.desc()).all()
        return render_template(
            "admin.html",
            request,
            posts=posts,
            message="文章创建成功！",
            message_type="success"
        )
    except Exception as e:
        db.rollback()
        posts = db.query(Post).order_by(Post.created_at.desc()).all()
        return render_template(
            "admin.html",
            request,
            posts=posts,
            message=f"创建失败：{str(e)}",
            message_type="error"
        )


@app.get("/admin/edit/{post_id}", response_class=HTMLResponse)
async def admin_edit_get(request: Request, post_id: int, db: Session = Depends(get_db)):
    """编辑文章页面"""
    if not check_login(request):
        return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)
    post = db.query(Post).filter(Post.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="文章不存在")
    # 获取所有分类（用于下拉提示）
    all_categories = db.query(Post.category).distinct().filter(Post.category.isnot(None)).all()
    categories = [cat[0] for cat in all_categories if cat[0]]
    return render_template("admin_edit.html", request, post=post, categories=categories)


@app.post("/admin/edit/{post_id}", response_class=HTMLResponse)
async def admin_edit_post(
    request: Request,
    post_id: int,
    title: str = Form(...),
    subtitle: Optional[str] = Form(None),
    content: str = Form(...),
    category: Optional[str] = Form(None),
    author: str = Form("Admin"),
    db: Session = Depends(get_db)
):
    """更新文章"""
    if not check_login(request):
        return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)
    try:
        db_post = db.query(Post).filter(Post.id == post_id).first()
        if not db_post:
            raise HTTPException(status_code=404, detail="文章不存在")
        
        db_post.title = title
        db_post.subtitle = subtitle
        db_post.content = content
        db_post.category = category if category else None
        db_post.author = author
        db_post.updated_at = datetime.utcnow()
        
        db.commit()
        db.refresh(db_post)
        return render_template(
            "admin_edit.html",
            request,
            post=db_post,
            message="文章更新成功！",
            message_type="success"
        )
    except Exception as e:
        db.rollback()
        post = db.query(Post).filter(Post.id == post_id).first()
        if not post:
            raise HTTPException(status_code=404, detail="文章不存在")
        return render_template(
            "admin_edit.html",
            request,
            post=post,
            message=f"更新失败：{str(e)}",
            message_type="error"
        )


@app.post("/admin/delete/{post_id}", response_class=HTMLResponse)
async def admin_delete(request: Request, post_id: int, db: Session = Depends(get_db)):
    """删除文章"""
    if not check_login(request):
        return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)
    try:
        db_post = db.query(Post).filter(Post.id == post_id).first()
        if not db_post:
            raise HTTPException(status_code=404, detail="文章不存在")
        
        db.delete(db_post)
        db.commit()
        
        posts = db.query(Post).order_by(Post.created_at.desc()).all()
        return render_template(
            "admin.html",
            request,
            posts=posts,
            message="文章删除成功！",
            message_type="success"
        )
    except Exception as e:
        db.rollback()
        posts = db.query(Post).order_by(Post.created_at.desc()).all()
        return render_template(
            "admin.html",
            request,
            posts=posts,
            message=f"删除失败：{str(e)}",
            message_type="error"
        )


# ========== 留言管理路由 ==========

@app.get("/admin/messages", response_class=HTMLResponse)
async def admin_messages(request: Request, all: bool = False, db: Session = Depends(get_db)):
    """查看留言列表"""
    if not check_login(request):
        return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)
    
    if all:
        messages = db.query(ContactMessage).order_by(ContactMessage.created_at.desc()).all()
    else:
        # 默认只显示最近20条
        messages = db.query(ContactMessage).order_by(ContactMessage.created_at.desc()).limit(20).all()
    
    total_messages = db.query(ContactMessage).count()
    return render_template(
        "messages.html",
        request,
        messages=messages,
        total_messages=total_messages
    )


@app.post("/admin/messages/delete/{message_id}", response_class=HTMLResponse)
async def admin_delete_message(request: Request, message_id: int, db: Session = Depends(get_db)):
    """删除留言"""
    if not check_login(request):
        return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)
    
    try:
        db_message = db.query(ContactMessage).filter(ContactMessage.id == message_id).first()
        if not db_message:
            raise HTTPException(status_code=404, detail="留言不存在")
        
        db.delete(db_message)
        db.commit()
        
        messages = db.query(ContactMessage).order_by(ContactMessage.created_at.desc()).limit(20).all()
        total_messages = db.query(ContactMessage).count()
        return render_template(
            "messages.html",
            request,
            messages=messages,
            total_messages=total_messages,
            message="留言删除成功！",
            message_type="success"
        )
    except Exception as e:
        db.rollback()
        messages = db.query(ContactMessage).order_by(ContactMessage.created_at.desc()).limit(20).all()
        total_messages = db.query(ContactMessage).count()
        return render_template(
            "messages.html",
            request,
            messages=messages,
            total_messages=total_messages,
            message=f"删除失败：{str(e)}",
            message_type="error"
        )


# ========== 评论管理路由 ==========

@app.get("/admin/comments", response_class=HTMLResponse)
async def admin_comments(request: Request, db: Session = Depends(get_db)):
    """评论管理页面"""
    if not check_login(request):
        return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)
    
    # 获取所有评论（包括回复）
    comments = db.query(Comment).order_by(Comment.created_at.desc()).limit(50).all()
    
    # 为每个评论加载关联的文章信息
    for comment in comments:
        comment.post_title = db.query(Post).filter(Post.id == comment.post_id).first().title if db.query(Post).filter(Post.id == comment.post_id).first() else "文章已删除"
    
    total_comments = db.query(Comment).count()
    return render_template(
        "admin_comments.html",
        request,
        comments=comments,
        total_comments=total_comments
    )


@app.post("/admin/comments/delete/{comment_id}", response_class=HTMLResponse)
async def admin_delete_comment(request: Request, comment_id: int, db: Session = Depends(get_db)):
    """删除评论"""
    if not check_login(request):
        return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)
    
    try:
        comment = db.query(Comment).filter(Comment.id == comment_id).first()
        if not comment:
            raise HTTPException(status_code=404, detail="评论不存在")
        
        post_id = comment.post_id
        
        # 删除评论（级联删除回复）
        db.delete(comment)
        db.commit()
        
        # 重定向到评论管理页面
        comments = db.query(Comment).order_by(Comment.created_at.desc()).limit(50).all()
        for c in comments:
            c.post_title = db.query(Post).filter(Post.id == c.post_id).first().title if db.query(Post).filter(Post.id == c.post_id).first() else "文章已删除"
        
        total_comments = db.query(Comment).count()
        return render_template(
            "admin_comments.html",
            request,
            comments=comments,
            total_comments=total_comments,
            message="评论删除成功！",
            message_type="success"
        )
    except Exception as e:
        db.rollback()
        comments = db.query(Comment).order_by(Comment.created_at.desc()).limit(50).all()
        for c in comments:
            c.post_title = db.query(Post).filter(Post.id == c.post_id).first().title if db.query(Post).filter(Post.id == c.post_id).first() else "文章已删除"
        
        total_comments = db.query(Comment).count()
        return render_template(
            "admin_comments.html",
            request,
            comments=comments,
            total_comments=total_comments,
            message=f"删除失败：{str(e)}",
            message_type="error"
        )


# ========== 密码管理路由 ==========

@app.get("/admin/change-password", response_class=HTMLResponse)
async def change_password_page(request: Request, db: Session = Depends(get_db)):
    """修改密码页面"""
    if not check_login(request):
        return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)
    
    # 优先使用 admin_id，如果没有则使用用户名查找
    admin_id = request.session.get("admin_id")
    username = request.session.get("username")
    
    if admin_id:
        admin = db.query(Admin).filter(Admin.id == admin_id).first()
    elif username:
        admin = db.query(Admin).filter(Admin.username == username).first()
        # 如果通过用户名找到，更新 session 中的 admin_id
        if admin:
            request.session["admin_id"] = admin.id
    else:
        admin = None
    
    if not admin:
        return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)
    
    return render_template("change_password.html", request, admin=admin)


@app.post("/admin/change-password", response_class=HTMLResponse)
async def change_password(
    request: Request,
    old_password: str = Form(...),
    new_password: str = Form(...),
    confirm_password: str = Form(...),
    db: Session = Depends(get_db)
):
    """处理密码修改"""
    if not check_login(request):
        return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)
    
    # 优先使用 admin_id，如果没有则使用用户名查找
    admin_id = request.session.get("admin_id")
    username = request.session.get("username")
    
    if admin_id:
        admin = db.query(Admin).filter(Admin.id == admin_id).first()
    elif username:
        admin = db.query(Admin).filter(Admin.username == username).first()
        # 如果通过用户名找到，更新 session 中的 admin_id
        if admin:
            request.session["admin_id"] = admin.id
    else:
        admin = None
    
    if not admin:
        return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)
    
    # 验证旧密码
    if admin.password != old_password:
        return render_template(
            "change_password.html",
            request,
            admin=admin,
            message="旧密码错误！",
            message_type="error"
        )
    
    # 验证新密码
    if new_password != confirm_password:
        return render_template(
            "change_password.html",
            request,
            admin=admin,
            message="两次输入的新密码不一致！",
            message_type="error"
        )
    
    if len(new_password) < 6:
        return render_template(
            "change_password.html",
            request,
            admin=admin,
            message="新密码长度至少为6位！",
            message_type="error"
        )
    
    try:
        # 更新密码
        admin.password = new_password
        admin.updated_at = datetime.utcnow()
        db.commit()
        
        # 清除session，要求重新登录
        request.session.clear()
        
        # 重定向到登录页面，显示成功消息
        # 使用查询参数传递消息（因为session已清除）
        message = quote("密码修改成功，请重新登录", safe='')
        return RedirectResponse(
            url=f"/login?message={message}&message_type=success",
            status_code=status.HTTP_302_FOUND
        )
    except Exception as e:
        db.rollback()
        return render_template(
            "change_password.html",
            request,
            admin=admin,
            message=f"密码修改失败：{str(e)}",
            message_type="error"
        )


# ========== API路由 ==========

@app.get("/api/posts")
async def get_posts(skip: int = 0, limit: int = 10, db: Session = Depends(get_db)):
    """获取文章列表API"""
    posts = db.query(Post).order_by(Post.created_at.desc()).offset(skip).limit(limit).all()
    return {"posts": posts, "total": db.query(Post).count()}


@app.get("/api/posts/{post_id}")
async def get_post(post_id: int, db: Session = Depends(get_db)):
    """获取单篇文章API"""
    post = db.query(Post).filter(Post.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="文章不存在")
    return post


@app.post("/api/posts")
async def create_post(post: PostCreate, request: Request, db: Session = Depends(get_db)):
    """创建新文章API"""
    require_login(request)
    db_post = Post(
        title=post.title,
        subtitle=post.subtitle,
        content=post.content,
        author=post.author
    )
    db.add(db_post)
    db.commit()
    db.refresh(db_post)
    return {"message": "文章创建成功", "post": db_post}


@app.put("/api/posts/{post_id}")
async def update_post(post_id: int, post: PostUpdate, request: Request, db: Session = Depends(get_db)):
    """更新文章API"""
    require_login(request)
    db_post = db.query(Post).filter(Post.id == post_id).first()
    if not db_post:
        raise HTTPException(status_code=404, detail="文章不存在")
    
    if post.title is not None:
        db_post.title = post.title
    if post.subtitle is not None:
        db_post.subtitle = post.subtitle
    if post.content is not None:
        db_post.content = post.content
    if post.author is not None:
        db_post.author = post.author
    
    db_post.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(db_post)
    return {"message": "文章更新成功", "post": db_post}


@app.delete("/api/posts/{post_id}")
async def delete_post(post_id: int, request: Request, db: Session = Depends(get_db)):
    """删除文章API"""
    require_login(request)
    db_post = db.query(Post).filter(Post.id == post_id).first()
    if not db_post:
        raise HTTPException(status_code=404, detail="文章不存在")
    
    db.delete(db_post)
    db.commit()
    return {"message": "文章删除成功"}


@app.get("/api/contact-messages")
async def get_contact_messages(skip: int = 0, limit: int = 10, db: Session = Depends(get_db)):
    """获取联系消息列表API"""
    messages = db.query(ContactMessage).order_by(ContactMessage.created_at.desc()).offset(skip).limit(limit).all()
    return {"messages": messages, "total": db.query(ContactMessage).count()}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
