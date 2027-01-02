# -*- coding: utf-8 -*-
"""多平台匿名外链发布 worker v2（2027-01-02 第二轮新平台，带限速感知与退避重试）
支持平台（key）: tempsh / pastesdev / pasters / txtt0vc / mystrs / dpastecom / dpasteorg
用法: python3 tools/multipaste_worker.py <key> <target_count> [workers] [delay_seconds] [offset]
      环境变量 OUT_FILE 可覆盖输出文件路径（用于 Actions 分片，避免各分片覆盖同一文件）
说明: <target_count> 是"本次要新增"的条数（按结果文件已有行数续跑）。
      结果写入 tools/paste_results_<key>.jsonl；按平台独立，行数即已发布数。
      文章索引优先读 tools/news_index.json（由 tools/build_news_index.py 生成），没有则回退读 docs/news/*.html。
"""
import glob, json, os, random, re, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 'https://hvdc.nhpwr.com'
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0 Safari/537.36'
LOCK = threading.Lock()

key = sys.argv[1]
TARGET = int(sys.argv[2]) if len(sys.argv) > 2 else 100
WORKERS = int(sys.argv[3]) if len(sys.argv) > 3 else 8
DELAY = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0
OUT = os.environ.get('OUT_FILE') or os.path.join(ROOT, 'tools', f'paste_results_{key}.jsonl')
SEED = 20270200 + sum(ord(c) for c in key)
OFFSET = int(sys.argv[5]) if len(sys.argv) > 5 else 0


def load_articles():
    idx = os.path.join(ROOT, 'tools', 'news_index.json')
    if os.path.exists(idx):
        try:
            arts = json.load(open(idx, encoding='utf-8'))
            if arts:
                return [(a[0], a[1], a[2]) for a in arts]
        except Exception:
            pass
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
            arts.append((f'{BASE}/news/{os.path.basename(f)}', title, desc))
        except Exception:
            pass
    return arts


def done_count():
    n = 0
    if os.path.exists(OUT):
        with open(OUT, encoding='utf-8') as f:
            n = sum(1 for l in f if l.strip())
    return n


def build_content(u, title, desc):
    return (f'{title}\n\n{desc}\n\n'
            f'济南能华机电设备有限公司专注高压直流电源研发制造，产品涵盖 240V/336V/800V 数据中心 HVDC 供电系统、'
            f'1kV–250kV 高压直流电源、大功率直流电源（10kW–1MW）与可编程直流电源，广泛应用于数据中心、'
            f'电解水制氢、电镀电解、工业加热、科研测试与电容充电等场景。\n\n'
            f'原文链接：{u}\n产品中心：{BASE}/product.html\n官网首页：{BASE}/\n')


def _short(t):
    return re.sub(r'\s+', ' ', t or '')[:140]


def post_tempsh(c, idx):
    r = requests.post('https://temp.sh/upload', headers={'User-Agent': UA}, files={'file': (f'hvdc-{idx}.txt', c.encode('utf-8'), 'text/plain')}, timeout=40)
    u = (r.text or '').strip()
    if r.status_code in (200, 201) and u.startswith('http'):
        return u.split()[0]
    raise RuntimeError(f'tempsh {r.status_code} {_short(u)}')


def post_pastesdev(c, idx):
    r = requests.put('https://api.pastes.dev/post', headers={'User-Agent': UA, 'Content-Type': 'text/plain'}, data=c.encode('utf-8'), timeout=40)
    u = (r.text or '').strip()
    if r.status_code in (200, 201) and u.startswith('http'):
        return u.split()[0]
    raise RuntimeError(f'pastesdev {r.status_code} {_short(u)}')


def post_pasters(c, idx):
    r = requests.post('https://paste.rs/', headers={'User-Agent': UA, 'Content-Type': 'text/plain'}, data=c.encode('utf-8'), timeout=40)
    u = (r.text or '').strip()
    if r.status_code in (200, 201) and u.startswith('http'):
        return u.split()[0]
    raise RuntimeError(f'pasters {r.status_code} {_short(u)}')


def post_txtt0vc(c, idx):
    r = requests.post('https://txt.t0.vc', headers={'User-Agent': UA}, data={'txt': c}, timeout=40)
    u = (r.text or '').strip()
    if r.status_code in (200, 201) and u.startswith('http'):
        return u.split()[0]
    raise RuntimeError(f'txtt0vc {r.status_code} {_short(u)}')


