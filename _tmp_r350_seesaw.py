# -*- coding: utf-8 -*-
"""_tmp_r350_seesaw.py —— 跷跷板「固定三角后整体抽搐 / 切高中更严重」的本地最小复现。

录屏证据（rec_2026-10-02-10-47-37.json，mode=high，902 帧）：
  · 只读字段口径已在产品 recSnap() 里确认：x/y=mb.position、vx/vy=mb.velocity*60、
    w=mb.angularVelocity*60（rad/s）、a=mb.angle（rad）、fx=B.fixed、st=mb.isStatic。
  · 场景 = 4 体：id1 三角形（fx=1,st=1，固定）、id2 板（m≈19.95）、id3 铰链（hinge=1、
    len=0、anc=[1,1]→ancI=[1,2] 把**三角与板**钉在同一个点）、id0 无关残留。
  · uni 段（t≤11600）：板几乎静止（a 3.36°→2.78° 缓慢蠕动）。
  · ⚡ 切 high 后 0.3s 内板被抬起 16px 并转到 −9°，随后进入**周期恒定的自维持极限环**
    （a∈[−10.06°,−8.25°]、x∈[797.7,803.2]、y∈[521.9,532.0]，周期 24 帧 = 0.4s），
    连续 3.3s 不衰减 ⇒ 就是用户说的「整体抽搐」，且**只在高中模式出现**。

本夹具按录屏几何重建（三角顶点 = 销，板的重心在销右侧 ≈88px、销在板底边）：
  阶段 1：uni 模式静置 → 量板的 θ/x/y 是否收住；
  阶段 2：点产品「高中」按钮（走真实处理器）→ 再静置 → 量是否出现自维持振荡。

只读，不改 index.html。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

FIX = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  for(var j=freeL.length-1;j>=0;j--){try{killLetter(freeL[j]);}catch(e){}}
  TIME_SCALE=1;
  ensureMatter();
  var gY=groundY;
  var px=700, apexY=gY-96;                      // 销 = 三角顶点
  var tri=mkBoundary([[px,apexY],[px+66,gY-6],[px-66,gY-6]],{shape:'poly',closed:true});
  if(!tri)return {err:'tri null'};
  tri.fixed=true;
  try{Matter.Body.setStatic(tri.mb,true);}catch(e){}
  Matter.Sleeping.set(tri.mb,false);
  Matter.Body.setAngle(tri.mb,0);tri.th=0;
  Matter.Body.setPosition(tri.mb,{x:tri.mb.position.x,y:tri.mb.position.y});
  /* 板：420×26，销在底边、距板心 88px ⇒ 板心 = 销 + (88, -13) */
  var L=420,T=26;
  var cx=px+88, cy=apexY-13;
  var plank=mkBoundary([[cx-L/2,cy-T/2],[cx+L/2,cy-T/2],[cx+L/2,cy+T/2],[cx-L/2,cy+T/2]],
                       {shape:'poly',closed:true});
  if(!plank)return {err:'plank null'};
  plank.th=0;Matter.Body.setAngle(plank.mb,0);
  Matter.Sleeping.set(plank.mb,false);
  /* 铰链：两端都落在销上 */
  var H=makeHinge(px,apexY);
  H.anc[0]={B:tri};springAnchorOffset(H,0);
  H.anc[1]={B:plank};springAnchorOffset(H,1);
  refreshSpringGeom(H);
  ensureMatter();
  try{if(H.mb)Matter.Sleeping.set(H.mb,false);}catch(e){}
  window.__T=tri;window.__P=plank;window.__H=H;
  var q=[];for(var k=0;k<bodies.length;k++){var B2=bodies[k];
    q.push({i:k,k:B2.kind,s:B2.wshape,fx:B2.fixed?1:0,st:B2.mb&&B2.mb.isStatic?1:0,
            x:+B2.x.toFixed(1),y:+B2.y.toFixed(1)});}
  return {ok:true,gY:gY,px:px,apexY:apexY,tri:{x:+tri.x.toFixed(1),y:+tri.y.toFixed(1)},
          plank:{x:+plank.x.toFixed(1),y:+plank.y.toFixed(1)},
          Hx:+H.e0.x.toFixed(1),Hy:+H.e0.y.toFixed(1),bodyList:q,
          mode0:PHYS_MODE};}"""

