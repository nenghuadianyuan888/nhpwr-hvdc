# -*- coding: utf-8 -*-
"""第二轮关键词扩展：在 keywords_products.json（13,219 词）基础上扩展新词，
输出 tools/keywords_products2.json（供 tools/article_farm2.py 生成新增 20,000 篇文章）。

扩展方向（均不做无意义堆砌，全部带真实规格/场景语义）：
  1) 新增高压电压等级 × 高压核心品类（短词 + 电压功率长尾）
  2) 新增功率档位 × 高压/工业/HVDC/行业核心品类
  3) 新增品类核心词（高压、工业低压、行业专用）× 电压/功率
  4) 地区 × 核心产品词（本地化长尾）
  5) 应用场景 × 核心产品词
用法: python3 tools/keyword_expand2.py   → 打印各桶数量并写 JSON
"""
import json, os, sys, re

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import product_keywords as pk

OLD_FILE = os.path.join(HERE, "keywords_products.json")
OUT = os.path.join(HERE, "keywords_products2.json")

HV_V_NEW = ["4kV", "6kV", "7kV", "9kV", "18kV", "24kV", "45kV", "75kV", "110kV", "140kV", "160kV", "220kV", "300kV"]
HV_P_NEW = ["150W", "300W", "400W", "800W", "1.5kW", "4kW", "6kW", "8kW", "15kW", "25kW", "40kW", "60kW",
            "80kW", "120kW", "150kW", "250kW", "350kW", "450kW"]
LV_P_NEW = ["800W", "1.5kW", "4kW", "6kW", "8kW", "15kW", "25kW", "40kW", "60kW", "80kW", "120kW", "250kW",
            "350kW", "450kW", "600kW", "700kW"]
HVDC_P_NEW = ["15kW", "25kW", "35kW", "45kW", "70kW", "80kW", "90kW", "110kW", "130kW", "160kW", "180kW",
              "250kW", "350kW", "450kW", "550kW", "700kW", "900kW", "1.5MW", "1.8MW", "2.2MW"]

# 3) 新增核心品类词
HV_CORES_NEW = [
    ("高压直流稳压电源装置", "lab", 1), ("高压直流稳流电源", "lab", 1), ("高压直流稳流器", "lab", 2),
    ("开关式高压直流电源", "lab", 1), ("线性高压直流电源", "lab", 1), ("高压直流电源模块", "lab", 2),
    ("高压直流变换器", "lab", 2), ("高压直流控制器", "lab", 2), ("高压直流调压电源", "lab", 2),
    ("高压直流调流电源", "lab", 2), ("直流高压稳流电源", "lab", 1), ("直流高压稳压电源", "lab", 1),
    ("直流高压恒流源", "accelerator", 1), ("高压恒流电源", "accelerator", 1), ("高压恒压电源", "lab", 2),
    ("高压直流充电机", "capacitor", 1), ("高压直流充电模块", "capacitor", 2), ("高压直流激励电源", "plasma", 2),
    ("高压直流驱动电源", "laser", 2), ("高压脉冲电源", "laser", 1), ("高压直流发生电源", "test", 1),
    ("高压直流电源装置", "industrial", 2), ("水冷式高压直流电源", "industrial", 2), ("风冷式高压直流电源", "industrial", 2),
    ("模块化高压直流电源", "lab", 2), ("数字化高压直流电源", "lab", 2), ("智能高压直流电源", "lab", 2),
    ("双极性高压直流电源", "lab", 1), ("正负高压直流电源", "lab", 2), ("高压直流稳压稳流电源", "lab", 1),
]

