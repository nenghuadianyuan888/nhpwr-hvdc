# -*- coding: utf-8 -*-
"""高压直流电源产品词库生成器
按「产品品类 × 电压等级 × 功率等级 × 应用场景」组合生成可核验的产品词（不做无意义堆砌）。
输出: tools/keywords_products.json  (list of {kw, core, family, scene, v, p, tier})
用法: python3 tools/product_keywords.py
"""
import json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "keywords_products.json")

HV_V = ["1kV", "2kV", "3kV", "5kV", "8kV", "10kV", "12kV", "15kV", "20kV", "25kV", "30kV", "35kV", "40kV",
        "50kV", "60kV", "70kV", "80kV", "100kV", "120kV", "150kV", "180kV", "200kV", "250kV"]
HV_P = ["100W", "200W", "500W", "1kW", "2kW", "3kW", "5kW", "10kW", "20kW", "30kW", "50kW", "100kW", "200kW"]

LV_V = ["12V", "24V", "36V", "48V", "60V", "80V", "100V", "150V", "200V", "300V", "400V", "500V", "600V", "700V", "800V", "1000V"]
LV_P = ["1kW", "2kW", "3kW", "5kW", "10kW", "20kW", "30kW", "50kW", "100kW", "150kW", "200kW", "300kW", "500kW", "800kW", "1MW", "2MW"]

HVDC_P = ["10kW", "20kW", "30kW", "40kW", "50kW", "60kW", "100kW", "120kW", "150kW", "200kW", "300kW",
          "400kW", "500kW", "600kW", "800kW", "1MW", "1.2MW", "2MW", "2.4MW"]

UNIT = {"V": 1, "kV": 1000, "W": 1, "kW": 1000, "MW": 1000000}


def parse_val(s, kind):
    m = re.match(r"([\d.]+)(kV|V|MW|kW|W)$", s)
    if not m:
        return None
    v = float(m.group(1)) * UNIT[m.group(2)]
    return int(v) if v == int(v) else v


def plausible(V, P, imin=0.0005, imax=30000):
    """电流 = P / V，过滤物理上不成立/明显不合理的组合"""
    if not V or not P:
        return False
    I = P / V
    return imin <= I <= imax


# (核心品类, family, scene, 电压列表 或 None, 功率列表 或 None)
# tier: 1 = 主词（电压+品类 / 功率+品类），2 = 电压+功率+品类长尾
HV_CORES = [
    ("高压直流电源", "lab", 1), ("直流高压电源", "lab", 1), ("高压直流稳压电源", "lab", 1),
    ("高压直流恒流电源", "lab", 1), ("高压直流开关电源", "lab", 1), ("可调高压直流电源", "lab", 1),
    ("可编程高压直流电源", "lab", 1), ("高频高压直流电源", "lab", 1), ("脉冲高压直流电源", "laser", 2),
    ("高压直流模块电源", "lab", 2), ("机架式高压直流电源", "lab", 2), ("柜式高压直流电源", "industrial", 2),
    ("数控高压直流电源", "lab", 2), ("隔离型高压直流电源", "lab", 2), ("宽范围高压直流电源", "lab", 2),
    ("低纹波高压直流电源", "accelerator", 1), ("高压直流恒压源", "lab", 2), ("高压直流恒流源", "lab", 2),
    ("高压直流发生器", "test", 1), ("直流高压发生器", "test", 1), ("高压直流稳压器", "lab", 2),
    ("高压直流电源柜", "industrial", 2), ("高压直流整流柜", "industrial", 2), ("高压直流整流模块", "lab", 2),
    ("水冷高压直流电源", "industrial", 2), ("风冷高压直流电源", "industrial", 2), ("台式高压直流电源", "lab", 2),
    ("便携式高压直流电源", "lab", 2), ("高压直流试验电源", "test", 1), ("高压直流测试电源", "test", 1),
    ("高压直流老化电源", "burnin", 2), ("高压直流充电电源", "capacitor", 2), ("高压直流发生装置", "test", 2),
    ("高压直流供电电源", "lab", 2), ("精密高压直流电源", "lab", 2), ("程控高压直流电源", "lab", 2),
]

