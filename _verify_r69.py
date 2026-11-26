# -*- coding: utf-8 -*-
"""_verify_r69.py —— R69 守卫重建 v2（原文件已丢失，2026-09-24 按 2026-09-14.md 考古重建）

## 用户原话（2026-09-14，四项反馈）
① 正圆弧 / ② SI 物理验证 / ③ q·I 碰撞 / ④ 画图形重复（双击误入连续模式）
「我用画笔画出一个轨迹，然后让 q 运动，他就直接穿过去了；还有很多其他的字符 I」
「一开始画图形有概率出现多个图形重叠、一路 过去的图形重复」

## ★①按 R71 语义重建（原 R69①「内切正圆」已被 R71⑭ 整体替换）
R71⑭（用户：「弧的绘制不太符合习惯，改成统一绘制四分之一的弧，然后鼠标点下位置为圆心，
松开位置为弧的位置」）⇒ ① 三条按 R71 语义：按下点=圆心、松开点=弧的扫过中点、永远 90° 弧、
shapeArcPts 段数强制奇数（R70：n|=1，扫过中点落在段中央）、等角步长采样。

## ★②③ SI/q·I 用确定性手动步进（v1 首跑 13 红的仪器教训，_diag_r69/_diag_r69b 实证）
· 产品 frame() 的 Matter 子步按 MW.acc 累积 1/60，而 stepSprings **每帧**无条件跑 ——
  headless rAF 帧率≠60Hz 时两者施加频率比偏离 1，弹簧静态伸长偏 ~20%（实测 ext=14.0
  vs 期望 17.33，P4）⇒ SI 判据必须在 evaluate 里**固定 dt=1/60 手动调 stepMatter/stepSprings**，
  确定性复现产品步进序列，不做真实时间采样。
· 场上无体时 frame() 不步进 Matter（MW.acc 恒 0）⇒ 任何依赖真实运行的采样必须先造体。
· q 无阻尼、匀速直线（D3 实证 1500px/s 恒速、右墙 e=0.5 反弹）⇒ Q 组用真实 frame + rAF
  采样（16.7ms ≤ R69 教训的 30ms 上限）；**禁 setInterval 高频轮询**（2ms 轮询实测拖慢
  tick 6.5 倍，q 位移缩水 —— 仪器干扰被测系统）。
· 工具栏默认折叠（.trow display:none）⇒ C 组必须先真鼠标点 #ttoggle（中心 46,46）展开。

## 13 条判据
  A1 扁拖300×50 / A2 高拖50×300 / A3 方拖200×200 —— 复合：rx==ry==max(30,hypot)、
     采样点半径偏差≤0.05px、扫角==90°、段数==max(20,min(160,ceil(sw/0.09)))|1 且奇数、
     等角步长（≤1e-9）、松开点==圆心+R·(cosθ,sinθ)（±0.05px）、θ 落在中央段正中（±1e-9）
  S1 换算链：PX_PER_M=260、GRAV=2600、grav.def/grav.siK==10 m/s²、引擎 gravity.y==GRAV/1000
  S2 自由落体 g（手动步进 1/60，frictionAir=0 隔离空气，最小二乘二次拟合，|g−GRAV|/GRAV≤3%）
  S3 弹簧静态伸长 = m·GRAV/ks（★双端锚定：R71③ 单端锚定内力恒 0 是设计语义——自由端
     跟随宿主、弹簧整体飘走；上端必须锚静态块。手动步进 600 帧，±2px；k=150 ⇒ 期望 17.333px）
  Q1 q 撞闭合竖条 / Q2 I 同款 / Q3 q 撞开放折线（7537 同款 closed:false）——
     maxx ≤ 左缘+30（rAF 16.7ms 采样粒度 25px/帧）且反弹后 vx<0
  C1 真鼠标双击 shape chip ⇒ TOOL.cont + #fhashint 提示条含「连续模式」
  C2 连续模式连点 3 下画布 ⇒ bodies 不增（12383 单击不落体门）
  C3 连续模式拖出形状 ⇒ +1
  C4 单次模式单击画布 ⇒ +1（R57 行为保留）

## 牙（变异体，_mk_mut_r69.py 造，红集两两不重叠）
  M-A  shapeArcPts 摘 |1（段数偶数）        ⇒ A1~A3 红
  M-B  collideBodies 白名单摘 'q'           ⇒ Q1/Q3 红
  M-C  12383 连续单击门改 if(false&&…)      ⇒ C2 红
  M-D  弹簧 setVelocity 的 fy/m*dt/60→/75   ⇒ S3 红

用法：`_verify_r69.py [基线.html]`；末行 `R69_ALL_OK: True`（守卫，在册）。
⚠ 跨基线说明：①③④ 是「功能存在性」守卫，R69_pre 之前的备份上 ③④ 本来就该红。
"""
import os
import sys

