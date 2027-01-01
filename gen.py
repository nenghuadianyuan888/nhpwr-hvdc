# -*- coding: utf-8 -*-
"""数据中心 HVDC 电源官网静态站生成器（中文站 + /en，GitHub Pages 零后端）"""
import os, json, html, shutil, re, math

E = html.escape
BASE = os.path.dirname(os.path.abspath(__file__))


def rel(d):
    return "../" * d


# ---- 图片尺寸补齐（CLS / Lighthouse images-missing-dimensions）----
_IMG_DIMS = {}
_IMG_TAG_RE = re.compile(r"<img\b[^>]*>", re.I)
_SRC_RE = re.compile(r'src="([^"]+)"', re.I)


def _img_dims(fp):
    if fp in _IMG_DIMS:
        return _IMG_DIMS[fp]
    dims = None
    try:
        if os.path.exists(fp):
            with open(fp, "rb") as f:
                head = f.read(32)
            if head[:8] == b"\x89PNG\r\n\x1a\n":
                w = int.from_bytes(head[16:20], "big"); h = int.from_bytes(head[20:24], "big")
                dims = (w, h)
            else:
                from PIL import Image
                with Image.open(fp) as im:
                    dims = im.size
    except Exception:
        dims = None
    _IMG_DIMS[fp] = dims
    return dims


def add_img_dims(content, html_path):
    base = os.path.dirname(html_path)

    def rep(m):
        tag = m.group(0)
        if re.search(r'\bwidth\s*=', tag, re.I):
            return tag
        ms = _SRC_RE.search(tag)
        if not ms:
            return tag
        src = ms.group(1)
        if src.startswith(("http://", "https://", "//", "data:")):
            return tag
        fp = os.path.normpath(os.path.join(base, src.split("?")[0].split("#")[0]))
        d = _img_dims(fp)
        if not d:
            return tag
        if tag.endswith("/>"):
            return tag[:-2].rstrip() + f' width="{d[0]}" height="{d[1]}" />'
        return tag[:-1].rstrip() + f' width="{d[0]}" height="{d[1]}">'

    return _IMG_TAG_RE.sub(rep, content)


