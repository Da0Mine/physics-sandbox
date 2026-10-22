# -*- coding: utf-8 -*-
# _probe_r131_setangle.py —— 标定 product 用的 Matter.Body.setAngle(mb, th)（两参）语义。
#   两种可能：
#   A) anglePrev += delta（速度不受影响）⇒ 修正是一次「纯瞬移」，下一帧 ω 仍 = 物理值，
#      一帧总转角 = Δθ(修正) + ω(物理)。
#   B) anglePrev 不动 ⇒ 下一帧 Matter 用 (angle−anglePrev) 反算 ω，修正**自动**变成角速度
#      （XPBD 的味道）⇒ 一帧总转角 = Δθ + (ω + Δθ)  ← 修正被"吃进"速度又多走一遍。
#   判据：给 ω=0.1（rad/帧），再 setAngle(+0.05)，跑一帧，量总转角：
#      A ⇒ 0.15   B ⇒ 0.20
# 用法：python _probe_r131_setangle.py [html]
import os, sys
from playwright.sync_api import sync_playwright

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

JS = r"""()=>{
  var mk=function(){
    for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
    var pts=[];for(var k=0;k<4;k++){var a=k/4*6.2832+0.7854;pts.push([600+Math.cos(a)*80,400+Math.sin(a)*80]);}
    var B=mkBoundary(pts,{shape:'poly',closed:true});
    Matter.Sleeping.set(B.mb,false);return B;};
  var out={};
  // 1) 纯物理基线：ω=0.1 跑一帧
  var B=mk();Matter.Body.setAngularVelocity(B.mb,0.1);
  var a0=B.mb.angle;stepMatter(1/60);
  out.base=+(B.mb.angle-a0).toFixed(4);
  // 2) ω=0.1 + setAngle(+0.05) 两参，跑一帧
  B=mk();Matter.Body.setAngularVelocity(B.mb,0.1);
  a0=B.mb.angle;
  var prevBefore=B.mb.anglePrev;
  Matter.Body.setAngle(B.mb,a0+0.05);
  out.prevShift=+((B.mb.anglePrev-prevBefore)).toFixed(4);   // =0.05 ⇒ A；=0 ⇒ B
  out.angAfterSet=+(B.mb.angle-a0).toFixed(4);
  var a1=B.mb.angle;
  stepMatter(1/60);
  out.total=+(B.mb.angle-a0).toFixed(4);                      // A⇒0.15  B⇒0.20
  out.avRead=+B.mb.angularVelocity.toFixed(4);
  // 3) 顺带标定 setPosition 两参（同理）
  B=mk();Matter.Body.setVelocity(B.mb,{x:0.1,y:0});
  var x0=B.mb.position.x,px0=B.mb.positionPrev.x;
  Matter.Body.setPosition(B.mb,{x:x0+5,y:B.mb.position.y});
  out.prevShiftPos=+((B.mb.positionPrev.x-px0)).toFixed(4);
  stepMatter(1/60);
  out.totalPos=+(B.mb.position.x-x0).toFixed(4);              // A⇒5.1  B⇒10.1
  return out;
}"""

with sync_playwright() as p:
    br = p.chromium.launch()
    pg = br.new_page(viewport={"width": 1400, "height": 1000})
    pg.goto("file:///" + os.path.abspath(HTML).replace("\\", "/"))
    pg.wait_for_timeout(600)
    r = pg.evaluate(JS, {})
    print("纯物理一帧转角 base      =", r["base"])
    print("setAngle 后 anglePrev 位移 =", r["prevShift"], " (0.05⇒A 纯瞬移 / 0⇒B 自动吃进速度)")
    print("setAngle 后 ω 读回        =", r["avRead"])
    print("一帧总转角 total          =", r["total"], " (0.15⇒A / 0.20⇒B)")
    print("setPosition 后 positionPrev 位移 =", r["prevShiftPos"], " 一帧总位移 =", r["totalPos"], " (5.1⇒A / 10.1⇒B)")
    br.close()
print("DONE")
