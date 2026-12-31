# -*- coding: utf-8 -*-
"""自动扩词：种子词 × 意图后缀 × 场景前缀 × 功率段 × 地区 → tools/keywords.json

用法:
  python3 tools/keyword_expand.py            # 生成/刷新关键词库
  python3 tools/keyword_expand.py --stats    # 查看统计
"""
import json, os, sys, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "keywords.json")

# (line, 种子词, 组合用短词, 落地页)
SEEDS = [
    ("hvdc", "数据中心HVDC高压直流电源", "HVDC高压直流电源", "/product/hvdc-240-system.html"),
    ("hvdc", "240V高压直流电源", "240V高压直流电源", "/product/hvdc-240-system.html"),
    ("hvdc", "336V高压直流电源", "336V高压直流电源", "/product/hvdc-336-system.html"),
    ("hvdc", "HVDC高压直流供电系统", "HVDC高压直流供电系统", "/product/hvdc-240-system.html"),
    ("hvdc", "HVDC整流模块", "HVDC整流模块", "/product/hvdc-rectifier-module.html"),
    ("hvdc", "HVDC整流柜", "HVDC整流柜", "/product/hvdc-240-system.html"),
    ("hvdc", "巴拿马电源", "巴拿马电源", "/product/panama-power.html"),
    ("hvdc", "直流配电柜", "直流配电柜", "/product/dc-distribution-cabinet.html"),
    ("hvdc", "直流列头柜", "直流列头柜", "/product/dc-distribution-cabinet.html"),
    ("hvdc", "HVDC监控系统", "HVDC监控系统", "/product/hvdc-monitoring.html"),
    ("hvdc", "直流绝缘监测装置", "直流绝缘监测装置", "/product/hvdc-monitoring.html"),
    ("inverter", "数据中心逆变电源", "数据中心逆变电源", "/product/inverter.html"),
    ("inverter", "240V转220V逆变电源", "240V转220V逆变电源", "/product/inverter-240v-single.html"),
    ("inverter", "336V三相逆变电源", "336V三相逆变电源", "/product/inverter-336v-three-phase.html"),
    ("inverter", "240V单相逆变电源", "240V单相逆变电源", "/product/inverter-240v-single.html"),
    ("inverter", "机架式逆变电源", "机架式逆变电源", "/product/inverter-rack-module.html"),
    ("inverter", "直流逆变电源", "直流逆变电源", "/product/inverter.html"),
    ("dcdc", "数据中心DC-DC电源", "数据中心DC-DC电源", "/product/dcdc.html"),
    ("dcdc", "240V转48V DC-DC电源", "240V转48V DC-DC电源", "/product/dcdc-240v-48v.html"),
    ("dcdc", "240V转12V DC-DC电源", "240V转12V DC-DC电源", "/product/dcdc-240v-12v-24v.html"),
    ("dcdc", "240V转24V DC-DC电源", "240V转24V DC-DC电源", "/product/dcdc-240v-12v-24v.html"),
    ("dcdc", "336V转48V DC-DC电源", "336V转48V DC-DC电源", "/product/dcdc-240v-48v.html"),
    ("dcdc", "热插拔DC-DC模块", "热插拔DC-DC模块", "/product/dcdc-hot-swap-module.html"),
]

# (后缀, 意图)
SUFFIX = [
    ("厂家", "transactional"), ("价格", "transactional"), ("报价", "transactional"), ("定制", "transactional"),
    ("选型", "informational"), ("供应商", "transactional"), ("哪家好", "transactional"), ("多少钱", "transactional"),
    ("品牌", "transactional"), ("生产厂家", "transactional"), ("批发", "transactional"),
    ("原理", "informational"), ("接线", "informational"), ("安装", "informational"), ("调试", "informational"),
    ("维护", "informational"), ("故障处理", "informational"), ("对比", "informational"), ("方案", "informational"),
    ("计算", "informational"), ("标准", "informational"), ("说明书", "informational"), ("作用", "informational"),
    ("优缺点", "informational"),
]

