# -*- coding: utf-8 -*-
"""_tmp_range3.py —— scratch：需求⑱ 的**标定/验收**量具。

用户原话（2026-10-09）：
> 「这个蓄力时那个弹弓要有绷紧的极限，拉到一定状态就拉不动了，并且**拉到极限时的发射
>   状态应该能直接打到覆盖到建筑物视角时的最右边的边界处**」

口径：
  · 「拉到极限」= `sl.pull` 顶格在 `MAX_PULL`；
  · 「建筑物视角的最右边界」= `towerAnchorX() + W/2`（产品现算，不写死 2370）；
  · 「打到」= **第一落地点**（首次 `gy ≥ groundY − P.m.bot` 的 `gx`），不含落地后的滑行。

夹具：**清塔**（只测弹道本身；有塔会被撞碎/弹回，读不到落点）。
自变量：**出射仰角**（由拉开方向决定：拉点方向 = (−cosθ, +sinθ) ⇒ 出射 = (+cosθ, −sinθ)）。

用法：D:/python3.12.1/python.exe _tmp_range3.py [--angs 10,15,20,25,30,45] [--url ...]
"""
import argparse
import math
import pathlib
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument("--url", default=None)
ap.add_argument("--angs", default="10,15,20,25,27,30,36,45")
ap.add_argument("--pull", type=float, default=400.0, help="指针拉开量（>MAX_PULL ⇒ 顶格）")
ap.add_argument("--slot", type=int, default=0)
A = ap.parse_args()
URL = A.url or pathlib.Path("index.html").resolve().as_uri()

SAMPLER = """()=>{ window.__R3=[];
  if(window.__R3I)return 'reset';
  window.__R3I=1;
  const g=window.__game;
  const loop=()=>{ try{
      const P=(g.shots||[])[0];
      window.__R3.push({x:P?+P.gx.toFixed(2):null, y:P?+P.gy.toFixed(2):null,
        v:P?+Math.hypot(P.gvx||0,P.gvy||0).toFixed(1):null,
        chg:P?!!P._charge:null,
        gbot:(P&&P.m&&P.m.bot!=null&&isFinite(P.m.bot))?P.m.bot:17,
        gy0:window.groundY, n:(g.shots||[]).length});
    }catch(e){ window.__R3.push({err:String(e)}); }
    requestAnimationFrame(loop); };
  requestAnimationFrame(loop); return 'ok';}"""

SLOT_JS = """(i)=>{const b=document.getElementById('gmitems');
  if(!b||!b.children[i])return null;
  const q=b.children[i].getBoundingClientRect();
  return {x:q.left+q.width/2,y:q.top+q.height/2};}"""


def wait_play(pg, ms=25000):
    t = 0
    while t < ms:
        pg.wait_for_timeout(200); t += 200
        if pg.evaluate("()=>window.__game&&__game.CAM.mode") == "play":
            return True
    return False


