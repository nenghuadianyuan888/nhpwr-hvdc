# -*- coding: utf-8 -*-
"""API 外链发布 worker（wave4：telegra.ph + graph.org 并行分片批量发布，每平台万级）

由 GitHub Actions matrix 调用，每个分片：
  1) 从多个站群站点 sitemap（默认 5 个航空电源站，hvdc 标题池已用尽）取新闻文章，按 shard 取互不重叠切片
  2) 过滤台账 tools/backlinks_extra.json 里已用过的标题
  3) 对 telegra.ph / graph.org 各发布 --per-platform 篇（新开账号、定期轮换账号，
     遇 FLOOD_WAIT 自适应退避/换号）
  4) 每篇回访验证页面 200 且含 hvdc.nhpwr.com，结果写 results/<wave>_<shard>.json
"""
import argparse, json, os, random, re, sys, time
from concurrent.futures import ThreadPoolExecutor
import requests

BASE = 'https://hvdc.nhpwr.com'
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0 Safari/537.36'
AUTHOR = 'Jinan Nenghua Electromechanical Equipment Co., Ltd.'
PLATFORMS = [('telegraph', 'https://api.telegra.ph', 'Telegraph'),
             ('graph', 'https://api.graph.org', 'Graph.org')]
AVIATION = [('https://gpu.nhpwr.com/', '航空地面电源 GPU'),
            ('https://400hz.nhpwr.com/', '400Hz 中频电源'),
            ('https://junyong.nhpwr.com/', '军用电源'),
            ('https://trailer.nhpwr.com/', '拖车式电源'),
            ('https://aviationpower.nhpwr.com/', 'Aviation Ground Power')]

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEDGER = os.path.join(ROOT, 'tools', 'backlinks_extra.json')
RESULTS_DIR = os.path.join(ROOT, 'results')
DEFAULT_SOURCES = ['gpu.nhpwr.com', '400hz.nhpwr.com', 'junyong.nhpwr.com', 'trailer.nhpwr.com', 'aviationpower.nhpwr.com']

S = requests.Session()
S.headers.update({'User-Agent': UA})


def log(*a):
    print(*a, flush=True)


def sitemap_articles(hosts=None):
    hosts = hosts or DEFAULT_SOURCES
    urls = set()
    for host in hosts:
        try:
            idx = S.get(f'https://{host}/sitemap.xml', timeout=40).text
        except Exception as e:
            log('sitemap idx err', host, e); continue
        maps = re.findall(r'<loc>([^<]+\.xml)</loc>', idx) or [f'https://{host}/sitemap-{i}.xml' for i in range(1, 15)]
        for m in maps:
            try:
                t = S.get(m, timeout=40).text
            except Exception as e:
                log('sitemap err', m, e); continue
            urls.update(u for u in re.findall(r'<loc>([^<]+)</loc>', t) if '/news/' in u and u.endswith('.html'))
    return sorted(urls)


def ledger_titles():
    try:
        d = json.load(open(LEDGER, encoding='utf-8'))
    except Exception:
        d = []
    s = set()
    for x in d:
        n = x.get('name', '')
        if n.startswith(('Telegraph: ', 'Graph.org: ', 'Deed.page: ')):
            s.add(n.split(': ', 1)[1].strip())
    return s


def fetch_meta(u):
    try:
        r = S.get(u, timeout=20); r.encoding = 'utf-8'
        ti = re.search(r'<title>([^<]+)</title>', r.text)
        de = re.search(r'<meta name="description" content="([^"]+)"', r.text)
        if not ti:
            return None
        title = ti.group(1).split('_')[0].strip()
        desc = de.group(1).strip() if de else title
        return (u, title, desc)
    except Exception:
        return None


def create_account(api):
    r = S.post(api + '/createAccount', data={'short_name': 'NenghuaHVDC', 'author_name': AUTHOR}, timeout=30)
    j = r.json()
    if not j.get('ok'):
        raise RuntimeError(f'createAccount fail: {j}')
    return j['result']['access_token']


def verify(url):
    for _ in range(2):
        try:
            r = S.get(url, timeout=25)
            if r.status_code == 200 and 'hvdc.nhpwr.com' in r.text.lower():
                return True
        except Exception:
            pass
        time.sleep(2)
    return False


