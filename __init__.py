# -*- coding: utf-8 -*-
"""
Memora Query Skill - 记忆查询技能 (v3.8)

搜索 Memora 系统中的历史记忆。
统一使用 Hybrid 检索算法（TF-IDF召回 → 子图扩散 → 语义精排）

作者: nanobot
版本: 3.8 (2026-04-17)
"""

import sys
import re
from pathlib import Path
from typing import List, Optional, Dict, Any, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta, time

# 添加 Memora 到路径
MEMORY_SYSTEM_ROOT = Path.home() / ".nanobot/workspace/Memora"
if str(MEMORY_SYSTEM_ROOT) not in sys.path:
    sys.path.insert(0, str(MEMORY_SYSTEM_ROOT))

# 从 src 包导入（失败时直接报错，不降级）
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


class TimeRangeParser:
    """查询时间范围解析器 - 从自然语言中提取精确时间范围"""
    
    # 时间关键词模式
    PATTERNS = {
        # 今天凌晨 (0:00 - 6:00)
        'today_dawn': re.compile(r'今天凌晨|今早凌晨|今日凌晨', re.IGNORECASE),
        # 今天上午 (6:00 - 12:00)
        'today_morning': re.compile(r'今天上午|今早|今日上午', re.IGNORECASE),
        # 今天下午 (12:00 - 18:00)
        'today_afternoon': re.compile(r'今天下午|今日下午', re.IGNORECASE),
        # 今天晚上 (18:00 - 24:00)
        'today_evening': re.compile(r'今天晚上|今晚|今日晚上', re.IGNORECASE),
        # 今天全天
        'today': re.compile(r'今天|今日(?!凌晨|上午|下午|晚上|早)', re.IGNORECASE),
        # 昨天
        'yesterday': re.compile(r'昨天|昨日', re.IGNORECASE),
        # 前天
        'day_before_yesterday': re.compile(r'前天|前日', re.IGNORECASE),
        # 本周
        'this_week': re.compile(r'本周|这周|这个星期', re.IGNORECASE),
        # 上周
        'last_week': re.compile(r'上周|上个星期', re.IGNORECASE),
        # 本月
        'this_month': re.compile(r'本月|这个月', re.IGNORECASE),
        # 上月
        'last_month': re.compile(r'上月|上个月', re.IGNORECASE),
    }
    
    @classmethod
    def parse(cls, query: str, reference_time: Optional[datetime] = None) -> Optional[Tuple[datetime, datetime]]:
        """
        解析查询中的时间范围
        
        Args:
            query: 用户查询文本
            reference_time: 参考时间（默认当前时间）
            
        Returns:
            (start_time, end_time) 元组，如果未匹配到时间关键词则返回 None
        """
        ref = reference_time or datetime.now()
        
        # 检查今天凌晨
        if cls.PATTERNS['today_dawn'].search(query):
            start = datetime.combine(ref.date(), time(0, 0))
            end = datetime.combine(ref.date(), time(6, 0))
            return (start, end)
        
        # 检查今天上午
        if cls.PATTERNS['today_morning'].search(query):
            start = datetime.combine(ref.date(), time(6, 0))
            end = datetime.combine(ref.date(), time(12, 0))
            return (start, end)
        
        # 检查今天下午
        if cls.PATTERNS['today_afternoon'].search(query):
            start = datetime.combine(ref.date(), time(12, 0))
            end = datetime.combine(ref.date(), time(18, 0))
            return (start, end)
        
        # 检查今天晚上
        if cls.PATTERNS['today_evening'].search(query):
            start = datetime.combine(ref.date(), time(18, 0))
            end = datetime.combine(ref.date(), time(23, 59, 59))
            return (start, end)
        
        # 检查今天
        if cls.PATTERNS['today'].search(query):
            start = datetime.combine(ref.date(), time(0, 0))
            end = datetime.combine(ref.date(), time(23, 59, 59))
            return (start, end)
        
        # 检查昨天
        if cls.PATTERNS['yesterday'].search(query):
            yesterday = ref.date() - timedelta(days=1)
            start = datetime.combine(yesterday, time(0, 0))
            end = datetime.combine(yesterday, time(23, 59, 59))
            return (start, end)
        
        # 检查前天
        if cls.PATTERNS['day_before_yesterday'].search(query):
            day_before = ref.date() - timedelta(days=2)
            start = datetime.combine(day_before, time(0, 0))
            end = datetime.combine(day_before, time(23, 59, 59))
            return (start, end)
        
        # 检查本周（周一到周日）
        if cls.PATTERNS['this_week'].search(query):
            # 计算本周一
            monday = ref.date() - timedelta(days=ref.weekday())
            start = datetime.combine(monday, time(0, 0))
            end = datetime.combine(ref.date(), time(23, 59, 59))
            return (start, end)
        
        # 检查上周
        if cls.PATTERNS['last_week'].search(query):
            # 计算上周一
            last_monday = ref.date() - timedelta(days=ref.weekday() + 7)
            last_sunday = last_monday + timedelta(days=6)
            start = datetime.combine(last_monday, time(0, 0))
            end = datetime.combine(last_sunday, time(23, 59, 59))
            return (start, end)
        
        # 检查本月
        if cls.PATTERNS['this_month'].search(query):
            start = datetime.combine(ref.date().replace(day=1), time(0, 0))
            end = datetime.combine(ref.date(), time(23, 59, 59))
            return (start, end)
        
        # 检查上月
        if cls.PATTERNS['last_month'].search(query):
            if ref.month == 1:
                last_month = 12
                year = ref.year - 1
            else:
                last_month = ref.month - 1
                year = ref.year
            # 获取上月最后一天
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
    """记忆查询技能主类 (v3.8) - 统一使用 Hybrid 检索"""
    
    def __init__(self, memory_dir: Optional[Path] = None):
        """初始化技能"""
        self.memory_dir = memory_dir or MEMORY_DIR
        self.storage = MemoryStorage(self.memory_dir)
        self.retriever = TwoStageRetriever(self.storage, first_stage_k=15)
        
        all_nodes = self.storage.get_all()
        self.total_memories = len(all_nodes)
        
        if all_nodes:
            print(f"[Memora] 已加载 {self.total_memories} 条记忆")
    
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
        
        Args:
            query: 搜索查询
            top_k: 返回结果数量
            filter_tags: 按标签过滤
            time_range_days: 只搜索最近N天（兼容性参数）
            time_range: 精确时间范围 (start_time, end_time)，优先级高于 time_range_days
            
        Returns:
            QueryResult 列表
        """
        if self.total_memories == 0:
            return []
        
        # 检查查询中是否包含自然语言时间范围
        if time_range is None:
            parsed_time_range = TimeRangeParser.parse(query)
            if parsed_time_range:
                time_range = parsed_time_range
                print(f"[Memora] 解析到精确时间范围: {time_range[0]} ~ {time_range[1]}")
        
        # 获取候选节点（全库扫描）
        candidates = self.storage.get_all()
        
        # 应用精确时间范围过滤（在检索前过滤）
        if time_range:
            start_time, end_time = time_range
            candidates = [
                n for n in candidates 
                if start_time <= n.created <= end_time
            ]
            print(f"[Memora] 时间过滤后剩余 {len(candidates)} 条候选记忆")
            if not candidates:
                return []
        # 否则应用 time_range_days 过滤
        elif time_range_days:
            from datetime import timedelta
            cutoff = datetime.now() - timedelta(days=time_range_days)
            candidates = [n for n in candidates if n.created >= cutoff]
        
        # 应用标签过滤
        if filter_tags:
            candidates = [
                n for n in candidates 
                if any(str(t) in filter_tags for t in n.tags if t is not None)
            ]
            if not candidates:
                return []
        
        # 如果没有候选，直接返回
        if not candidates:
            return []
        
        # 使用两阶段检索器进行搜索（传入已过滤的候选集）
        results = self._search_with_candidates(
            query=query,
            candidates=candidates,
            top_k=top_k
        )
        
        return [QueryResult.from_search_result(r) for r in results]
    
    def _search_with_candidates(
        self,
        query: str,
        candidates: List,
        top_k: int = 5
    ) -> List[SearchResult]:
        """
        在指定候选集上进行两阶段检索
        
        Args:
            query: 查询文本
            candidates: 候选记忆节点列表
            top_k: 返回数量
            
        Returns:
            SearchResult 列表
        """
        import numpy as np
        from src.embeddings import get_embedding_manager
        from src.config import WEIGHT_SEMANTIC, WEIGHT_PAGERANK
        
        if not candidates:
            return []
        
        # 第一阶段：TF-IDF 快速召回
        semantic_mgr = get_embedding_manager('auto')
        
        # 构建临时 TF-IDF 索引
        texts = []
        for node in candidates:
            text_parts = []
            if node.title:
                text_parts.append(node.title)
            text_parts.append(node.content)
            if node.tags:
                text_parts.extend(str(t) for t in node.tags if t is not None)
            texts.append(' '.join(text_parts))
        
        # 使用 TF-IDF 编码
        from src.embeddings import TFIDFEmbeddingManager
        tfidf_mgr = TFIDFEmbeddingManager(max_features=5000)
        tfidf_mgr.fit(texts)
        
        query_vec = tfidf_mgr.encode_single(query)
        
        # 计算 TF-IDF 相似度
        all_pageranks = [n.pagerank for n in candidates]
        first_stage_results = []
        
        for i, node in enumerate(candidates):
            node_vec = tfidf_mgr.encode_single(texts[i])
            
            norm_q = np.linalg.norm(query_vec)
            norm_n = np.linalg.norm(node_vec)
            if norm_q > 0 and norm_n > 0:
                tfidf_sim = np.dot(query_vec, node_vec) / (norm_q * norm_n)
                tfidf_sim = (tfidf_sim + 1) / 2
            else:
                tfidf_sim = 0.0
            
            first_stage_results.append((node, tfidf_sim))
        
        # 排序并取 top-k*2（给第二阶段更多候选）
        first_stage_results.sort(key=lambda x: x[1], reverse=True)
        recall_k = min(top_k * 2, len(first_stage_results))
        recall_candidates = first_stage_results[:recall_k]
        
        # 第二阶段：语义精排
        query_emb = semantic_mgr.encode_single(query)
        
        results = []
        for node, tfidf_score in recall_candidates:
            # 获取语义向量
            node_emb = semantic_mgr.load_embedding(node.id)
            if node_emb is None:
                node_emb = semantic_mgr.encode_single(node.content)
                semantic_mgr.save_embedding(node.id, node_emb)
            
            # 计算语义相似度
            doc_text = f"{node.title or ''} {node.content or ''}"
            semantic_score = semantic_mgr.compute_similarity(
                query_emb, node_emb, query_text=query, doc_text=doc_text
            )
            
            # PageRank
            max_pr = max(all_pageranks) if all_pageranks else 1.0
            pagerank_score = node.pagerank / max_pr if max_pr > 0 else 1.0
            
            # 时效性惩罚（简化版）
            days_old = (datetime.now() - node.created).days
            if days_old < 7:
                recency_penalty = 0.85
            elif days_old < 30:
                recency_penalty = 0.95
            elif days_old < 365:
                recency_penalty = 1.0
            else:
                recency_penalty = 0.95
            
            # 综合分数
            base_score = (
                WEIGHT_SEMANTIC * semantic_score +
                WEIGHT_PAGERANK * pagerank_score +
                0.1 * tfidf_score
            )
            final_score = base_score * recency_penalty
            
            results.append(SearchResult(
                node=node,
                semantic_score=semantic_score,
                pagerank_score=pagerank_score,
                recency_score=recency_penalty,
                final_score=min(final_score, 1.0)
            ))
        
        # 排序并返回
        results.sort(key=lambda x: x.final_score, reverse=True)
        return results[:top_k]
    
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


__all__ = [
    'MemoraQuerySkill',
    'QueryResult',
    'search_memories',
    'format_search_results',
]