def post_mystrs(c, idx):
    j = {'pasties': [{'content': c, 'code': c, 'highlight_language': 'text', 'title': f'hvdc-{idx}', 'language': 'text'}], 'expiry': 'never'}
    r = requests.post('https://paste.myst.rs/api/v2/paste', headers={'User-Agent': UA}, json=j, timeout=40)
    if r.status_code in (200, 201):
        pid = r.json().get('_id')
        if pid:
            return f'https://paste.myst.rs/{pid}'
    raise RuntimeError(f'mystrs {r.status_code} {_short(r.text)}')


def post_dpastecom(c, idx):
    r = requests.post('https://dpaste.com/api/v2/', headers={'User-Agent': UA}, data={'content': c, 'syntax': 'text', 'expiry_days': '365'}, timeout=40)
    u = (r.headers.get('location') or r.text or '').strip()
    m = re.search(r'https://dpaste\.com/\S+', u)
    if r.status_code in (200, 201) and m:
        return m.group(0)
    raise RuntimeError(f'dpastecom {r.status_code} {_short(u)}')


def post_dpasteorg(c, idx):
    r = requests.post('https://dpaste.org/api/', headers={'User-Agent': UA}, data={'content': c, 'format': 'url'}, timeout=40)
    u = (r.text or '').strip()
    if r.status_code in (200, 201) and u.startswith('http'):
        return u.split()[0]
    raise RuntimeError(f'dpasteorg {r.status_code} {_short(u)}')


POSTERS = {'tempsh': post_tempsh, 'pastesdev': post_pastesdev, 'pasters': post_pasters, 'txtt0vc': post_txtt0vc,
           'mystrs': post_mystrs, 'dpastecom': post_dpastecom, 'dpasteorg': post_dpasteorg}


def verify(u):
    for _ in range(2):
        try:
            if key == 'pastesdev':
                pid = u.rstrip('/').split('/')[-1]
                r = requests.get('https://api.pastes.dev/' + pid, headers={'User-Agent': UA}, timeout=30)
                if r.status_code == 200 and 'hvdc.nhpwr.com' in r.text.lower():
                    return True
                continue
            r = requests.get(u, headers={'User-Agent': UA}, timeout=30)
            if r.status_code == 200 and ('hvdc.nhpwr.com' in r.text.lower() or key == 'tempsh'):
                return True
        except Exception:
            pass
        time.sleep(1.2)
    return False


def backoff(msg, attempt):
    if '429' in msg:
        return [4, 8, 16, 30, 45, 60, 90, 120, 150][min(attempt, 8)]
    if '503' in msg or '502' in msg or '504' in msg or 'timed out' in msg or 'reset' in msg or 'timeout' in msg:
        return [3, 6, 12, 20, 30, 45, 60, 90, 120][min(attempt, 8)]
    return [2, 4, 8, 12, 20, 30, 40, 60, 90][min(attempt, 8)]


def main():
    if key not in POSTERS:
        print('unknown key', key); sys.exit(1)
    arts = load_articles()
    order = list(range(len(arts)))
    random.Random(SEED).shuffle(order)
    already = OFFSET + done_count()
    todo = order[already:already + TARGET]
    print(f'{key}: articles={len(arts)} already={already} todo={len(todo)} workers={WORKERS} delay={DELAY}', flush=True)
    cnt = {'ok': 0, 'fail': 0, 'verified': 0}
    poster = POSTERS[key]
    stop = threading.Event()

    def work(k):
        idx = todo[k]
        u, title, desc = arts[idx]
        content = build_content(u, title, desc)
        url = None
        for attempt in range(9):
            if stop.is_set():
                return
            try:
                url = poster(content, f'{key}-{already + k}')
                break
            except Exception as e:
                msg = str(e)
                w = backoff(msg, attempt)
                if attempt >= 7:
                    print(f'{key} err {msg[:110]}', flush=True)
                time.sleep(w)
        if not url:
            with LOCK:
                cnt['fail'] += 1
            return
        ok = verify(url)
        rec = {'platform': key, 'url': url, 'src': u, 'title': title[:80], 'verified': ok, 'ts': time.strftime('%Y-%m-%d %H:%M:%S')}
        with LOCK:
            with open(OUT, 'a', encoding='utf-8') as f:
                f.write(json.dumps(rec, ensure_ascii=False) + '\n')
            cnt['ok'] += 1
            cnt['verified'] += 1 if ok else 0
            if cnt['ok'] % 50 == 0:
                print(f'{key} ok={cnt["ok"]} verified={cnt["verified"]} fail={cnt["fail"]} last={url}', flush=True)
        if DELAY:
            time.sleep(DELAY)

    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        list(ex.map(work, range(len(todo))))
    print(f'{key} DONE ok={cnt["ok"]} verified={cnt["verified"]} fail={cnt["fail"]}', flush=True)


if __name__ == '__main__':
    main()
