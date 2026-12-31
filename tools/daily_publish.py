# -*- coding: utf-8 -*-
"""每日自动发文（GitHub Actions 调用）
用法: python3 tools/daily_publish.py [--count 10] [--date 2026-12-31] [--dry-run]
流程: 取题(队列优先，不足时按产品线×角度合成) → 写入 tools/extra_news.json → 全站重建(build.py)
      → 提交并推送 → IndexNow/Bing 推送新 URL
"""
import os, sys, json, hashlib, datetime, urllib.request, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, "tools")
DOMAIN = "https://hvdc.nhpwr.com"

def load(name, default=None):
    p = os.path.join(TOOLS, name)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else default

def save(name, obj):
    json.dump(obj, open(os.path.join(TOOLS, name), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

IMGS = ["p19.png", "p2.png", "p3.png", "p4.png", "p7.png", "p8.png", "p13.png", "p14.png", "p17.png", "p18.png",
        "p10.png", "p22.png", "p23.png", "p24.png", "p25.png", "p26.png", "p5.png", "p6.png", "p20.png", "p12.png"]

SUBJECTS = [
    ("数据中心HVDC高压直流电源", "240V/336V 直流母线", "整流模块", "95%~97%"),
    ("240V高压直流供电系统", "240V 母线（YD/T 2378-2020）", "10~40kW 整流模块", "95%~97%"),
    ("336V高压直流供电系统", "336V 母线（YD/T 3089-2016）", "20/40kW 整流模块", "95%~97%"),
    ("巴拿马电源", "10kV 直转 240V/336V 直流", "一体化整流单元", "97%"),
    ("HVDC整流模块", "240V/336V 输出", "10/20/30/40kW 模块", "96.5%~97.5%"),
    ("数据中心逆变电源", "DC 240V/336V 转 AC 220V/380V", "单相/三相逆变", "93%~95%"),
    ("240V转220V逆变电源", "240V 直流转 220V 交流", "单相 1~10kVA", "93%~94%"),
    ("336V三相逆变电源", "336V 直流转 380V 三相", "三相 30~100kVA", "94%~95%"),
    ("数据中心DC-DC电源", "240V/336V 转 48V/24V/12V", "DC-DC 模块", "95%~97%"),
    ("240V转48V DC-DC电源", "240V 转 48V 直流", "3/5/10kW 模块", "96%~97%"),
    ("直流配电柜（列头柜）", "DC 240V/336V 配电", "400/630A 列头柜", "—"),
    ("HVDC监控与绝缘监测系统", "直流母线绝缘监测", "监控主机+采集模块", "—"),
]

ANGLES = [
    ("选型指南", "怎么选型：容量、电压与冗余的确定步骤",
     ["先算容量：按 IT 负载总功率乘以 1.2 的余量得到系统容量，再除以单模块功率，向上取整后再按 N+1 增加备模块。",
      "再定电压：240V 体系设备生态成熟；336V 体系在同等功率下电流更小，适合长距离或大功率配电。",
      "最后定冗余与电池：常规机房用模块 N+1，高可靠场景用 2N；电池容量按备电时长、放电电压与放电效率计算。"]),
    ("安装调试", "安装与调试要点：从开箱到带载的检查清单",
     ["到货后核对铭牌、模块数量与随机资料；检查机柜外观、母排与接线端子有无松动。",
      "接线前确认交流进线相序与直流输出极性；电池组接入前逐节测量开路电压，确认节数与浮充电压匹配。",
      "空载上电后检查模块均流、母线电压与告警状态，再按 25%、50%、75%、100% 分级带载观察温升与压降。"]),
    ("运维巡检", "日常运维与巡检：每次巡检该看的 6 项数据",
     ["模块运行状态与风扇转速，必要时清灰并记录运行小时数。",
      "直流母线电压电流、模块均流偏差（建议控制在 ±5% 以内）。",
      "电池组总电压与单体电压、内阻，关注落后电池。",
      "绝缘监测读数与历史告警，绝缘电阻低于阈值时按支路排查。"]),
    ("故障处理", "常见故障与排查思路：从告警到定位",
     ["模块通信中断：先查通信线与地址设置，再替换模块交叉验证。",
      "母线电压异常：查看模块输出设定、均流状态与负载突变记录。",
      "绝缘低告警：断开各支路逐一排查，常见原因为电缆受潮或接地不良。",
      "过温降额：检查进风口、风扇与机房环境温度是否超过设计工况。"]),
    ("对比分析", "与UPS方案对比：效率、占地与扩容的差异",
     ["效率：UPS 需要 AC-DC 与 DC-AC 两次变换，系统效率约 92%~95%；直流方案只有一次变换，系统效率可达 95%~97%。",
      "占地：少了逆变环节与部分配电柜，同等容量占地约为工频 UPS 的 60%~70%。",
      "扩容：模块热插拔按需增加；UPS 扩容通常需要整机更换或并联新机。"]),
    ("节能测算", "效率与能耗测算：一年能省多少电",
     ["测算方法：年节电量 = 负载功率 × 8760h ×（1/原效率 − 1/新效率）。",
      "以 1MW 负载、效率从 92% 提升到 96% 计算，年节电约 39.7 万度，按 0.7 元/度约 27.8 万元。",
      "供电损耗下降还会减少机房空调负荷，实际收益高于单纯电费节省。"]),
    ("改造方案", "存量机房改造：分区割接怎么做",
     ["先评估：盘点机柜功率、原设备负载率、电池节数与健康状况。",
      "再新增：安装整流柜、直流母线与列头柜，先空载调试。",
      "后割接：按列或分区切换，先切直流设备再切交流负载，每区观察后再进入下一区。"]),
    ("标准解读", "相关标准与设计依据：采购时要核对什么",
     ["240V 体系参考 YD/T 2378-2020 与 GB/T 38833-2020；336V 体系参考 YD/T 3089-2016。",
      "DC-DC 模块参考 YD/T 3319-2018；直流配电设备与断路器参考 YD/T 2555-2021、YD/T 3693-2020。",
      "采购时核对标准号、检测报告与关键参数（效率、均流、保护、通信接口）是否在报告中体现。"]),
]

def synth(used):
    out = []
    for s_name, s_bus, s_mod, s_eff in SUBJECTS:
        for a_name, a_topic, a_paras in ANGLES:
            slug = "auto-" + hashlib.md5((s_name + a_name).encode()).hexdigest()[:10]
            if slug in used:
                continue
            h = int(hashlib.md5(slug.encode()).hexdigest(), 16) % 900 + 100
            title = f"{s_name}{a_name}：{a_topic}"
            desc = f"围绕{s_name}（{s_bus}），说明{a_topic}，结合{s_mod}与典型配置参数给出可执行建议。"
            body = [[p.split("：")[0] if "：" in p else f"要点{i+1}", p] for i, p in enumerate(a_paras)]
            body.append(["小结", f"以上内容基于{s_name}的常规配置（{s_bus}，效率参考值 {s_eff}）。具体项目的容量、电压等级与接口要求，请以技术协议与现场实测为准，可联系工程师做选型核算（示例配置号 NH-{h}）。"])
            out.append({"slug": slug, "title": title, "desc": desc, "cat": "技术文章",
                        "img": IMGS[int(hashlib.md5(slug.encode()).hexdigest()[:4], 16) % len(IMGS)],
                        "body": body})
    return out

def main():
    args = sys.argv[1:]
    count = 10
    date = datetime.date.today().strftime("%Y-%m-%d")
    dry = "--dry-run" in args
    for i, a in enumerate(args):
        if a == "--count": count = int(args[i + 1])
        if a == "--date": date = args[i + 1]
    state = load("state.json", {"published": [], "dates": []})
    used = set(state.get("published", []))
    extra = load("extra_news.json", [])
    used |= {e["slug"] for e in extra}
    queue = load("topics.json", [])
    picked = []
    for q in queue:
        if len(picked) >= count: break
        if q["slug"] in used: continue
        picked.append(q)
    if len(picked) < count:
        for s in synth(used | {p["slug"] for p in picked}):
            picked.append(s)
            if len(picked) >= count: break
    if not picked:
        print("no topics"); return
    new_items = []
    for i, q in enumerate(picked):
        item = dict(q)
        item.setdefault("date", date)
        item.setdefault("cat", "技术文章")
        item.setdefault("img", IMGS[i % len(IMGS)])
        new_items.append(item)
    if dry:
        for it in new_items: print(it["date"], it["slug"], it["title"])
        return
    extra.extend(new_items)
    save("extra_news.json", extra)
    state["published"] = sorted(used | {x["slug"] for x in new_items})
    state["dates"] = (state.get("dates", []) + [{"date": date, "count": len(new_items)}])[-120:]
    save("state.json", state)
    subprocess.check_call([sys.executable, os.path.join(ROOT, "build.py")], cwd=ROOT)
    urls = [f"{DOMAIN}/news/{x['slug']}.html" for x in new_items]
    print("published", len(new_items), "news")
    # IndexNow 推送（需要 tools/indexnow.json 且站点根有 key 文件）
    cfg = load("indexnow.json", {})
    key = os.environ.get("INDEXNOW_KEY") or cfg.get("key", "")
    if key:
        try:
            data = json.dumps({"host": "hvdc.nhpwr.com", "key": key, "keyLocation": f"{DOMAIN}/{key}.txt", "urlList": urls + [DOMAIN + "/news.html", DOMAIN + "/sitemap.xml"]}).encode()
            req = urllib.request.Request("https://api.indexnow.org/indexnow", data=data, headers={"Content-Type": "application/json; charset=utf-8"})
            print("indexnow:", urllib.request.urlopen(req, timeout=20).status)
        except Exception as e:
            print("indexnow fail:", e)
    open(os.path.join(TOOLS, "new_urls.txt"), "w").write("\n".join(urls))
    # git 提交并推送
    if os.path.isdir(os.path.join(ROOT, ".git")):
        env = dict(os.environ)
        subprocess.call(["git", "add", "-A"], cwd=ROOT)
        subprocess.call(["git", "-c", "user.name=nh-bot", "-c", "user.email=bot@nhpwr.com", "commit", "-m", f"daily news {date} x{len(new_items)}"], cwd=ROOT)
        subprocess.call(["git", "push"], cwd=ROOT)

if __name__ == "__main__":
    main()
