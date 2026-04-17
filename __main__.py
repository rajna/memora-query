#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Memora Query CLI - 命令行查询工具

用法示例:
    python -m memoraquery "那个项目"
    python -m memoraquery "昨天说的" --top-k 10
    python query.py "搜索词"
"""

import sys
from pathlib import Path

# 添加 Memora 路径
memora_path = str(Path.home() / ".nanobot/workspace/Memora")
if memora_path not in sys.path:
    sys.path.insert(0, memora_path)

# 导入 query 模块
from query import main

if __name__ == "__main__":
    main()
