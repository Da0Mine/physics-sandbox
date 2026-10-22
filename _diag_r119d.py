# -*- coding: utf-8 -*-
"""_diag_r119d.py —— R119 圆恢复系数修复：**反弹率 vs 撞击速度** 的隔离台曲线

## 为什么要这一轮
`_diag_r119.py` 证明了「有反弹 vs 没反弹」（A −0.14 / B −39.21），但它用的是
**滚动的球撞墙**；`_diag_r119c.py` 想说「撞自由方块」却被证明位移只有 0.67 → 1.43px。
用户要的是「告诉我我需要去验证什么」——要写清单就得先知道：
**修好的这件事，在哪个撞击速度区间才有差别？差别有多大？** 也就是这条曲线。

## 隔离台（把非目标通道全部钉死）
- `GRAV=0` 且 `engine.gravity.y=0`：球做水平飞行，不积累 vy。
  ★ 不这么做的话 |vRel| 被 vy 主导 ⇒ 门控 ④（|Un| ≥ 0.5·|vRel|）会把这一对**排除**，
  量到的就是门控而不是修复 —— 这正是 R119 仪器的原始坑（与 `_diag_r77_sprmin` 同一手法）。
- 无地面：球没有切向接触 ⇒ 不会起转 ⇒ 也绕开了「滚动圆盘撞墙 v_f≈0」这条合法物理
  （它会把真实反弹在几个子步内抹掉，见 _diag_r119.py 头注）。
- 墙 = 静态 W 板（`mkBoundary` + `setStatic`），面法向恰好 = (1,0)。
- 球用产品自己的 TOOL 画出来（真几何/真材质/真 mass），再直接摆到墙前 12px。

⇒ 于是「撞击法向速度」= 「kick 值」逐位相等，min(vx) 就是该撞击速度下的真实反弹。
   这是一台**纯恢复系数**的尺子。

## 矩阵
v ∈ {30, 60, 90, 110, 130, 160, 220, 320} px/s × 两臂（A: window.__L.restFix=false / B: 默认）
输出每格的 反弹比 e_eff = −min(vx)/v。

## 期望（写清单要用）
- A 臂：v < 118 一栏 e_eff ≈ 0（bug：clawback 吃掉）；v ≥ 130 一栏 e_eff ≈ BALL_REST
  ⇒ **这同时验证了「快分支本来就是对的」这条修法前提**（门控 ③ 只修慢速的依据）。
- B 臂：全区间 e_eff ≈ BALL_REST = 0.52。
- 两臂之差 = 用户能看见的（其实是**量出来的**）差别。

末行 `R119D_ALL_OK: True`（两臂各档都取到样本）。
"""
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "index.html")
URL = "file:///" + HTML.replace("\\", "/")
VW, VH = 1400, 900
WALL_X = 700.0
GAP = 12.0
SPEEDS = [30, 60, 90, 110, 130, 160, 220, 320]
WAIT_MS = 1500

SETUP = r"""(arg)=>{
  function wipe(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];removeMatterBody(B);bodies.splice(i,1);}}
  wipe();
  PHYS_MODE='uni';
  if(typeof ensureMatter==='function')ensureMatter();
  // 隔离台：关掉重力（全局 GRAV 与 engine 两处都写；见 index.html gravity.y=GRAV/1000）
  GRAV=0;
  if(MW&&MW.engine&&MW.engine.gravity)MW.engine.gravity.y=0;
  window.__L={restFix:!!arg.fix,vs:[],hooked:false,wall:null};
  // 静态墙（面法向 (1,0)）：一竖条，上下都超出画布，保证任何高度都撞得到
  var w=mkBoundary([[700,-400],[716,-400],[716,1300],[700,1300]],{shape:'rect',closed:true});
  if(w&&w.mb)Matter.Body.setStatic(w.mb,true);
  window.__L.wall=w;
  return {mw:!!MW,wall:!!(w&&w.mb),static:!!(w&&w.mb&&w.mb.isStatic),
          gravY:MW&&MW.engine?MW.engine.gravity.y:null};
}"""

DRAW_BALL = r"""()=>{TOOL.mode='shape';TOOL.shape='circle';TOOL.armedKey='shape:circle';}"""

# 把球摆到墙前 GAP 处（y 取画布中部；无重力所以不会掉），角速度清零 ⇒ 纯滑动入射
PLACE = r"""(arg)=>{
  var B=null;
  for(var i=bodies.length-1;i>=0;i--){
    if(bodies[i].kind==='W'&&bodies[i].wshape==='circle')B=bodies[i];
  }
  if(!B)return {err:'no-ball'};
  var r=B.rad||12, x=arg.wallX-arg.gap-r, y=arg.y;
  // ★仪器坑（R119 现场抓到，务必照抄）：**绝不能**直接写 mb.position ——
  //   Matter 的 position 是 vertices 的派生量；直写只挪质心、不动 vertices/bounds，
  //   而宽相（Detector）读的是 bounds ⇒ 球对求解器「原地不动」，会一路穿过墙，
  //   并量出 A 臂 e_eff=−1.000 这种「改前也绿」的假绿（正是尺子失效的告警）。
  //   必须走 Matter.Body.setPosition（内部 Vertices.translate + Bounds.update）。
  //   产品自己的注释也写了这条契约（index.html:2771）。
  Matter.Body.setPosition(B.mb,{x:x,y:y});
  Matter.Body.setAngle(B.mb,0);
  B.mb.positionPrev.x=x;B.mb.positionPrev.y=y;      // 归零速度／角速度
  B.mb.anglePrev=0;B.mb.angularVelocity=0;
  B.mb.velocity.x=0;B.mb.velocity.y=0;
  B.mb.force.x=0;B.mb.force.y=0;
  Matter.Sleeping.set(B.mb,false);
  if(!window.__L.hooked){
    window.__L.hooked=true;
    Matter.Events.on(MW.engine,'beforeUpdate',function(){
      var b=null;
      for(var j=bodies.length-1;j>=0;j--){
        if(bodies[j].kind==='W'&&bodies[j].wshape==='circle')b=bodies[j];
      }
      if(b&&b.mb)window.__L.vs.push(+(b.mb.position.x-b.mb.positionPrev.x).toFixed(3));
    });
  }
  window.__L.vs.length=0;
  return {r:+r.toFixed(2),x:+x.toFixed(2),y:+y.toFixed(2),mass:+B.mb.mass.toFixed(3),
          im:+B.mb.inverseMass.toFixed(5)};
}"""

