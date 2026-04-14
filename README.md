# Memora Query

<p align="center">
  <img src="logo.png" width="200" alt="Memora Logo">
</p>

Memora 记忆检索技能 - 智能检索你的记忆库。

## 功能

- 🔍 **Hybrid 检索** - TF-IDF + 图扩散 + 语义精排
- ⚡ **快速召回** - 秒级响应，百万级记忆无压力
- 🎯 **智能排序** - 结合 PageRank 与时效性的综合评分

## 快速开始

### Python API

```python
from memora_query import search_memories, smart_query

# 简单搜索
results = search_memories("那个项目", top_k=5)

# 智能查询（自动格式化）
response = smart_query("特朗普")
print(response)
```

### CLI

```bash
cd ~/.nanobot/workspace/skills/memora_query

# 基础搜索
python -m memora_query "那个项目"

# 按标签过滤
python -m memora_query "新闻" --tags news,tech --days 7

# 查看统计
python -m memora_query --stats
```

## 检索流程

```
查询词
  ↓
TF-IDF 召回 top-10
  ↓
子图扩散 (links/backlinks)
  ↓
语义精排 (sentence-transformers)
  ↓
评分融合: 0.7×语义 + 0.3×PageRank + 0.1×TF-IDF
```

## 配置

无需配置，自动连接 Memora 系统。

## 依赖

- Memora 记忆系统
- sentence-transformers

## 相关

- Memora Web: http://localhost:5001
- Skill 文档: [SKILL.md](./SKILL.md)