LV_CORES = [
    ("大功率直流稳压电源", "industrial"), ("大功率直流开关电源", "industrial"), ("大功率恒流源", "industrial"),
    ("大功率可编程直流电源", "industrial"), ("大功率水冷直流电源", "industrial"), ("大功率风冷直流电源", "industrial"),
    ("工业直流电源", "industrial"), ("工业整流电源", "industrial"), ("直流稳压电源", "industrial"),
    ("直流恒流电源", "industrial"), ("直流稳压稳流电源", "industrial"), ("高频直流电源", "industrial"),
    ("IGBT直流电源", "industrial"), ("可控硅直流电源", "industrial"), ("双向直流电源", "industrial"),
    ("大功率直流电源", "industrial"), ("直流开关电源", "industrial"), ("可编程直流电源", "lab"),
    ("程控直流电源", "lab"), ("实验室直流电源", "lab"), ("大功率整流电源", "industrial"),
    ("大电流直流电源", "electrochem"),
]

# 数据中心 HVDC 低压制式：核心词（功率前缀即可）
HVDC_CORES = [
    ("数据中心HVDC高压直流电源", "hvdc"), ("数据中心HVDC系统", "hvdc"), ("HVDC高压直流电源", "hvdc"),
    ("数据中心高压直流电源", "hvdc"), ("数据中心HVDC供电系统", "hvdc"), ("HVDC整流柜", "hvdc"),
    ("HVDC直流配电柜", "hvdc"), ("直流列头柜", "hvdc"), ("高压直流列头柜", "hvdc"),
    ("HVDC监控系统", "hvdc"), ("巴拿马电源", "hvdc"), ("巴拿马式HVDC电源", "hvdc"),
    ("数据中心逆变电源", "inverter"), ("数据中心DC-DC电源", "dcdc"), ("240V转220V逆变电源", "inverter"),
    ("336V三相逆变电源", "inverter"), ("240V转48V DC-DC电源", "dcdc"), ("336V转48V DC-DC电源", "dcdc"),
    ("直流绝缘监测装置", "hvdc"), ("HVDC高压直流供电系统", "hvdc"), ("数据中心直流配电柜", "hvdc"),
]

HVDC_EMBED = [
    ("240V高压直流电源", "hvdc"), ("336V高压直流电源", "hvdc"), ("800V高压直流电源", "hvdc"),
    ("400V高压直流电源", "hvdc"), ("600V高压直流电源", "hvdc"), ("1000V高压直流电源", "hvdc"),
    ("240V高压直流整流模块", "hvdc"), ("336V高压直流整流模块", "hvdc"), ("800V高压直流整流模块", "hvdc"),
    ("240V直流整流模块", "hvdc"), ("336V直流整流模块", "hvdc"), ("800V直流整流模块", "hvdc"),
    ("240V高压直流列头柜", "hvdc"), ("336V高压直流列头柜", "hvdc"), ("800V直流配电柜", "hvdc"),
    ("240V直流配电柜", "hvdc"), ("336V直流配电柜", "hvdc"), ("800V直流列头柜", "hvdc"),
]

