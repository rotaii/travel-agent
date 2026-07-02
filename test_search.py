"""
搜索功能测试 - 运行: python test_search.py
"""
import requests
import re

ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
query = "沈阳旅游景点推荐"

print("=" * 50)
print(f"  搜索测试: {query}")
print("=" * 50)

# 测试 Bing
print("\n--- Bing 搜索 ---")
try:
    resp = requests.get(
        "https://cn.bing.com/search",
        params={"q": query, "ensearch": 0, "form": "QBLH"},
        headers={"User-Agent": ua, "Accept-Language": "zh-CN,zh;q=0.9"},
        timeout=10,
    )
    print(f"状态码: {resp.status_code}")
    print(f"页面大小: {len(resp.text)} 字节")

    html = resp.text

    # 找 b_algo 位置
    algo_starts = [m.start() for m in re.finditer(r'class="b_algo"', html)]
    print(f"找到 b_algo 区块: {len(algo_starts)} 个")

    # 逐个解析
    def clean(text):
        text = re.sub(r'<[^>]+>', '', text)
        text = re.sub(r'&ensp;|&nbsp;|&#0183;|&amp;', ' ', text)
        return re.sub(r'\s+', ' ', text).strip()

    for i, start in enumerate(algo_starts[:5]):
        chunk = html[start:start + 2000]

        title = ""
        title_m = re.search(r'<h2[^>]*>\s*<a[^>]*>(.*?)</a>', chunk, re.S)
        if title_m:
            title = clean(title_m.group(1))

        snippet = ""
        for pat in [r'<p>(.*?)</p>', r'<p[^>]*>(.*?)</p>']:
            snip_m = re.search(pat, chunk, re.S)
            if snip_m:
                snippet = clean(snip_m.group(1))
                if snippet and len(snippet) > 10:
                    break
                snippet = ""

        print(f"\n  结果 {i+1}:")
        print(f"    标题: {title[:60]}")
        print(f"    摘要: {snippet[:80]}..." if snippet else "    摘要: (无)")

except Exception as e:
    print(f"错误: {e}")

# 测试百度百科
print("\n\n--- 百度百科 ---")
try:
    resp = requests.get(
        "https://baike.baidu.com/api/openapi/BaikeLemmaCardApi",
        params={"scope": 103, "format": "json", "appid": 0, "bk_key": "沈阳故宫", "bk_length": 300},
        headers={"User-Agent": "TravelAgent/1.0"},
        timeout=8,
    )
    print(f"状态码: {resp.status_code}")
    if resp.status_code == 200:
        data = resp.json()
        abstract = data.get("abstract", "")
        print(f"  摘要: {abstract[:150]}..." if abstract else "  摘要: 空")
        print(f"  返回字段: {list(data.keys())[:10]}")
except Exception as e:
    print(f"错误: {e}")

print("\n" + "=" * 50)
