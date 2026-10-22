# -*- coding: utf-8 -*-
"""诊断（不入册）：⑧ 拖动画笔图案时，旋转角度**是不是按质量分布**算的。

用户逐字（2026-10-16，第六批）：「还有拖动那个画笔画出来的图案时，是**精确按照质量分布**来
计算其角度吗（如果不是，请修改）」。

产品现状（index.html:17049 起，R66 的「拖拽悬摆」）：
    平衡角  thEq = −π/2 − atan2(gly, glx)            ← 只依赖抓点方向（一阶矩 = 质心）✓
    逼近速率 k  = clamp(4 + 6·|抓点−质心|/half, 4, 10)  ← **完全不含惯量 I（二阶矩）**
⇒ 平衡角确实是「按质量分布」（质心由线密度加权算出来），但**转得多快**与质量分布无关：
   几何相似的两个图案（放大 2 倍）会得到**一模一样**的 k，而物理上 ω ∝ 1/√(I/m + d²) 应当减半。

本探针 = **真鼠标**按住 L 形笔画的角、指针不动，采 2.5s 的 θ(t) 曲线，指数拟合出有效速率 k，
与解析值 ω = √(g·d / (I/m + d²)) 对账。两档尺寸（a=50 / a=100，几何相似）：
    · 改前：k₁ == k₂（都被夹在 10）且离 ω 很远
    · 改后：k₁/k₂ ≈ 1.414 且 |k−ω|/ω 小

I/m 的**真源**取 `B.bndI / B.bndM`（`mkBoundary` 按「线的均匀线密度」算的极二阶矩与总长），
不是 Matter 的 `mb.inertia`（它是库的 4 倍几何惯量，R121 只把圆那一支修回物理值）。

末行：`R143L_BRUSHROT_MEASURED: True`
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
  /* L 形开链笔画（与画笔产出的体完全同源：shape:'poly', closed:false） */
  var P=[[-a,-a],[-a,a],[a,a]];
  var B=mkBoundary(P,{shape:'poly',closed:false});
  if(!B)return {err:'no-body'};
  B.__id='pen';
  B.x=640;B.y=200;B.th=0;
  Matter.Body.setPosition(B.mb,{x:B.x,y:B.y});
  Matter.Body.setAngle(B.mb,0);
  Matter.Body.setVelocity(B.mb,{x:0,y:0});
  Matter.Body.setAngularVelocity(B.mb,0);
  window.__B=B;
  /* 抓点取**最远的顶点**（本地 (3a/2, a/2) ⇒ 到质心 1.581a，力臂足够过 DRAG_ROT_DEADBAND×half） */
  var lp=[1.5*a,0.5*a];
  var c=Math.cos(B.th||0),s=Math.sin(B.th||0);
  var wx=B.x+lp[0]*c-lp[1]*s, wy=B.y+lp[0]*s+lp[1]*c;
  var d=Math.hypot(lp[0],lp[1]);
  var Iu=B.bndI/B.bndM;                       /* 单位质量绕质心的惯量（线密度口径） */
  var IuP=Iu+d*d;                             /* 绕抓点（平行轴，单位质量） */
  var om=Math.sqrt((GRAV||2600)*d/IuP);
  var thEq=-Math.PI/2-Math.atan2(lp[1],lp[0]);
  var half=Math.max(B.hw||30,B.hh||24);
  var lever=Math.abs(lp[0]*c-lp[1]*s);
  /* ★★页面内 rAF 采样器（**不要**用 Python 往返采样）：往返一次 10~30ms、抖动大，
     而这个交互的时间常数只有 ~0.1s（k≈10）—— 用往返采样只能拿到 4~5 个有效点。
     每帧记录 [t, th, lever, gate, thEq, grab.kind]，拟合时再筛掉「门②已失效」的段。 */
  window.__SAMP=[];window.__SAMPON=false;
  function _tick(){
    var S=window.__SAMP;
    if(window.__SAMPON&&__B&&!__B.dead){
      var c2=Math.cos(__B.th||0),s2=Math.sin(__B.th||0);
      var gx=(grab&&grab.glx)||0,gy=(grab&&grab.gly)||0;
      var lev=Math.abs(gx*c2-gy*s2);
      var hl=Math.max(__B.hw||30,__B.hh||24);
      S.push([performance.now(),__B.th,lev,DRAG_ROT_DEADBAND*hl,
              -Math.PI/2-Math.atan2(gy,gx),(grab&&grab.kind)?grab.kind:null]);
    }
    if(typeof requestAnimationFrame==='function')requestAnimationFrame(_tick);
  }
  requestAnimationFrame(_tick);
  return {ok:true,a:a,grabPt:[+wx.toFixed(2),+wy.toFixed(2)],
          d:+d.toFixed(3),Iu:+Iu.toFixed(2),IuP:+IuP.toFixed(2),
          omega:+om.toFixed(4),thEq:+thEq.toFixed(4),th0:+(B.th||0).toFixed(4),
          half:+half.toFixed(2),lever:+lever.toFixed(3),
          gateLever:DRAG_ROT_DEADBAND*half,gateOK:lever>DRAG_ROT_DEADBAND*half,
          kLegacy:+Math.min(10,Math.max(4,4+6*d/half)).toFixed(3),
          bndM:+B.bndM.toFixed(2),bndI:+B.bndI.toFixed(2),
          mbM:+B.mb.mass.toFixed(4),mbI:+B.mb.inertia.toFixed(3)};
}"""

