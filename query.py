#!/usr/bin/env python3
"""
Memory Query - 调用 Memora Hybrid 检索
统一使用 Memora 的 hybrid 方法：TF-IDF召回 → 子图扩散 → 语义精排
"""

import sys
import os
from pathlib import Path
from typing import List, Optional
from datetime import datetime
from dataclasses import dataclass
import json

# 添加 Memora 路径（作为包导入）
sys.path.insert(0, str(Path.home() / ".nanobot/workspace/Memora"))

from src.storage import MemoryStorage
from src.retrieval import TwoStageRetriever
from src.config import MEMORY_DIR


@dataclass
class QueryResult:
    """查询结果"""
    title: str
    content: str
    url: str
    timestamp: str
    tags: List[str]
    pagerank: float
    score: float
    file_path: str


class MemoraQuerySkill:
    """Memora 查询技能 - 统一使用 Hybrid 检索"""
    
    def __init__(self, memory_dir: Optional[str] = None):
        self.storage = MemoryStorage(memory_dir or MEMORY_DIR)
        self.retriever = TwoStageRetriever(self.storage, first_stage_k=10)
    
    def search(
        self,
        query: str,
        top_k: int = 5,
        filter_tags: Optional[List[str]] = None,
        time_range_days: Optional[int] = None
    ) -> List[QueryResult]:
        """
        搜索记忆 - 使用 Hybrid 方法（默认）
        
        流程：TF-IDF召回10 → 扩散30 → 语义精排
        """
        results = self.retriever.search(
            query=query,
            top_k=top_k,
            filter_tags=filter_tags,
            time_range_days=time_range_days
        )
        
        return [
            QueryResult(
                title=r.node.title or "",
                content=r.node.content[:400] + "..." if len(r.node.content) > 400 else r.node.content,
                url=r.node.url,
                timestamp=r.node.created.strftime("%Y-%m-%d %H:%M"),
                tags=r.node.tags,
                pagerank=round(r.node.pagerank, 4),
                score=round(r.final_score, 4),
                file_path=str(self.storage.base_dir / f"{r.node.id}.md")
            )
            for r in results
        ]
    
    def search_by_time(self, query: str, days: int = 7, top_k: int = 5) -> List[QueryResult]:
        """按时间范围搜索"""
        return self.search(query, top_k=top_k, time_range_days=days)
    
    def search_by_tags(self, query: str, tags: List[str], top_k: int = 5) -> List[QueryResult]:
        """按标签过滤搜索"""
        return self.search(query, top_k=top_k, filter_tags=tags)
    
    def get_stats(self) -> dict:
        """获取统计信息"""
        nodes = self.storage.get_all()
        return {
            "total_memories": len(nodes),
            "total_links": sum(len(n.links) for n in nodes),
            "total_backlinks": sum(len(n.backlinks) for n in nodes),
            "avg_pagerank": sum(n.pagerank for n in nodes) / len(nodes) if nodes else 0
        }


def search_memories(
    query: str,
    top_k: int = 5,
    filter_tags: Optional[List[str]] = None,
    time_range_days: Optional[int] = None
) -> List[QueryResult]:
    """便捷函数：搜索记忆"""
    skill = MemoraQuerySkill()
    return skill.search(query, top_k, filter_tags, time_range_days)


def format_search_results(results: List[QueryResult]) -> str:
    """格式化结果为可读文本"""
    if not results:
        return "🔍 未找到相关记忆。"
    
    lines = [f"🔍 找到 {len(results)} 条相关记忆（Hybrid 检索）：\n"]
    
    for i, r in enumerate(results, 1):
        lines.append(f"\n{'─' * 50}")
        lines.append(f"【{i}】{r.title}")
        lines.append(f"📅 {r.timestamp} | 🏷️ {', '.join(r.tags) if r.tags else '无标签'}")
        lines.append(f"⭐ 相关度: {r.score} | 📊 PageRank: {r.pagerank}")
        lines.append(f"\n{r.content}")
    
    lines.append(f"\n{'─' * 50}")
    return "\n".join(lines)


def smart_query(query: str, top_k: int = 5) -> str:
    """智能查询：自动搜索并格式化结果"""
    results = search_memories(query, top_k)
    return format_search_results(results)


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="搜索 Memory System (Hybrid 检索)")
    parser.add_argument("query", help="搜索关键词")
    parser.add_argument("-k", "--top-k", type=int, default=5, help="返回数量")
    parser.add_argument("-t", "--tags", help="标签过滤（逗号分隔）")
    parser.add_argument("-d", "--days", type=int, help="最近N天")
    parser.add_argument("--json", action="store_true", help="JSON输出")
    parser.add_argument("--stats", action="store_true", help="显示统计信息")
    
    args = parser.parse_args()
    
    if args.stats:
        skill = MemoraQuerySkill()
        stats = skill.get_stats()
        print(json.dumps(stats, ensure_ascii=False, indent=2))
        return
    
    filter_tags = [t.strip() for t in args.tags.split(",")] if args.tags else None
    
    results = search_memories(
        query=args.query,
        top_k=args.top_k,
        filter_tags=filter_tags,
        time_range_days=args.days
    )
    
    if args.json:
        print(json.dumps([r.__dict__ for r in results], ensure_ascii=False, indent=2))
    else:
        print(format_search_results(results))


if __name__ == "__main__":
    main()
