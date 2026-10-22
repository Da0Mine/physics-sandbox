# -*- coding: utf-8 -*-
"""_tmp_clampmeas.py —— scratch：量需求⑲「绷紧极限」是否真的把三个量绑在同一个 x 上。

判据口径（都是**观测量**，不读产品内部公式）：
  A) 指针拉到 D px ⇒ `sl.pull` 必须 == min(D, MAX_PULL)（±1px）；
  B) **被拖的那一件**的屏幕位置到弹弓锚点的距离也必须 == min(D, MAX_PULL)（±2px）
     —— 这一条是"拉不动了"的**观感判据**（DOM 真位置，不是内部字段）；
  C) 挂载期 mv²/r 的**轨道中心**到锚点的距离 == min(D, MAX_PULL)（±2px）；
  D) ω = mv2rOmega(sl.pull) 且满拉 == MV2R_OMEGA_FULL（需求⑦不回归）。

用法：D:/python3.12.1/python.exe _tmp_clampmeas.py [--url file:///...]
"""
import argparse
import math
import pathlib
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument("--url", default=None)
ap.add_argument("--dist", default="60,100,132,160,220,300")
ap.add_argument("--slot-m", type=int, default=0, help="物品栏里 m 的槽位下标")
ap.add_argument("--slot-mv2r", type=int, default=3, help="物品栏里 mv²/r 的槽位下标")
A = ap.parse_args()
URL = A.url or pathlib.Path("index.html").resolve().as_uri()
U = 0.9993                      # hypot(0.95,0.31)


def wait_play(pg, ms=25000):
    t = 0
    while t < ms:
        pg.wait_for_timeout(200); t += 200
        if pg.evaluate("()=>window.__game&&__game.CAM.mode") == "play":
            return True
    return False


READ_JS = """()=>{
  const g=window.__game;
  const rxS=g.sl.rx-g.CAM.x, ry=g.sl.ry;
  let held=null;
  try{
    if(typeof grab!=='undefined'&&grab&&grab.kind&&grab.obj){
      const o=grab.obj;
      if(grab.kind==='letter'&&o.el){
        const q=o.el.getBoundingClientRect();
        held={x:q.left+q.width/2, y:q.top+q.height/2,
              d:Math.hypot(q.left+q.width/2-rxS, q.top+q.height/2-ry), kind:'letter'};
      }else if(grab.kind==='body'){
        const wx=(o.x||0)-g.CAM.x, wy=(o.y||0);
        held={x:wx, y:wy, d:Math.hypot(wx-rxS, wy-ry), kind:'body'};
      }
    }
  }catch(e){ held={err:String(e)}; }
  let orb=null, gd=null;
  try{
    if(typeof grab!=='undefined'&&grab&&grab.obj){
      const o=grab.obj;
      gd={kind:grab.kind, ammoWhole:!!o._ammoWhole, ammoMv2r:!!o._ammoMv2r,
          ammoDX:o._ammoDX, orb:!!o.orb, R:(o.orb&&o.orb.R)||null,
          orbitCx:(o._orbitCx==null?null:+(o._orbitCx-g.CAM.x).toFixed(1)),
          orbitCy:(o._orbitCy==null?null:+o._orbitCy.toFixed(1)),
          spin:(o.orb?+(o.orb.spin||0).toFixed(3):null),
          pullSm:(o._pullSm==null?null:+o._pullSm.toFixed(2)),
          shotBody:!!o._shotBody, inBody:(typeof bodies!=='undefined'&&bodies.indexOf(o)>=0)};
    }
  }catch(e){ gd={err:String(e)}; }
  return {
    pull:+(g.sl.pull||0).toFixed(2),
    pdx:+(g.sl.pdx||0).toFixed(2), pdy:+(g.sl.pdy||0).toFixed(2),
    maxp:g.MAX_PULL, k:g.LAUNCH_K, camx:+g.CAM.x.toFixed(1),
    rxS:+rxS.toFixed(1), ry:+ry.toFixed(1),
    held:held, grabObj:gd,
    loadWhole:!!g.sl.loadWhole,
    loadBIsGrab:(typeof grab!=='undefined'&&grab&&grab.obj)?(g.sl.loadB===grab.obj):null,
    omega:+(g.mv2rOmega(gd&&gd.pullSm!=null?gd.pullSm:0)||0).toFixed(4),
    mode:g.CAM.mode
  };}"""

SLOT_JS = """(i)=>{const b=document.getElementById('gmitems');
  if(!b||!b.children[i])return null;
  const q=b.children[i].getBoundingClientRect();
  return {x:q.left+q.width/2,y:q.top+q.height/2};}"""


