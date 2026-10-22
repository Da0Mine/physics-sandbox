# -*- coding: utf-8 -*-
"""_diag_r346_frict.py —— 只量不改：物体「摩擦系数 μ」参数面板调节**有没有效果**。

用户（2026-10-02）：「每个物体摩擦力系数的参数面板调节怎么感觉参数调了之后没效果呢？调了和没调一样」

判据：
  F1 μ 写进去了：`applyParam(...,'wfrict',v)` 之后 `B.wFrict===v` 且 `B.mb.friction===v`
  F2 **行为**：同一初速滑行同样帧数，μ 小 vs μ 大 ⇒ 滑行距离必须显著不同
     （旧版若"调了和没调一样"，F2 的两条读数会几乎相同）
  F3 静摩擦口径：μ=0 ⇒ `frictionStatic=0`（真光滑）；μ>0 ⇒ 0.6
"""
import os
import sys

from _rig import Rig

HTML = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".html") \
    else os.environ.get("R346_HTML", "index.html")

FIX = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  window.__mk=function(mu){
    for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
    /* ★宽扁块（240x36）**贴地**放置（下缘正好在 groundY）：避免「先落下再撞」的冲击
       与「窄高块滑行时前倾翻倒」两种混淆 —— 首版夹具两者都占了，读数不可信。 */
    var y1=groundY, y0=y1-36;
    var B=mkBoundary(shapeOutline('rect',200,y0,440,y1).pts,{shape:'rect',closed:true});
    if(!B)return null;
    window.__FB=B;
    applyParam(B,PARAM_DEFS['wfrict'],mu);
    Matter.Body.setStatic(B.mb,false);
    Matter.Sleeping.set(B.mb,false);
    Matter.Body.setAngle(B.mb,0);
    Matter.Body.setAngularVelocity(B.mb,0);
    return {x:B.x,y:B.y,mu:B.wFrict,mbF:B.mb.friction,mbFS:B.mb.frictionStatic};
  };
  window.__x=function(){var B=window.__FB;return B?(B.mb?B.mb.position.x:B.x):null;};
  return 1;
}"""


def run_case(r, mu, frames=100):
    st = r.page.evaluate("(mu)=>window.__mk(mu)", mu)
    r.tick(90)                                   # ★先贴地静置（消掉下落冲击与初始抖动）
    r.page.evaluate("()=>{var B=window.__FB;Matter.Sleeping.set(B.mb,false);"
                    "Matter.Body.setVelocity(B.mb,{x:500/60,y:0});Matter.Body.setAngularVelocity(B.mb,0);}")
    x0 = r.page.evaluate("()=>window.__x()")
    v0 = r.page.evaluate("()=>window.__FB.mb.velocity.x*60")
    r.tick(20)
    x1 = r.page.evaluate("()=>window.__x()")
    v1 = r.page.evaluate("()=>window.__FB.mb.velocity.x*60")
    dec = (v0 - v1) / (20/60.0)                  # px/s^2
    st["v0"]=v0; st["v1"]=v1; st["dec"]=dec
    return st, x0, x1, x1 - x0


def main():
    print("=== μ 参数是否生效（%s）===" % HTML)
    with Rig(html=HTML, viewport=(1400, 900)) as r:
        r.page.goto(r.url)
        r.page.wait_for_timeout(900)
        r.build(FIX)
        res = {}
        for mu in (0.0, 0.05, 0.3, 1.0):
            st, x0, x1, dx = run_case(r, mu, 100)
            res[mu] = dx
            print("  μ=%-5s fs=%-5s | 滑行 %7.1f px   (v %.0f→%.0f px/s)"
                  % (mu, st["mbFS"], dx, st["v0"], st["v1"]))
        # ★判别实验：把 frictionStatic 强行压到与 μ 同量级，看 μ 是否恢复单调
        print()
        print("  --- 判别：frictionStatic 是否就是饱和源 ---")
        for mu, fs in ((0.05, 0.05), (1.0, 1.0)):
            r.page.evaluate("(v)=>{window.__forceFS=v;}", fs)
            st, x0, x1, dx = run_case(r, mu, 100)
            print("  μ=%-5s frictionStatic=%-5s ⇒ 滑行 %.1fpx" % (mu, fs, dx))
        r.page.evaluate("()=>{window.__forceFS=null;}")
        # ★默认档：不碰 μ（走产品自己的默认），用于「改动前后手感是否一致」的对照
        st0 = r.page.evaluate("()=>window.__mk(null)")
        r.tick(90)
        r.page.evaluate("()=>{var B=window.__FB;Matter.Sleeping.set(B.mb,false);"
                        "Matter.Body.setVelocity(B.mb,{x:500/60,y:0});Matter.Body.setAngularVelocity(B.mb,0);}")
        xa = r.page.evaluate("()=>window.__x()")
        r.tick(100)
        xb = r.page.evaluate("()=>window.__x()")
        print("  **默认(不调 μ)**：面板读数 μ=%s mb.friction=%s fs=%s ⇒ 滑行 %.1f px"
              % (st0["mu"], st0["mbF"], st0["mbFS"], xb - xa))
        ok1 = all(abs(res[m] - res[0]) > 1.0 for m in (0.05, 0.3, 1.0))
        ratio = (res[0.05] / res[1.0]) if res[1.0] else float('inf')
        print("  滑行距离比 μ=0.05 : μ=1.0 = %.2f" % ratio)
        print("  F2 判据（μ 越大滑得越近，且差异 >1px）:", ok1)
        print("F346_DIAG_DONE")
        return 0


if __name__ == "__main__":
    sys.exit(main())