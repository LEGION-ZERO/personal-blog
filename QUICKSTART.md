# 快速启动指南

## 问题解决

如果遇到 `fastapi dev` 命令报错 `ModuleNotFoundError: No module named 'fastapi.cli'`，请使用以下方式运行：

## 推荐运行方式

### 方式一：使用 uvicorn（最推荐）

```bash
uvicorn main:app --reload
```

参数说明：
- `main:app` - main.py 文件中的 app 对象
- `--reload` - 代码更改时自动重启（开发模式）

### 方式二：使用启动脚本

```bash
python run.py
```

### 方式三：直接运行

```bash
python main.py
```

## 访问地址

启动成功后，访问：
- **博客首页**: http://localhost:8000
- **API 文档**: http://localhost:8000/docs
- **替代 API 文档**: http://localhost:8000/redoc

## 关于 fastapi dev 命令

`fastapi dev` 是 FastAPI 0.100.0+ 引入的新命令，但需要：
1. FastAPI 版本 >= 0.100.0
2. 正确安装 CLI 工具

如果遇到问题，使用 `uvicorn` 命令是最标准和可靠的方式，这也是 FastAPI 官方文档推荐的方式。

## 开发提示

- 使用 `--reload` 参数可以在代码更改时自动重启服务器
- 使用 `--host 0.0.0.0` 可以让其他设备访问（局域网）
- 使用 `--port 8001` 可以更改端口号

示例：
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8001
```

