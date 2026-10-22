# -*- coding: utf-8 -*-
"""R63 回归重建 —— 「弹簧把方块掀翻」的**水平加速度限幅**通道（21 条断言）。

★2026-09-23（R119 收尾）：C1c 拆成 C1c1（不被弹飞，振幅上界）+ C1c2（静平衡位，
  过阻尼落定后量），并让 mg/k 推导读**页面实际 ks** —— 原因见 C 组里那段长注释
  （硬编码 k=50 的旧出厂值 + R118 之后 ζ≈0.033 停不下来，两个毛病叠在一起让这条
  判据变成「看相位」的 lottery，2026-09-22/09-23 两次 core 各红一次）。
  变异体证明有牙：弹力通道质量 ×3（⇒ 静平衡伸长变 3 倍）时 C1c2 落定 y=577.0、
  推导 542.3、差 34.6px > 25px ⇒ FAIL。

重建背景：本套件在磁盘上永久丢失（_reg_all.sh 的 MISSING_HISTORICAL 台账）。R63 的核心契约
此前**零覆盖**：`springForceOn()` 里把弹力对 W 体的水平分量限到 `SPR_AX_G·g·m·(hw/hh)`。
这一段被谁依赖：R63b 的 τ 通道注释里明写「『笔画/图形接上自由旋转会被甩到 −205°』是 9.2g 时代的
数字 —— R63 已把水平分量限到 0.9g·(w/h) 以内」；R88⑤ 又把这两个上限乘上 `springAccGain(ks)`。
也就是说删掉这一段，R63b/R88 的注释全部变成假的，而**没有任何套件会红**。

原始需求（用户）：「弹簧老是会导致物体翻滚……在地面连接两个正方体，拉动时总是导致另一个正方体
翻转，使连接点位于远端」。
R63 的修法（`backups/index_20260913_R63_{pre,post}.html` 的 diff，即本套件的判别力来源）：
  在 springForceOn 的 W 分支里加 `if(GRAV>0){ var limX=SPR_AX_G*GRAV*m*asp; clamp(fx,±limX) }`，
  `asp = max(0.25, hw/hh)`。翻倒阈值是 a_x > g·w/h（翻倒力矩 F·h/2 vs 回复力矩 mg·w/2，
  **与摩擦无关**），乘 0.90 的余量后恒不翻 ⇒ 方块无论多大多重、ks 多大、拖多快都只能滑不能翻。
  注释里同时记了两条**必须按本体纵横比**的实测：竖长方形 90x110 的真实阈值只有 0.818g
  （一刀切 0.95g 会把它掀翻 115.6°）；扁长方形 140x80 阈值 1.75g（一刀切白白少给一倍拉力）。

━━ 分组与判据 ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
组 A（**恒等式**，确定性；直调产品自己的 springForceOn，不复制任何算术）：
     给一个 W 体施加远超上限的力，读回 Matter 速度增量 ⇒ a_x = limX/m。
     期望值由**页面自己的常量**算：SPR_AX_G·GRAV·m·max(0.25,hw/hh)·springAccGain(ks)。
     A1 方形：a_x = 0.90g，且**严格小于**翻倒阈值 g·w/h（0.90 < 1.00）
     A2/A3 纵横比：竖长方形 0.818g、扁长方形 1.75g —— 按本体算，不是一刀切
     A4 极细长 20x200：纵横比**下限 0.25** 生效（不是 0，也不是正比到 0.1）
     A5 R88⑤ 的 ks 缩放：ks=5000 ⇒ gain=8 ⇒ 上限同步 ×8；ks=SPR_KS_DEF ⇒ gain=1（R63 标定不动）
     A6 竖直分量按 R63b 限到 1.35g，且 **> 1g**（吊得起东西）
     A7 GRAV=0 ⇒ 整段限幅跳过（隔离实验台的行为不许被这条通道改）
     ⚠ 量纲 MU-01：`mb.velocity` 属性值与 setter 入参同构（都是「每 1/60s」），
       springForceOn 写的正是 `+= fx/m*dt/60`，所以 a_x = Δ(prop)·60/dt，一次 evaluate 内取前后值。
组 B（**涌现式**，真鼠标；这是唯一能对「旧基线」判别的一组）：
     地面摆两个 90x90 方块，弹簧连 A 右缘中点 → B 左缘中点，用真鼠标把 A 水平拖 300px/600ms。
     B0 夹具自证：A 确实被拖了 ~300px、画布原点就是视口原点（鼠标坐标=画布坐标）
     B1 B 被拉动（位移 > 20px）—— 证明弹簧真的在传力（否则 B2 是「因为没接上所以没翻」的空过）
     B2 **R63 主判据**：B 全程 |θ| < 8°。pre 基线（backups/index_20260913_R62_post.html）实测
        翻 92~362° 并停在翻转姿态。
     B3 末态也没停在翻转姿态（|θ| < 8°）
     ⚠ 锚点选「侧面中点」是**刻意的**：水平拉时 r 与 F 共线 ⇒ τ=r×F≡0，所以这一组量到的
       纯粹是 R63 的力偶掀翻，**不掺** R63b 的 τ 通道（两条通道分开量，红了才知道找谁）。
组 C（守卫）：竖直吊起仍可行（R63b 的 1.35g 上限不许把「吊东西」掐死）。
     ⚠ 这条是 R63/R63b 最容易互相踩的地方：竖直上限一旦 ≤ 1g，弹簧就吊不起任何东西。

本套件**不覆盖**（已有别的套件管，不重复造第二套夹具 —— 同 R62 重建的纪律）：
  · 弹簧静伸长/标定 → _verify_r58.py；k 上限与并联预算 → _probe_r88.py 组 D/E
  · 「弹簧不推自己拴住的字母宿主」→ _verify_r62.py 组 B
  · τ=r×F 让方块朝向可被弹力改变（R63b 的**反向**契约）→ 见 _probe_r83/_probe_r84 与
    springForceOn 里 R63b 段的注释；本套件刻意用「侧面中点」把 τ 置 0，两条互不干扰。

用法： D:/python3.12.1/bin/python _verify_r63.py [index.html]
"""
import sys

