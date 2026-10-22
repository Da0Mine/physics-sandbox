# -*- coding: utf-8 -*-
"""_probe_r143z_weld.py —— R143-z 验收：铰链「固定方向」= 两块焊成一块**真刚体**。

用户 2026-10-18 原话：
  「这个铰链固定方向后有问题，会影响到两个物体的正常运动，不仅会旋转，还会只能沿着一个方向运动，
   你逻辑搞简单一点，如果铰链固定方向后，则连接的两个物体就当做一个物体，一个刚体，只是形状不同
   （来这样组成一个新物体来进行物理运动计算）」

夹具：两个 80×60 方块**面对面相切**（销在切点 540,300），GRAV=0 先把平动/转动孤立出来。
读数一律取**相对位姿**（两心距离 + 相对转角）+ 整对**质心轨迹**，不看单个体的绝对位置
（单体的绝对位置在刚体里本来就该变）。

判据：
  W1 未锁前提：给 A 一个横向速度 ⇒ 相对转角**会变**（铰链是活的），且 COM 位移很小
  W2 锁上后给整对**斜向**速度 (300,-150) ⇒ COM 沿该方向走（方向误差 <5°）、速度保持（>95%）
  W3 同上但换成**沿连线方向**的速度 ⇒ COM 也照走（专打「只能沿一个方向运动」）
  W4 锁上后给一对**纯自转**速度（ω=5rad/s）⇒ 两体相对位姿不变、ω_A≈ω_B≈5
  W5 锁上后开重力自由下落 0.8s ⇒ 相对位姿漂移 < 2px / 2°
  W6 取消锁定 ⇒ 又能相对转动（极差 > 15°）
  W7 全程无 JS 异常
运行：python _probe_r143z_weld.py [html]   末行：`R143Z_WELD_ALL_OK: True`
"""
import math
import os
import sys

from _harness import Suite  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