# 行业专用：电压档 × 功率档
APP_CORES = [
    # ---- 制氢 ----
    ("电解水制氢电源", "hydrogen", ["200V", "300V", "400V", "500V", "600V", "800V"], ["50kW", "100kW", "200kW", "300kW", "500kW", "600kW", "800kW", "1MW", "1.5MW", "2MW"]),
    ("制氢电源", "hydrogen", ["200V", "300V", "400V", "500V", "600V", "800V"], ["50kW", "100kW", "200kW", "300kW", "500kW", "600kW", "800kW", "1MW"]),
    ("制氢整流电源", "hydrogen", ["200V", "300V", "400V", "500V", "600V", "800V"], ["50kW", "100kW", "200kW", "300kW", "500kW", "800kW", "1MW"]),
    ("电解槽直流电源", "hydrogen", ["200V", "300V", "400V", "500V", "600V", "800V"], ["50kW", "100kW", "200kW", "300kW", "500kW", "600kW", "800kW", "1MW", "1.5MW", "2MW"]),
    ("碱性电解槽电源", "hydrogen", ["300V", "400V", "500V", "600V", "800V"], ["100kW", "200kW", "300kW", "500kW", "800kW", "1MW", "1.5MW", "2MW"]),
    ("PEM电解槽电源", "hydrogen", ["100V", "200V", "300V", "400V", "500V", "600V"], ["50kW", "100kW", "200kW", "300kW", "500kW", "800kW", "1MW"]),
    # ---- 电镀/电化学 ----
    ("电镀电源", "plating", ["12V", "15V", "18V", "24V", "36V", "48V", "60V", "100V", "200V"], ["5kW", "10kW", "20kW", "30kW", "50kW", "100kW", "200kW", "300kW", "500kW"]),
    ("电镀整流电源", "plating", ["12V", "15V", "18V", "24V", "36V", "48V", "60V", "100V"], ["5kW", "10kW", "20kW", "30kW", "50kW", "100kW", "200kW", "300kW"]),
    ("电镀高频电源", "plating", ["12V", "15V", "18V", "24V", "36V", "48V", "60V"], ["5kW", "10kW", "20kW", "30kW", "50kW", "100kW"]),
    ("电镀恒流电源", "plating", ["12V", "15V", "18V", "24V", "36V", "48V", "60V"], ["5kW", "10kW", "20kW", "30kW", "50kW", "100kW"]),
    ("电镀整流器", "plating", ["12V", "15V", "18V", "24V", "36V", "48V", "60V", "100V"], ["5kW", "10kW", "20kW", "30kW", "50kW", "100kW", "200kW"]),
    ("硬质氧化电源", "plating", ["100V", "150V", "200V", "300V", "400V", "500V", "600V"], ["10kW", "20kW", "30kW", "50kW", "100kW", "200kW", "300kW", "500kW"]),
    ("阳极氧化电源", "plating", ["24V", "36V", "48V", "60V", "100V", "150V", "200V", "300V"], ["10kW", "20kW", "30kW", "50kW", "100kW", "200kW", "300kW"]),
    ("电解电源", "electrochem", ["100V", "200V", "300V", "400V", "500V", "600V", "800V"], ["50kW", "100kW", "200kW", "300kW", "500kW", "800kW", "1MW", "2MW"]),
    ("电解整流电源", "electrochem", ["100V", "200V", "300V", "400V", "500V", "600V"], ["50kW", "100kW", "200kW", "300kW", "500kW", "800kW"]),
    ("电泳电源", "plating", ["100V", "150V", "200V", "300V", "400V"], ["10kW", "20kW", "30kW", "50kW", "100kW", "200kW", "300kW"]),
    ("电渗析电源", "water", ["100V", "150V", "200V", "300V", "400V", "500V"], ["5kW", "10kW", "20kW", "30kW", "50kW", "100kW", "200kW"]),
    ("电絮凝电源", "water", ["24V", "36V", "48V", "60V", "100V", "200V"], ["5kW", "10kW", "20kW", "30kW", "50kW", "100kW"]),
    ("水处理电解电源", "water", ["24V", "36V", "48V", "60V", "100V", "200V", "300V"], ["5kW", "10kW", "20kW", "30kW", "50kW", "100kW", "200kW"]),
    ("微弧氧化电源", "plating", ["200V", "300V", "400V", "500V", "600V", "800V"], ["20kW", "30kW", "50kW", "100kW", "200kW", "300kW", "500kW"]),
    ("电解抛光电源", "plating", ["24V", "36V", "48V", "60V", "100V", "200V"], ["5kW", "10kW", "20kW", "30kW", "50kW", "100kW"]),
    # ---- 静电/气体放电/等离子/镀膜 ----
    ("静电除尘高压直流电源", "electrostatic", ["30kV", "40kV", "50kV", "60kV", "70kV", "80kV", "100kV"], ["100W", "200W", "500W", "1kW", "2kW", "5kW", "10kW"]),
    ("电除尘高压电源", "electrostatic", ["40kV", "50kV", "60kV", "70kV", "80kV", "100kV"], ["200W", "500W", "1kW", "2kW", "5kW", "10kW", "20kW"]),
    ("静电喷涂高压电源", "electrostatic", ["30kV", "40kV", "50kV", "60kV", "70kV", "80kV", "100kV"], ["100W", "200W", "500W", "1kW", "2kW"]),
    ("静电驻极高压电源", "electrostatic", ["10kV", "20kV", "30kV", "40kV", "50kV", "60kV"], ["100W", "200W", "500W", "1kW", "2kW", "5kW"]),
    ("等离子体电源", "plasma", ["1kV", "2kV", "3kV", "5kV", "10kV", "15kV", "20kV", "30kV"], ["1kW", "2kW", "5kW", "10kW", "20kW", "30kW", "50kW", "100kW"]),
    ("气体放电电源", "plasma", ["1kV", "2kV", "3kV", "5kV", "10kV", "20kV", "30kV", "50kV"], ["500W", "1kW", "2kW", "5kW", "10kW", "20kW", "30kW"]),
    ("真空镀膜电源", "vacuum", ["1kV", "2kV", "3kV", "5kV", "10kV", "15kV", "20kV"], ["1kW", "2kW", "5kW", "10kW", "20kW", "30kW", "50kW"]),
    ("磁控溅射电源", "vacuum", ["300V", "500V", "600V", "800V", "1kV", "1.5kV", "2kV"], ["1kW", "2kW", "5kW", "10kW", "20kW", "30kW", "50kW", "100kW"]),
    ("溅射电源", "vacuum", ["300V", "500V", "600V", "800V", "1kV", "1.5kV", "2kV"], ["1kW", "2kW", "5kW", "10kW", "20kW", "30kW", "50kW"]),
    ("离子源电源", "vacuum", ["1kV", "2kV", "3kV", "5kV", "10kV", "20kV", "30kV"], ["500W", "1kW", "2kW", "5kW", "10kW", "20kW"]),
    ("电子束电源", "vacuum", ["10kV", "20kV", "30kV", "40kV", "50kV", "60kV", "80kV", "100kV"], ["1kW", "2kW", "5kW", "10kW", "20kW", "30kW"]),
    ("电子束焊接电源", "vacuum", ["30kV", "40kV", "50kV", "60kV", "80kV", "100kV", "120kV", "150kV"], ["1kW", "2kW", "3kW", "5kW", "10kW", "15kW", "20kW", "30kW"]),
    ("激光电源", "laser", ["1kV", "2kV", "3kV", "5kV", "10kV", "15kV", "20kV"], ["500W", "1kW", "2kW", "3kW", "5kW", "10kW", "20kW", "30kW"]),
    ("激光器直流电源", "laser", ["1kV", "2kV", "3kV", "5kV", "10kV", "15kV", "20kV", "30kV"], ["500W", "1kW", "2kW", "3kW", "5kW", "10kW", "20kW"]),
    # ---- 医疗/科研/测试/半导体 ----
    ("医疗高压直流电源", "medical", ["1kV", "2kV", "5kV", "10kV", "20kV", "30kV", "40kV", "50kV"], ["100W", "200W", "500W", "1kW", "2kW", "5kW", "10kW"]),
    ("CT高压发生器", "medical", ["40kV", "50kV", "60kV", "70kV", "80kV", "100kV", "120kV", "140kV"], ["10kW", "20kW", "30kW", "40kW", "50kW", "60kW", "80kW", "100kW"]),
    ("X光高压电源", "medical", ["40kV", "50kV", "60kV", "80kV", "100kV", "120kV", "150kV"], ["1kW", "2kW", "5kW", "10kW", "20kW", "30kW", "50kW"]),
    ("加速器高压电源", "accelerator", ["50kV", "60kV", "80kV", "100kV", "120kV", "150kV", "200kV", "250kV"], ["1kW", "2kW", "5kW", "10kW", "20kW", "30kW", "50kW"]),
    ("离子注入高压电源", "semiconductor", ["20kV", "30kV", "40kV", "50kV", "60kV", "80kV", "100kV", "120kV"], ["1kW", "2kW", "5kW", "10kW", "20kW", "30kW", "50kW"]),
    ("耐压测试直流高压电源", "test", ["5kV", "10kV", "20kV", "30kV", "50kV", "60kV", "80kV", "100kV", "150kV", "200kV"], ["100W", "200W", "500W", "1kW", "2kW", "5kW", "10kW"]),
    ("绝缘耐压测试电源", "test", ["5kV", "10kV", "15kV", "20kV", "30kV", "50kV", "100kV"], ["100W", "200W", "500W", "1kW", "2kW", "5kW"]),
    ("电缆测试直流高压电源", "test", ["10kV", "20kV", "30kV", "40kV", "50kV", "60kV", "80kV", "100kV"], ["500W", "1kW", "2kW", "5kW", "10kW", "20kW"]),
    ("电容耐压测试电源", "test", ["1kV", "2kV", "3kV", "5kV", "10kV", "20kV", "30kV"], ["100W", "200W", "500W", "1kW", "2kW", "5kW"]),
    ("电容充电电源", "capacitor", ["1kV", "2kV", "3kV", "5kV", "10kV", "15kV", "20kV", "30kV", "50kV"], ["1kW", "2kW", "5kW", "10kW", "20kW", "30kW", "50kW", "100kW"]),
    ("脉冲电容充电电源", "capacitor", ["5kV", "10kV", "15kV", "20kV", "30kV", "40kV", "50kV", "60kV"], ["5kW", "10kW", "20kW", "30kW", "50kW", "100kW", "200kW"]),
    ("LED老化电源", "burnin", ["24V", "36V", "48V", "60V", "100V", "150V", "200V"], ["1kW", "2kW", "3kW", "5kW", "10kW", "20kW", "30kW"]),
    ("老化测试电源", "burnin", ["24V", "48V", "100V", "200V", "300V", "400V", "600V", "800V", "1000V"], ["1kW", "2kW", "5kW", "10kW", "20kW", "30kW", "50kW", "100kW"]),
    ("压电陶瓷极化电源", "piezo", ["1kV", "2kV", "3kV", "5kV", "10kV", "15kV", "20kV"], ["100W", "200W", "500W", "1kW", "2kW", "5kW"]),
    ("极化电源", "piezo", ["1kV", "2kV", "3kV", "5kV", "10kV", "15kV"], ["100W", "200W", "500W", "1kW", "2kW", "5kW"]),
    ("电火花加工电源", "industrial", ["100V", "150V", "200V", "300V", "400V"], ["1kW", "2kW", "5kW", "10kW", "20kW", "30kW"]),
    ("阳极键合电源", "semiconductor", ["500V", "800V", "1kV", "1.5kV", "2kV", "3kV"], ["100W", "200W", "500W", "1kW", "2kW"]),
    ("半导体工艺高压电源", "semiconductor", ["1kV", "2kV", "3kV", "5kV", "10kV", "20kV", "30kV"], ["500W", "1kW", "2kW", "5kW", "10kW", "20kW", "30kW"]),
    ("科研直流高压电源", "lab", ["1kV", "2kV", "5kV", "10kV", "20kV", "30kV", "50kV", "100kV", "150kV", "200kV"], ["100W", "200W", "500W", "1kW", "2kW", "5kW", "10kW", "20kW", "50kW"]),
    ("高校实验直流电源", "lab", ["1kV", "2kV", "3kV", "5kV", "10kV", "15kV", "20kV", "30kV"], ["100W", "200W", "500W", "1kW", "2kW", "5kW", "10kW"]),
    ("航空航天直流电源", "aero", ["28V", "48V", "100V", "270V", "500V", "800V"], ["500W", "1kW", "2kW", "5kW", "10kW", "20kW", "30kW"]),
    ("机载直流电源", "aero", ["28V", "48V", "100V", "270V", "400V", "600V"], ["500W", "1kW", "2kW", "3kW", "5kW", "10kW"]),
    ("船舶直流电源", "marine", ["24V", "48V", "100V", "220V", "400V", "600V"], ["1kW", "2kW", "5kW", "10kW", "20kW", "30kW", "50kW"]),
    ("轨道交通直流电源", "rail", ["24V", "48V", "110V", "220V", "400V", "600V", "750V"], ["1kW", "2kW", "5kW", "10kW", "20kW", "30kW", "50kW", "100kW"]),
]