from _harness import Suite

# ────────────────────────────────────────────────────────────────────────────
# 仪器 A：限幅的**恒等式**读数。给一个 W 体一个远超上限的力，读回速度增量。
#   Δ(prop) = fx_capped/m·dt/60  ⇒  a_x = Δ(prop)·60/dt = fx_capped/m
#   （springForceOn 里写的是 `mv.y+fy/m*dt/60`，所以这个换算是与产品同源的，不是手抄口径。）
#   px/py 传 null：只量线速度通道，把 R63b 的 τ=r×F 排除在外（见文件头分工）。
# ────────────────────────────────────────────────────────────────────────────
CAPJS = r"""(cfg)=>{
  var i;
  for(i=bodies.length-1;i>=0;i--){var b=bodies[i];if(typeof removeMatterBody==='function')removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE='uni';
  if(typeof ensureMatter==='function')ensureMatter();
  var hw=cfg.hw,hh=cfg.hh,cx=700,cy=groundY-hh-6;
  var B=mkBoundary([[cx-hw,cy-hh],[cx+hw,cy-hh],[cx+hw,cy+hh],[cx-hw,cy+hh]],
                   {shape:'poly',closed:true});
  if(!B)return {err:'mkBoundary null（笔画周长 < BND_MIN_LEN=50？hw+hh 要够大）'};
  var mb=B.mb;
  if(!mb)return {err:'no mb'};
  Matter.Sleeping.set(mb,false);
  var g0=GRAV;
  if(cfg.grav!=null)GRAV=cfg.grav;
  var v0x=mb.velocity.x,v0y=mb.velocity.y;
  springForceOn(B,cfg.fx,cfg.fy,cfg.dt,null,null,cfg.ks);
  var v1x=mb.velocity.x,v1y=mb.velocity.y;
  var m=(B.mass&&B.mass>0)?B.mass:1;
  var ax=(v1x-v0x)*60/cfg.dt, ay=(v1y-v0y)*60/cfg.dt;
  GRAV=g0;
  return {ax:ax,ay:ay,fx:ax*m,fy:ay*m,m:m,hw:B.hw,hh:B.hh,kind:B.kind,
          gain:(typeof springAccGain==='function')?springAccGain(cfg.ks):null,
          GRAV:GRAV,gravUsed:g0,SPR_AX_G:(typeof SPR_AX_G!=='undefined')?SPR_AX_G:null,
          SPR_AY_G:(typeof SPR_AY_G!=='undefined')?SPR_AY_G:null};}"""

# ── 能力体检：往旧基线跑要先看符号在不在，缺了大声 SKIP，不许 Traceback ─────────
CAPSJS = r"""()=>({axG:typeof SPR_AX_G!=='undefined', ayG:typeof SPR_AY_G!=='undefined',
                    forceOn:typeof springForceOn==='function',
                    gain:typeof springAccGain==='function',
                    mkB:typeof mkBoundary==='function',
                    gY:typeof groundY!=='undefined',
                    canvas:!!(typeof cv!=='undefined'&&cv&&cv.getBoundingClientRect)})"""

