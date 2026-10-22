# -*- coding: utf-8 -*-
"""R76-D 诊断：凹槽 μ=0「越滑越低」时，ECF 的 inZ 补偿漏斗到底卡在哪一级。

背景（不许再靠「我记得」）：R86-B 的注释声称「预算几乎总在 ~1e-12 被 capZero 掐断」，
但那是**旧夹具**（同步驱动）下的计数。R75-A 已定量证明同步驱动与页面循环的物理不一致
（同一下落 376.5px vs 1305.4px），所以必须在**页面真实循环**下重数一遍漏斗。

漏斗计数（_dbg_r76/index.html 里注入，产品文件不动）：
  pair      进入 inZ 分支的接触对数
  body      逐体循环迭代次数（非静态体）
  rest      s0sq < 4·gdS2² 被静置门跳过  ← 若这里吃掉了绝大多数，说明「目标幅度」判据不对
  zero      s1sq < 1e-18（求解器后速度为零）
  dke0      |dKE| < 1e-12（目标与实测恰好相等）
  seen      真正进入恢复判定的次数
  capZero   dKE>0 但 budgetClean<=1e-12 → continue（**补偿被预算掐断**）
  applied   dKE>0 且预算给了非零额度
  sumDemand ΣdKE(>0) 的需求；sumCap ΣbudgetClean；posS/negS 正/负 dKE 的分量
另记 log（前 400 条）：atk=-vr0（接近速率）、pv=|期望速度|、s1=|求解器后速度|、
  nrm=期望速度的法向分量、tang=期望速度的切向分量、dKE、cap。

用法： python _diag_r76_ecf.py [html] [目标x] [目标y]
"""
import sys

from _harness import Suite

JS_SETUP = open("_diag_r75_live.py", encoding="utf-8").read()
# 直接复用 R75 的端到端夹具（几何/发射点/μ=0/e=0 都一致），避免两套夹具漂移。
JS_SETUP = JS_SETUP.split('JS_SETUP = r"""', 1)[1].split('"""', 1)[0]

JS_INIT = r"""()=>{window.__N=Number('__NR__');
  window.__E={pair:0,body:0,rest:0,zero:0,dke0:0,seen:0,capZero:0,
  applied:0,sumDemand:0,sumCap:0,posS:0,negS:0,log:[],
  stepN:0,dwAbs:0,dwMax:0,dwMaxStep:0,dwMaxAct:0,stepAct:0,stepFree:0,dwFree:0,dwLog:[]};
  return 'ok';}"""

import os as _os
JS_INIT = JS_INIT.replace("__NR__", _os.environ.get("N", "0"))

JS_SAMPLE = r"""()=>{
  var b=window.__g.ball.mb;
  return [b.position.x,b.position.y,b.velocity.x,b.velocity.y,b.angularVelocity,
          b.frictionAir,b.friction];
}"""

