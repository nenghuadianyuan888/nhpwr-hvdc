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
    "name": "Nenghua HVDC Power",
    "title": "Nenghua Data Center HVDC Power",
    "desc": "Jinan Nenghua manufactures data center HVDC power systems (240V/336V), DC-AC inverters and DC-DC converters for hyperscale, colocation and edge data centers, supplying HVDC rectifier modules, Panama power, DC distribution cabinets and monitoring.",
    "full_description": (
        "Jinan Nenghua Electromechanical Equipment Co., Ltd. is a factory-direct manufacturer of data center power equipment in Jinan, China. "
        "The product range covers 240V and 336V HVDC power systems (300kW to 2.4MW), hot-swap rectifier modules from 10kW to 40kW with 96.5-97.5% efficiency, "
        "Panama power (10kV AC direct to 240V/336V DC), DC distribution cabinets, insulation monitoring, DC-AC inverters that turn a 240V/336V DC bus into 220V/380V AC for existing loads, "
        "and DC-DC converters stepping 240V/336V down to 48V, 24V or 12V. Systems are built around YD/T 2378-2020, YD/T 3089-2016 and GB/T 38833 with module-level N+1 redundancy. "
        "Typical use is replacing double-conversion UPS in data centers to raise system efficiency to 95-97% and cut footprint by about 30%."),
    "features": "\n".join([
        "240V/336V HVDC rectifier systems from 300kW to 2.4MW with N+1 module redundancy",
        "Hot-swap rectifier modules of 10-40kW with 96.5-97.5% efficiency",
        "DC-AC inverters converting 240V/336V DC bus to 220V/380V AC for legacy AC loads",
        "DC-DC converters from 240V/336V to 48V, 24V and 12V for telecom and racks",
        "Panama power (10kV AC direct to 240V/336V DC) and DC distribution cabinets",
    ]),
    "audience": "Data center owners, colocation operators, telecom power engineers and EPC contractors planning 240V/336V HVDC systems or UPS retrofit projects.",
    "use_case": "A colocation operator replacing a double-conversion UPS with a 240V HVDC system uses our rectifier cabinets and DC distribution to cut conversion losses and footprint, then adds DC-AC inverters so existing AC loads keep running.",
    "differentiator": "Factory-direct manufacturer in Jinan with in-house engineering, OEM/ODM support and free selection calculation for capacity, DC bus voltage and battery backup time.",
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
    if t.get("type") == "rich":
        for hid in ("csrf_token", "form_started_at", "form_origin"):
            m = re.search(r'name="%s"[^>]*value="([^"]*)"' % hid, html)
            if m:
                post[hid] = m.group(1)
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
        if st.get("last_date") == today and st.get("last_result", {}).get("ok"):
            continue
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
    if not dry and done and os.path.isdir(os.path.join(ROOT, ".git")):
        subprocess.call(["git", "add", "-A"], cwd=ROOT)
        subprocess.call(["git", "-c", "user.name=nh-bot", "-c", "user.email=bot@nhpwr.com", "commit", "-m", "backlinks %s" % today], cwd=ROOT)
        subprocess.call(["git", "push", "origin", "HEAD:main"], cwd=ROOT)

if __name__ == "__main__":
    main()
