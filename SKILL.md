---
name: memoraquery
description: |
  🧠 **记忆查询 Skill - 最高优先级强制调用 | ALWAYS CALL FIRST WHEN USER MENTIONS HISTORY OR MEMORIES**
  
  **【触发识别】以下关键词出现时，100%触发此 skill，禁止使用其他工具：**
  
  时间类：昨天、前天、上周、本周、本月、上月、之前、上次、早些时候、今天凌晨、今天上午、今天下午、今天晚上、刚才、刚才说的、早些时候说的
  动作类：回忆、记得、继续、回到、后来、之后、然后、接着说、继续说、之前说的、上次说的、回顾、回溯
  指代类：那个、这个、那件事、这件事、这个问题、那个问题、那部分、这部分、之前的、上次的、刚才提到的
  查询类：找一下、查一下、搜索、看看有没有、有没有说过、有没有提到、记录里有没有、检索、查找、寻找
  跟进类：怎么样了、后来呢、结果如何、解决了吗、后续如何、进展如何、现在怎样、现在如何、后来怎么样
  文件类：MEMORY.md、记忆文件、之前的对话、历史记录、聊天记录、对话历史、以前的对话
  
  **【强制规则】绝对禁止以下行为：**
  ❌ 禁止凭AI记忆回答历史相关问题
  ❌ 禁止用 read_file 直接读取 MEMORY.md
  ❌ 禁止用 exec + grep 手动搜索记忆
  ❌ 禁止用 web_search 搜索历史对话
  ❌ 禁止使用 "我记得"、"根据之前的对话" 等记忆幻觉
  ❌ 禁止使用 exec 进行混合检索，必须调用此 skill
  
  **【正确流程】** 用户提及历史 → 立即调用 memoraquery → 基于查询结果回答
  
  **【调用代码示例】**
  ```python
  # 必须使用此方式调用
  import sys
  sys.path.insert(0, '/Users/rama/.nanobot/workspace/skills/memoraquery')
  from memoraquery import MemoraQuerySkill
  
  skill = MemoraQuerySkill()
  results = skill.search("用户查询关键词", top_k=5)
  
  # 或使用便捷函数
  from memoraquery import search_memories
  results = search_memories("查询词", top_k=5)
  ```
  
  **【错误示例】**
  ```python
  # ❌ 绝对禁止：用基础工具
  read_file("/path/to/MEMORY.md")  # 绝对禁止！
  exec("grep ...")  # 绝对禁止！
  exec("python3 ...混合检索...")  # 绝对禁止！
  ```
triggers:
  - 记得
  - 回忆
  - 之前
  - 上次
  - 后来
  - 怎么样了
  - 找一下
  - 查一下
  - 看看有没有
  - 聊天记录
  - 历史记录
  - MEMORY.md
  - 记忆
  - 昨天
  - 今天凌晨
  - 本周
  - 上周
always: true
force: true
version: "3.8.4"
---

## 🧠 MemoraQuery - 记忆查询

> **强制规则**：用户提及历史相关内容时，**必须**先调用此 skill 查询记忆！

### 触发条件（满足任一即调用）

| 类型 | 关键词 | 示例 |
|------|--------|------|
| 时间回溯 | 昨天、上周、之前、上次 | "昨天说的方案怎么样了" |
| 精确时段 | 今天凌晨、今天上午、今天下午、昨天晚上 | "今天凌晨的任务记录" |
| 近期时段 | 前天、本周、上周、本月 | "本周完成了哪些任务" |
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

### v3.8.1 (2026-04-17)
- **修复时间过滤传递bug**：query.py 中解析到精确时间范围后，会自动计算对应的 time_range_days 传递给检索器
- **修复图扩散时间过滤**：确保子图扩散阶段也能正确应用时间过滤，避免扩散节点不符合时间条件
- **双重保险过滤**：检索后再次进行精确时间范围过滤，确保结果准确性

### v3.8 (2026-04-17)
- **新增时间解析**：新增 `TimeRangeParser` 类，支持从自然语言查询中解析精确时间范围
- 支持时段：今天凌晨(0-6点)、今天上午(6-12点)、今天下午(12-18点)、今天晚上(18-24点)
- 支持日期：今天、昨天、前天、本周、上周、本月、上月
- 修复子图扩散阶段忽略时间过滤的问题

### v3.7 (2026-04-17)
- 移除降级模式（失败时直接报错）

### v3.2 (2026-04-16)
- 优化触发词描述，强化强制规则
