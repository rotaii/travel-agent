# 联网搜索工具修复全记录

> 时间：2026-07-02 | 项目：旅行规划 Agent（ReAct 模式）

## 背景

旅行规划 Agent 需要调用 `search_web` 工具搜索目的地攻略。初始方案使用 DuckDuckGo API，在用户 Windows 环境下始终无法连接。

---

## 修复时间线

### 第1轮：DuckDuckGo 超时

**现象：**
```
⚠️ 搜索失败: HTTPSConnectionPool(host='api.duckduckgo.com', port=444): 
Max retries exceeded... Connection timed out
```

**原因分析：** DuckDuckGo 在国内被墙，连接超时。

**解决方案：** 替换为多源搜索方案——Bing 中国 → 百度 → DuckDuckGo，按优先级递进尝试。

**结果：** 三个源全部超时（用户网络对外网有限制）。

---

### 第2轮：所有外网不通

**现象：**
```
🔍 搜索「沈阳旅游景点推荐」: 网络搜索暂不可用。
```

Bing（8.5s 超时）、百度（8.5s 超时）、DuckDuckGo 全部失败。

**原因分析：** 用户本地网络（公司/学校）有出口防火墙，大部分外网被拦截。

**解决方案：** 
1. 尝试用 Qwen 内置联网搜索（`enable_search=True`），让阿里云服务器代替用户搜索
2. 先用 OpenAI 兼容模式加 `extra_body={"enable_search": True}` → 不生效
3. 改用百炼原生 API，加 `enable_search: True` 到 parameters → 仍然不生效

**结果：** `enable_search` 在 Function Calling 场景下未生效，搜索仍走用户本地网络。

---

### 第3轮：百炼原生 API 报错

**现象：**
```json
{"code":"InvalidPlugin.InvalidParameter","message":"Invalid plugin parameters..."}
```

**原因分析：** 尝试在请求头加 `X-DashScope-Plugin: enable-search`，格式不符合百炼 API 规范。

**解决方案：** 去掉该 header，仅保留 parameters 中的 `enable_search: True`。

**结果：** 不再报错，但搜索仍不生效。

---

### 第4轮：放弃搜索，依赖模型知识

**现象：** 搜索始终不通，但 Agent 核心功能（天气查询 + 预算计算 + LLM 生成行程）正常。

**解决方案：** 
1. 去掉 `search_web` 工具，只保留 `get_weather` 和 `calculate_budget`
2. 回到 OpenAI 兼容模式（之前验证过稳定可用）
3. 在系统提示词中强化：让 Qwen 用自身知识推荐景点和美食

**结果：** Agent 可正常运行，行程由 Qwen 自身知识生成，质量尚可但缺乏实时信息。

---

### 第5轮：DNS 修改后恢复外网

**现象：** 用户修改 DNS 后，网络测试结果：

| 服务 | 状态 |
|------|------|
| 百度 | ✅ 0.1s |
| Bing 中国 | ✅ 0.2s |
| 百度百科 | ✅ 0.1s |
| 维基百科 | ❌ 超时 |
| DuckDuckGo | ❌ 超时 |
| wttr.in | ✅ 3.1s |

**解决方案：** 把搜索工具加回来，使用能通的源：Bing + 百度 + 百度百科。

**结果：** 搜索工具重新上线，但返回"暂未找到结果"——能连接但 HTML 解析失败。

---

### 第6轮：Bing HTML 解析失败（核心问题）

**现象：** 搜索返回 0.4s（说明 Bing 能连上），但解析不到结果。

**诊断方法：** 编写 `test_search.py` 测试脚本，输出 Bing 页面的解析情况：

```
找到 b_algo 区块: 10 个
  结果 1: 标题为空
  结果 2: ✅ 标题+摘要正常
  结果 3: ✅ 标题+摘要正常
  ...
```

**原因分析：**
- `class="b_algo"` 能匹配到 10 个区块 ✅
- 但原来的正则 `re.findall(r'<li class="b_algo">(.*?)</li>', html, re.S)` 匹配不到
- 原因：Bing 的 HTML 中 `<li>` 内有嵌套的 `<div>`，`.*?</li>` 的非贪婪匹配被嵌套标签干扰
- 标题提取的正则 `<h2><a[^>]*>(.*?)</a></h2>` 也需要调整

**解决方案：** 改用**位置定位法**：

```python
# 1. 找到所有 b_algo 的起始位置
algo_starts = [m.start() for m in re.finditer(r'class="b_algo"', html)]

# 2. 从每个位置截取 2000 字符
for start in algo_starts[:8]:
    chunk = html[start:start + 2000]
    
    # 3. 在截取的片段中提取标题和摘要
    title_m = re.search(r'<h2[^>]*>\s*<a[^>]*>(.*?)</a>', chunk, re.S)
    snippet_m = re.search(r'<p>(.*?)</p>', chunk, re.S)
```

**关键思路：** 不再试图用正则匹配完整的 `<li>...</li>` 块，而是：
1. 用 `re.finditer` 定位每个结果的起始位置
2. 从该位置往后截取固定长度（2000 字符）
3. 在截取的片段中用简单正则提取标题和摘要

**结果：** ✅ 成功解析出 4 条搜索结果，标题和摘要完整。

---

## 最终架构

```
用户输入
  │
  ▼
ReAct Agent (Qwen-max, OpenAI 兼容模式)
  │
  ├── get_weather(city)      → wttr.in API        ✅
  ├── search_web(query)      → Bing 中国搜索       ✅ (修复后)
  ├── calculate_budget(items) → 本地计算            ✅
  └── generate_itinerary     → Qwen 自身知识       ✅
```

## 关键经验

| # | 经验 |
|---|------|
| 1 | 先用 `test_network.py` 测试网络连通性，不要盲目换方案 |
| 2 | Bing 搜索结果用**位置定位法**比正则匹配完整 HTML 块更可靠 |
| 3 | `enable_search` 参数在 Function Calling 场景下不一定生效 |
| 4 | 百炼原生 API 和 OpenAI 兼容模式的请求/响应格式不同，注意区分 |
| 5 | DNS 问题会导致大部分外网不通，改 DNS 是最简单的修复方式 |
| 6 | 写诊断脚本（`test_search.py`）比盲目改代码效率高得多 |

## 文件清单

```
travel-agent/
├── main.py            # 交互式 CLI 入口（未修改）
├── agent.py           # ReAct Agent 核心（多次修改）
├── tools.py           # 工具集（多次修改，重点修复对象）
├── config.py          # API 配置（用户自行修改 API Key）
├── test_network.py    # 网络连通性测试脚本
├── test_search.py     # 搜索解析测试脚本
├── requirements.txt   # Python 依赖
├── README.md          # 项目说明
└── FIX_LOG.md         # 本文档
```
