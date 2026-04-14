---
name: memora_query
description: |
  查询历史对话记忆、回忆之前聊过的内容、搜索过去的讨论。
  当用户提到"昨天/前天/之前/上次/记得/继续/那个/刚刚/今天"等词汇时必须调用。
  用于时间回溯、话题继续、查找历史记录、接续之前的讨论。
always: true
---

## ⚠️ 使用方法

### Python 导入
```python
import sys
from pathlib import Path

# 添加 skill 目录到 Python 路径
sys.path.insert(0, str(Path.home() / ".nanobot/workspace/skills"))

from memora_query import MemoraQuerySkill, search_memories, smart_query
```

### CLI 命令行
```bash
# 必须 cd 到 skill 目录执行
cd ~/.nanobot/workspace/skills/memora_query && python -m memora_query "查询词"
```

# ⚡ 必须调用此 Skill 的场景

## 🎯 触发关键词（用户输入包含以下任意词汇）

| 类型 | 关键词 | 示例句子 |
|------|--------|----------|
| **时间回溯** | 昨天、前天、上周、之前、以前、上次、几天前、刚才 | "昨天说的那个方案"、"之前聊到哪里了" |
| **话题继续** | 继续、接着聊、回到那个、后来怎么样、然后呢、还有呢 | "继续刚才的话题"、"那个项目后来怎么样了" |
| **历史引用** | 回忆、记得、我们说过、以前提到、之前讨论、提到过 | "回忆一下昨天的讨论"、"记得我们说过要优化这个"、"以前提到过这个问题" |
| **指代不明** | 那个、这个、它、他、她、那件事、那个东西 | "那个bug修好了吗"、"那个想法怎么样" |
| **记忆搜索** | 找一下、查一下、搜索、有没有、在哪 | "找一下上周的记录"、"查一下之前的配置" |

## 🚨 判断规则

**只要用户的话暗示需要历史上下文 → 立即调用 memora-query**

✅ 必须调用的例子：
- "**昨天**说的那个方案怎么样了"
- "**继续**刚才的话题"
- "**回忆**一下之前的讨论"
- "**记得**我们讨论过这个问题"
- "**那个**项目进展如何"
- "**之前**配置的东西在哪"
- "**查一下**上周的代码"
- "**回到**刚才说的"
- "**后来**怎么样了"

## 状态
🟢 可用 (v3.0 - Hybrid 统一版本)

## 快速开始

### Python API

```python
from memora_query import MemoraQuerySkill, search_memories, smart_query

# 方式1: 使用技能类（统一使用 Hybrid 检索）
skill = MemoraQuerySkill()
results = skill.search("那个项目", top_k=5)

# 方式2: 便捷函数
results = search_memories("昨天说的", top_k=3)

# 方式3: 智能查询（自动格式化）
response = smart_query("特朗普")
print(response)
```

### CLI 命令行

```bash
# 搜索记忆（Hybrid 检索）
python -m memora_query "那个项目"

# 指定返回数量
python -m memora_query "特朗普" --top-k 10

# 按标签过滤
python -m memora_query "新闻" --tags news,tech --days 7

# 查看统计
python -m memora_query --stats
```

## 检索方法

**统一使用 Hybrid 方法**：

```
TF-IDF召回10 → 子图扩散 → 语义精排
```

| 特性 | 说明 |
|------|------|
| **召回阶段** | TF-IDF 快速召回 top-10 候选 |
| **扩散阶段** | 通过 links/backlinks 扩展到邻居节点 |
| **精排阶段** | sentence-transformers 语义精排 |
| **评分公式** | `0.7×语义 + 0.3×PageRank + 0.1×TF-IDF` × 时效惩罚 |

**优势**：平衡速度与准确率，能发现语义不直接相关但概念关联的记忆。

## API 参考

### MemoraQuerySkill 类

```python
skill = MemoraQuerySkill(memory_dir=None)

# 基础搜索（Hybrid 方法）
results = skill.search(
    query: str,
    top_k: int = 5,
    filter_tags: List[str] = None,
    time_range_days: int = None
)

# 按时间过滤
results = skill.search_by_time(query, days=7, top_k=5)

# 按标签过滤
results = skill.search_by_tags(query, tags=["news", "tech"], top_k=5)

# 获取统计
stats = skill.get_stats()
```

### 便捷函数

```python
from memora_query import search_memories, format_search_results, smart_query

# 简单搜索
results = search_memories("查询", top_k=5, method="hybrid")

# 格式化输出
output = format_search_results(results)
print(output)

# 智能查询（自动选择方法并格式化）
response = smart_query("查询", top_k=5)
```

### QueryResult 结构

```python
@dataclass
class QueryResult:
    title: str           # 标题
    content: str         # 内容
    url: str             # 唯一标识
    timestamp: str       # 创建时间
    tags: List[str]      # 标签
    pagerank: float      # PageRank值
    score: float         # 最终分数(0-1)
    file_path: str       # 文件路径
```

## 性能基准

基于 50题 Benchmark 测试 (v3.0):

| 指标 | 数值 |
|------|------|
| **Recall@1** | ~80% |
| **Recall@5** | ~100% |
| **MRR** | ~0.85 |
| **平均耗时** | ~1.2s/题 |

> 注：v3.0 统一使用 Hybrid 方法，实测效果稳定。

## 技术细节

### 检索引擎

底层调用 `TwoStageRetriever.search()` (来自 Memora/src/retrieval.py)

**默认参数:**
- `recall_k=10` - TF-IDF 召回数量
- `expansion_depth=1` - 扩散深度
- `max_expanded=50` - 最大扩展节点数
- `expansion_boost=0.85` - 扩散节点分数折扣

**评分公式:**
```
final_score = (0.7 × semantic + 0.3 × pagerank + 0.1 × tfidf) × recency_penalty

语义相似度: paraphrase-multilingual-MiniLM-L12-v2 模型
PageRank: 基于 links/backlinks 图算法计算
时效性: 新节点(<7天)降权，成熟节点无惩罚
```

### 子图扩散

通过 `links` 和 `backlinks` 关系扩展搜索范围：
- 种子节点（TF-IDF召回）：保留原分数 + TF-IDF加权
- 扩散节点（链接邻居）：分数打折（0.85）
- 扩散深度：默认1层

## 更新日志

### v3.0 (2026-04-13)
- **统一使用 Hybrid 方法** - 删除多方法选择，简化接口
- 直接调用 Memora `TwoStageRetriever.search()`（内部使用 hybrid）
- 删除独立简化实现，完全依赖 Memora 检索引擎
- 新增 `search_basic()` 方法保留基础两阶段检索（用于对比测试）

### v2.0 (2026-04-11)
- 全面升级到最新检索引擎 (TwoStageRetriever)
- 新增三种检索模式 (standard/semantic_expansion/hybrid)
- 新增自动选择方法 (auto)
- 新增 CLI 完整参数支持

### v1.0
- 基础语义检索功能
- 简单关键词匹配
