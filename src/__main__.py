"""支持 python -m src run 的入口文件"""
import sys
from pathlib import Path

# 将 src 目录加入路径，以便相对导入
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from .cli import main

if __name__ == "__main__":
    sys.exit(main())