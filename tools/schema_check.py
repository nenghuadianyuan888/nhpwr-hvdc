# -*- coding: utf-8 -*-
"""结构化数据自检（参照 GitHub geo-seo-skills/schema-org-graph-builder 校验项）：
- 每页仅 1 个 JSON-LD 脚本且为 @graph
- 每个 @id 引用可在本站图谱或本页节点中解析
- 无空字符串/None 字段
- datePublished 为 ISO-8601
- 每个 @id 不重复、不冲突
用法: python3 tools/schema_check.py [--limit N]
"""
import os, re, sys, json, glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
errors, warns = [], []
count = 0
types_seen = {}
graph_ids = set()
node_by_type = {}


def check_refs(obj, ids, path, where=""):
    if isinstance(obj, dict):
        if "@id" in obj and len(obj) == 1:
            ref = obj["@id"]
            if ref not in ids:
                errors.append(f"{path}: 悬空 @id 引用 {ref} ({where})")
            return
        for k, v in obj.items():
            if v is None or (isinstance(v, str) and not v.strip()):
                errors.append(f"{path}: 空字段 {k}")
            check_refs(v, ids, path, where + "." + k)
    elif isinstance(obj, list):
        for v in obj:
            check_refs(v, ids, path, where)


files = sorted(glob.glob(os.path.join(DOCS, "**", "*.html"), recursive=True))
limit = None
if "--limit" in sys.argv:
    limit = int(sys.argv[sys.argv.index("--limit") + 1])
    files = files[:limit]

for f in files:
    s = open(f, encoding="utf-8", errors="ignore").read()
    relp = os.path.relpath(f, DOCS).replace(os.sep, "/")
    blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', s, re.S)
    if len(blocks) != 1:
        errors.append(f"{relp}: JSON-LD 脚本数量 {len(blocks)}（应为 1）")
        continue
    try:
        data = json.loads(blocks[0])
    except Exception as e:
        errors.append(f"{relp}: JSON-LD 解析失败 {e}")
        continue
    graph = data.get("@graph")
    if not isinstance(graph, list):
        errors.append(f"{relp}: JSON-LD 不是 @graph")
        continue
    ids = set()
    for nd in graph:
        tp = nd.get("@type")
        types_seen[tp] = types_seen.get(tp, 0) + 1
        if "@id" in nd:
            if nd["@id"] in ids:
                errors.append(f"{relp}: @id 重复 {nd['@id']}")
            ids.add(nd["@id"])
    ids |= graph_ids
    for nd in graph:
        check_refs(nd, ids, relp)
        dp = nd.get("datePublished")
        if dp and not re.match(r"^\d{4}-\d{2}-\d{2}([T ].*)?$", dp):
            errors.append(f"{relp}: datePublished 非 ISO 格式 {dp}")
    # canonical == webpage @id
    m = re.search(r'<link rel="canonical" href="([^"]+)"', s)
    wp = next((n for n in graph if n.get("@type") == "WebPage"), None)
    if m and wp and wp.get("@id") != m.group(1) + "#webpage":
        errors.append(f"{relp}: WebPage @id 与 canonical 不一致")
    count += 1

print("checked pages", count)
print("node types", types_seen)
print("errors", len(errors))
for x in errors[:40]:
    print("  ERROR", x)
sys.exit(1 if errors else 0)