JS_DUMP = r"""()=>{
  var e=window.__E,o={};for(var k in e)if(k!=='log')o[k]=e[k];
  o.log=e.log.slice();return o;
}"""


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "_dbg_r76/index.html"
    with Suite(html=html) as s:
        s.page.goto(s.url)
        s.page.wait_for_timeout(900)
        s.page.evaluate(JS_INIT)
        s.page.evaluate("(a)=>{window.__LX=a[0];window.__LY=a[1];}",
                        [float(sys.argv[2]) if len(sys.argv) > 2 else None,
                         float(sys.argv[3]) if len(sys.argv) > 3 else None])
        st = s.page.evaluate(JS_SETUP)
        if "err" in st:
            print("ERR", st["err"]); return
        m, I, g = st["mass"], st["inertia"], st["GRAV"]
        print("槽底=%s 发射点=%s m=%.3f I=%.3f inZ=%s" % (st["floor"], st["launch"], m, I, st["inZ"]))
        # ⚠ R76-D 单位审计：_diag_r75_live.py 的能量口径**量纲不一致** ——
        #   Matter 的 velocity 单位是「px / 子步」（子步 dt=1000/240 s），而 PE 用的是
        #   px/s² 的重力（GRAV=2600）。它算的 ½mv² 比真值小 240²=57600 倍，于是它打印的
        #   「能量」≈ 纯 PE ≈ 平均高度。⇒ 那个 -9% 漂移量的是「球往下沉了多少」，不是漏能。
        #   这里两条都印：y 是用户眼睛看到的（下沉），Etrue 才是物理的能量。
        HZ = 240.0
        kr = g / 1000.0
        Y, V, W, Et, Er = [], [], [], [], []
        for i in range(60):                       # 0.2s × 60 = 12s
            s.page.wait_for_timeout(200)
            x, y, vx, vy, w, air, fr = s.page.evaluate(JS_SAMPLE)
            Y.append(y); V.append((vx * vx + vy * vy) ** .5); W.append(abs(w))
            # 真能量（平动 + 转动 + 势能），统一到 px/s 口径
            Et.append(HZ * HZ * 0.5 * m * (vx * vx + vy * vy) + HZ * HZ * 0.5 * I * w * w
                      + m * kr * (900 - y))
            Er.append(HZ * HZ * 0.5 * I * w * w)   # 转动动能（看是否被「甩成陀螺」）
        d = s.page.evaluate(JS_DUMP)

        def win(a, k=10):
            return [sum(a[i * k:(i + 1) * k]) / k for i in range(6)]
        wy, wt = win(Y), win(Et)
        print("每2s窗 y 均值      : %s" % [round(v) for v in wy])
        print("  首末窗 y 漂移    : %+.2f%%  (用户看到的「越滑越低」)"
              % (100 * (wy[-1] - wy[0]) / max(1, wy[0])))
        print("每2s窗 Etrue 均值  : %s" % [round(v) for v in wt])
        print("  首末窗 Etrue 漂移: %+.2f%%  (物理漏能)" % (100 * (wt[-1] - wt[0]) / max(1, wt[0])))
        print("每2s窗 y 极高/极低 : %s" % [(round(min(Y[i * 10:(i + 1) * 10])),
                                        round(max(Y[i * 10:(i + 1) * 10]))) for i in range(6)])
        print("每2s窗 |v|max      : %s" % [round(max(V[i * 10:(i + 1) * 10]), 2) for i in range(6)])
        print("每2s窗 |w|max      : %.6f %s" % (0, [round(max(W[i * 10:(i + 1) * 10]), 6)
                                                  for i in range(6)]))
        print("每2s窗 Er mean     : %s" % [round(v) for v in win(Er)])
        print("高度包络 y : %s" % [round(h) for h in Y[::5]])
        print("球 frictionAir=%s friction=%s" % (air, fr))
        print("---- ECF inZ 漏斗 ----")
        for k in ("pair", "body", "rest", "zero", "dke0", "seen", "capZero", "applied"):
            print("  %-9s %d" % (k, d[k]))
        print("  sumDemand %.4f   sumCap %.4f   posS %.4f   negS %.4f"
              % (d["sumDemand"], d["sumCap"], d["posS"], d["negS"]))
        print("---- 球 Δω 归属（每子步求解器给球的净角速度增量） ----")
        print("  子步总数 %d   有活动接触 %d   无接触 %d"
              % (d["stepN"], d["stepAct"], d["stepFree"]))
        print("  Σ|Δω| 全部 %.4f   有接触子步里的 Σ|Δω| %.4f   无接触子步里的 Σ|Δω| %.4f"
              % (d["dwAbs"], d["dwAbs"] - d["dwFree"], d["dwFree"]))
        print("  单步最大 |Δω| %.6f (第 %d 子步)   有接触时单步最大 %.6f"
              % (d["dwMax"], d["dwMaxStep"], d["dwMaxAct"]))
        print("  dwLog 前 24 条 [子步, Δω, 活动接触对数]:")
        for r in d["dwLog"][:24]:
            print("   ", r)
        print("  log 前 40 条:")
        for r in d["log"][:40]:
            print("   ", r)


main()
