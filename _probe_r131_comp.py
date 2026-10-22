# -*- coding: utf-8 -*-
# _probe_r131_comp.py —— 复合体（parts=17 墨迹）上 setAngle / setPosition 的副作用标定。
#   动机：泵只出现在**墨迹复合体**臂（方块 parts=1 从不泵）；_probe_r131_setangle 已确认
#         单体上两参 API 是「纯瞬移」（prev 同步位移、ω 不变）。复合体的 angle/position
#         是 parts 的合成，Matter 的 Body.setAngle/setPosition 要走 parts 循环 + 重算
#         inertia/bounds ⇒ 很可能**顺带改了 ω**（这就是 ω 无接触却每帧变的真凶）。
#   判据：给复合体 ω=0.1，分别（a）只 setAngle(+0.05)（b）只 setPosition(+5,0)，跑一帧，
#         量 ω 与总转角/总位移是否偏离单体基线（0.15 / 5.1、ω 恒 0.1）。
# 用法：python _probe_r131_comp.py [html]
import os, sys
from playwright.sync_api import sync_playwright

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

JS = r"""(cfg)=>{
  var mkBody=function(compound){
    for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
    var pts=[],B;
    if(compound){
      for(var k=0;k<17;k++){var t=k/16;pts.push([540+120*t+Math.sin(t*6.2832*2)*8,460+Math.cos(t*6.2832*2)*3]);}
      B=mkBoundary(pts,{closed:false});
    }else{
      for(k=0;k<4;k++){var a=k/4*6.2832+0.7854;pts.push([600+Math.cos(a)*80,460+Math.sin(a)*80]);}
      B=mkBoundary(pts,{shape:'poly',closed:true});
    }
    Matter.Sleeping.set(B.mb,false);
    return B;};
  var out={parts:0,mass:0};
  var B=mkBody(cfg.compound);
  out.parts=B.mb.parts.length; out.mass=+B.mb.mass.toFixed(3);
  out.inertia=+B.mb.inertia.toFixed(3); out.invInertia=+B.mb.inverseInertia.toFixed(4);
  // (a) 纯物理：ω=0.1 跑一帧
  Matter.Body.setAngularVelocity(B.mb,0.1);
  var a0=B.mb.angle;stepMatter(1/60);
  out.base_dAng=+(B.mb.angle-a0).toFixed(4); out.base_av=+B.mb.angularVelocity.toFixed(4);
  // (b) ω=0.1 + setAngle(+0.05)
  B=mkBody(cfg.compound);
  Matter.Body.setAngularVelocity(B.mb,0.1);
  a0=B.mb.angle;
  Matter.Body.setAngle(B.mb,a0+0.05);
  out.setA_av_immediately=+B.mb.angularVelocity.toFixed(4);
  stepMatter(1/60);
  out.setA_dAng=+(B.mb.angle-a0).toFixed(4); out.setA_av=+B.mb.angularVelocity.toFixed(4);
  // (c) ω=0.1 + setPosition(+5,0)  ← 关键：平移修正会不会动 ω？
  B=mkBody(cfg.compound);
  Matter.Body.setAngularVelocity(B.mb,0.1);
  var x0=B.mb.position.x;
  Matter.Body.setPosition(B.mb,{x:x0+5,y:B.mb.position.y});
  out.setP_av_immediately=+B.mb.angularVelocity.toFixed(4);
  var a1=B.mb.angle;
  stepMatter(1/60);
  out.setP_dx=+(B.mb.position.x-x0).toFixed(4);
  out.setP_dAng=+(B.mb.angle-a1).toFixed(4);
  out.setP_av=+B.mb.angularVelocity.toFixed(4);
  return out;
}"""

with sync_playwright() as p:
    br = p.chromium.launch()
    pg = br.new_page(viewport={"width": 1400, "height": 1000})
    pg.goto("file:///" + os.path.abspath(HTML).replace("\\", "/"))
    pg.wait_for_timeout(600)
    for comp in (False, True):
        r = pg.evaluate(JS, {"compound": comp})
        print("----- %s (parts=%d, m=%s, I=%s, 1/I=%s) -----" %
              ("复合体墨迹" if comp else "单体方块", r["parts"], r["mass"], r["inertia"], r["invInertia"]))
        print("  (a) 纯物理 ω=0.1：一帧转角 %.4f   ω %.4f" % (r["base_dAng"], r["base_av"]))
        print("  (b) +setAngle(0.05)：立即 ω %.4f → 一帧转角 %.4f  ω %.4f"
              % (r["setA_av_immediately"], r["setA_dAng"], r["setA_av"]))
        print("  (c) +setPosition(+5)：立即 ω %.4f → 一帧位移 %.4f  一帧转角 %.4f  ω %.4f"
              % (r["setP_av_immediately"], r["setP_dx"], r["setP_dAng"], r["setP_av"]))
    br.close()
print("DONE")