from playwright.sync_api import sync_playwright

import _diag_r118a as A

OK, FAILED = 0, []


def chk(name, cond, msg):
    global OK
    if cond:
        OK += 1; print("  OK   %s | %s" % (name, msg))
    else:
        FAILED.append(name); print("  FAIL %s | %s" % (name, msg))


def make_url(html):
    return "file:///" + os.path.abspath(html).replace("\\", "/")


# ---- ① 弧（R71 语义）：纯几何，不建体 -------------------------------------------------
ARM_ARC = r"""(arg)=>{
  clearAll();
  var o=shapeOutline('arc',arg.x0,arg.y0,arg.x1,arg.y1);
  var e=o.ell,pts=o.pts,n=pts.length-1,i;
  var dx=arg.x1-arg.x0,dy=arg.y1-arg.y0;
  var Rexp=Math.max(30,Math.hypot(dx,dy));
  var th=Math.atan2(dy,dx);
  var rd=0;                                       // 采样点半径偏差
  for(i=0;i<pts.length;i++){
    var dd=Math.hypot(pts[i][0]-e.cx,pts[i][1]-e.cy)-e.rx;
    if(Math.abs(dd)>rd)rd=Math.abs(dd);
  }
  var sw=e.a1-e.a0,ad=0,prev=null;                 // 等角步长
  for(i=0;i<n;i++){
    var aj0=Math.atan2(pts[i][1]-e.cy,pts[i][0]-e.cx);
    var aj1=Math.atan2(pts[i+1][1]-e.cy,pts[i+1][0]-e.cx);
    var d=aj1-aj0; while(d>Math.PI)d-=2*Math.PI; while(d<-Math.PI)d+=2*Math.PI;
    if(prev!==null){var dev=Math.abs(d-prev);if(dev>ad)ad=dev;}
    prev=d;
  }
  var nexp=Math.max(20,Math.min(160,Math.ceil(Math.abs(sw)/0.09)))|1;
  var midx=e.cx+e.rx*Math.cos(th),midy=e.cy+e.ry*Math.sin(th);   // 弧中点=松开点
  var midE=Math.hypot(midx-arg.x1,midy-arg.y1);
  var km=n>>1;                                     // θ 落在中央段正中（R70 奇数段语义）
  var aL=e.a0+sw*km/n,aR=e.a0+sw*(km+1)/n;
  var halfE=Math.abs((th-aL)-(aR-th));
  return {rxry:Math.abs(e.rx-e.ry),rR:Math.abs(e.rx-Rexp),rd:rd,
          sweepE:Math.abs(sw-Math.PI/2),n:n,nexp:nexp,ad:ad,midE:midE,halfE:halfE};
}"""

ARC_CASES = [("A1 扁拖300×50", 300, 200, 600, 250),
             ("A2 高拖50×300", 300, 200, 350, 500),
             ("A3 方拖200×200", 300, 200, 500, 400)]


def arc_ok(d):
    return (d["rxry"] <= 1e-9 and d["rR"] <= 1e-6 and d["rd"] <= 0.05 and
            d["sweepE"] <= 1e-9 and d["n"] == d["nexp"] and d["n"] % 2 == 1 and
            d["ad"] <= 1e-9 and d["midE"] <= 0.05 and d["halfE"] <= 1e-9)


# ---- ② S1 换算链（在 ensureMatter 之后读引擎 gravity）----------------------------------
DUMP_S1 = r"""()=>{return {GRAV:GRAV,pxm:PX_PER_M,gdef:PARAM_DEFS.grav.def,gsik:PARAM_DEFS.grav.siK,
  gy:(typeof MW!=='undefined'&&MW&&MW.engine)?MW.engine.gravity.y:null};}"""

