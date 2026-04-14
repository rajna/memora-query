"""
Memora Query Skill - 记忆查询技能 (v3.0)

搜索 Memora 系统中的历史记忆。
统一使用 Hybrid 检索算法（TF-IDF召回 → 子图扩散 → 语义精排）

作者: nanobot
版本: 3.0 (2026-04-13)
"""

import sys
from pathlib import Path
from typing import List, Optional, Dict, Any
from dataclasses import dataclass
from datetime import datetime

# 添加 Memora 到路径（注意：加的是 Memora 目录，不是 src 子目录）
MEMORY_SYSTEM_ROOT = Path.home() / ".nanobot/workspace/Memora"
if str(MEMORY_SYSTEM_ROOT) not in sys.path:
    sys.path.insert(0, str(MEMORY_SYSTEM_ROOT))

# 从 src 包导入（这样相对导入才能正常工作）
from src.storage import MemoryStorage
from src.retrieval import TwoStageRetriever
from src.models import SearchResult
from src.config import MEMORY_DIR


@dataclass
class QueryResult:
    """查询结果"""
    title: str
    content: str
    url: str
    created: datetime
    tags: List[str]
    pagerank: float
    score: float
    metadata: Optional[Dict[str, Any]] = None
    
    @classmethod
    def from_search_result(cls, result: SearchResult) -> "QueryResult":
        """从 SearchResult 转换"""
        node = result.node
        return cls(
            title=node.title or "",
            content=node.content,
            url=node.url,
            created=node.created,
            tags=node.tags,
            pagerank=node.pagerank,
            score=result.final_score,
            metadata=result.metadata
        )


class MemoraQuerySkill:
    """
    记忆查询技能主类 (v3.0)
    
    统一使用 Hybrid 检索：
    TF-IDF召回 → 子图扩散 → 语义精排
    """
    
    def __init__(self, memory_dir: Optional[Path] = None):
        """
        初始化技能
        
        Args:
            memory_dir: 记忆数据目录，默认使用 ~/.nanobot/workspace/Memora/data
        """
        self.memory_dir = memory_dir or MEMORY_DIR
        self.storage = MemoryStorage(self.memory_dir)
        # 使用默认 hybrid 参数：TF-IDF召回10，然后扩散
        self.retriever = TwoStageRetriever(self.storage, first_stage_k=10)
        
        all_nodes = self.storage.get_all()
        self.total_memories = len(all_nodes)
        
        if all_nodes:
            print(f"[Memora] 已加载 {self.total_memories} 条记忆")
    
    def search(
        self,
        query: str,
        top_k: int = 5,
        filter_tags: Optional[List[str]] = None,
        time_range_days: Optional[int] = None
    ) -> List[QueryResult]:
        """
        搜索记忆 - 使用 Hybrid 方法
        
        Args:
            query: 搜索查询
            top_k: 返回结果数量
            filter_tags: 按标签过滤
            time_range_days: 只搜索最近N天
            
        Returns:
            QueryResult 列表
        """
        if self.total_memories == 0:
            return []
        
        # 调用 Hybrid 检索（search 方法默认就是 hybrid）
        results = self.retriever.search(
            query=query,
            top_k=top_k,
            filter_tags=filter_tags,
            time_range_days=time_range_days
        )
        
        return [QueryResult.from_search_result(r) for r in results]
    
    def search_by_time(self, query: str, days: int = 7, top_k: int = 5) -> List[QueryResult]:
        """按时间范围搜索"""
        return self.search(query, top_k=top_k, time_range_days=days)
    
    def search_by_tags(self, query: str, tags: List[str], top_k: int = 5) -> List[QueryResult]:
        """按标签过滤搜索"""
        return self.search(query, top_k=top_k, filter_tags=tags)
    
    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        nodes = self.storage.get_all()
        
        if not nodes:
            return {"total": 0}
        
        now = datetime.now()
        recent_7d = sum(1 for n in nodes if (now - n.created).days <= 7)
        recent_30d = sum(1 for n in nodes if (now - n.created).days <= 30)
        
        pr_values = [n.pagerank for n in nodes]
        
        all_tags = {}
        for n in nodes:
            for t in n.tags:
                all_tags[t] = all_tags.get(t, 0) + 1
        top_tags = sorted(all_tags.items(), key=lambda x: x[1], reverse=True)[:10]
        
        return {
            "total": len(nodes),
            "recent_7d": recent_7d,
            "recent_30d": recent_30d,
            "pagerank_max": max(pr_values),
            "pagerank_min": min(pr_values),
            "pagerank_avg": sum(pr_values) / len(pr_values),
            "top_tags": top_tags
        }


# === 便捷函数 ===

_skill_instance: Optional[MemoraQuerySkill] = None


def _get_skill() -> MemoraQuerySkill:
    """获取或创建技能实例"""
    global _skill_instance
    if _skill_instance is None:
        _skill_instance = MemoraQuerySkill()
    return _skill_instance


def search_memories(
    query: str,
    top_k: int = 5,
    filter_tags: Optional[List[str]] = None,
    time_range_days: Optional[int] = None
) -> List[QueryResult]:
    """便捷函数：搜索记忆"""
    return _get_skill().search(query, top_k, filter_tags, time_range_days)


def format_search_results(results: List[QueryResult]) -> str:
    """格式化搜索结果"""
    if not results:
        return "🔍 未找到相关记忆。"
    
    lines = [f"🔍 找到 {len(results)} 条相关记忆：\n"]
    
    for i, r in enumerate(results, 1):
        source_mark = ""
        if r.metadata:
            if r.metadata.get('is_expanded'):
                source_mark = " [关联]"
            elif r.metadata.get('source') == 'recall':
                source_mark = " [召回]"
        
        title = r.title or "(无标题)"
        lines.append(f"\n{'─' * 50}")
        lines.append(f"【{i}】{title} (score={r.score:.3f}){source_mark}")
        
        preview = r.content[:200].replace('\n', ' ')
        if len(r.content) > 200:
            preview += "..."
        lines.append(f"   {preview}")
        
        meta = []
        if r.tags:
            meta.append(f"🏷️ {', '.join(r.tags[:3])}")
        days_old = (datetime.now() - r.created).days
        if days_old == 0:
            meta.append("今天")
        elif days_old == 1:
            meta.append("昨天")
        elif days_old < 7:
            meta.append(f"{days_old}天前")
        else:
            meta.append(r.created.strftime("%Y-%m-%d"))
        
        lines.append(f"   {' | '.join(meta)}")
    
    lines.append(f"\n{'─' * 50}")
    return "\n".join(lines)


def smart_query(query: str, top_k: int = 5) -> str:
    """智能查询：搜索并格式化输出"""
    results = search_memories(query, top_k)
    return format_search_results(results)


__all__ = [
    'MemoraQuerySkill',
    'QueryResult',
    'search_memories',
    'format_search_results',
    'smart_query',
]