def run_one(pg, slot, D):
    """从物品栏 slot 拖出 → 挂到弹弓 → 拉到 D px（左下 0.95/−0.31 方向）→ 读。"""
    pg.goto(URL)
    if not wait_play(pg):
        return {"err": "等不到 play"}
    pg.wait_for_timeout(400)
    c = pg.evaluate("()=>({rx:__game.sl.rx,ry:__game.sl.ry,camx:__game.CAM.x})")
    SX, SY = c["rx"] - c["camx"], c["ry"]
    s = pg.evaluate(SLOT_JS, slot)
    if not s:
        return {"err": "槽位 %d 不存在" % slot}
    pg.mouse.move(s["x"], s["y"]); pg.wait_for_timeout(60)
    pg.mouse.down(); pg.wait_for_timeout(80)
    pg.mouse.move(SX, SY, steps=15); pg.wait_for_timeout(320)
    # 拉到目标距离
    tx = SX - 0.95 * D / U
    ty = SY + 0.31 * D / U
    for i in range(1, 13):
        pg.mouse.move(SX + (tx - SX) * i / 12.0, SY + (ty - SY) * i / 12.0)
        pg.wait_for_timeout(16)
    pg.wait_for_timeout(420)
    r = pg.evaluate(READ_JS)
    r["D"] = D
    r["slot"] = slot
    pg.mouse.up()
    pg.wait_for_timeout(150)
    return r


def main():
    print("URL:", URL)
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        ctx = br.new_context(viewport={"width": 1400, "height": 900}, device_scale_factor=1)
        ctx.add_init_script("try{localStorage['sandbox_ui_mode']='desktop';}catch(e){}")
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        dists = [float(x) for x in A.dist.split(",")]

        for label, slot in (("m", A.slot_m), ("mv²/r", A.slot_mv2r)):
            print()
            print("════════ 载荷 %s（槽 %d）════════" % (label, slot))
            print("  目标D   sl.pull  观感拉伸(held.d)  pdx/pdy          拖件详情")
            rows = []
            for D in dists:
                r = run_one(pg, slot, D)
                if r.get("err"):
                    print("  %-6s  ERR %s" % (D, r["err"])); continue
                rows.append(r)
                h = r.get("held") or {}
                print("  %-6.0f  %-8.2f  %-14s  (%6.1f,%6.1f)  %s"
                      % (D, r["pull"], h.get("d"), r["pdx"], r["pdy"], r.get("grabObj")))
                print("         loadWhole=%s loadBIsGrab=%s  ω=%.3f"
                      % (r.get("loadWhole"), r.get("loadBIsGrab"), r.get("omega")))
            # 小结
            if rows:
                mx = rows[0]["maxp"]
                hh = [(x["D"], x["pull"], (x.get("held") or {}).get("d")) for x in rows]
                print("  ⇒ MAX_PULL=%s ｜ (D, pull, held.d) = %s" % (mx, hh))
                ok = all(abs(x["pull"] - min(x["D"], mx)) <= 1.0 for x in rows)
                print("  ⇒ 判据A（pull == min(D,MAX_PULL)，±1px）: %s" % ("OK" if ok else "★FAIL"))
                # B：**字符**载荷的观感拉伸 == min(D,MAX_PULL)
                lh = [x for x in rows if (x.get("held") or {}).get("kind") == "letter"]
                okh = bool(lh) and len(lh) == len(rows) and all(
                    abs(x["held"]["d"] - min(x["D"], mx)) <= 2.5 for x in lh)
                if lh:
                    print("  ⇒ 判据B（**字符**观感拉伸 == min(D,MAX_PULL)，±2.5px）: %s（%d/%d 行）"
                          % ("OK" if okh else "★FAIL", len(lh), len(rows)))
                # C：轨道中心（拉点）.d == min(D,MAX_PULL)
                gd = [x for x in rows if (x.get("grabObj") or {}).get("orbitCx") is not None]
                if gd:
                    oko = len(gd) == len(rows) and all(
                        abs(math.hypot(x["grabObj"]["orbitCx"] - x["rxS"],
                                       x["grabObj"]["orbitCy"] - x["ry"])
                            - min(x["D"], mx)) <= 2.5 for x in gd)
                    print("  ⇒ 判据C（轨道中心=拉点 .d == min(D,MAX_PULL)）: %s（%d 行）"
                          % ("OK" if oko else "★FAIL", len(gd)))
                    # D：**体**（表达式）位置 == 中心 + (0, R) —— 「中心⇄绘制位」换算（+R 口径）
                    okd = all(abs(x["held"]["d"]
                                  - math.hypot(x["pdx"], x["pdy"] + x["grabObj"]["R"])) <= 0.5
                              for x in gd if (x.get("held") or {}).get("kind") == "body")
                    print("  ⇒ 判据D（体位置 == 中心 + (0,R)，±0.5px）: %s"
                          % ("OK" if okd else "★FAIL"))
                    print("  ⇒ 拉点封顶：pull 序列 = %s（MAX_PULL=%s）"
                          % ([x["pull"] for x in rows], mx))
                    print("  ⇒ 满拉 ω = %.3f ｜ MV2R_OMEGA_FULL 期望 20.97"
                          % rows[-1]["omega"])
                else:
                    print("  ⇒ 判据C：跳过（本载荷没走轨道中心路径）")
        print()
        print("pageerrors:", errs[:3] if errs else "无")
        br.close()


main()
