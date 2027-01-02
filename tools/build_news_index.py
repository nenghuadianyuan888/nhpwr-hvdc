# -*- coding: utf-8 -*-
"""把 docs/news/*.html 的 (url,title,desc) 缓存成 tools/news_index.json，供多平台 worker 快速读取。"""
import glob, json, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 'https://hvdc.nhpwr.com'
arts = []
for f in sorted(glob.glob(os.path.join(ROOT, 'docs', 'news', '*.html'))):
    try:
        t = open(f, encoding='utf-8', errors='ignore').read()
        ti = re.search(r'<title>([^<]+)</title>', t)
        de = re.search(r'<meta name="description" content="([^"]+)"', t)
        if not ti:
            continue
        title = ti.group(1).split('_')[0].strip()
        desc = de.group(1).strip() if de else title
        arts.append([f'{BASE}/news/{os.path.basename(f)}', title, desc])
    except Exception:
        pass
out = os.path.join(ROOT, 'tools', 'news_index.json')
json.dump(arts, open(out, 'w', encoding='utf-8'), ensure_ascii=False)
print('index', len(arts), '->', out)
