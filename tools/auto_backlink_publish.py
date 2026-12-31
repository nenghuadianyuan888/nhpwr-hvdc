# -*- coding: utf-8 -*-
"""自动外链发布器（2027-01-01 批次提炼）
用法: TG_TOKEN=xxx python3 tools/auto_backlink_publish.py
- Telegraph: 从站内 sitemap 抽样文章 -> createPage 发布含回链页面并验证
- Rentry: rentry.co / rentry.org 匿名 API 发布（每 20s 一篇，避免 429 e051 冷却）
- dpaste: dpaste.org / dpaste.com 匿名 API 发布
所有平台均在发布后回访验证正文含 https://hvdc.nhpwr.com 才记入 tools/backlinks_extra.json
"""
import json, os, re, time, random, requests
BASE = 'https://hvdc.nhpwr.com'
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0 Safari/537.36'
LEDGER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'backlinks_extra.json')
TG_TOKEN = os.environ.get('TG_TOKEN', '')

def verify(url):
    for _ in range(2):
        try:
            r = requests.get(url, headers={'User-Agent': UA}, timeout=20)
            if r.status_code == 200 and 'hvdc.nhpwr.com' in r.text.lower():
                return True
        except Exception:
            pass
        time.sleep(2)
    return False

def record(name, url, note):
    d = json.load(open(LEDGER, encoding='utf-8')) if os.path.exists(LEDGER) else []
    if any(x.get('url') == url for x in d):
        return
    d.append({'name': name, 'date': time.strftime('%Y-%m-%d'), 'url': url, 'status': 'live', 'note': note})
    json.dump(d, open(LEDGER, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

def telegraph_batch(n=10):
    if not TG_TOKEN:
        print('TG_TOKEN empty, skip telegraph'); return
    allu = []
    for i in range(1, 8):
        allu += re.findall(r'<loc>([^<]+)</loc>', requests.get(f'{BASE}/sitemap-{i}.xml', timeout=30).text)
    news = [u for u in allu if '/news/' in u and u.endswith('.html')]
    random.seed(int(time.time()))
    random.shuffle(news)
    for u in news[:n]:
        r = requests.get(u, timeout=20); r.encoding = 'utf-8'
        ti = re.search(r'<title>([^<]+)</title>', r.text)
        de = re.search(r'<meta name="description" content="([^"]+)"', r.text)
        title = ti.group(1).split('_')[0].strip() if ti else 'HVDC Power Supply'
        desc = de.group(1).strip() if de else title
        blocks = [{'tag': 'p', 'children': [desc]},
                  {'tag': 'p', 'children': ['原文：', {'tag': 'a', 'attrs': {'href': u}, 'children': [title]}]},
                  {'tag': 'p', 'children': ['产品中心：', {'tag': 'a', 'attrs': {'href': BASE + '/product.html'}, 'children': ['HVDC 产品中心']}, ' ｜ ', {'tag': 'a', 'attrs': {'href': BASE + '/'}, 'children': ['济南能华机电']}]}]
        rr = requests.post('https://api.telegra.ph/createPage', data={'access_token': TG_TOKEN, 'title': title[:200], 'author_name': 'Jinan Nenghua Electromechanical Equipment Co., Ltd.', 'content': json.dumps(blocks, ensure_ascii=False), 'return_content': 'true'}, timeout=30).json()
        if rr.get('ok'):
            url = rr['result']['url']
            if verify(url):
                record('Telegraph: ' + title[:60], url, 'auto publish, link verified')
                print('OK', url)
        time.sleep(1.2)

if __name__ == '__main__':
    telegraph_batch(10)
