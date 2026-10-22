# -*- coding: utf-8 -*-
"""_diag_r116e.py —— R116 两问的**跨基线 A/B**（确定「哪一轮引入」）

用法：  python _diag_r116e.py <基线HTML> [标签]
输出：  两问的读数 + 一行 `R116E_<标签>: {...}` 便于横向对比

## 问题 1 的读数（高中·球滚 2s）
- `wKeep` = 末态 ω / 起始 ω（纯滚动的球，自旋不该被抹掉）
- `wNoise` = 是否出现「v 已是噪声（|v|<2px/s）而 ω 被大幅改写」的帧

## 问题 2 的读数（高中·弹簧连方形，给方形初自转）
- `dth` = 方形自转 Δθ
- `offAngDrift` = `∠(锚点−质心)` 相对 `方形自转` 的漂移
    · 正常（锚点跟着方形转）⇒ 该量 ≈ 0
    · R77 `_noRot`（锚点只跟平动）⇒ 该量 ≈ −Δθ
- `offLen` = |锚点−质心| 末值（正常应保持初值 60）
"""
import json
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "index.html")
LABEL = sys.argv[2] if len(sys.argv) > 2 else os.path.basename(HTML).replace(".html", "")
URL = "file:///" + HTML.replace("\\", "/")
VW, VH = 1400, 900

# ---------- 问题 1 ----------
Q1_SETUP = r"""()=>{
  function wipe(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];removeMatterBody(B);bodies.splice(i,1);}}
  wipe();
  PHYS_MODE='high';
  GRAV=2600; if(typeof MW!=='undefined'&&MW)MW.engine.gravity.y=2.6;
  var cx=300, r=18, cy=690;
  var pts=[];for(var k=0;k<48;k++){var a=k/48*6.2832;pts.push([cx+r*Math.cos(a),cy+r*Math.sin(a)]);}
  var ball=mkBoundary(pts,{shape:'circle',rad:r,closed:true});
  Matter.Body.setPosition(ball.mb,{x:cx,y:cy}); ball.x=cx;ball.y=cy;
  Matter.Sleeping.set(ball.mb,false);
  var R=ball.mb.circleRadius, vx=10;
  Matter.Body.setVelocity(ball.mb,{x:vx,y:0});
  Matter.Body.setAngularVelocity(ball.mb,vx/R);
  window.__q1={ball:ball,tr:[],done:false,R:R,wInit:vx/R};
  var st=window.__q1, t0=performance.now();
  function s(){
    var m=ball.mb,v=m.velocity;
    st.tr.push([+v.x.toFixed(5),+m.angularVelocity.toFixed(6),+m.position.x.toFixed(2)]);
    if(performance.now()-t0<2000)requestAnimationFrame(s); else st.done=true;
  }
  requestAnimationFrame(s);
  return {mode:PHYS_MODE,wInit:+(vx/R).toFixed(6),hasHPR:(typeof highPureRoll==='function')};
}"""
Q1_READ = r"""()=>{var st=window.__q1;return {done:!!st.done,tr:st.tr,wInit:st.wInit};}"""

# ---------- 问题 2 ----------
Q2_SETUP = r"""()=>{
  function wipe(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];removeMatterBody(B);bodies.splice(i,1);}}
  wipe();
  PHYS_MODE='high';
  GRAV=2600; if(typeof MW!=='undefined'&&MW)MW.engine.gravity.y=2.6;
  var sq=mkBoundary([[300,500],[420,500],[420,620],[300,620]],{shape:'rect',closed:true});
  sq.fixed=true; if(sq.mb)Matter.Body.setStatic(sq.mb,true);
  var S=makeSpring(420,560,700,560);
  springTryAnchor(S);
  var m=sq.mb;
  // 给方形初自转（解静态）
  Matter.Body.setStatic(m,false); sq.fixed=false;
  Matter.Body.setAngularVelocity(m,0.06);
  Matter.Sleeping.set(m,false);
  window.__q2={sq:sq,S:S,tr:[],done:false,ang0:m.angle};
  var st=window.__q2, t0=performance.now();
  function s(){
    var mm=sq.mb;
    var aw=(typeof springAnchoredWorld==='function')?springAnchoredWorld(S,0):null;
    var anc=(S.anc&&S.anc[0]&&S.anc[0].B)?S.anc[0]:null;
    st.tr.push([+mm.angle.toFixed(6),
                aw?+aw.x.toFixed(2):-1, aw?+aw.y.toFixed(2):-1,
                +mm.position.x.toFixed(2), +mm.position.y.toFixed(2),
                anc?(anc._noRot?1:0):-1,
                anc?+anc.ox.toFixed(3):0, anc?+anc.oy.toFixed(3):0]);
    if(performance.now()-t0<2000)requestAnimationFrame(s); else st.done=true;
  }
  requestAnimationFrame(s);
  return {anchored:!!(S.anc&&S.anc[0]&&S.anc[0].B),
          noRot:(S.anc&&S.anc[0]&&S.anc[0].B)?(S.anc[0]._noRot===true):null,
          mode:PHYS_MODE, ang0:m.angle};
}"""
Q2_READ = r"""()=>{var st=window.__q2;return {done:!!st.done,tr:st.tr,ang0:st.ang0};}"""


