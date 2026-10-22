# -*- coding: utf-8 -*-
# _diag_r131p.py —— 弹簧自由端端帽「压缩-弹开」判据（手感专项）。
#   场景：水平弹簧单端锚定（固定块），方块沿轴以已知速度撞自由端。
#   判据：
#     ① cmpMax = 最大压缩量（px）—— 形变是否**看得见**
#     ② bounce = 反弹速度 / 入射速度 —— 能量是否还给物体（理想 ≈1，无阻尼）
#     ③ through = 方块是否越过自由端（穿模）
import os, sys
from playwright.sync_api import sync_playwright

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

SETUP = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  if(!grab||grab==null)grab={kind:null};
  PHYS_MODE='high';GRAV=0;
  // 固定块（锚定端）
  var p0=[];for(var k=0;k<4;k++){var a=k/4*6.2832+0.7854;p0.push([500+Math.cos(a)*30,400+Math.sin(a)*30]);}
  var A=mkBoundary(p0,{shape:'poly',closed:true});A.fixed=true;if(A.mb)Matter.Body.setStatic(A.mb,true);
  var S=makeSpring(530,400,690,400);      // e0 吸到 A、e1 自由
  springTryAnchor(S);
  var box=mkBoundary([[800,370],[860,370],[860,430],[800,430]],{shape:'poly',closed:true});   // 自由端外侧
  Matter.Sleeping.set(box.mb,false);
  Matter.Body.setVelocity(box.mb,{x:-6,y:0});    // 360px/s 从右向左撞自由端
  window.__S=S;window.__box=box;window.__A=A;
  return {a0:!!(S.anc[0]&&S.anc[0].B===A),a1:!!(S.anc[1]),len:+S.len.toFixed(1),
          e0:[+S.e0.x.toFixed(1),+S.e0.y.toFixed(1)],e1:[+S.e1.x.toFixed(1),+S.e1.y.toFixed(1)]};
}"""

STEP = r"""()=>{
  var S=window.__S,box=window.__box;
  stepPhysics(1/60);stepMatter(1/60);stepSprings(1/60);stepGravity(1/60);stepField(1/60);
  return {bx:+box.x.toFixed(1),v:+(box.mb.velocity.x*60).toFixed(0),
          cmp:+(S._capCmp||0).toFixed(2),cur:+S.cur.toFixed(1),e1x:+S.e1.x.toFixed(1)};}"""

def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": 1400, "height": 1000})
        pg.goto("file:///" + os.path.abspath(HTML).replace("\\", "/"))
        pg.wait_for_timeout(700)
        r = pg.evaluate(SETUP, {})
        print("setup:", r)
        vmax_in = 0; cmp_max = 0; bounce = 0; through = False
        rows = []
        v_in = None
        for f in range(70):
            m = pg.evaluate(STEP, {})
            if v_in is None and m["v"] > 0: v_in = m["v"]
            if m["v"] > vmax_in: vmax_in = m["v"]
            if m["cmp"] > cmp_max: cmp_max = m["cmp"]
            if m["v"] < 0 and abs(m["v"]) > abs(bounce): bounce = m["v"]
            if m["bx"] < m["e1x"] - 40: through = True   # 穿过自由端
            if f % 7 == 0:
                rows.append(m)
        for m in rows[:9]:
            print("   bx=%7.1f v=%5d cmp=%6.2f cur=%6.1f e1x=%7.1f" % (m["bx"], m["v"], m["cmp"], m["cur"], m["e1x"]))
        print("   判据: 入射=%s  最大压缩=%s px  反弹速度=%s px/s (比=%.2f)  穿透=%s"
              % (vmax_in, cmp_max, bounce, (abs(bounce)/vmax_in if vmax_in else 0), through))
        br.close()
    print("DONE")

main()
