# -*- coding: utf-8 -*-
"""_gm_q_sfx.py —— v7i-33：用户要求**删除全部音效**，本判据改为**反向断言**。

## 判据（三条）
- **N1**：`window.__sfx.files` 必须为**空**（音效表清空）。
- **N2**：页面**没有**任何 `<audio>` 在播放（`__sfx.loops()` 全空 / 无正在播的循环）。
- **N3**：`smash`/`launch` 等名字调用后**计数不增**（`sfxPlay` 全部空转）。
"""
import argparse
import pathlib
import sys

from playwright.sync_api import sync_playwright

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ap = argparse.ArgumentParser()
ap.add_argument("--tag", default="NOSFX")
A = ap.parse_args()
URL = (pathlib.Path(__file__).parent / "index.html").resolve().as_uri()
MODE = "()=>{const g=window.__game;return g&&g.CAM?g.CAM.mode:null;}"

FAILS = []


def check(tag, ok, msg):
    print("  %s %-4s : %s" % ("OK  " if ok else "FAIL", tag, msg))
    if not ok:
        FAILS.append(tag)


def main():
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        ctx = br.new_context(viewport={"width": 1200, "height": 760}, device_scale_factor=1)
        ctx.add_init_script("try{localStorage['sandbox_ui_mode']='desktop';window.__gmSkipTitle=true;}catch(e){}")
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:120]))
        pg.goto(URL)
        t = 0
        while t < 30000 and (pg.evaluate(MODE) or "") != "play":
            pg.wait_for_timeout(300); t += 300
        if (pg.evaluate(MODE) or "") != "play":
            print("[%s] INCONCLUSIVE：进不了 play" % A.tag); br.close(); return
        pg.wait_for_timeout(1200)

        files = pg.evaluate("()=>window.__sfx?Object.keys(window.__sfx.files):null")
        check("N1", files == [], "★音效表为空（实际 %s）" % files)

        playing = pg.evaluate("""()=>{const els=[...document.querySelectorAll('audio')];
            return els.filter(a=>!a.paused).length;}""")
        check("N2", playing == 0, "★页面没有正在播放的 <audio>（实际 %d）" % playing)

        before = pg.evaluate("()=>window.__sfx.count()")
        for nm in ("smash", "launch", "hit", "land", "click"):
            pg.evaluate("(n)=>window.__sfx.play(n)", nm)
        after = pg.evaluate("()=>window.__sfx.count()")
        check("N3", before == after, "★调用音效名后计数不增（%s → %s）" % (before, after))

        print("[%s] 页内错误：%s" % (A.tag, errs[:2] or "无"))
        print("[%s] 未过项：%s" % (A.tag, FAILS if FAILS else "无"))
        print("[%s] VERDICT: %s" % (A.tag, "NOSFX_OK" if not FAILS else "NOSFX_BAD"))
        br.close()


main()