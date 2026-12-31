# -*- coding: utf-8 -*-
"""每日自动外链（GitHub Actions 调用）：向免登录目录站提交站点信息。
支持两种站点：
- simple: 简单表单（GET 取 cookie 后 POST 表单）
- rich  : 同模板富表单（Zearches 等：GET 取 csrf_token + form_started_at，停留≥12s 后 POST，带浏览器化请求头）
每次结果写入 tools/backlinks_state.json（失败的不会中断流程，次日自动重试）。
用法: python3 tools/daily_backlink.py [--dry-run]
"""
import os, sys, re, json, time, datetime, subprocess, urllib.request, urllib.parse, urllib.error, http.cookiejar

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, "tools")
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"

SITE = {
    "url": "https://hvdc.nhpwr.com/",
    "name": "Nenghua High Voltage DC Power",
    "title": "Nenghua High Voltage DC Power Supply Manufacturer",
    "desc": "Jinan Nenghua manufactures high voltage DC power supplies: data center HVDC 240V/336V/800V, 10kW-1MW high power DC, 1kV-250kV HV supplies, programmable and custom units.",
    "full_description": (
        "Jinan Nenghua Electromechanical Equipment Co., Ltd. is a factory-direct manufacturer of high voltage DC power supplies in Jinan, China. "
        "The range covers data center HVDC power systems (240V, 336V and 800V from 300kW to 2.4MW), hot-swap rectifier modules, Panama power, DC distribution cabinets and insulation monitoring; "
        "high power DC supplies from 10kW to 1MW for hydrogen electrolyzers, electroplating and electrolysis; 1kV to 250kV high voltage DC supplies for Hipot testing, accelerators and capacitor charging; "
        "and 0-1000V programmable and OEM/ODM custom DC power supplies. Systems are engineered with module-level N+1 redundancy and RS485/CAN/Modbus communication."),
    "features": "\n".join([
        "Data center HVDC 240V/336V/800V rectifier systems from 300kW to 2.4MW with N+1 redundancy",
        "High power DC power supplies 10kW-1MW for hydrogen electrolyzers, electroplating and electrolysis",
        "1kV-250kV high voltage DC power supplies with low ripple for research and Hipot testing",
        "0-1000V programmable DC power supplies with RS485/CAN/Modbus control",
        "Custom OEM/ODM high voltage DC power supplies from prototype to batch production",
    ]),
    "audience": "Data center owners, colocation operators, hydrogen and electroplating plants, labs and equipment OEMs looking for high voltage DC power supplies.",
    "use_case": "A hydrogen project uses 1MW rectifier supplies for alkaline electrolyzers; a data center replaces a double-conversion UPS with 240V/800V HVDC rectifiers; a lab uses 100kV supplies for Hipot testing.",
    "differentiator": "Factory-direct manufacturer in Jinan with in-house engineering, standard and custom designs, free selection calculation and 24h response.",
    "email": "18766446695@163.com",
}

def load(n, d=None):
    p = os.path.join(TOOLS, n)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else d

