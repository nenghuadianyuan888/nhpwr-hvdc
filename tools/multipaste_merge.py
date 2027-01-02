# -*- coding: utf-8 -*-
"""合并 2027-01-02 新平台（multipaste worker 系列）外链结果到 tools/backlinks_extra.json（按 URL 去重）。
用法: python3 tools/multipaste_merge.py <jsonl...>（默认读取 tools/paste_results_<key>.jsonl 与 tools/paste_results_win_<key>.jsonl）
"""
import json, os, sys
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEDGER = os.path.join(ROOT, 'tools', 'backlinks_extra.json')
LABEL = {
    'tempsh': 'temp.sh', 'pastesdev': 'pastes.dev', 'pasters': 'paste.rs', 'txtt0vc': 'txt.t0.vc',
    'mystrs': 'paste.myst.rs', 'dpastecom': 'dpaste.com', 'dpasteorg': 'dpaste.org',
    'catbox': 'catbox.moe', 'litterbox': 'litterbox.catbox.moe', 'rentry': 'rentry.co',
}
KEYS = ['txtt0vc', 'dpasteorg', 'tempsh', 'pastesdev', 'mystrs', 'pasters', 'dpastecom']
WIN_KEYS = ['catbox', 'litterbox', 'rentry']
DATE = '2027-01-02'


def main():
    files = sys.argv[1:]
    if not files:
        files = [os.path.join(ROOT, 'tools', f'paste_results_{k}.jsonl') for k in KEYS] + \
                [os.path.join(ROOT, 'tools', 'paste_results_win_all.jsonl')]
    d = json.load(open(LEDGER, encoding='utf-8'))
    have = {x.get('url') for x in d}
    added = Counter()
    for f in files:
        if not os.path.exists(f):
            print('skip missing', f); continue
        for line in open(f, encoding='utf-8'):
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except Exception:
                continue
            u = r.get('url')
            if not u or u in have:
                continue
            plat = LABEL.get(r.get('platform'), r.get('platform') or 'paste')
            d.append({
                'name': f'{plat}: {r.get("title", "")[:60]}',
                'date': DATE,
                'url': u,
                'status': 'live',
                'note': f'{DATE} {plat} 批量发布（新平台适配器 multipaste_worker），正文含原文、产品中心与官网回链' + ('（已验证）' if r.get('verified') else ''),
            })
            have.add(u)
            added[plat] += 1
    json.dump(d, open(LEDGER, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    c = Counter(x['name'].split(':')[0] for x in d)
    print('added', dict(added), 'sum_added', sum(added.values()), 'total', len(d))
    print('top', c.most_common(12))


if __name__ == '__main__':
    main()