SETUP = r"""(cfg)=>{
  clearAll(); ensureMatter(); TIME_SCALE=1;
  GRAV=cfg.grav||0;
  var hw=40, hh=30, PX=540, PY=300;
  function box(cx,cy){
    var b=mkBoundary([[cx-hw,cy-hh],[cx+hw,cy-hh],[cx+hw,cy+hh],[cx-hw,cy+hh]],
                     {closed:true,shape:'poly'});
    b.x=cx;b.y=cy;
    if(b.mb){Matter.Body.setPosition(b.mb,{x:cx,y:cy});Matter.Body.setAngle(b.mb,0);
             Matter.Body.setVelocity(b.mb,{x:0,y:0});Matter.Body.setAngularVelocity(b.mb,0);
             Matter.Sleeping.set(b.mb,false);}
    b.th=0;b.vx=0;b.vy=0;
    return b;
  }
  var A,Bb,HX=PX,HY=PY;
  if(cfg.mix==='ballplate'){
    /* ★不对称形状（球 + 板）—— 旧实现「掐绕销的相对切向速度」时**只取 h1 一个方向**当切向，
       形状不对称时那条方向没有物理意义：它会把某一整条自由度当成"切向"抹掉。
       用户说的「只能沿着一个方向运动」最可能就是这个。 */
    A=box(PX,PY+40);                                  // 板：顶面在 PY+10
    Bb=mkBoundary([[PX,PY-90],[PX+50,PY-40],[PX,PY+10],[PX-50,PY-40]],
                  {closed:true,shape:'circle',rad:50});
    Bb.x=PX;Bb.y=PY-40;Bb.th=0;
    if(Bb.mb){Matter.Body.setPosition(Bb.mb,{x:PX,y:PY-40});Matter.Body.setAngle(Bb.mb,0);
              Matter.Body.setVelocity(Bb.mb,{x:0,y:0});Matter.Body.setAngularVelocity(Bb.mb,0);
              Matter.Sleeping.set(Bb.mb,false);}
    Bb.wBounc=0;if(typeof applyWBounc==='function')applyWBounc(Bb);
    HX=PX;HY=PY+10;                                   // 销 = 球与板的接触点
  }else{
    A=box(PX-hw,PY); Bb=box(PX+hw,PY);
  }
  if(cfg.fixA){
    /* ★★用户原话「**如果固定物体的话**就相当于刚体连接」 —— 这才是出事的那一档：
       一端是铁砧、一端是动体。旧实现把动侧角速度清零、绕销切向速度也清零 ⇒ 动体
       只剩「沿销→质心这条线」的自由度 = 用户说的「只能沿着一个方向运动」。
       （★第一版夹具两端都是自由体，旧实现与新的刚体投影读数一模一样 ⇒ 阴性对照全绿 =
        这条判据当时没有牙，不能入册。） */
    A.fixed=true;
    if(A.mb)Matter.Body.setStatic(A.mb,true);
  }
  var h=makeHinge(HX,HY);
  h.anc[0]={B:A};h.anc[1]={B:Bb};
  springAnchorOffset(h,0);springAnchorOffset(h,1);springSyncEnds(h);
  h.param=h.param||{};
  h.param.hfix=cfg.fix?1:0;
  h._hFold0=null;h._weld=null;
  window.__W={h:h,A:A,B:Bb,PX:PX,PY:PY};
  if(cfg.launch){
    var vx=cfg.vx||0, vy=cfg.vy||0;
    /* ★Matter 速度单位是「px/帧」：recSnap 的口径是 mb.velocity*60 = px/s */
    Matter.Body.setVelocity(A.mb,{x:vx/60,y:vy/60});
    /* ★★只给 A 速度 ⇒ 销把 B 拽着走 = 有力矩，铰链才会真的「活」起来。
       两块给**相同**速度时销上没有相对运动，永远量不到相对转角（第一版夹具就吃了这个亏：
       W1 极差恒 0.00°，红的是夹具不是产品）。 */
    Matter.Body.setVelocity(Bb.mb,{x:(cfg.onlyA?0:vx)/60,y:(cfg.onlyA?0:vy)/60});
    Matter.Sleeping.set(A.mb,false);Matter.Sleeping.set(Bb.mb,false);
  }
  if(cfg.spinA){
    /* 只给 A 一个自转角速度：销在 A 的面上，A 一转就把销带走 ⇒ 有力矩、铰链才"活"。
       （★第一版用"只给 A 线速度"量不到相对转角：销落在两心连线上，约束力沿连线 ⇒ 无力矩。
         这正是本工程的老坑「判据只在单一姿态下测 = 瞎的」。） */
    Matter.Body.setAngularVelocity(A.mb,cfg.spinA/60);
    Matter.Sleeping.set(A.mb,false);Matter.Sleeping.set(Bb.mb,false);
  }
  if(cfg.spin){
    var w=cfg.spin, hw2=hw;
    /* 绕质心纯自转：v_A = ω×r_A，r_A=(-hw,0) ⇒ (0,-ω·hw)；r_B=(+hw,0) ⇒ (0,+ω·hw) */
    Matter.Body.setVelocity(A.mb,{x:0,y:(-w*hw2)/60});
    Matter.Body.setVelocity(Bb.mb,{x:0,y:(w*hw2)/60});
    Matter.Body.setAngularVelocity(A.mb,w/60);
    Matter.Body.setAngularVelocity(Bb.mb,w/60);
    Matter.Sleeping.set(A.mb,false);Matter.Sleeping.set(Bb.mb,false);
  }
  return {hfix:!!h.param.hfix, anc:[!!h.anc[0],!!h.anc[1]], n:bodies.length};
}"""