def run(pg, ang):
    pg.goto(URL)
    if not wait_play(pg):
        return None
    pg.wait_for_timeout(500)
    pg.evaluate("()=>{try{window.__game.clearTower();}catch(e){}}")
    pg.wait_for_timeout(280)
    c = pg.evaluate("()=>({rx:__game.sl.rx,ry:__game.sl.ry,camx:__game.CAM.x,W:W,"
                    "ta:__game.towerAnchorX(),maxp:__game.MAX_PULL,k:__game.LAUNCH_K})")
    SX, SY = c["rx"] - c["camx"], c["ry"]
    s = pg.evaluate(SLOT_JS, A.slot)
    pg.mouse.move(s["x"], s["y"]); pg.wait_for_timeout(60)
    pg.mouse.down(); pg.wait_for_timeout(80)
    pg.mouse.move(SX, SY, steps=15); pg.wait_for_timeout(320)
    th = math.radians(ang)
    tx = SX - math.cos(th) * A.pull
    ty = SY + math.sin(th) * A.pull
    for i in range(1, 13):
        pg.mouse.move(SX + (tx - SX) * i / 12.0, SY + (ty - SY) * i / 12.0)
        pg.wait_for_timeout(16)
    pg.wait_for_timeout(240)
    pull = pg.evaluate("()=>+__game.sl.pull.toFixed(2)")
    pg.evaluate(SAMPLER)
    pg.wait_for_timeout(60)
    pg.mouse.up()
    pg.wait_for_timeout(4200)
    rec = [r for r in pg.evaluate("()=>window.__R3||[]") if r.get("x") is not None]
    if not rec:
        return {"err": "没采到", "pull": pull}
    gbot = rec[0]["gbot"] if rec[0]["gbot"] < 60 else 17
    line = rec[0]["gy0"] - gbot
    land = None
    for f in rec:
        if f["y"] >= line:
            land = f
            break
    peak = min(f["y"] for f in rec)
    # ★更本质的口径：**弹丸越过右边界 x1 那一刻的高度**（y 是否仍严格在线之上 ⇒ 还在空中）。
    #   它不依赖"落地帧怎么找"，只问"能不能打到那儿" —— 正是用户那句"能直接打到最右边边界处"。
    x1 = c["ta"] + c["W"] / 2.0
    cross = None
    for f in rec:
        if f["x"] >= x1:
            cross = f
            break
    ys = [f["y"] for f in rec]
    return {"pull": pull, "land": land, "line": line, "maxp": c["maxp"], "k": c["k"],
            "x1": c["ta"] + c["W"] / 2.0, "peak": peak, "n": len(rec),
            "gx0": rec[0]["x"], "gy0": rec[0]["y"], "gbot": rec[0]["gbot"],
            "ymin": min(ys), "ymax": max(ys), "yend": ys[-1],
            "maxx": max(f["x"] for f in rec),
            "cross": cross,
            "land_idx": (rec.index(land) if land else None)}


def main():
    print("URL:", URL)
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        ctx = br.new_context(viewport={"width": 1400, "height": 900}, device_scale_factor=1)
        ctx.add_init_script("try{localStorage['sandbox_ui_mode']='desktop';}catch(e){}")
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        print()
        print("  仰角   pull   首帧(x,y)          第一落点 x   右边界 x1   差值      峰高 y   飞行帧")
        angs = [float(x) for x in A.angs.split(",")]
        rows = []
        for ang in angs:
            r = run(pg, ang)
            if not r or r.get("err"):
                print("  %4.0f°  ERR %s" % (ang, (r or {}).get("err")))
                continue
            rows.append((ang, r))
            if r["land"]:
                print("  %4.0f°  %6.1f  (%7.1f,%7.1f)  %9.1f  %9.1f  %+8.1f  %7.1f  %d"
                      % (ang, r["pull"], r["gx0"], r["gy0"], r["land"]["x"], r["x1"],
                         r["land"]["x"] - r["x1"], r["peak"], r["n"]))
                print("        诊断：落地线=%.1f（gbot=%s）｜ 落地帧序=%s ｜ y∈[%.1f,%.1f] 末帧y=%.1f"
                      % (r["line"], r["gbot"], r["land_idx"], r["ymin"], r["ymax"], r["yend"]))
                cr = r.get("cross")
                print("        ★越过右边界那一刻：%s"
                      % (("x=%.1f y=%.1f（线 %.1f ⇒ %s）"
                          % (cr["x"], cr["y"], r["line"],
                             "仍在空中 ✓" if cr["y"] < r["line"] - 1 else "★已落地"))
                         if cr else "★全程没到 x1"))
            else:
                print("  %4.0f°  %6.1f  (%7.1f,%7.1f)  ★没落地  x1=%.1f  maxx=%.1f"
                      % (ang, r["pull"], r["gx0"], r["gy0"], r["x1"], r["maxx"]))
        if rows:
            x1 = rows[0][1]["x1"]
            ok = [a for (a, r) in rows if r["land"] and r["land"]["x"] >= x1]
            print()
            print("  ⇒ 右边界 x1 = %.1f ｜ MAX_PULL = %s ｜ LAUNCH_K = %s"
                  % (x1, rows[0][1]["maxp"], rows[0][1]["k"]))
            print("  ⇒ 满拉能覆盖 x1 的仰角 = %s" % (sorted(ok) or "★无"))
            print("  ⇒ 覆盖区间 = [%s, %s]"
                  % (min(ok) if ok else "-", max(ok) if ok else "-"))
        print()
        print("pageerrors:", errs[:3] if errs else "无")
        br.close()


main()