def make_blocks(u, title, desc, idx):
    av, av_name = AVIATION[idx % len(AVIATION)]
    return [
        {'tag': 'p', 'children': [desc]},
        {'tag': 'p', 'children': ['原文：', {'tag': 'a', 'attrs': {'href': u}, 'children': [title]}]},
        {'tag': 'p', 'children': ['产品中心：', {'tag': 'a', 'attrs': {'href': BASE + '/product.html'}, 'children': ['HVDC 高压直流电源产品中心']},
                                 ' ｜ ', {'tag': 'a', 'attrs': {'href': BASE + '/'}, 'children': ['济南能华机电设备有限公司']}]},
        {'tag': 'p', 'children': ['相关站点：', {'tag': 'a', 'attrs': {'href': av}, 'children': [av_name]}]},
    ]


def post_page(api, token, title, blocks):
    try:
        r = S.post(api + '/createPage', data={
            'access_token': token, 'title': title[:200], 'author_name': AUTHOR,
            'content': json.dumps(blocks, ensure_ascii=False), 'return_content': 'true'}, timeout=40)
        try:
            return r.json()
        except Exception:
            return {'ok': False, 'error': f'http {r.status_code}: {r.text[:100]}'}
    except Exception as e:
        return {'ok': False, 'error': 'exc: ' + str(e)[:100]}


def publish_platform(plat, api, label, items, target, shard, rot=30):
    if target <= 0 or not items:
        return []
    out = []
    token = None
    used_on_token = 0
    fails = 0
    for idx, (u, title, desc) in enumerate(items):
        if len(out) >= target or fails >= 25:
            break
        if token is None or used_on_token >= rot:
            try:
                token = create_account(api)
                used_on_token = 0
                log(f'[{plat}] new account #{len(out)}')
            except Exception as e:
                log(f'[{plat}] account err {e}'); time.sleep(5); token = None; fails += 1; continue
        blocks = make_blocks(u, title, desc, idx + shard)
        j = None
        for attempt in range(4):
            j = post_page(api, token, title, blocks)
            if j.get('ok'):
                break
            err = str(j.get('error', ''))
            m = re.search(r'FLOOD_WAIT_(\d+)', err)
            if m:
                sec = int(m.group(1))
                if sec <= 60:
                    time.sleep(sec + 3)
                else:
                    token = None  # rotate account
                    break
            elif 'title' in err.lower() or 'TITLE' in err:
                token = None; break
            else:
                time.sleep(3 + attempt * 3)
        if not j or not j.get('ok'):
            fails += 1
            token = None
            log(f'[{plat}] fail {title[:30]} :: {str((j or {}).get("error"))[:100]}')
            time.sleep(2)
            continue
        url = j['result']['url']
        ok = verify(url)
        rec = {'plat': plat, 'label': label, 'title': title[:60], 'url': url, 'src': u,
               'verified': ok, 'ts': time.strftime('%Y-%m-%d %H:%M:%S')}
        out.append(rec)
        used_on_token += 1
        fails = 0
        if len(out) % 10 == 0 or len(out) == target:
            log(f'[{plat}] progress {len(out)}/{target} last={url}')
        time.sleep(1.0)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--shard', type=int, default=1)
    ap.add_argument('--shards', type=int, default=1)
    ap.add_argument('--per-platform', type=int, default=250)
    ap.add_argument('--seed', type=int, default=20270101)
    ap.add_argument('--wave', default='wave4')
    ap.add_argument('--sources', default=','.join(DEFAULT_SOURCES))
    a = ap.parse_args()

    used = ledger_titles()
    arts = sitemap_articles([h.strip() for h in a.sources.split(',') if h.strip()])
    random.Random(a.seed).shuffle(arts)
    mine = arts[a.shard - 1::a.shards]
    log(f'shard {a.shard}/{a.shards} articles={len(arts)} mine={len(mine)} used_titles={len(used)}')

    need = a.per_platform + 60
    cand = mine[:min(len(mine), need * 4)]
    items = []
    seen_t = set()
    with ThreadPoolExecutor(max_workers=8) as ex:
        for meta in ex.map(fetch_meta, cand):
            if meta and meta[1] not in used and meta[1] not in seen_t:
                items.append(meta)
                seen_t.add(meta[1])
                if len(items) >= need:
                    break
    log('candidates ready', len(items))

    allrecs = []
    for plat, api, label in PLATFORMS:
        recs = publish_platform(plat, api, label, items, a.per_platform, a.shard)
        allrecs += recs
        os.makedirs(RESULTS_DIR, exist_ok=True)
        p = os.path.join(RESULTS_DIR, f'{a.wave}_{a.shard}.json')
        json.dump(allrecs, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    log('SUMMARY', json.dumps({p: sum(1 for r in allrecs if r['plat'] == p) for p, _, _ in PLATFORMS}),
        'verified', sum(1 for r in allrecs if r['verified']))
    json.dump(allrecs, open(os.path.join(RESULTS_DIR, f'{a.wave}_{a.shard}.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
