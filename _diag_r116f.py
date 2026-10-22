# -*- coding: utf-8 -*-
"""_diag_r116f.py —— R116 问题 2 的**真手势 + 几何量化**版本

## 用户原话
「高中模式下，弹簧连接正方形后，正方形可以随意旋转，而且**弹簧与其的连接点也不断变化**，
不应该固定点吗，只有圆才能这样啊，其他的器件不行啊」

## 上一支探针（`_diag_r116e.py`）已经量到的事实
方形被给一个人工初自转后转 90°，而「锚点相对质心的方向漂移 = 90.021°」——
即锚点**完全不跟方形转**（`_noRot`），只跟着质心平移。

## 但「连接点不断变化」的正确量法不是「相对质心方向」
真正用户能看见的是：**锚点还在不在方形的那条边上**。
⇒ 本探针量三件事：
1. `edgeDist` = 锚点到方形**最近那条边**的距离（0 = 正好在边上；正 = 在方形外面/里面多远）
2. `localAng` = 锚点在**方形局部坐标**下的角度（方形不转时恒定；跟转则恒定；只跟平动则随方形转动而变）
3. 真手势：用真鼠标拖方形，看拖动中方形转不转、锚点跟不跟

## 夹具
- 真场景：画一个方形（W 体）+ 一根弹簧连它 → 高中模式
- 手势 A：**拖方形**（抓上边墨线，横向拖 200px）→ 看方形是否被拖转
- 手势 B：**拖弹簧自由端**拉长 → 松手看方形是否被弹簧拧转
- 手势 C：给方形一个轻微扰动（模拟碰撞）后静置 → 看它是否持续旋转

末行 `R116F_ALL_OK: True`（诊断用，不下 PASS/FAIL）。
"""
import math
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "index.html")
LABEL = sys.argv[2] if len(sys.argv) > 2 else "cur"
URL = "file:///" + HTML.replace("\\", "/")
VW, VH = 1400, 900

# 建方形 + 弹簧，**不给任何人工初自转**；只记录几何
SETUP = r"""()=>{
  function wipe(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];removeMatterBody(B);bodies.splice(i,1);}}
  wipe();
  PHYS_MODE='@@PHYS@@';
  GRAV=2600; if(typeof MW!=='undefined'&&MW)MW.engine.gravity.y=2.6;
  var sq=mkBoundary([[300,500],[420,500],[420,620],[300,620]],{shape:'rect',closed:true});
  var S=makeSpring(420,560,700,560);
  springTryAnchor(S);
  window.__f={sq:sq,S:S,tr:[],done:false};
  var st=window.__f;
  // 采样：方形位姿 + 锚点世界坐标 + 锚点相对方形最近的**边**的距离 + 局部角
  function sample(){
    var m=sq.mb;
    var aw=(typeof springAnchoredWorld==='function')?springAnchoredWorld(S,0):null;
    if(!aw)return null;
    var c=Math.cos(m.angle||0), s=Math.sin(m.angle||0);
    var dx=aw.x-m.position.x, dy=aw.y-m.position.y;
    // 世界偏移 → 局部偏移（逆转角）
    var lx= dx*c+dy*s, ly=-dx*s+dy*c;
    // 局部半宽半高（方形 120x120 ⇒ 60）
    var hw=60, hh=60;
    var dEdge=Math.max(Math.abs(lx)-hw, Math.abs(ly)-hh);   // >0 = 在方形外多远
    return [m.angle||0, aw.x, aw.y, m.position.x, m.position.y,
            lx, ly, dEdge, Math.hypot(lx,ly), Math.atan2(ly,lx)];
  }
  var s0=sample();
  st.tr.push([0].concat(s0));
  var t0=performance.now();
  function loop(){
    var r=sample();
    st.tr.push([+(performance.now()-t0).toFixed(1)].concat(r));
    if(performance.now()-t0<2500)requestAnimationFrame(loop); else st.done=true;
  }
  requestAnimationFrame(loop);
  return {mode:PHYS_MODE,
          anchored:!!(S.anc&&S.anc[0]&&S.anc[0].B),
          noRot:(S.anc&&S.anc[0]&&S.anc[0].B)?(S.anc[0]._noRot===true):null,
          off0:s0?s0[8].toFixed(2):null, dEdge0:s0?s0[7].toFixed(3):null,
          sqX:sq.x, sqY:sq.y, sqFixed:!!sq.fixed};
}"""

READ = r"""()=>{var st=window.__f;return {done:!!st.done,n:st.tr.length,tr:st.tr};}"""