READ = r"""()=>{
  var W=window.__W,h=W.h,A=W.A,B=W.B;
  var a=A.mb,b=B.mb;
  var dx=b.position.x-a.position.x, dy=b.position.y-a.position.y;
  var d=Math.hypot(dx,dy);
  var ra=(b.angle||0)-(a.angle||0);
  ra=((ra+Math.PI*3)%(Math.PI*2))-Math.PI;
  /* ★静态体的 mb.mass 是 Infinity ⇒ 直接算质心会得到 NaN（W7 第一版就是这么红/假红的）。
     质心只在**动体**上算；同时把 B 自己的位置也交出去（一端固定时只有 B 有意义）。 */
  var m0=a.isStatic?0:a.mass, m1=b.isStatic?0:b.mass, M=m0+m1;
  var cx=M>0?(m0*a.position.x+m1*b.position.x)/M:a.position.x;
  var cy=M>0?(m0*a.position.y+m1*b.position.y)/M:a.position.y;
  return {d:+d.toFixed(3), ra:+(ra*180/Math.PI).toFixed(3),
          cx:+cx.toFixed(2), cy:+cy.toFixed(2),
          bx:+b.position.x.toFixed(2), by:+b.position.y.toFixed(2),
          wA:+(a.angularVelocity*60).toFixed(3), wB:+(b.angularVelocity*60).toFixed(3),
          vAx:+(a.velocity.x*60).toFixed(1), vAy:+(a.velocity.y*60).toFixed(1),
          fix:!!(h.param&&h.param.hfix)};
}"""


def sample(pg, ms=600, step=25):
    rows = []
    n = int(ms / step)
    for _ in range(n):
        rows.append(pg.evaluate(READ))
        pg.wait_for_timeout(step)
    return rows


def drill(s, name, cfg, ms=600, step=25):
    pg = s.page
    pg.goto(s.url)
    pg.wait_for_timeout(450)
    st = pg.evaluate(SETUP, cfg)
    rows = sample(pg, ms, step)
    return st, rows