# ---- ② S2 自由落体（确定性手动步进）----------------------------------------------------
ARM_FF = r"""(arg)=>{
  clearAll(); GRAV=2600;
  if(typeof ensureMatter==='function')ensureMatter();
  var o=shapeOutline('rect',360,140,440,220);
  var Wb=mkBoundary(o.pts,{shape:'rect',closed:true});
  if(!Wb||!Wb.mb)return {err:'no-body'};
  Wb.air=0; Wb.mb.frictionAir=0;                 // 隔离空气阻力：本条只验重力数值
  Matter.Sleeping.set(Wb.mb,false);
  var s=[],i;
  for(i=0;i<220;i++){                            // 220 帧 × 1/60s = 3.67s 模拟
    stepMatter(1/60);
    s.push([i+1,Wb.mb.position.y]);
  }
  return {ok:true,mass:Wb.mass,mbMass:Wb.mb.mass,s:s};
}"""


def fit_g(samples, dt=1.0 / 60.0, y_stop=620.0, t_min=0.04):
    """二次最小二乘 y = a + b t + c t²，返回 g=2c。手写正规方程，不引 numpy。"""
    ts, ys = [], []
    for n_i, y in samples:
        t = n_i * dt
        if t < t_min:
            continue                      # 只跳过起步帧，不能 break（后面才是有效段）
        if y > y_stop:
            break                         # 落过停采线，之后的反弹样本不参与拟合
        ts.append(t); ys.append(y)
    if len(ts) < 20:
        return None, len(ts)
    s = [0.0] * 5
    r = [0.0] * 3
    for t, y in zip(ts, ys):
        p = 1.0
        for k in range(5):
            s[k] += p; p *= t
        r[0] += y; r[1] += t * y; r[2] += t * t * y
    m = [[s[0], s[1], s[2], r[0]], [s[1], s[2], s[3], r[1]], [s[2], s[3], s[4], r[2]]]
    for col in range(3):
        piv = max(range(col, 3), key=lambda rr: abs(m[rr][col]))
        if abs(m[piv][col]) < 1e-12:
            return None, len(ts)
        m[col], m[piv] = m[piv], m[col]
        for rr in range(3):
            if rr != col and m[col][col]:
                f = m[rr][col] / m[col][col]
                for cc in range(col, 4):
                    m[rr][cc] -= f * m[col][cc]
    c = m[2][3] / m[2][2]
    return 2.0 * c, len(ts)


# ---- ② S3 弹簧静态伸长（★双端锚定 + 确定性手动步进）------------------------------------
ARM_S3 = r"""(arg)=>{
  clearAll(); GRAV=2600;
  if(typeof ensureMatter==='function')ensureMatter();
  var an=shapeOutline('rect',360,120,440,160);   // 上端锚块 80×40，中心 (400,140)
  var AN=mkBoundary(an.pts,{shape:'rect',closed:true});
  Matter.Body.setStatic(AN.mb,true);
  var S=makeSpring(400,140,400,250);             // 竖直，len=SPR_SPAWN_LEN=110，e0 在锚块中心
  S.anc[0]={B:AN}; springAnchorOffset(S,0);
  var o=shapeOutline('rect',360,250,440,330);    // 下挂方块 80×80，顶面中心恰在 e1
  var Wb=mkBoundary(o.pts,{shape:'rect',closed:true});
  S.anc[1]={B:Wb}; springAnchorOffset(S,1);
  Matter.Sleeping.set(Wb.mb,false);
  var trace=[],i,d;
  for(i=0;i<600;i++){                            // 600 帧 × 1/60s = 10s 模拟（ζ≈0.08 收敛）
    stepMatter(1/60);
    stepSprings(1/60);
    collideBodies();
    if((i+1)%60===0){
      d=Math.hypot(S.e1.x-S.e0.x,S.e1.y-S.e0.y);
      trace.push([i+1,+d.toFixed(3)]);
    }
  }
  d=Math.hypot(S.e1.x-S.e0.x,S.e1.y-S.e0.y);
  return {ok:true,wmass:Wb.mass,ks:S.ks,len:S.len,ext:+(d-S.len).toFixed(4),
          ang:+Wb.mb.angle.toFixed(4),vy:+Wb.mb.velocity.y.toFixed(3),trace:trace};
}"""