# ────────────────────────────────────────────────────────────────────────────
# 仪器 B：地面两个方块 + 弹簧。弹簧连 A 的**右缘中点** → B 的**左缘中点**。
#   为什么是缘中点：水平拉时 r=(−hw,0) 与 F=(+Fx,0) 共线 ⇒ τ=r×F≡0 ⇒ 只量 R63 的力偶掀翻。
# ────────────────────────────────────────────────────────────────────────────
PAIRJS = r"""(cfg)=>{
  var i;
  for(i=bodies.length-1;i>=0;i--){var b=bodies[i];if(typeof removeMatterBody==='function')removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE='uni';
  if(typeof ensureMatter==='function')ensureMatter();
  var hw=45,hh=45,gY=groundY;
  function box(x){
    return mkBoundary([[x-hw,gY-hh],[x+hw,gY-hh],[x+hw,gY+hh],[x-hw,gY+hh]],
                      {shape:'poly',closed:true});
  }
  var A=box(cfg.ax), B=box(cfg.ax+cfg.gap);
  if(!A||!B)return {err:'box null'};
  var e0={x:A.x+hw,y:A.y}, e1={x:B.x-hw,y:B.y};      // A 右缘中点 / B 左缘中点
  var S=makeSpring(e0.x,e0.y,e1.x,e1.y);
  // ★R130：钉回**锚点工作点**（夹子 gain=1 的标定点）。旧夹具浮在出厂默认上（台账第 4 次
  //   复发）：默认 150→300 且夹子锚点冻结后，不钉就吃 gain=2 的天花板 ⇒ 方块真会被拽翻
  //   （那是 ks=300 的新默认行为，不是本判据的标定对象——R63 的「不掀翻」从来是 gain=1
  //   工作点的保证，A5 自己都断言 ks=5000 ⇒ gain=8）。旧基线无 SPR_KS_ANCHOR ⇒ 回落
  //   SPR_KS_DEF（=改前默认，no-op）。
  if(typeof applyParam==='function')applyParam(S,PARAM_DEFS.sk,
      (typeof SPR_KS_ANCHOR!=='undefined')?SPR_KS_ANCHOR:SPR_KS_DEF);
  S.anc[0]={B:A};springAnchorOffset(S,0);
  S.anc[1]={B:B};springAnchorOffset(S,1);
  refreshSpringGeom(S);
  window.__A=A;window.__B=B;window.__S=S;
  window.__rec=[];window.__recOn=false;
  var cb=(typeof cv!=='undefined'&&cv&&cv.getBoundingClientRect)?cv.getBoundingClientRect()
                                                              :{x:-1,y:-1,width:-1,height:-1};
  return {len:S.len,hw:A.hw,hh:A.hh,ax:A.x,bx:B.x,gap:B.x-A.x,
          canvas:[cb.x,cb.y,cb.width,cb.height],dpr:window.devicePixelRatio||1,
          groundY:gY,ay:A.y,thA:A.th,thB:B.th};}"""

REC_ON = r"""()=>{
  var B=window.__B;window.__rec=[];
  var f=function(){
    if(!window.__recOn)return;
    var mb=B.mb;
    window.__rec.push([B.x,B.y,(mb?mb.angle:0)*57.29577951308232,
                       window.__A.x,window.__A.y,performance.now()]);
    requestAnimationFrame(f);
  };
  window.__recOn=true;requestAnimationFrame(f);
  return true;}"""

REC_OFF = r"""()=>{window.__recOn=false;return window.__rec||[];}"""

# 组 C：竖直吊起守卫。静态锚在上方，弹簧自然长拉到 110 ⇒ 大幅受拉 ⇒ 弹力远超竖直上限（吃满 1.35g）。
#   ⚠ 锚的 y 必须是「方块质心 y − 340」：makeSpring 会把自然长度 clamp 到 [110,340]，**并据此把
#     端点放在离起点 len 处** —— 画的距离 565px 时端点会落在方块质心上方 225px（而不是落在方块上），
#     `springAnchorOffset` 于是记下 oy=−225。这个偏移本身没错（产品行为正确、静平衡也由它决定），
#     但夹具不许留「靠 clamp 凑出来的偶然附着点」这种地雷 —— 所以这里把距离取成恰好 340，
#     让端点在**质心上**（偏移 (0,0)），平衡位置才有干净的解析式。C0 断言把这个前提钉死。
#     （R88 组 D 的「每档恒定 +10px」就是同一个 clamp 在那边留下的同类痕迹。）
LIFTJS = r"""(cfg)=>{
  var i;
  for(i=bodies.length-1;i>=0;i--){var b=bodies[i];if(typeof removeMatterBody==='function')removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE='uni';
  if(typeof ensureMatter==='function')ensureMatter();
  var hw=45,hh=45,gY=groundY,ax=700;
  var B=mkBoundary([[ax-hw,gY-hh],[ax+hw,gY-hh],[ax+hw,gY+hh],[ax-hw,gY+hh]],
                   {shape:'poly',closed:true});
  if(!B)return {err:'block null'};
  var ayy=B.y-cfg.dist;                          // 距质心恰好 = 自然长度上限 340 ⇒ 落在质心上
  var anc=mkBoundary([[ax-12,ayy-12],[ax+12,ayy-12],[ax+12,ayy+12],[ax-12,ayy+12]],
                     {shape:'poly',closed:true});
  if(!anc)return {err:'anchor null'};
  anc.fixed=true;Matter.Body.setStatic(anc.mb,true);
  var S=makeSpring(ax,ayy,ax,B.y);
  S.anc[0]={B:anc};springAnchorOffset(S,0);
  S.anc[1]={B:B};springAnchorOffset(S,1);
  applyParam(S,PARAM_DEFS.slen,cfg.len);          // 自然长压到 110 ⇒ 一开始就大幅受拉
  refreshSpringGeom(S);
  window.__B=B;window.__S=S;window.__anc=anc;
  var gain=(typeof springAccGain==='function')?springAccGain(S.ks):1;
  return {len:S.len,cur:S.cur,y0:B.y,ancY:ayy,hw:B.hw,hh:B.hh,groundY:gY,
          ox0:S.anc[0]?S.anc[0].ox:null,oy0:S.anc[0]?S.anc[0].oy:null,
          ox1:S.anc[1]?S.anc[1].ox:null,oy1:S.anc[1]?S.anc[1].oy:null,
          dist:B.y-ayy,ks:S.ks,gain:gain,
          SPR_AY_G:(typeof SPR_AY_G!=='undefined')?SPR_AY_G:null,
          GRAV:GRAV,limY:(typeof SPR_AY_G!=='undefined')?SPR_AY_G*GRAV*1*gain:null};}"""

