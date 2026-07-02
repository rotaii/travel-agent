# 🌍 旅行规划 Agent（ReAct 模式）

基于 **Qwen Function Calling** 的多工具 AI Agent，采用 ReAct（Reasoning + Acting）模式自动规划旅行。

## 架构

```
用户输入
  │
  ▼
┌─────────────────────────────────────┐
│          ReAct Agent Loop           │
│                                     │
│  ┌─────────┐    ┌─────────────┐     │
│  │  LLM 思考 │───→│ 决定调用工具 │     │
│  └─────────┘    └──────┬──────┘     │
│                        │             │
│                        ▼             │
│               ┌────────────────┐     │
│               │   工具执行层    │     │
│               ├────────────────┤     │
│               │ 🌤️ get_weather  │     │
│               │ 🔍 search_web   │     │
│               │ 💰 calc_budget  │     │
│               └───────┬────────┘     │
│                       │              │
│                       ▼              │
│              ┌─────────────────┐     │
│              │ 观察结果 → 继续思考│     │
│              └─────────────────┘     │
│                       │              │
│                       ▼              │
│               ┌──────────────┐       │
│               │  生成最终行程  │       │
│               └──────────────┘       │
└─────────────────────────────────────┘
  │
  ▼
输出完整旅行计划
```

## 快速开始

### 1. 安装依赖

```bash
cd travel-agent
pip install -r requirements.txt
```

### 2. 配置 API Key

```bash
# 设置环境变量（推荐）
export QWEN_API_KEY="your-api-key-here"
```

或直接修改 `config.py` 中的 `QWEN_API_KEY`。

> API Key 获取：[阿里云百炼平台](https://bailian.console.aliyun.com/)

### 3. 运行

```bash
python main.py
```

## 使用示例

```
🎒 你想去哪里旅行: 我想去广州玩3天，预算2000元，喜欢美食

🤖 Agent 开始处理...

🔧 工具调用 [1]: get_weather
   {"city": "广州"}

📊 工具结果:
   📍 广州天气信息
   🌡️ 当前温度: 32°C
   🌤️ 天气状况: 多云
   ...

🔧 工具调用 [2]: search_web
   {"query": "广州三日游美食攻略"}

📊 工具结果:
   🔍 搜索「广州三日游美食攻略」结果:
   ...

🔧 工具调用 [3]: calculate_budget
   {"items": "[{\"item\":\"住宿\",\"cost\":600},...]"}

📊 工具结果:
   💰 预算明细
   ...

✅ Agent 完成回答

# 广州3日美食之旅 🍜

## Day 1: 老城区美食探索
### 上午
- 📍 上下九步行街 → 品尝肠粉、艇仔粥
  ...
```

## 工具说明

| 工具 | 功能 | 数据源 |
|------|------|--------|
| `get_weather` | 天气查询 + 3天预报 | wttr.in (免费) |
| `search_web` | 搜索旅行攻略 | DuckDuckGo (免费) |
| `calculate_budget` | 预算计算与分配 | 内置计算 |
| `generate_itinerary` | 生成详细行程 | LLM 本身 |

## 文件结构

```
travel-agent/
├── main.py           # 主入口 - 交互式 CLI
├── agent.py          # ReAct Agent 核心引擎
├── tools.py          # 工具定义与实现
├── config.py         # 配置文件（API Key 等）
├── requirements.txt  # Python 依赖
└── README.md         # 说明文档
```

## ReAct 模式说明

ReAct = **Re**asoning + **Act**ing

Agent 的每一步都遵循「思考 → 行动 → 观察」的循环：

1. **思考（Reasoning）**: LLM 分析当前状态，决定下一步该做什么
2. **行动（Acting）**: 调用相应的工具获取信息
3. **观察（Observation）**: 接收工具返回的结果
4. **循环**: 将结果反馈给 LLM，继续思考，直到信息充足
5. **回答**: 综合所有信息，生成最终的旅行计划

## 扩展

要添加新工具，只需：

1. 在 `tools.py` 中实现函数
2. 添加 `TOOL_DEFINITIONS` 中的工具描述
3. 在 `TOOL_MAP` 中注册映射

```python
def my_new_tool(param: str) -> str:
    """工具说明"""
    return "结果"

TOOL_DEFINITIONS.append({
    "type": "function",
    "function": {
        "name": "my_new_tool",
        "description": "工具描述",
        "parameters": {
            "type": "object",
            "properties": {
                "param": {"type": "string", "description": "参数说明"}
            },
            "required": ["param"]
        }
    }
})

TOOL_MAP["my_new_tool"] = my_new_tool
```