LV_CORES_NEW = [
    ("直流电源装置", "industrial"), ("直流整流柜", "industrial"), ("直流电源屏", "industrial"),
    ("直流配电屏", "industrial"), ("直流变换电源", "industrial"), ("直流变换器", "industrial"),
    ("直流调压电源", "industrial"), ("直流稳流电源", "industrial"), ("恒压恒流直流电源", "industrial"),
    ("双极性直流电源", "industrial"), ("正负双极性直流电源", "industrial"), ("大功率直流电源模块", "industrial"),
    ("高频整流电源", "industrial"), ("水冷整流电源", "industrial"), ("风冷整流电源", "industrial"),
    ("可控硅整流器", "industrial"), ("IGBT整流器", "industrial"), ("SiC直流电源", "industrial"),
    ("脉冲直流电源", "industrial"), ("数字式直流电源", "industrial"), ("智能直流电源", "industrial"),
    ("壁挂式直流电源", "industrial"), ("嵌入式直流电源", "industrial"), ("机架式直流电源", "lab"),
    ("台式直流电源", "lab"), ("直流充电模块", "hvdc"),
]

APP_CORES_NEW = [
    ("海水电解制氢电源", "hydrogen", ["200V", "300V", "400V", "500V", "600V", "800V"],
     ["50kW", "100kW", "200kW", "300kW", "500kW", "800kW", "1MW", "1.5MW", "2MW"]),
    ("SOEC电解电源", "hydrogen", ["100V", "200V", "300V", "400V", "500V", "600V"],
     ["50kW", "100kW", "200kW", "300kW", "500kW", "800kW", "1MW"]),
    ("AEM电解槽电源", "hydrogen", ["100V", "200V", "300V", "400V", "500V", "600V"],
     ["20kW", "50kW", "100kW", "200kW", "300kW", "500kW", "800kW"]),
    ("制氢整流器", "hydrogen", ["200V", "300V", "400V", "500V", "600V", "800V"],
     ["50kW", "100kW", "200kW", "300kW", "500kW", "800kW", "1MW", "2MW"]),
    ("电镀整流柜", "plating", ["12V", "15V", "18V", "24V", "36V", "48V", "60V", "100V"],
     ["5kW", "10kW", "20kW", "30kW", "50kW", "100kW", "200kW"]),
    ("氧化整流器", "plating", ["24V", "36V", "48V", "60V", "100V", "150V", "200V"],
     ["10kW", "20kW", "30kW", "50kW", "100kW", "200kW"]),
    ("硬质氧化整流电源", "plating", ["100V", "150V", "200V", "300V", "400V", "500V", "600V"],
     ["10kW", "20kW", "30kW", "50kW", "100kW", "200kW", "300kW"]),
    ("连续电镀电源", "plating", ["12V", "15V", "18V", "24V", "36V", "48V", "60V"],
     ["5kW", "10kW", "20kW", "30kW", "50kW", "100kW", "200kW"]),
    ("静电除尘整流电源", "electrostatic", ["30kV", "40kV", "50kV", "60kV", "70kV", "80kV", "100kV"],
     ["200W", "500W", "1kW", "2kW", "5kW", "10kW", "20kW"]),
    ("电捕焦油电源", "electrostatic", ["30kV", "40kV", "50kV", "60kV", "70kV", "80kV"],
     ["200W", "500W", "1kW", "2kW", "5kW", "10kW"]),
    ("等离子清洗电源", "plasma", ["1kV", "2kV", "3kV", "5kV", "10kV", "20kV"],
     ["500W", "1kW", "2kW", "5kW", "10kW", "20kW"]),
    ("等离子喷涂电源", "plasma", ["300V", "500V", "600V", "800V", "1kV", "2kV"],
     ["10kW", "20kW", "30kW", "50kW", "100kW", "200kW"]),
    ("磁控溅射直流电源", "vacuum", ["300V", "500V", "600V", "800V", "1kV", "1.5kV", "2kV"],
     ["1kW", "2kW", "5kW", "10kW", "20kW", "30kW", "50kW", "100kW"]),
    ("离子镀电源", "vacuum", ["300V", "500V", "600V", "800V", "1kV", "2kV"],
     ["1kW", "2kW", "5kW", "10kW", "20kW", "30kW"]),
    ("电子束熔炼电源", "vacuum", ["20kV", "30kV", "40kV", "50kV", "60kV", "80kV"],
     ["1kW", "2kW", "5kW", "10kW", "20kW", "30kW"]),
    ("离子注入电源", "semiconductor", ["20kV", "30kV", "40kV", "50kV", "60kV", "80kV", "100kV"],
     ["1kW", "2kW", "5kW", "10kW", "20kW", "30kW"]),
    ("刻蚀工艺直流电源", "semiconductor", ["500V", "800V", "1kV", "2kV", "3kV", "5kV"],
     ["1kW", "2kW", "5kW", "10kW", "20kW", "30kW"]),
    ("CT球管高压电源", "medical", ["40kV", "50kV", "60kV", "70kV", "80kV", "100kV", "120kV"],
     ["10kW", "20kW", "30kW", "40kW", "50kW", "60kW"]),
    ("X射线管高压电源", "medical", ["40kV", "50kV", "60kV", "80kV", "100kV", "120kV", "150kV"],
     ["1kW", "2kW", "5kW", "10kW", "20kW", "30kW"]),
    ("电容充电机", "capacitor", ["1kV", "2kV", "3kV", "5kV", "10kV", "15kV", "20kV"],
     ["1kW", "2kW", "5kW", "10kW", "20kW", "30kW", "50kW"]),
    ("脉冲功率电源", "capacitor", ["5kV", "10kV", "15kV", "20kV", "30kV", "40kV", "50kV"],
     ["5kW", "10kW", "20kW", "30kW", "50kW", "100kW"]),
    ("储能直流电源", "industrial", ["48V", "200V", "400V", "750V", "800V", "1000V"],
     ["10kW", "20kW", "30kW", "50kW", "100kW", "200kW", "300kW", "500kW"]),
    ("锂电测试直流电源", "test", ["24V", "48V", "100V", "200V", "300V", "400V", "600V"],
     ["1kW", "2kW", "5kW", "10kW", "20kW", "30kW", "50kW"]),
    ("老化房直流电源", "burnin", ["24V", "48V", "100V", "200V", "300V", "400V", "600V", "800V"],
     ["5kW", "10kW", "20kW", "30kW", "50kW", "100kW"]),
]