# ---- ③ q / I 碰撞（真实 frame + rAF 采样）----------------------------------------------
ARM_Q = r"""(arg)=>{
  clearAll(); GRAV=2600;
  if(typeof ensureMatter==='function')ensureMatter();
  var wl=arg.wallL;
  var wall;
  if(arg.open){   // 画笔轨迹同款（7537）：mkBoundary(...,{shape:'poly',closed:false})
    wall=mkBoundary([[wl,300],[wl+3,460],[wl,620]],{shape:'poly',closed:false});
  }else{          // 闭合竖条（4pt 窄矩形，左缘=wl）
    wall=mkBoundary([[wl,300],[wl+6,300],[wl+6,620],[wl,620]],{shape:'rect',closed:true});
  }
  if(!wall)return {err:'no-wall'};
  var q=spawnField(arg.kind,300,460,0,0);
  if(!q)return {err:'no-'+arg.kind};
  q.vx=1500; q.vy=0;
  window.__Q={q:q,maxx:0,minvx:0};               // minvx：反弹瞬间 vx<0 的证据（末态不可靠——
  if(!window.__qPoll){                           //  弹回后还会撞左墙再翻正）
    window.__qPoll=true;
    (function poll(){
      var F=window.__Q;
      if(F&&F.q){
        if(F.q.x>F.maxx)F.maxx=F.q.x;
        if(F.q.vx<F.minvx)F.minvx=F.q.vx;
      }
      requestAnimationFrame(poll);
    })();
  }
  return {ok:true,kind:q.kind,hw:q.hw||0};
}"""

DUMP_Q = r"""()=>{var F=window.__Q;if(!F)return {err:'no-fixture'};
  return {maxx:+F.maxx.toFixed(2),minvx:+F.minvx.toFixed(2),vx:+F.q.vx.toFixed(2),
          x:+F.q.x.toFixed(2),hw:F.q.hw||0};}"""

Q_CASES = [("Q1 q 撞闭合竖条", "q", False, 670),
           ("Q2 I 撞闭合竖条", "I", False, 670),
           ("Q3 q 撞开放折线", "q", True, 670)]

# ---- ④ 工具栏展开 + chip 定位 ----------------------------------------------------------
POS_CHIP = r"""()=>{var c=document.querySelector('[data-tool="shape"]');
  if(!c)return null;var r=c.getBoundingClientRect();
  if(!r.width)return null;
  return [r.x+r.width/2,r.y+r.height/2];}"""

READ_TOOL = r"""()=>{var el=document.getElementById('fhashint');
  return {cont:TOOL.cont===true,mode:TOOL.mode,nb:bodies.length,
          hintOn:!!el&&el.classList.contains('on'),
          hintTxt:el?el.textContent:''};}"""