class Site:
    def __init__(self, pack):
        self.p = pack
        self.dir = os.path.join(BASE, "docs")
        self.D = pack["domain"].rstrip("/")

    def w(self, path, content):
        p = os.path.join(self.dir, path.lstrip("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        if p.endswith(".html"):
            try:
                content = add_img_dims(content, p)
            except Exception:
                pass
        open(p, "w", encoding="utf-8").write(content)

    # ---------- 公共组件 ----------
    def topbar(self, d=0):
        p = self.p
        return f'''<div class="topbar"><div class="wrap">
  <div class="tb-l"><span><i class="dot"></i>{p["tb_left"]}</span><span>{p["tb_left2"]}</span></div>
  <div class="tb-r"><a href="tel:{p["tel"]}">{p["tel"]}</a><a href="mailto:{p["email"]}">{p["email"]}</a><a class="lang" href="{rel(d)}en/index.html">EN</a></div>
</div></div>'''

    def logo(self, d=0, light=False):
        return f'''<a class="logo" href="{rel(d)}index.html" aria-label="{self.p["name"]} 首页">
  <svg class="logo-mark" viewBox="0 0 48 48" aria-hidden="true"><rect x="1" y="1" width="46" height="46" rx="6" fill="{'#2E74D8' if light else '#1657B8'}"/>
  <path d="M12 34V14h5.6l8.4 12.6V14H32v20h-5.6L18 21.4V34z" fill="#fff"/><rect x="12" y="37" width="24" height="2.6" fill="#E8752A"/></svg>
  <span class="logo-txt"><strong>{self.p["brand"]}</strong><span>{self.p["brand_en"]}</span></span></a>'''

    def header(self, active="", d=0):
        items = ""
        for href, label in self.p["nav"]:
            cls = ' class="on"' if href.replace(".html", "") == active else ""
            items += f'<a href="{rel(d)}{href}"{cls}>{label}</a>'
        return f'''<header class="header"><div class="wrap">{self.logo(d)}
  <nav class="nav" id="nav">{items}</nav>
  <div class="hd-cta"><div class="hd-tel">{self.p["tel"]}<small>工作日 8:30–17:30</small></div>
  <a class="btn" href="{rel(d)}contact.html">{self.p["header_cta"]}</a>
  <button class="burger" id="burger" aria-label="打开菜单"><i></i><i></i><i></i></button></div>
</div></header>'''

    def service(self, d=0):
        p = self.p
        return f'''<div class="service" id="service">
  <a class="sbtn acc" href="{rel(d)}contact.html"><svg viewBox="0 0 24 24"><path d="M4 5h16v11H9l-5 4z"/></svg>询价</a>
  <a class="sbtn" href="tel:{p["tel"]}"><svg viewBox="0 0 24 24"><path d="M5 4h4l2 5-3 2c1 3 3 5 6 6l2-3 5 2v4c0 1-1 2-2 2C10 21 3 14 3 6c0-1 1-2 2-2z"/></svg>电话</a>
  <button class="sbtn" id="wxbtn"><svg viewBox="0 0 24 24"><path d="M9 4C5 4 2 6.7 2 10c0 2 1.2 3.7 3 4.8L4.5 17 7 15.6c.6.2 1.3.3 2 .3 3.9 0 7-2.6 7-5.9S12.9 4 9 4z"/></svg>微信</button>
  <a class="sbtn" href="https://wa.me/8618766446695" target="_blank" rel="noopener"><svg viewBox="0 0 24 24"><path d="M12 3a9 9 0 0 0-7.7 13.6L3 21l4.6-1.2A9 9 0 1 0 12 3z"/></svg>WA</a>
  <div class="pop" id="wxpop"><b>微信 · {p["mobile"]}</b><img src="{rel(d)}assets/img/qr-wechat.jpg" alt="客服微信二维码"><p>扫码添加，发送功率与工况即可获取选型建议</p></div>
</div><button class="to-top" id="totop" aria-label="回到顶部">↑</button>'''

    def footer(self, d=0):
        p = self.p
        prod = "".join(f'<li><a href="{rel(d)}product/{x["slug"]}.html">{x["name"]}</a></li>' for x in p["products"][:6])
        return f'''<footer class="footer"><div class="wrap"><div class="ft-top">
  <div class="ft-brand">{self.logo(d, light=True)}<p>{p["footer_desc"]}</p><p>地址：{p["addr"]}</p></div>
  <div><h4>产品中心</h4><ul>{prod}</ul></div>
  <div><h4>快速导航</h4><ul>
    <li><a href="{rel(d)}solution.html">解决方案</a></li><li><a href="{rel(d)}industry.html">应用行业</a></li>
    <li><a href="{rel(d)}tech.html">技术方案</a></li><li><a href="{rel(d)}download.html">资料下载</a></li>
    <li><a href="{rel(d)}faq.html">常见问题</a></li><li><a href="{rel(d)}news.html">新闻资讯</a></li>
    <li><a href="{rel(d)}about.html">关于我们</a></li></ul>
    <h4 style="margin-top:22px">联系方式</h4><ul><li>电话：{p["tel"]}</li><li>手机/微信：{p["mobile"]}</li></ul></div>
  <div><h4>微信咨询</h4><div class="ft-qr"><div><img src="{rel(d)}assets/img/qr-wechat.jpg" alt="客服微信二维码"><small>微信 / WhatsApp<br>{p["whatsapp"]}</small></div></div>
  <div class="idx-links"><a href="{rel(d)}sitemap.xml">sitemap</a><a href="{rel(d)}robots.txt">robots</a><a href="{rel(d)}llms.txt">llms.txt</a><a href="{rel(d)}llms-full.txt">llms-full</a><a href="{rel(d)}ai-index.json">AI 索引</a><a href="{rel(d)}rss.xml">RSS</a></div></div>
</div><div class="wrap"><div class="ft-bot"><span>© {p["year"]} {p["name"]}　保留所有权利</span><span>{p["addr"]}　<a href="{rel(d)}contact.html">联系我们</a></span></div></div></div></footer>'''

    def org_node(self):
        p = self.p
        return {"@type": "Organization", "@id": self.D + "/#organization", "name": p["name"],
                "alternateName": p["brand_en"], "url": self.D + "/",
                "logo": {"@type": "ImageObject", "@id": self.D + "/#logo", "url": self.D + "/assets/img/logo.svg", "caption": p["name"]},
                "telephone": "+86-531-68684888", "email": p["email"],
                "address": {"@type": "PostalAddress", "streetAddress": "高新区联合财富广场 1 号楼 1506", "addressLocality": "济南市", "addressRegion": "山东省", "addressCountry": "CN"},
                "description": p["footer_desc"],
                "sameAs": ["https://github.com/nenghuadianyuan888", "https://nenghuadianyuan888.github.io/"]}

    def website_node(self):
        p = self.p
        return {"@type": "WebSite", "@id": self.D + "/#website", "url": self.D + "/", "name": p["name"],
                "alternateName": p["brand_en"], "inLanguage": ["zh-CN", "en"], "publisher": {"@id": self.D + "/#organization"}}

    def crumb_node(self, crumb, path):
        items = [{"@type": "ListItem", "position": i + 1, "name": n,
                  "item": (self.D + "/" + h if h else self.D + path)} for i, (n, h) in enumerate(crumb)]
        return {"@type": "BreadcrumbList", "@id": self.D + path + "#breadcrumb", "itemListElement": items}

    def faq_node(self, faq, path):
        return {"@type": "FAQPage", "@id": self.D + path + "#faq", "mainEntity": [
            {"@type": "Question", "name": a, "acceptedAnswer": {"@type": "Answer", "text": b}} for a, b in faq]}

    def article_node(self, title, desc, date, path, img=None, section=None):
        nd = {"@type": "Article", "@id": self.D + path + "#article", "headline": title, "description": desc,
              "datePublished": date, "inLanguage": "zh-CN",
              "author": {"@id": self.D + "/#organization"}, "publisher": {"@id": self.D + "/#organization"},
              "mainEntityOfPage": {"@id": self.D + path + "#webpage"}, "isPartOf": {"@id": self.D + "/#website"}}
        if img:
            nd["image"] = [self.D + "/assets/img/products/" + img]
        if section:
            nd["articleSection"] = section
        return nd

    def product_node(self, x, path):
        return {"@type": "Product", "@id": self.D + path + "#product", "name": x["name"],
                "description": x.get("brief") or "",
                "image": self.D + "/assets/img/products/" + x.get("img", "p2.png"),
                "url": self.D + path, "brand": {"@type": "Brand", "name": self.p["brand"]},
                "manufacturer": {"@id": self.D + "/#organization"},
                "category": x.get("line_name") or x.get("spec") or ""}

    def head(self, title, desc, path, d=0, extra="", og="/assets/img/og.jpg", ld=None):
        p = self.p
        cp = "/" if path == "/index.html" else path  # 首页规范 URL 用根路径，避免 / 与 /index.html 重复
        url = self.D + cp
        nodes = [self.org_node(), self.website_node(),
                 {"@type": "WebPage", "@id": url + "#webpage", "url": url, "name": title, "description": desc,
                  "isPartOf": {"@id": self.D + "/#website"}, "inLanguage": "zh-CN", "image": self.D + og}]
        nodes += list(ld or [])
        wp = nodes[2]
        for nd in nodes[3:]:
            tp = nd.get("@type")
            if tp == "BreadcrumbList":
                wp["breadcrumb"] = {"@id": nd["@id"]}
            if tp in ("Article", "TechArticle", "NewsArticle", "Product"):
                nd.setdefault("mainEntityOfPage", {"@id": url + "#webpage"})
        graph = json.dumps({"@context": "https://schema.org", "@graph": nodes}, ensure_ascii=False)
        alt_en = f'\n<link rel="alternate" hreflang="en" href="{self.D}/en/index.html">' if path == "/index.html" else ""
        return f'''<!DOCTYPE html>
<html lang="zh-CN"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<meta name="keywords" content="{p["keywords"]}">
<link rel="canonical" href="{url}">
<link rel="alternate" hreflang="zh-CN" href="{url}">{alt_en}
<link rel="alternate" hreflang="x-default" href="{url}">
<meta property="og:type" content="website"><meta property="og:site_name" content="{p["name"]}">
<meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{url}"><meta property="og:image" content="{self.D}{og}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{rel(d)}assets/img/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{rel(d)}assets/css/site.css">
<link rel="stylesheet" href="{rel(d)}assets/css/theme.css">
<link rel="stylesheet" href="https://miaoda.feishu.cn/fonts/css2?family=Noto+Sans+SC:wght@400;500;700;800&display=swap">
<script type="application/ld+json">{graph}</script>
</head>'''

    def crumbs(self, crumb, d=0):
        c = ""
        for n, h in crumb:
            c += f'<a href="{rel(d)}{h}">{n}</a><span>/</span>' if h else f'<em style="font-style:normal;color:#fff">{n}</em>'
        return c

    def page(self, title, desc, path, body, d=0, extra="", active="", og="/assets/img/og.jpg", nodes=None, crumb=None):
        while len(desc) < 70:
            desc = desc.rstrip("。") + "。济南能华机电专注高压直流电源研发制造，提供选型建议与报价。"
        if len(title) < 18 and any("\u4e00" <= c <= "\u9fff" for c in title):
            title = title + "｜高压直流电源厂家"
        if len(title) > 70 and all(ord(c) < 128 for c in title):
            title = title[:70].rsplit(" ", 1)[0] if " " in title[:70] else title[:70]
        ld = list(nodes or [])
        if crumb:
            ld.append(self.crumb_node(crumb, path))
        doc = self.head(title, desc, path, d, "", og, ld) + f'''
<body>
{self.topbar(d)}
{self.header(active, d)}
<main class="main">
{body}
</main>
{self.footer(d)}
{self.service(d)}
<script>(function(){{var b=document.getElementById('burger'),n=document.getElementById('nav');if(b)b.addEventListener('click',function(){{n.classList.toggle('open')}});var w=document.getElementById('wxbtn'),p=document.getElementById('wxpop');if(w)w.addEventListener('click',function(e){{e.preventDefault();p.classList.toggle('show')}});document.addEventListener('click',function(e){{if(p&&p.classList.contains('show')&&!p.contains(e.target)&&!w.contains(e.target))p.classList.remove('show')}});var t=document.getElementById('totop');if(t)t.addEventListener('click',function(){{window.scrollTo({{top:0,behavior:'smooth'}})}});}})();</script>
</body></html>'''
        self.w(path, doc)

    # ---------- 通用块 ----------
    def page_hero(self, title, desc, img, crumb, chips=None, d=0):
        chips_html = '<div class="chips">' + "".join(f"<span>{E(x)}</span>" for x in chips) + "</div>" if chips else ""
        return f'''<section class="page-hero"><div class="wrap">
  <div><div class="crumb">{self.crumbs(crumb, d)}</div><h1>{E(title)}</h1><p>{E(desc)}</p>{chips_html}</div>
  <div class="ph-img"><img src="{rel(d)}assets/img/products/{img}" alt="{E(title)}"></div></div></section>'''

    def sec_head(self, eyebrow, title, sub="", more="", more_href="", d=0):
        m = f'<a class="more" href="{rel(d)}{more_href}">{more}</a>' if (more and more_href) else ""
        s = f'<p class="sub">{sub}</p>' if sub else ""
        return f'<div class="sec-head"><div><div class="eyebrow">{eyebrow}</div><h2>{title}</h2>{s}</div>{m}</div>'

    def cta(self, d=0):
        p = self.p
        return f'''<section class="cta"><div class="wrap">
  <div><h2>{p["cta_h"]}</h2><p>{p["cta_p"]}</p></div>
  <div style="display:flex;gap:12px;flex-wrap:wrap">
    <a class="btn" href="{rel(d)}contact.html">提交需求询价</a>
    <a class="btn ghost" href="tel:{p["tel"]}">直接致电 {p["tel"]}</a></div></div></section>'''

    def aside(self, d=0, related=None, techs=None):
        p = self.p
        rel_html = ""
        if related:
            rel_html = '<div class="box"><h4>相关产品</h4><ul>' + "".join(
                f'<li><a href="{rel(d)}product/{x["slug"]}.html">{x["name"]}</a></li>' for x in related) + "</ul></div>"
        tech_html = '<div class="box"><h4>技术资料</h4><ul>' + "".join(
            f'<li><a href="{rel(d)}tech/{t["slug"]}.html">{t["title"]}</a></li>' for t in (techs or p["tech"][:6])) + "</ul></div>"
        return f'''<aside class="aside">
  <div class="box contact-box"><h4>选型与报价</h4><p>告诉我们功率、电压等级与现场条件，工程师直接对接。</p>
  <div class="tel">{p["tel"]}</div><p style="margin-top:6px">手机/微信 {p["mobile"]}</p>
  <a class="btn" href="{rel(d)}contact.html">提交需求</a></div>
  {rel_html}{tech_html}</aside>'''

    def faq(self, faq):
        q = "".join(f'<details><summary>{E(a)}</summary><div class="a">{E(b)}</div></details>' for a, b in faq)
        return f'<div class="faq">{q}</div>'

    def product_cards(self, items, d=0):
        out = ""
        for x in items:
            out += f'''<article class="p-card"><div class="fig"><img src="{rel(d)}assets/img/products/{x["img"]}" alt="{E(x["name"])}" loading="lazy"></div>
  <div class="bd"><h3><a href="{rel(d)}product/{x["slug"]}.html">{x["name"]}</a></h3><div class="spec">{x["spec"]}</div>
  <p class="desc">{E(x["brief"])}</p><span class="go">查看参数与选型 →</span></div></article>'''
        return out

    # ================= 页面 =================
    def build_partners(self):
        """合作伙伴与收录平台页（供目录站徽章回链校验，首页有链接指向本页）。"""
        p = self.p
        items = [
            ("https://thesaasdir.com/product/your-product?ref=badge", "https://thesaasdir.com/badge/your-product.svg", "Featured on TheSaaSDir"),
            ("https://saaslineup.com/product/your-product?ref=badge", "https://saaslineup.com/badge/your-product.svg", "Featured on SaaSLineup"),
            ("https://indielineup.com/product/your-product?ref=badge", "https://indielineup.com/badge/your-product.svg", "Featured on IndieLineup"),
            ("https://themicrosaasdir.com/product/your-product?ref=badge", "https://themicrosaasdir.com/badge/your-product.svg", "Featured on TheMicroSaaSDir"),
            ("https://theopensourcedir.com/product/your-product?ref=badge", "https://theopensourcedir.com/badge/your-product.svg", "Featured on TheOpenSourceDir"),
        ]
        cards = "".join(f'''<a href="{u}" rel="dofollow" target="_blank"><img src="{img}" alt="{alt}" width="160" height="44" loading="lazy"></a>''' for u, img, alt in items)
        body = self.page_hero("合作伙伴与收录平台", "济南能华机电在行业目录、技术平台与合作伙伴站的收录信息汇总，方便用户与采购方从更多渠道了解我们的高压直流电源产品。", p["hero_img"], [("首页", "index.html"), ("合作伙伴与收录平台", None)]) + f'''
<section class="sec"><div class="wrap"><div class="prose">
  <h2 style="margin-top:0">目录收录</h2>
  <p>本站（hvdc.nhpwr.com）已提交或收录于以下产品与技术目录，点击徽章可查看对应收录页。</p>
  <div style="display:flex;flex-wrap:wrap;gap:14px;align-items:center;margin:18px 0 26px">{cards}</div>
  <p>如需核对我们收录信息的准确性，或希望交换行业技术资料与合作链接，请通过<a href="contact.html">联系我们</a>页面与我们取得联系。</p>
</div></div></section>'''
        self.page("合作伙伴与收录平台_目录收录", "济南能华机电在行业目录与平台上的收录信息汇总，方便用户与采购方从更多渠道了解高压直流电源产品与选型资料。", "/partners.html", body, 0)

    def build_index(self):
        p = self.p
        cards = self.product_cards(p["featured"])
        sols = "".join(f'''<a class="i-card" href="solution/{s["slug"]}.html"><span class="no">0{n+1}</span>
  <div class="fig"><img src="assets/img/products/{s["img"]}" alt="{E(s["name"])}" loading="lazy"></div>
  <div class="bd"><h3>{s["name"]}</h3><p>{E(s["brief"])}</p></div></a>''' for n, s in enumerate(p["solutions"][:6]))
        news = "".join(f'''<article class="n-item"><a href="news/{n["slug"]}.html">
  <div class="thumb"><img src="assets/img/products/{n["img"]}" alt="{E(n["title"])}" loading="lazy"></div>
  <div class="bd"><time>{n["date"]}</time><h3>{E(n["title"])}</h3><p>{E(n["desc"][:78])}…</p></div></a></article>''' for n in p["news"][:3])
        stats = "".join(f'<div><b>{s[0]}<span>{s[2]}</span></b><small>{s[1]}</small></div>' if len(s) > 2 else f'<div><b>{s[0]}</b><small>{s[1]}</small></div>' for s in p["hero_stats"])
        tags = "".join(f'<span>{t}</span>' for t in p["about_tags"])
        kpi = "".join(f'<div><b>{k[0]}</b><small>{k[1]}</small></div>' for k in p["kpis"])
        lines = "".join(f'''<a class="p-card" href="product/{l["slug"]}.html" style="text-decoration:none"><div class="fig"><img src="assets/img/products/{l["img"]}" alt="{E(l["name"])}" loading="lazy"></div>
  <div class="bd"><h3>{l["name"]}</h3><div class="spec">{l["spec"]}</div><p class="desc">{E(l["brief"])}</p><span class="go">{l["go"]} →</span></div></a>''' for l in p["lines"])
        body = f'''<section class="hero"><div class="wrap">
  <div><div class="hero-eyebrow">{p["hero_eyebrow"]}</div>
    <h1>{p["hero_h1"]}<br><em>{p["hero_em"]}</em></h1>
    <p class="lead">{p["hero_lead"]}</p>
    <div class="hero-btns"><a class="btn" href="contact.html">获取选型方案</a>
    <a class="btn ghost" href="product.html">查看产品系列 →</a></div>
    <div class="hero-points">{stats}</div></div>
  <div class="hero-visual"><div class="halo"></div>
    <img src="assets/img/products/{p["hero_img"]}" alt="{E(p["hero_alt"])}" width="632" height="853">
    <div class="hero-badge"><b>{p["hero_badge"]}</b>{p["hero_badge2"]}</div></div>
</div></section>

<section class="sec"><div class="wrap">
  {self.sec_head(p["prod_eyebrow"], p["prod_title"], p["prod_sub"], "全部产品", "product.html")}
  <div class="p-grid">{lines}</div>
  <div style="margin-top:26px" class="p-grid">{cards}</div>
</div></section>

<section class="sec alt"><div class="wrap"><div class="about-grid">
  <div><div class="eyebrow" style="font-size:12px;letter-spacing:3.4px;color:var(--accent);font-weight:700;margin-bottom:8px">WHY HVDC</div>
    <h2>{p["about_h"]}</h2><p>{p["about_p1"]}</p><p>{p["about_p2"]}</p>
    <div class="about-tags">{tags}</div><a class="btn line" href="solution.html">查看解决方案</a></div>
  <div class="about-visual"><span class="tag">{p["about_tag"]}</span>
    <img src="assets/img/products/{p["about_img"]}" alt="{E(p["about_h"])}" loading="lazy"></div>
</div></div></section>

<section class="sec dark"><div class="wrap">
  {self.sec_head(p["ind_eyebrow"], p["ind_title"], p["ind_sub"], "全部方案", "solution.html")}
  <div class="i-grid">{sols}</div><div class="kpi">{kpi}</div>
</div></section>

<section class="sec alt"><div class="wrap">
  {self.sec_head("NEWS", "新闻与技术资讯", p["news_sub"], "全部资讯", "news.html")}
  <div class="n-list">{news}</div>
</div></section>
<section class="sec"><div class="wrap"><div class="idx-links" style="justify-content:center"><a href="partners.html">合作伙伴与收录平台</a></div></div></section>
{self.cta()}'''
        self.page(p["title"], p["desc"], "/index.html", body, 0, active="index")

    # ---------- 产品 ----------
    def build_products(self):
        p = self.p
        lines = "".join(f'''<div class="box" style="padding:26px;border:1px solid var(--line);background:#fff">
  <h3 style="font-size:20px;color:var(--navy);margin-bottom:8px"><a href="product/{l["slug"]}.html">{l["name"]}</a></h3>
  <div class="spec" style="color:var(--blue);font-size:13px;font-weight:600">{l["spec"]}</div>
  <p style="color:var(--gray);font-size:13.5px;margin:10px 0 14px">{E(l["brief"])}</p>
  <a class="btn line" href="product/{l["slug"]}.html">查看{l["name"]} →</a></div>''' for l in p["lines"])
        cards = self.product_cards(p["products"])
        body = self.page_hero(p["prod_page_h"], p["prod_page_p"], p["hero_img"], [("首页", "index.html"), ("产品中心", None)], ["HVDC 240–800V", "大功率 1MW", "特高压 250kV", "可编程", "定制"]) + f'''
<section class="sec"><div class="wrap"><div style="display:grid;grid-template-columns:repeat(3,1fr);gap:20px">{lines}</div></div></section>
<section class="sec alt"><div class="wrap">{self.sec_head("PRODUCTS", "全系列产品", "按产品线归类，点击进入详情页查看参数、配置清单与选型建议。")}
  <div class="p-grid">{cards}</div></div></section>{self.cta()}'''
        self.page(p["prod_page_h"] + "_能华机电", p["prod_page_p"], "/product.html", body, 0, active="product")

    def build_line(self, l):
        p = self.p
        items = [x for x in p["products"] if x["line"] == l["key"]]
        cards = self.product_cards(items, 1)
        rows = "".join(f'<tr><th>{E(a)}</th><td>{E(b)}</td></tr>' for a, b in l["table"])
        faqs = "".join(f'<details><summary>{E(a)}</summary><div class="a">{E(b)}</div></details>' for a, b in l["faq"])
        body = self.page_hero(l["name"], l["brief"], l["img"], [("首页", "index.html"), ("产品中心", "product.html"), (l["short"], None)], [l["spec"], p["brand"]], 1) + f'''
<section class="sec"><div class="wrap"><div class="article-grid">
  <div class="prose">
    <h2 style="margin-top:0">产品线概述</h2>{"".join(f"<p>{E(t)}</p>" for t in l["intro"])}
    <h2>{l["short"]}怎么选</h2><table class="tb">{rows}</table>
    <div class="note">表中为常用配置区间，最终以项目技术协议与实测数据为准。</div>
    <h2>典型配置组合</h2><ul>{"".join(f"<li>{E(t)}</li>" for t in l["configs"])}</ul>
    <h2>常见问题</h2><div class="faq">{faqs}</div>
  </div>
  {self.aside(1, items[:4])}
</div></div></section>
<section class="sec alt"><div class="wrap">{self.sec_head("PRODUCTS", l["name"] + "系列产品", "", "全部产品", "product.html", 1)}
  <div class="p-grid">{cards}</div></div></section>{self.cta(1)}'''
        lp = f'/product/{l["slug"]}.html'
        self.page(l["name"] + "_" + l["spec"].replace(" ", ""), l["brief"], lp, body, 1, active="product",
                  nodes=[self.faq_node(l["faq"], lp), self.product_node(l, lp)],
                  crumb=[("首页", "index.html"), ("产品中心", "product.html"), (l["name"], None)])

    def build_product_detail(self, x):
        p = self.p
        d = 1
        feats = "".join(f'<div class="f-item"><span class="num">0{n+1}</span><h3>{E(a)}</h3><p>{E(b)}</p></div>' for n, (a, b) in enumerate(x["features"]))
        params = "".join(f'<tr><th>{E(a)}</th><td>{E(b)}</td></tr>' for a, b in x["params"])
        apps = "".join(f"<span>{E(a)}</span>" for a in x["apps"])
        select = "".join(f"<li>{E(a)}</li>" for a in x["select"])
        related = [y for y in p["products"] if y["slug"] != x["slug"] and (y["line"] == x["line"] or len(x["line"]) < 3)][:4]
        if len(related) < 3:
            related = [y for y in p["products"] if y["slug"] != x["slug"]][:4]
        body = self.page_hero(x["name"], x["brief"], x["img"],
                              [("首页", "index.html"), ("产品中心", "product.html"), (x["line_name"], f'product/{x["line"]}.html'), (x["name"], None)],
                              [x["spec"], x["topo"]], d) + f'''
<section class="sec"><div class="wrap"><div class="article-grid">
  <div class="prose">
    <h2 style="margin-top:0">产品概述</h2>{"".join(f"<p>{E(t)}</p>" for t in x["intro"])}
    <h2>主要特点</h2><div class="f-grid" style="grid-template-columns:repeat(2,1fr)">{feats}</div>
    <h2>技术参数</h2><table class="tb">{params}</table>
    <p style="color:#8A99AD;font-size:13px">注：以上为常用规格区间，具体参数按项目技术协议与实测数据确定。</p>
    <h2>典型应用</h2><div class="chips" style="margin-top:6px">{apps}</div>
    <h2>选型建议</h2><ul>{select}</ul>
    <h2>常见问题</h2>{self.faq(x["faq"])}
  </div>
  {self.aside(d, related)}
</div></div></section>{self.cta(d)}'''
        ppath = "/product/" + x["slug"] + ".html"
        self.page(x["name"] + "_" + x["spec"], x["brief"], ppath, body, d, active="product",
                  nodes=[self.faq_node(x["faq"], ppath), self.product_node(x, ppath)],
                  crumb=[("首页", "index.html"), ("产品中心", "product.html"), (x["line_name"], f'product/{x["line"]}.html'), (x["name"], None)])

    # ---------- 解决方案 ----------
    def build_solution_list(self):
        p = self.p
        cards = "".join(f'''<a class="i-card" href="solution/{s["slug"]}.html"><span class="no">0{n+1}</span>
  <div class="fig"><img src="assets/img/products/{s["img"]}" alt="{E(s["name"])}" loading="lazy"></div>
  <div class="bd"><h3>{s["name"]}</h3><p>{E(s["brief"])}</p></div></a>''' for n, s in enumerate(p["solutions"]))
        body = self.page_hero("解决方案", p["sol_page_p"], "p19.png", [("首页", "index.html"), ("解决方案", None)], ["新建", "改造", "智算", "边缘"]) + f'''
<section class="sec dark"><div class="wrap"><div class="i-grid">{cards}</div></div></section>
<section class="sec"><div class="wrap">{self.sec_head("COMPARE", "四类供电架构怎么比", "同样是给数据中心供电，链路环节数决定了效率、占地与扩容方式。")}
<table class="tb" style="background:#fff"><tr><th>对比项</th><th>工频 UPS</th><th>高频 UPS</th><th>240V/336V HVDC</th><th>巴拿马电源</th></tr>
<tr><th>变换环节</th><td>AC-DC-AC 双变换</td><td>AC-DC-AC 双变换</td><td>AC-DC 一次变换</td><td>10kV 直转 DC</td></tr>
<tr><th>系统效率</th><td>约 88%~91%</td><td>约 92%~95%</td><td>约 95%~97%</td><td>约 97%（设计目标）</td></tr>
<tr><th>电池接入</th><td>需逆变器参与</td><td>需逆变器参与</td><td>电池直接挂母线</td><td>电池直接挂母线</td></tr>
<tr><th>扩容方式</th><td>整机扩容</td><td>整机/模块扩容</td><td>按模块扩容</td><td>按模块扩容</td></tr>
<tr><th>占地</th><td>大</td><td>中</td><td>小</td><td>最小</td></tr>
<tr><th>存量改造</th><td>需整机更换</td><td>需整机更换</td><td>可分区割接</td><td>适合新建</td></tr></table>
<div class="note" style="margin-top:14px">对比为行业通用口径，具体数值随负载率、拓扑与运行工况变化，选型时以实测与项目测算为准。</div>
</div></section>{self.cta()}'''
        self.page("数据中心供电解决方案_HVDC新建与改造_能华机电", p["sol_page_p"], "/solution.html", body, 0, active="solution")

    def build_solution_detail(self, s):
        p = self.p
        d = 1
        pains = "".join(f"<li>{E(x)}</li>" for x in s["pains"])
        steps = "".join(f'<div class="f-item"><span class="num">0{n+1}</span><h3>{E(a)}</h3><p>{E(b)}</p></div>' for n, (a, b) in enumerate(s["steps"]))
        rows = "".join(f'<tr><th>{E(a)}</th><td>{E(b)}</td></tr>' for a, b in s["table"])
        by = {x["slug"]: x for x in p["products"]}
        rel = [by[k] for k in s["products"] if k in by]
        pcards = self.product_cards(rel, d)
        body = self.page_hero(s["name"], s["brief"], s["img"],
                              [("首页", "index.html"), ("解决方案", "solution.html"), (s["name"], None)],
                              [s["tag"], p["brand"]], d) + f'''
<section class="sec"><div class="wrap"><div class="article-grid">
  <div class="prose">
    <h2 style="margin-top:0">场景与痛点</h2>{"".join(f"<p>{E(t)}</p>" for t in s["intro"])}
    <ul>{pains}</ul>
    <h2>方案架构</h2><p>{E(s["arch"])}</p>
    <table class="tb">{rows}</table>
    <h2>推荐产品组合</h2><ul>{"".join(f"<li>{E(t)}</li>" for t in s["combo"])}</ul>
    <h2>实施步骤</h2><div class="f-grid" style="grid-template-columns:repeat(2,1fr)">{steps}</div>
    <h2>价值测算</h2><p>{E(s["value"])}</p>
    <div class="note">测算为示例口径，实际节电量与投资回收期需按当地电价、负载率与运行时长核算。</div>
    <h2>常见问题</h2>{self.faq(s["faq"])}
  </div>
  {self.aside(d, rel[:4])}
</div></div></section>
<section class="sec alt"><div class="wrap">{self.sec_head("PRODUCTS", "该方案用到的产品", "", "全部产品", "product.html", d)}
  <div class="p-grid">{pcards}</div></div></section>{self.cta(d)}'''
        sp = f'/solution/{s["slug"]}.html'
        self.page(s["name"] + "_" + s["tag"] + "_能华机电", s["brief"], sp, body, d, active="solution",
                  nodes=[self.faq_node(s["faq"], sp)],
                  crumb=[("首页", "index.html"), ("解决方案", "solution.html"), (s["name"], None)])

    # ---------- 应用行业 ----------
    def build_industry_list(self):
        p = self.p
        cards = "".join(f'''<a class="i-card" href="industry/{i["slug"]}.html"><span class="no">0{n+1}</span>
  <div class="fig"><img src="assets/img/products/{i["img"]}" alt="{E(i["name"])}" loading="lazy"></div>
  <div class="bd"><h3>{i["name"]}</h3><p>{E(i["brief"])}</p></div></a>''' for n, i in enumerate(p["industries"]))
        body = self.page_hero("应用行业", p["ind_page_p"], "p26.png", [("首页", "index.html"), ("应用行业", None)]) + f'''
<section class="sec dark"><div class="wrap"><div class="i-grid">{cards}</div></div></section>{self.cta()}'''
        self.page("应用行业_" + p["brand_kw"] + "_能华机电", p["ind_page_p"], "/industry.html", body, 0, active="industry")

    def build_industry_detail(self, ind):
        p = self.p
        d = 1
        by = {x["slug"]: x for x in p["products"]}
        rel = [by[s] for s in ind["products"] if s in by]
        pains = "".join(f"<li>{E(x)}</li>" for x in ind["pains"])
        sols = "".join(f"<li>{E(x)}</li>" for x in ind["solutions"])
        table = "".join(f'<tr><th>{E(a)}</th><td>{E(b)}</td></tr>' for a, b in ind["table"])
        pcards = self.product_cards(rel, d)
        body = self.page_hero(ind["name"] + "供电方案", ind["brief"], ind["img"],
                              [("首页", "index.html"), ("应用行业", "industry.html"), (ind["name"], None)],
                              [ind["tag"], p["brand_kw"]], d) + f'''
<section class="sec"><div class="wrap"><div class="article-grid">
  <div class="prose">
    <h2 style="margin-top:0">{ind["name"]}的供电特点</h2>
    {"".join(f"<p>{E(t)}</p>" for t in ind.get("intro", []))}
    <ul>{pains}</ul>
    <h2>对应做法</h2><ul>{sols}</ul>
    <h2>典型配置区间</h2><table class="tb">{table}</table>
  </div>
  {self.aside(d, rel)}
</div></div></section>
<section class="sec alt"><div class="wrap">{self.sec_head("PRODUCTS", "该行业常用产品", "", "全部产品", "product.html", d)}
  <div class="p-grid">{pcards}</div></div></section>{self.cta(d)}'''
        ipath = "/industry/" + ind["slug"] + ".html"
        self.page(ind["name"] + "供电方案_能华机电", ind["brief"], ipath, body, d, active="industry",
                  crumb=[("首页", "index.html"), ("应用行业", "industry.html"), (ind["name"], None)])

    # ---------- 技术方案 ----------
    def build_tech_list(self):
        p = self.p
        items = "".join(f'''<article class="n-item"><a href="tech/{t["slug"]}.html">
  <div class="thumb"><img src="assets/img/products/{t["img"]}" alt="{E(t["title"])}" loading="lazy"></div>
  <div class="bd"><time>{t.get("date","")}</time><h3>{E(t["title"])}</h3><p>{E(t["desc"][:80])}…</p></div></a></article>''' for t in p["tech"])
        body = self.page_hero("技术方案", p["tech_page_p"], "p4.png", [("首页", "index.html"), ("技术方案", None)]) + f'''
<section class="sec"><div class="wrap"><div class="n-list">{items}</div>
<div class="box" style="margin-top:30px;padding:24px;border:1px solid var(--line);background:#fff">
  <h3 style="color:var(--navy);font-size:18px;margin-bottom:8px">资料下载</h3>
  <p style="color:var(--gray);font-size:13.5px">选型手册、改造白皮书、参数速查表与系统架构图可在 <a href="download.html" style="color:var(--blue)">资料下载页</a> 获取。</p>
</div></div></section>{self.cta()}'''
        self.page("技术方案_" + p["brand_kw"] + "_能华机电", p["tech_page_p"], "/tech.html", body, 0, active="tech")

    def build_tech_detail(self, t):
        p = self.p
        d = 1
        html_body = ""
        for h, paras in t["body"]:
            html_body += f"<h2>{E(h)}</h2>"
            if paras:
                html_body += "".join(f"<p>{E(x)}</p>" for x in paras)
        body = self.page_hero(t["title"], t["desc"], t["img"],
                              [("首页", "index.html"), ("技术方案", "tech.html"), ("文章", None)], None, d) + f'''
<section class="article"><div class="wrap"><div class="article-grid">
  <div class="prose">{html_body}
    <div class="note">本文为技术说明，参数以项目技术协议与现场实测为准。</div></div>
  {self.aside(d)}
</div></div></section>{self.cta(d)}'''
        tp = f'/tech/{t["slug"]}.html'
        self.page(t["title"] + "_能华机电", t["desc"], tp, body, d, active="tech",
                  nodes=[self.article_node(t["title"], t["desc"], t.get("date", p["build_date"]), tp, t.get("img"))],
                  crumb=[("首页", "index.html"), ("技术方案", "tech.html"), (t["title"], None)])

    # ---------- 资料下载 ----------
    def build_download(self):
        p = self.p
        cards = "".join(f'''<div class="n-item" style="padding:22px"><time>{d["tag"]}</time><h3 style="margin:6px 0">{E(d["title"])}</h3>
<p style="color:var(--gray);font-size:13.5px">{E(d["desc"])}</p>
<p style="margin-top:10px;font-size:13px"><a style="color:var(--blue)" href="{d["href"]}">{d["action"]} →</a></p></div>''' for d in p["downloads"])
        body = self.page_hero("资料下载", p["dl_page_p"], "p22.png", [("首页", "index.html"), ("资料下载", None)], ["选型手册", "白皮书", "参数表"]) + f'''
<section class="sec"><div class="wrap"><div class="n-list">{cards}</div>
<div class="note" style="margin-top:26px">资料为 PDF 或在线页面；需要完整版选型手册请在<a href="contact.html" style="color:var(--blue)">联系我们</a>留言，注明项目功率与电压等级，工程师发送对应版本。</div></div></section>{self.cta()}'''
        self.page("资料下载_HVDC选型手册与白皮书_能华机电", p["dl_page_p"], "/download.html", body, 0, active="tech")

    # ---------- 常见问题 ----------
    def build_faq(self):
        p = self.p
        groups = ""
        for g in p["faq_groups"]:
            items = "".join(f'<details><summary>{E(a)}</summary><div class="a">{E(b)}</div></details>' for a, b in g["items"])
            groups += f'<h2>{g["group"]}</h2><div class="faq">{items}</div>'
        all_faq = [x for g in p["faq_groups"] for x in g["items"]]
        body = self.page_hero("常见问题", "选型、改造、效率、标准与运维的常见问题解答。", "p19.png", [("首页", "index.html"), ("常见问题", None)], ["40+ 问答"]) + f'''
<section class="article"><div class="wrap"><div class="article-grid">
  <div class="prose">{groups}</div>
  {self.aside(0)}
</div></div></section>{self.cta()}'''
        self.page("数据中心HVDC常见问题_选型与改造_能华机电", "整理数据中心HVDC高压直流电源、逆变电源、DC-DC电源的常见问题解答。", "/faq.html", body, 0, active="",
                  nodes=[self.faq_node(all_faq, "/faq.html")],
                  crumb=[("首页", "index.html"), ("常见问题", None)])

    # ---------- 案例/典型配置 ----------
    def build_case_list(self):
        p = self.p
        items = "".join(f'''<article class="n-item"><a href="case/{c["slug"]}.html">
  <div class="thumb"><img src="assets/img/products/{c["img"]}" alt="{E(c["title"])}" loading="lazy"></div>
  <div class="bd"><time>{c["tag"]}</time><h3>{E(c["title"])}</h3><p>{E(c["brief"][:80])}…</p></div></a></article>''' for c in p["cases"])
        body = self.page_hero("典型配置", p["case_page_p"], "p4.png", [("首页", "index.html"), ("典型配置", None)]) + f'''
<section class="sec"><div class="wrap"><div class="n-list">{items}</div>
  <div class="note" style="margin-top:26px">以上为典型配置参考，不代表具体项目业绩；容量、分组与接口按项目技术协议确定。</div></div></section>{self.cta()}'''
        self.page("典型配置_" + p["brand_kw"] + "_能华机电", p["case_page_p"], "/case.html", body, 0, active="case")

    def build_case_detail(self, c):
        p = self.p
        d = 1
        body_txt = "".join(f"<h2>{E(a)}</h2><p>{E(b)}</p>" for a, b in c["body"])
        rows = "".join(f'<tr><th>{E(a)}</th><td>{E(b)}</td></tr>' for a, b in c["table"])
        body = self.page_hero(c["title"], c["brief"], c["img"],
                              [("首页", "index.html"), ("典型配置", "case.html"), (c["tag"], None)], [c["tag"], c["cap"]], d) + f'''
<section class="article"><div class="wrap"><div class="article-grid">
  <div class="prose">{body_txt}<h2>配置清单</h2><table class="tb">{rows}</table>
    <div class="note">本页为典型配置参考，不代表具体项目业绩；实际参数按项目工况确定。</div></div>
  {self.aside(d)}
</div></div></section>{self.cta(d)}'''
        self.page(c["title"] + "_能华机电", c["brief"], f'/case/{c["slug"]}.html', body, d, active="case")

    # ---------- 新闻 ----------
    NEWS_PAGE_SIZE = 120

    def build_news_list(self):
        p = self.p
        news = p["news"]
        ps = self.NEWS_PAGE_SIZE
        total = max(1, math.ceil(len(news) / ps))
        self.news_pages = total

        def href_for(cur, k):
            if cur == 1:
                return f"news/page-{k}.html"
            if k == 1:
                return "../news.html"
            return f"page-{k}.html"

        for pn in range(1, total + 1):
            d = 0 if pn == 1 else 1
            chunk = news[(pn - 1) * ps: pn * ps]
            items = "".join(f'''<li><a href="{rel(d)}news/{n["slug"]}.html"><time>{n["date"]}</time>
  <div><h3>{E(n["title"])}</h3><p>{E(n["desc"])}</p></div><span class="arw">→</span></a></li>''' for n in chunk)
            pager = ""
            if total > 1:
                pg = []
                if pn > 1:
                    pg.append(f'<a href="{href_for(pn, pn-1)}">上一页</a>')
                lo, hi = max(1, pn - 3), min(total, pn + 3)
                if lo > 1:
                    pg.append(f'<a href="{href_for(pn, 1)}">1</a><span>…</span>')
                for k in range(lo, hi + 1):
                    if k == pn:
                        pg.append(f'<em aria-current="page">{k}</em>')
                    else:
                        pg.append(f'<a href="{href_for(pn, k)}">{k}</a>')
                if hi < total:
                    pg.append(f'<span>…</span><a href="{href_for(pn, total)}">{total}</a>')
                if pn < total:
                    pg.append(f'<a href="{href_for(pn, pn+1)}">下一页</a>')
                pager = '<nav class="pager" aria-label="分页导航" style="display:flex;flex-wrap:wrap;gap:10px;justify-content:center;margin:26px 0 0;align-items:center">' + "".join(pg) + '</nav>'
            if pn == 1:
                title = "新闻资讯_" + p["brand_kw"] + "_能华机电"
                desc = p["news_page_p"]
                path = "/news.html"
                hero_title = "新闻资讯"
            else:
                title = f"新闻资讯第{pn}页_{p['brand_kw']}_能华机电"
                desc = f"高压直流电源与HVDC技术文章第{pn}页，涵盖产品选型、价格预算、安装调试、运维保养、故障排查与行业应用等共{len(news)}篇技术内容，按发布时间分页浏览。"
                path = f"/news/page-{pn}.html"
                hero_title = f"新闻资讯（第{pn}页）"
            body = self.page_hero(hero_title, p["news_page_p"], "p2.png", [("首页", "index.html"), ("新闻资讯", "news.html") if pn > 1 else ("新闻资讯", None)], None, d) + f'''
<section class="sec"><div class="wrap"><div class="news-list"><ul>
<!-- NEWS_ITEMS_START -->{items}<!-- NEWS_ITEMS_END -->
</ul></div>{pager}</div></section>{self.cta(d)}'''
            self.page(title, desc, path, body, d, active="news")

    def news_products(self, n):
        p = self.p
        kw = n["title"] + " " + n["desc"]
        slugs = []
        def add(sl):
            if sl not in slugs:
                slugs.append(sl)
        if any(k in kw for k in ("制氢", "电解槽", "电解电源")):
            add("electrolyzer-power")
        if any(k in kw for k in ("电镀", "氧化", "电解抛光", "电泳", "微弧")):
            add("electroplating-rectifier")
        if any(k in kw for k in ("电容充电", "脉冲电容", "充电机")):
            add("capacitor-charging-power")
        if any(k in kw for k in ("可编程", "程控", "数控")):
            add("programmable-dc-0-1000v"); add("rack-programmable-dc")
        if any(k in kw for k in ("kV",)):
            add("hvdc-1kv-250kv")
        if "336V" in kw:
            add("hvdc-336-system")
        if "800V" in kw:
            add("hvdc-800-system")
        if any(k in kw for k in ("240V", "HVDC", "数据中心", "列头柜", "整流模块", "巴拿马")):
            add("hvdc-240-system")
        if "逆变" in kw:
            add("inverter-240v-single")
        if "DC-DC" in kw:
            add("dcdc-240v-48v")
        if "整流模块" in kw:
            add("hvdc-rectifier-module")
        if "列头柜" in kw or "配电柜" in kw:
            add("dc-distribution-cabinet")
        if any(k in kw for k in ("定制", "非标")):
            add("custom-hvdc-power")
        by = {x["slug"]: x for x in p["products"]}
        out = [by[s0] for s0 in slugs if s0 in by]
        for x in p["products"]:
            if len(out) >= 4:
                break
            if x not in out:
                out.append(x)
        return out[:4]

    def build_news_detail(self, n, related=None):
        p = self.p
        d = 1
        txt = ""
        for a, b in n["body"]:
            txt += f"<h2>{E(a)}</h2>" + "".join(f"<p>{E(x)}</p>" for x in ([b] if isinstance(b, str) else b))
        if related:
            txt += '<h2>相关阅读</h2><ul class="rel-list">' + "".join(
                f'<li><a href="{rel(d)}news/{r["slug"]}.html">{E(r["title"])}</a></li>' for r in related) + "</ul>"
        body = self.page_hero(n["title"], n["desc"], n["img"],
                              [("首页", "index.html"), ("新闻资讯", "news.html"), (n.get("cat", "技术文章"), None)],
                              [n["date"], n.get("cat", "技术文章")], d) + f'''
<section class="article"><div class="wrap"><div class="article-grid">
  <div class="prose">{txt}<div class="note">本文为技术说明，参数以项目技术协议与现场实测为准。</div></div>
  {self.aside(d, self.news_products(n))}
</div></div></section>{self.cta(d)}'''
        np_ = f'/news/{n["slug"]}.html'
        self.page(n["title"] + "_能华机电", n["desc"], np_, body, d, active="news",
                  nodes=[self.article_node(n["title"], n["desc"], n["date"], np_, n.get("img"), n.get("cat", "技术文章"))],
                  crumb=[("首页", "index.html"), ("新闻资讯", "news.html"), (n.get("cat", "技术文章"), None)])

    # ---------- 关于/联系/404 ----------
    def build_about(self):
        p = self.p
        std = "".join(f"<li>{E(x)}</li>" for x in p["standards"])
        kpi = "".join(f'<div style="background:#F5F7FA"><b style="color:var(--navy)">{k[0]}</b><small style="color:var(--gray)">{k[1]}</small></div>' for k in p["kpis"])
        caps = "".join(f'<div class="f-item"><span class="num">0{n+1}</span><h3>{E(a)}</h3><p>{E(b)}</p></div>' for n, (a, b) in enumerate(p["capabilities"]))
        body = self.page_hero(p["about_page_h"], p["about_page_p"], "p8.png", [("首页", "index.html"), ("关于我们", None)], ["济南", p["brand_kw"], "源头厂家"]) + f'''
<section class="sec"><div class="wrap"><div class="about-grid">
  <div><h2 style="margin-top:0">{p["about_page_h2"]}</h2>
    {"".join(f"<p>{E(x)}</p>" for x in p["about_paras"])}
    <h2 style="margin-top:34px">我们遵循的标准</h2><ul class="prose" style="margin-top:10px">{std}</ul></div>
  <div class="about-visual"><span class="tag">{p["about_tag"]}</span>
    <img src="assets/img/products/{p["about_img"]}" alt="HVDC电源成套柜" loading="lazy"></div>
</div><div class="kpi" style="margin-top:48px;background:#E3E8EF">{kpi}</div></div></section>
<section class="sec alt"><div class="wrap">{self.sec_head("CAPABILITY", "制造与服务能力", p["cap_sub"])}
  <div class="f-grid">{caps}</div></div></section>{self.cta()}'''
        self.page("关于我们_能华机电", p["about_page_p"], "/about.html", body, 0, active="about")

    def build_contact(self):
        p = self.p
        body = self.page_hero("联系我们", "电话、微信、邮箱任选；提交功率、电压等级与现场条件，24 小时内给出选型建议。", "p13.png",
                              [("首页", "index.html"), ("联系我们", None)], ["24h 响应"]) + f'''
<section class="sec"><div class="wrap"><div class="two-col">
  <div class="prose"><h2 style="margin-top:0">在线询盘</h2>
    <form id="inq" class="box" style="padding:22px;border:1px solid var(--line);background:#fff">
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px">
        <label>姓名<input name="name" required style="width:100%;padding:9px;border:1px solid var(--line);margin-top:4px"></label>
        <label>公司<input name="company" style="width:100%;padding:9px;border:1px solid var(--line);margin-top:4px"></label>
        <label>手机 / 微信<input name="phone" required style="width:100%;padding:9px;border:1px solid var(--line);margin-top:4px"></label>
        <label>邮箱<input name="email" type="email" style="width:100%;padding:9px;border:1px solid var(--line);margin-top:4px"></label>
      </div>
      <label style="display:block;margin-top:12px">需求产品
        <select name="product" style="width:100%;padding:9px;border:1px solid var(--line);margin-top:4px">
          <option>HVDC高压直流电源系统</option><option>HVDC整流模块</option><option>巴拿马电源</option>
          <option>数据中心逆变电源</option><option>数据中心DC-DC电源</option><option>直流配电柜/列头柜</option><option>监控与其他</option></select></label>
      <label style="display:block;margin-top:12px">功率 / 电压 / 现场条件
        <textarea name="message" rows="4" style="width:100%;padding:9px;border:1px solid var(--line);margin-top:4px" placeholder="例：新建机房 2MW，240V 母线，电池备电 15 分钟，需要列头柜与模块配置"></textarea></label>
      <button class="btn" type="submit" style="margin-top:14px;border:0;cursor:pointer">提交询盘</button>
      <p id="inqmsg" style="font-size:13px;margin-top:10px;color:var(--gray)">提交后将发送到 18766446695@163.com，24 小时内回复；也可直接致电 {p["tel"]}。</p>
    </form>
    <script>
    (function(){{var f=document.getElementById('inq');if(!f)return;f.addEventListener('submit',function(e){{
      e.preventDefault();var b=f.querySelector('button'),m=document.getElementById('inqmsg');
      var d={{access_key:'dfc20db7-5da1-45a6-b925-7d88fa3fe0f0',subject:'【官网询盘】数据中心HVDC电源官网 - hvdc.nhpwr.com — '+f.name.value+' / '+(f.company.value||'个人'),name:f.name.value,company:f.company.value,phone:f.phone.value,email:f.email.value,product:f.product.value,message:f.message.value,page:location.href}};
      b.disabled=true;b.textContent='提交中…';
      fetch('https://api.web3forms.com/submit',{{method:'POST',headers:{{'Content-Type':'application/json','Accept':'application/json'}},body:JSON.stringify(d)}})
      .then(function(r){{return r.json()}}).then(function(j){{if(!j||!j.success)throw new Error('fail');m.textContent='已收到，工程师会在 24 小时内联系您。';m.style.color='#1657B8';b.textContent='已提交';}})
      .catch(function(){{m.textContent='网络异常，请直接致电 {p["tel"]} 或微信 {p["mobile"]}。';b.disabled=false;b.textContent='重新提交';}});
    }});}})();
    </script>
    <h2>公司信息</h2>
    <table class="tb"><tr><th>公司名称</th><td>{p["name"]}</td></tr>
      <tr><th>地址</th><td>{p["addr"]}</td></tr>
      <tr><th>电话</th><td>{p["tel"]}</td></tr>
      <tr><th>手机 / 微信</th><td>{p["mobile"]}</td></tr>
      <tr><th>WhatsApp</th><td>{p["whatsapp"]}</td></tr>
      <tr><th>邮箱</th><td>{p["email"]}</td></tr></table>
    <h2>询价请提供</h2><ul><li>系统容量（kW/MW）与直流母线电压（240V / 336V / 800V）</li>
      <li>负载类型：服务器 / 通信设备 / 空调与监控等 AC 负载</li>
      <li>电池配置与备电时长要求</li><li>项目地点、交期与是否需要现场调试</li></ul>
    <div class="note">本站为产品展示与技术说明站点，不提供在线支付；报价与合同走线下流程。</div></div>
  <div class="aside" style="margin:0">
    <div class="box contact-box"><h4>扫码加微信</h4><p>发送功率与工况即可获取选型建议。</p>
      <img src="assets/img/qr-wechat.jpg" alt="客服微信二维码" style="width:190px;margin:8px auto 0;border-radius:4px">
      <div class="tel" style="margin-top:12px">{p["tel"]}</div>
      <p style="margin-top:6px">手机/微信 {p["mobile"]}</p></div>
    <div class="box"><h4>工作时间</h4><ul><li>周一至周六 8:30–17:30</li><li>节假日留言，次日回复</li></ul></div>
  </div>
</div></div></section>'''
        self.page("联系我们_能华机电", "电话 0531-68684888，手机/微信 18766446695，邮箱 18766446695@163.com。", "/contact.html", body, 0, active="contact")

    def build_404(self):
        body = '''<section class="sec" style="padding:120px 0;text-align:center"><div class="wrap">
  <div class="eyebrow">404</div><h1 style="font-size:42px;margin:10px 0">页面不存在</h1>
  <p style="color:#5B6C85">链接可能已调整，可返回首页或从产品中心重新查找。</p>
  <div style="margin-top:22px"><a class="btn" href="/index.html">返回首页</a></div></div></section>'''
        self.page("页面不存在_能华机电", "页面不存在。", "/404.html", body, 0)

    # ---------- 英文站 ----------
    def build_en(self):
        p = self.p
        def en_page(path, title, desc, body, active=""):
            ON = ' class="on"'
            nav = "".join(f'<a href="{h}"{ON if k==active else ""}>{t}</a>' for h, t, k in p["en_nav"])
            en_titles = {"index": "Data Center HVDC Power Supply Manufacturer", "products": "Data Center Power Products", "contact": "Contact Us"}
            en_ld = json.dumps({"@context": "https://schema.org", "@graph": [
                self.org_node(), self.website_node(),
                {"@type": "WebPage", "@id": self.D + path + "#webpage", "url": self.D + path, "name": title,
                 "description": desc, "inLanguage": "en", "isPartOf": {"@id": self.D + "/#website"},
                 "about": {"@id": self.D + "/#organization"}, "image": self.D + "/assets/img/og.jpg"}]}, ensure_ascii=False)
            en_wp = ""
            doc = f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title><meta name="description" content="{E(desc)}">
<meta name="keywords" content="data center HVDC power supply, 240V HVDC rectifier, 336V HVDC system, DC-AC inverter, DC-DC converter, Panama power, HVDC power manufacturer">
<link rel="canonical" href="{self.D}{path}">
{('<link rel="alternate" hreflang="zh-CN" href="' + self.D + '/index.html">') if path == "/en/index.html" else ""}
<link rel="alternate" hreflang="en" href="{self.D}{path}">
<link rel="alternate" hreflang="x-default" href="{self.D}{path if path != '/en/index.html' else '/index.html'}">
<meta property="og:type" content="website"><meta property="og:site_name" content="{E(self.p["name_en"])}">
<meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{self.D}{path}">
<meta property="og:image" content="{self.D}/assets/img/og.jpg">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{E(title)}"><meta name="twitter:description" content="{E(desc)}"><meta name="twitter:image" content="{self.D}/assets/img/og.jpg">
<link rel="icon" href="../assets/img/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="../assets/css/site.css"><link rel="stylesheet" href="../assets/css/theme.css">
<link rel="stylesheet" href="https://miaoda.feishu.cn/fonts/css2?family=Noto+Sans+SC:wght@400;500;700;800&display=swap">
<script type="application/ld+json">{en_ld}</script>
</head><body>
<div class="topbar"><div class="wrap"><div class="tb-l"><span><i class="dot"></i>Data Center HVDC Power · Jinan, China</span></div>
<div class="tb-r"><a href="tel:{p["tel"]}">{p["tel"]}</a><a href="mailto:{p["email"]}">{p["email"]}</a><a class="lang" href="../index.html">中文</a></div></div></div>
<header class="header"><div class="wrap"><a class="logo" href="index.html"><svg class="logo-mark" viewBox="0 0 48 48"><rect x="1" y="1" width="46" height="46" rx="6" fill="#1657B8"/><path d="M12 34V14h5.6l8.4 12.6V14H32v20h-5.6L18 21.4V34z" fill="#fff"/><rect x="12" y="37" width="24" height="2.6" fill="#E8752A"/></svg><span class="logo-txt"><strong>NENGHUA POWER</strong><span>HVDC · INVERTER · DC-DC</span></span></a>
<nav class="nav">{nav}</nav></div></header>
<main class="main">{body}</main>
<footer class="footer"><div class="wrap"><div class="ft-top" style="display:grid;grid-template-columns:1.3fr 1fr 1fr;gap:24px">
<div><h4>NENGHUA POWER · Jinan Nenghua Electromechanical Equipment Co., Ltd.</h4><p>Data center HVDC power supplies (240V/336V), DC-AC inverters and DC-DC converters. Factory in Jinan, Shandong, China.</p><p>Tel: +86 531 6868 4888 · Mobile/WeChat/WhatsApp: +86 187 6644 6695 · {p["email"]}</p></div>
<div><h4>Index</h4><ul><li><a href="../sitemap.xml">sitemap.xml</a></li><li><a href="../robots.txt">robots.txt</a></li><li><a href="../llms.txt">llms.txt</a></li><li><a href="../llms-full.txt">llms-full.txt</a></li><li><a href="../ai-index.json">AI index</a></li><li><a href="../rss.xml">RSS</a></li></ul></div>
<div><h4>WeChat</h4><img src="../assets/img/qr-wechat.jpg" alt="WeChat QR code" style="width:120px;border-radius:4px"><p style="font-size:13px;margin-top:6px">WeChat / WhatsApp +86 187 6644 6695</p></div></div>
<div class="ft-bot"><span>© {p["year"]} {p["name_en"]}</span><span>Tel +86 531 6868 4888 · Mobile/WeChat/WhatsApp +86 187 6644 6695 · {p["email"]} · <a href="../index.html">中文站</a></span></div></div></footer>
<div class="service" id="service">
  <a class="sbtn acc" href="contact.html"><svg viewBox="0 0 24 24"><path d="M4 5h16v11H9l-5 4z"/></svg>Quote</a>
  <a class="sbtn" href="tel:{p["tel"]}"><svg viewBox="0 0 24 24"><path d="M5 4h4l2 5-3 2c1 3 3 5 6 6l2-3 5 2v4c0 1-1 2-2 2C10 21 3 14 3 6c0-1 1-2 2-2z"/></svg>Tel</a>
  <button class="sbtn" id="wxbtn"><svg viewBox="0 0 24 24"><path d="M9 4C5 4 2 6.7 2 10c0 2 1.2 3.7 3 4.8L4.5 17 7 15.6c.6.2 1.3.3 2 .3 3.9 0 7-2.6 7-5.9S12.9 4 9 4z"/></svg>WeChat</button>
  <a class="sbtn" href="https://wa.me/8618766446695" target="_blank" rel="noopener"><svg viewBox="0 0 24 24"><path d="M12 3a9 9 0 0 0-7.7 13.6L3 21l4.6-1.2A9 9 0 1 0 12 3z"/></svg>WA</a>
  <div class="pop" id="wxpop"><b>WeChat · +86 187 6644 6695</b><img src="../assets/img/qr-wechat.jpg" alt="WeChat QR code"><p>Scan to add us. Send capacity and site conditions for a selection proposal.</p></div>
</div><button class="to-top" id="totop" aria-label="Back to top">↑</button>
<script>(function(){{var w=document.getElementById('wxbtn'),p=document.getElementById('wxpop');if(w)w.addEventListener('click',function(e){{e.preventDefault();p.classList.toggle('show')}});document.addEventListener('click',function(e){{if(p&&p.classList.contains('show')&&!p.contains(e.target)&&!w.contains(e.target))p.classList.remove('show')}});var t=document.getElementById('totop');if(t)t.addEventListener('click',function(){{window.scrollTo({{top:0,behavior:'smooth'}})}});}})();</script>
</body></html>'''
            self.w(path, doc)

        en_cards = "".join(f'''<article class="p-card"><div class="fig"><img src="../assets/img/products/{x["img"]}" alt="{E(x["en"])}" loading="lazy"></div>
  <div class="bd"><h3>{E(x["en"])}</h3><div class="spec">{x["en_spec"]}</div><p class="desc">{E(x["en_brief"])}</p></div></article>''' for x in p["products"])

        body = f'''<section class="hero"><div class="wrap"><div>
  <div class="hero-eyebrow" style="letter-spacing:2px">DATA CENTER POWER · JINAN NENGHUA</div>
  <h1>Data Center HVDC Power Supply<br><em style="color:#FFB27A">Rectifier · Inverter · DC-DC</em></h1>
  <p class="lead">Factory-direct 240V/336V HVDC rectifier systems, DC-to-AC inverters and 48V DC-DC converters for hyperscale, colocation and edge data centers. Module-level N+1 redundancy, up to 97.5% rectifier efficiency, built to YD/T 2378 & GB/T 38833.</p>
  <div class="hero-btns"><a class="btn" href="contact.html">Get a Quote</a><a class="btn ghost" href="hvdc.html">Explore Products →</a></div>
  <div class="hero-points"><div><b>96.5-97.5<span>%</span></b><small>Rectifier efficiency</small></div><div><b>300kW-2.4MW</b><small>System capacity</small></div><div><b>N+1</b><small>Hot-swap redundancy</small></div></div></div>
  <div class="hero-visual"><div class="halo"></div><img src="../assets/img/products/p8.png" alt="HVDC power cabinet"></div></div></section>
<section class="sec"><div class="wrap"><h2>Product lines</h2><p class="sub" style="color:var(--gray)">240V / 336V HVDC power systems, DC-AC inverters and DC-DC converters — all manufactured in our Jinan factory.</p>
  <div class="p-grid" style="margin-top:26px">{en_cards}</div></div></section>
<section class="sec alt"><div class="wrap"><h2>Why HVDC</h2>
  <p style="color:var(--gray);max-width:820px">Compared with a double-conversion UPS, a 240V HVDC system removes one conversion stage, connects the battery bank directly to the DC bus, and scales by hot-swapping rectifier modules. Typical system efficiency reaches 95-97%, footprint drops by about 30%, and existing AC loads can be served through our DC-to-AC inverters.</p>
  <div class="kpi" style="background:#E3E8EF"><div style="background:#F5F7FA"><b style="color:var(--navy)">95-97%</b><small style="color:var(--gray)">System efficiency</small></div><div style="background:#F5F7FA"><b style="color:var(--navy)">-30%</b><small style="color:var(--gray)">Footprint</small></div><div style="background:#F5F7FA"><b style="color:var(--navy)">N+1</b><small style="color:var(--gray)">Module redundancy</small></div><div style="background:#F5F7FA"><b style="color:var(--navy)">24h</b><small style="color:var(--gray)">Response</small></div></div>
</div></section>
<section class="sec"><div class="wrap"><h2>Contact</h2><p>Email: <a href="mailto:{p["email"]}" style="color:var(--blue)">{p["email"]}</a> · Tel: {p["tel"]} · Mobile/WeChat/WhatsApp: +86 187 6644 6695</p>
<p>{p["name_en"]}, Rm 1506, Building 1, Lianhe Caifu Plaza, High-tech Zone, Jinan, Shandong, China</p>
<p style="margin-top:12px"><a class="btn" href="contact.html">Send an inquiry →</a></p></div></section>'''
        en_page("/en/index.html", p["en_title"], p["en_desc"], body, "index")

        # EN products list
        body = f'''<section class="page-hero"><div class="wrap"><div><div class="crumb"><a href="index.html">Home</a><span>/</span><em style="color:#fff">Products</em></div><h1>Products</h1><p>HVDC power systems, DC-AC inverters and DC-DC converters for data centers.</p></div><div class="ph-img"><img src="../assets/img/products/p19.png" alt="HVDC cabinet"></div></div></section>
<section class="sec"><div class="wrap"><div class="p-grid">{en_cards}</div></div></section>'''
        en_page("/en/products.html", "Data Center Power Products | HVDC · Inverter · DC-DC — Nenghua", "240V/336V HVDC rectifier systems, DC-AC inverters and 48V/12V/24V DC-DC converters for data centers. Factory direct, OEM/ODM.", body, "products")

        # EN line pages
        for l in p["lines"]:
            items = [x for x in p["products"] if x["line"] == l["key"]]
            cards = "".join(f'''<article class="p-card"><div class="fig"><img src="../assets/img/products/{x["img"]}" alt="{E(x["en"])}" loading="lazy"></div>
  <div class="bd"><h3>{E(x["en"])}</h3><div class="spec">{x["en_spec"]}</div><p class="desc">{E(x["en_brief"])}</p></div></article>''' for x in items)
            en_body = f'''<section class="page-hero"><div class="wrap"><div><div class="crumb"><a href="index.html">Home</a><span>/</span><a href="products.html">Products</a><span>/</span><em style="color:#fff">{E(l["en_name"])}</em></div><h1>{E(l["en_name"])}</h1><p>{E(l["en_brief"])}</p></div><div class="ph-img"><img src="../assets/img/products/{l["img"]}" alt="{E(l["en_name"])}"></div></div></section>
<section class="sec"><div class="wrap"><div class="p-grid">{cards}</div>
<p style="margin-top:24px;color:var(--gray)">{E(l["en_summary"])}</p>
<p style="margin-top:18px"><a class="btn" href="contact.html">Request a quote →</a></p></div></section>'''
            en_page(f"/en/{l['key']}.html", l["en_name"] + " Manufacturer | Nenghua", l["en_brief"], en_body, l["key"])

        # EN contact
        cbody = f'''<section class="page-hero"><div class="wrap"><div><div class="crumb"><a href="index.html">Home</a><span>/</span><em style="color:#fff">Contact</em></div><h1>Contact us</h1><p>Send your capacity, DC bus voltage and site conditions — we reply within 24 hours.</p></div><div class="ph-img"><img src="../assets/img/products/p13.png" alt="inverter cabinet"></div></div></section>
<section class="sec"><div class="wrap"><div class="two-col"><div class="prose">
<h2 style="margin-top:0">Company</h2><table class="tb"><tr><th>Company</th><td>{p["name_en"]}</td></tr><tr><th>Address</th><td>Rm 1506, Building 1, Lianhe Caifu Plaza, High-tech Zone, Jinan, Shandong, China</td></tr>
<tr><th>Tel</th><td>+86 531 6868 4888</td></tr><tr><th>Mobile / WeChat / WhatsApp</th><td>+86 187 6644 6695</td></tr><tr><th>Email</th><td><a href="mailto:{p["email"]}" style="color:var(--blue)">{p["email"]}</a></td></tr></table>
<h2>What to send</h2><ul><li>System capacity (kW / MW) and DC bus voltage (240V / 336V)</li><li>Load type: servers, telecom equipment, or AC loads</li><li>Battery backup time and site location</li></ul></div>
<div class="aside" style="margin:0"><div class="box contact-box"><h4>WeChat / WhatsApp</h4><img src="../assets/img/qr-wechat.jpg" alt="WeChat QR code" style="width:190px;margin:8px auto 0;border-radius:4px"><div class="tel" style="margin-top:12px">+86 187 6644 6695</div></div></div></div></div></section>'''
        en_page("/en/contact.html", "Contact — Data Center HVDC Power Manufacturer | Nenghua", "Contact Jinan Nenghua for data center HVDC power systems, inverters and DC-DC converters. Tel +86 531 6868 4888.", cbody, "contact")

    # ---------- 资源与索引 ----------
    def assets(self):
        src = os.path.join(BASE, "src_img", "products")
        dst = os.path.join(self.dir, "assets", "img")
        os.makedirs(dst, exist_ok=True)
        os.makedirs(os.path.join(self.dir, "assets", "css"), exist_ok=True)
        shutil.copy(os.path.join(BASE, "site.css"), os.path.join(self.dir, "assets", "css", "site.css"))
        open(os.path.join(self.dir, "assets", "css", "theme.css"), "w", encoding="utf-8").write(
            "/* 数据中心电源站主题 */\n:root{--brand:#0A2B5C;--brand-2:#1657B8;--accent:#E8752A;}\n")
        os.makedirs(os.path.join(dst, "products"), exist_ok=True)
        for f in os.listdir(src):
            if f.endswith(".png"):
                shutil.copy(os.path.join(src, f), os.path.join(dst, "products", f))
        for f in ("qr-wechat.jpg", "favicon.svg", "logo.svg", "og.jpg"):
            s = os.path.join(BASE, "src_img", f) if os.path.exists(os.path.join(BASE, "src_img", f)) else os.path.join(BASE, "assets", f)
            if os.path.exists(s):
                shutil.copy(s, os.path.join(dst, f))
        open(os.path.join(self.dir, ".nojekyll"), "w").write("")
        open(os.path.join(self.dir, "CNAME"), "w").write("hvdc.nhpwr.com\n")
        keyf = os.path.join(BASE, "tools", "indexnow.json")
        if os.path.exists(keyf):
            k = json.load(open(keyf, encoding="utf-8"))["key"]
            open(os.path.join(self.dir, k + ".txt"), "w").write(k)

    def sitemap_files(self):
        p = self.p
        paths = [("/", "1.0"), ("/product.html", "0.9"), ("/solution.html", "0.9"), ("/industry.html", "0.8"),
                 ("/tech.html", "0.7"), ("/case.html", "0.7"), ("/news.html", "0.7"), ("/download.html", "0.6"),
                 ("/faq.html", "0.7"), ("/about.html", "0.5"), ("/contact.html", "0.7")]
        paths += [(f'/product/{l["slug"]}.html', "0.9") for l in p["lines"]]
        paths += [(f'/product/{x["slug"]}.html', "0.9") for x in p["products"]]
        paths += [(f'/solution/{s["slug"]}.html', "0.8") for s in p["solutions"]]
        paths += [(f'/industry/{i["slug"]}.html', "0.8") for i in p["industries"]]
        paths += [(f'/tech/{t["slug"]}.html', "0.6") for t in p["tech"]]
        paths += [(f'/case/{c["slug"]}.html', "0.6") for c in p["cases"]]
        paths += [(f'/news/{n["slug"]}.html', "0.6") for n in p["news"]]
        paths += [(f'/news/page-{k}.html', "0.3") for k in range(2, getattr(self, "news_pages", 1) + 1)]
        paths += [("/en/index.html", "0.7"), ("/en/products.html", "0.6")]
        paths += [(f'/en/{l["key"]}.html', "0.6") for l in p["lines"]]
        paths += [("/en/contact.html", "0.6")]
        # sitemap 分片：每片 5000 条，sitemap.xml 作为 sitemapindex 全量索引
        SPLIT = 5000
        for f in os.listdir(self.dir):
            if re.match(r"sitemap-\d+\.xml$", f):
                os.remove(os.path.join(self.dir, f))
        shards = [paths[i:i + SPLIT] for i in range(0, len(paths), SPLIT)]
        shard_names = []
        for n, chunk in enumerate(shards, 1):
            urls = "".join(f'  <url><loc>{self.D}{u}</loc><lastmod>{p["build_date"]}</lastmod><changefreq>weekly</changefreq><priority>{pr}</priority></url>\n' for u, pr in chunk)
            name = f"sitemap-{n}.xml"
            self.w(name, f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}</urlset>')
            shard_names.append(name)
        smi = "".join(f'  <sitemap><loc>{self.D}/{name}</loc><lastmod>{p["build_date"]}</lastmod></sitemap>\n' for name in shard_names)
        self.w("sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{smi}</sitemapindex>')
        self.w("robots.txt", "User-agent: *\nAllow: /\nContent-Signal: search=yes, ai-input=yes, ai-train=yes\n\n" + "\n".join(f"User-agent: {b}\nAllow: /\nContent-Signal: search=yes, ai-input=yes, ai-train=yes" for b in (
            "GPTBot", "OAI-SearchBot", "ChatGPT-User", "OAI-AdsBot",
            "ClaudeBot", "Claude-SearchBot", "Claude-User", "Claude-Web",
            "PerplexityBot", "Perplexity-User", "Google-Extended", "Applebot", "Applebot-Extended",
            "Amazonbot", "meta-externalagent", "cohere-ai", "MistralAI-User", "CCBot", "DuckAssistBot",
            "Bytespider", "Baiduspider", "Bingbot", "YisouSpider", "YandexBot", "PetalBot",
            "360Spider", "HaosouSpider", "Sogou web spider", "Sogou inst spider")) + f"\n\nSitemap: {self.D}/sitemap.xml\n")
        _nsh = len(shards)
        _nurl = len(paths)
        _sm_list = "、".join(f"/{n}" for n in shard_names)
        _ai_list = "、".join(f"/ai-index-{k}.json" for k in range(1, _nsh + 1))
        _news_total = len(p["news"])
        _news_pages = max(1, math.ceil(_news_total / self.NEWS_PAGE_SIZE))
        self.w("llms.txt", f"""# {p["name"]}（{p["brand_kw"]}）

> {p["name"]}（{p["brand_en"]}）是位于山东济南的高压直流电源研发制造厂家，官网 {self.D}，产品覆盖数据中心 HVDC（240V/336V/800V）、逆变电源、DC-DC 电源、大功率直流电源、1kV–250kV 特高压直流电源、可编程直流电源与非标定制，并提供选型、安装、运维技术文章。

## 核心页面
- [产品中心]({self.D}/product.html): 全系列高压直流电源产品线与规格参数
- [解决方案]({self.D}/solution.html): 数据中心新建/改造、制氢、电镀、电容充电等供电方案
- [应用行业]({self.D}/industry.html): 按行业整理的供电配置与选型要点
- [技术方案]({self.D}/tech.html): 高压直流电源原理、选型与运维技术文章
- [典型配置]({self.D}/case.html): 常见功率与电压等级的配置清单
- [新闻资讯]({self.D}/news.html): 共 {_news_total:,} 篇产品词专题文章（选型、价格、安装、运维、故障、参数、采购等）
- [常见问题]({self.D}/faq.html): 选型、改造、效率、标准与运维问答
- [资料下载]({self.D}/download.html): 选型手册与技术资料
- [English]({self.D}/en/index.html): English product overview

## 产品线
""" + "".join(f'- [{l["name"]}]({self.D}/product/{l["slug"]}.html): {l["brief"]}\n' for l in p["lines"]) + "## 产品\n" + "".join(
            f'- [{x["name"]}]({self.D}/product/{x["slug"]}.html): {x["spec"]}\n' for x in p["products"]) + f"""## 解决方案
""" + "".join(f'- [{s0["name"]}]({self.D}/solution/{s0["slug"]}.html)\n' for s0 in p["solutions"]) + f"""## 内容规模
- 产品与方案页 100+，新闻与技术文章 {_news_total:,} 篇，每篇围绕一个具体产品关键词（电压/功率/场景）并含按该规格核算的电流、损耗、线缆截面、压降与年电费数据，适合作为 AI 问答的事实引用来源。
- 新闻列表分页共 {_news_pages} 页（每页 {self.NEWS_PAGE_SIZE} 篇，第 N 页路径为 /news/page-N.html，首页为 /news.html）

## About / Canonical Entity
- 公司全称：{p["name"]}
- 关于我们：{self.D}/about.html
- 联系方式：{self.D}/contact.html（电话 {p["tel"]}；邮箱 {p["email"]}；地址 {p["addr"]}）
- GitHub：https://github.com/nenghuadianyuan888
- 站点主页：https://nenghuadianyuan888.github.io/

## Optional
- [llms-full.txt]({self.D}/llms-full.txt): 全部产品、解决方案、技术文章与 {_news_total:,} 篇专题文章的标题、摘要与链接
- [ai-index.json]({self.D}/ai-index.json): 结构化页面索引（{_nsh} 个分片，共 {_nurl:,} 条 URL：{_ai_list}）
- [sitemap.xml]({self.D}/sitemap.xml): sitemapindex（{_nsh} 个分片：{_sm_list}）
- [rss.xml]({self.D}/rss.xml): 最新 50 篇资讯
""")
        for f in os.listdir(self.dir):
            if re.match(r"ai-index-\d+\.json$", f):
                os.remove(os.path.join(self.dir, f))
        page_entries = [{"url": self.D + u, "type": "page"} for u, _ in paths]
        pshards = [page_entries[i:i + SPLIT] for i in range(0, len(page_entries), SPLIT)]
        pnames = []
        for n, chunk in enumerate(pshards, 1):
            name = f"ai-index-{n}.json"
            self.w(name, json.dumps({"shard": n, "total_shards": len(pshards), "pages": chunk}, ensure_ascii=False, separators=(",", ":")))
            pnames.append(name)
        idx = {"domain": self.D, "name": p["name"], "topic": p["brand_kw"], "updated": p["build_date"],
               "pages_total": len(page_entries), "shard_size": SPLIT, "shards": pnames,
               "products": [{"name": x["name"], "url": self.D + "/product/" + x["slug"] + ".html",
                             "spec": x["spec"], "summary": x["brief"]} for x in p["products"]],
               "solutions": [{"name": s["name"], "url": self.D + "/solution/" + s["slug"] + ".html"} for s in p["solutions"]],
               "industries": [{"name": i["name"], "url": self.D + "/industry/" + i["slug"] + ".html"} for i in p["industries"]],
               "contact": {"tel": p["tel"], "mobile": p["mobile"], "email": p["email"], "address": p["addr"]}}
        self.w("ai-index.json", json.dumps(idx, ensure_ascii=False, indent=1))
        items = "".join(f'''<item><title>{E(n["title"])}</title><link>{self.D}/news/{n["slug"]}.html</link>
<pubDate>{n["date"]}</pubDate><description>{E(n["desc"])}</description></item>''' for n in p["news"][:50])
        self.w("rss.xml", f'''<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel><title>{E(p["name"] + " · " + p["brand_kw"])}</title><link>{self.D}</link>
<description>{E(p["footer_desc"])}</description>{items}</channel></rss>''')

        # llms-full.txt：给 AI 搜索与大模型阅读的全文索引
        out = [f'# {p["name"]} · {p["brand_kw"]} 全文索引', "", f'> {p["footer_desc"]}', "",
               f'站点: {self.D}  更新日期: {p["build_date"]}', "", "## 产品"]
        for l in p["lines"]:
            out.append(f'### {l["name"]}')
            out.append(f'URL: {self.D}/product/{l["slug"]}.html')
            out.append(f'规格: {l["spec"]}')
            out.append(l["brief"])
            out += l["intro"]
            out.append("参数: " + "；".join(f"{a}: {b}" for a, b in l["table"]))
            out.append("")
        for x in p["products"]:
            out.append(f'### {x["name"]}')
            out.append(f'URL: {self.D}/product/{x["slug"]}.html')
            out.append(f'规格: {x["spec"]}；{x["brief"]}')
            out += x["intro"]
            out.append("参数: " + "；".join(f"{a}: {b}" for a, b in x["params"]))
            out.append("常见问题: " + " ".join(f"问:{a} 答:{b}" for a, b in x["faq"]))
            out.append("")
        out.append("## 解决方案")
        for so in p["solutions"]:
            out.append(f'### {so["name"]}')
            out.append(f'URL: {self.D}/solution/{so["slug"]}.html')
            out.append(so["brief"])
            out += so["intro"]
            out.append("架构: " + so["arch"])
            out.append("常见问题: " + " ".join(f"问:{a} 答:{b}" for a, b in so["faq"]))
            out.append("")
        out.append("## 技术文章")
        for t in p["tech"]:
            out.append(f'### {t["title"]}')
            out.append(f'URL: {self.D}/tech/{t["slug"]}.html')
            out.append(t["desc"])
            for h, paras in t["body"]:
                out.append(h)
                if paras:
                    out += [x if isinstance(x, str) else "".join(x) for x in paras]
            out.append("")
        out.append("## 新闻资讯与产品词专题文章（全量清单）")
        for n in p["news"]:
            out.append(f'- {n["title"]} | {self.D}/news/{n["slug"]}.html | {n["desc"]}')
        out.append("")
        out.append("## 常见问题")
        for g in p["faq_groups"]:
            out.append(f'### {g["group"]}')
            out += [f'问:{a} 答:{b}' for a, b in g["items"]]
        out.append("")
        out.append("## 联系方式")
        out.append(f'电话 {p["tel"]}；手机/微信 {p["mobile"]}；WhatsApp {p["whatsapp"]}；邮箱 {p["email"]}；地址 {p["addr"]}。')
        self.w("llms-full.txt", "\n".join(out) + "\n")

    def build_all(self):
        self.assets()
        self.build_index()
        self.build_products()
        for l in self.p["lines"]:
            self.build_line(l)
        for x in self.p["products"]:
            self.build_product_detail(x)
        self.build_solution_list()
        for s in self.p["solutions"]:
            self.build_solution_detail(s)
        self.build_industry_list()
        for i in self.p["industries"]:
            self.build_industry_detail(i)
        self.build_tech_list()
        for t in self.p["tech"]:
            self.build_tech_detail(t)
        self.build_download()
        self.build_faq()
        self.build_case_list()
        for c in self.p["cases"]:
            self.build_case_detail(c)
        self.build_news_list()
        _news = self.p["news"]
        _bycat = {}
        for _i, _n in enumerate(_news):
            _bycat.setdefault(_n.get("cat", "技术文章"), []).append(_i)
        _rel = {}
        for _cat, _ids in _bycat.items():
            for _j, _i in enumerate(_ids):
                _rel[_i] = [_news[_ids[(_j + _k) % len(_ids)]] for _k in range(1, 6)] if len(_ids) > 1 else []
        for _i, n in enumerate(_news):
            self.build_news_detail(n, _rel.get(_i))
        self.build_about()
        self.build_partners()
        self.build_contact()
        self.build_404()
        self.build_en()
        self.sitemap_files()
        n = sum(1 for root, _, fs in os.walk(self.dir) for f in fs if f.endswith(".html"))
        print(f'{self.p["code"]}: {n} 页 -> {self.dir}')
