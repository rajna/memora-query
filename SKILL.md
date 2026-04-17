---
name: memoraquery
description: |
  🧠 **记忆查询 Skill - 强制调用**
  
  **触发词**：回忆、记得、之前、昨天、上周、后来、继续、那个、怎么样了、找一下
  
  **⚠️ 强制规则**：涉及历史相关内容，**必须**先调用此 skill，**绝对禁止**凭AI记忆回答！
  
  **触发关键词**：昨天/上周/之前/上次、继续/回到/后来、回忆/记得/说过、那个/这个、怎么样了/后来呢、找一下/查一下
always: true
version: "3.7.2"
---

## 🧠 MemoraQuery - 记忆查询

> **强制规则**：用户提及历史相关内容时，**必须**先调用此 skill 查询记忆！

### 触发条件（满足任一即调用）

| 类型 | 关键词 | 示例 |
|------|--------|------|
| 时间回溯 | 昨天、上周、之前、上次 | "昨天说的方案怎么样了" |
| 话题继续 | 继续、回到、后来 | "继续刚才的话题" |
| 记忆检索 | 回忆、记得、说过 | "还记得之前的讨论吗" |
| 指代消解 | 那个、这个、那件事 | "那个bug修好了吗" |
| 主动搜索 | 找一下、查一下、搜索 | "找上周的记录" |
| 跟进问题 | 怎么样了、后来呢 | "后来呢？解决了吗" |

### 🚫 禁止
- 凭AI记忆回答
- 手动查找记忆文件
- 使用exec搜索

### ✅ 正确用法

```python
from memoraquery import MemoraQuerySkill, search_memories

# Python API
skill = MemoraQuerySkill()
results = skill.search("关键词", top_k=5)

# 便捷函数
results = search_memories("昨天说的方案", top_k=3)
```

### CLI
```bash
cd ~/.nanobot/workspace/skills/memoraquery && python3 query.py "查询词"
```

---

## 快速开始

### Python API
```python
from memoraquery import MemoraQuerySkill, search_memories, format_search_results

skill = MemoraQuerySkill()
results = skill.search("那个项目", top_k=5)

# 格式化输出
print(format_search_results(results))
```

### CLI 命令行
```bash
# 基础搜索
python3 query.py "那个项目"

# 指定数量
python3 query.py "关键词" --top-k 10

# 按标签/时间过滤
python3 query.py "新闻" --tags news,tech --days 7

# 查看统计
python3 query.py --stats
```

---

## 检索方法

**Hybrid 检索**：`TF-IDF召回15 → 子图扩散 → 语义精排`

| 阶段 | 说明 |
|------|------|
| 召回 | TF-IDF 快速召回 top-15 |
| 扩散 | 通过 links/backlinks 扩展到邻居节点 |
| 精排 | sentence-transformers 语义排序 |

**评分公式**：
```
final_score = (0.7×语义 + 0.3×PageRank + 0.1×TF-IDF) × 时效惩罚
```

---

## API 参考

### MemoraQuerySkill
```python
skill = MemoraQuerySkill(memory_dir=None)

# 基础搜索
results = skill.search(query: str, top_k: int = 5, 
                       filter_tags: List[str] = None,
                       time_range_days: int = None)

# 按时间/标签过滤
results = skill.search_by_time(query, days=7, top_k=5)
results = skill.search_by_tags(query, tags=["news"], top_k=5)

# 获取统计
stats = skill.get_stats()
```

### QueryResult
```python
title: str       # 标题
content: str     # 内容
url: str         # 唯一标识
timestamp: str   # 创建时间
tags: List[str]  # 标签
pagerank: float  # PageRank
score: float     # 最终分数
file_path: str   # 文件路径
```

---

## 状态
🟢 可用 (v3.7)

## 更新日志

### v3.7 (2026-04-17)
- 移除降级模式（失败时直接报错）

### v3.2 (2026-04-16)
- 优化触发词描述，强化强制规则
