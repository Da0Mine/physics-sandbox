# -*- coding: utf-8 -*-
# _probe_r131_unit.py —— Matter angularVelocity 单位标定（M4 系数到底该是 0.25 / 1 / 4）。
#   疑点：R131-9 我写的是 Δω = Δθ * ROD_SUB_DT * 60 = Δθ*0.25。而按「Δθ 发生在一个 1/240
#         子步内 ⇒ 角速度 = Δθ/dt」推，应该是 Δθ/(60*ROD_SUB_DT) = Δθ*4（转成 Matter 的
#         rad/基础步 口径）。实测之前不能靠记忆定系数。
#   标定法：给一个自由刚体 setAngularVelocity(X)，然后 stepMatter(1/60)（内部 240Hz 子步），
#         量 ①一帧实际转过的角度 dAng；②读回的 angularVelocity 值。
#         ⇒ 若 dAng ≈ X     ⇒ X 的单位是「rad/帧(1/60s)」
#         ⇒ 若 dAng ≈ X/4   ⇒ X 的单位是「rad/基础步」但被 deltaTime 缩放成 per-substep
#   推论：若一帧有 4 个子步、每子步位置相位转 Δθ_sub，则一帧总转 4Δθ_sub ⇒
#         每子步应补的 Matter 单位量 = Δθ_sub * (1 / (dAng_per_unit_X))。
# 用法：python _probe_r131_unit.py [html]
import os, sys
from playwright.sync_api import sync_playwright

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

CAL = r"""(X)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  var pts=[];for(var k=0;k<4;k++){var a=k/4*6.2832+0.7854;pts.push([600+Math.cos(a)*80,400+Math.sin(a)*80]);}
  var B=mkBoundary(pts,{shape:'poly',closed:true});
  Matter.Body.setStatic(B.mb,false);
  Matter.Sleeping.set(B.mb,false);
  Matter.Body.setAngularVelocity(B.mb,X);
  var a0=B.mb.angle, av0=B.mb.angularVelocity;
  stepMatter(1/60);                       // 一帧 = 4 个 240Hz 子步
  var d1=B.mb.angle-a0, av1=B.mb.angularVelocity;
  stepMatter(1/60);
  var d2=B.mb.angle-a0, av2=B.mb.angularVelocity;
  // 单独看：stepMatter 内部到底跑几个子步（用线速度同步标定）
  Matter.Body.setVelocity(B.mb,{x:X,y:0});
  var x0=B.mb.position.x;
  stepMatter(1/60);
  var dx=B.mb.position.x-x0;
  return {X:X, dAng1:+d1.toFixed(6), dAng2:+d2.toFixed(6),
          av0:+av0.toFixed(6), av1:+av1.toFixed(6), av2:+av2.toFixed(6),
          v_per_X:+(dx/X).toFixed(4)};
}"""

def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": 1400, "height": 1000})
        pg.goto("file:///" + os.path.abspath(HTML).replace("\\", "/"))
        pg.wait_for_timeout(600)
        for X in (0.1, 0.4):
            r = pg.evaluate(CAL, X)
            print("X=%s  一帧转角 dAng1=%.6f  两帧 dAng2=%.6f  | 读回 av0=%.6f av1=%.6f av2=%.6f | 线速度 dx/X=%.4f"
                  % (r["X"], r["dAng1"], r["dAng2"], r["av0"], r["av1"], r["av2"], r["v_per_X"]))
            print("      ⇒ dAng1/X = %.4f  （=1 表示 X 的单位是 rad/帧；=0.25 表示 rad/基础步被缩放）" % (r["dAng1"] / X))
        br.close()
    print("DONE")

main()
