# -*- coding: utf-8 -*-
"""只读查证两件事（用真实浏览器，因为本机 curl 对 github.com/CDN 直连被挡）：
  1. GitHub Actions 的官方触发器清单里**有没有 `fork`**（决定「fork 通知」能否全在 GitHub 内闭环）
  2. 仓库有没有现成的 Atom feed 可用于 fork（`/forks.atom`），以及 star 的 `/watchers.atom`
"""
import re
import sys
from playwright.sync_api import sync_playwright

DOC = "https://docs.github.com/en/actions/reference/events-that-trigger-workflows"
FEEDS = [
    "https://github.com/Da0Mine/physics-sandbox/forks.atom",
    "https://github.com/Da0Mine/physics-sandbox/forks",
    "https://github.com/Da0Mine/physics-sandbox/watchers.atom",
    "https://github.com/Da0Mine/physics-sandbox/commits/main.atom",
]

with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(viewport={"width": 1400, "height": 900})
    pg = ctx.new_page()

    print("=== [1] Actions 触发器文档 ===")
    try:
        r = pg.goto(DOC, wait_until="domcontentloaded", timeout=90000)
        print("  HTTP = %s" % (r.status if r else None))
        pg.wait_for_timeout(2500)
        txt = pg.evaluate("()=>document.body.innerText")
        print("  正文字符数 = %d" % len(txt))
        # 事件标题形如 "\nfork\n" 或 "on.fork"；用行扫描 + 已知事件词表做交叉
        lines = [ln.strip().lower() for ln in txt.splitlines()]
        lines = [ln for ln in lines if ln]
        want = ["fork", "watch", "issues", "issue_comment", "pull_request", "push",
                "schedule", "release", "discussion", "create", "delete", "public",
                "gollum", "workflow_dispatch", "repository_dispatch"]
        found = [w for w in want if w in lines]
        print("  文档正文中出现的事件行 = %s" % found)
        print("  ★含 fork : %s" % ("fork" in found))
        idx = [i for i, ln in enumerate(lines) if ln == "fork"]
        for i in idx[:3]:
            print("  fork 上下文: %s" % " | ".join(lines[max(0, i - 1):i + 4])[:200])
    except Exception as ex:
        print("  DOC_FAIL: %s" % ex)

    print("\n=== [2] Atom feed 探测 ===")
    for u in FEEDS:
        try:
            rr = pg.request.get(u, timeout=60000)
            ct = rr.headers.get("content-type", "")
            body = rr.text()[:120].replace("\n", " ")
            print("  %-62s -> %s  ct=%s  len>=%d" % (u.replace("https://github.com", ""), rr.status, ct, len(rr.text())))
            if "atom" in ct or body.lstrip().startswith("<?xml"):
                print("      ↑ 是 XML/Atom，正文头: %s" % body[:100])
        except Exception as ex:
            print("  %-62s -> ERR %s" % (u.replace("https://github.com", ""), str(ex)[:70]))

    br.close()
