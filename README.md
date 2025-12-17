# 个人博客系统

基于 FastAPI 和 StartBootstrap 的个人博客系统。

## 功能特性

- ✅ 博客文章列表展示
- ✅ 文章详情页
- ✅ 关于页面
- ✅ 联系表单
- ✅ **管理后台**（创建、编辑、删除文章）
- ✅ **身份验证**（登录/登出，保护管理后台）
- ✅ RESTful API 接口
- ✅ SQLite 数据库存储
- ✅ 响应式设计（基于 StartBootstrap）

## 安装步骤

1. **安装依赖**
   ```bash
   pip install -r requirements.txt
   ```

2. **初始化示例数据（可选）**
   ```bash
   python init_data.py
   ```
   这会创建数据库并添加3篇示例文章。

3. **运行应用**
   
   推荐使用以下任一方式：
   
   **方式一：使用 uvicorn（推荐）**
   ```bash
   uvicorn main:app --reload --host 0.0.0.0 --port 80
   ```
   
   **方式二：使用快速启动脚本**
   ```bash
   python run.py
   ```
   
   **方式三：直接运行 main.py**
   ```bash
   python main.py
   ```
   
   > **注意**：`fastapi dev` 命令需要 FastAPI 0.100.0+ 且正确安装 CLI 工具。如果遇到错误，请使用 `uvicorn` 命令，这是运行 FastAPI 应用的标准方式。

4. **访问应用**
   - 打开浏览器访问：http://localhost:8000
   - **登录页面**：http://localhost:8000/login
   - **管理后台**：http://localhost:8000/admin（需要登录）
   - API 文档：http://localhost:8000/docs

5. **登录管理后台**
   - 默认用户名：`admin`
   - 默认密码：`admin123`
   - ⚠️ **请在生产环境中修改默认密码！**
   - 登录后，点击管理后台右上角的"修改密码"按钮即可更改密码

## 添加博客文章

有三种方式可以添加博客文章：

### 方式一：使用管理后台（推荐）

1. 访问 http://localhost:8000/admin
2. 填写文章信息（标题、副标题、内容、作者）
3. 点击"发布文章"按钮

### 方式二：使用初始化脚本添加示例数据

```bash
python init_data.py
```

这会添加3篇示例文章。

### 方式三：通过 API 接口

使用 curl 或 Postman 等工具：

```bash
curl -X POST "http://localhost:8000/api/posts" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "我的第一篇文章",
    "subtitle": "这是一个副标题",
    "content": "这是文章内容...",
    "author": "Admin"
  }'
```

或者在浏览器中访问 http://localhost:8000/docs，使用交互式 API 文档创建文章。

## 项目结构

```
fastapi_prj/
├── main.py                 # 主应用文件
├── models.py               # 数据模型
├── database.py             # 数据库配置
├── requirements.txt        # 依赖包
├── templates/              # Jinja2 模板
│   ├── base.html
│   ├── index.html
│   ├── post.html
│   ├── about.html
│   └── contact.html
├── static/                 # 静态文件
│   ├── assets/
│   ├── css/
│   └── js/
└── blog.db                 # SQLite 数据库（自动生成）
```

## API 接口

### 文章相关

- `GET /api/posts` - 获取文章列表
- `GET /api/posts/{post_id}` - 获取单篇文章
- `POST /api/posts` - 创建新文章
- `PUT /api/posts/{post_id}` - 更新文章
- `DELETE /api/posts/{post_id}` - 删除文章

### 联系消息

- `GET /api/contact-messages` - 获取联系消息列表

## 使用示例

### 创建文章（通过 API）

```bash
curl -X POST "http://localhost:8000/api/posts" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "我的第一篇文章",
    "subtitle": "这是一个副标题",
    "content": "这是文章内容...",
    "author": "Admin"
  }'
```

### 获取文章列表

```bash
curl "http://localhost:8000/api/posts"
```

## 技术栈

- **后端框架**: FastAPI
- **模板引擎**: Jinja2
- **数据库**: SQLite + SQLAlchemy
- **前端框架**: Bootstrap 5
- **Web 服务器**: Uvicorn

## 开发说明

数据库会在首次运行时自动创建。如果需要重置数据库，删除 `blog.db` 文件即可。

## 许可证

MIT License