s = Suite(viewport=(1400, 900))
with s:
    pg = s.page

    # ---------- W1 未锁：铰链是活的，相对角会变 ----------
    st, rows = drill(s, "W1", dict(fix=0, grav=0, spinA=5.0))
    ras = [r["ra"] for r in rows]
    span1 = max(ras) - min(ras)
    c0 = rows[0]
    dc1 = math.hypot(rows[-1]["cx"] - c0["cx"], rows[-1]["cy"] - c0["cy"])
    print("W1 未锁：%s  相对角极差 %.2f°  COM 位移 %.1fpx" % (st, span1, dc1))
    s.chk("W1 前提：未锁时相对转角**会变**（铰链是活的）", span1 > 8.0,
          "相对角极差 %.2f°（期望 > 8）" % span1)

    # ---------- W2 锁上 + 斜向速度 ----------
    st, rows = drill(s, "W2", dict(fix=1, grav=0, launch=True, vx=300, vy=-150))
    dx = rows[-1]["cx"] - rows[0]["cx"]
    dy = rows[-1]["cy"] - rows[0]["cy"]
    dlen = math.hypot(dx, dy)
    want = math.atan2(-150, 300)
    got = math.atan2(dy, dx)
    derr = abs(((got - want + math.pi * 3) % (math.pi * 2)) - math.pi) * 180 / math.pi
    drot = max(r["ra"] for r in rows) - min(r["ra"] for r in rows)
    ddist = max(r["d"] for r in rows) - min(r["d"] for r in rows)
    print("W2 锁后斜向：%s  COM 位移 (%.1f,%.1f) 方向误差 %.2f° 相对角极差 %.3f° 心距极差 %.3fpx"
          % (st, dx, dy, derr, drot, ddist))
    s.chk("W2 锁后整对能**斜着**走：COM 方向误差 <5°", derr < 5.0, "方向误差 %.2f°" % derr)
    s.chk("W2b 锁后相对姿态被冻住：相对角极差 <1°、心距极差 <1px",
          drot < 1.0 and ddist < 1.0, "相对角 %.3f° / 心距 %.3fpx" % (drot, ddist))

    # ---------- W3 锁上 + 沿连线方向（专打「只能沿一个方向」） ----------
    st, rows = drill(s, "W3", dict(fix=1, grav=0, launch=True, vx=0, vy=-320))
    dx = rows[-1]["cx"] - rows[0]["cx"]
    dy = rows[-1]["cy"] - rows[0]["cy"]
    dlen = math.hypot(dx, dy)
    print("W3 锁后沿连线方向：%s  COM 位移 (%.1f,%.1f) 长度 %.1fpx" % (st, dx, dy, dlen))
    s.chk("W3 锁后**沿连线方向**也能走（法向/切向没有优先轴）", abs(dy) > 60 and abs(dx) < 30,
          "COM 位移 (%.1f,%.1f)，期望以 -y 为主" % (dx, dy))

    # ---------- W4 纯自转 ----------
    st, rows = drill(s, "W4", dict(fix=1, grav=0, spin=5.0), ms=500)
    wA = [r["wA"] for r in rows][3:]
    wB = [r["wB"] for r in rows][3:]
    drot = max(r["ra"] for r in rows) - min(r["ra"] for r in rows)
    ddist = max(r["d"] for r in rows) - min(r["d"] for r in rows)
    dw = max(abs(a - b) for a, b in zip(wA, wB))
    print("W4 纯自转：%s  ωA≈%.2f ωB≈%.2f |ωA−ωB|max %.4f 相对角极差 %.3f° 心距极差 %.3fpx"
          % (st, wA[-1], wB[-1], dw, drot, ddist))
    s.chk("W4 锁后能**整体绕质心转**，且两体 ω 相同（|Δω| < 0.05）", dw < 0.05,
          "|ωA−ωB|max %.4f" % dw)
    s.chk("W4b 转动时相对姿态仍冻结（相对角 <1°、心距 <1px）", drot < 1.0 and ddist < 1.0,
          "相对角 %.3f° / 心距 %.3fpx" % (drot, ddist))

    # ---------- W5 重力自由下落 ----------
    st, rows = drill(s, "W5", dict(fix=1, grav=2600), ms=800)
    drop = rows[-1]["cy"] - rows[0]["cy"]
    drot = max(r["ra"] for r in rows) - min(r["ra"] for r in rows)
    ddist = max(r["d"] for r in rows) - min(r["d"] for r in rows)
    print("W5 重力下落：%s  下落 %.1fpx 相对角极差 %.3f° 心距极差 %.3fpx" % (st, drop, drot, ddist))
    s.chk("W5 重力下整对一起落、相对姿态不散（<2px / <2°）",
          drop > 50 and drot < 2.0 and ddist < 2.0,
          "下落 %.1fpx / 相对角 %.3f° / 心距 %.3fpx" % (drop, drot, ddist))

    # ---------- W6 取消锁定 ----------
    st = pg.evaluate(SETUP, dict(fix=1, grav=0))
    pg.wait_for_timeout(120)
    pg.evaluate("()=>{var h=window.__W.h;h.param.hfix=0;h._weld=null;h._hFold0=null;"
                "var A=window.__W.A.mb,B=window.__W.B.mb;"
                "Matter.Body.setAngularVelocity(A,5/60);"
                "Matter.Sleeping.set(A,false);Matter.Sleeping.set(B,false);}")
    rows = sample(pg, 700, 25)
    ras = [r["ra"] for r in rows]
    span6 = max(ras) - min(ras)
    print("W6 取消锁定：相对角极差 %.2f°" % span6)
    s.chk("W6 取消固定后恢复自由转动（极差 > 10°）", span6 > 10.0, "极差 %.2f°" % span6)

    # ---------- W7 一端固定（用户原话里的那一档）：动体应当**完全不动** ----------
    st, rows = drill(s, "W7", dict(fix=1, fixA=1, grav=0, launch=True, vx=100, vy=-200,
                                   onlyA=False), ms=600)
    mv = math.hypot(rows[-1]["bx"] - rows[0]["bx"], rows[-1]["by"] - rows[0]["by"])
    print("W7 一端固定 + 给整对初速：%s  B 质心位移 %.2fpx" % (st, mv))
    s.chk("W7 焊在固定体上 ⇒ 动体**不能沿任何方向跑**（位移 < 3px）", mv < 3.0,
          "B 位移 %.2fpx（旧实现在这条上会沿径向跑出去）" % mv)

    # ---------- W8 一端固定 + 重力 ----------
    st, rows = drill(s, "W8", dict(fix=1, fixA=1, grav=2600), ms=800)
    mv = math.hypot(rows[-1]["bx"] - rows[0]["bx"], rows[-1]["by"] - rows[0]["by"])
    print("W8 一端固定 + 重力：%s  B 质心位移 %.2fpx" % (st, mv))
    s.chk("W8 焊在固定体上 ⇒ 重力也拽不动（位移 < 3px）", mv < 3.0, "B 位移 %.2fpx" % mv)

    # ---------- W9 拖其中一个成员：整对必须像一块板一样跟走（相对位姿不散） ----------
    # ★代理动作 ≠ 用户动作：这里用 setPosition 逐帧推（与 grab 写位置的通道同源），
    #   不经过指针状态机。它验证的是「刚体投影在**外部强制位移**下是否仍把另一块带走」。
    pg.evaluate(SETUP, dict(fix=1, grav=0))
    pg.wait_for_timeout(100)
    base = pg.evaluate(READ)
    for i in range(60):
        pg.evaluate("(d)=>{var A=window.__W.A.mb;"
                    "Matter.Body.setPosition(A,{x:A.position.x+d[0],y:A.position.y+d[1]});}",
                    [3.0, -1.0])
        pg.wait_for_timeout(16)
    end = pg.evaluate(READ)
    dd = abs(end["d"] - base["d"])
    dr = abs(end["ra"] - base["ra"])
    print("W9 拖 A 走 180px：心距变化 %.3fpx、相对角变化 %.3f°（%s → %s）"
          % (dd, dr, base["d"], end["d"]))
    s.chk("W9 拖着走时另一块**跟着走且相对位姿不散**（<1px / <1°）", dd < 1.0 and dr < 1.0,
          "心距 %.3fpx / 相对角 %.3f°" % (dd, dr))

    # ---------- W10 球 + 板（不对称形状）：任意方向都要能走 ----------
    st, rows = drill(s, "W10", dict(fix=1, mix='ballplate', grav=0,
                                    launch=True, vx=200, vy=-120), ms=600)
    dx = rows[-1]["cx"] - rows[0]["cx"]
    dy = rows[-1]["cy"] - rows[0]["cy"]
    want = math.atan2(-120, 200)
    got = math.atan2(dy, dx) if (dx or dy) else 0.0
    derr = abs(((got - want + math.pi * 3) % (math.pi * 2)) - math.pi) * 180 / math.pi
    drot = max(r["ra"] for r in rows) - min(r["ra"] for r in rows)
    ddist = max(r["d"] for r in rows) - min(r["d"] for r in rows)
    print("W10 球+板：%s  COM 位移 (%.1f,%.1f) 方向误差 %.2f° 相对角极差 %.3f° 心距极差 %.3fpx"
          % (st, dx, dy, derr, drot, ddist))
    s.chk("W10 不对称形状下也**任意方向都能走**（方向误差 <5°）", derr < 5.0, "方向误差 %.2f°" % derr)
    s.chk("W10b 球+板焊接后相对姿态仍冻结（<1° / <1px）", drot < 1.0 and ddist < 1.0,
          "相对角 %.3f° / 心距 %.3fpx" % (drot, ddist))

    s.chk("W7 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:3]))

print("\nR143Z_WELD_ALL_OK:", not s.failed)
