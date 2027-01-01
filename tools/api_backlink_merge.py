# -*- coding: utf-8 -*-
"""合并各分片 API 外链发布结果到 tools/backlinks_extra.json（去重、统计）。"""
import glob, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEDGER = os.path.join(ROOT, 'tools', 'backlinks_extra.json')
RDIR = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'results')


def main():
    d = json.load(open(LEDGER, encoding='utf-8'))
    have = {x.get('url') for x in d}
    files = sorted(glob.glob(os.path.join(RDIR, '**', 'wave*_*.json'), recursive=True))
    added = 0
    ver = 0
    for f in files:
        try:
            rs = json.load(open(f, encoding='utf-8'))
        except Exception as e:
            print('skip bad', f, e); continue
        for r in rs:
            if not r.get('url') or r['url'] in have:
                continue
            plat = 'Telegraph' if r.get('plat') == 'telegraph' else 'Graph.org'
            d.append({
                'name': f"{plat}: {r.get('title', '')[:60]}",
                'date': '2027-01-01',
                'url': r['url'],
                'status': 'live',
                'note': f"2027-01-01 API 批量发布 wave3（{plat} createPage API 分片并行，账号轮换），正文含原文与官网回链" + ('（已验证）' if r.get('verified') else ''),
            })
            have.add(r['url'])
            added += 1
            if r.get('verified'):
                ver += 1
    json.dump(d, open(LEDGER, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    by = {}
    for x in d:
        n = x.get('name', '')
        for k in ('Telegraph', 'Graph.org', 'Rentry', 'Deed.page'):
            if n.startswith(k):
                by[k] = by.get(k, 0) + 1
    print(f'files={len(files)} added={added} verified={ver} total={len(d)} by={by}')


if __name__ == '__main__':
    main()
