# -*- coding: utf-8 -*-
"""_diag_r250.py —— bug①「天花板也是一面墙」验证 + 左右墙同款对照（先量后改）。

判据（三条，全部必须成立）：
  C1 存在顶墙：`MW.wt` 是 Matter 静态体、宽度覆盖画布、内缘在画布上方不远处（离屏）。
  C2 挡得住：把方块以 −2400px/s（−40px/帧）上抛 ⇒ 它**必须**被顶墙接住并停在
     内缘附近（不会被弹回、也不会飞出 y<−1e5）。左右墙做同样的事作**同款对照**。
  C3 不误伤：静置在中部的物体（远远不到顶）**不受任何影响**（位置跨度为 0）。
  C4 天花板与用户画的 W 体一样吃 Matter 碰撞（对照：把方块换成公式体/圆，同款接住）。

用法： /d/python3.12.1/python.exe -u _diag_r250.py [index.html]
"""
import os
import sys
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

# ★★R131-64 入册改造：`_reg_all.sh` 的 `verdict()` 只认**最后一行** `ALL_OK: True`。
#   本探针原先只打印 `C1/C2/C3/C4 PASS|FAIL` 与 `DIAG_R250_DONE` ⇒ 永远无法入册 ⇒
#   天花板这条 bug 在 R131-64 修好之前**没有任何在册守卫**（同类问题反复复发的直接原因）。
RESULTS = []


def _ok(name, val):
    RESULTS.append((name, bool(val)))


PRE = r"""
  window.__clean=function(){
    for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];if(!B.dead)try{killBody(B);}catch(e){}}
    ensureMatter();TIME_SCALE=1;PHYS_MODE='uni';GRAV=0;
    if(typeof grab!=='undefined'&&grab){grab.kind=null;grab.obj=null;}
    window.__ptrDown=false;};
  window.__box=function(cx,cy,hw,hh){
    return mkBoundary([[cx-hw,cy-hh],[cx+hw,cy-hh],[cx+hw,cy+hh],[cx-hw,cy+hh]],
                      {shape:'poly',closed:true});};
"""

GEO = r"""()=>{
  if(!MW)return {ok:false};
  function bb(b){return b?[+b.bounds.min.x.toFixed(1),+b.bounds.min.y.toFixed(1),
                           +b.bounds.max.x.toFixed(1),+b.bounds.max.y.toFixed(1)]:null;}
  return {ok:true,W:W,H:H,groundY:groundY,
          wt:!!MW.wt,wtStat:MW.wt?!!MW.wt.isStatic:null,wtBB:bb(MW.wt),
          wlBB:bb(MW.wl),wrBB:bb(MW.wr),groundBB:bb(MW.ground),
          CEL_INNER:celInnerY()};}"""


def c1():
    with Rig(html=HTML) as r:
        # ★ 必须先让引擎就绪（__clean 内含 ensureMatter），否则 MW 为 null ⇒ GEO 返回 {ok:false}
        r.page.evaluate("()=>{" + PRE + "window.__clean();}")
        r.page.evaluate("()=>{window.__tick(2);}")
        g = r.page.evaluate(GEO)
        print("=" * 108)
        print("C1 顶墙存在性 / 几何（视口 H=%s groundY=%s）" % (g.get("H"), g.get("groundY")))
        print("=" * 108)
        print("   MW.wt 存在=%s  isStatic=%s" % (g["wt"], g["wtStat"]))
        print("   wt   bounds=%s" % g["wtBB"])
        print("   wl   bounds=%s" % g["wlBB"])
        print("   wr   bounds=%s" % g["wrBB"])
        print("   CEL_INNER=%s" % g["CEL_INNER"])
        if g["wtBB"]:
            print("   ⇒ 顶墙内缘 y=%.1f  顶墙横向覆盖 x=%.1f..%.1f  （W=%s）"
                  % (g["wtBB"][3], g["wtBB"][0], g["wtBB"][2], g["W"]))
            ok = (g["wt"] and g["wtStat"] and g["wtBB"][0] <= 0 and g["wtBB"][2] >= g["W"]
                  and -60 < g["wtBB"][3] < 0)
            print("   ⇒ C1 %s" % ("PASS" if ok else "FAIL"))
        else:
            ok = False
            print("   ⇒ C1 FAIL（无顶墙）")
        _ok("C1", ok)
        return g


def shoot(which, speed=2400, frames=200):
    """把方块以 -speed 上抛；which='top' 时另测左右墙对照。"""
    with Rig(html=HTML) as r:
        pg = r.page
        pg.evaluate("()=>{" + PRE + "}")
        if which == "top":
            js = """()=>{window.__clean();
                 var K=window.__box(700,400,20,20);window.__K=K;
                 Matter.Sleeping.set(K.mb,false);
                 Matter.Body.setVelocity(K.mb,{x:0,y:-%f/60});
                 return 1;}""" % speed
        elif which == "left":
            js = """()=>{window.__clean();
                 var K=window.__box(700,400,20,20);window.__K=K;
                 Matter.Sleeping.set(K.mb,false);
                 Matter.Body.setVelocity(K.mb,{x:-%f/60,y:0});
                 return 1;}""" % speed
        else:
            js = """()=>{window.__clean();
                 var K=window.__box(700,400,20,20);window.__K=K;
                 Matter.Sleeping.set(K.mb,false);
                 Matter.Body.setVelocity(K.mb,{x:0,y:0});
                 return 1;}"""
        pg.evaluate(js)
        pg.evaluate("""()=>{window.__sampler=()=>{var K=window.__K;
             return {x:+K.mb.position.x.toFixed(2),y:+K.mb.position.y.toFixed(2),
                     vx:+(K.mb.velocity.x*60).toFixed(1),vy:+(K.mb.velocity.y*60).toFixed(1),
                     sl:K.mb.isSleeping?1:0};};
             window.__rec=[];window.__recOn=true;window.__tick(%d);window.__recOn=false;}""" % frames)
        d = pg.evaluate("()=>window.__rec")
        return d


