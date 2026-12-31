# -*- coding: utf-8 -*-
"""IndexNow 全量推送：读取 docs/sitemap-N.xml 分片中的全部 URL，按 500 条/批提交到 api.indexnow.org
（覆盖 Bing / Yandex / Seznam / Naver 等，Bing 侧同时用于 Copilot/AI 检索索引）。
用法: python3 tools/indexnow_push.py [--limit N] [--dry-run]
"""
import os, re, sys, json, time, glob, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
TOOLS = os.path.join(ROOT, "tools")
DOMAIN = "https://hvdc.nhpwr.com"
BATCH = 500


def all_urls():
    urls = []
    for f in sorted(glob.glob(os.path.join(DOCS, "sitemap-*.xml")), key=lambda p: int(re.search(r"sitemap-(\d+)", p).group(1))):
        urls += re.findall(r"<loc>(.*?)</loc>", open(f, encoding="utf-8").read())
    urls += [DOMAIN + "/sitemap.xml"] + [f"{DOMAIN}/sitemap-{i}.xml" for i in range(1, 8)]
    return list(dict.fromkeys(urls))


def main():
    cfg = json.load(open(os.path.join(TOOLS, "indexnow.json"), encoding="utf-8"))
    key = cfg["key"]
    urls = all_urls()
    limit = None
    if "--limit" in sys.argv:
        limit = int(sys.argv[sys.argv.index("--limit") + 1])
    if limit:
        urls = urls[:limit]
    print("total urls", len(urls))
    if "--dry-run" in sys.argv:
        print(urls[:3], urls[-3:])
        return
    ok = err = 0
    for i in range(0, len(urls), BATCH):
        chunk = urls[i:i + BATCH]
        data = json.dumps({"host": "hvdc.nhpwr.com", "key": key, "keyLocation": f"{DOMAIN}/{key}.txt", "urlList": chunk}).encode()
        req = urllib.request.Request("https://api.indexnow.org/indexnow", data=data,
                                     headers={"Content-Type": "application/json; charset=utf-8"})
        try:
            st = urllib.request.urlopen(req, timeout=30).status
            ok += 1
            print(f"batch {i // BATCH + 1}/{(len(urls) + BATCH - 1) // BATCH} ({len(chunk)}) -> {st}", flush=True)
        except Exception as e:
            err += 1
            print(f"batch {i // BATCH + 1} FAIL {e}", flush=True)
        time.sleep(0.5)
    print("done batches ok", ok, "fail", err)


if __name__ == "__main__":
    main()
