"""后端启动脚本 - 用于打包成独立可执行文件。"""

import os
import sys

# 添加当前目录到 Python 路径
if getattr(sys, "frozen", False):
    # PyInstaller 打包后的路径
    base_path = sys._MEIPASS
else:
    base_path = os.path.dirname(os.path.abspath(__file__))

sys.path.insert(0, base_path)

import uvicorn

if __name__ == "__main__":
    # 启动 FastAPI 应用
    uvicorn.run(
        "app.main:app",
        host="127.0.0.1",
        port=8000,
        log_level="info",
    )