def build():
    out = []
    seen = set()

    def add(kw, core, family, scene, V, P, tier):
        kw = kw.strip()
        if kw in seen:
            return
        seen.add(kw)
        out.append({"kw": kw, "core": core, "family": family, "scene": scene,
                    "v": V, "p": P, "tier": tier})

    # 1) 高压/特高压：电压+品类（主词）
    for core, scene, tier in HV_CORES:
        for vs in HV_V:
            V = parse_val(vs, "V")
            add(f"{vs}{core}", core, "hv", scene, int(V), None, 1)
    # 2) 高压/特高压：电压+功率+品类（长尾）
    for core, scene, tier in HV_CORES:
        if tier != 1:
            continue
        for vs in HV_V:
            V = parse_val(vs, "V")
            for ps in HV_P:
                P = parse_val(ps, "W")
                if plausible(V, P):
                    add(f"{vs} {ps}{core}", core, "hv", scene, int(V), int(P), 2)
    # 3) 高压/特高压：功率+品类
    for core, scene, tier in HV_CORES[:16]:
        for ps in HV_P:
            P = parse_val(ps, "W")
            add(f"{ps}{core}", core, "hv", scene, None, int(P), 2)

    # 4) 大功率工业低压：电压+品类
    for core, scene in LV_CORES:
        for vs in LV_V:
            V = parse_val(vs, "V")
            add(f"{vs}{core}", core, "ind", scene, int(V), None, 1)
    # 5) 大功率工业低压：电压+功率+品类
    for core, scene in LV_CORES[:14]:
        for vs in LV_V:
            V = parse_val(vs, "V")
            for ps in LV_P:
                P = parse_val(ps, "W")
                if plausible(V, P, imin=5, imax=30000):
                    add(f"{vs} {ps}{core}", core, "ind", scene, int(V), int(P), 2)
    # 6) 大功率工业低压：功率+品类
    for core, scene in LV_CORES[:10]:
        for ps in LV_P:
            add(f"{ps}{core}", core, "ind", scene, None, int(parse_val(ps, "W")), 2)

    # 7) 数据中心 HVDC：功率+系统词 / 裸词
    for core, scene in HVDC_CORES:
        add(core, core, "hvdc", scene, None, None, 1)
        for ps in HVDC_P:
            add(f"{ps}{core}", core, "hvdc", scene, None, int(parse_val(ps, "W")), 1 if core in ("数据中心HVDC高压直流电源", "240V高压直流电源", "336V高压直流电源", "800V高压直流电源") else 2)
    # 8) 数据中心 HVDC：电压内置词 + 功率
    for core, scene in HVDC_EMBED:
        add(core, core, "hvdc", scene, None, None, 1)
        for ps in HVDC_P:
            add(f"{ps}{core}", core, "hvdc", scene, None, int(parse_val(ps, "W")), 2)

    # 9) 行业专用：裸词 + 电压+品类 + 电压+功率+品类 + 功率+品类
    for core, scene, vs_list, ps_list in APP_CORES:
        add(core, core, "app", scene, None, None, 1)
        for vs in vs_list:
            V = parse_val(vs, "V")
            add(f"{vs}{core}", core, "app", scene, int(V), None, 1)
            for ps in ps_list:
                P = parse_val(ps, "W")
                if plausible(V, P, imin=0.0005 if V >= 1000 else 1, imax=30000):
                    add(f"{vs} {ps}{core}", core, "app", scene, int(V), int(P), 2)
        for ps in ps_list[:6]:
            add(f"{ps}{core}", core, "app", scene, None, int(parse_val(ps, "W")), 2)

    # 排序：tier1 优先，family 交替使词库分布均衡；保持确定性
    fam_order = {"hv": 0, "ind": 1, "hvdc": 2, "app": 3}
    out.sort(key=lambda x: (x["tier"], fam_order.get(x["family"], 9)))
    for i, x in enumerate(out):
        x["id"] = i + 1
    return out


if __name__ == "__main__":
    items = build()
    json.dump(items, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    from collections import Counter
    print("total", len(items))
    print("family", Counter(x["family"] for x in items))
    print("tier", Counter(x["tier"] for x in items))
    for x in items[:5] + items[-5:]:
        print(x)