SCENARIOS = ["智算中心", "液冷机房", "边缘机房", "金融数据中心", "通信机房", "新建机房", "UPS改造", "海外项目", "模块化机房"]
REGIONS = ["山东", "济南", "江苏", "浙江", "广东", "北京", "上海", "四川", "湖北", "河南", "河北", "福建", "安徽", "陕西"]
REGION_SUFFIX = ["厂家", "供应商", "价格", "定制"]
POWER_KWS = {
    "hvdc": ["300kW高压直流电源", "600kW高压直流电源", "1MW高压直流电源", "1.2MW高压直流电源", "2MW高压直流电源",
             "300kW HVDC供电系统", "600kW HVDC供电系统", "1MW HVDC供电系统", "2MW HVDC供电系统"],
    "inverter": ["240V转220V逆变电源3kVA", "240V转220V逆变电源5kVA", "240V转220V逆变电源10kVA",
                 "336V三相逆变电源30kVA", "336V三相逆变电源60kVA", "336V三相逆变电源100kVA",
                 "5kVA直流逆变电源", "10kVA直流逆变电源", "30kVA三相逆变电源", "60kVA三相逆变电源", "100kVA三相逆变电源"],
    "dcdc": ["240V转48V DC-DC电源3kW", "240V转48V DC-DC电源5kW", "240V转48V DC-DC电源10kW", "240V转48V DC-DC电源20kW",
             "336V转48V DC-DC电源5kW", "336V转48V DC-DC电源10kW", "240V转12V DC-DC电源2kW", "240V转24V DC-DC电源3kW",
             "48V DC-DC电源模块10kW", "热插拔DC-DC模块5kW"],
}


def build():
    seen = {}
    out = []

    def add(kw, line, seed, mod, intent, target):
        if kw in seen or len(kw) > 30:
            return
        seen[kw] = 1
        out.append({"kw": kw, "line": line, "seed": seed, "mod": mod, "intent": intent, "target": target})

    for line, seed, short, target in SEEDS:
        for suf, intent in SUFFIX:
            add(seed + suf, line, seed, suf, intent, target)
        for sc in SCENARIOS:
            add(sc + short, line, seed, sc, "scenario", target)
    for line, kws in POWER_KWS.items():
        tgt = {"hvdc": "/product/hvdc-240-system.html", "inverter": "/product/inverter.html", "dcdc": "/product/dcdc.html"}[line]
        for kw in kws:
            add(kw, line, kw, "功率段", "power", tgt)

    core = {"hvdc": ["数据中心HVDC高压直流电源", "240V高压直流电源", "336V高压直流电源"],
            "inverter": ["数据中心逆变电源", "240V转220V逆变电源", "336V三相逆变电源"],
            "dcdc": ["数据中心DC-DC电源", "240V转48V DC-DC电源", "240V转12V DC-DC电源"]}
    for line, seed, short, target in SEEDS:
        if seed not in core[line]:
            continue
        for rg in REGIONS:
            for suf in REGION_SUFFIX:
                add(rg + short + suf, line, seed, rg + suf, "local", target)

    doc = {"generated": datetime.date.today().isoformat(), "count": len(out),
           "intents": {}, "lines": {}, "keywords": out}
    for k in out:
        doc["intents"][k["intent"]] = doc["intents"].get(k["intent"], 0) + 1
        doc["lines"][k["line"]] = doc["lines"].get(k["line"], 0) + 1
    json.dump(doc, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return doc


if __name__ == "__main__":
    if "--stats" in sys.argv and os.path.exists(OUT):
        doc = json.load(open(OUT, encoding="utf-8"))
    else:
        doc = build()
    print("keywords:", doc["count"], doc["lines"], doc["intents"])
    for k in doc["keywords"][:12]:
        print(" ", k["kw"], "->", k["target"])