def open_toolbar(pg):
    """工具栏默认折叠（.trow display:none）——真鼠标点 #ttoggle 展开直到 chip 有尺寸。"""
    for _ in range(3):
        pos = pg.evaluate(POS_CHIP)
        if pos:
            return pos
        pg.mouse.click(46, 46)     # #ttoggle 中心（P6 实测 rect [22,22,48,48]）
        pg.wait_for_timeout(250)
    return None


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    print("== R69 重建守卫 v2（弧R71语义/SI确定性步进/q·I/连续模式） —— 基线 %s =="
          % os.path.basename(html))
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": A.VW, "height": A.VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(make_url(html))
        pg.wait_for_timeout(900)

        # ---- ① 弧 ----
        for tag, x0, y0, x1, y1 in ARC_CASES:
            d = pg.evaluate(ARM_ARC, {"x0": x0, "y0": y0, "x1": x1, "y1": y1})
            chk("%s 正圆/90°/奇数段/等角步/松开点=弧中点" % tag, arc_ok(d),
                "rxry=%.2e rR=%.2e rd=%.3f sweepE=%.1e n=%d(nexp=%d) ad=%.1e midE=%.3f halfE=%.1e"
                % (d["rxry"], d["rR"], d["rd"], d["sweepE"], d["n"], d["nexp"],
                   d["ad"], d["midE"], d["halfE"]))

        # ---- ② S1 换算链（ensureMatter 之后读）----
        pg.evaluate(A.SETUP, {"scn": "R69-s1"})
        pg.wait_for_timeout(120)
        d = pg.evaluate(DUMP_S1)
        si10 = (d["gdef"] / d["gsik"]) if d["gsik"] else None
        ok = (d["pxm"] == 260 and d["GRAV"] == 2600 and d["gdef"] == 2600 and
              d["gsik"] == d["pxm"] and si10 is not None and abs(si10 - 10) <= 1e-9 and
              d["gy"] is not None and abs(d["gy"] - d["GRAV"] / 1000) <= 1e-9)
        chk("S1 重力换算链（260px=1m，面板 10 m/s²，引擎同步）", ok,
            "PX_PER_M=%s GRAV=%s grav.def=%s grav.siK=%s 显示=%s engine.gy=%s"
            % (d["pxm"], d["GRAV"], d["gdef"], d["gsik"], si10, d["gy"]))

        # ---- ② S2 自由落体（确定性手动步进）----
        pg.evaluate(A.SETUP, {"scn": "R69-ff"})
        pg.wait_for_timeout(120)
        d = pg.evaluate(ARM_FF, {})
        if "err" in d:
            chk("S2 自由落体 g", False, d["err"])
        else:
            g, nused = fit_g(d.get("s", []))
            if g is None:
                chk("S2 自由落体 g", False, "样本不足 n=%s" % nused)
            else:
                dev = abs(g - 2600.0) / 2600.0
                chk("S2 自由落体实测 g（确定性步进+最小二乘，±3%）", dev <= 0.03,
                    "g=%.2f px/s²（GRAV=2600，偏差=%.3f%%，样本=%d，mbMass=%s）"
                    % (g, dev * 100, nused, d.get("mbMass")))

        # ---- ② S3 弹簧静态伸长（双端锚定+确定性步进）----
        pg.evaluate(A.SETUP, {"scn": "R69-s3"})
        pg.wait_for_timeout(120)
        d = pg.evaluate(ARM_S3, {})
        if "err" in d:
            chk("S3 弹簧静态伸长", False, d["err"])
        else:
            expect = 2600.0 / d["ks"]              # = m·GRAV/ks，m=1（弹力通道口径）
            chk("S3 弹簧静态伸长 = m·GRAV/ks（±2px）",
                abs(d["ext"] - expect) <= 2.0,
                "ext=%.3fpx 期望=%.3fpx（ks=%s m=%s 末态角=%s vy=%s）"
                % (d["ext"], expect, d["ks"], d["wmass"], d["ang"], d["vy"]))
            print("       伸长轨迹（每 60 帧）：%s" % d["trace"][-6:])

        # ---- ③ q / I（真实 frame + rAF 采样）----
        for tag, kind, opener, wl in Q_CASES:
            pg.evaluate(A.SETUP, {"scn": "R69-%s" % kind})
            pg.wait_for_timeout(120)
            d = pg.evaluate(ARM_Q, {"kind": kind, "open": opener, "wallL": wl})
            if "err" in d:
                chk(tag, False, d["err"])
                continue
            pg.wait_for_timeout(1500)
            dd = pg.evaluate(DUMP_Q)
            if "err" in dd:
                chk(tag, False, dd["err"])
                continue
            chk(tag + " 被挡且曾反弹（右缘≤左缘+30，minvx<0）",
                dd["maxx"] + dd["hw"] <= wl + 30 and dd["minvx"] < 0,
                "maxx=%.2f hw=%s 右缘=%.2f（左缘=%d）minvx=%s 终vx=%s 终x=%s"
                % (dd["maxx"], dd["hw"], dd["maxx"] + dd["hw"], wl, dd["minvx"],
                   dd["vx"], dd["x"]))

        # ---- ④ 连续模式（真鼠标；先展开工具栏）----
        pg.evaluate(A.SETUP, {"scn": "R69-cont"})
        pg.wait_for_timeout(200)
        pos = open_toolbar(pg)
        if not pos:
            chk("C1 双击 chip 进连续模式+提示条", False, "展开后仍找不到 shape chip")
        else:
            cx, cy = pos
            pg.mouse.click(cx, cy)
            pg.wait_for_timeout(60)
            pg.mouse.click(cx, cy)                 # 双击（间隔 60ms < TOOL_DBL_MS=330）
            pg.wait_for_timeout(150)
            d = pg.evaluate(READ_TOOL)
            chk("C1 双击 chip 进连续模式+提示条",
                d["cont"] and d["mode"] == "shape" and d["hintOn"] and "连续模式" in d["hintTxt"],
                "cont=%s mode=%s hintOn=%s hint=%r" % (d["cont"], d["mode"], d["hintOn"], d["hintTxt"]))
            n0 = d["nb"]
            for _ in range(3):                     # C2：连点 3 下画布
                pg.mouse.click(700, 300)
                pg.wait_for_timeout(250)
            d = pg.evaluate(READ_TOOL)
            # ★★2026-11-26（用户逐字：「双击图形图标进入连续放置时，**不需要拖出图形，单击屏幕
            #   也可以快速放出图形**；如果在连续模式下拖动画一个图形后，后面的连续点击都是放出
            #   和这一次拖动**一样尺寸**的图形」）—— 这里**推翻 R69 的「单击不落体」门**：
            #   那条门是为治「误入连续模式后连点生成一串**重叠**图形」；现在「不重叠」改由
            #   `settleNewBoundary`（落位避让）兜住，所以单击必须落体。
            #   判据同步改成「落 3 个 + 两两不重叠」，把 R69 真正想守的东西（不重叠）留下来。
            _geo = pg.evaluate("""()=>bodies.filter(function(b){return b&&!b.dead&&b.kind==='W';})
              .map(function(b){return {x:b.x,y:b.y,hw:b.hw||40,hh:b.hh||20};})""")
            def _ov(A, B):
                return (abs(A["x"] - B["x"]) < (A["hw"] + B["hw"]) * 0.9
                        and abs(A["y"] - B["y"]) < (A["hh"] + B["hh"]) * 0.9)
            _pairs = [(i, j) for i in range(len(_geo)) for j in range(i + 1, len(_geo)) if _ov(_geo[i], _geo[j])]
            chk("C2 连续模式连点 3 下**各落一个**（★用户要求推翻「单击不落体」）",
                d["nb"] - n0 == 3 and d["cont"],
                "Δn=%d cont=%s" % (d["nb"] - n0, d["cont"]))
            chk("C2b 连点落下的图形**两两不重叠**（R69 原本要防的东西仍然守住）",
                len(_pairs) == 0,
                "重叠对=%s（共 %d 个 W 体）" % (_pairs[:3], len(_geo)))
            # C3：拖出形状（★基线在 C2 之后重取 —— C2 若被变异破坏已落了体，
            #     连带的 Δn 会把 C3 一起染红；C3 只对「拖出」这一步负责）
            n0b = pg.evaluate("()=>bodies.length")
            pg.mouse.move(700, 300)
            pg.mouse.down()
            pg.mouse.move(760, 330, steps=4)
            pg.mouse.move(820, 360, steps=4)
            pg.mouse.up()
            pg.wait_for_timeout(500)
            d = pg.evaluate(READ_TOOL)
            chk("C3 连续模式拖出形状落 1 个（n 增 1）", d["nb"] - n0b == 1,
                "Δn=%d" % (d["nb"] - n0b))
        # C4：单次模式（reload 保证干净；重展开工具栏）
        pg.reload()
        pg.wait_for_timeout(1200)
        pos = open_toolbar(pg)
        if not pos:
            chk("C4 单次模式单击画布落 1 个", False, "展开后仍找不到 shape chip")
        else:
            pg.mouse.click(pos[0], pos[1])         # 单击 chip = 武装 shape
            pg.wait_for_timeout(200)
            n0 = pg.evaluate("()=>bodies.length")
            pg.mouse.click(700, 300)               # 单击画布（无拖动）
            pg.wait_for_timeout(500)
            n1 = pg.evaluate("()=>bodies.length")
            chk("C4 单次模式单击画布落 1 个（R57 行为保留）", n1 - n0 == 1,
                "Δn=%d（%d→%d）" % (n1 - n0, n0, n1))

        chk("Z9 全程无 JS 异常", not errs, "%s" % (errs[:3] if errs else "无"))
        br.close()
    print("================================")
    print("R69: pass=%d fail=%d" % (OK, len(FAILED)))
    if FAILED:
        print("失败项：", FAILED)
    print("R69_ALL_OK: %s" % (not FAILED))
    return 0 if not FAILED else 1


if __name__ == "__main__":
    sys.exit(main())
