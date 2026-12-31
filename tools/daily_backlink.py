# -*- coding: utf-8 -*-
"""每日自动外链：向 tools/backlinks.json 中的免登录目录站提交站点信息。
用法: python3 tools/daily_backlink.py [--dry-run]
记录每次提交状态到 tools/backlinks_state.json；失败的不会中断流程，次日自动重试。
"""
import os, sys, json, datetime, urllib.request, urllib.parse, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, "tools")
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"

SITE = {
    "title": "数据中心HVDC高压直流电源_数据中心逆变电源_DC-DC电源厂家-济南能华",
    "url": "https://hvdc.nhpwr.com/",
    "desc": "济南能华专注数据中心HVDC高压直流电源、数据中心逆变电源、数据中心DC-DC电源，提供240V/336V直流供电系统、整流模块、直流配电与逆变、DC-DC产品。",
    "email": "18766446695@163.com",
    "tags": "HVDC,data center power,inverter,DC-DC,power supply",
}

def load(n, d=None):
    p = os.path.join(TOOLS, n)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else d

def save(n, o):
    json.dump(o, open(os.path.join(TOOLS, n), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

def submit(t, dry):
    method = t.get("method", "POST").upper()
    fields = {}
    for k, v in t.get("fields", {}).items():
        fields[k] = SITE.get(v[1:], v) if isinstance(v, str) and v.startswith("$") else v
    url = t["url"]
    try:
        if method == "GET":
            q = urllib.parse.urlencode({**fields, "url": SITE["url"]})
            req = urllib.request.Request(url + ("&" if "?" in url else "?") + q, headers={"User-Agent": UA})
            r = urllib.request.urlopen(req, timeout=25); code = r.status
        else:
            data = json.dumps(fields).encode() if t.get("json") else urllib.parse.urlencode(fields).encode()
            h = {"User-Agent": UA, "Content-Type": "application/json" if t.get("json") else "application/x-www-form-urlencoded"}
            r = urllib.request.urlopen(urllib.request.Request(url, data=data, headers=h), timeout=25); code = r.status
        return {"ok": 200 <= code < 400, "code": code}
    except Exception as e:
        return {"ok": False, "error": str(e)[:160]}

def main():
    dry = "--dry-run" in sys.argv
    targets = load("backlinks.json", [])
    state = load("backlinks_state.json", {})
    today = datetime.date.today().strftime("%Y-%m-%d")
    done = 0
    for t in targets:
        name = t["name"]
        st = state.get(name, {})
        if st.get("last_date") == today:
            continue
        if dry:
            print("dry", name, t["url"]); continue
        res = submit(t, dry)
        st.update({"last_date": today, "last_result": res})
        st["ok_count"] = st.get("ok_count", 0) + (1 if res.get("ok") else 0)
        st["try_count"] = st.get("try_count", 0) + 1
        state[name] = st
        done += 1
        print(name, res)
    save("backlinks_state.json", state)
    # Bing sitemap ping
    try:
        urllib.request.urlopen("https://www.bing.com/ping?sitemap=https://hvdc.nhpwr.com/sitemap.xml", timeout=20)
    except Exception as e:
        print("bing ping:", e)
    if not dry and done and os.path.isdir(os.path.join(ROOT, ".git")):
        subprocess.call(["git", "add", "-A"], cwd=ROOT)
        subprocess.call(["git", "-c", "user.name=nh-bot", "-c", "user.email=bot@nhpwr.com", "commit", "-m", f"backlinks {today}"], cwd=ROOT)
        subprocess.call(["git", "push"], cwd=ROOT)

if __name__ == "__main__":
    main()
