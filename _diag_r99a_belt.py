# -*- coding: utf-8 -*-
"""_diag_r99a_belt.py —— 传送带（R99）的尺子。同 R98 的约定：本体即探针，`_probe_r99.py` 只是壳。

━━ 先量后改：本文件第一版就是「通道可行性」的量（结论已写在下面，别再猜）━━━━━━━━━━━━━
  M0 基线（conv=0）            物块 Δx=+0.00   —— 静置不滑，夹具可信
  M1 给静态 mb 设一次 velocity  物块 Δx=+0.00   mb.velocity 稳稳保持 (2,0)，**但物块不动**
  M2 每帧重设 mb velocity       物块 Δx=+0.00   同上
  ⇒ Matter 社区那套「给静态体 setVelocity 当传送带」在本页**完全无效**。根因（顺手查出来的）：
      · 公式体**没有 Matter 镜像**（实测 khasMb=false）⇒ 它与 W 的接触只走 `collideBodies` 里
        bndHit 那条**手写 SAT** 通道，Matter 根本不参与；
      · 那条手写通道原本**只有法向响应**（穿透推出 + vn 反弹），**没有任何切向耦合**。
  ⇒ 牵引只能加在 bndHit 那条路的写入点上（beltTract），加在别处都是死代码（§31.3 的教训）。
  加上之后实测：conv=260px/s ⇒ 物块 vx 0.3s 内爬到 248 → 稳态 258.9（≈conv）。

━━ 钉住的契约 ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  A 器件入口：placeDevice('belt') ⇒ belt=true / conv=CONV_DEF / fixed / hw=长/2 / 参数首行 convspeed。
  B 正向传送：物块压在带上 ⇒ 稳态 vx ≈ +conv（含加速过程，不是瞬移）。
  C 反向：conv = −CONV_DEF ⇒ 稳态 vx ≈ −conv（人字纹也掉头，外观不进判据）。
  D 负对照（防「无条件吸附」）：把带子的 μ 调成 0 ⇒ 物块**打滑**（|vx| 远小于 conv）。
     ★这条是判据的命门：没有它，「B/C 绿」可能只是「碰到就吸住」。
  E 面板改带速：applyParam(convspeed, 2×CONV_DEF) ⇒ B.conv 跟着变，且稳态 vx 跟着变（读数=物理）。
  F 虚影有笔迹：drawDeviceGhost('belt') 直接调**画布计数**（§29.3：量产物，不量「函数被调用了」）。
  G 全程无 JS 异常。
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

BELT_X, BELT_Y = 500, 420


def setup(pg, mu=None):
    """造一条带子 + 一个物块，**落体与安定阶段 conv=0**。

    ★夹具教训（本轮 C2/D1/E2 三处假红的同一个根因）：带着带速落体的话，物块在「落到带上 +
      安定」的那 1.5s 里**已经被送出带尾了**（260px/s × 1.5s = 390px > 带长 260），
      于是后面量到的是「半悬空 / 已落地」的东西 —— Δx 时大时小、改带速也追不上。
      ⇒ 落体阶段先把 conv 设成 0，等它稳稳压在带上，再开带速（drive()）。
    """
    js = """(a)=>{ensureMatter&&ensureMatter();clearAll();
      var B=placeDevice('belt',a.x,a.y);
      B.conv=0;                                   // 安定阶段不送：见上面的教训
      if(a.mu!=null)applyParam(B,PARAM_DEFS.wfrict,a.mu);
      var K=spawnWhole(WHOLE_PRESETS[9],a.x-60,a.y-90);
      if(bodies.indexOf(K)<0)bodies.push(K);
      window.__B=B;window.__K=K;
      return true;}"""
    pg.evaluate(js, {"x": BELT_X, "y": BELT_Y, "mu": mu})
    pg.wait_for_timeout(1300)          # 落到带上 + 安定（此时 conv=0，不会漂走）
    return pg.evaluate(READ)


def drive(pg, conv, via_param=False, accel=450, win=250):
    """在物块已压稳的前提下**开带速**，等 accel 毫秒爬到稳态，再量 win 毫秒的位移。

    τ=BELT_TAU=0.1s ⇒ 450ms 已到 98.9%，读的是稳态不是加速段（§2：瞬时读数不入判据）。
    via_param=True 走**产品路径** applyParam（验「面板读数 = 物理」），否则直接写 B.conv。
    """
    if via_param:
        pg.evaluate("(v)=>{applyParam(window.__B,PARAM_DEFS.convspeed,v);}", conv)
    else:
        pg.evaluate("(v)=>{window.__B.conv=v;}", conv)
    pg.wait_for_timeout(accel)
    a = pg.evaluate(READ)
    pg.wait_for_timeout(win)
    b = pg.evaluate(READ)
    return b["kvx"], b["kx"] - a["kx"], b


READ = """()=>{
  var B=window.__B,K=window.__K;
  return {conv:B.conv||0,kx:+K.x.toFixed(1),ky:+K.y.toFixed(1),
          kvx:+(K.vx||0).toFixed(1),kvy:+(K.vy||0).toFixed(1),
          bx:+B.x.toFixed(1),by:+B.y.toFixed(1),bhw:+B.hw.toFixed(1),
          mu:B.wFrict};
}"""


def main(viewport=(1400, 900), html="index.html"):
    with Suite(viewport=viewport, html=html) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)

        print("\n---- A 器件入口（拖出来的带子字段）----")
        pg.evaluate("""(a)=>{ensureMatter&&ensureMatter();clearAll();
          window.__B=placeDevice('belt',a.x,a.y);}""", {"x": BELT_X, "y": BELT_Y})
        pg.wait_for_timeout(400)
        a0 = pg.evaluate("""()=>{var B=window.__B;
          return {belt:!!B.belt,conv:B.conv,fixed:!!B.fixed,static:!!(B.mb&&B.mb.isStatic),
                  hw:+B.hw.toFixed(1),hh:+B.hh.toFixed(1),mu:B.wFrict,ids:paramDef(B)};}""")
        print("  %s" % a0)
        # R102（用户规格）：传送带默认速度 1.0 m/s → **0.5 m/s**（CONV_DEF = 0.5*PX_PER_M = 130）。
        # 这里写死 130：探针侧没有页面作用域，CONV_DEF 的「定义存在且等于 0.5*PX_PER_M」
        # 由 _probe_r102.py 的 E1 负责，两边互补。
        s.chk("A1 belt 标记 + 默认带速 = 130（R102 起 0.5 m/s，旧口径 260）",
              a0["belt"] and a0["conv"] == 130,
              "conv=%s" % a0["conv"])
        s.chk("A2 落体即固定（static，传送带是钉住的机器）", a0["fixed"] and a0["static"],
              "fixed=%s static=%s" % (a0["fixed"], a0["static"]))
        s.chk("A3 半长 = BELT_SPAWN_LEN/2 = 130", abs(a0["hw"] - 130) <= 1.0, "hw=%s" % a0["hw"])
        s.chk("A4 参数面板首行是「带速」convspeed",
              bool(a0["ids"]) and a0["ids"][0] == "convspeed", str(a0["ids"]))

        print("\n---- B 正向：压稳后开带速，物块被带着走 ----")
        setup(pg)
        vx1, dx1, b1 = drive(pg, 260)
        print("  稳态 vx=%.1f  Δx(250ms)=%+.1f  conv=%s" % (vx1, dx1, b1["conv"]))
        s.chk("B1 稳态速度 ≈ +conv（±15%%+10）", abs(vx1 - b1["conv"]) <= abs(b1["conv"]) * 0.15 + 10,
              "vx=%.1f vs conv=%s" % (vx1, b1["conv"]))
        s.chk("B2 真的往 +x 走了（Δx(250ms) > 40）", dx1 > 40, "Δx=%.1f" % dx1)

        print("\n---- C 反向：conv 取负，物块往回走 ----")
        setup(pg)
        vx2, dx2, b2 = drive(pg, -260)
        print("  稳态 vx=%.1f  Δx(250ms)=%+.1f  conv=%s" % (vx2, dx2, b2["conv"]))
        s.chk("C1 稳态速度 ≈ −conv", abs(vx2 - b2["conv"]) <= abs(b2["conv"]) * 0.15 + 10,
              "vx=%.1f vs conv=%s" % (vx2, b2["conv"]))
        s.chk("C2 真的往 −x 走了（Δx(250ms) < −40）", dx2 < -40, "Δx=%.1f" % dx2)

        print("\n---- D 负对照：μ=0 的带子**不牵引**（防「碰到就吸住」的假绿）----")
        # ★判据必须是「从静止开始也不动」，不能是「把已经在滑的东西刹住」：
        #   本页手写通道里**没有切向摩擦**，μ=0 只是「不再驱动」，原本的速度照样留着
        #   （第一版就是这么误判的：vx=250.7 是**既有速度**，不是牵引出来的）。
        setup(pg, mu=0)
        vx3, dx3, b3 = drive(pg, 260)
        print("  μ=%s  稳态 vx=%.1f  Δx(250ms)=%+.1f" % (b3["mu"], vx3, dx3))
        s.chk("D1 μ=0 时物块原地不动（|vx| ≤ 25 且 |Δx| ≤ 10）",
              abs(vx3) <= 25 and abs(dx3) <= 10, "vx=%.1f Δx=%.1f" % (vx3, dx3))

        print("\n---- E 面板改带速（读数 = 物理）----")
        setup(pg)
        vx4, dx4, b4 = drive(pg, 520, via_param=True)
        print("  conv=%s  稳态 vx=%.1f  Δx(250ms)=%+.1f" % (b4["conv"], vx4, dx4))
        s.chk("E1 applyParam 写进 B.conv（=520）", b4["conv"] == 520, "conv=%s" % b4["conv"])
        # ★这里只判速度、不判位移：520px/s 下再量 250ms 会冲出带尾（带长 260），
        #   位移读数取决于「还剩多少带面」，是位置的函数不是物理量的函数（§2）。
        s.chk("E2 稳态速度跟着变到 ≈520", abs(vx4 - 520) <= 520 * 0.15 + 10, "vx=%.1f" % vx4)

        print("\n---- F 落点虚影真的画出东西（量画布笔迹）----")
        n = pg.evaluate("""()=>{
          var c=0,om=cvx.moveTo.bind(cvx),ol=cvx.lineTo.bind(cvx),oa=cvx.arc.bind(cvx);
          cvx.moveTo=function(){c++;return om.apply(cvx,arguments);};
          cvx.lineTo=function(){c++;return ol.apply(cvx,arguments);};
          cvx.arc=function(){c++;return oa.apply(cvx,arguments);};
          drawDeviceGhost('belt',600,300);
          cvx.moveTo=om;cvx.lineTo=ol;cvx.arc=oa;return c;}""")
        s.chk("F1 虚影有画布笔迹（moveTo/lineTo/arc 计数 > 4）", n > 4, "实测 %d 次" % n)

        print("\n---- G 无 JS 异常 ----")
        s.chk("G1 全程无 pageerror", not s.pageerrors, str(s.pageerrors[:2]))
        return not s.failed


if __name__ == "__main__":
    print("R99A_ALL_OK:", main())
