"""
旅行规划 Agent - 工具集
天气查询 + 网络搜索 + 预算计算
"""
import json
import re
import requests


# ============================================================
# 1. 天气查询工具
# ============================================================

def get_weather(city: str) -> str:
    """查询城市天气信息（wttr.in 免费服务）"""
    try:
        resp = requests.get(
            f"https://wttr.in/{city}?format=j1",
            headers={"Accept-Language": "zh-CN"},
            timeout=10,
        )
        if resp.status_code == 200:
            data = resp.json()
            current = data.get("current_condition", [{}])[0]
            weather_desc = current.get("lang_zh", [{}])[0].get(
                "value", current.get("weatherDesc", [{}])[0].get("value", "未知")
            )
            temp = current.get("temp_C", "?")
            feels_like = current.get("FeelsLikeC", "?")
            humidity = current.get("humidity", "?")
            wind_speed = current.get("windspeedKmph", "?")

            forecasts = []
            for day in data.get("weather", [])[:3]:
                date = day.get("date", "?")
                max_temp = day.get("maxtempC", "?")
                min_temp = day.get("mintempC", "?")
                hourly = day.get("hourly", [])
                desc = hourly[4].get("lang_zh", [{}])[0].get("value", "?") if len(hourly) > 4 else "?"
                forecasts.append(f"  {date}: {min_temp}~{max_temp}°C, {desc}")

            return f"""📍 {city} 天气信息
━━━━━━━━━━━━━━━━━━
🌡️ 当前温度: {temp}°C（体感 {feels_like}°C）
🌤️ 天气状况: {weather_desc}
💧 湿度: {humidity}%
💨 风速: {wind_speed} km/h

📅 未来3天预报:
{chr(10).join(forecasts)}"""
    except Exception as e:
        return f"⚠️ 查询 {city} 天气失败: {str(e)}"


# ============================================================
# 2. 网络搜索工具
# ============================================================

def _clean_html(text):
    """清理 HTML 标签和实体"""
    text = re.sub(r'<[^>]+>', '', text)
    text = re.sub(r'&ensp;|&nbsp;|&#0183;|&amp;|&lt;|&gt;|&quot;', ' ', text)
    text = re.sub(r'\s+', ' ', text)
    return text.strip()


def _extract_bing_results(html):
    """
    从 Bing 搜索结果页面提取标题和摘要。
    根据实际测试：class="b_algo" 匹配到 10 个结果。
    """
    results = []

    # 策略1: 找到所有 b_algo 区块（可能是 li 或 div）
    # 先找起始位置，再找结束位置
    algo_starts = [m.start() for m in re.finditer(r'class="b_algo"', html)]

    for start in algo_starts[:8]:
        # 从起始位置往后截取一段（每个结果通常不超过 2000 字符）
        chunk = html[start:start + 2000]

        # 提取标题: <h2> 里的 <a>
        title = ""
        title_m = re.search(r'<h2[^>]*>\s*<a[^>]*>(.*?)</a>', chunk, re.S)
        if title_m:
            title = _clean_html(title_m.group(1))

        # 提取摘要: 第一个 <p> 标签
        snippet = ""
        snippet_m = re.search(r'<p>(.*?)</p>', chunk, re.S)
        if not snippet_m:
            snippet_m = re.search(r'<p[^>]*>(.*?)</p>', chunk, re.S)
        if snippet_m:
            snippet = _clean_html(snippet_m.group(1))

        if title and len(title) > 3:
            line = f"  • {title}"
            if snippet and len(snippet) > 10:
                line += f"\n    {snippet[:150]}"
            results.append(line)

    return results