TH = r"""()=>{var B=window.__B;
  var c=Math.cos(B.th||0),s=Math.sin(B.th||0);
  var glx=(grab&&grab.glx)||0,gly=(grab&&grab.gly)||0;
  var half=Math.max(B.hw||30,B.hh||24);
  return {th:B.th, x:B.x, y:B.y,
          gk:(grab&&grab.kind)?grab.kind:null,
          gl:(grab&&grab.glx!=null)?grab.glx:null,
          gm:(grab&&grab.gly!=null)?grab.gly:null,
          lever:Math.abs(glx*c-gly*s), half:half,
          gate:0.3*half,
          air:(B.y+half)<groundY-8,
          thEq:-Math.PI/2-Math.atan2(gly,glx),
          fixed:!!B.fixed, editLock:!!B.editLock, lockRot:!!B._lockRot,
          t:performance.now()};}"""


def run_one(s, pg, a):
    pg.goto(s.url)
    pg.wait_for_timeout(700)
    st = pg.evaluate(SETUP, a)
    if st.get("err"):
        print("  a=%d ERR %s" % (a, st["err"])); return None
    print("  a=%-4d 抓点=%s  d=%.3f  I/m=%.2f  I_pivot/m=%.2f  ω解析=%.4f rad/s"
          % (a, st["grabPt"], st["d"], st["Iu"], st["IuP"], st["omega"]))
    print("           th0=%.4f  thEq=%.4f  门②: 力臂=%.2f > %.2f ? %s"
          % (st["th0"], st["thEq"], st["lever"], st["gateLever"], st["gateOK"]))
    print("           旧口径 k = %.3f   bndM=%.2f bndI=%.2f   mb.mass=%.3f mb.inertia=%.3f"
          % (st["kLegacy"], st["bndM"], st["bndI"], st["mbM"], st["mbI"]))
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
    if len(rows) < 5:
        print("          样本不足：%d（抓取未建立？）" % len(rows)); return None
    thEq = rows[0][4]
    gate = rows[0][3]
    # ★只取「力臂远大于死区」的早期段：
    #   `canRot66` 门②要求 lever > DRAG_ROT_DEADBAND×half，一旦收敛到接近平衡角、
    #   力臂掉进死区，旋转就**停住**（这不是 bug，是「平衡区不拖转」的既定设计）
    #   ⇒ 用末端值拟合等于在量一个「早就停了的信号」（第一版就是这么白跑的）。
    xs, ys, used = [], [], []
    for (t, th, lev, g, teq, gk) in rows:
        if lev <= 2.5 * gate:
            continue
        e = abs(teq - th)
        if e < 2e-3:
            continue
        xs.append((t - rows[0][0]) / 1000.0)
        ys.append(math.log(e))
        used.append((th, lev))
    if len(xs) < 5:
        print("          有效拟合点不足：%d（门②窗口太窄）" % len(xs)); return None
    n = len(xs); mx = sum(xs) / n; my = sum(ys) / n
    sxx = sum((v - mx) ** 2 for v in xs)
    sxy = sum((xs[i] - mx) * (ys[i] - my) for i in range(n))
    kf = -sxy / sxx if sxx > 0 else float("nan")
    res = max(abs(ys[i] - (my + (-kf) * (xs[i] - mx))) for i in range(n))
    print("           采样 %d 点（其中力臂>2.5×死区且未到平衡的 %d 点，时段 %.3f~%.3f s）"
          % (len(rows), n, xs[0], xs[-1]))
    print("           thEq（页面口径）= %.4f  门②死区 = %.2f" % (thEq, gate))
    print("           θ 轨迹：%s ... %s" % ([round(r[1], 4) for r in rows[:5]],
                                            [round(r[1], 4) for r in rows[-2:]]))
    print("           ⇒ 拟合有效速率 k = %.4f rad/s   最大对数残差 = %.4f" % (kf, res))
    return {"a": a, "k": kf, "omega": st["omega"], "kLegacy": st["kLegacy"]}


def main():
    with Suite(html=HTML, viewport=(VW, VH)) as s:
        pg = s.page
        out = []
        for a in (50, 100):
            r = run_one(s, pg, a)
            if r:
                out.append(r)
            print("")
        if len(out) == 2:
            k1, k2 = out[0]["k"], out[1]["k"]
            o1, o2 = out[0]["omega"], out[1]["omega"]
            print("  ═══ 对账 ═══")
            print("  解析 ω： a=50 → %.4f   a=100 → %.4f   比值 = %.4f（应 ≈ 1.4142）"
                  % (o1, o2, o1 / o2))
            print("  实测 k： a=50 → %.4f   a=100 → %.4f   比值 = %.4f"
                  % (k1, k2, k1 / k2 if k2 else float("nan")))
            print("  相对偏差 |k−ω|/ω： a=50 → %.1f%%   a=100 → %.1f%%"
                  % (100 * abs(k1 - o1) / o1, 100 * abs(k2 - o2) / o2))
            print("  旧口径（只看 |抓点−质心|/half，不含惯量）：a=50 → %.3f  a=100 → %.3f"
                  % (out[0]["kLegacy"], out[1]["kLegacy"]))
        print("页内异常：", s.pageerrors[:3])
        print("R143L_BRUSHROT_MEASURED: True")


if __name__ == "__main__":
    main()
