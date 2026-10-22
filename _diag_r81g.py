# -*- coding: utf-8 -*-
"""R81-G 诊断：拖拽能否「无视阻碍」进入圆内？（**只打印数据，不改产品**）

用户原话：「还有其他物体怎么拖不到圆内物体不能自主进入球内，但是鼠标拖动物体的话可以无视阻碍啊」

已知（_diag_r81_sink 第 2 轮）：
  · 圆的物理体是**实心圆盘**（把方块放在圆心 → 被推出 273.7px 到圆外）⇒「进不去」是实心体的正常行为。
  · 一次 ~280px/s 的真鼠标拖拽（24 步 × 25ms）**没有**进入圆内（终点距圆心 151.8 > R=110）。

本轮补测：拖拽**速度**是否决定能否穿过（Matter 无 CCD，快速拖拽可能隧穿）。
  用同一个 静态圆 R=110 + 30px 方块，按「步数 × 步间等待」扫出 5 档名义拖拽速度，
  记录拖拽过程中方块到圆心的**最小距离**与松手后的落点。

用法： D:/python3.12.1/python.exe _diag_r81g.py [index.html]
"""
import sys

from _harness import Suite

SETUP = r"""(cfg)=>{
  function wipe(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];removeMatterBody(B);bodies.splice(i,1);}}
  wipe();
  window.__c=null;
  var R=cfg.R,cx=cfg.cx,cy=cfg.cy,p=[],k,a;
  for(k=0;k<40;k++){a=k/40*6.2832;p.push([cx+R*Math.cos(a),cy+R*Math.sin(a)]);}
  var ring=mkBoundary(p,{shape:'circle',rad:R,closed:true});
  if(!ring)return {err:'no-ring'};
  ring.fixed=true;Matter.Body.setStatic(ring.mb,true);
  var s=cfg.s,q=[[cfg.bx-s/2,cfg.by-s/2],[cfg.bx+s/2,cfg.by-s/2],[cfg.bx+s/2,cfg.by+s/2],[cfg.bx-s/2,cfg.by+s/2]];
  var box=mkBoundary(q,{shape:'rect',closed:true});
  if(!box)return {err:'no-box'};
  Matter.Sleeping.set(box.mb,false);
  window.__c={ring:ring,box:box,cx:cx,cy:cy,R:R,x0:box.mb.position.x,y0:box.mb.position.y};
  return {ok:true,cx:cx,cy:cy,R:R,x0:box.mb.position.x,y0:box.mb.position.y,
          circleR:ring.mb._circleR,ringVerts:ring.mb.vertices.length,
          boxFric:box.mb.friction,ringFric:ring.mb.friction};
}"""

PROBE = r"""()=>{var g=window.__c,mb=g.box.mb;
  var d=Math.hypot(mb.position.x-g.cx,mb.position.y-g.cy);
  return {x:mb.position.x,y:mb.position.y,d:d,grab:(typeof grab!=='undefined'&&grab)?grab.kind:null};}"""


def sec(t):
    print("\n" + "=" * 78)
    print(t)
    print("=" * 78)


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    # (步数, 步间等待ms) → 名义速度 = 170px / (步数×等待)
    cases = [(24, 25), (6, 25), (3, 16), (2, 16), (1, 0)]
    with Suite(html=html) as s:
        pg = s.page
        sec("A  拖拽速度 × 能否进入圆内（真鼠标；圆 R=110 静态，方块 30px 从圆外上方拖向圆心）")
        for steps, wait in cases:
            pg.goto(s.url)
            pg.wait_for_timeout(600)
            cfg = {"R": 110, "cx": 700, "cy": 430, "s": 30, "bx": 700, "by": 260}
            st = pg.evaluate(SETUP, cfg)
            if "err" in st:
                print("  [skip] %s" % st)
                continue
            dist = ((cfg["cx"] - cfg["bx"]) ** 2 + (cfg["cy"] - cfg["by"]) ** 2) ** 0.5
            nom = dist / (steps * max(1, wait)) * 1000
            pg.mouse.move(st["x0"], st["y0"])
            pg.wait_for_timeout(120)
            pg.mouse.down()
            pg.wait_for_timeout(140)
            g0 = pg.evaluate(PROBE)
            dmin, dmin_t = 1e9, 0
            for i in range(1, steps + 1):
                t = i / steps
                pg.mouse.move(st["x0"] + (cfg["cx"] - st["x0"]) * t,
                              st["y0"] + (cfg["cy"] - st["y0"]) * t)
                if wait:
                    pg.wait_for_timeout(wait)
                r = pg.evaluate(PROBE)
                if r["d"] < dmin:
                    dmin, dmin_t = r["d"], i
            during = pg.evaluate(PROBE)
            pg.mouse.up()
            pg.wait_for_timeout(900)
            after = pg.evaluate(PROBE)
            print("\n  --- 步数=%d 步间=%dms ⇒ 名义拖拽速度 ≈ %.0f px/s；grab=%s ---"
                  % (steps, wait, nom, g0["grab"]))
            print("    圆：_circleR=%s 顶点=%d | 拖拽中方块到圆心**最小**距离 = %.1f（第 %d 步，R=110）"
                  % (round(st["circleR"], 2), st["ringVerts"], dmin, dmin_t))
            print("    拖到终点时：方块=(%.1f,%.1f) 距圆心=%.1f ⇒ %s"
                  % (during["x"], during["y"], during["d"],
                     "★进入圆内" if during["d"] < cfg["R"] else "仍在圆外"))
            print("    松手 0.9s 后：方块=(%.1f,%.1f) 距圆心=%.1f ⇒ %s | 最小距离 %s R"
                  % (after["x"], after["y"], after["d"],
                     "留在圆内" if after["d"] < cfg["R"] else "在圆外",
                     "<" if dmin < cfg["R"] else "≥"))
        sec("B  对照：把方块直接**放到**圆心（不经拖拽，setPosition 传送）")
        pg.goto(s.url)
        pg.wait_for_timeout(600)
        st = pg.evaluate(SETUP, {"R": 110, "cx": 700, "cy": 430, "s": 30, "bx": 700, "by": 260})
        pg.evaluate("()=>{var g=window.__c;Matter.Body.setPosition(g.box.mb,{x:g.cx,y:g.cy});"
                    "Matter.Body.setVelocity(g.box.mb,{x:0,y:0});Matter.Sleeping.set(g.box.mb,false);}")
        for i in range(4):
            pg.wait_for_timeout(250)
            r = pg.evaluate(PROBE)
            print("   t=%.2fs 位置=(%.1f,%.1f) 距圆心=%.1f %s"
                  % (0.25 * (i + 1), r["x"], r["y"], r["d"],
                     "在圆内" if r["d"] < 110 else "被推出圆外"))
        print("\nPAGEERRORS:", s.pageerrors[:5])


if __name__ == "__main__":
    main()