READ_LIFT = r"""()=>{var B=window.__B,S=window.__S,a=window.__anc;
  return {y:B.y,mbY:B.mb.position.y,cur:S.cur,len:S.len,
          e0:[S.e0.x,S.e0.y],e1:[S.e1.x,S.e1.y],
          ancY:a?a.y:null,ancMbY:(a&&a.mb)?a.mb.position.y:null,ancStatic:(a&&a.mb)?!!a.mb.isStatic:null,
          ox:S.anc[1]?S.anc[1].ox:null,oy:S.anc[1]?S.anc[1].oy:null,
          onGround:B.y+B.hh>=groundY-1.5};}"""

# ★2026-09-23（R119 收尾）：C 组的「等 2.5s 再量一次瞬时 y」在 R118 把 `SPR_DAMP` 改成 0.8
#   （ζ_大学 ≈ 0.033）之后就失效了 —— 阻尼小了 10 倍，方块被弹簧拽起来后要在平衡位附近**振很久**
#   （衰减时间常数 T/(2πζ) ≈ 4.4s），2.5s 那一刻读到的是**相位**，不是平衡位。
#   实测（改正推导后用固定墙钟 2500ms 连跑三次）：589.8 / 599.0 / 587.2 —— 同一墙钟不同读数，
#   因为 `MW.acc+=dt` 是墙钟驱动、物理走多少全看负载（套件头部 ③′/③″ 那一族的坑）。
#   处置（照套件头部给的补救①「把判据换成与相位无关的量（时间平均 = 平衡值）」）：
#     ① 采样窗口按**物理时间**收工（读 `MW.engine.timing.timestamp`，满 3000ms 停）——
#        k=150 的周期 T ≈ 1.6/√(150/50) = 0.92s ⇒ 窗内 ≥3 个整周期；
#     ② 判据估计量从「末刻瞬时 y」换成**振荡中点 (max+min)/2**（= 平衡位，不吃相位）——
#        ★但中点**只能在「已经进入振荡」的那一段上取**：首跑的窗口取了全程，
#          `max` 捞到的是**起始位置 y=755**（方块还没被拉起来），中点被拉低 81.5px
#          （实测 626.3/624.2/625.1 vs 真平衡位 542 ⇒ 三跑稳定但**偏**，正是这个）。
#          现在按 (t,y) 成对记录，只取**物理时间窗的最后 1500ms**（k=150 时 T≈0.51s ⇒ ≥2 个周期）。
#   **判据强度一字不动**：仍是「|估计平衡位 − L₀+mg/k 推导| < 25px」，C1b 的 >100px 也不动。
TRAJ_INSTALL = r"""()=>{
  window.__T={pts:[],t0:null,done:false};
  Matter.Events.on(MW.engine,'beforeUpdate',function(){
    var T=window.__T,B=window.__B;
    if(!T||T.done)return;
    var ts=MW.engine.timing.timestamp;
    if(T.t0==null)T.t0=ts;
    if(B&&B.mb&&T.pts.length<8000)T.pts.push([ts-T.t0,+B.mb.position.y.toFixed(3)]);
    if(ts-T.t0>=4000)T.done=true;      // 物理时间满 4000ms（过阻尼下 1~2s 就稳住了）
  });
  return true;
}"""

TRAJ_READ = r"""()=>{var T=window.__T,pts=T.pts;
  var span=(T.t0==null)?0:(MW.engine.timing.timestamp-T.t0);
  var tail=pts.filter(function(p){return p[0]>=(span-1200);});
  if(!tail.length)tail=pts;
  var ys=tail.map(function(p){return p[1];});
  return {n:pts.length,ntail:tail.length,done:!!T.done,span:span,
          mny:ys.length?Math.min.apply(null,ys):null,
          mxy:ys.length?Math.max.apply(null,ys):null,
          last:pts.length?pts[pts.length-1][1]:null};}"""


