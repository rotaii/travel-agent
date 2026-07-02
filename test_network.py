"""
网络连通性测试脚本
运行: python test_network.py
"""
import requests
import time

tests = [
    ("百度", "https://www.baidu.com"),
    ("Bing 中国", "https://cn.bing.com"),
    ("维基百科中文", "https://zh.wikipedia.org/api/rest_v1/page/summary/杭州"),
    ("DuckDuckGo", "https://api.duckduckgo.com/?q=test&format=json"),
    ("wttr.in 天气", "https://wttr.in/杭州?format=j1"),
    ("阿里云百炼 API", "https://dashscope.aliyuncs.com"),
    ("百度百科", "https://baike.baidu.com/api/openapi/BaikeLemmaCardApi?scope=103&format=json&appid=0&bk_key=杭州&bk_length=100"),
]

print("=" * 55)
print("  🌐 网络连通性测试")
print("=" * 55)

passed = 0
failed = 0

for name, url in tests:
    try:
        start = time.time()
        resp = requests.get(url, timeout=10, headers={"User-Agent": "Mozilla/5.0"})
        elapsed = time.time() - start
        status = resp.status_code
        if status < 400:
            print(f"  ✅ {name:<16} | {status} | {elapsed:.1f}s")
            passed += 1
        else:
            print(f"  ❌ {name:<16} | {status} | {elapsed:.1f}s")
            failed += 1
    except requests.exceptions.ConnectTimeout:
        print(f"  ❌ {name:<16} | 连接超时")
        failed += 1
    except requests.exceptions.ConnectionError as e:
        err = str(e).split("(Caused")[0].strip()[:40]
        print(f"  ❌ {name:<16} | 连接失败: {err}")
        failed += 1
    except Exception as e:
        print(f"  ❌ {name:<16} | 错误: {str(e)[:40]}")
        failed += 1

print("=" * 55)
print(f"  结果: {passed} 通过 / {failed} 失败 / {passed+failed} 总计")

if failed == 0:
    print("  🎉 全部通过！搜索功能应该能正常使用了。")
elif passed >= 3:
    print("  ⚠️  部分通过，Agent 可以运行，搜索可能受限。")
else:
    print("  🚫 大部分不通，Agent 能运行但搜索不可用。")
print("=" * 55)
