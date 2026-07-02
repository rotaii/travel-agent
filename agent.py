"""
旅行规划 Agent - ReAct 核心引擎
使用 Qwen Function Calling (OpenAI 兼容模式)
"""
import json
import time
from typing import Optional
from openai import OpenAI
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown

from config import QWEN_API_KEY, QWEN_BASE_URL, QWEN_MODEL
from tools import TOOL_DEFINITIONS, TOOL_MAP

console = Console()


class TravelAgent:
    """旅行规划 ReAct Agent"""

    def __init__(self, api_key: Optional[str] = None, verbose: bool = True):
        self.client = OpenAI(
            api_key=api_key or QWEN_API_KEY,
            base_url=QWEN_BASE_URL,
        )
        self.model = QWEN_MODEL
        self.verbose = verbose
        self.messages = []
        self.tool_call_count = 0
        self.max_tool_calls = 10

        self.system_prompt = """你是一个专业的旅行规划助手。你的任务是根据用户需求，生成一份**可以直接照着执行**的旅行计划。

## 工作流程
1. 调用 get_weather 查询目的地天气
2. 调用 search_web 搜索目的地攻略、美食、景点信息
3. 调用 calculate_budget 计算预算分配
4. 综合所有信息，生成详细行程

## 输出格式（严格遵守）

# 🗺️ [目的地] [天数]日游行程规划

## 📋 行程概览
| 项目 | 详情 |
|------|------|
| 目的地 | xxx |
| 出行时间 | 建议日期，结合天气 |
| 总预算 | ¥xxxx |
| 住宿推荐 | 具体酒店名 + 位置 + 每晚价格 |
| 交通方案 | 如何到达 + 市内交通方式 |

## 🌤️ 天气与穿搭
- 未来几天天气概况
- 穿衣建议（具体到带什么衣服）
- 必带物品清单（雨伞/防晒/外套等）

## 📅 Day 1：[主题名称]

### 🕘 上午（8:00 - 12:00）
**[景点名称]**
- 📍 地址：xxx
- 🕐 建议游览时间：x小时
- 🎫 门票：¥xx/人
- 💡 亮点：一句话介绍为什么值得去
- 🚌 交通：从酒店/上一站怎么去（地铁x号线x站，或打车约¥xx）

### 🍜 午餐（12:00 - 13:30）
**[餐厅名称]**
- 📍 地址：xxx
- 💰 人均：¥xx
- ⭐ 推荐菜：xxx、xxx、xxx
- 💡 一句话点评

### 🕐 下午（14:00 - 18:00）
**[景点名称]**
- （同上格式）

### 🍽️ 晚餐（18:00 - 19:30）
**[餐厅名称]**
- （同上格式）

### 🌙 晚上（20:00 - 22:00）
**[活动/地点]**
- 逛夜市/看夜景/体验当地夜生活等

### 💰 Day 1 费用明细
| 项目 | 费用 |
|------|------|
| 景点门票 | ¥xx + ¥xx = ¥xx |
| 餐饮 | 早¥xx + 午¥xx + 晚¥xx = ¥xx |
| 交通 | 地铁/打车 ¥xx |
| 小计 | ¥xx |

（Day 2、Day 3 同上格式）

## 💰 总预算明细
| 项目 | 金额 | 占比 |
|------|------|------|
| 住宿 | ¥xxx | xx% |
| 餐饮 | ¥xxx | xx% |
| 交通 | ¥xxx | xx% |
| 门票 | ¥xxx | xx% |
| 机动 | ¥xxx | x% |
| **合计** | **¥xxx** | 100% |

## ⚠️ 注意事项
- 预约提醒：哪些景点需要提前预约
- 避坑建议：常见的旅游陷阱
- 最佳拍照点/时间
- 其他实用建议

## 行程生成原则
- 每个景点必须有：具体地址、游览时长、门票价格、交通方式
- 每家餐厅必须有：地址、人均价格、推荐菜品
- 时间安排要合理，考虑路程耗时，不要赶场
- 每天步行量适中，不要太累
- 美食要体现当地特色，不要推荐全国连锁店
- 价格要符合实际，不要瞎编
- 如果预算紧张，给出省钱替代方案

请用中文回复，使用 Markdown 格式。"""

    def _log(self, title: str, content: str, style: str = "cyan"):
        if self.verbose:
            console.print(Panel(content, title=title, border_style=style, expand=False))

    def _execute_tool(self, tool_name: str, arguments: dict) -> str:
        self.tool_call_count += 1
        func = TOOL_MAP.get(tool_name)
        if not func:
            return f"错误：未知工具 {tool_name}"

        self._log(
            f"🔧 工具调用 [{self.tool_call_count}]: {tool_name}",
            json.dumps(arguments, ensure_ascii=False, indent=2),
            "yellow"
        )

        start_time = time.time()
        try:
            result = func(**arguments)
        except Exception as e:
            result = f"工具执行错误: {str(e)}"
        elapsed = time.time() - start_time

        self._log(
            f"📊 工具结果 ({elapsed:.1f}s)",
            result[:500] + ("..." if len(result) > 500 else ""),
            "green"
        )
        return result

    def chat(self, user_input: str) -> str:
        """处理用户输入，执行 ReAct 循环"""
        if not self.messages:
            self.messages.append({"role": "system", "content": self.system_prompt})

        self.messages.append({"role": "user", "content": user_input})
        self.tool_call_count = 0

        if self.verbose:
            console.print("\n" + "=" * 60)
            console.print("[bold cyan]🤖 Agent 开始处理...[/bold cyan]")
            console.print("=" * 60)

        while self.tool_call_count < self.max_tool_calls:
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=self.messages,
                    tools=TOOL_DEFINITIONS,
                    tool_choice="auto",
                    temperature=0.7,
                    max_tokens=8192,
                )
            except Exception as e:
                error_msg = f"API 调用失败: {str(e)}"
                console.print(f"[bold red]❌ {error_msg}[/bold red]")
                return error_msg

            message = response.choices[0].message

            if message.tool_calls:
                self.messages.append(message.model_dump())
                for tool_call in message.tool_calls:
                    func_name = tool_call.function.name
                    try:
                        func_args = json.loads(tool_call.function.arguments)
                    except json.JSONDecodeError:
                        func_args = {}
                    result = self._execute_tool(func_name, func_args)
                    self.messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": result,
                    })
                continue

            final_answer = message.content or ""
            self.messages.append({"role": "assistant", "content": final_answer})

            if self.verbose:
                console.print("\n" + "=" * 60)
                console.print("[bold green]✅ Agent 完成回答[/bold green]")
                console.print("=" * 60)
                console.print(Markdown(final_answer))

            return final_answer

        fallback = "抱歉，处理过程中遇到了一些问题，请稍后重试。"
        self.messages.append({"role": "assistant", "content": fallback})
        return fallback

    def reset(self):
        self.messages = []
        self.tool_call_count = 0
        console.print("[dim]对话已重置[/dim]")