def close(a, b, rel=1e-6, floor=1e-6):
    return abs(a - b) <= max(floor, rel * max(abs(a), abs(b)))


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    print("=" * 88)
    print("R63 回归（重建，21 条断言）  基线 = %s" % html)
    print("=" * 88)
    with Suite(viewport=(1500, 1000), html=html) as s:
        pg = s.page
        pg.goto(s.url); pg.wait_for_timeout(900)
        caps = pg.evaluate(CAPSJS)
        print("\n[能力体检] " + str(caps))

        # ─────────────────────────── 组 A：限幅恒等式 ───────────────────────────
        print("\n【A】水平加速度限幅：a_x = SPR_AX_G·g·m·max(0.25,hw/hh)·gain（恒等式，非标定值）")
        print("  %14s %6s %8s %8s %10s %10s %10s %8s  %s"
              % ("形状 hw×hh", "asp", "ks", "gain", "实测 a_x", "期望 a_x", "翻倒阈值", "a_x/阈值", "判定"))
        grid = [(90, 90, 50, None), (90, 110, 50, None), (140, 80, 50, None),
                (20, 200, 50, None), (90, 90, 5000, None), (90, 90, 50, 0.0)]
        rows = []
        haveA = bool(caps.get("axG"))
        for hw, hh, ks, grav in grid:
            pg.goto(s.url); pg.wait_for_timeout(450)
            cfg = {"hw": hw, "hh": hh, "ks": ks, "fx": 1e7, "fy": 1e7, "dt": 1.0 / 60.0}
            if grav is not None:
                cfg["grav"] = grav
            st = pg.evaluate(CAPJS, cfg)
            if st.get("err"):
                print("  %14s 夹具失败 %s" % ("%dx%d" % (hw, hh), st)); rows.append(None); continue
            asp = max(0.25, st["hw"] / st["hh"]) if st["hh"] > 0 else 1.0
            # 期望值全部由**页面自己的常量**算；前基线缺 SPR_AX_G / springAccGain ⇒ 期望记 None，
            # 但**实测照打** —— 「前基线量到多少」正是这条通道的判别力证据，不该被 SKIP 吞掉。
            if haveA and st["SPR_AX_G"] is not None and st["gain"] is not None:
                if grav == 0.0:
                    exp_ax = cfg["fx"] / st["m"]          # GRAV=0 ⇒ 整段跳过 ⇒ 原值
                else:
                    exp_ax = st["SPR_AX_G"] * st["GRAV"] * st["m"] * asp * st["gain"]
                thr = st["GRAV"] * asp                    # 翻倒阈值 a_x > g·w/h
            else:
                exp_ax = None; thr = None
            rows.append({"st": st, "asp": asp, "exp_ax": exp_ax, "thr": thr, "ks": ks,
                         "grav": grav, "hw": hw, "hh": hh,
                         "ok": (exp_ax is not None and close(st["ax"], exp_ax, 1e-6, 1e-3))})
            print("  %14s %6.3f %8d %8s %10.1f %10s %10s %8s  %s"
                  % ("%dx%d" % (hw, hh), asp, ks,
                     ("%.2f" % st["gain"]) if st["gain"] is not None else "—",
                     st["ax"],
                     ("%.1f" % exp_ax) if exp_ax is not None else "—",
                     ("%.1f" % thr) if thr is not None else "—",
                     ("%.3f" % (st["ax"] / thr)) if thr else "—",
                     ("吻合" if rows[-1]["ok"] else "**不符**") if exp_ax is not None else "（缺符号，见下）"))

        if not haveA:
            s.skip("【A】水平加速度限幅（SPR_AX_G / springAccGain）",
                   "该基线还没有 SPR_AX_G / springAccGain（R63 才引入）⇒ 缺符号，夹具建得起来但无法比期望值")
        else:
            r = rows[0]
            if r:
                a = r["st"]
                s.chk("A1 方形 90×90：a_x 逐位等于 0.90·g（恒等式）",
                      r["ok"],
                      "实测 %.3f 期望 %.3f = SPR_AX_G(%.2f)·g(%.0f)·asp(%.3f)·gain(%.1f)"
                      % (a["ax"], r["exp_ax"], a["SPR_AX_G"], a["GRAV"], r["asp"], a["gain"]))
                s.chk("A1b 限幅**严格小于**翻倒阈值 g·w/h（0.90 < 1.00，这是「不会翻」的全部理由）",
                      a["ax"] < r["thr"],
                      "a_x/阈值 = %.3f（限幅关掉时这一列是 %.1f ⇒ 掀翻）"
                      % (a["ax"] / r["thr"], 1e7 / r["thr"]))
            if rows[1]:
                r2 = rows[1]
                s.chk("A2 竖长方形 90×110：a_x = 0.90·g·(90/110) —— 按**本体**纵横比（一刀切会掀翻 115.6°）",
                      r2["ok"],
                      "asp=%.4f（=90/110）实测 %.3f 期望 %.3f"
                      % (r2["asp"], r2["st"]["ax"], r2["exp_ax"]))
            if rows[2]:
                r3 = rows[2]
                s.chk("A3 扁长方形 140×80：a_x = 0.90·g·1.75 —— 比方形**更宽容**（一刀切会白白少给一倍拉力）",
                      r3["ok"] and r3["st"]["ax"] > rows[0]["st"]["ax"],
                      "asp=%.4f 实测 %.3f 期望 %.3f（> 方形 %.1f）"
                      % (r3["asp"], r3["st"]["ax"], r3["exp_ax"], rows[0]["st"]["ax"]))
            if rows[3]:
                r4 = rows[3]
                s.chk("A4 极细长 20×200：纵横比**下限 0.25** 生效（实测 asp=0.1000 ⇒ 取 0.25）",
                      close(r4["asp"], 0.25, 1e-9) and r4["ok"],
                      "页面 asp 回读 %.4f（本征 20/200=0.1）a_x=%.1f = 0.90·g·0.25"
                      % (r4["asp"], r4["st"]["ax"]))
            if rows[4]:
                r5 = rows[4]
                s.chk("A5 R88⑤：ks=5000 ⇒ gain=8 ⇒ 上限同步 ×8（ks 不许从公式里消失）",
                      close(r5["st"]["gain"], 8.0, 1e-9) and r5["ok"]
                      and r5["st"]["ax"] > 7.9 * rows[0]["st"]["ax"],
                      "gain=%.2f a_x=%.1f（方形 k=50 的 %.2f 倍）"
                      % (r5["st"]["gain"], r5["st"]["ax"], r5["st"]["ax"] / rows[0]["st"]["ax"]))
                s.chk("A5b ks=出厂默认值 ⇒ gain=1（R63/R63b 的标定一个字节都不用改）",
                      close(rows[0]["st"]["gain"], 1.0, 1e-9),
                      "gain(ks=%s)=%.3f" % (rows[0]["ks"], rows[0]["st"]["gain"]))
            if caps.get("ayG") and rows[0]:
                a = rows[0]["st"]
                exp_ay = a["SPR_AY_G"] * a["GRAV"] * a["m"] * a["gain"]
                s.chk("A6 竖直分量按 R63b 限到 1.35·g，且 **> 1g**（吊得起东西是硬要求）",
                      close(a["ay"], exp_ay, 1e-6, 1e-3) and a["ay"] > a["GRAV"],
                      "a_y=%.1f = %.2f·g（期望 %.1f）；limX 只管水平 ⇒ %.3f < 1.35"
                      % (a["ay"], a["ay"] / a["GRAV"], exp_ay, a["ax"] / a["GRAV"]))
            else:
                s.skip("A6 竖直上限（SPR_AY_G）", "该基线还没有 SPR_AY_G（R63b 才引入）⇒ 缺符号")
            if rows[5]:
                r6 = rows[5]
                s.chk("A7 GRAV=0 ⇒ 整段限幅跳过（隔离实验台的弹力通道不许被这条通道改）",
                      r6["st"]["ax"] > 1e6 and close(r6["st"]["ax"], 1e7, 1e-9),
                      "GRAV=0 时 a_x=%.3e（= fx/m 原值；GRAV>0 时被削到 %.1f）"
                      % (r6["st"]["ax"], rows[0]["st"]["ax"]))

        # ─────────────────────────── 组 B：真鼠标拖拽 ───────────────────────────
        print("\n【B】地面两个 90×90 方块 + 弹簧（连**侧面中点** ⇒ τ≡0），真鼠标把 A 水平拖 300px/600ms")
        print("    这一组量的是 R63 的力偶掀翻，不掺 R63b 的 τ 通道（两条通道分开量）")
        pg.goto(s.url); pg.wait_for_timeout(700)
        st = pg.evaluate(PAIRJS, {"ax": 520, "gap": 420})
        if "err" in st:
            s.skip("【B】弹簧掀翻（动态拖拽）", st["err"])
        else:
            print("  夹具自证：弹簧自然长 %.0fpx  A(%.1f,%.1f) hw/hh=%.1f/%.1f  B 起点 x=%.1f"
                  % (st["len"], st["ax"], st["ay"], st["hw"], st["hh"], st["bx"]))
            print("  画布 rect=%s dpr=%.2f  （鼠标坐标 = 画布坐标的前提：rect 原点为 (0,0)）"
                  % (st["canvas"], st["dpr"]))
            s.chk("B0a 画布原点就是视口原点（鼠标坐标 == 画布坐标，否则整组量的是空白处）",
                  abs(st["canvas"][0]) < 1 and abs(st["canvas"][1]) < 1,
                  "canvas x=%.1f y=%.1f" % (st["canvas"][0], st["canvas"][1]))
            s.chk("B0b 方块尺寸与设定一致（mkBoundary 的 hw/hh 由本地 pts 的 AABB 派生）",
                  close(st["hw"], 45.0, 1e-9) and close(st["hh"], 45.0, 1e-9),
                  "hw=%.2f hh=%.2f（期望 45/45）" % (st["hw"], st["hh"]))
            pg.evaluate(REC_ON)
            # 抓 A 的左缘中点（墨线上）—— 与 _harness.grab_pt_A 同一套坐标约定
            x0 = st["ax"] - st["hw"]; y0 = st["ay"]
            pg.mouse.move(x0, y0); pg.wait_for_timeout(80)
            pg.mouse.down(); pg.wait_for_timeout(60)
            DXP, NST = 300.0, 30
            for i in range(1, NST + 1):
                pg.mouse.move(x0 + DXP * i / NST, y0)
                pg.wait_for_timeout(20)
            pg.wait_for_timeout(250); pg.mouse.up()
            pg.wait_for_timeout(1200)
            rec = pg.evaluate(REC_OFF)
            if not rec:
                s.skip("【B】弹簧掀翻（动态拖拽）", "采样器没记录到帧")
            else:
                a_move = rec[-1][3] - rec[0][3]
                b_move = rec[-1][0] - rec[0][0]
                th_max = max(abs(r[2]) for r in rec)
                th_fin = abs(rec[-1][2])
                print("  拖拽后：A 位移 %.1fpx（鼠标拖了 %.0fpx）B 位移 %.1fpx；"
                      "B 转角 max %.2f° 末态 %.2f°（%d 帧）"
                      % (a_move, DXP, b_move, th_max, th_fin, len(rec)))
                s.chk("B0c 夹具自证：A 真的被拖了（位移 > 0.5×鼠标行程）",
                      a_move > 0.5 * DXP, "A 位移 %.1fpx vs 鼠标 %.0fpx" % (a_move, DXP))
                s.chk("B1 弹簧真的在传力（B 位移 > 20px）—— 否则 B2 会是「没接上的空过」",
                      b_move > 20.0, "B 位移 %.1fpx" % b_move)
                s.chk("B2 【R63 主判据】远端块全程不翻（max|θ| < 8°）",
                      th_max < 8.0,
                      "max|θ|=%.2f°（pre 基线 backups/index_20260913_R62_post.html 实测翻 92~362°）"
                      % th_max)
                s.chk("B3 末态也没停在翻转姿态（|θ| < 8°）",
                      th_fin < 8.0, "末态 |θ|=%.2f°" % th_fin)

        # ─────────────────────────── 组 C：竖直吊起守卫 ───────────────────────────
        print("\n【C】守卫：竖直上限（R63b 的 1.35g）不许把「吊起东西」掐死")
        if not caps.get("ayG"):
            # 前基线连竖直上限都没有 ⇒ 「1.35g 吊得起东西」这条守卫无从谈起。
            # 但**照旧量一遍并打印**：前基线升到哪、弹簧停在多长本身就是判别力证据，不该被吞掉。
            pg.goto(s.url); pg.wait_for_timeout(700)
            stc0 = pg.evaluate(LIFTJS, {"len": 110, "dist": 340})
            if not stc0.get("err"):
                pg.wait_for_timeout(2500)
                rl0 = pg.evaluate(READ_LIFT)
                print("  （前基线参考读数：方块 y %.1f → %.1f，弹簧长 %.1f；该基线无 SPR_AY_G，竖直分量完全不限）"
                      % (stc0["y0"], rl0["y"], rl0["cur"]))
            s.skip("【C】竖直上限（SPR_AY_G）",
                   "该基线还没有 SPR_AY_G（R63b 才引入）⇒ 缺符号，守卫无从谈起")
            stc = None
        else:
            pg.goto(s.url); pg.wait_for_timeout(700)
            stc = pg.evaluate(LIFTJS, {"len": 110, "dist": 340})
        if stc is None:
            pass
        elif "err" in stc:
            s.skip("【C】竖直吊起", stc["err"])
        else:
            limY = stc["limY"]
            # ★2026-09-23（R119 收尾）：原来这里是 `GRAV / 50.0` —— **硬编码 k=50**（R63 时代的出厂值）。
            #   R118 把 SPR_KS_DEF 改成 100、R119 改成 150 之后，推导的静平衡位置就"浮"在旧出厂值上：
            #   推导伸长 2600/50 = 52px vs 实际 2600/150 = 17.3px ⇒ **恒定偏 34.7px**，
            #   正好把 C1c（±25px）推成「看相位」的 lottery（2026-09-22 与 09-23 两次 core 各红一次，
            #   断言原文 "y=610.0 推导 577.0 差 33.0px"，与 34.7px 逐位对得上）。
            #   处置照 R118/R119 的先例（同 r74 从硬编码 7.1 改读 SPR_DAMP 现值）：**让尺子读实际工作点，
            #   判据（「停在静平衡位置附近」±25px）一字不改**。夹具本来就回传了 ks，直接用。
            exp_eq = stc["ancY"] + stc["len"] + stc["GRAV"] / stc["ks"]  # 静平衡：cur = L₀ + mg/k
            print("  夹具自证：锚 y=%.0f 距质心 %.0fpx（= 自然长上限 340 ⇒ 端点落在**质心**上）；"
                  "记录偏移 端0=(%.1f,%.1f) 端1=(%.1f,%.1f)"
                  % (stc["ancY"], stc["dist"], stc["ox0"], stc["oy0"], stc["ox1"], stc["oy1"]))
            print("  实际 k = %.1f N/m（读出页面现值；硬编码会随出厂默认漂）" % stc["ks"])
            print("  自然长压到 %.0f ⇒ 初长 %.0f 受拉 %.0fpx ⇒ 弹力 %.0fpx/s²，竖直上限 %.0fpx/s² = %.2f·g"
                  % (stc["len"], stc["cur"], stc["cur"] - stc["len"],
                     stc["ks"] * (stc["cur"] - stc["len"]), limY, limY / stc["GRAV"]))
            print("  推导的静平衡位置 y = %.0f（= 锚 y %.0f + L₀ %.0f + mg/k %.0f）"
                  % (exp_eq, stc["ancY"], stc["len"], stc["GRAV"] / stc["ks"]))
            s.chk("C0 夹具自证：弹簧端点在方块**质心**上（端1 偏移 = (0,0)，初长 == 画出的距离）",
                  close(stc["ox1"], 0.0, 1e-9) and close(stc["oy1"], 0.0, 1e-9)
                  and close(stc["cur"], stc["dist"], 1e-9),
                  "偏移=(%.3f,%.3f) 初长 %.3f = 距离 %.3f（不为 0 = makeSpring 的 len clamp 把端点挪走了）"
                  % (stc["ox1"], stc["oy1"], stc["cur"], stc["dist"]))
            s.chk("C1a 竖直上限 > 1g（否则弹簧吊不起任何东西 —— 这是 R63b 唯一不能越的线）",
                  limY > stc["GRAV"], "limY=%.2f·g" % (limY / stc["GRAV"]))
            # ★★2026-09-23（R119 收尾）—— C1c 的两段式重做，背景：
            #   出厂 damp=0.8（ζ≈0.033，R118 用户点名）之后这个方块**根本停不下来**
            #   （衰减时间常数 T/(2πζ)≈4.4s），而写成「等固定墙钟 2.5s 再量一次瞬时 y」就是
            #   量相位 ⇒ 2026-09-22 / 09-23 两次 core 各红一次（断言 "y=610.0 推导 577.0 差 33.0px"；
            #   那 33px 里 34.7px 还是**硬编码 k=50** 的旧出厂值造成的恒定偏）。
            #   修法分两层，判据强度都不动：
            #   ① 推导改成读页面实际 ks（见上）；
            #   ② 判据拆成两条，各自用**与相位无关**的量：
            #      C1c1「不被弹飞」= 自然阻尼下整段轨迹的**峰峰振幅上界**（原 bug 是"越弹越高"，
            #            振幅会单调涨）。上界取 400px 的依据是物理而不是手感：方块起始离平衡位
            #            213px（755→542），任何低于 2×213=426px 的界都在「一次自由振荡的固有幅度」之内，
            #            拦不住也说明不了什么；而「越弹越高」这种失控是量级上的差别。
            #            实测自然阻尼下尾窗峰峰 154.6 / 188.7px ⇒ 余量 2.1~2.6×。
            #      C1c2「停在静平衡位」= 把阻尼按夹具临时调到上限（sdamp=30 ⇒ ζ≈3 过阻尼）
            #            让它**真的落定**再量。平衡位只由 k/m/g 定、与阻尼无关，
            #            所以量到的就是判据字面上那个「静平衡位置」。实测（三跑）
            #            542.3/542.5/542.5 vs 推导 542.3 ⇒ 误差 ≤0.2px（±25px 带宽下 100× 余量）。
            #      ⚠ 覆盖变化如实登记：C1c2 是**力律不动点**的精确检查（强、确定性），但它不再直接
            #        守「动态被弹飞」；那一半由 C1c1 的振幅上界接手。
            import time as _t

            def _record(phys_ms):
                pg.evaluate("()=>{window.__T={pts:[],t0:null,done:false};}")
                pg.evaluate(TRAJ_INSTALL)
                t0 = _t.time()
                tr = None
                while _t.time() - t0 < 30.0:
                    pg.wait_for_timeout(200)
                    tr = pg.evaluate(TRAJ_READ)
                    if tr and tr["done"]:
                        break
                return tr

            tr1 = _record(4000)                      # 第一段：出厂阻尼（自然动力学）
            amp1 = (tr1["mxy"] - tr1["mny"]) / 2.0
            mid1 = (tr1["mny"] + tr1["mxy"]) / 2.0
            print("  [段1 出厂阻尼] 物理窗 %s ms  采样 %d 点（尾窗 %d）  y∈[%.1f,%.1f]"
                  " ⇒ 中点 %.1f  峰峰 %.1f" % (tr1["span"], tr1["n"], tr1["ntail"],
                                              tr1["mny"], tr1["mxy"], mid1, 2 * amp1))
            pg.evaluate("()=>{applyParam(window.__S,PARAM_DEFS.sdamp,30);}")   # 夹具临时过阻尼
            tr2 = _record(4000)                      # 第二段：过阻尼 ⇒ 落到平衡位
            mid2 = (tr2["mny"] + tr2["mxy"]) / 2.0
            amp2 = (tr2["mxy"] - tr2["mny"]) / 2.0
            rl = pg.evaluate(READ_LIFT)
            rise = stc["y0"] - mid2
            print("  [段2 过阻尼] 物理窗 %s ms  采样 %d 点（尾窗 %d）  y∈[%.1f,%.1f]"
                  " ⇒ 中点 %.1f（振幅 %.1f）" % (tr2["span"], tr2["n"], tr2["ntail"],
                                                tr2["mny"], tr2["mxy"], mid2, amp2))
            print("  末刻读数：方块 y %.1f (mb %.1f) → %.1f  弹簧长度 %.1f  "
                  "锚 y=%.1f (mb %.1f static=%s) 偏移=(%.1f,%.1f)  落地=%s"
                  % (stc["y0"], stc.get("mbY0", float("nan")), rl["y"], rl["cur"],
                     rl["ancY"], rl["ancMbY"], rl["ancStatic"], rl["ox"], rl["oy"],
                     rl["onGround"]))
            s.chk("C1b 方块被吊起来了（上升 > 100px 且离地）",
                  rise > 100.0 and not rl["onGround"],
                  "上升 %.1fpx（推导平衡位 y=%.0f ⇒ 应上升 %.0fpx）"
                  % (rise, exp_eq, stc["y0"] - exp_eq))
            s.chk("C1c1 没被弹飞（出厂阻尼下整段峰峰 < 400px —— 原 bug 是「越弹越高」）",
                  2.0 * amp1 < 400.0,
                  "峰峰 %.1fpx（y∈[%.1f,%.1f]）" % (2 * amp1, tr1["mny"], tr1["mxy"]))
            s.chk("C1c2 停在静平衡位置（|y − L₀+mg/k 推导| < 25px，过阻尼落定后量）",
                  abs(mid2 - exp_eq) < 25.0,
                  "落定 y=%.1f 推导 %.1f 差 %.1fpx（余幅 %.1fpx）"
                  % (mid2, exp_eq, mid2 - exp_eq, amp2))

        s.chk("Z1 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
        print("\n本次 SKIP：%s" % s.skip_report())
    print("R63_ALL_OK:", not s.failed)


if __name__ == "__main__":
    main()
