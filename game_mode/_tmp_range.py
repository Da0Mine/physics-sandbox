# -*- coding: utf-8 -*-
"""_tmp_range.py —— scratch：量「拉伸长度 → 落地点/最远点」，与塔视角右边界对比。"""
import pathlib
from playwright.sync_api import sync_playwright

URL = pathlib.Path("index.html").resolve().as_uri()

SAMPLE = """()=>{ window.__RG=[];
  if(window.__RGI)return 'reset';
  window.__RGI=1;
  const loop=()=>{ try{ const g=window.__game; const P=(g.shots||[])[0];
      if(P&&!P.dead)window.__RG.push({x:+P.gx.toFixed(1),y:+P.gy.toFixed(1),
        v:+Math.hypot(P.gvx||0,P.gvy||0).toFixed(1),rest:!!P._rest,lead:P._landed?1:0});
    }catch(e){}
    requestAnimationFrame(loop); };
  requestAnimationFrame(loop); return 'ok';}"""


def wait_play(pg, ms=25000):
    t = 0
    while t < ms:
        pg.wait_for_timeout(200); t += 200
        if pg.evaluate("()=>__game.CAM.mode") == "play":
            return True
    return False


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
        c = pg.evaluate("()=>({rx:__game.sl.rx,ry:__game.sl.ry,camx:__game.CAM.x,W:W,groundY:groundY,"
                        "ta:__game.towerAnchorX()})")
        x1 = c["ta"] + c["W"] / 2.0
        print("锚点(世界)=(%s,%s)  塔心=%s  塔视角右边界 x=%.0f  groundY=%s"
              % (c["rx"], c["ry"], c["ta"], x1, c["groundY"]))
        pg.evaluate("()=>{window.__game.clearTower();}")
        pg.wait_for_timeout(300)
        print("（已清塔；出厂塔原在 x≈1635~1704）")
        print()
        for pull in (40, 80, 110, 132, 200):
            if not wait_play(pg):
                print("pull=%d  ERR 等不到 play" % pull); continue
            pg.evaluate("()=>{window.__game.clearTower();}")
            pg.wait_for_timeout(200)
            s = pg.evaluate("""()=>{const b=document.getElementById('gmitems').children[0];
                const q=b.getBoundingClientRect();return {x:q.left+q.width/2,y:q.top+q.height/2};}""")
            SX, SY = c["rx"] - c["camx"], c["ry"]
            pg.mouse.move(s["x"], s["y"]); pg.wait_for_timeout(50)
            pg.mouse.down(); pg.wait_for_timeout(70)
            pg.mouse.move(SX, SY, steps=15); pg.wait_for_timeout(320)
            lk = pg.evaluate("()=>__game.loadKind()")
            pg.mouse.move(SX - pull * 0.95, SY + pull * 0.31, steps=12)
            pg.wait_for_timeout(220)
            pr = pg.evaluate("()=>+(window.__game.sl.pull||0).toFixed(1)")
            pg.evaluate(SAMPLE)
            pg.wait_for_timeout(140)
            pg.mouse.up()
            pg.wait_for_timeout(3200)
            rec = pg.evaluate("()=>window.__RG||[]")
            if not rec:
                print("pull=%-4d 松手pull=%-7s 挂载=%-7s ⇒ **没采到弹丸**" % (pull, pr, lk))
                continue
            v0 = rec[0]["v"]
            # 落地点：首次到达落地线附近（groundY-rad，rad≈17 ⇒ 703）
            land = None
            for f in rec:
                if f["y"] >= 695:
                    land = f["x"]; break
            mx = max(f["x"] for f in rec)
            print("pull=%-4d 松手pull=%-7s 挂载=%-7s 出射v=%-8s 落地点x=%-8s 最远x=%-8s 帧数=%d"
                  % (pull, pr, lk, v0, land, round(mx, 1), len(rec)))
        print()
        print("目标右边界 x=%.0f —— 见上" % x1)
        print("pageerrors:", errs[:3] if errs else "无")
        br.close()


main()