REGIONS = ["山东", "济南", "青岛", "烟台", "潍坊", "江苏", "南京", "苏州", "无锡", "浙江", "杭州", "宁波",
           "广东", "深圳", "东莞", "广州", "上海", "北京", "天津", "河北", "石家庄", "河南", "郑州",
           "湖北", "武汉", "湖南", "长沙", "四川", "成都", "重庆", "陕西", "西安", "福建", "厦门",
           "安徽", "合肥", "江西", "南昌", "辽宁", "沈阳", "吉林", "长春", "黑龙江", "哈尔滨", "山西", "太原",
           "广西", "南宁", "云南", "昆明", "贵州", "贵阳", "海南", "海口", "甘肃", "兰州", "新疆", "乌鲁木齐",
           "内蒙古", "呼和浩特", "宁夏", "银川", "青海", "西宁", "西藏", "拉萨", "香港", "澳门", "台湾", "台北"]

REGION_CORES = [
    ("高压直流电源", "hv", "lab"), ("大功率直流电源", "ind", "industrial"), ("直流稳压电源", "ind", "industrial"),
    ("直流电源", "ind", "industrial"), ("可编程直流电源", "hv", "lab"), ("HVDC高压直流电源", "hvdc", "hvdc"),
    ("240V高压直流电源", "hvdc", "hvdc"), ("336V高压直流电源", "hvdc", "hvdc"), ("HVDC整流模块", "hvdc", "hvdc"),
    ("HVDC整流柜", "hvdc", "hvdc"), ("直流列头柜", "hvdc", "hvdc"), ("直流配电柜", "hvdc", "hvdc"),
    ("制氢电源", "app", "hydrogen"), ("电镀电源", "app", "plating"), ("电解电源", "app", "electrochem"),
    ("电容充电电源", "app", "capacitor"), ("直流高压发生器", "hv", "test"), ("老化电源", "app", "burnin"),
    ("大功率整流电源", "ind", "industrial"), ("高频直流电源", "ind", "industrial"), ("水冷直流电源", "ind", "industrial"),
    ("逆变电源", "hvdc", "inverter"), ("DC-DC电源", "hvdc", "dcdc"), ("直流电源系统", "hvdc", "hvdc"),
    ("高压直流电源柜", "ind", "industrial"), ("直流恒流电源", "ind", "industrial"),
]

