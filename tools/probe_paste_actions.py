# -*- coding: utf-8 -*-
"""从 GitHub Actions runner 探测各粘贴/文件托管平台的匿名上传接口可用性。"""
import json, re, sys, requests
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0 Safari/537.36'
S = requests.Session(); S.headers.update({'User-Agent': UA})
TXT = 'nhpwr-probe 济南能华 https://hvdc.nhpwr.com/ https://hvdc.nhpwr.com/product.html\n高压直流电源 HVDC 选型参考资料。\n'
def P(u, **kw):
    kw.setdefault('timeout', 30)
    try: return S.post(u, **kw)
    except Exception as e: return e
def G(u, **kw):
    kw.setdefault('timeout', 30)
    try: return S.get(u, **kw)
    except Exception as e: return e
T = {
 'envs.sh': lambda: P('https://envs.sh', files={'file': ('a.txt', TXT.encode(), 'text/plain')}),
 'temp.sh': lambda: P('https://temp.sh/upload', files={'file': ('a.txt', TXT.encode(), 'text/plain')}),
 'paste.rs': lambda: P('https://paste.rs', data=TXT.encode()),
 'catbox.moe': lambda: P('https://catbox.moe/user/api.php', data={'reqtype': 'fileupload'}, files={'fileToUpload': ('a.txt', TXT.encode(), 'text/plain')}),
 'txt.t0.vc': lambda: P('https://txt.t0.vc', data={'txt': TXT}),
 'pastes.dev': lambda: S.put('https://api.pastes.dev/post', data=TXT.encode(), headers={'Content-Type': 'text/plain'}, timeout=30),
 'dpaste.com': lambda: P('https://dpaste.com/api/v2/', data={'content': TXT, 'syntax': 'text', 'expiry_days': 365}),
 'dpaste.org': lambda: P('https://dpaste.org/api/', data={'content': TXT, 'format': 'url'}),
 '0x0.st': lambda: P('https://0x0.st', files={'file': ('a.txt', TXT.encode(), 'text/plain')}),
 'x0.at': lambda: P('https://x0.at', files={'file': ('a.txt', TXT.encode(), 'text/plain')}),
 'ttm.sh': lambda: P('https://ttm.sh', files={'file': ('a.txt', TXT.encode(), 'text/plain')}),
 'oshi.at': lambda: P('https://oshi.at', files={'f': ('a.txt', TXT.encode(), 'text/plain')}),
 'uguu.se': lambda: P('https://uguu.se/upload?output=text', files={'files[]': ('a.txt', TXT.encode(), 'text/plain')}),
 'litterbox': lambda: P('https://litterbox.catbox.moe/resources/internals/api.php', data={'reqtype': 'fileupload', 'time': '72h'}, files={'fileToUpload': ('a.txt', TXT.encode(), 'text/plain')}),
 'tmpfiles.org': lambda: P('https://tmpfiles.org/api/v1/upload', files={'file': ('hvdc-probe.txt', TXT.encode(), 'text/plain')}),
 'bashupload.com': lambda: P('https://bashupload.com/a.txt', data=TXT.encode()),
 'transfer.sh': lambda: S.put('https://transfer.sh/a.txt', data=TXT.encode(), timeout=30),
 'file.io': lambda: P('https://file.io', files={'file': ('a.txt', TXT.encode(), 'text/plain')}),
 'paste.c-net.org': lambda: P('https://paste.c-net.org/', data=TXT.encode()),
 'sprunge.us': lambda: P('https://sprunge.us', data={'sprunge': TXT}),
 'ix.io': lambda: P('https://ix.io', data={'f:1': TXT}),
 'shrib.com': lambda: P('https://shrib.com/note', data=TXT.encode()),
 'hastebin.com': lambda: P('https://hastebin.com/documents', data=TXT.encode()),
 'glanote.com': lambda: G('https://glanote.com'),
 'rentry.co': lambda: G('https://rentry.co'),
 'texbin.xyz': lambda: G('https://texbin.xyz'),
 'paste.myst.rs': lambda: P('https://paste.myst.rs/api/v2/paste', json={'text': TXT}),
 'bin.kotur.org': lambda: G('https://bin.kotur.org'),
 'envs.sh-2': lambda: G('https://envs.sh'),
}
for name, fn in T.items():
    r = fn()
    if isinstance(r, Exception):
        print(f'{name} | EXC | {repr(r)[:110]}', flush=True); continue
    print(f'{name} | {r.status_code} | {r.text[:120]!r} | {r.headers.get("content-type","")[:30]}', flush=True)
