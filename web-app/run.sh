#!/bin/bash
# AI Prompt Generator 快速启动脚本

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# 检查虚拟环境
if [ ! -d ".venv" ]; then
    echo "错误：虚拟环境不存在，请先运行："
    echo "  python3 -m venv .venv"
    echo "  source .venv/bin/activate"
    echo "  pip install -r requirements.txt"
    exit 1
fi

# 激活虚拟环境
source .venv/bin/activate

# 启动应用
echo "======================================"
echo "  AI Prompt Generator"
echo "======================================"
echo "  访问地址：http://localhost:5000"
echo "  按 Ctrl+C 停止服务"
echo "======================================"
python app.py
