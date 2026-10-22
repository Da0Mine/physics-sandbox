# -*- coding: utf-8 -*-
"""_tmp_range2.py —— scratch：**塔在场**时满拉那一发的逐帧轨迹（弄清它到底停在哪、为什么）。"""
import pathlib
from playwright.sync_api import sync_playwright

URL = pathlib.Path("index.html").resolve().as_uri()

SAMPLER = """()=>{ window.__T=[];
  if(window.__TI)return 'reset';
  window.__TI=1;
  const g=window.__game;
  const loop=()=>{ try{
      const P=(g.shots||[])[0];
      window.__T.push({t:Math.round(performance.now()),
        x:P?+P.gx.toFixed(1):null, y:P?+P.gy.toFixed(1):null,
        v:P?+Math.hypot(P.gvx||0,P.gvy||0).toFixed(1):null,
        rest:P?!!P._rest:null, dead:P?!!P.dead:null,
        nFrag:bodies.filter(b=>b&&!b.dead&&b._fragile).length,
        doomed:bodies.filter(b=>b&&b._doomed).length,
        boxes:g.stats?g.stats.smashed:null});
    }catch(e){ window.__T.push({err:String(e)}); }
    requestAnimationFrame(loop); };
  requestAnimationFrame(loop); return 'ok';}"""


def wait_play(pg, ms=25000):
    t = 0
    while t < ms:
        pg.wait_for_timeout(200); t += 200
        if pg.evaluate("()=>__game.CAM.mode") == "play":
            return True
    return False


def go(pg, pull, tower=True):
    c = pg.evaluate("()=>({rx:__game.sl.rx,ry:__game.sl.ry,camx:__game.CAM.x,W:W,groundY:groundY})")
    SX, SY = c["rx"] - c["camx"], c["ry"]
    if not tower:
        pg.evaluate("()=>{window.__game.clearTower();}")
        pg.wait_for_timeout(250)
    s = pg.evaluate("""()=>{const b=document.getElementById('gmitems').children[0];
        const q=b.getBoundingClientRect();return {x:q.left+q.width/2,y:q.top+q.height/2};}""")
    pg.mouse.move(s["x"], s["y"]); pg.wait_for_timeout(50)
    pg.mouse.down(); pg.wait_for_timeout(70)
    pg.mouse.move(SX, SY, steps=15); pg.wait_for_timeout(320)
    pg.mouse.move(SX - pull * 0.95, SY + pull * 0.31, steps=12); pg.wait_for_timeout(220)
    pg.evaluate(SAMPLER)
    pg.wait_for_timeout(140)
    pg.mouse.up()
    pg.wait_for_timeout(3000)
    rec = pg.evaluate("()=>window.__T||[]")
    fr = [x for x in rec if x.get("err") is None and x.get("x") is not None]
    if not fr:
        return None
    mx = max(f["x"] for f in fr)
    return fr, mx


def main():
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        ctx = br.new_context(viewport={"width": 1400, "height": 900}, device_scale_factor=1)
        ctx.add_init_script("try{localStorage['sandbox_ui_mode']='desktop';}catch(e){}")
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL)
        wait_play(pg)
        print("地面范围:", pg.evaluate("()=>{const g=window.__game;return {gr:window.groundY,"
                                       "W:W,mx:g.towerAnchorX()+W/2};}"))
        for label, tower in (("有塔", True), ("清塔", False)):
            if not wait_play(pg):
                print(label, "等不到 play"); continue
            r = go(pg, 132, tower)
            if not r:
                print(label, "没采到"); continue
            fr, mx = r
            print()
            print("════ %s ｜ pull=132 ｜ 帧数=%d ｜ 最远 x=%.1f ════" % (label, len(fr), mx))
            print("  t      x       y       v      rest  frag  doom  smashed")
            for i, f in enumerate(fr):
                if i % 6 == 0 or i == len(fr) - 1:
                    print("  %-6s %-7s %-7s %-6s %-5s %-5s %-5s %s"
                          % (f["t"], f["x"], f["y"], f["v"], f["rest"], f["nFrag"],
                             f["doomed"], f["boxes"]))
            # 变慢/停止的那一帧
            stop = None
            for i in range(1, len(fr)):
                if fr[i]["v"] is not None and fr[i - 1]["v"] is not None and \
                   fr[i]["v"] < 40 and fr[i - 1]["v"] >= 40:
                    stop = i; break
            print("  ⇒ 首次 v<40 的帧: %s（x=%s）" % (stop, fr[stop]["x"] if stop else None))
        print()
        print("pageerrors:", errs[:3] if errs else "无")
        br.close()


main()
