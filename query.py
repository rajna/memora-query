#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Memory Query v3.8.3 - 调用 Memora Hybrid 检索
统一使用 Memora 的 hybrid 方法：TF-IDF召回 → 子图扩散 → 语义精排

更新记录：
- v3.8.3: 新增 force: true 标记，强化禁止 exec 混合检索的规则
- v3.8.2: 新增更多触发词（刚才说的、早些时候说的、回顾、回溯等）
- v3.8.1: 修复时间过滤传递bug，确保精确时间范围正确应用到检索全过程
- v3.8: 修复时间过滤bug，支持从查询中解析精确时间范围
- v3.7: 移除降级模式
- v3.3: 优化触发词描述，增强强制规则
- v3.1: 统一使用 Hybrid 检索
- v3.0: 全面升级检索引擎
"""

import sys
import os
import re
from pathlib import Path
from typing import List, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta, time
import json

# 添加 Memora 路径
sys.path.insert(0, str(Path.home() / ".nanobot/workspace/Memora"))

# 导入 Memora 模块（失败时直接报错）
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


class TimeRangeParser:
    """查询时间范围解析器 - 从自然语言中提取精确时间范围"""
    
    # 时间关键词模式
    PATTERNS = {
        'today_dawn': re.compile(r'今天凌晨|今早凌晨|今日凌晨', re.IGNORECASE),
        'today_morning': re.compile(r'今天上午|今早|今日上午', re.IGNORECASE),
        'today_afternoon': re.compile(r'今天下午|今日下午', re.IGNORECASE),
        'today_evening': re.compile(r'今天晚上|今晚|今日晚上', re.IGNORECASE),
        'today': re.compile(r'今天|今日(?!凌晨|上午|下午|晚上|早)', re.IGNORECASE),
        'yesterday': re.compile(r'昨天|昨日', re.IGNORECASE),
        'day_before_yesterday': re.compile(r'前天|前日', re.IGNORECASE),
        'this_week': re.compile(r'本周|这周|这个星期', re.IGNORECASE),
        'last_week': re.compile(r'上周|上个星期', re.IGNORECASE),
        'this_month': re.compile(r'本月|这个月', re.IGNORECASE),
        'last_month': re.compile(r'上月|上个月', re.IGNORECASE),
    }
    
    @classmethod
    def parse(cls, query: str, reference_time: Optional[datetime] = None) -> Optional[Tuple[datetime, datetime]]:
        """解析查询中的时间范围"""
        ref = reference_time or datetime.now()
        
        if cls.PATTERNS['today_dawn'].search(query):
            start = datetime.combine(ref.date(), time(0, 0))
            end = datetime.combine(ref.date(), time(6, 0))
            return (start, end)
        
        if cls.PATTERNS['today_morning'].search(query):
            start = datetime.combine(ref.date(), time(6, 0))
            end = datetime.combine(ref.date(), time(12, 0))
            return (start, end)
        
        if cls.PATTERNS['today_afternoon'].search(query):
            start = datetime.combine(ref.date(), time(12, 0))
            end = datetime.combine(ref.date(), time(18, 0))
            return (start, end)
        
        if cls.PATTERNS['today_evening'].search(query):
            start = datetime.combine(ref.date(), time(18, 0))
            end = datetime.combine(ref.date(), time(23, 59, 59))
            return (start, end)
        
        if cls.PATTERNS['today'].search(query):
            start = datetime.combine(ref.date(), time(0, 0))
            end = datetime.combine(ref.date(), time(23, 59, 59))
            return (start, end)
        
        if cls.PATTERNS['yesterday'].search(query):
            yesterday = ref.date() - timedelta(days=1)
            start = datetime.combine(yesterday, time(0, 0))
            end = datetime.combine(yesterday, time(23, 59, 59))
            return (start, end)
        
        if cls.PATTERNS['day_before_yesterday'].search(query):
            day_before = ref.date() - timedelta(days=2)
            start = datetime.combine(day_before, time(0, 0))
            end = datetime.combine(day_before, time(23, 59, 59))
            return (start, end)
        
        if cls.PATTERNS['this_week'].search(query):
            monday = ref.date() - timedelta(days=ref.weekday())
            start = datetime.combine(monday, time(0, 0))
            end = datetime.combine(ref.date(), time(23, 59, 59))
            return (start, end)
        
        if cls.PATTERNS['last_week'].search(query):
            last_monday = ref.date() - timedelta(days=ref.weekday() + 7)
            last_sunday = last_monday + timedelta(days=6)
            start = datetime.combine(last_monday, time(0, 0))
            end = datetime.combine(last_sunday, time(23, 59, 59))
            return (start, end)
        
        if cls.PATTERNS['this_month'].search(query):
            start = datetime.combine(ref.date().replace(day=1), time(0, 0))
            end = datetime.combine(ref.date(), time(23, 59, 59))
            return (start, end)
        
        if cls.PATTERNS['last_month'].search(query):
            if ref.month == 1:
                last_month = 12
                year = ref.year - 1
            else:
                last_month = ref.month - 1
                year = ref.year
            if last_month == 12:
                next_month = datetime(year + 1, 1, 1)
            else:
                next_month = datetime(year, last_month + 1, 1)
            last_day = (next_month - timedelta(days=1)).day
            start = datetime(year, last_month, 1, 0, 0)
            end = datetime(year, last_month, last_day, 23, 59, 59)
            return (start, end)
        
        return None


class MemoraQuerySkill:
    """Memora 查询技能 - 统一使用 Hybrid 检索 (v3.8)"""
    
    def __init__(self, memory_dir: Optional[str] = None):
        self.storage = MemoryStorage(memory_dir or MEMORY_DIR)
        self.retriever = TwoStageRetriever(self.storage, first_stage_k=15)
    
    def search(
        self,
        query: str,
        top_k: int = 5,
        filter_tags: Optional[List[str]] = None,
        time_range_days: Optional[int] = None,
        time_range: Optional[Tuple[datetime, datetime]] = None
    ) -> List[QueryResult]:
        """
        搜索记忆 - 使用 Hybrid 方法
        流程：TF-IDF召回15 → 语义精排（支持精确时间过滤）
        
        修复(v3.8.1):
        - 解析到精确时间范围时，转换为 time_range_days 传递给检索器
        - 确保图扩散阶段也能正确应用时间过滤
        """
        # 检查查询中是否包含自然语言时间范围
        parsed_from_query = False
        if time_range is None:
            parsed_time_range = TimeRangeParser.parse(query)
            if parsed_time_range:
                time_range = parsed_time_range
                parsed_from_query = True
                print(f"[Memora] 解析到精确时间范围: {time_range[0]} ~ {time_range[1]}")
        
        # 如果解析到精确时间范围，计算对应的 time_range_days
        # 这样可以确保图扩散阶段也能正确过滤
        if time_range and time_range_days is None:
            start_time, end_time = time_range
            now = datetime.now()
            # 计算从 start_time 到现在需要多少天
            delta = now - start_time
            time_range_days = max(1, delta.days + 1)  # 至少1天
            print(f"[Memora] 自动计算 time_range_days={time_range_days} 以支持扩散阶段过滤")
        
        # 使用混合检索（支持时间过滤的图扩散）
        results = self.retriever.search_with_graph_expansion(
            query=query,
            top_k=top_k,
            filter_tags=filter_tags,
            time_range_days=time_range_days
        )
        
        # 如果解析到精确时间范围，在后处理中严格过滤
        # 这是双重保险，确保只返回精确时间范围内的结果
        if time_range:
            start_time, end_time = time_range
            filtered_results = [
                r for r in results
                if start_time <= r.node.created <= end_time
            ]
            if filtered_results:
                results = filtered_results
                print(f"[Memora] 精确时间过滤后剩余 {len(results)} 条结果")
            else:
                print(f"[Memora] 警告: 精确时间过滤后无结果，保留原结果")
        
        return [
            QueryResult(
                title=r.node.title or "",
                content=r.node.content,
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
