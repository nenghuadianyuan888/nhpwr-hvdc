# -*- coding: utf-8 -*-
"""第二轮产品词文章工厂：用扩展词库 tools/keywords_products2.json 生成新增 20,000 篇差异化技术文章。
复用 tools/article_farm.py 的 16 类角度/场景/参数核算框架，编号从 10001 起（slug: kw10001-<angle>），
写入 tools/farm_news2.json + tools/farm_manifest2.json（由 content.py 合并进站点）。
用法: python3 tools/article_farm2.py [--stats]
"""
import os, sys, json, hashlib, random
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import article_farm as af
import product_keywords as pk
import keyword_expand2 as ke2

KW_FILE = os.path.join(HERE, "keywords_products2.json")
OUT = os.path.join(HERE, "farm_news2.json")
MANIFEST = os.path.join(HERE, "farm_manifest2.json")
TARGET = 20000
START_IDX = 10001
DATE = "2026-12-31"
DOMAIN = "https://hvdc.nhpwr.com"


def register_app_spec():
    for core, scene, vs, ps in pk.APP_CORES + list(ke2.APP_CORES_NEW):
        af.APP_SPEC[core] = (vs, ps)


def select_items(items, n=TARGET):
    # 词库已按桶轮转交错排列，直接顺序取前 n 条即可保证类型均衡
    return items[:n]


def main():
    if "--stats" in sys.argv and os.path.exists(OUT):
        af.report(json.load(open(OUT, encoding="utf-8")))
        return
    register_app_spec()
    items = json.load(open(KW_FILE, encoding="utf-8"))
    sel = select_items(items, TARGET)
    print("keywords selected", len(sel), Counter(x["_b"] for x in sel))
    news, manifest = [], []
    for i, x in enumerate(sel):
        idx = START_IDX + i
        angle = af.ANGLES[i % len(af.ANGLES)]
        seed = int(hashlib.md5(f"{x['kw']}|{angle['slug']}|{idx}".encode()).hexdigest()[:8], 16)
        rng = random.Random(seed)
        c = af.build_ctx(x, idx, angle, rng)
        art = af.make_article(x, idx, angle, rng, c)
        news.append(art)
        manifest.append({"idx": idx, "keyword": x["kw"], "family": x["family"], "scene": x["scene"],
                         "V": c["V_s"], "P": c["P_s"], "I": c["I_s"], "angle": angle["label"],
                         "title": art["title"], "url": f"{DOMAIN}/news/{art['slug']}.html"})
    json.dump(news, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
    json.dump(manifest, open(MANIFEST, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    af.report(news)
    ts = [n["title"] for n in news]
    print("title at 60 cap", sum(1 for t in ts if len(t) >= 60))


if __name__ == "__main__":
    main()
