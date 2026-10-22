# -*- coding: utf-8 -*-
"""R93 诊断（只打印，不改产品）：高中模式下弹簧连两个物体后「垂直方向像刚体」是怎么来的。

用户原话：「还有一个问题，高中模式下弹簧和两物体相连后，连接点的位置也不变，也就是如果弹簧
连接了两个正方体，如果给其中一个正方体施加一个横向的力，则整体会一起运动，也就是相当于在
垂直于弹簧方向上他们相当于是一个刚体」。

━━ 仪器的第一次作废（记在这里，别重犯） ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
第一版给 A 一个「−400 px/s」的 kick，直接 `Matter.Body.setVelocity(mb,{y:-400})` —— 这是 MU-01
的 60 倍坑：`velocity` 属性值与 setter 入参同构，单位是「每 1/60s」（prop），真值 = prop×60。
于是「−400 px/s」实为 −24000 px/s，四臂全部弹道飞散（A 位移 23000px，B/A 比 108%），连
「无锁」臂都显示 B 被带走 93% —— 读数完全饱和，**没有任何判别力**。本版一律 `vy/60`。

━━ 要查清的三件事 ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  ① 现象是否真的存在、量级多大（垂直于弹簧方向动 A，B 被带走多少）；
  ② 是**哪一条机制**造成的 —— 三条候选（都在 index.html 1230~1420 行）：
     · `springGuideForce`（R64）：锚点相对导轨的纯垂直偏移 → 一根横向小弹簧把**每个**宿主的
       锚点拉回**同一条**导轨 ⇒ 两端锚点的垂直偏移被压到相等 ⇒ **相对垂直位移 = 0**（相对刚性）；
     · `springRailFollow`（R65/R66）：导轨每帧按参考偏移**整体平移**（参考 = 静止锚 > 正被拖的
       宿主 > 两端平均值），被拖时还把另一宿主**绝对对齐**到导轨上 ⇒ 整体能自由平移 + 拖拽时刚性搬运；
     · `refreshSpringGeom` 的端点投影：纯几何，不施力（但它是前两条的作用面）。
  ③ 高中模式的 dirLock 是 R83 **自动加**的（auto:true，见 makeSpring 1243），与手动「固定方向」
     共用同一个结构和同两条机制 —— 所以先把 auto 与手动量清楚，才知道用户报的是「R83 的新副作用」
     还是「R65/R66 的老语义」。

━━ 为什么这条耦合几乎一定来自导轨模型（物理依据，先写下来备查）━━━━━━━━━━━━━━━━━━━━
自然长度处的弹簧**垂直于自身几乎没有刚度**：F = k(√(L²+x²) − L)，横向分量 ≈ k·x³/(2L²)
（三次方，不是线性）。所以「自由弹簧」被垂直拖开时，另一个物体在初期几乎不被带动；
而导轨模型给的是**线性横向弹簧**（`-keff*off`）⇒ 两端偏移被强制相等。两者的差别在**小位移**
时最干净，本仪器因此同时取 60px 与 200px 两档位移。

━━ 五部分仪器（GRAV=0 隔离台，排掉地面接触）━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  第 1 部分 真鼠标垂直拖 A（5 臂）：`drag_rel` 从 A 左缘中点按下、垂直拖 dy。读数 = 携带比
      ΔB.y/ΔA.y（拖拽结束时刻）、弹簧长度增量 cur−len、方向角峰峰、导轨 my 位移、端点 sag、
      松手后 700ms 的收敛。⚠「cur−len」是关键读数：导轨模型先投影 ⇒ 轴向坐标原样保留 ⇒ 纯垂直
      位移**不改变弹簧长度**（形变 0 ⇒ 主弹力通道无感）；自由弹簧则会斜掉、被拉长。
  第 2 部分 静止锚 + 给 B 一个**垂直**初速（prop = 真值/60）：测横向刚度是否先天存在。
      锁定臂 ⇒ B 绕导轨**有界振荡**；自由臂 ⇒ B **单调漂移**不再回来（横向刚度≈0）。
  第 3 部分 机制隔离：在「高中 + auto」下逐条 monkey-patch 掉 guide/follow，定位横向刚度由谁提供。
  第 4 部分 **备选语义实测**（用户拍板前的决策依据）：用产品自己的函数 + 暂时把 `grab` 藏起来
      （⇒ 优先级②③自动退化成「平均参考」、R66 绝对搬运块随之失效）量出「去硬搬」后的携带比；
      再对比「去导轨」（dirLock=null = 回退 R83）—— 三个选项的**实测代价**摆在同一张表上。
      ⚠ 第 4 部分的 B 变体不是产品改动，是诊断用的等价开关（借产品自身代码，不手抄简化路径）。
  第 5 部分 「既不刚、也不斜」唯一可能的形态：保留导轨（端点仍投影在轴上 ⇒ 弹簧不动方向）
      但**关掉横向导向力**。代价量化为「端点脱开」（锚点 vs 投影端点的距离）—— 没被拖的那个
      物体，弹簧端点会飘在它外面，间距 = 它的垂直偏移量。

  第 6 部分 用户原话的**纯物理版**（不走鼠标）：A、B 都自由，给 A 一个垂直初速。实测携带比
      0.93（auto 锁）vs 0.03（无锁）⇒ 「施加一个横向的力」同样会把另一个物体整体带走，
      而且这条通道不靠 R66 的硬搬，走的是「导轨追平均值 + 导向力」这条**必然刚性**的回路。

━━ 实测结论摘要（详细数据见 INVARIANTS §23）━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  · 现状携带比 = **1.00**（鼠标拖）/ **0.93**（纯物理力）；弹簧形变 0.00px、方向角变化 0.00°。
  · 逐帧刚性搬运 ← `springRailFollow` 的 **R66 绝对对齐块**（关掉 guide 仍是 1.00，说明不靠力）；
    横向刚度（静止锚下 B 不漂走、绕导轨振荡 ±28px）← `springGuideForce`（关掉 ⇒ B 漂移 283px）。
  · auto 锁与手动「固定方向」在拖拽通道上**逐位等价** ⇒ 这是 R83 把 R65/R66 的语义自动开给了
    高中模式的每一根弹簧，不是新机制。
  · **「导轨参考改成平均值」不是解药**（实测仍 1.00）：导轨追平均值是正反馈，固定点必为 B=A。
  · 三角困境：①弹簧永不变方向 ②两端都贴着物体 ③两物体垂直互不耦合 —— 只能取二。

用法： D:/python3.12.1/python.exe _diag_r93a_rigid.py [index.html]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite, drag_rel

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

# ────────────────────────────────────────────────────────────────────────────
# 夹具：两个 90x90 方块 + 一根**水平**弹簧（连侧面中点：水平方向 r×F≡0 ⇒ 不含力矩通道）
#   · cfg.mode      'high' / 'uni'
#   · cfg.manualLock true ⇒ 手动加锁（与右键「固定方向」同构，无 auto 标记）
#   · cfg.noLock     true ⇒ 清掉 dirLock（模拟「没有导轨」）
#   · cfg.staticA    true ⇒ A 变静止锚（R65 参考点优先级 ①）
#   · cfg.cy/ax/gap  位置与间距（gap 决定初始距离；makeSpring 会把 L₀ 钳到 [110,340]）
# 采样器每帧记：A.y / B.y（Matter 真值）、弹簧方向角、导轨 my、两端 sag、cur、是否正在拖拽。
# ────────────────────────────────────────────────────────────────────────────
RIGJS = r"""(cfg)=>{
  var i;
  for(i=bodies.length-1;i>=0;i--){var b=bodies[i];if(typeof removeMatterBody==='function')removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE=cfg.mode;
  if(typeof ensureMatter==='function')ensureMatter();
  if(window.__g0==null)window.__g0=GRAV;
  GRAV=(cfg.grav==null)?window.__g0:cfg.grav;
  var hw=45,hh=45;
  function box(x,y){return mkBoundary([[x-hw,y-hh],[x+hw,y-hh],[x+hw,y+hh],[x-hw,y+hh]],
                                     {shape:'poly',closed:true});}
  var A=box(cfg.ax,cfg.cy),B=box(cfg.ax+cfg.gap,cfg.cy);
  if(!A||!B)return {err:'box null'};
  var S=makeSpring(A.x+hw,A.y,B.x-hw,B.y);
  S.anc[0]={B:A};springAnchorOffset(S,0);
  S.anc[1]={B:B};springAnchorOffset(S,1);
  refreshSpringGeom(S);
  if(cfg.manualLock)S.dirLock={mx:S.x,my:S.y,ux:1,uy:0};
  if(cfg.noLock)S.dirLock=null;
  if(cfg.staticA){A.fixed=true;Matter.Body.setStatic(A.mb,true);}
  [A,B].forEach(function(b){Matter.Body.setVelocity(b.mb,{x:0,y:0});
    Matter.Body.setAngularVelocity(b.mb,0);Matter.Sleeping.set(b.mb,false);});
  window.__A=A;window.__B=B;window.__S=S;
  window.__rec=[];window.__recOn=false;
  if(!window.__recLoop){
    window.__recLoop=true;
    (function loop(){
      if(window.__recOn&&window.__A&&window.__S){
        var A2=window.__A,B2=window.__B,S2=window.__S,Lk=S2.dirLock;
        var w0=springAnchoredWorld(S2,0),w1=springAnchoredWorld(S2,1);
        window.__rec.push([A2.mb?A2.mb.position.y:A2.y, B2.mb?B2.mb.position.y:B2.y,
          S2.th*57.29578, Lk?Lk.my:0,
          (w0?Math.hypot(w0.x-S2.e0.x,w0.y-S2.e0.y):0),
          (w1?Math.hypot(w1.x-S2.e1.x,w1.y-S2.e1.y):0),
          S2.cur,(typeof grab!=='undefined'&&grab&&grab.kind==='body')?1:0]);
      }
      requestAnimationFrame(loop);
    })();
  }
  return {mode:PHYS_MODE,gap:B.x-A.x,len:S.len,cur:S.cur,GRAV:GRAV,staticA:!!cfg.staticA,
          dirLock:S.dirLock?{ux:S.dirLock.ux,uy:S.dirLock.uy,auto:!!S.dirLock.auto,
                             mx:+S.dirLock.mx.toFixed(1),my:+S.dirLock.my.toFixed(1)}:null,
          Ax:A.x,Ay:A.y,Bx:B.x,By:B.y,
          isStatic:!!(A.mb&&A.mb.isStatic)};}"""

RECON = "()=>{window.__rec=[];window.__recOn=true;return true;}"
REGOFF = "()=>{window.__recOn=false;return {d:window.__rec};}"

# 第 2/3 部分：给 B 一个**垂直**初速。MU-01：真值 px/s ⇒ prop = vy/60。
KICKB = r"""(cfg)=>{
  var B=window.__B;
  Matter.Sleeping.set(B.mb,false);
  Matter.Body.setVelocity(B.mb,{x:0,y:cfg.vy/60});
  return {vyProp:B.mb.velocity.y,vyTrue:B.mb.velocity.y*60};}"""

# 第 3 部分：机制隔离（monkey-patch 运行期，不动磁盘）
ISOLATE = r"""(cfg)=>{
  if(!window.__origGuide)window.__origGuide=springGuideForce;
  if(!window.__origFollow)window.__origFollow=springRailFollow;
  springGuideForce=cfg.killGuide?function(){}:window.__origGuide;
  springRailFollow=cfg.killFollow?function(){}:window.__origFollow;
  [window.__A,window.__B].forEach(function(b){
    Matter.Body.setVelocity(b.mb,{x:0,y:0});Matter.Body.setAngularVelocity(b.mb,0);
    Matter.Sleeping.set(b.mb,false);});
  return {guideOff:!!cfg.killGuide,followOff:!!cfg.killFollow};}"""

# 第 4 部分备选语义：把 grab 临时藏起来再调产品自己的 springRailFollow
#   ⇒ 优先级②「被拖的锚完全跟随」与优先级③后的 R66 绝对搬运块**同时**失效，
#     只剩「静止锚钉死 / 两端偏移取平均」这一支 —— 正是「保留导轨但去掉逐帧硬搬」的语义。
NOHARD = r"""(cfg)=>{
  if(!window.__origFollow2)window.__origFollow2=springRailFollow;
  if(cfg.noHardCarry){
    springRailFollow=function(B){
      var g=grab;
      grab={kind:null,obj:null,gx:0,gy:0,lx:0,ly:0,t:0,svx:0,svy:0,start:0};
      try{window.__origFollow2(B);}finally{grab=g;}
    };
  }else{springRailFollow=window.__origFollow2;}
  [window.__A,window.__B].forEach(function(b){
    Matter.Body.setVelocity(b.mb,{x:0,y:0});Matter.Body.setAngularVelocity(b.mb,0);
    Matter.Sleeping.set(b.mb,false);});
  return {noHardCarry:!!cfg.noHardCarry};}"""


def pp(a):
    return max(a) - min(a)


def drag_metrics(tr, post):
    """拖拽臂读数。dA/dB 取「最后一个仍在拖拽的样本」——松手后 A 还会飞，不能取末样本。"""
    yA = [r[0] for r in tr]; yB = [r[1] for r in tr]
    cur = [r[6] for r in tr]; th = [r[2] for r in tr]; rmy = [r[3] for r in tr]
    held = [i for i, r in enumerate(tr) if r[7] == 1]
    k = held[-1] if held else len(tr) - 1
    dA = yA[k] - yA[0]; dB = yB[k] - yB[0]
    return dict(dA=dA, dB=dB, carry=(dB / dA if abs(dA) > 1e-6 else 0.0),
                dcur=max(cur) - cur[0], dth=pp(th), drmy=pp(rmy),
                sag0=max(r[4] for r in tr), sag1=max(r[5] for r in tr),
                pA=(post[-1][0] - yA[0]) if post else 0.0,
                pB=(post[-1][1] - yB[0]) if post else 0.0,
                n=len(tr), held=len(held))


def kick_metrics(tr, y0):
    """垂直初速臂读数。flips = Δy 穿零次数（有界振荡 ⇒ 多次穿零；单调漂移 ⇒ 0 次）。"""
    dy = [r[1] - y0 for r in tr]
    flips = sum(1 for i in range(1, len(dy)) if dy[i - 1] * dy[i] < 0 and abs(dy[i] - dy[i - 1]) > 1e-9)
    return dict(pk=max(abs(v) for v in dy), hi=max(dy), lo=min(dy), end=dy[-1],
                flips=flips, sag=max(max(r[4], r[5]) for r in tr))


def do_drag(pg, cfg, dy):
    """建夹具 → 拖拽 → 收两段录制。返回 (st, metrics)。"""
    st = pg.evaluate(RIGJS, cfg)
    if st.get("err"):
        return st, None
    pg.wait_for_timeout(800)
    pg.evaluate(RECON)
    drag_rel(pg, 0, dy, 600)
    tr = pg.evaluate(REGOFF)["d"]
    pg.evaluate(RECON)
    pg.wait_for_timeout(700)
    post = pg.evaluate(REGOFF)["d"]
    if not tr:
        return st, None
    return st, drag_metrics(tr, post)


def main():
    print("=" * 104)
    print("R93 诊断：高中模式弹簧的「垂直方向刚性」  基线 = %s" % HTML)
    print("=" * 104)

    with Suite(viewport=(1500, 1000), html=HTML) as s:
        pg = s.page

        # ── 第 1 部分：真鼠标垂直拖 A ────────────────────────────────────────
        print("\n【第 1 部分】真鼠标垂直拖 A（GRAV=0，两档位移）")
        print("  携带比 = ΔB.y/ΔA.y（拖拽结束时刻）| cur−len = 弹簧形变（导轨模型下纯垂直位移应为 0）")
        print("  sag = 锚点与投影端点的距离（导轨残余剪切，只对锁定臂有意义）")
        print("-" * 104)
        drag_arms = [
            ("高中+auto锁  ", {"mode": "high", "manualLock": False, "noLock": False}),
            ("高中+无锁    ", {"mode": "high", "manualLock": False, "noLock": True}),
            ("大学+手锁    ", {"mode": "uni",  "manualLock": True,  "noLock": False}),
            ("大学+无锁    ", {"mode": "uni",  "manualLock": False, "noLock": True}),
            ("高中+auto锚定", {"mode": "high", "manualLock": False, "noLock": False, "staticA": True}),
        ]
        for name, cfg in drag_arms:
            for dy in (60, 200):
                pg.goto(s.url); pg.wait_for_timeout(700)
                c = dict(cfg); c.update({"grav": 0.0, "ax": 560, "cy": 430, "gap": 460})
                st, m = do_drag(pg, c, dy)
                if m is None:
                    print("  %s dy=%+d 夹具失败/无采样 %s" % (name, dy, st)); continue
                print("  %s dy=%+4d | ΔA=%+7.2f ΔB=%+7.2f ⇒ 携带比 %5.2f | cur−len 峰值 %6.2f px"
                      " | 方向角峰峰 %6.2f° | 导轨 my 位移 %7.2f | sag(A/B) %.2f/%.2f | 松手后 ΔA=%+7.2f ΔB=%+7.2f"
                      % (name, dy, m["dA"], m["dB"], m["carry"], m["dcur"], m["dth"], m["drmy"],
                         m["sag0"], m["sag1"], m["pA"], m["pB"]))
                sys.stdout.flush()

        # ── 第 2 部分：静止锚 + B 的垂直初速 ─────────────────────────────────
        print("\n【第 2 部分】A 静止锚 + B 垂直初速（真值 200 px/s ⇒ prop=200/60）")
        print("  锁定 ⇒ 绕导轨有界振荡（穿零多次、峰值小）；自由 ⇒ 单调漂移不回来（横向刚度≈0）")
        print("-" * 104)
        for name, cfg in [("高中+auto锁", {"mode": "high", "manualLock": False, "noLock": False}),
                          ("高中+无锁  ", {"mode": "high", "manualLock": False, "noLock": True}),
                          ("大学+手锁  ", {"mode": "uni",  "manualLock": True,  "noLock": False}),
                          ("大学+无锁  ", {"mode": "uni",  "manualLock": False, "noLock": True})]:
            pg.goto(s.url); pg.wait_for_timeout(700)
            c = dict(cfg); c.update({"grav": 0.0, "ax": 500, "cy": 430, "gap": 460, "staticA": True})
            st = pg.evaluate(RIGJS, c)
            if st.get("err"):
                print("  %s 夹具失败 %s" % (name, st)); continue
            pg.wait_for_timeout(800)
            y0 = pg.evaluate("()=>window.__B.mb.position.y")
            k = pg.evaluate(KICKB, {"vy": 200})
            pg.evaluate(RECON); pg.wait_for_timeout(1400)
            m = kick_metrics(pg.evaluate(REGOFF)["d"], y0)
            print("  %s | prop vy=%+.3f（真值 %+.0f px/s）| Δy 上 %+7.2f 下 %+7.2f 末 %+7.2f"
                  " | 穿零 %2d 次 | sag 峰值 %6.2f | 形态=%s"
                  % (name, k["vyProp"], k["vyTrue"], m["hi"], m["lo"], m["end"], m["flips"],
                     m["sag"], "有界振荡" if m["flips"] >= 2 else "单调漂移"))
            sys.stdout.flush()

        # ── 第 3 部分：机制隔离 ──────────────────────────────────────────────
        print("\n【第 3 部分】机制隔离：高中 + auto 锁（A 静止锚 + B 垂直初速）")
        print("-" * 104)
        for label, kc in [("全通道开（基线）", {}),
                          ("关 springGuideForce", {"killGuide": True}),
                          ("关 springRailFollow", {"killFollow": True}),
                          ("两条都关", {"killGuide": True, "killFollow": True})]:
            pg.goto(s.url); pg.wait_for_timeout(700)
            st = pg.evaluate(RIGJS, {"mode": "high", "manualLock": False, "noLock": False,
                                     "grav": 0.0, "ax": 500, "cy": 430, "gap": 460, "staticA": True})
            if st.get("err"):
                print("  %s 夹具失败 %s" % (label, st)); continue
            pg.wait_for_timeout(800)
            f = pg.evaluate(ISOLATE, kc); pg.wait_for_timeout(80)
            y0 = pg.evaluate("()=>window.__B.mb.position.y")
            pg.evaluate(KICKB, {"vy": 200})
            pg.evaluate(RECON); pg.wait_for_timeout(1400)
            m = kick_metrics(pg.evaluate(REGOFF)["d"], y0)
            print("  %-20s (guideOff,followOff)=(%s,%s) | Δy 上 %+7.2f 下 %+7.2f 末 %+7.2f"
                  " | 穿零 %2d 次 | sag %6.2f | 形态=%s"
                  % (label, f["guideOff"], f["followOff"], m["hi"], m["lo"], m["end"],
                     m["flips"], m["sag"], "有界振荡" if m["flips"] >= 2 else "单调漂移"))
            sys.stdout.flush()

        # ── 第 4 部分：备选语义实测 ──────────────────────────────────────────
        print("\n【第 4 部分】备选语义实测（真鼠标垂直拖 60px）—— 「不刚」要付出什么代价")
        print("  A 现状=导轨+逐帧硬搬 | B 导轨改「平均参考」(借产品自身代码,临时藏 grab) | C 去导轨=R83 前的自由弹簧")
        print("-" * 104)
        for label, cfg, hc in [
                ("A 现状（导轨+硬搬）  ", {"mode": "high"}, False),
                ("B 去硬搬（平均参考）", {"mode": "high"}, True),
                ("C 去导轨（自由旋转）", {"mode": "high", "noLock": True}, False)]:
            pg.goto(s.url); pg.wait_for_timeout(700)
            c = dict(cfg); c.update({"grav": 0.0, "ax": 560, "cy": 430, "gap": 460})
            st = pg.evaluate(RIGJS, c)
            if st.get("err"):
                print("  %s 夹具失败 %s" % (label, st)); continue
            pg.wait_for_timeout(800)
            pg.evaluate(NOHARD, {"noHardCarry": hc}); pg.wait_for_timeout(80)
            pg.evaluate(RECON)
            drag_rel(pg, 0, 60, 600)
            tr = pg.evaluate(REGOFF)["d"]
            pg.evaluate(RECON); pg.wait_for_timeout(700)
            post = pg.evaluate(REGOFF)["d"]
            if not tr:
                print("  %s 无采样" % label); continue
            m = drag_metrics(tr, post)
            print("  %s | ΔA=%+7.2f ΔB=%+7.2f ⇒ 携带比 %5.2f | cur−len 峰值 %6.2f"
                  " | 方向角峰峰 %6.2f° | 端点脱开(A/B) %.2f/%.2f | 松手后 ΔA=%+7.2f ΔB=%+7.2f"
                  % (label, m["dA"], m["dB"], m["carry"], m["dcur"], m["dth"],
                     m["sag0"], m["sag1"], m["pA"], m["pB"]))
            sys.stdout.flush()

        # ── 第 5 部分：保留导轨、去掉搬运/导向力 ─────────────────────────────
        print("\n【第 5 部分】保留导轨（弹簧不改方向）但去掉搬运/导向力（真鼠标垂直拖 60px）")
        print("  「既不刚、也不斜」的两种实现形态，代价都量成「端点脱开」（锚点 vs 投影端点的距离）")
        print("-" * 104)
        for label, kc in [("① 关 guide（保留 R66 硬搬）", {"killGuide": True}),
                          ("② 关 guide + 关 follow（只剩投影）", {"killGuide": True, "killFollow": True})]:
            pg.goto(s.url); pg.wait_for_timeout(700)
            st = pg.evaluate(RIGJS, {"mode": "high", "manualLock": False, "noLock": False,
                                     "grav": 0.0, "ax": 560, "cy": 430, "gap": 460})
            if st.get("err"):
                print("  %s 夹具失败 %s" % (label, st)); continue
            pg.wait_for_timeout(800)
            pg.evaluate(ISOLATE, kc); pg.wait_for_timeout(80)
            pg.evaluate(RECON)
            drag_rel(pg, 0, 60, 600)
            tr = pg.evaluate(REGOFF)["d"]
            pg.evaluate(RECON); pg.wait_for_timeout(700)
            post = pg.evaluate(REGOFF)["d"]
            if not tr:
                print("  %s 无采样" % label); continue
            m = drag_metrics(tr, post)
            print("  %s | ΔA=%+7.2f ΔB=%+7.2f ⇒ 携带比 %5.2f | cur−len 峰值 %6.2f"
                  " | 方向角峰峰 %6.2f° | 端点脱开(A/B) %.2f/%.2f | 松手后 ΔA=%+7.2f ΔB=%+7.2f"
                  % (label, m["dA"], m["dB"], m["carry"], m["dcur"], m["dth"],
                     m["sag0"], m["sag1"], m["pA"], m["pB"]))
            sys.stdout.flush()

        # ── 第 6 部分：不走鼠标、纯物理通道 ──────────────────────────────────
        print("\n【第 6 部分】用户原话场景的纯物理版：**给同一个物体施加一个横向的力**（A 自由、B 自由）")
        print("  真值 200 px/s 的垂直初速打在 A 上（prop=200/60）；读数取「最后 30 帧时间平均」消除无阻尼振荡")
        print("-" * 104)
        for name, cfg in [("高中+auto锁", {"mode": "high", "manualLock": False, "noLock": False}),
                          ("高中+无锁  ", {"mode": "high", "manualLock": False, "noLock": True}),
                          ("大学+手锁  ", {"mode": "uni",  "manualLock": True,  "noLock": False}),
                          ("大学+无锁  ", {"mode": "uni",  "manualLock": False, "noLock": True})]:
            pg.goto(s.url); pg.wait_for_timeout(700)
            c = dict(cfg); c.update({"grav": 0.0, "ax": 460, "cy": 430, "gap": 460})
            st = pg.evaluate(RIGJS, c)
            if st.get("err"):
                print("  %s 夹具失败 %s" % (name, st)); continue
            pg.wait_for_timeout(800)
            a0 = pg.evaluate("()=>({a:window.__A.mb.position.y,b:window.__B.mb.position.y,"
                             "th:window.__S.th*57.29578})")
            pg.evaluate("()=>{var A=window.__A;Matter.Sleeping.set(A.mb,false);"
                        "Matter.Body.setVelocity(A.mb,{x:0,y:200/60});return 1;}")
            pg.evaluate(RECON); pg.wait_for_timeout(1200)
            tr = pg.evaluate(REGOFF)["d"]
            dA = [r[0] - a0["a"] for r in tr]; dB = [r[1] - a0["b"] for r in tr]
            mAvgA = sum(dA[-30:]) / 30.0; mAvgB = sum(dB[-30:]) / 30.0
            thS = pp([r[2] for r in tr])
            print("  %s | ΔA 峰值 %+8.2f 时间平均 %+8.2f | ΔB 峰值 %+8.2f 时间平均 %+8.2f"
                  " ⇒ 携带比(时间平均) %5.2f | 方向角峰峰 %6.2f°"
                  % (name, max(dA, key=abs), mAvgA, max(dB, key=abs), mAvgB,
                     mAvgB / mAvgA if abs(mAvgA) > 1e-6 else 0.0, thS))
            sys.stdout.flush()

        print("\n[页内错误] %s" % (s.pageerrors or "无"))
    print("=" * 104)


if __name__ == "__main__":
    main()