SCENE_PREFIX = ["数据中心", "智算中心", "液冷机房", "边缘机房", "储能电站", "光伏电站", "风电制氢", "充电站",
                "5G通信基站", "通信机房", "轨道交通", "船舶", "航空制造", "军工", "高校实验室", "科研院所",
                "医院", "化工园区", "冶金工厂", "汽车工厂"]
SCENE_CORES = ["高压直流电源", "大功率直流电源", "直流稳压电源", "可编程直流电源", "制氢电源", "电镀电源",
               "电解电源", "电容充电电源", "老化电源", "直流高压发生器", "HVDC电源", "直流电源"]


def build():
    old = json.load(open(OLD_FILE, encoding="utf-8"))
    old_kw = {x["kw"] for x in old}
    buckets = {}

    def add(bucket, kw, core, family, scene, V, P, tier):
        kw = kw.strip()
        if kw in old_kw:
            return
        lst = buckets.setdefault(bucket, [])
        lst.append({"kw": kw, "core": core, "family": family, "scene": scene, "v": V, "p": P, "tier": tier,
                    "_b": bucket})

    # 1) 新电压等级 × 高压核心
    for core, scene, tier in pk.HV_CORES:
        for vs in HV_V_NEW:
            V = pk.parse_val(vs, "V")
            add("hv_newv", f"{vs}{core}", core, "hv", scene, int(V), None, 1)
            if tier == 1:
                for ps in pk.HV_P:
                    P = pk.parse_val(ps, "W")
                    if pk.plausible(V, P):
                        add("hv_newv", f"{vs} {ps}{core}", core, "hv", scene, int(V), int(P), 2)
    # 1b) 新电压 × 新功率
    for core, scene, tier in pk.HV_CORES:
        if tier != 1:
            continue
        for vs in HV_V_NEW:
            V = pk.parse_val(vs, "V")
            for ps in HV_P_NEW:
                P = pk.parse_val(ps, "W")
                if pk.plausible(V, P):
                    add("hv_newvp", f"{vs} {ps}{core}", core, "hv", scene, int(V), int(P), 2)

    # 2) 新功率档位：HV / LV / HVDC
    for core, scene, tier in pk.HV_CORES:
        if tier != 1:
            continue
        for vs in pk.HV_V:
            V = pk.parse_val(vs, "V")
            for ps in HV_P_NEW:
                P = pk.parse_val(ps, "W")
                if pk.plausible(V, P):
                    add("hv_newp", f"{vs} {ps}{core}", core, "hv", scene, int(V), int(P), 2)
    for core, scene in pk.LV_CORES:
        for vs in pk.LV_V:
            V = pk.parse_val(vs, "V")
            for ps in LV_P_NEW:
                P = pk.parse_val(ps, "W")
                if pk.plausible(V, P, imin=5, imax=30000):
                    add("lv_newp", f"{vs} {ps}{core}", core, "ind", scene, int(V), int(P), 2)
    for core, scene in pk.HVDC_CORES + pk.HVDC_EMBED:
        for ps in HVDC_P_NEW:
            add("hvdc_newp", f"{ps}{core}", core, "hvdc", scene, None, int(pk.parse_val(ps, "W")), 2)
    for core, scene, vs_list, ps_list in pk.APP_CORES:
        for vs in vs_list:
            V = pk.parse_val(vs, "V")
            for ps in HVDC_P_NEW:
                P = pk.parse_val(ps, "W")
                if pk.plausible(V, P, imin=0.0005 if V >= 1000 else 1, imax=30000):
                    add("app_newp", f"{vs} {ps}{core}", core, "app", scene, int(V), int(P), 2)

    # 3) 新核心品类
    for core, scene, tier in HV_CORES_NEW:
        for vs in pk.HV_V:
            V = pk.parse_val(vs, "V")
            add("hv_newcore", f"{vs}{core}", core, "hv", scene, int(V), None, 1 if tier == 1 else 2)
            for ps in pk.HV_P:
                P = pk.parse_val(ps, "W")
                if pk.plausible(V, P):
                    add("hv_newcore", f"{vs} {ps}{core}", core, "hv", scene, int(V), int(P), 2)
        for ps in pk.HV_P[:8]:
            add("hv_newcore", f"{ps}{core}", core, "hv", scene, None, int(pk.parse_val(ps, "W")), 2)
    for core, scene in LV_CORES_NEW:
        if core == "直流充电模块":
            for ps in pk.HVDC_P:
                add("lv_newcore", f"{ps}{core}", core, "hvdc", "hvdc", None, int(pk.parse_val(ps, "W")), 2)
            continue
        add("lv_newcore", core, core, "ind", scene, None, None, 1)
        for vs in pk.LV_V:
            V = pk.parse_val(vs, "V")
            add("lv_newcore", f"{vs}{core}", core, "ind", scene, int(V), None, 1)
            for ps in pk.LV_P:
                P = pk.parse_val(ps, "W")
                if pk.plausible(V, P, imin=5, imax=30000):
                    add("lv_newcore", f"{vs} {ps}{core}", core, "ind", scene, int(V), int(P), 2)
        for ps in pk.LV_P[:8]:
            add("lv_newcore", f"{ps}{core}", core, "ind", scene, None, int(pk.parse_val(ps, "W")), 2)
    for core, scene, vs_list, ps_list in APP_CORES_NEW:
        add("app_newcore", core, core, "app", scene, None, None, 1)
        for vs in vs_list:
            V = pk.parse_val(vs, "V")
            add("app_newcore", f"{vs}{core}", core, "app", scene, int(V), None, 1)
            for ps in ps_list:
                P = pk.parse_val(ps, "W")
                if pk.plausible(V, P, imin=0.0005 if V >= 1000 else 1, imax=30000):
                    add("app_newcore", f"{vs} {ps}{core}", core, "app", scene, int(V), int(P), 2)
        for ps in ps_list[:6]:
            add("app_newcore", f"{ps}{core}", core, "app", scene, None, int(pk.parse_val(ps, "W")), 2)

    # 4) 地区 × 核心词
    for rg in REGIONS:
        for core, fam, scene in REGION_CORES:
            add("region", f"{rg}{core}", core, fam, scene, None, None, 2)

    # 5) 场景 × 核心词
    for sc in SCENE_PREFIX:
        for core in SCENE_CORES:
            # 从已有词里找同 core 代表，决定 family/scene
            hit = next((x for x in old if x["core"] == core), None)
            fam = hit["family"] if hit else ("hvdc" if "HVDC" in core else ("app" if core in (
                "制氢电源", "电镀电源", "电解电源", "电容充电电源", "老化电源") else "hv"))
            scene = hit["scene"] if hit else ("hvdc" if fam == "hvdc" else ("hydrogen" if "制氢" in core else "lab"))
            add("scene", f"{sc}{core}", core, fam, scene, None, None, 2)

    return old_kw, buckets


if __name__ == "__main__":
    old_kw, buckets = build()
    seen = {}
    total = 0
    for b, lst in buckets.items():
        # 桶内去重 + 跨桶去重
        uniq = []
        for x in lst:
            if x["kw"] in seen:
                continue
            seen[x["kw"]] = 1
            uniq.append(x)
        buckets[b] = uniq
        total += len(uniq)
        print(f"{b:14s} {len(uniq)}")
    print("TOTAL NEW", total)
    out = []
    # 桶间轮转，保证词库分布均衡
    names = list(buckets)
    idxs = {b: 0 for b in names}
    while any(idxs[b] < len(buckets[b]) for b in names):
        for b in names:
            if idxs[b] < len(buckets[b]):
                out.append(buckets[b][idxs[b]])
                idxs[b] += 1
    for i, x in enumerate(out):
        x["id"] = 20001 + i
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    from collections import Counter
    print("written", len(out), Counter(x["family"] for x in out))
