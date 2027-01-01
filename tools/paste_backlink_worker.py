# -*- coding: utf-8 -*-
"""可收录粘贴站 API 批量发布外链 worker（dpaste.com / envs.sh）
用法: python3 tools/paste_backlink_worker.py dpaste 10000 [workers] [offset]
每条内容来自站内一篇新闻文章（本地 docs/news/*.html 解析标题与描述），
正文含原文链接、产品中心与官网首页，发布后立即 GET 验证 200 且含回链。
结果逐条追加写入 tools/paste_results_<platform>.jsonl，可断点续跑。
"""
import glob, json, os, random, re, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 'https://hvdc.nhpwr.com'
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0 Safari/537.36'
PLAT = sys.argv[1] if len(sys.argv) > 1 else 'dpaste'
TARGET = int(sys.argv[2]) if len(sys.argv) > 2 else 10000
WORKERS = int(sys.argv[3]) if len(sys.argv) > 3 else (8 if PLAT == 'dpaste' else 10)
OUT = os.path.join(ROOT, 'tools', f'paste_results_{PLAT}.jsonl')
LOCK = threading.Lock()

local = requests.Session()
local.trust_env = False


def load_articles():
    files = sorted(glob.glob(os.path.join(ROOT, 'docs', 'news', '*.html')))
    arts = []
    for f in files:
        try:
            t = open(f, encoding='utf-8', errors='ignore').read()
            ti = re.search(r'<title>([^<]+)</title>', t)
            de = re.search(r'<meta name="description" content="([^"]+)"', t)
            if not ti:
                continue
            title = ti.group(1).split('_')[0].strip()
            desc = de.group(1).strip() if de else title
            slug = os.path.basename(f)
            arts.append((f'{BASE}/news/{slug}', title, desc))
        except Exception:
            pass
    return arts


def done_count():
    n = 0
    if os.path.exists(OUT):
        with open(OUT, encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    n += 1
    return n


def post_dpaste(content, idx):
    r = requests.post('https://dpaste.com/api/v2/', headers={'User-Agent': UA},
                      data={'content': content, 'expiry_days': '365', 'syntax': 'text'}, timeout=40)
    if r.status_code in (200, 201) and r.text.strip().startswith('http'):
        return r.text.strip().split()[0]
    raise RuntimeError(f'dpaste {r.status_code} {r.text[:120]}')


def post_envs(content, idx):
    r = requests.post('https://envs.sh', headers={'User-Agent': UA},
                      files={'file': (f'hvdc-{idx}.txt', content.encode('utf-8'), 'text/plain')}, timeout=40)
    if r.status_code == 200 and r.text.strip().startswith('http'):
        return r.text.strip().split()[0]
    raise RuntimeError(f'envs {r.status_code} {r.text[:120]}')


def build_content(u, title, desc):
    return (f'{title}\n\n{desc}\n\n'
            f'济南能华机电设备有限公司专注高压直流电源研发制造，产品涵盖 240V/336V/800V 数据中心 HVDC 供电系统、'
            f'1kV–250kV 高压直流电源、大功率直流电源（10kW–1MW）与可编程直流电源，广泛应用于数据中心、'
            f'电解水制氢、电镀电解、工业加热、科研测试与电容充电等场景。选型时可按负载功率、输出电压、'
            f'冗余方式与通讯接口（RS485/CAN/Modbus）确定配置。\n\n'
            f'原文链接：{u}\n'
            f'产品中心：{BASE}/product.html\n'
            f'官网首页：{BASE}/\n')


def verify(url):
    for _ in range(2):
        try:
            r = requests.get(url, headers={'User-Agent': UA}, timeout=30)
            if r.status_code == 200 and 'hvdc.nhpwr.com' in r.text.lower():
                return True
        except Exception:
            pass
        time.sleep(1.5)
    return False


def main():
    arts = load_articles()
    rnd = random.Random(20270109 if PLAT == 'dpaste' else 20270110)
    order = list(range(len(arts)))
    rnd.shuffle(order)
    already = done_count()
    todo = order[already:already + TARGET]
    print(f'{PLAT}: articles={len(arts)} already={already} todo={len(todo)} workers={WORKERS}', flush=True)
    cnt = {'ok': 0, 'fail': 0, 'verified': 0}
    poster = post_dpaste if PLAT == 'dpaste' else post_envs

    def work(k):
        idx = todo[k]
        u, title, desc = arts[idx]
        content = build_content(u, title, desc)
        url = None
        for attempt in range(4):
            try:
                url = poster(content, f'{PLAT}-{already + k}')
                break
            except Exception as e:
                time.sleep(2 + attempt * 4)
        if not url:
            with LOCK:
                cnt['fail'] += 1
            return
        ok = False
        try:
            ok = verify(url)
        except Exception:
            pass
        rec = {'platform': PLAT, 'url': url, 'src': u, 'title': title[:80], 'verified': ok,
               'ts': time.strftime('%Y-%m-%d %H:%M:%S')}
        with LOCK:
            with open(OUT, 'a', encoding='utf-8') as f:
                f.write(json.dumps(rec, ensure_ascii=False) + '\n')
            cnt['ok'] += 1
            cnt['verified'] += 1 if ok else 0
            if cnt['ok'] % 100 == 0:
                print(f'{PLAT} ok={cnt["ok"]} verified={cnt["verified"]} fail={cnt["fail"]} last={url}', flush=True)

    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        list(ex.map(work, range(len(todo))))
    print(f'{PLAT} DONE ok={cnt["ok"]} verified={cnt["verified"]} fail={cnt["fail"]}', flush=True)


if __name__ == '__main__':
    main()
