"""
快速启动脚本
"""
import uvicorn

if __name__ == "__main__":
    print("正在启动博客系统...")
    print("访问地址: http://localhost:8000")
    print("API 文档: http://localhost:8000/docs")
    print("按 Ctrl+C 停止服务器")
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)