def search_web(query: str) -> str:
    """
    搜索旅行攻略、景点信息、美食推荐。
    Bing → 百度 → 百度百科
    """
    ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
    headers = {"User-Agent": ua, "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8"}

    # ---- 方案1: Bing 搜索 ----
    try:
        resp = requests.get(
            "https://cn.bing.com/search",
            params={"q": query, "ensearch": 0, "form": "QBLH"},
            headers=headers,
            timeout=10,
        )
        if resp.status_code == 200:
            results = _extract_bing_results(resp.text)
            if results:
                return f"🔍 搜索「{query}」结果（Bing）:\n" + "\n".join(results)

            # 兜底: 直接提取中文文本
            html = resp.text
            all_text = re.findall(r'>([^<]{20,300})<', html)
            cn_texts = [t.strip() for t in all_text if re.search(r'[\u4e00-\u9fff]', t)]
            skip = ['登录', '注册', '©', 'Microsoft', '隐私', '条款', '帮助', '图片', '视频', '新闻', '地图', '设置']
            useful = [t for t in cn_texts if not any(x in t for x in skip)]
            if useful:
                results = [f"  {i+1}. {t[:120]}" for i, t in enumerate(useful[:5])]
                return f"🔍 搜索「{query}」结果（Bing）:\n" + "\n".join(results)
    except Exception:
        pass

    # ---- 方案2: 百度搜索 ----
    try:
        resp = requests.get(
            "https://www.baidu.com/s",
            params={"wd": query, "rn": 5},
            headers=headers,
            timeout=10,
        )
        if resp.status_code == 200:
            html = resp.text
            results = []
            items = re.findall(r'<div class="c-abstract[^"]*"[^>]*>(.*?)</div>', html, re.S)
            for i, item in enumerate(items[:5]):
                text = _clean_html(item)
                if text and len(text) > 10:
                    results.append(f"  {i+1}. {text[:150]}")
            if results:
                return f"🔍 搜索「{query}」结果（百度）:\n" + "\n".join(results)
    except Exception:
        pass

    # ---- 方案3: 百度百科 ----
    try:
        clean = re.sub(
            r'(攻略|推荐|美食|景点|旅游|旅行|介绍|怎么样|好玩|好吃|必去|必吃|本地|当地|特色|三日|两日|一日|四日|五日|\d+天|\d日)',
            '', query
        ).strip()
        if not clean:
            clean = query

        resp = requests.get(
            "https://baike.baidu.com/api/openapi/BaikeLemmaCardApi",
            params={"scope": 103, "format": "json", "appid": 0, "bk_key": clean, "bk_length": 600},
            headers={"User-Agent": "TravelAgent/1.0"},
            timeout=8,
        )
        if resp.status_code == 200:
            data = resp.json()
            abstract = data.get("abstract", "")
            if abstract:
                return f"🔍 搜索「{query}」结果（百度百科）:\n📖 {abstract[:500]}"
    except Exception:
        pass

    return f"🔍 搜索「{query}」: 暂未找到结果，Agent 将基于自身知识提供建议。"


# ============================================================
# 3. 预算计算工具
# ============================================================

def calculate_budget(items: str) -> str:
    """计算旅行预算各项费用的总和"""
    total = 0
    breakdown = []

    try:
        parsed = json.loads(items)
        if isinstance(parsed, list):
            for entry in parsed:
                name = entry.get("item", entry.get("name", "未命名"))
                cost = float(entry.get("cost", entry.get("amount", 0)))
                breakdown.append((name, cost))
                total += cost
        elif isinstance(parsed, dict):
            for name, cost in parsed.items():
                cost = float(cost)
                breakdown.append((name, cost))
                total += cost
    except (json.JSONDecodeError, TypeError):
        pattern = r'([^0-9,，.]+?)\s*[:：]?\s*(\d+(?:\.\d+)?)\s*元?'
        matches = re.findall(pattern, items)
        if matches:
            for name, cost in matches:
                name = name.strip("，,、 ")
                cost = float(cost)
                if name:
                    breakdown.append((name, cost))
                    total += cost
        else:
            numbers = re.findall(r'(\d+(?:\.\d+)?)', items)
            for n in numbers:
                total += float(n)

    if breakdown:
        lines = [f"  • {name}: ¥{cost:.0f}" for name, cost in breakdown]
        return f"""💰 预算明细
━━━━━━━━━━━━━━━━━━
{chr(10).join(lines)}
━━━━━━━━━━━━━━━━━━
💵 合计: ¥{total:.0f}"""

    return f"💰 预算合计: ¥{total:.0f}"


# ============================================================
# 工具定义
# ============================================================

TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "查询指定城市的天气信息，包括当前天气和未来3天预报。出行规划前应先查询目的地天气。",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "城市名称，如：广州、北京、上海"
                    }
                },
                "required": ["city"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_web",
            "description": "搜索旅行攻略、景点信息、美食推荐、交通指南等。输入搜索关键词即可。",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "搜索关键词，如：广州美食攻略、北京三日游推荐"
                    }
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "calculate_budget",
            "description": "计算旅行预算总和。输入各项目名称和金额。",
            "parameters": {
                "type": "object",
                "properties": {
                    "items": {
                        "type": "string",
                        "description": '预算项目，JSON格式，如：[{"item":"机票","cost":500},{"item":"酒店","cost":600}]'
                    }
                },
                "required": ["items"]
            }
        }
    }
]

TOOL_MAP = {
    "get_weather": get_weather,
    "search_web": search_web,
    "calculate_budget": calculate_budget,
}