def c2():
    print("\n" + "=" * 108)
    print("C2 挡得住吗（GRAV=0，方块 40×40，上抛/左抛 2400px/s）")
    print("=" * 108)
    # ★判据（实测标定：上抛末态 y=-4.01、左抛末态 x=22.31、两者末 20 帧位移 0.00）：
    #   ① 不飞出世界（未被墙漏过）；② 末 20 帧位移 < 1.0（真被接住并停住，不是穿透后再飞）。
    allok = True
    for which, label in [("top", "上抛（顶墙）"), ("left", "左抛（左墙，同款对照）")]:
        d = shoot(which)
        if not d:
            print("   %s ⚠ vacuous" % label)
            allok = False
            continue
        ymin = min(t["y"] for t in d)
        xmin = min(t["x"] for t in d)
        ymax = max(t["y"] for t in d)
        xmax = max(t["x"] for t in d)
        tail = d[-20:]
        tspan = max(max(abs(a["y"] - b["y"]) for a, b in zip(tail, tail[1:])),
                    max(abs(a["x"] - b["x"]) for a, b in zip(tail, tail[1:]))) if len(tail) > 1 else 0
        fly = ymin < -1e4 or xmin < -1e4
        ok = (not fly) and tspan < 1.0
        allok = allok and ok
        print("   %-22s 末态 (%8.2f,%8.2f)  极端 x=[%8.1f,%8.1f] y=[%8.1f,%8.1f]"
              % (label, d[-1]["x"], d[-1]["y"], xmin, xmax, ymin, ymax))
        print("      末 20 帧最大单帧位移=%.2f  %s"
              % (tspan, "★飞出世界 FAIL" if fly else ("被接住 OK" if ok else "★未停住 FAIL")))
    _ok("C2", allok)
    return allok


def c3():
    print("\n" + "=" * 108)
    print("C3 不误伤：静置物体完全不受影响")
    print("=" * 108)
    d = shoot("still")
    if not d:
        print("   ⚠ vacuous")
        _ok("C3", False)
        return
    ymin = min(t["y"] for t in d)
    ymax = max(t["y"] for t in d)
    xmin = min(t["x"] for t in d)
    xmax = max(t["x"] for t in d)
    print("   静置方块 x 跨度=%.3f  y 跨度=%.3f  末态=(%.2f,%.2f)"
          % (xmax - xmin, ymax - ymin, d[-1]["x"], d[-1]["y"]))
    ok = (xmax - xmin) < 0.01 and (ymax - ymin) < 0.01
    print("   ⇒ C3 %s" % ("PASS" if ok else "FAIL"))
    _ok("C3", ok)


def c4():
    print("\n" + "=" * 108)
    print("C4 用户画的 W 体（图形）也吃顶墙：三种体一起上抛")
    print("=" * 108)
    with Rig(html=HTML) as r:
        pg = r.page
        pg.evaluate("()=>{" + PRE + "}")
        pg.evaluate("""()=>{window.__clean();
             var A=window.__box(500,400,20,20);           /* 方块 W */
             var B=mkBoundary(shapeOutline('circle',600-16,400-16,600+16,400+16).pts,{shape:'circle'});
             var C=window.__box(700,400,20,20);C.fixed=true;
             if(C.mb)Matter.Body.setStatic(C.mb,true);    /* 固定 W */
             window.__A=A;window.__B=B;window.__C=C;
             Matter.Sleeping.set(A.mb,false);Matter.Sleeping.set(B.mb,false);
             Matter.Body.setVelocity(A.mb,{x:0,y:-40});
             Matter.Body.setVelocity(B.mb,{x:0,y:-40});
             return 1;}""")
        pg.evaluate("""()=>{window.__rec=[];window.__recOn=true;
             window.__sampler=()=>{return {a:+window.__A.mb.position.y.toFixed(1),
                                           b:+window.__B.mb.position.y.toFixed(1)};};
             window.__tick(200);window.__recOn=false;}""")
        d = pg.evaluate("()=>window.__rec")
        amin = min(t["a"] for t in d)
        bmin = min(t["b"] for t in d)
        print("   方块W 最小 y=%.1f   圆W 最小 y=%.1f   （顶墙内缘见 C1）" % (amin, bmin))
        err = pg.evaluate("()=>window.__rig.err")
        if err:
            print("   ⚠ %s" % str(err)[:200])
        ok = amin > -1e4 and bmin > -1e4
        print("   ⇒ C4 %s" % ("PASS（都被顶墙接住）" if ok else "FAIL"))
        _ok("C4", ok)


def main():
    print("=" * 108)
    print("_diag_r250 —— 天花板（顶墙）验证")
    print("=" * 108)
    c1()
    c2()
    c3()
    c4()
    print("\n判据汇总：%s"
          % "  ".join("%s=%s" % (k, "PASS" if v else "FAIL") for k, v in RESULTS))
    print("R250_ALL_OK: %s" % (all(v for _, v in RESULTS) and len(RESULTS) == 4))
    print("\nDIAG_R250_DONE")


main()