KICK = r"""(arg)=>{
  var B=null;
  for(var i=bodies.length-1;i>=0;i--){
    if(bodies[i].kind==='W'&&bodies[i].wshape==='circle')B=bodies[i];
  }
  if(!B)return {err:'no-ball'};
  Matter.Sleeping.set(B.mb,false);
  Matter.Body.setVelocity(B.mb,{x:arg.v/60,y:0});   // MU-01：setter 入参 = px/s ÷ 60
  return {ok:true};
}"""


def run_arm(pg, fix):
    """一个臂跑完整个速度矩阵。返回 {v: (e_eff, minvx_px_s)}"""
    pg.goto(URL)
    pg.wait_for_timeout(900)
    info = pg.evaluate(SETUP, {"fix": fix})
    pg.evaluate(DRAW_BALL)
    # 画一个圆（半径约 12）
    pg.mouse.move(300, 400 - 12)
    pg.mouse.down()
    pg.mouse.move(300, 400 + 12, steps=6)
    pg.mouse.up()
    pg.wait_for_timeout(700)
    table = {}
    for v in SPEEDS:
        pg.evaluate(PLACE, {"wallX": WALL_X, "gap": GAP, "y": 400})
        pg.wait_for_timeout(250)
        pg.evaluate(PLACE, {"wallX": WALL_X, "gap": GAP, "y": 400})   # 再摆一次，确保静止
        pg.evaluate(KICK, {"v": v})
        pg.wait_for_timeout(WAIT_MS)
        vs = pg.evaluate("()=>window.__L.vs")
        vs = [x for x in vs if x is not None]
        # 子步速度 ×240 = px/s（RULE: positionPrev 差值 1/240s）
        mn = min(vs) * 240 if vs else None
        e_eff = (-mn / v) if (mn is not None and v) else None
        table[v] = (e_eff, mn)
    return info, table


def main():
    res = {}
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        for tag, fix in (("A", False), ("B", True)):
            info, table = run_arm(pg, fix)
            res[tag] = table
            print("[%s 臂] setup=%s" % (tag, info))
            for v in SPEEDS:
                e_eff, mn = table[v]
                print("   kick %4d px/s → 反弹 %8.2f px/s   e_eff = %s"
                      % (v, mn if mn is not None else float("nan"),
                         ("%.3f" % e_eff) if e_eff is not None else "None"))
        br.close()

    print("\n== 对照表（e_eff = −min(vx)/v，BALL_REST=0.52）==")
    print("  v(px/s) |   A 臂(修前) |   B 臂(修后)")
    for v in SPEEDS:
        a = res["A"][v][0]
        b = res["B"][v][0]
        print("  %7d | %11s | %11s"
              % (v, ("%.3f" % a) if a is not None else "-",
                 ("%.3f" % b) if b is not None else "-"))

    # ---- 判据（有牙：「慢速窗内 A 死 B 活」+「快分支 A 活」两条都要成立）------------
    # 只写「两臂都取到样本」是没牙的：R119 之前的基线跑出来也是样本齐全。
    SLOW = [v for v in SPEEDS if v <= 110]
    FAST = [v for v in SPEEDS if v >= 130]
    okA_slow = all(res["A"][v][0] is not None and res["A"][v][0] <= 0.05 for v in SLOW)
    okA_fast = all(res["A"][v][0] is not None and 0.45 <= res["A"][v][0] <= 0.60 for v in FAST)
    okB_all = all(res["B"][v][0] is not None and 0.45 <= res["B"][v][0] <= 0.60 for v in SPEEDS)
    print("\n== 判据 ==")
    print("  A 臂：v≤110「完全无反弹」(e_eff≤0.05)            : %s" % okA_slow)
    print("  A 臂：v≥130「快分支本来就对」(0.45≤e_eff≤0.60)   : %s" % okA_fast)
    print("  B 臂：全区间 0.45≤e_eff≤0.60                     : %s" % okB_all)
    print("\n页面异常:", errs[:3] if errs else "无")
    complete = all(res[k][v][0] is not None for k in res for v in SPEEDS)
    print("R119D_ALL_OK: %s" % (complete and okA_slow and okA_fast and okB_all and not errs))
    return 0


if __name__ == "__main__":
    sys.exit(main())