def save(n, o):
    json.dump(o, open(os.path.join(TOOLS, n), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

def val(v):
    if isinstance(v, str) and v.startswith("$"):
        return SITE.get(v[1:], v)
    return v

def submit(t):
    cj = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    page = t["page"]
    try:
        html = op.open(urllib.request.Request(page, headers={"User-Agent": UA}), timeout=25).read().decode("utf-8", "ignore")
    except Exception as e:
        return {"ok": False, "error": "GET %s" % str(e)[:120]}
    post = {}
    for k, v in t.get("fields", {}).items():
        post[k] = val(v)
    if t.get("type") in ("rich", "token"):
        for m in re.finditer(r'<input[^>]*type="hidden"[^>]*>', html, re.I):
            tag = m.group(0)
            nm = re.search(r'name="([^"]+)"', tag)
            vl = re.search(r'value="([^"]*)"', tag)
            if nm and vl:
                post[nm.group(1)] = vl.group(1)
    if t.get("type") == "rich":
        for k in ("full_description", "features", "audience", "use_case", "differentiator"):
            post[k] = SITE[k]
        post["contact_email"] = SITE["email"]
        post["social_links"] = ""
        post["website"] = ""   # honeypot
        time.sleep(13)         # 停留时长门槛，避免 too_fast
    data = urllib.parse.urlencode(post, doseq=True).encode()
    hdr = {"User-Agent": UA, "Content-Type": "application/x-www-form-urlencoded",
           "Referer": page, "Origin": re.match(r"https?://[^/]+", t["post"]).group(0),
           "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
           "Accept-Language": "en-US,en;q=0.9", "Cache-Control": "no-cache"}
    try:
        r = op.open(urllib.request.Request(t["post"], data=data, headers=hdr), timeout=30)
        final = r.geturl(); body = r.read(6000).decode("utf-8", "ignore"); code = r.status
    except urllib.error.HTTPError as e:
        return {"ok": False, "error": "HTTP %s %s" % (e.code, e.read(200).decode("utf-8", "ignore"))}
    except Exception as e:
        return {"ok": False, "error": str(e)[:140]}
    m = re.search(r"status=([a-z]+)", final)
    status = m.group(1) if m else ""
    ok = code < 400 and "status=error" not in final
    if t.get("type") == "token":
        low = body.lower()
        ok = (code < 400 and not any(w in low for w in ("error", "payment", "pay now", "captcha"))
              and not any(w in final.lower() for w in ("error", "login", "signin")))
    if t.get("type") == "rich":
        # 成功：跳 ?status=success，或进入 booking.php（已排队，凭邮箱可管理）
        ok = (status == "success" or "booking.php" in final
              or (ok and re.search(r"status=success|thank you|submitted successfully", body, re.I) is not None))
        if "booking.php" in final:
            status = "queued"
    return {"ok": bool(ok), "code": code, "final": final[:160], "status": status or None}

def main():
    dry = "--dry-run" in sys.argv
    targets = load("backlinks.json", [])
    state = load("backlinks_state.json", {})
    today = datetime.date.today().strftime("%Y-%m-%d")
    done = 0
    for t in targets:
        name = t["name"]
        st = state.get(name, {})
        if st.get("last_result", {}).get("ok") and st.get("last_date"):
            try:
                last = datetime.datetime.strptime(st["last_date"], "%Y-%m-%d").date()
                if (datetime.date.today() - last).days < int(t.get("cooldown_days", 3)):
                    continue
            except Exception:
                pass
        if dry:
            print("dry", name, t["post"]); continue
        res = submit(t)
        st.update({"last_date": today, "last_result": res})
        st["ok_count"] = st.get("ok_count", 0) + (1 if res.get("ok") else 0)
        st["try_count"] = st.get("try_count", 0) + 1
        state[name] = st
        done += 1
        print(name, res, flush=True)
    save("backlinks_state.json", state)
    # 每天固定推送一次核心 URL（IndexNow 覆盖 Bing/Yandex 等），目录站冷却日也有搜索推送动作
    if not dry:
        key = os.environ.get("INDEXNOW_KEY", "")
        cfgp = os.path.join(TOOLS, "indexnow.json")
        if not key and os.path.exists(cfgp):
            key = json.load(open(cfgp, encoding="utf-8")).get("key", "")
        if key:
            try:
                urls = [SITE["url"], SITE["url"] + "sitemap.xml", SITE["url"] + "product.html",
                        SITE["url"] + "product/hvdc-800-system.html", SITE["url"] + "product/high-power.html", SITE["url"] + "product/programmable.html", SITE["url"] + "product/hv-power.html"]
                data = json.dumps({"host": "hvdc.nhpwr.com", "key": key, "keyLocation": SITE["url"] + key + ".txt",
                                   "urlList": urls}).encode()
                req = urllib.request.Request("https://api.indexnow.org/indexnow", data=data,
                                             headers={"Content-Type": "application/json; charset=utf-8"})
                print("indexnow daily:", urllib.request.urlopen(req, timeout=20).status, flush=True)
            except Exception as e:
                print("indexnow daily fail:", e, flush=True)
        if done == 0:
            print("no directory due today (cooldown); indexnow push only", flush=True)
    if not dry and done and os.path.isdir(os.path.join(ROOT, ".git")):
        subprocess.call(["git", "add", "-A"], cwd=ROOT)
        subprocess.call(["git", "-c", "user.name=nh-bot", "-c", "user.email=bot@nhpwr.com", "commit", "-m", "backlinks %s" % today], cwd=ROOT)
        subprocess.call(["git", "push", "origin", "HEAD:main"], cwd=ROOT)

if __name__ == "__main__":
    main()
