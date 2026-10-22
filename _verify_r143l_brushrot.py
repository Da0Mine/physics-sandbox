# -*- coding: utf-8 -*-
"""_verify_r143l_brushrot.py —— R143-l ⑧ 守卫：**拖动画笔图案时，旋转快慢按质量分布算**。

用户逐字（2026-10-16 第六批）：
> 「还有拖动那个画笔画出来的图案时，是**精确按照质量分布**来计算其角度吗（如果不是，请修改）」

产品现状（`stepMatter` 的「拖拽悬摆」，R66 起）：
    平衡角 thEq = −π/2 − atan2(gly, glx)              ← 一阶矩（质心），一直是对的
    逼近速率 k：**改前**是 `clamp(4 + 6·|抓点−质心|/half, 4, 10)` —— **完全不含转动惯量**；
                **改后**是复摆角频率 ω = √( g·d / (I/m + d²) )，
                `I/m` 取 `B.bndI / B.bndM`（`mkBoundary` 的"线密度沿墨线均匀分布"口径）。

判据（真鼠标按住 L 形笔画的角、**指针不动**，页面内逐帧采 θ(t)，指数拟合出有效速率 k）：
  P0 前提：两档的解析 ω 都落在产品 clamp 的 [1.5, 14] 内（被夹住的话这条判据就测不到东西）
  P1 前提：起点的力臂 > 门②死区（否则 `canRot66` 为假、根本不转）
  R1 小档（尺寸 1×）：|k − ω| / ω < 15%
  R2 大档（尺寸 2×）：|k − ω| / ω < 15%
  R3 ★**判别力所在**：两档之比 k₁/k₂ 应 ≈ √2 = 1.4142（几何相似 ⇒ 惯量 ×4、d ×2 ⇒ ω ÷√2）
     ——**改前**这个比值实测 **1.03**（两档几乎一样快）⇒ 正是用户说的"没有按质量分布"。
  R4 拟合质量：最大对数残差 < 0.15（单指数假设成立才谈得上"速率"）

★口径细节（都是踩过的）：
  · 采样必须在**页面内**（rAF）而不是 Python 往返：往返一次 10~30ms、抖动大，而这个交互的
    时间常数只有 ~0.1s ⇒ 往返采样只能拿到 4~5 个有效点。
  · 只取**力臂 > 2.5×死区**的早期段：`canRot66` 门②要求 `lever > DRAG_ROT_DEADBAND×half`，
    一旦收敛到接近平衡角、力臂掉进死区，旋转就**停住**（这是"平衡区不拖转"的既定设计，
    不是 bug）⇒ 用末端值拟合等于在量一个"早就停了的信号"。
  · 平衡角用**页面自己算的那个**（`thEq` 从采样里带回来），不另算一遍。

★负对照（判据的牙）：`backups/index_20261015_R143k_envfix_2d942763.html`（改前版本）
  ⇒ 实测 k₁=11.14 / k₂=10.79 ⇒ **比值 1.03**、相对偏差 **124% / 207%** ⇒ R1/R2/R3 全红。

运行：`python _verify_r143l_brushrot.py [html]`     末行：`R143L_BRUSHROT_ALL_OK: True`
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
VW, VH = 1400, 900

SETUP = r"""(a)=>{
  try{if(typeof clearAll==='function')clearAll();}catch(e){}
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];try{removeMatterBody(b);}catch(e){}bodies.splice(i,1);}
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  TIME_SCALE=1;PHYS_MODE='uni';
  var P=[[-a,-a],[-a,a],[a,a]];                 /* L 形开链笔画（与画笔产出的体同源） */
  var B=mkBoundary(P,{shape:'poly',closed:false});
  if(!B)return {err:'no-body'};
  B.__id='pen';
  B.x=640;B.y=200;B.th=0;
  Matter.Body.setPosition(B.mb,{x:B.x,y:B.y});
  Matter.Body.setAngle(B.mb,0);
  Matter.Body.setVelocity(B.mb,{x:0,y:0});
  Matter.Body.setAngularVelocity(B.mb,0);
  window.__B=B;
  var lp=[1.5*a,0.5*a];                          /* 抓最远的顶点：力臂足够过门② */
  var c=Math.cos(B.th||0),s=Math.sin(B.th||0);
  var wx=B.x+lp[0]*c-lp[1]*s, wy=B.y+lp[0]*s+lp[1]*c;
  var d=Math.hypot(lp[0],lp[1]);
  var Iu=B.bndI/B.bndM;
  var IuP=Iu+d*d;
  var om=Math.sqrt((GRAV||2600)*d/IuP);
  var half=Math.max(B.hw||30,B.hh||24);
  var lever=Math.abs(lp[0]*c-lp[1]*s);
  window.__SAMP=[];window.__SAMPON=false;
  function _tick(){
    var S=window.__SAMP;
    if(window.__SAMPON&&__B&&!__B.dead){
      var c2=Math.cos(__B.th||0),s2=Math.sin(__B.th||0);
      var gx=(grab&&grab.glx)||0,gy=(grab&&grab.gly)||0;
      var hl=Math.max(__B.hw||30,__B.hh||24);
      S.push([performance.now(),__B.th,Math.abs(gx*c2-gy*s2),
              DRAG_ROT_DEADBAND*hl,-Math.PI/2-Math.atan2(gy,gx),
              (grab&&grab.kind)?grab.kind:null]);
    }
    if(typeof requestAnimationFrame==='function')requestAnimationFrame(_tick);
  }
  requestAnimationFrame(_tick);
  return {ok:true,a:a,grabPt:[+wx.toFixed(2),+wy.toFixed(2)],
          d:+d.toFixed(3),Iu:+Iu.toFixed(2),IuP:+IuP.toFixed(2),
          omega:+om.toFixed(4),gate:+lever.toFixed(1),
          gateLim:DRAG_ROT_DEADBAND*half,
          kLegacy:+Math.min(10,Math.max(4,4+6*d/half)).toFixed(3)};
}"""


def run_one(s, pg, a):
    pg.goto(s.url)
    pg.wait_for_timeout(700)
    st = pg.evaluate(SETUP, a)
    if st.get("err"):
        s.chk("P·a=%d 夹具" % a, False, st["err"])
        return None
    s.chk("P1·a=%-3d 前提：起点力臂 %.2f > 门②死区 %.2f（否则根本不转）"
          % (a, st["gate"], st["gateLim"]), st["gate"] > st["gateLim"], "")
    s.chk("P0·a=%-3d 前提：解析 ω=%.3f 在产品 clamp[1.5,14] 内（不被夹才测得到）"
          % (a, st["omega"]), 1.5 < st["omega"] < 14.0, "I/m=%.1f d=%.1f" % (st["Iu"], st["d"]))
    gp = st["grabPt"]
    pg.mouse.move(gp[0], gp[1])
    pg.wait_for_timeout(60)
    pg.evaluate("()=>{window.__SAMP=[];window.__SAMPON=true;}")
    pg.mouse.down()
    pg.wait_for_timeout(700)
    samp = pg.evaluate("()=>{window.__SAMPON=false;return window.__SAMP;}")
    pg.mouse.up()
    pg.wait_for_timeout(60)
    rows = [r for r in samp if r[5] == "body"]
    if len(rows) < 8:
        s.chk("R·a=%d 抓取建立" % a, False, "采样仅 %d 点" % len(rows))
        return None
    thEq, gate = rows[0][4], rows[0][3]
    xs, ys = [], []
    for (t, th, lev, g, teq, gk) in rows:
        if lev <= 2.5 * g:
            continue
        e = abs(teq - th)
        if e < 2e-3:
            continue
        xs.append((t - rows[0][0]) / 1000.0)
        ys.append(math.log(e))
    if len(xs) < 5:
        s.chk("R·a=%d 有效拟合点" % a, False, "仅 %d 点（门②窗口太窄）" % len(xs))
        return None
    n = len(xs); mx = sum(xs) / n; my = sum(ys) / n
    sxx = sum((v - mx) ** 2 for v in xs)
    kf = -sum((xs[i] - mx) * (ys[i] - my) for i in range(n)) / sxx if sxx > 0 else float("nan")
    res = max(abs(ys[i] - (my + (-kf) * (xs[i] - mx))) for i in range(n))
    err = abs(kf - st["omega"]) / st["omega"]
    print("        a=%-3d 采样 %d 点（有效 %d，时段 %.3f~%.3f s）｜ 解析 ω=%.4f  实测 k=%.4f "
          "⇒ 偏差 %.1f%%（旧口径 %.2f）" % (a, len(rows), n, xs[0], xs[-1], st["omega"], kf,
                                            100 * err, st["kLegacy"]))
    s.chk("R·a=%-3d 有效速率跟着质量分布走：|k−ω|/ω < 15%%" % a, err < 0.15,
          "k=%.4f ω=%.4f 偏差 %.1f%%" % (kf, st["omega"], 100 * err))
    s.chk("R4·a=%-3d 拟合质量：最大对数残差 < 0.15（单指数假设成立）" % a, res < 0.15,
          "残差 %.4f" % res)
    return kf


def main():
    with Suite(html=HTML, viewport=(VW, VH)) as s:
        pg = s.page
        k1 = run_one(s, pg, 50)
        print()
        k2 = run_one(s, pg, 100)
        print()
        if k1 and k2 and k2 > 0:
            ratio = k1 / k2
            print("      ═══ 判别力所在 ═══  两档之比 k₁/k₂ = %.4f（几何相似 ⇒ 应 ≈ √2 = 1.4142）"
                  % ratio)
            s.chk("R3 ★几何相似的两档（尺寸 ×2）⇒ 速率之比 ≈ √2（改前实测只有 1.03）",
                  1.28 <= ratio <= 1.55, "实测 %.4f" % ratio)
        else:
            s.chk("R3 两档对账", False, "有一档没跑出来")
        print()
        s.chk("Z 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
        if s.failed:
            print("  失败断言：%s" % s.failed)
        print("R143L_BRUSHROT_ALL_OK: %s" % (not s.failed))


if __name__ == "__main__":
    main()
