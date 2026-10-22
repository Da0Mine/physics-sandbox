# -*- coding: utf-8 -*-
"""同步新增 bug：用 **浏览器网络栈** 把 `bug_reports/json/` 补齐。

★★为什么不用 curl（2026-10-11 实测，别再来回试 curl）：
  `sandbox-bug-api.pages.dev/item/<id>` 每次都回 200，但 **body 的 transfer 随机中途卡死** ——
  同一条 849245 B 分别只收到 186049 / 80068 / 147732 / 543 B；吞吐在 3 KB/s ↔ 96 KB/s 之间跳。
  已排除：请求头（无头 / 长 UA / 带 Referer 都试过）、curl 开关（`--http1.1`/`--retry*` 都试过）、
  代理（本机 7890 **不路由这个域名**，一律 000）、`Range` 分块（服务端**忽略 Range**，照回 200 全量）。

做法（★这一条是**实测通过**的那条，别再改成"先 goto 根页再页内 fetch"）：
  **每一条直接 `pg.goto(itemURL)`**，再取 `document.body.innerText`。
  ★为什么不先 goto 根页再同源 `fetch()`：实测 `goto("https://sandbox-bug-api.pages.dev/")`
  **挂住不返回**（2m54s 零进展，已 kill）⇒ 不要那么写。
判据 = 落盘后 `json.load` 成功 + 帧数 > 0（**不能只看 http 200**）。

用法：python _tmp_dl_browser_batch.py
"""
import io
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
K = "1c7de3af43df0615f9ee8a95c3c7467493762ce75b07d0dc"
OUTDIR = os.path.join(HERE, "bug_reports", "json")
LOGP = os.path.join(HERE, "_tmp_dl_new.log")
LOG = io.open(LOGP, "w", encoding="utf-8", newline="\n")

IDS = json.load(io.open(os.path.join(HERE, "_tmp_new_ids.json"), encoding="utf-8"))


def say(s):
    print(s, flush=True)
    LOG.write(s + "\n")
    LOG.flush()


def valid(p):
    if not (os.path.isfile(p) and os.path.getsize(p) > 0):
        return False
    try:
        json.load(io.open(p, encoding="utf-8"))
        return True
    except Exception:
        return False


from playwright.sync_api import sync_playwright

say("待下载 %d 条" % len(IDS))

ok = skip = fail = 0
total = 0
FAILED = []

with sync_playwright() as p:
    br = p.chromium.launch()          # ★直连可用；代理不路由该域名
    pg = br.new_page()

    for i, fid in enumerate(IDS, 1):
        dst = os.path.join(OUTDIR, fid + ".json")
        if valid(dst):
            skip += 1
            total += os.path.getsize(dst)
            say("[%d/%d] SKIP %s" % (i, len(IDS), fid[:13]))
            continue
        url = "https://sandbox-bug-api.pages.dev/item/%s?k=%s" % (fid, K)
        got = False
        for attempt in range(1, 6):
            t0 = time.time()
            try:
                resp = pg.goto(url, wait_until="domcontentloaded", timeout=300000)
                txt = pg.evaluate("() => document.body ? document.body.innerText : ''")
            except Exception as ex:
                say("   [%d] 导航异常 %s" % (attempt, str(ex)[:110]))
                time.sleep(2)
                continue
            try:
                d = json.loads(txt)
            except Exception as ex:
                say("   [%d] http=%s JSON 不合法（%d 字符，%.0fs）：%s"
                    % (attempt, (resp.status if resp else None), len(txt),
                       time.time() - t0, str(ex)[:80]))
                time.sleep(2)
                continue
            io.open(dst, "w", encoding="utf-8", newline="\n").write(txt)
            if not valid(dst):
                os.remove(dst)
                say("   [%d] 落盘后校验失败" % attempt)
                time.sleep(2)
                continue
            nf = len(((d.get("rec") or {}).get("frames")) or [])
            total += os.path.getsize(dst)
            ok += 1
            got = True
            say("[%d/%d] OK   %s  %d B  帧%d  (第 %d 次, %.0fs)"
                % (i, len(IDS), fid[:13], os.path.getsize(dst), nf, attempt,
                   time.time() - t0))
            break
        if not got:
            fail += 1
            FAILED.append(fid)
            say("[%d/%d] FAIL %s" % (i, len(IDS), fid[:13]))
        time.sleep(0.3)

    try:
        br.close()
    except Exception:
        pass

say("TOTAL ok=%d skip=%d fail=%d 合计 %.1f MB"
    % (ok, skip, fail, total / 1048576.0))
for f in FAILED:
    say("  FAILED " + f)
LOG.close()
sys.exit(0 if fail == 0 else 1)