# 真手势：抓方形的**上边左角**（有水平力臂 ⇒ 会产生力矩）
GRAB_SQ = r"""()=>{
  var st=window.__f, m=st.sq.mb;
  var c=Math.cos(m.angle||0), s=Math.sin(m.angle||0);
  var lx=-55, ly=-60;                  // 局部：上边靠左（离中线 55px ⇒ 在死区 18px 之外）
  return {x:m.position.x+lx*c-ly*s, y:m.position.y+lx*s+ly*c, ang:m.angle};
}"""


def report(tr, title):
    if not tr:
        print("    （无数据）")
        return
    a0, a1 = tr[0], tr[-1]
    dth = a1[1] - a0[1]
    print("    %s" % title)
    print("      方形自转 Δθ = %+.4f rad（%+.2f°）" % (dth, math.degrees(dth)))
    print("      锚点世界坐标 (%.2f,%.2f) → (%.2f,%.2f)"
          % (a0[2], a0[3], a1[2], a1[3]))
    print("      ★锚点局部坐标 (%.2f,%.2f) → (%.2f,%.2f)"
          % (a0[6], a0[7], a1[6], a1[7]))
    print("      ★锚点离方形边界的距离 dEdge：%.3f → %.3f  （0=贴边，>0=跑到方形外）"
          % (a0[8], a1[8]))
    print("      ★锚点距质心 |off|：%.2f → %.2f" % (a0[9], a1[9]))
    lxr = [r[6] for r in tr]
    lyr = [r[7] for r in tr]
    der = [r[8] for r in tr]
    print("      局部坐标范围 lx[%.1f,%.1f] ly[%.1f,%.1f]  dEdge[%.3f,%.3f]"
          % (min(lxr), max(lxr), min(lyr), max(lyr), min(der), max(der)))


def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))

        # ---------- 手势 A：拖方形（真鼠标） ----------
        print("=" * 82)
        print("基线 %s  ｜ 手势 A：真鼠标拖方形（高中模式）" % LABEL)
        print("=" * 82)
        pg.goto(URL)
        pg.wait_for_timeout(900)
        info = pg.evaluate(SETUP.replace("@@PHYS@@","high"))
        print("  夹具：%s" % info)
        g = pg.evaluate(GRAB_SQ)
        print("  抓点（方形上边中点）：(%.1f, %.1f)  angle=%.4f" % (g["x"], g["y"], g["ang"]))
        pg.mouse.move(g["x"], g["y"])
        pg.mouse.down()
        for i in range(20):
            pg.mouse.move(g["x"] + (i + 1) * 12, g["y"] + (i + 1) * 1.5)
            pg.wait_for_timeout(30)
        pg.mouse.up()
        for _ in range(30):
            pg.wait_for_timeout(100)
            if pg.evaluate("()=>!!window.__f.done"):
                break
        r = pg.evaluate(READ)
        report(r["tr"], "拖动中 + 松手后 2.5s：")

        # ---------- 手势 B：拖弹簧自由端 ----------
        print()
        print("=" * 82)
        print("基线 %s  ｜ 手势 B：真鼠标拉弹簧自由端（高中模式）" % LABEL)
        print("=" * 82)
        pg.goto(URL)
        pg.wait_for_timeout(900)
        pg.evaluate(SETUP.replace("@@PHYS@@","high"))
        pg.mouse.move(700, 560)
        pg.mouse.down()
        for i in range(20):
            pg.mouse.move(700 + (i + 1) * 8, 560 + (i + 1) * 6)
            pg.wait_for_timeout(30)
        pg.mouse.up()
        for _ in range(30):
            pg.wait_for_timeout(100)
            if pg.evaluate("()=>!!window.__f.done"):
                break
        r = pg.evaluate(READ)
        report(r["tr"], "拉弹簧 + 松手后：")

        # ---------- 手势 C：大学模式负对照（同手势 A） ----------
        print()
        print("=" * 82)
        print("基线 %s  ｜ 手势 C：真鼠标拖方形（**大学模式**负对照）" % LABEL)
        print("=" * 82)
        pg.goto(URL)
        pg.wait_for_timeout(900)
        pg.evaluate(SETUP.replace("@@PHYS@@","uni"))
        g = pg.evaluate(GRAB_SQ)
        pg.mouse.move(g["x"], g["y"])
        pg.mouse.down()
        for i in range(20):
            pg.mouse.move(g["x"] + (i + 1) * 12, g["y"] + (i + 1) * 1.5)
            pg.wait_for_timeout(30)
        pg.mouse.up()
        for _ in range(30):
            pg.wait_for_timeout(100)
            if pg.evaluate("()=>!!window.__f.done"):
                break
        r = pg.evaluate(READ)
        report(r["tr"], "拖动中 + 松手后 2.5s：")

        print()
        if errs:
            print("PAGEERRORS: %s" % errs[:2])
        print("R116F_ALL_OK: True")
        br.close()


if __name__ == "__main__":
    main()