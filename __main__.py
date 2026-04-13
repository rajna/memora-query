#!/usr/bin/env python3
"""
Memora Query CLI - 命令行查询工具

用法示例:
    python -m memora_query "那个项目"
    python -m memora_query "昨天说的" --method hybrid --top-k 10
    python -m memora_query "特朗普" --method semantic_expansion
"""

import argparse
import sys
from pathlib import Path

# 确保能导入 skill
sys.path.insert(0, str(Path(__file__).parent))

from memora_query import MemoraQuerySkill, format_search_results, smart_query


def main():
    parser = argparse.ArgumentParser(
        description="搜索 Memora 系统中的历史记忆",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
检索方法说明:
  standard          - 标准两阶段检索（TF-IDF召回100 → 语义精排）
                     适合: 长查询、关键词明确
                     
  semantic_expansion - 语义种子扩散（语义top-5 → 扩散50 → 精排）
                     适合: 短/模糊查询，发现关联内容
                     
  hybrid            - 混合检索（TF-IDF召回10 → 扩散30 → 精排）⭐推荐
                     适合: 中等查询，平衡速度与召回
                     
  auto              - 自动选择（根据查询长度智能判断）
        """
    )
    
    parser.add_argument(
        "query",
        help="搜索关键词或问题"
    )
    
    parser.add_argument(
        "--top-k", "-k",
        type=int,
        default=5,
        help="返回结果数量 (默认: 5)"
    )
    
    parser.add_argument(
        "--method", "-m",
        choices=["standard", "semantic_expansion", "hybrid", "auto"],
        default="auto",
        help="检索方法 (默认: auto)"
    )
    
    parser.add_argument(
        "--recall-k",
        type=int,
        default=10,
        help="TF-IDF召回数量（仅hybrid方法，默认10）"
    )
    
    parser.add_argument(
        "--seed-k",
        type=int,
        default=5,
        help="语义种子数量（仅semantic_expansion方法，默认5）"
    )
    
    parser.add_argument(
        "--max-expanded",
        type=int,
        default=50,
        help="最大扩散节点数（默认50）"
    )
    
    parser.add_argument(
        "--tags", "-t",
        help="按标签过滤，逗号分隔 (如: news,tech)"
    )
    
    parser.add_argument(
        "--days",
        type=int,
        help="只搜索最近N天的记忆"
    )
    
    parser.add_argument(
        "--stats",
        action="store_true",
        help="显示记忆系统统计信息"
    )
    
    parser.add_argument(
        "--raw",
        action="store_true",
        help="原始输出（不格式化）"
    )
    
    args = parser.parse_args()
    
    # 初始化技能
    print("[初始化] 加载记忆系统...")
    skill = MemoraQuerySkill()
    
    # 显示统计
    if args.stats:
        stats = skill.get_stats()
        print("\n" + "="*60)
        print("📊 记忆系统统计")
        print("="*60)
        print(f"总记忆数:     {stats['total']}")
        print(f"最近7天:      {stats.get('recent_7d', 0)}")
        print(f"最近30天:     {stats.get('recent_30d', 0)}")
        print(f"PageRank范围: {stats.get('pagerank_min', 0):.4f} ~ {stats.get('pagerank_max', 0):.4f}")
        print(f"平均PageRank: {stats.get('pagerank_avg', 0):.4f}")
        if stats.get('top_tags'):
            print(f"热门标签:     {', '.join(t for t, _ in stats['top_tags'][:5])}")
        print("="*60 + "\n")
        return
    
    # 构建搜索参数
    search_kwargs = {
        'top_k': args.top_k,
        'method': args.method,
    }
    
    # 方法特定参数
    if args.method == "hybrid":
        search_kwargs['recall_k'] = args.recall_k
        search_kwargs['max_expanded'] = args.max_expanded
    elif args.method == "semantic_expansion":
        search_kwargs['seed_k'] = args.seed_k
        search_kwargs['max_expanded'] = args.max_expanded
    
    # 标签过滤
    if args.tags:
        search_kwargs['filter_tags'] = [t.strip() for t in args.tags.split(',')]
    
    # 时间过滤
    if args.days:
        search_kwargs['time_range_days'] = args.days
    
    # 执行搜索
    print(f"[搜索] '{args.query}' (method={args.method})\n")
    
    results = skill.search(args.query, **search_kwargs)
    
    # 输出结果
    if args.raw:
        # 原始JSON输出
        import json
        output = []
        for r in results:
            output.append({
                'title': r.title,
                'content': r.content[:500],
                'score': r.score,
                'url': r.url,
                'created': r.created.isoformat(),
                'tags': r.tags,
                'pagerank': r.pagerank,
                'metadata': r.metadata
            })
        print(json.dumps(output, indent=2, ensure_ascii=False))
    else:
        # 格式化输出
        print(format_search_results(results))


if __name__ == "__main__":
    main()
