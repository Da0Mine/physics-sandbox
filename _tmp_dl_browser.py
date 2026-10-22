# -*- coding: utf-8 -*-
"""临时：用 Playwright/Chromium **浏览器网络栈**取一条录屏 JSON，验证这条路是否比 curl 稳。

背景（2026-10-11 实测）：`sandbox-bug-api.pages.dev/item/<id>` 每次回 200，
但 body 的 transfer 会**随机中途卡死**（同一条 849245 B 分别只收到 186049 / 80068 /
147732 / 543 B），吞吐在 3 KB/s ↔ 96 KB/s 之间跳；curl 侧重试 12 次都没成。
而浏览器栈在本项目里拉过 1.5 MB 的线上页并做到逐字节比对 ⇒ 值得一试。

用法：python _tmp_dl_browser.py <完整id> [--proxy]
"""
import io, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
K = "1c7de3af43df0615f9ee8a95c3c7467493762ce75b07d0dc"

fid = sys.argv[1]
use_proxy = "--proxy" in sys.argv
URL = "https://sandbox-bug-api.pages.dev/item/%s?k=%s" % (fid, K)

from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    kw = {"proxy": {"server": "http://127.0.0.1:7890"}} if use_proxy else {}
    br = p.chromium.launch(**kw)
    pg = br.new_page()
    try:
        resp = pg.goto(URL, wait_until="domcontentloaded", timeout=180000)
        print("HTTP =", resp.status if resp else None)
        txt = pg.evaluate("() => document.body ? document.body.innerText : ''")
    except Exception as ex:
        print("GOTO_FAIL: %s" % str(ex)[:300])
        try: br.close()
        except Exception: pass
        sys.exit(2)

    print("取到字符数 = %d" % len(txt))
    try:
        d = json.loads(txt)
        fr = ((d.get("rec") or {}).get("frames")) or []
        print("JSON_OK: True  帧数 = %d  desc = %s" % (len(fr), str(d.get("desc"))[:60]))
        out = os.path.join(HERE, "_tmp_browser_dl.json")
        io.open(out, "w", encoding="utf-8", newline="\n").write(txt)
        print("落盘 ->", os.path.basename(out))
    except Exception as ex:
        print("JSON_OK: False  %s" % str(ex)[:200])
        print("前 120 字符:", txt[:120])
    try: br.close()
    except Exception: pass
