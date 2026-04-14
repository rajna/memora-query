#!/usr/bin/env python3
"""
Memora Query CLI - 命令行查询工具

用法示例:
    python query.py "那个项目"
    python query.py "昨天说的" --top-k 10
    
或使用 PYTHONPATH 运行:
    PYTHONPATH=~/.nanobot/workspace/skills python -m memora_query "测试"
"""

import sys
from pathlib import Path

# 当使用 python -m memora_query 时，需要将父目录添加到路径
# 以便可以 import memora_query
skill_dir = Path(__file__).parent
skills_dir = skill_dir.parent

# 确保技能目录在路径最前面
if str(skills_dir) not in sys.path:
    sys.path.insert(0, str(skills_dir))

# 从当前目录导入 query 模块
if str(skill_dir) not in sys.path:
    sys.path.insert(0, str(skill_dir))

# 导入 query.py 中的 main 函数
import query

if __name__ == "__main__":
    query.main()