SAMPLE = r"""()=>{
  var P=window.__P,H=window.__H,T=window.__T;
  var d=Math.hypot(H.e0.x-H.e1.x,H.e0.y-H.e1.y);
  return {mode:PHYS_MODE,
          th:+(P.th||0).toFixed(5),thDeg:+((P.th||0)*57.29578).toFixed(3),
          x:+P.x.toFixed(2),y:+P.y.toFixed(2),
          w:+((P.mb?P.mb.angularVelocity:0)*60).toFixed(4),
          vx:+((P.mb?P.mb.velocity.x:0)*60).toFixed(2),
          vy:+((P.mb?P.mb.velocity.y:0)*60).toFixed(2),
          air:P.mb?+(P.mb.frictionAir||0).toFixed(5):null,
          mu:P.mb?+(P.mb.friction||0).toFixed(4):null,
          con:!!H._hcon,hconOn:!!P._hconOn,
          pinErr:+d.toFixed(3),
          triTh:+(T.th||0).toFixed(4),triX:+T.x.toFixed(2),triY:+T.y.toFixed(2)};}"""

SWITCH = r"""()=>{
  var b=document.querySelector('.sbtn[data-mode="high"]');
  if(!b)return {err:'no btn'};
  b.click();
  return {mode:PHYS_MODE};}"""


def main():
    print("=" * 104)
    print("_tmp_r350_seesaw —— 跷跷板：固定三角 + 铰接板，uni 静置 vs 切高中")
    print("=" * 104)
    with Rig(html=HTML, viewport=(1400, 900)) as r:
        pg = r.page
        print("[setup] %s" % r.build(FIX))
        print("\n--- 阶段 1：大学(uni) 静置 ---")
        prev = None
        for k in range(12):
            r.tick(30)
            s = pg.evaluate(SAMPLE)
            print("  t=%4.1fs  th=%+8.3f°  pos=(%8.2f,%8.2f)  ω=%+8.4f  v=(%+8.2f,%+8.2f)"
                  "  pinErr=%5.2f  con=%s  air=%s" % ((k + 1) * 0.5, s["thDeg"], s["x"], s["y"],
                  s["w"], s["vx"], s["vy"], s["pinErr"], s["con"], s["air"]))
            prev = s
        uni = prev
        print("  uni 末态：th=%+0.3f°  x=%0.2f y=%0.2f" % (uni["thDeg"], uni["x"], uni["y"]))

        print("\n--- 切高中 ---")
        print("  %s" % pg.evaluate(SWITCH))
        print("\n--- 阶段 2：高中(high) 静置 ---")
        series = []
        for k in range(24):
            r.tick(15)
            s = pg.evaluate(SAMPLE)
            series.append(s)
            print("  t=%4.2fs  th=%+8.3f°  pos=(%8.2f,%8.2f)  ω=%+8.4f  v=(%+8.2f,%+8.2f)"
                  "  pinErr=%5.2f  air=%s  mu=%s" % ((k + 1) * 0.25, s["thDeg"], s["x"], s["y"],
                  s["w"], s["vx"], s["vy"], s["pinErr"], s["air"], s["mu"]))

        # 末 8 点（2s）判自维持振荡
        tail = series[-8:]
        ths = [t["thDeg"] for t in tail]
        amp = max(ths) - min(ths)
        print("\n--- 判定 ---")
        print("  高中末 2s 内 θ 极差 = %.3f°（max %+.3f / min %+.3f）" % (amp, max(ths), min(ths)))
        xs = [t["x"] for t in tail]
        ys = [t["y"] for t in tail]
        print("  高中末 2s 内 x 极差 = %.2fpx、y 极差 = %.2fpx" % (max(xs) - min(xs), max(ys) - min(ys)))
        print("  uni 末态 θ = %+.3f°，高中末态 θ = %+.3f°（位移 %.2fpx）"
              % (uni["thDeg"], tail[-1]["thDeg"],
                 ((tail[-1]["x"] - uni["x"]) ** 2 + (tail[-1]["y"] - uni["y"]) ** 2) ** 0.5))
        print("  是否自维持（θ 极差 > 0.5° 视为抽搐）= %s" % (amp > 0.5))
        print("TMP_R350_DONE")


main()
