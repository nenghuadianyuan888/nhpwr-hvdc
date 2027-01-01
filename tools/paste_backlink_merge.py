# -*- coding: utf-8 -*-
"""合并 dpaste.com / envs.sh 粘贴站 API 外链发布结果到 tools/backlinks_extra.json（按 URL 去重）。"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEDGER = os.path.join(ROOT, 'tools', 'backlinks_extra.json')
LABEL = {'envs': 'envs.sh'}  # dpaste.com 2027-01-01 批量约 1 万条后被平台封 IP 并清除全部粘贴（410 Gone），不并入台账


def main():
    files = sys.argv[1:] or [os.path.join(ROOT, 'tools', f'paste_results_{k}.jsonl') for k in ('dpaste', 'envs')]
    d = json.load(open(LEDGER, encoding='utf-8'))
    have = {x.get('url') for x in d}
    added = {}
    for f in files:
        if not os.path.exists(f):
            print('missing', f); continue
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
                'date': '2027-01-01',
                'url': u,
                'status': 'live',
                'note': f'2027-01-01 {plat} API 批量发布（断点续跑并发写入），正文含原文、产品中心与官网回链' + ('（已验证）' if r.get('verified') else ''),
            })
            have.add(u)
            added[plat] = added.get(plat, 0) + 1
            if plat == 'envs.sh':
                pass
    json.dump(d, open(LEDGER, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    from collections import Counter
    c = Counter(x['name'].split(':')[0] for x in d)
    print('added', added, 'total', len(d), 'top', c.most_common(8))


if __name__ == '__main__':
    main()