def main():
    res = {}
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))

        # ---- Q1 ----
        pg.goto(URL); pg.wait_for_timeout(800)
        i1 = pg.evaluate(Q1_SETUP)
        for _ in range(50):
            pg.wait_for_timeout(100)
            if pg.evaluate("()=>!!window.__q1.done"):
                break
        r1 = pg.evaluate(Q1_READ)
        tr = r1["tr"]
        wKeep = (tr[-1][1] / r1["wInit"]) if tr and r1["wInit"] else float("nan")
        wNoise = 0
        for j in range(1, len(tr)):
            if abs(tr[j][0]) < 2.0 and abs(tr[j][1] - tr[j - 1][1]) > 0.05:
                wNoise += 1
        res["q1"] = {"hasHPR": i1.get("hasHPR"), "wInit": r1["wInit"],
                     "wEnd": tr[-1][1] if tr else None,
                     "wKeep": round(wKeep, 5) if wKeep == wKeep else None,
                     "wNoiseFrames": wNoise, "n": len(tr)}

        # ---- Q2 ----
        pg.goto(URL); pg.wait_for_timeout(800)
        i2 = pg.evaluate(Q2_SETUP)
        for _ in range(50):
            pg.wait_for_timeout(100)
            if pg.evaluate("()=>!!window.__q2.done"):
                break
        r2 = pg.evaluate(Q2_READ)
        tr2 = r2["tr"]
        import math
        a0, a1 = tr2[0], tr2[-1]
        dth = a1[0] - a0[0]
        def offang(row):
            dx, dy = row[1] - row[3], row[2] - row[4]
            return math.degrees(math.atan2(dy, dx)), math.hypot(dx, dy)
        o0, l0 = offang(a0)
        o1, l1 = offang(a1)
        # 相对漂移 = ∠(锚−质心) 的变化 + 方形自转（正常=0；_noRot 时 ≈ −Δθ）
        drift = (o1 - o0) + math.degrees(dth)
        res["q2"] = {"noRot": i2.get("noRot"), "anchored": i2.get("anchored"),
                     "dthDeg": round(math.degrees(dth), 3),
                     "offAngDriftDeg": round(drift, 3),
                     "offLen0": round(l0, 2), "offLen1": round(l1, 2)}

    print("=" * 78)
    print("基线：%s   (%s)" % (LABEL, os.path.basename(HTML)))
    print("=" * 78)
    q1, q2 = res["q1"], res["q2"]
    print("【问1 高中·球滚 2s（起始 ω=%.6f，有 highPureRoll=%s）】" % (q1["wInit"], q1["hasHPR"]))
    print("     末态 ω = %s   保留率 = %s" % (q1["wEnd"], q1["wKeep"]))
    print("     ★噪声下被改写 ω 的帧数 = %d  （>0 = 真实自旋被噪声覆写）" % q1["wNoiseFrames"])
    print("【问2 高中·弹簧连方形（给 0.06 初自转）】noRot=%s" % q2["noRot"])
    print("     方形自转 Δθ = %.3f°" % q2["dthDeg"])
    print("     ★锚点相对质心的方向漂移 = %.3f°  （≈0 正常跟转；≈−Δθ 说明只跟平动）"
          % q2["offAngDriftDeg"])
    print("     锚点距质心 |off|：%.2f → %.2f  （初值应保持 60.0）" % (q2["offLen0"], q2["offLen1"]))
    print("R116E_%s: %s" % (LABEL, json.dumps(res, ensure_ascii=False)))
    if errs:
        print("PAGEERRORS: %s" % errs[:2])
    br.close()


if __name__ == "__main__":
    main()