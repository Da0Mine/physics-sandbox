# -*- coding: utf-8 -*-
"""R93 回归 —— 「连接点钉在物体上 + 弹簧只许水平/竖直」的**每帧宿主对齐**。

用户原话（本轮的落地需求）：
  「我知道弹簧现在状态下是刚体，但是有个问题就是弹簧与物体连接后，**弹簧会在与物体的连接面上
    移动**，但是我要的是它**不移动**，连带着固定点成为弹簧垂直方向的刚体」

★★ R95 起的适用面收窄（2026-09-18，**先读这段再看夹具**）★★
用户 R95 的原话：「那个悬空抖动还是没有解决，改一个东西吧，高中模式下，如果弹簧是**水平**的，
则两端的**连接点可以变动**，保证两个物体与地面接触」。
水平导轨的法向**就是重力方向** —— 把宿主搬到导轨上等于用一根无形竖杆把物体吊在半空（旧两轮
R93/R94 实测：悬空端恒停在离地 92px、每帧被搬 1.26px 永不收敛）。所以 R95 把这条刚性收窄成
`PHYS_MODE==='high' && 导轨水平` 之外才生效（判据函数 `springRailRelaxed`，见产品注释）。
⇒ **本套件的夹具因此从高中模式挪到大学模式**（`BASE.mode='uni'` + 手动给一把导轨，等价于右键
「固定方向」）。判据、阈值、断言一字未改 —— 大学模式那条代码路径 R95 一字未动，判别力不变；
高中 + 水平那一侧的新契约由 `_probe_r94.py` 组 B（B1~B11）接手。竖直导轨两侧都仍走旧路径。
（这条纪律来自 R94：**新功能「放宽」某个判据时，判据的适用面要靠回归重新定界**，不能默认旧断言
还成立、也不能直接把红当假红 —— 先把「放宽的是什么」写进契约，再决定判据搬到哪里。）

━━ 契约 ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
`springRailFollow` 里原本只有「拖拽中」才做的**绝对对齐**（R66）升级为**每帧**：
把可动宿主的锚点沿导轨法向搬回导轨（差分校准，整体平移量不受影响），法向速度在**没有**静止/被拖
参考时取可动宿主的**平均**（保动量；有参考时归零 = 刚性连杆接到墙/指针）。
于是「端点 = 真锚点」（refreshSpringGeom 的投影退化成恒等）⇒ 连接点不再沿物体表面滑动，
而弹簧方向仍由 dirLock 锁死 ⇒ 不斜。两组几何要求同时成立 —— 这是唯一能做到的方式
（搬端点 ⇔ 滑动；搬宿主 ⇔ 不滑动）。

━━ 分组 ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
组 A **连接点不滑动**（核心判据）：
     A1 静止锚 + 自由方块 + 垂直初速（GRAV=0）—— 旧基线是**永不衰减**的 ±29.5px 振荡（高中 damp=0）
     A2 同夹具开重力（方块被水平弹簧吊着）—— 旧基线是**恒定 160px** 偏移（弹簧画在方块外面）
     A3 两端都自由 + 给 A 垂直初速 —— 旧基线 |o| 峰值 14.2px（导轨取平均 ⇒ 两端各滑一半）
     A4 真鼠标拖自由方块垂直 60px（拖拽中 + 松手后 1.2s）—— 旧基线拖拽中 15px、松手 12px
     判据：|o| = 锚点相对导轨的法向偏移 = **连接点在物体表面爬了多远**；要求全程 < 0.5px
     ⚠ 为什么不量「端点 vs 锚点」的距离：那个量在有 dirLock 时恒等于 |o|，但夹具里若端点被
       别处改写（例如自由端跟随）会混入噪声；|o| 口径单一、且直接就是用户看到的那个滑动量。
组 B **弹簧不倾斜**（高中规则⑥不许退化成斜弹簧）：A1~A4 全程 th 与初始轴方向差 < 0.05°
组 C **整体垂直平移必须保留**（R65 的「整体一起动」；本改动最容易踩坏的地方 ——
     若法向速度直接清零，一对物体会在垂直方向彻底动不了）：
     C1 两端自由 + 给 A 垂直初速 200px/s：B 被带走（携带比 > 0.8，取末 30 帧时间平均）
     C2 同一读数：A 的垂直位移**不是 0**（> 20px）—— 实现成"速度清零"时 A 根本动不了 ⇒ C2 红
组 D **指针 owns the pose**：真鼠标把自由方块垂直拖 60px，A 的位移必须 ≈ 鼠标行程（> 50px）
组 E **负对照（无锁臂）+ 刚性连杆语义**：
     E1 同夹具清掉 dirLock + 同样的 kick ⇒ 方块**真的被推走**（|ΔB| > 30px）且弹簧**真的会斜**
        （> 5°）—— 否则 A/B 组的绿只是夹具把 th 冻住、或 kick 根本没打进去（本套件的第一次
        运行就是踩了这个：kick 打在**静止锚**上 ⇒ ΔA=ΔB=0 ⇒ A1/A2 空过，全靠自证断言抓出来）
     E2 有锁臂的**刚性连杆**语义：静止锚 + 垂直初速 ⇒ 方块的垂直位移 ≈ 0（被钉在导轨上）。
        这是用户拍板语义的**必然推论**（连接点焊死 + 弹簧只许水平/竖直 ⇒ 垂直方向无限刚性），
        改动它属于**语义变更**，不是在修 bug —— 所以在这里显式钉住。

━━ 仪器自证（每条臂都跑）━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
kick / 录制之前先跑 `alive()`：轮询 `MW.engine.timing.timestamp` 是否真的推进，证明主循环在跑。
2026-09-18 变异测试踩过一次**加载竞态** —— 页面刚 goto 完，夹具建得起来、采样循环也在跑，但物理
一次都没步进 ⇒ 录到一整窗「一动不动」（m1/m3 的 C 段报 ΔA=0.00px，而同夹具同 kick 的 A3 段报
136px；单独复现 `_diag_r93c_anom.py` 与复跑探针都正常）。当时靠 C0 自证抓出来（自证救了一次），
但更该在源头挡住。另 C0b 回读 kick 后的竖直速度并落进 info ⇒ 下次能一眼分清「kick 没打进去」
还是「打进去了、但被产品抹平了」（M2 就是后者）。**回读的期望值不是 kick 值**：R93 的每帧对齐
会把法向速度在两端之间取平均（A 打 200、B 静止 ⇒ 回读两端各 ≈100），所以阈值定在 >20 而不是
>100 —— 定 >100 会假红（第一版就是这么错的）。

━━ 判别力（变异测试，2026-09-18 实跑；每份是一处产品副本改动）━━━━━━━━━━━━━━━━━━━━━
  M1 每帧对齐退回「只有拖拽时」（对齐段前插 `if(!(grab&&grab.kind==='body'))return;`）
     ⇒ **红 6 条，全在 A 组**：A1 |o|=28.3px、A2 127.6px、A3 14.4px、A4 2.9px，外加 A1/A2 的
       `want_static`（ΔB 各 −26.5px / +3.2px：宿主不再被钉在导轨上）。C/E/F/D 照旧绿。
  M2 法向速度一律清零（`vtgt` 恒 0）⇒ **红 3 条，全在 C 组**：C2 实测 ΔA 平均 1.67px（一对物体在
     垂直方向被钉死 —— 正是 R65「整体一起动」被踩坏的形态）、C0 自证红、**C0b 回读 0.0px/s**
     （kick 被立刻抹平）。⇒ M1/M2 红的**不是同一批断言** ⇒ A 组与 C 组各自都有抓握力。
  M3 只对齐一端（`align.push` 前加 `align.length<1` 守卫）⇒ **红 2 条**：A3 |o|=3.47px（另一端仍滑）、
     A4 0.94px。A1/A2 **绿** —— 那两个夹具本来只有一端可动。
  M4 连「正被鼠标拖的宿主」也一起对齐（去掉条件里的 grab 判断）⇒ **全绿（等价变异，抓不住）**。
     原因：A4 用两端自由夹具，`drag` 分支已把导轨搬到被拖锚点身上 ⇒ 再对齐它是 no-op。
     要有判别力得用「静止锚 + 拖自由端」，但那个夹具下 **|o| ≈ 拖拽行程是已接受的语义**
     （导轨钉在墙上 = 规则⑥，物体被指针搬离导轨 ⇒ 必然滑动），所以本套件不对它下判据。
     ⇒ **残余风险记在这里**：将来若有人把被拖宿主也纳入对齐，本套件发现不了（需人工过一眼）。
  R92 之前的旧基线（`backups/index_20260918_R93_pre.html`）：A 组**大声 SKIP**（无
  `springRailFollow._r93`）并照旧打印实测值；C/E/D/F 正常跑且全绿（说明这些判据不是靠 R93 才绿的）。

用法： D:/python3.12.1/python.exe _probe_r93.py [index.html]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite, drag_rel

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

# ── 夹具：两个 90x90 方块 + 水平弹簧（连侧面中点）。cfg.staticA ⇒ A 变静止锚（墙）。
# 采样器每帧记：o0/o1（两端锚点相对导轨的**法向偏移** = 连接点的滑动量）、th 偏离、
# A/B 的 y 位移。kick 一律打在**非静止**的那一端（打在静止锚上等于没打分）。
SLIDEFIX = r"""(cfg)=>{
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
  // R95：本套件跑**大学模式**（见文件头「适用面收窄」）。大学模式不会自动加导轨（那是高中
  //   模式 makeSpring 的行为），所以这里手动给一把 —— 与右键「固定方向」等价（**无 auto 标记**，
  //   于是 springRailRelaxed 恒为 false，走的正是 R64/R65/R66 那条一字未改的旧路径）。
  if(cfg.lock&&!cfg.noLock){
    var ldx=S.e1.x-S.e0.x,ldy=S.e1.y-S.e0.y,ld=Math.hypot(ldx,ldy)||1;
    S.dirLock={mx:(S.e0.x+S.e1.x)/2,my:(S.e0.y+S.e1.y)/2,ux:ldx/ld,uy:ldy/ld};
    refreshSpringGeom(S);
  }
  if(cfg.noLock)S.dirLock=null;
  if(cfg.staticA){A.fixed=true;Matter.Body.setStatic(A.mb,true);}
  [A,B].forEach(function(b){Matter.Body.setVelocity(b.mb,{x:0,y:0});
    Matter.Body.setAngularVelocity(b.mb,0);Matter.Sleeping.set(b.mb,false);});
  window.__A=A;window.__B=B;window.__S=S;
  window.__th0=S.th;window.__y0={a:A.y,b:B.y};
  window.__rec=[];window.__recOn=false;
  if(!window.__recLoop){
    window.__recLoop=true;
    (function loop(){
      if(window.__recOn&&window.__S){
        var S2=window.__S,Lk=S2.dirLock,w0=springAnchoredWorld(S2,0),w1=springAnchoredWorld(S2,1);
        var o0=null,o1=null;
        if(Lk){var nx=-Lk.uy,ny=Lk.ux;
          o0=(w0.x-Lk.mx)*nx+(w0.y-Lk.my)*ny;
          o1=(w1.x-Lk.mx)*nx+(w1.y-Lk.my)*ny;}
        window.__rec.push([o0,o1,(S2.th-window.__th0)*57.29578,
          (window.__A.mb.position.y-window.__y0.a),(window.__B.mb.position.y-window.__y0.b)]);
      }
      requestAnimationFrame(loop);
    })();
  }
  var cb=(typeof cv!=='undefined'&&cv&&cv.getBoundingClientRect)?cv.getBoundingClientRect():{x:0,y:0};
  return {len:S.len,cur:S.cur,GRAV:GRAV,dirLock:!!S.dirLock,auto:!!(S.dirLock&&S.dirLock.auto),
          Ax:A.x,Ay:A.y,Bx:B.x,By:B.y,cvx:cb.x,cvy:cb.y,staticA:!!cfg.staticA};}"""

CAPSJS = r"""()=>({mk:typeof mkBoundary==='function',ms:typeof makeSpring==='function',
                   rf:typeof springRailFollow==='function',
                   aw:typeof springAnchoredWorld==='function',
                   rg:typeof refreshSpringGeom==='function',
                   r93:!!(typeof springRailFollow==='function'&&springRailFollow._r93)})"""

RECON = "()=>{window.__rec=[];window.__recOn=true;return true;}"
REGOFF = "()=>{window.__recOn=false;return {d:window.__rec};}"

# 存活自检：读 Matter 引擎的计时器。**只有它真的在推进**才说明主循环在跑 —— 页面刚 goto 完
# 时（或 rAF 被节流时）夹具能建起来、采样循环也在跑，但物理步进一次都没发生 ⇒ 会录到一整窗
# 「一动不动」的假读数。2026-09-18 变异测试时就踩到过一次：m1/m3 的 C 段报 ΔA=0.00px，
# 而同夹具同 kick 的 A3 段报 136px；单独复现（`_diag_r93c_anom.py`）与复跑探针都正常
# ⇒ 纯属加载竞态。夹具自证（C0）当时确实红了，所以是「自证救了一次」，但更该在源头挡住。
ALIVE = ("()=>{var T=(window.MW&&MW.engine&&MW.engine.timing)?MW.engine.timing.timestamp:null;"
         "return {t:T};}")
# kick：把「给物体一个初速」写成一个原子操作（唤醒 + 清 sleep 计数 + 打速度）。
# ★ vy/60：`Matter.Body.setVelocity` 的属性值与 setter 入参同构，都是「每 1/60s」（MU-01），
#   直接写 px/s 会放大 60 倍（§23.5 第一版诊断整份作废就是它）。
KICKJS = ("(a)=>{var t=(a.t==='A')?window.__A:window.__B;"
          "t.mb.isSleeping=false;t.mb.sleepCounter=0;"
          "Matter.Sleeping.set(t.mb,false);"
          "Matter.Body.setVelocity(t.mb,{x:0,y:a.vy/60});"
          "return 1;}")
READV = ("(a)=>{var t=(a.t==='A')?window.__A:window.__B;"
         "return t.mb.velocity?(t.mb.velocity.y*60):null;}")


def slide(tr):
    """返回 (|o| 峰值, th 偏离峰值, ΔA 序列, ΔB 序列)。"""
    o = [max(abs(r[0]) if r[0] is not None else 0, abs(r[1]) if r[1] is not None else 0) for r in tr]
    return max(o), max(abs(r[2]) for r in tr), [r[3] for r in tr], [r[4] for r in tr]


def main():
    ok = True
    with Suite(viewport=(1500, 1000), html=HTML) as s:
        pg = s.page
        pg.goto(s.url); pg.wait_for_timeout(800)
        caps = pg.evaluate(CAPSJS)
        print("=" * 100)
        print("R93 回归：连接点每帧对齐到导轨（不滑动 + 不斜 + 保整体平移）  基线 = %s" % HTML)
        print("=" * 100)
        print("  能力体检: %s" % caps)
        if not (caps["mk"] and caps["ms"] and caps["rf"] and caps["aw"] and caps["rg"]):
            s.skip("整份（缺 makeSpring/springRailFollow/springAnchoredWorld/refreshSpringGeom）",
                   "该基线没有弹簧导轨通道，本套件无从下手")
        have93 = caps["r93"]
        if not have93:
            print("  !! 该基线**没有** R93（无 springRailFollow._r93 标记）—— A/B 组只打印实测值，"
                  "不做断言（旧行为就是「连接点会滑」，拿它当判据会假红）")
        # ★R95：mode='uni'（大学）+ 手动给导轨 —— 见文件头「适用面收窄」。判据一字未改。
        BASE = {"mode": "uni", "lock": True, "ax": 500, "cy": 430, "gap": 460, "grav": 0.0}
        KICKV = [None]          # 最近一次 kick 的回读竖直速度（px/s），仅诊断用

        def alive(tries=20, step=100):
            """等引擎计时器真的推进（= 主循环在跑）。返回 True/False 并大声报出。"""
            t_prev = pg.evaluate(ALIVE)["t"]
            for _ in range(tries):
                pg.wait_for_timeout(step)
                t_now = pg.evaluate(ALIVE)["t"]
                if t_prev is not None and t_now is not None and t_now > t_prev:
                    return True
                t_prev = t_now
            print("  !! 引擎计时器始终没推进（MW=%s）—— 该臂读数不可信，先查页面是否加载完成"
                  % pg.evaluate("()=>!!window.MW"))
            return False

        def run(cfg_key, kick=None, kickT="B", drag=0, t1=1200, t2=0):
            """建夹具 → 存活自检 → 可选 kick/拖拽 → 录一段（或两段）。kick 默认打 B。"""
            pg.goto(s.url); pg.wait_for_timeout(650)
            st = pg.evaluate(SLIDEFIX, cfg_key)
            if st.get("err"):
                return st, [], []
            pg.wait_for_timeout(650)
            st["alive"] = alive()
            if kick is not None:
                pg.evaluate(KICKJS, {"t": kickT, "vy": kick})
                pg.wait_for_timeout(60)
                KICKV[0] = pg.evaluate(READV, {"t": kickT})
            else:
                KICKV[0] = None
            if drag:
                pg.evaluate(RECON)
                drag_rel(pg, 0, drag, 600)
                tr1 = pg.evaluate(REGOFF)["d"]
            else:
                pg.evaluate(RECON); pg.wait_for_timeout(t1)
                tr1 = pg.evaluate(REGOFF)["d"]
            if t2:
                pg.evaluate(RECON); pg.wait_for_timeout(t2)
                return st, tr1, pg.evaluate(REGOFF)["d"]
            return st, tr1, []

        def both(name, cfg, kick, kickT="B", t1=1500, t2=0, want_static=None):
            """跑一个臂并出 A/B 两组断言。返回 (st, mx, dth, dA, dB)。"""
            nonlocal ok
            st, tr, tr2 = run(cfg, kick, kickT, 0, t1, t2)
            if st.get("err"):
                s.chk(name, False, str(st)); ok = False
                return st, None, None, None, None
            if not st.get("alive"):
                s.chk(name + "：夹具自证（模拟在跑）", False, "引擎计时器没推进"); ok = False
                return st, None, None, None, None
            mx, dth, dA, dB = slide(tr)
            extra = ""
            if tr2:
                mx2, dth2, dA2, dB2 = slide(tr2)
                extra = " ｜ 再观察 %.1fs: |o| %.3fpx 角度 %.4f° ΔB=%+.2f" % (
                    t2 / 1000.0, mx2, dth2, dB2[-1])
                mx = max(mx, mx2); dth = max(dth, dth2)
            info = "|o| 峰值 %.3fpx  方向角偏离 %.4f°  ΔA=%+.2f ΔB=%+.2f  dirLock=%s%s" % (
                mx, dth, dA[-1], dB[-1], st["dirLock"], extra)
            if have93:
                s.chk(name + "：|o| 全程 < 0.5px（连接点不滑动）", mx < 0.5, info)
                s.chk(name + "：方向角变化 < 0.05°（弹簧不斜，规则⑥）", dth < 0.05, info)
                ok = ok and mx < 0.5 and dth < 0.05
                if want_static is not None:
                    s.chk(name + "：动作端的位移符合预期（%s）" % want_static[1],
                          want_static[0](dB[-1]), "ΔB=%+.3fpx" % dB[-1])
                    ok = ok and want_static[0](dB[-1])
            else:
                print("     [实测] %s" % info)
            return st, mx, dth, dA, dB

        print("\nA/B  A组=连接点不滑动  B组=弹簧不斜（kick 都打在非静止的那一端）")
        # A1 静止锚 + 垂直初速（踢自由端）
        both("A1 静止锚+自由方块，垂直初速 200px/s（GRAV=0）", dict(BASE, staticA=True), 200, "B",
             t1=1500, t2=1500,
             want_static=(lambda v: abs(v) < 0.5, "ΔB ≈ 0：刚性连杆到墙（拿不到垂直位移）"))
        # A2 静止锚 + 重力
        both("A2 静止锚+自由方块，开重力（吊着）", dict(BASE, staticA=True, grav=None),
             None, "B", t1=1800,
             want_static=(lambda v: abs(v) < 0.5, "ΔB ≈ 0：不再往下挂"))
        # A3 两端自由 + 踢 A
        both("A3 两端自由，给 A 垂直初速 200px/s", dict(BASE), 200, "A", t1=1500)

        # A4 真鼠标拖自由方块垂直 60px（**两端自由**夹具；指针 owns the pose）
        #   为什么不用静止锚夹具：静止端会把导轨钉死在墙上（springRailFollow 里 pin 优先于 drag），
        #   此时再拖另一端 = 把物体**搬离导轨** ⇒ 连接点必然滑动（三角困境的语义推论，不是本改动
        #   能修的）。这里测的是**没有外部钉死参考**时「拖一个 = 整体平移、连接点不动」
        #   —— R66「拖哪里都一样」的每帧版：导轨跟着被拖的锚整体平移，另一端刚性跟随。
        st, tr, tr2 = run(dict(BASE), None, "B", 60, 0, 1200)
        if st.get("err"):
            s.chk("A4 夹具", False, str(st)); ok = False
        elif not tr:
            s.chk("A4 夹具自证（拖拽段有采样）", False, "tr 为空"); ok = False
        elif not st.get("alive"):
            s.chk("A4 夹具自证（模拟在跑）", False, "引擎计时器没推进"); ok = False
        else:
            mx, dth, dA, dB = slide(tr)
            if tr2:
                mx2, dth2 = slide(tr2)[:2]
            else:
                mx2 = dth2 = 0.0
            info = ("拖拽中 |o| %.3fpx 角度 %.4f° ΔA=%+.2f ｜ 松手后 1.2s |o| %.3fpx 角度 %.4f°"
                    % (mx, dth, dA[-1], mx2, dth2))
            if have93:
                s.chk("A4 真鼠标拖自由方块垂直 60px：|o| 始终 < 0.5px（拖拽中 + 松手后）",
                      max(mx, mx2) < 0.5, info)
                s.chk("A4：方向角变化 < 0.05°", max(dth, dth2) < 0.05, info)
                s.chk("D  被拖的物体跟随指针（ΔA ≈ 60px，> 50px；对齐不许改写被拖宿主）",
                      dA[-1] > 50.0, "ΔA=%+.2fpx" % dA[-1])
                ok = ok and max(mx, mx2) < 0.5 and max(dth, dth2) < 0.05 and dA[-1] > 50.0
            else:
                print("     [实测] %s" % info)

        print("\nC  整体垂直平移（R65 的「整体一起动」）—— 每帧对齐最容易踩坏的地方")
        st, tr, _ = run(dict(BASE), 200, "A", 0, 1200)
        if st.get("err"):
            s.chk("C1 夹具", False, str(st)); ok = False
        else:
            mx, dth, dA, dB = slide(tr)
            avgA = sum(dA[-30:]) / 30.0
            avgB = sum(dB[-30:]) / 30.0
            carry = avgB / avgA if abs(avgA) > 1e-6 else 0.0
            s.chk("C0a 夹具自证：模拟真的在跑（Matter 引擎计时器在推进）",
                  bool(st.get("alive")), "alive=%s" % st.get("alive"))
            s.chk("C0b 夹具自证：kick 已写入且没被立刻抹平（回读竖直速度 > 20px/s）",
                  KICKV[0] is not None and abs(KICKV[0]) > 20.0,
                  "kick 回读 %s px/s（R93 会把 kick 在两端取平均 ⇒ 200 打进去、回读 ≈ 100 是正常的；"
                  "≈0 才说明 kick 丢了或被产品抹平）"
                  % ("%.1f" % KICKV[0] if KICKV[0] is not None else "None"))
            s.chk("C0 夹具自证：kick 真的打进去了（|ΔA 峰值| > 20px）",
                  max(abs(v) for v in dA) > 20.0,
                  "ΔA 峰值 %+.2fpx（回读竖直速度 %s px/s）"
                  % (max(dA, key=abs), "%.1f" % KICKV[0] if KICKV[0] is not None else "None"))
            s.chk("C1 给 A 垂直初速后 B 被带走（末 30 帧时间平均携带比 > 0.8）",
                  carry > 0.8, "ΔA 平均 %+.2f ΔB 平均 %+.2f ⇒ 携带比 %.3f" % (avgA, avgB, carry))
            s.chk("C2 A 的垂直位移**不是 0**（平均 > 20px ⇒ 没有把法向速度清零）",
                  abs(avgA) > 20.0, "ΔA 平均 %+.2fpx（若 ≈0 ⇒ 一对物体在垂直方向动不了）" % avgA)
            ok = ok and carry > 0.8 and abs(avgA) > 20.0 and max(abs(v) for v in dA) > 20.0
            ok = ok and bool(st.get("alive")) and KICKV[0] is not None and abs(KICKV[0]) > 20.0

        print("\nE  负对照（无锁）—— 保证 kick 打得进、th 不是被夹具冻住的")
        st2, tr2, _ = run(dict(BASE, staticA=True, noLock=True), 200, "B", 0, 1500)
        if st2.get("err") or not st2.get("alive"):
            s.chk("E1 夹具", False, str(st2)); ok = False
        else:
            mx2, dth2, dA2, dB2 = slide(tr2)
            s.chk("E1 无锁同夹具：方块**真的被推走**（|ΔB| 峰值 > 30px ⇒ kick 打得进）",
                  max(abs(v) for v in dB2) > 30.0, "ΔB 峰值 %+.2fpx" % max(dB2, key=abs))
            s.chk("E2 无锁同夹具：弹簧**真的会斜**（> 5° ⇒ A/B 组的绿不是夹具冻住了 th）",
                  dth2 > 5.0, "方向角峰峰 %.2f°" % dth2)
            s.chk("E3 无锁同夹具：|o| 恒为 0 是「没导轨」而不是「对齐生效」",
                  mx2 < 1e-9, "|o| 峰值 %.4fpx（dirLock=False ⇒ 投影是恒等）" % mx2)
            ok = ok and max(abs(v) for v in dB2) > 30.0 and dth2 > 5.0 and mx2 < 1e-9

        print("\nF  静止/固定宿主不许被改写")
        st, tr, _ = run(dict(BASE, staticA=True), 200, "B", 0, 1200)
        if not st.get("err") and st.get("alive"):
            stat = pg.evaluate("()=>window.__A.mb.isStatic")
            dyA = pg.evaluate("()=>window.__A.mb.position.y-window.__y0.a")
            s.chk("F1 静止锚全程没被搬动（isStatic 且 Δy = 0）",
                  stat is True and abs(dyA) < 1e-9, "isStatic=%s Δy=%.9f" % (stat, dyA))
            ok = ok and stat is True and abs(dyA) < 1e-9

        s.chk("Z  全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
        ok = ok and not s.pageerrors
        print("\n跳过组：%s" % s.skip_report())
        print("失败断言：%s" % (s.failed or "无"))
        ok = ok and not s.failed
    print("R93_ALL_OK:", ok)


if __name__ == "__main__":
    main()
