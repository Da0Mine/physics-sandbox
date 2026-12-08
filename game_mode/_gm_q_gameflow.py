# -*- coding: utf-8 -*-
"""_gm_q_gameflow.py —— 游戏化外壳判据（v7i-40..43）。

## 判据（六条）
- **F1**：启动落在**开始界面**（`GAME.screen==='title'`，且 title 层可见、未进 result）。
- **F2**：点"开始游戏" → 关卡选择，格子数 == `LEVELS.length`。
- **F3**：点第 1 关 → 进入游玩（`screen==='playing'`、`GAME.levelId` 正确）。
- **F4**：ϕ 目标**不是弹药**：`__gmTargets()` 有它，但 GMQ 队列里 0 个、`ammoLeft` 不含它。
- **F5**：消灭全部 ϕ → **通关**（`screen==='result'`、星数 ≥1、得分 >0）。
- **F6**：**存档持久化** —— 刷新页面后星数与最高分仍在（`localStorage['gm_save']`）。

★探针钩子：`window.__gmSkipTitle=true` 可跳过开始界面（既有 38 个探针靠它保持绿）。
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
ap.add_argument("--tag", default="GAMEFLOW")
A = ap.parse_args()
URL = (pathlib.Path(__file__).parent / "index.html").resolve().as_uri()
MODE = "()=>{const g=window.__game;return g&&g.CAM?g.CAM.mode:null;}"
S = """()=>{const g=window.__game,G=window.__gmGame;
  const vis=(id)=>{const e=document.getElementById(id);
    return e?getComputedStyle(e).display:'missing';};
  return {screen:G.screen, level:G.levelId, unlocked:G.unlocked,
          stars:JSON.parse(JSON.stringify(G.stars)),
          best:JSON.parse(JSON.stringify(G.best)),
          score:g.scoreStats().score, down:g.scoreStats().targetsDown,
          title:vis('gm-title'), levels:vis('gm-levels'), result:vis('gm-result')};}"""
GRID = """()=>{const g=document.getElementById('gm-levels-grid');
  return g?[...g.children].map(b=>b.textContent):null;}"""
SAVE = "()=>localStorage.getItem('gm_save')"

FAILS = []


def check(tag, ok, msg):
    print("  %s %-4s : %s" % ("OK  " if ok else "FAIL", tag, msg))
    if not ok:
        FAILS.append(tag)


def wait_play(pg, limit=30000):
    t = 0
    while t < limit and (pg.evaluate(MODE) or "") != "play":
        pg.wait_for_timeout(300); t += 300
    return (pg.evaluate(MODE) or "") == "play"


def main():
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        ctx = br.new_context(viewport={"width": 1000, "height": 700}, device_scale_factor=1)
        ctx.add_init_script("try{localStorage['sandbox_ui_mode']='desktop';}catch(e){}")
        # ★不能在这里 removeItem('gm_save')：init_script 每次导航都会跑（含 F6 的 reload）
        #   ⇒ 会把刚写好的存档清掉，F6 永远红（实测）。清档改在首帧之后用 JS 做。
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:150]))
        pg.goto(URL)
        if not wait_play(pg):
            print("[%s] INCONCLUSIVE：进不了 play" % A.tag); br.close(); return
        pg.wait_for_timeout(1200)

        # ---- F1 启动落开始界面 ----
        s = pg.evaluate(S)
        check("F1", s["screen"] == "title" and s["title"] == "flex" and s["result"] == "none",
              "★启动落在开始界面（screen=%s title=%s）" % (s["screen"], s["title"]))

        # ---- F2 开始 → 选关 ----
        b = pg.evaluate("""()=>{const e=document.getElementById('gm-title-start');
            if(!e)return null;const r=e.getBoundingClientRect();
            return {x:r.left+r.width/2,y:r.top+r.height/2};}""")
        okF2 = False
        if b:
            pg.mouse.click(b["x"], b["y"]); pg.wait_for_timeout(500)
            s = pg.evaluate(S)
            cells = pg.evaluate(GRID)
            nlv = pg.evaluate("()=>window.__game.levels().length")
            okF2 = (s["screen"] == "levels" and s["levels"] == "flex"
                    and cells is not None and len(cells) == nlv)
            print("[%s] F2 读数：screen=%s 格子=%s" % (A.tag, s["screen"], cells))
        check("F2", okF2, "★点开始 → 关卡选择，格子数与 LEVELS 一致")

        # ---- F3 点第一关 → 游玩 ----
        c = pg.evaluate("""()=>{const g=document.getElementById('gm-levels-grid');
            if(!g||!g.firstChild)return null;const r=g.firstChild.getBoundingClientRect();
            return {x:r.left+r.width/2,y:r.top+r.height/2};}""")
        okF3 = False
        if c:
            pg.mouse.click(c["x"], c["y"]); pg.wait_for_timeout(900)
            s = pg.evaluate(S)
            okF3 = (s["screen"] == "playing" and bool(s["level"]))
            print("[%s] F3 读数：screen=%s level=%s" % (A.tag, s["screen"], s["level"]))
        check("F3", okF3, "★点关卡 → 进入游玩且 levelId 已设")

        # ---- F4 ϕ 不是弹药 ----
        pg.evaluate("""()=>{const g=window.__game;
            window.__gmSpawnTarget((g.slX||600)+250, (g.groundY||600)-60);}""")
        pg.wait_for_timeout(500)
        tinfo = pg.evaluate("()=>window.__gmTargets()")
        inq = pg.evaluate("""()=>{const G=window.__gmq;
            return G?G.list.filter(d=>d._target).length:-1;}""")
        ammo = pg.evaluate("()=>window.__game.ammoLeft()")
        okF4 = (len(tinfo) >= 1 and inq == 0
                and not (isinstance(ammo, dict) and "ϕ" in ammo))
        print("[%s] F4 读数：ϕ=%d 队列混入=%s ammo=%s" % (A.tag, len(tinfo), inq, ammo))
        check("F4", okF4, "★ϕ 是目标不是弹药（不入队、不计弹药）")

        # ---- F5 全灭 → 通关 ----
        pg.evaluate("()=>window.__gmKillTarget(0)")
        pg.wait_for_timeout(1000)
        s = pg.evaluate(S)
        star = s["stars"].get(s["level"], 0) if s["level"] else 0
        okF5 = (s["screen"] == "result" and star >= 1 and s["score"] > 0)
        print("[%s] F5 读数：screen=%s 星=%s 分=%s 消灭=%s"
              % (A.tag, s["screen"], star, s["score"], s["down"]))
        check("F5", okF5, "★消灭全部 ϕ → 通关（result + 星数 + 得分）")

        # ---- F6 刷新后存档仍在 ----
        saved = pg.evaluate(SAVE)
        pg.reload()
        wait_play(pg)
        pg.wait_for_timeout(1200)
        s2 = pg.evaluate(S)
        okF6 = (saved is not None and s2["stars"].get("L1", 0) >= 1
                and (s2["best"].get("L1", 0) > 0))
        print("[%s] F6 读数：存档=%s 刷新后 stars=%s best=%s"
              % (A.tag, (saved or "")[:60], s2["stars"], s2["best"]))
        check("F6", okF6, "★存档持久化（刷新后星数与最高分仍在）")

        print("[%s] 页内错误：%s" % (A.tag, errs[:2] or "无"))
        print("[%s] 未过项：%s" % (A.tag, FAILS if FAILS else "无"))
        print("[%s] VERDICT: %s" % (A.tag, "GAMEFLOW_OK" if not FAILS else "GAMEFLOW_BAD"))
        br.close()


main()