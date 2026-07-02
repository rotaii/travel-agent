#!/usr/bin/env python3
"""
旅行规划 Agent - 主入口
交互式命令行界面
"""
import sys
import os
from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich.prompt import Prompt
from rich.markdown import Markdown

from agent import TravelAgent
from config import QWEN_API_KEY

console = Console()

BANNER = """
╔══════════════════════════════════════════════════════════╗
║           🌍 旅行规划 Agent (ReAct 模式)                ║
║                                                          ║
║   技术栈: Python + Qwen Function Calling                 ║
║   模  型: qwen-max (阿里云百炼平台)                      ║
║                                                          ║
║   工具集:                                                ║
║     🔍 search_web    - 搜索旅行攻略                      ║
║     🌤️  get_weather   - 查询城市天气                      ║
║     💰 calculate_budget - 计算预算                       ║
║     📋 generate_itinerary - 生成行程 (LLM)               ║
║                                                          ║
║   命令: /reset 重置对话 | /quit 退出                     ║
╚══════════════════════════════════════════════════════════╝
"""

EXAMPLES = [
    "我想去广州玩3天，预算2000元，喜欢美食",
    "北京5日游，预算5000元，对历史文化感兴趣",
    "成都4天，3000元预算，爱吃辣，想看大熊猫",
    "杭州周末2日游，预算1500元，喜欢自然风光",
]


def check_api_key():
    """检查 API Key 是否配置"""
    if QWEN_API_KEY in ("YOUR_API_KEY_HERE", ""):
        console.print(Panel(
            "[bold red]❌ 未配置 Qwen API Key！[/bold red]\n\n"
            "请通过以下方式之一设置:\n\n"
            "  [cyan]方式1:[/cyan] 设置环境变量\n"
            "    export QWEN_API_KEY='your-api-key-here'\n\n"
            "  [cyan]方式2:[/cyan] 直接修改 config.py 中的 QWEN_API_KEY\n\n"
            "[dim]获取 API Key: https://bailian.console.aliyun.com/[/dim]",
            title="配置错误",
            border_style="red",
        ))
        sys.exit(1)


def main():
    """主函数"""
    check_api_key()

    console.print(BANNER, style="bold cyan")

    # 初始化 Agent
    agent = TravelAgent(verbose=True)

    # 显示示例
    console.print("[bold]💡 试试这些示例:[/bold]")
    for i, ex in enumerate(EXAMPLES, 1):
        console.print(f"  [cyan]{i}.[/cyan] {ex}")
    console.print()

    # 交互循环
    while True:
        try:
            user_input = Prompt.ask(
                "\n[bold green]🎒 你想去哪里旅行[/bold green]"
            ).strip()
        except (KeyboardInterrupt, EOFError):
            console.print("\n👋 再见，祝旅途愉快！")
            break

        if not user_input:
            continue

        # 命令处理
        if user_input.lower() in ("/quit", "/exit", "quit", "exit"):
            console.print("👋 再见，祝旅途愉快！")
            break

        if user_input.lower() in ("/reset", "reset"):
            agent.reset()
            continue

        # 快捷数字选择
        if user_input.isdigit() and 1 <= int(user_input) <= len(EXAMPLES):
            user_input = EXAMPLES[int(user_input) - 1]
            console.print(f"[dim]→ {user_input}[/dim]")

        # 处理用户请求
        try:
            agent.chat(user_input)
        except KeyboardInterrupt:
            console.print("\n[yellow]已中断当前请求[/yellow]")
        except Exception as e:
            console.print(f"[red]处理出错: {str(e)}[/red]")


if __name__ == "__main__":
    main()
