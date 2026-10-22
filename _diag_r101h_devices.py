# -*- coding: utf-8 -*-
"""_diag_r101h_devices.py —— R101⑦ 器件「光滑铰链 / 轻绳」的尺子（先量后改里的「量」）。

用户原话：「这一轮你也开始做剩下的 ⑤光滑铰链、⑥轻绳」。

判据的设计原则（都是本项目踩过的坑）：
  · 只量**产物**（宿主位移 / 元件端点距离 / 角速度），不量「函数被调用了」（§29.3）；
  · 一律**相对量**或**比值**，不依赖 Matter 的 px/步 量纲（MU-01 那套换算在本文件里只用
    在一次「给初速」上，而所有断言都落在位移上 ⇒ 单位错了也不会把判据弄假）；
  · 每组都配一个**负对照**：同一夹具换 `which='spring'`，行为必须**相反** ——
    这是「轻绳只拉不推 / 不可伸长」这两条最容易写成「其实还是弹簧」的地方；
  · 瞬态不进判据：量之前先验「模拟在跑」（poll `MW.engine.timing.timestamp`），
    再从「条件第一次成立」或稳定窗口起量。

夹具约定（SETUP 的 cfg）：
  ax/ay/ah  → 静止锚宿主（可选）的大小与位置；不给就不造
  bx/by/bh  → 载荷宿主（必给）
  which     → 'rope' | 'hinge' | 'spring'
  e0/e1     → 两端的**世界坐标**（显式摆好再记锚偏移 ⇒ 锚点就落在指定点上，不靠表面吸附）
  len       → 元件自然长度 / 绳长（铰链恒 0）
  grav      → 覆盖重力（缺省不动）
  bvx/bvy   → 载荷初速（px/s，内部按 MU-01 ÷60 写进 Matter）
  bw0       → 载荷初角速度（rad/s，同样 ÷60）
"""
import sys
import os
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".html") else "index.html"
print("R101h 光滑铰链/轻绳 尺子  基线 = %s" % HTML)

SETUP = r"""(cfg)=>{
  var i;
  for(i=bodies.length-1;i>=0;i--){var b=bodies[i];if(typeof removeMatterBody==='function')removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE='uni';
  if(typeof ensureMatter==='function')ensureMatter();
  if(window.__g0==null)window.__g0=GRAV;
  GRAV=(cfg.grav==null)?window.__g0:cfg.grav;
  if(MW&&MW.engine)MW.engine.gravity.y=GRAV/1000;
  function box(x,y,h){return mkBoundary([[x-h,y-h],[x+h,y-h],[x+h,y+h],[x-h,y+h]],
                                        {shape:'poly',closed:true});}
  var A=null,B=null,E=null;
  if(cfg.ax!=null){
    A=box(cfg.ax,cfg.ay,cfg.ah||18);
    A.fixed=true;Matter.Body.setStatic(A.mb,true);
  }
  B=box(cfg.bx,cfg.by,cfg.bh||18);
  if(cfg.which==='rope')E=makeRope(cfg.e0[0],cfg.e0[1],cfg.e1[0],cfg.e1[1]);
  else if(cfg.which==='hinge')E=makeHinge(cfg.bx,cfg.by);
  else E=makeSpring(cfg.e0[0],cfg.e0[1],cfg.e1[0],cfg.e1[1]);
  if(!E)return {err:'null element: '+cfg.which};
  // 端点显式摆好，再记锚偏移 —— 锚点就落在指定世界点上（不依赖 hostClosestPoint 的吸附半径）
  E.e0.x=cfg.e0[0];E.e0.y=cfg.e0[1];E.e1.x=cfg.e1[0];E.e1.y=cfg.e1[1];
  E.len=(cfg.len!=null)?cfg.len:((cfg.which==='hinge')?0:E.len);
  if(cfg.ks!=null)E.ks=cfg.ks;
  if(A){E.anc[0]={B:A};springAnchorOffset(E,0);}
  if(cfg.anchorB!==false){E.anc[1]={B:B};springAnchorOffset(E,1);}
  refreshSpringGeom(E);springSyncEnds(E);
  window.__E=E;window.__A=A;window.__B=B;
  if(B.mb&&!B.mb.isStatic){
    Matter.Body.setVelocity(B.mb,{x:(cfg.bvx||0)/60,y:(cfg.bvy||0)/60});
    Matter.Body.setAngularVelocity(B.mb,(cfg.bw0||0)/60);
    Matter.Sleeping.set(B.mb,false);
  }
  if(A&&A.mb&&!A.mb.isStatic)Matter.Body.setVelocity(A.mb,{x:0,y:0});
  window.__rec=[];
  return {which:cfg.which,anc:[!!E.anc[0],!!E.anc[1]],len:+E.len.toFixed(2),cur:+E.cur.toFixed(3),
          d:+Math.hypot(E.e1.x-E.e0.x,E.e1.y-E.e0.y).toFixed(3),
          grav:+GRAV.toFixed(1),
          Bmass:(B.mb?+B.mb.mass.toFixed(4):null),Bim:(B.mb?+B.mb.inverseMass.toFixed(5):null),
          Bii:(B.mb?+B.mb.inverseInertia.toFixed(5):null),
          Bw0:(B.mb?+((B.mb.angularVelocity||0)*60).toFixed(4):null),
          emb:!!E.mb,hinge:!!E.hinge,rope:!!E.rope,kind:E.kind,
          simT:(MW&&MW.engine&&MW.engine.timing)?+MW.engine.timing.timestamp.toFixed(1):null};}"""

READ = r"""()=>{
  var E=window.__E,A=window.__A,B=window.__B;
  var e0=E.e0,e1=E.e1;
  function w(i){var f=(typeof springAnchoredWorld==='function')?springAnchoredWorld(E,i):null;
                return f?[+f.x.toFixed(2),+f.y.toFixed(2)]:null;}
  return {d:+Math.hypot(e1.x-e0.x,e1.y-e0.y).toFixed(3),
          len:+E.len.toFixed(3),cur:+(E.cur||0).toFixed(3),
          w0:w(0),w1:w(1),anc:[!!E.anc[0],!!E.anc[1]],
          ax:(A!=null)?+A.x.toFixed(2):null,ay:(A!=null)?+A.y.toFixed(2):null,
          bx:+B.x.toFixed(2),by:+B.y.toFixed(2),
          bth:+((B.th||0)*180/Math.PI).toFixed(3),
          bw:B.mb?+((B.mb.angularVelocity||0)*60).toFixed(4):null,
          bvx:B.mb?+((B.mb.velocity.x||0)*60).toFixed(1):null,
          bvy:B.mb?+((B.mb.velocity.y||0)*60).toFixed(1):null,
          simT:(MW&&MW.engine&&MW.engine.timing)?+MW.engine.timing.timestamp.toFixed(1):null,
          Emb:!!E.mb};}"""


def _eng_ts(pg):
    return pg.evaluate("()=>(MW&&MW.engine&&MW.engine.timing)?MW.engine.timing.timestamp:null")


def collect(pg, ms, step=50):
    """按**物理时间**采样，而不是按墙钟。

    ★★R132-10o（`_reg_all.sh` 头部记的 ③″ 坑的第 6 例）分两半，**别把功劳记错**：

    ① **窗口口径**（本函数）：原来是
         `while t <= ms: rows.append(READ); wait_for_timeout(step); t += step`
       —— `t` 是**墙钟**，而产品物理是按 `MW.engine.timing.timestamp` 推进的
       （`dt = dtReal*TIME_SCALE`，每帧最多补几个子步）。机器一忙物理就走得慢，
       固定墙钟窗覆盖的物理时间会缩水。⇒ 改成「`timestamp` 推进够 `ms` 才收工」。
       ★这条**是必要条件但不是充分条件** —— 单改它，D3 连跑四次仍是
         `96.512 / 108.136 / 99.220 / 105.233`（阈值 100）⇒ 交替红绿。
       ★`cap_ms` 是墙钟兜底：物理被冻住（TIME_SCALE=0 / 暂停）时不能死循环。

    ② **判据形状**（真正的根因，见 D3）：那个量**在物理时间上还在振荡**，
       取末点等于抽相位。窗口口径对了也没用。实测波形见 `_diag_r101_d3wave.py`。
    """
    t0 = _eng_ts(pg)
    rows = [pg.evaluate(READ)]
    if t0 is None:
        t = 0
        while t < ms:
            pg.wait_for_timeout(step)
            t += step
            rows.append(pg.evaluate(READ))
        return rows
    cap = 0
    cap_ms = max(8000, ms * 12)
    while True:
        pg.wait_for_timeout(step)
        cap += step
        rows.append(pg.evaluate(READ))
        t1 = _eng_ts(pg)
        if (t1 is not None and t1 - t0 >= ms) or cap >= cap_ms:
            break
    return rows


def sim_running(pg, budget=2500):
    """量之前先验「模拟在跑」（轮询 timing.timestamp 推进）—— 否则读数全是 0。"""
    t0 = pg.evaluate("()=>(MW&&MW.engine&&MW.engine.timing)?MW.engine.timing.timestamp:null")
    waited = 0
    while waited < budget:
        pg.wait_for_timeout(120)
        waited += 120
        t1 = pg.evaluate("()=>(MW&&MW.engine&&MW.engine.timing)?MW.engine.timing.timestamp:null")
        if t0 is not None and t1 is not None and t1 - t0 > 120:
            return t1 - t0
    return None


def steady_mean(rows, t_from, key="d"):
    """物理时间窗 [t_from, 末] 内的均值 —— **阻尼振子的平衡位**估计。

    为什么要均值而不是末点（R132-10o，血的教训）：
      D3 那根弹簧（len=80 / ks=100 / 挂一个 box）是个**阻尼振子**，实测周期 ≈ 630ms、
      衰减很慢：t=1.5s 时振幅仍有 ±15px（包络 92~123）。「末点瞬时值」= 抽相位 ⇒
      core 回归里 4 次连跑读到 96.5 / 108.1 / 99.2 / 105.2，交替红绿。
      ★位移通道的阻尼项 `-b·v` 在一个周期上零均值，**不移平衡位**（平衡位 = len+mg/k），
        所以「整周期均值 → 平衡位」对位移成立。
        ⚠ 这条**不适用于力**：`_verify_r57.py` 57-4a 的净力读数里 `springDamp*vrel`
          **不**零均值（那是速度被位置约束反复打断的产物），均值/中位数分离法在那边失败过。

    参数：rows = `collect()` 的读数序列；t_from = 相对**首个样本**的物理时间（ms）。
    返回 None 表示窗口内没有样本（此时调用方必须判红，不许当成 0 或跳过）。
    """
    if not rows:
        return None
    t0 = rows[0].get("simT")
    if t0 is None:
        sel = rows                       # 拿不到物理时间就退回全窗（仍比末点稳）
    else:
        sel = [r for r in rows if r.get("simT") is not None and (r["simT"] - t0) >= t_from]
    if not sel:
        return None
    return sum(r[key] for r in sel) / len(sel)


def pair(s, pg, label, cfg_common, expect):
    """同夹具跑 rope 与 spring（负对照），把两组读数并排打出来。"""
    out = {}
    for which in ("rope", "spring"):
        cfg = dict(cfg_common)
        cfg["which"] = which
        st = pg.evaluate(SETUP, cfg)
        assert "err" not in st, st
        rows = collect(pg, expect.get("ms", 1200), expect.get("step", 50))
        out[which] = (st, rows)
        b0 = rows[0]["bx"], rows[0]["by"]
        bN = rows[-1]["bx"], rows[-1]["by"]
        print("  [%s/%-6s] SETUP d0=%.2f len=%.2f grav=%.1f | 载荷 (%.1f,%.1f) → (%.1f,%.1f)  Δ=(%+.2f,%+.2f)"
              " | d: %.2f→%.2f  max|d−len|=%.2f"
              % (label, which, st["d"], st["len"], st["grav"], b0[0], b0[1], bN[0], bN[1],
                 bN[0] - b0[0], bN[1] - b0[1], rows[0]["d"], rows[-1]["d"],
                 max(abs(r["d"] - st["len"]) for r in rows)))
    return out


def devices_group(s, pg):
    """R101 整轮探针的一个组：由 `_probe_r101.py` 在**已开好的** Suite 上调用。
    本文件仍可独立运行（`main()` 会自己开 Suite 再调它）。
    改造是纯机械的，见 `_tmp_mk_group_r101.py` 的文件头。"""

    # ================= A 器件登记 / 构造 / 参数 =========================================
    print("\n---- A 器件登记与构造（DEVICES / placeDevice / 参数行 / 名称）----")
    a = pg.evaluate(r"""()=>{
      ensureMatter&&ensureMatter();clearAll();
      var r=placeDevice('rope',500,400), h=placeDevice('hinge',760,400);
      window.__R=r;window.__H=h;
      return {dev:(typeof DEVICES!=='undefined')?DEVICES.map(function(d){return d.id;}):null,
              rOk:!!r,hOk:!!h,
              rKind:r&&r.kind,rRope:!!(r&&r.rope),rHinge:!!(r&&r.hinge),
              rLen:r&&+r.len.toFixed(2),rSpawn:(typeof ROPE_SPAWN_LEN!=='undefined')?ROPE_SPAWN_LEN:null,
              rE0:r?[+r.e0.x.toFixed(1),+r.e0.y.toFixed(1)]:null,
              rE1:r?[+r.e1.x.toFixed(1),+r.e1.y.toFixed(1)]:null,
              rd:(r&&typeof paramDef==='function')?paramDef(r).slice():null,
              rV:(r&&typeof paramV==='function')?+paramV(r,'rlen').toFixed(2):null,
              hKind:h&&h.kind,hHinge:!!(h&&h.hinge),hLen:h&&h.len,
              hd:(h&&typeof paramDef==='function')?paramDef(h).slice():null,
              hd0:h?[+h.e0.x.toFixed(2),+h.e0.y.toFixed(2)]:null,
              hd1:h?[+h.e1.x.toFixed(2),+h.e1.y.toFixed(2)]:null,
              rName:(r&&typeof bodyName==='function')?bodyName(r):null,
              hName:(h&&typeof bodyName==='function')?bodyName(h):null,
              rCanRot:(r&&typeof springCanRotate==='function')?springCanRotate(r):null,
              hCanRot:(h&&typeof springCanRotate==='function')?springCanRotate(h):null,
              rmb:!!(r&&r.mb),hmb:!!(h&&h.mb)};}""")
    print("  %s" % a)
    s.chk("A1 DEVICES 表里出现 hinge / rope 两项",
          a["dev"] is not None and "hinge" in a["dev"] and "rope" in a["dev"],
          "DEVICES=%s" % a["dev"])
    s.chk("A2 placeDevice('rope') 造出 kind='S' 且 B.rope=true 的元件",
          a["rOk"] and a["rKind"] == "S" and a["rRope"] and not a["rHinge"],
          "kind=%s rope=%s hinge=%s" % (a["rKind"], a["rRope"], a["rHinge"]))
    s.chk("A3 轻绳默认长度 = ROPE_SPAWN_LEN 且两端水平摆开",
          abs(a["rLen"] - a["rSpawn"]) < 0.01
          and abs(a["rE0"][1] - a["rE1"][1]) < 0.01
          and abs((a["rE1"][0] - a["rE0"][0]) - a["rSpawn"]) < 0.5,
          "len=%s spawn=%s e0=%s e1=%s" % (a["rLen"], a["rSpawn"], a["rE0"], a["rE1"]))
    s.chk("A4 placeDevice('hinge') 造出 kind='S' 且 B.hinge=true、长度恒 0、两端重合",
          a["hOk"] and a["hKind"] == "S" and a["hHinge"] and a["hLen"] == 0
          and abs(a["hd0"][0] - a["hd1"][0]) < 1e-6 and abs(a["hd0"][1] - a["hd1"][1]) < 1e-6,
          "kind=%s hinge=%s len=%s e0=%s e1=%s" % (a["hKind"], a["hHinge"], a["hLen"], a["hd0"], a["hd1"]))
    s.chk("A5 轻绳参数面板只有「绳长 rlen」，且 paramV 与 B.len 同源",
          a["rd"] == ["rlen"] and abs(a["rV"] - a["rLen"]) < 0.01,
          "paramDef=%s paramV(rlen)=%s len=%s" % (a["rd"], a["rV"], a["rLen"]))
    # ★R103-8 规格变更（用户：「铰链连接两个物体后，转动角度也有限制」）：
    #   R103-8 曾升级为「带限位角 hlim（默认 90°，可调 10~180°，180=不限位）」。
    #   ★R105-6（用户纠正语义）：「限位角」这个**角度数值**被撤掉，换成布尔开关「固定铰链」
    #   （默认关 = 完全光滑；开启 = 角度定死/刚接）⇒ 契约再次变更：有且只有 hfix 一行。
    s.chk("A6 光滑铰链参数行 = 只有「固定铰链 hfix」（R105-6 规格变更，前一版=hlim）",
          a["hd"] == ["hfix"], "paramDef(hinge)=%s" % a["hd"])
    # bodyName 是**带序号**的展示名（「圆1 / 弧2」），所以按前缀判而不是全等 —— 序号是设计。
    s.chk("A7 名称：轻绳 / 光滑铰链",
          (a["rName"] or "").startswith("轻绳") and (a["hName"] or "").startswith("光滑铰链"),
          "%s / %s" % (a["rName"], a["hName"]))
    s.chk("A8 旋转手柄：轻绳有（单端自由）、铰链没有（没有方向）",
          a["rCanRot"] is True and a["hCanRot"] is False,
          "rope=%s hinge=%s" % (a["rCanRot"], a["hCanRot"]))
    s.chk("A9 两者都不参与碰撞 ⇒ 都没有 Matter 镜像（springMirror 早退）",
          a["rmb"] is False and a["hmb"] is False,
          "rope.mb=%s hinge.mb=%s" % (a["rmb"], a["hmb"]))
    # 负对照：普通弹簧照旧有镜像
    nb = pg.evaluate("()=>{var S=makeSpring(300,300,420,300);window.__S2=S;return null;}")
    pg.wait_for_timeout(400)
    nb = pg.evaluate("()=>({smb:!!(window.__S2&&window.__S2.mb),"
                     "rmb:!!(window.__R&&window.__R.mb),hmb:!!(window.__H&&window.__H.mb)})")
    s.chk("A10 负对照：同场的普通弹簧**照旧**有 Matter 镜像（证明 A9 是特例不是整体失效）",
          nb["smb"] is True and nb["rmb"] is False and nb["hmb"] is False, str(nb))

    # ================= B 参数行改绳长 ==================================================
    print("\n---- B 参数面板改绳长（applyParam → springSetLen 咽喉）----")
    b = pg.evaluate(r"""()=>{
      ensureMatter&&ensureMatter();clearAll();
      var R=placeDevice('rope',500,400);window.__E=R;window.__B=null;window.__A=null;
      var d0=+Math.hypot(R.e1.x-R.e0.x,R.e1.y-R.e0.y).toFixed(2);
      var L0=R.len;
      applyParam(R,PARAM_DEFS.rlen,300);
      var d1=+Math.hypot(R.e1.x-R.e0.x,R.e1.y-R.e0.y).toFixed(2);
      var back=+paramV(R,'rlen').toFixed(2);
      return {d0:d0,L0:+L0.toFixed(2),len1:+R.len.toFixed(2),d1:d1,back:back,
              name:bodyName(R)};}""")
    print("  %s" % b)
    s.chk("B1 面板写 300 ⇒ B.len 真是 300 且两端距离跟着变成 300（不是只改一个数字）",
          abs(b["len1"] - 300) < 0.01 and abs(b["d1"] - 300) < 0.5,
          "len=%s 两端距离=%s（改前 %s）" % (b["len1"], b["d1"], b["d0"]))
    s.chk("B2 面板回读 = 300（paramV 与 B.len 同源，不被 def 盖回去）",
          abs(b["back"] - 300) < 0.01, "readback=%s" % b["back"])

    # ================= C 松弛零力：绳 vs 弹簧 反向对照 =================================
    print("\n---- C 松弛（d<len）时轻绳**完全不受力**：绳 / 弹簧 同夹具反向对照 ----")
    print("    夹具：静止锚在 (400,400)，载荷在 (480,400)，两端锚在两个质心上 ⇒ d=80；len=200（松弛）；GRAV=0")
    c = pair(s, pg, "C", dict(ax=400, ay=400, bx=480, by=400, e0=[400, 400], e1=[480, 400],
                              len=200, grav=0), dict(ms=1200))
    cr = c["rope"][1]
    cs = c["spring"][1]
    drope = math.hypot(cr[-1]["bx"] - 480.0, cr[-1]["by"] - 400.0)
    dspri = math.hypot(cs[-1]["bx"] - 480.0, cs[-1]["by"] - 400.0)
    print("  载荷总位移：轻绳 %.3fpx   弹簧 %.2fpx" % (drope, dspri))
    s.chk("C1 轻绳松弛时**零力**：载荷一动不动（位移 ≤ 1px）",
          drope <= 1.0, "位移=%.3fpx" % drope)
    s.chk("C2 负对照：同夹具的弹簧把载荷**推开**（位移 > 20px）",
          dspri > 20.0, "弹簧位移=%.2fpx（len 200 / d 80 的预推力）" % dspri)

    # ================= D 不可伸长：悬挂 ==============================================
    print("\n---- D 绷直后**不可伸长**：竖直悬挂（len=80，GRAV 默认）----")
    print("    夹具：静止锚在 (400,300)，载荷在 (400,380)，两端锚在两个质心上 ⇒ d=80=len，完全竖直")
    # ★R119：钉 ks=100 —— D3 的「末 d > 100px（下垂 > 20px）」是在 SPR_KS_DEF=100 的工作点
    #   上标定的（理论 mg/k = 26px）。R119 把出厂默认提到 150（用户点名）⇒ 理论 17.3px、
    #   实测下垂 15.5px，判据假红。D3 守卫的是「弹簧**会**被重力拉长（不是像绳那样不可伸长）」，
    #   刚度是它的无关变量 ⇒ 夹具钉回标定工作点，判据一字不改（与 _probe_r78/_probe_r88 同款
    #   仪器修正；产品默认值由 _probe_r75 组 B 单独把关）。
    # ★R132-10o：窗口 1500 → 2500ms（物理时间），D3 判据由「末点瞬时值」改成「1.2s 后均值」。
    #   实测波形（`_diag_r101_d3wave.py`，量到 12s）：平衡位 d≈106.0（下垂 26.0px = 理论 mg/k），
    #   周期 ≈ 630ms、衰减很慢 —— t=1.5s 时包络仍有 92~123px。取末点 = **抽相位** ⇒ core 里
    #   连跑四次 96.5/108.1/99.2/105.2 交替红绿。★不是「负载让物理走慢」：窗口口径先改过（见
    #   `collect` 注释①），无效。⇒ 改成「物理时间 ≥1200ms 的样本均值」（≥2 个周期，相位被
    #   平均掉），**阈值 100px 一字不改**；窗口拉长只是为了拿到 2 个以上周期。
    d = pair(s, pg, "D", dict(ax=400, ay=300, bx=400, by=380, e0=[400, 300], e1=[400, 380],
                              len=80, ks=100), dict(ms=2500))
    dr = d["rope"][1]
    ds = d["spring"][1]
    dr_max = max(abs(r["d"] - 80.0) for r in dr)
    dr_dy = abs(dr[-1]["by"] - 380.0)
    ds_eq = steady_mean(ds, 1200.0)
    print("  轻绳：max|d−80|=%.3fpx   载荷 Δy=%.3fpx   末 d=%.3f"
          % (dr_max, dr_dy, dr[-1]["d"]))
    if ds_eq is None:
        print("  弹簧：稳态 d=（取不到样本！）  全程 min=%.3f max=%.3f"
              % (min(r["d"] for r in ds), max(r["d"] for r in ds)))
    else:
        print("  弹簧：稳态 d=%.3f（1.2s 后均值，下垂 %.2fpx ≈ 理论 mg/k=26px）"
              "  全程 min=%.3f max=%.3f 末=%.3f"
              % (ds_eq, ds_eq - 80.0,
                 min(r["d"] for r in ds), max(r["d"] for r in ds), ds[-1]["d"]))
    s.chk("D1 轻绳绷直后长度**不变**（全程 max|d−len| ≤ 1.5px）",
          dr_max <= 1.5, "max|d−len|=%.3fpx" % dr_max)
    s.chk("D2 轻绳真的提着载荷：载荷竖直位移 ≤ 1.5px（不是自由落体）",
          dr_dy <= 1.5, "Δy=%.3fpx" % dr_dy)
    s.chk("D3 负对照：同 len 的弹簧被重力拉长（1.2s 后**稳态** d > 100px，即下垂 > 20px）",
          (ds_eq is not None) and ds_eq > 100.0,
          "取不到样本" if ds_eq is None else "稳态 d=%.3f（下垂 %.2fpx）" % (ds_eq, ds_eq - 80.0))

    # ================= E 自由落体负对照 ==============================================
    print("\n---- E 负对照：同一夹具**不接**轻绳 ⇒ 载荷必须自由落体 ----")
    e = pg.evaluate(r"""()=>{
      for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];if(typeof removeMatterBody==='function')removeMatterBody(b);bodies.splice(i,1);}
      ensureMatter&&ensureMatter();
      var W=mkBoundary([[382,282],[418,282],[418,318],[382,318]],{shape:'poly',closed:true});
      W.fixed=true;Matter.Body.setStatic(W.mb,true);
      var L=mkBoundary([[382,362],[418,362],[418,398],[382,398]],{shape:'poly',closed:true});
      Matter.Body.setVelocity(L.mb,{x:0,y:0});
      window.__B=L;window.__A=W;window.__E=null;
      return {y0:+L.y.toFixed(2)};}""")
    pg.wait_for_timeout(1200)
    e2 = pg.evaluate("()=>({y1:+window.__B.y.toFixed(2)})")
    print("  无绳载荷 y: %.2f → %.2f（Δy=%.2f）" % (e["y0"], e2["y1"], e2["y1"] - e["y0"]))
    s.chk("E1 没有轻绳时载荷自由落体（Δy > 50px）—— 证明 D2 的「不动」是绳给的",
          e2["y1"] - e["y0"] > 50.0, "Δy=%.2fpx" % (e2["y1"] - e["y0"]))

    # ================= F 两端可动：拉得动、且 d 不超长 ===============================
    print("\n---- F 两端都可动（GRAV=0）：A 被甩开时轻绳**拉住**并拖动另一端 ----")
    print("    夹具：A 在 (600,400) 给 +300px/s（远离 B），B 在 (460,400) 自由；len=140；d0=140")
    # 注意：本组两个宿主都必须是**自由体**（A 不是静止锚），而 SETUP 的 ax 会造静态锚 —
    # 所以这里 ax=None 走手工夹具：先按 SETUP 造绳子 + 载荷 B，再补一个自由体 P 当另一端。
    f = pg.evaluate(SETUP, dict(which="rope", ax=None, bx=460, by=400, bh=18,
                                e0=[600, 400], e1=[460, 400], len=140, grav=0))
    # 手工：再造一个自由宿主当 A，并把 e0 锚到它身上
    f2 = pg.evaluate(r"""()=>{
      var E=window.__E,B=window.__B;
      var P=mkBoundary([[582,382],[618,382],[618,418],[582,418]],{shape:'poly',closed:true});
      window.__P=P;
      E.anc[0]={B:P};E.e0.x=600;E.e0.y=400;springAnchorOffset(E,0);
      refreshSpringGeom(E);springSyncEnds(E);
      Matter.Body.setVelocity(P.mb,{x:300/60,y:0});
      return {d:+Math.hypot(E.e1.x-E.e0.x,E.e1.y-E.e0.y).toFixed(2),len:E.len,
              Pmass:+P.mb.mass.toFixed(3),Bmass:+B.mb.mass.toFixed(3)};}""")
    print("  SETUP2 %s" % f2)
    rows = collect(pg, 1400)
    p0, b0 = 600.0, 460.0
    dmax = max(r["d"] for r in rows)
    pN = pg.evaluate("()=>[+window.__P.x.toFixed(2),+((window.__P.mb.velocity.x||0)*60).toFixed(1)]")
    bN = pg.evaluate("()=>[+window.__B.x.toFixed(2),+((window.__B.mb.velocity.x||0)*60).toFixed(1)]")
    print("  拉直段 max d=%.3f（len=%.1f）；A: x %.1f→%.1f v=%.1f | B: x %.1f→%.1f v=%.1f"
          % (dmax, f2["len"], p0, pN[0], pN[1], b0, bN[0], bN[1]))
    s.chk("F1 轻绳绷直后**从不超长**（全程 max d ≤ len + 1.5px）",
          dmax <= f2["len"] + 1.5, "max d=%.3f len=%.1f" % (dmax, f2["len"]))
    s.chk("F2 轻绳把动量传给了另一端（B 被拽动 |Δx| > 15px）",
          abs(bN[0] - b0) > 15.0, "B Δx=%+.2fpx v=%.1f" % (bN[0] - b0, bN[1]))
    # ★判据形状的修正（先量后改）：第一版写「A 末速 < 初始的一半」，实测恰好 = 150.0。
    #   这不是「刚好压线」，而是**动量守恒的解析预期**：轻绳绷直 = 完全非弹性，两个**等质量**
    #   自由体（Pmass == Bmass，SETUP2 已打印）由 300 与 0 收敛到共同的 150。
    #   所以正确的判据不是「某一条比 150 小」，而是「两者末速**相等**且 ≈ 300/2」——
    #   这同时证明了「绳把动量传过去了」而不是「A 只是被地面之类的东西减速了」。
    s.chk("F3 甩开的 A 被绳拉住并与 B 收敛到**共同速度**（等质量 ⇒ ≈300/2 = 150px/s）",
          abs(pN[1] - bN[1]) < 5.0 and abs(pN[1] - 150.0) < 20.0,
          "A 末速=%.1f B 末速=%.1f（初始 300 / 0，等质量 %.3f）"
          % (pN[1], bN[1], f2["Pmass"]))

    # ================= G 只能拉不能压：靠近时不产生推力 =============================
    # ★窗口必须是「A 还没越过 B」的那一段：本模型的两点绳没有自缠绕语义，两点一旦交叉，
    #   d 又会长过 len，绳就会去「把它们拉回 len」—— 那是模型边界，不是「推」。
    #   第一版用 -300px/s 跑 1.1s，A 早跑到 B 左边 300px 去了，量到的是这个边界现象。
    # ★★第二版（2026-09-19）改成墙钟 400ms → **引擎计时器 400ms** + 滑窗取最响 + 窗口自证。
    #   实测**仍然会翻分支**：24 路满载下 G2 稳定读 +10.39px（A/B **同向平移 +10、d 恒 139.5**、
    #   弹簧全程没被压缩），空闲时 4/4 稳 −62.23px。两分支各自可复现 ⇒ 是确定性问题。
    # ★★第三版（本版）：**定位到根因**（`_tmp_diag_r101_gkick.py` 满载 dump）——
    #   夹具把宿主方块 P **建在自己的锚点 e0 上**，而 e0 正好落在**弹簧的 Matter 镜面板**
    #   内部（镜面板 = e0→e1 那条被 BND 膨胀过的线段）。于是 P 与自己的弹簧镜像发生碰撞，
    #   被解算一路顶出去：实测 kick（回读 −300px/s）**在一个 update 内**就被打掉，
    #   P 从 600 跳到 **620.32**（正好掠过镜面板末端 618+slop）、速度反号 +16.87px/s。
    #   空闲时"看起来对"只是因为这 20px 恰好被弹簧压缩段盖过去 —— 判据一直在赌。
    #   ⇒ 三件事一起改，全部按「不要让夹具与产品自己的碰撞体打架」：
    #     ① **宿主方块整体挪出镜面板**：P 中心 660（跨度 642..658，镜面板止于 620，
    #        留 22px 净空）；B 中心 450（跨度 432..468，e1=470，留 2px 净空）。
    #     ② **压缩改由「初始几何」给出，不再注入速度**：e0=620、e1=470 ⇒ d0=150，
    #        而 len=250 ⇒ 一开始就压缩 100px，弹簧从 t0 起就必须把两端推开。
    #        没有速度注入 ⇒ 没有「kick 送没送到」这个可翻的分支。
    #     ③ 绳（单边）在同一几何下必须纹丝不动：d0=150 < len=250 ⇒ 松弛 ⇒ 零力。
    #   判据形状保持第三版：引擎计时器窗口 + 滑窗取最响 + 窗口自证。
    print("\n---- G 只能拉不能压：d0 一开始就比 len 短时，B 不该被推动（GRAV=0；纯位置条件）----")
    for which in ("rope", "spring"):
        st = pg.evaluate(SETUP, dict(which=which, ax=None, bx=450, by=400, bh=18,
                                     e0=[620, 400], e1=[470, 400], len=250, grav=0))
        st2 = pg.evaluate(r"""()=>{
          var E=window.__E,B=window.__B;
          // P 中心 660（跨度 642..658）—— 与弹簧镜面板（止于 620）留 22px 净空
          var P=mkBoundary([[642,382],[678,382],[678,418],[642,418]],{shape:'poly',closed:true});
          window.__P=P;
          E.anc[0]={B:P};E.e0.x=620;E.e0.y=400;springAnchorOffset(E,0);
          refreshSpringGeom(E);springSyncEnds(E);
          function engT(){return (window.MW&&MW.engine&&MW.engine.timing)?MW.engine.timing.timestamp:0;}
          window.__G={on:true,bx0:B.x,px0:P.x,
                      d0:+Math.hypot(E.e1.x-E.e0.x,E.e1.y-E.e0.y).toFixed(2),
                      len:+E.len.toFixed(2),
                      maxdx:0,dMin:1e9,n:0,tel:0,t0:engT(),dEnd:0,pxE:P.x,done:false};
          (function loop(){
            var R=window.__G;if(!R||!R.on)return;
            var d=Math.hypot(E.e1.x-E.e0.x,E.e1.y-E.e0.y);
            var dx=Math.abs(B.x-R.bx0);
            if(dx>R.maxdx)R.maxdx=dx;              // 滑窗取最响
            if(d<R.dMin)R.dMin=d;
            R.n++;R.dEnd=d;R.pxE=P.x;
            R.tel=engT()-R.t0;
            if(R.tel>=700||R.n>=600){R.on=false;R.done=true;return;}
            requestAnimationFrame(loop);
          })();
          return 1;}""")
        # poll 到页面自己判定的收工条件（不是定长干等；也不是立刻读 —— 立刻读会在第 1 帧取值）
        try:
            pg.wait_for_function("()=>window.__G&&window.__G.done", timeout=10000)
        except Exception as e:                     # 超时：把实测值照旧打出来（不许静默）
            print("  !! 轮询窗口超时（%s），按当前读数继续" % type(e).__name__)
        gb = pg.evaluate("()=>{var R=window.__G;return {maxdx:R.maxdx,dMin:R.dMin,tel:R.tel,n:R.n,"
                         "px0:R.px0,pxE:R.pxE,d0:R.d0,len:R.len,dEnd:R.dEnd,done:R.done};}")
        print("  [%-6s] 窗口：物理 %6.1fms / %d 帧；|Δx| 峰值 %.2fpx；"
              "d: %.2f → %.2f（min %.2f，len=%.1f）；A: x %.1f → %.1f"
              % (which, gb["tel"], gb["n"], gb["maxdx"], gb["d0"], gb["dEnd"],
                 gb["dMin"], gb["len"], gb["px0"], gb["pxE"]))
        if which == "rope":
            s.chk("G1 轻绳松弛段**全程**不推载荷（整段 |Δx| 峰值 ≤ 3px）—— 只拉不推",
                  gb["maxdx"] <= 3.0, "|Δx| 峰值=%.2fpx（d 到过 %.2f）" % (gb["maxdx"], gb["dMin"]))
        else:
            s.chk("G2 负对照：压缩的弹簧把载荷**推开**（整段 |Δx| 峰值 > 20px）",
                  gb["maxdx"] > 20.0, "弹簧 |Δx| 峰值=%.2fpx" % gb["maxdx"])
        s.chk("G%sb 窗口自证：物理推进 ≥300ms（不是「什么都没发生」）" % ("1" if which == "rope" else "2"),
              gb["tel"] >= 300.0, "物理=%.1fms 帧=%d" % (gb["tel"], gb["n"]))

    # ================= H 锚定/断开/复制/解散契约 ======================================
    print("\n---- H 轻绳与铰链接入既有的锚定/断开/复制/解散机器 ----")
    h = pg.evaluate(r"""()=>{
      ensureMatter&&ensureMatter();clearAll();
      var R=placeDevice('rope',500,400),H=placeDevice('hinge',760,400);
      var W=mkBoundary([[462,382],[498,382],[498,418],[462,418]],{shape:'poly',closed:true});
      W.fixed=true;Matter.Body.setStatic(W.mb,true);
      // 绳：把左端锚到墙上
      R.anc[0]={B:W};springAnchorOffset(R,0);springSyncEnds(R);
      var anc0=!!R.anc[0];
      // 双击「点端点附近」= 断开（走 springDisconnectAtPoint）
      var cut=(typeof springDisconnectAtPoint==='function')?springDisconnectAtPoint(R.e0.x,R.e0.y):null;
      var anc0b=!!R.anc[0];
      // 复制
      var R2=copyBody(R),H2=copyBody(H);
      // 解散（双击）
      var before=bodies.length,lettersBefore=freeL.length;
      dissolveSpring(R2);var afterR=bodies.length;
      dissolveSpring(H2);var afterH=bodies.length;
      var lettersAfter=freeL.length;
      return {anc0:anc0,cut:cut,anc0b:anc0b,
              r2Kind:R2&&R2.kind,r2Rope:!!(R2&&R2.rope),r2Len:R2&&+R2.len.toFixed(2),
              h2Kind:H2&&H2.kind,h2Hinge:!!(H2&&H2.hinge),h2Len:H2&&H2.len,
              before:before,afterR:afterR,afterH:afterH,
              dLetters:lettersAfter-lettersBefore,dR:R2&&R2.dead,dH:H2&&H2.dead};}""")
    print("  %s" % h)
    s.chk("H1 轻绳端点可以被锚定（anc[0] 真）", h["anc0"] is True, str(h["anc0"]))
    s.chk("H2 在端点附近调用断开 ⇒ 返回 true 且 anc[0] 变 null",
          h["cut"] is True and h["anc0b"] is False, "cut=%s anc=%s" % (h["cut"], h["anc0b"]))
    s.chk("H3 copyBody 复制出的仍是**轻绳**（不是退化成长度≈0 的弹簧）",
          h["r2Kind"] == "S" and h["r2Rope"] is True and abs(h["r2Len"] - 110) < 0.5,
          "kind=%s rope=%s len=%s" % (h["r2Kind"], h["r2Rope"], h["r2Len"]))
    s.chk("H4 copyBody 复制出的仍是**铰链**（len 仍 0）",
          h["h2Kind"] == "S" and h["h2Hinge"] is True and h["h2Len"] == 0,
          "kind=%s hinge=%s len=%s" % (h["h2Kind"], h["h2Hinge"], h["h2Len"]))
    # 判据只认「bodies 各减 1」+「没有生出 k/x 字母」：killBody 是**从 bodies 里摘掉**，
    # 不置 .dead 标志（第一版拿 .dead 判，读到 None 而假红）。
    s.chk("H5 双击解散 = 直接删除（bodies 各减 1，且**不**变回 k/x 字母）",
          h["afterR"] == h["before"] - 1 and h["afterH"] == h["afterR"] - 1
          and h["dLetters"] == 0,
          "bodies %s→%s→%s；新增自由字母=%s" % (h["before"], h["afterR"], h["afterH"], h["dLetters"]))

    # ================= I 光滑铰链：约束 + 光滑 ========================================
    print("\n---- I 光滑铰链（双边位置约束 + 光滑=不传力矩）----")
    # I1：初态偏差 40px 的两点必须收敛到重合
    # ★R103-8 夹具重设计：旧版锚点在**两方块中心**（相距 40px）⇒「重合」要求两体完全
    #   互埋 —— 那只在「铰链两宿主互相不碰撞」的旧实现下成立。R103-8（用户规格）恢复
    #   宿主碰撞后，这里会卡在表面接触（实测 d=28.645 不再靠近）。改为锚在**表面**：
    #   e0 = A 底边中点（ay+ah=318）、e1 = B 顶边中点（by−bh=358）—— 初始仍相距 40px，
    #   收敛终点 = B 顶面贴住 A 底面、两端在接触点重合，两体**不**互埋，契约原样保留。
    i1 = pg.evaluate(SETUP, dict(which="hinge", ax=400, ay=300, bx=400, by=376,
                                 e0=[400, 318], e1=[400, 358], grav=0))
    print("  I1 SETUP %s" % i1)
    rows = collect(pg, 1000)
    for r in rows[:6] + rows[-3:]:
        print("     t=%6.0f d=%.3f  A=(%s,%s) B=(%.1f,%.1f)" % (r["simT"], r["d"], r["ax"], r["ay"], r["bx"], r["by"]))
    tail = rows[-3:]
    i1d = max(r["d"] for r in tail)
    print("  初态 40px 偏差 → 末 3 点 max d=%.4f" % i1d)
    s.chk("I1 铰链把初态相距 40px 的两点拉成**重合**（末 max d ≤ 1px）",
          i1d <= 1.0, "末 max d=%.4f" % i1d)
    s.chk("I2 收敛过程不爆炸（末段两点速度都很小）",
          max(abs(r["bvx"]) for r in tail) < 60 and max(abs(r["bvy"]) for r in tail) < 60,
          "末段 max|v|=(%.1f,%.1f)" % (max(abs(r["bvx"]) for r in tail), max(abs(r["bvy"]) for r in tail)))

    # I2：光滑 —— 销钉落在**质心**上时，铰链不给力矩 ⇒ 原地自转的角速度不衰减
    print("\n  I2 光滑性：销钉落在载荷**质心**（r=0）⇒ 约束力过质心、无力矩 ⇒ ω 不衰减")
    # 几何：静止锚 A 的方块在 (400,400)（占 y 382..418），销钉在它的**上上方** 60px 处
    # (400,340)，载荷 B 的方块中心就在销钉上（占 y 322..358）⇒ 两个方块**不重叠**
    # （否则 Matter 的碰撞会把 B 弹开，量的就不是约束了）。销钉落在 B 的质心 r=0。
    i2 = pg.evaluate(SETUP, dict(which="hinge", ax=400, ay=400, bx=400, by=340,
                                 e0=[400, 340], e1=[400, 340], grav=0, bw0=6.0))
    print("  SETUP %s" % i2)
    pg.wait_for_timeout(1500)
    i2r = pg.evaluate(READ)
    w0 = abs(i2["Bw0"] or 0)
    w1 = abs(i2r["bw"] or 0)
    dth = abs(i2r["bth"] - 0.0)
    moved = math.hypot(i2r["bx"] - 400.0, i2r["by"] - 340.0)
    print("  ω: %.4f → %.4f rad/s（保留 %.1f%%）；转过 %.1f°；质心漂移 %.4fpx；末 d=%.4f"
          % (w0, w1, (100.0 * w1 / w0 if w0 else 0), dth, moved, i2r["d"]))
    s.chk("I3 光滑：自转角速度几乎不衰减（保留 ≥ 90%）—— 铰链不传力矩",
          w0 > 1.0 and w1 >= 0.9 * w0, "ω %.4f → %.4f（%.0f%%）" % (w0, w1, 100.0 * w1 / (w0 or 1)))
    s.chk("I4 载荷**原地**自转（质心漂移 ≤ 1px）且转过了可观角度（> 360°）",
          moved <= 1.0 and dth > 360.0, "漂移=%.4fpx 转过=%.1f°" % (moved, dth))
    s.chk("I5 自转全过程两点仍重合（末 d ≤ 1px）", i2r["d"] <= 1.0, "末 d=%.4f" % i2r["d"])

    # I3：偏心销钉 + 重力 ⇒ 边摆边转（不约束相对转动），且约束全程成立
    print("\n  I3 偏心销钉：铰链接在载荷**左边中点**（偏心 18px）⇒ 释放后边摆边转，约束全程成立")
    # 几何：A 方块 (422,260) 占 y 242..278 / x 404..440；销钉在 (422,300)；
    #       B 方块 (440,300) 占 y 282..318 / x 422..458 ⇒ 销钉正好落在 B 的**左边中点**
    #       （偏心 18px），两方块不重叠（y 方向 278 < 282）。
    # ★为什么必须偏心：把销钉放在 B 的**质心**上时，重力对销钉无力矩 ⇒ B 只是挂着、
    #   根本不会转（第一遍实测转角跨度 0.0°），那就测不出「相对转动不被约束」。
    #   销钉落到 B 的左边缘，重力就产生了力偶 ⇒ B 必须边摆边转，这才是铰链的样子。
    i3 = pg.evaluate(SETUP, dict(which="hinge", ax=422, ay=260, bx=440, by=300,
                                 e0=[422, 300], e1=[422, 300], grav=None))
    print("  SETUP %s" % i3)
    rows = collect(pg, 2000)
    dmax = max(r["d"] for r in rows)
    th = [r["bth"] for r in rows]
    thspan = max(th) - min(th)
    print("  全过程 max d=%.4f；转角 %.1f° → %.1f°（跨度 %.1f°）" % (dmax, th[0], th[-1], thspan))
    s.chk("I6 摆动/转动全过程约束成立（max d ≤ 1.5px）", dmax <= 1.5, "max d=%.4f" % dmax)
    s.chk("I7 相对转动**不被约束**（载荷转过 > 30°）—— 铰链不是焊接",
          thspan > 30.0, "转角跨度=%.1f°" % thspan)

    # ================= J 渲染产物（像素扫描，不量「函数被调用」）======================
    print("\n---- J 渲染产物：轻绳的**下垂弧**与铰链的**销钉**都要在画布上留下墨迹 ----")
    j = pg.evaluate(r"""()=>{
      // step 可调：轻绳那条长弧用 2px 采样够了；销钉只有 ~15px 直径，必须 1px 采样
      // （第一遍用 2px 采样，销钉圆面只落 15 个样本点，把判据卡在了分界线上）。
      function scanDraw(fn,mk,step){
        var W=cv.width,H=cv.height;
        cvx.setTransform(1,0,0,1,0,0);
        cvx.fillStyle='#fff';cvx.fillRect(0,0,W,H);
        fn(mk());
        var img=cvx.getImageData(0,0,W,H).data;
        var pts=[];
        for(var y=0;y<H;y+=step)for(var x=0;x<W;x+=step){
          var i=(y*W+x)*4;
          if(img[i]<128&&img[i+1]<128&&img[i+2]<128)pts.push([x,y]);
        }
        return pts;
      }
      // 轻绳：水平两端 (300,300)-(500,300)，len=260 ⇒ 松弛 60px ⇒ 应有一条**下凸**的弧
      var ropePts=scanDraw(drawRope,function(){return {e0:{x:300,y:300},e1:{x:500,y:300},len:260,anc:[null,null]};},2);
      var chordMidY=300;
      var below=ropePts.filter(function(p){return p[1]>chordMidY+6;}).length;
      var onChord=ropePts.filter(function(p){return Math.abs(p[1]-chordMidY)<=3;}).length;
      // 绷直时（len=200）应当是一条直线（没有下垂）
      var tautPts=scanDraw(drawRope,function(){return {e0:{x:300,y:300},e1:{x:500,y:300},len:200,anc:[null,null]};},2);
      var tautBelow=tautPts.filter(function(p){return p[1]>chordMidY+6;}).length;
      // 铰链：销钉在 (400,400) ⇒ 圆面 ±4.6px 有墨、外圈 7.2px 有墨、>14px 无墨
      var hPts=scanDraw(drawHinge,function(){return {e0:{x:400,y:400},e1:{x:400,y:400},anc:[null,null]};},1);
      var core=hPts.filter(function(p){return Math.hypot(p[0]-400,p[1]-400)<=4.0;}).length;
      var ring=hPts.filter(function(p){var r=Math.hypot(p[0]-400,p[1]-400);return r>=6.2&&r<=8.2;}).length;
      var far=hPts.filter(function(p){return Math.hypot(p[0]-400,p[1]-400)>14;}).length;
      // 两条细臂（两锚点分开时）：左右各一条 ⇒ 空白象限（正上方 30px 处）必须没墨
      var armPts=scanDraw(drawHinge,function(){return {e0:{x:400,y:400},e1:{x:480,y:400},anc:[null,null]};},1);
      var armUp=armPts.filter(function(p){return Math.abs(p[0]-440)<=3&&p[1]<370;}).length;
      return {ropeN:ropePts.length,below:below,onChord:onChord,
              tautN:tautPts.length,tautBelow:tautBelow,
              hN:hPts.length,core:core,ring:ring,far:far,
              armN:armPts.length,armUp:armUp};}""")
    print("  %s" % j)
    s.chk("J1 松弛的轻绳画成**下垂弧**（中线下方出现墨迹）", j["below"] > 20, "下垂墨点=%d" % j["below"])
    s.chk("J2 绷直的轻绳画成**直线**（中线下方无墨迹）—— 负对照",
          j["tautBelow"] == 0 and j["tautN"] > 20,
          "绷直: 墨点=%d 下垂墨点=%d" % (j["tautN"], j["tautBelow"]))
    s.chk("J3 铰链画出**销钉**（实心圆面 + 7.2px 外圈，±14px 外无墨）",
          j["core"] >= 35 and j["ring"] >= 20 and j["far"] == 0,
          "core=%d ring=%d far=%d" % (j["core"], j["ring"], j["far"]))
    s.chk("J4 两锚点分开时画出**两条细臂**，且臂外的上方是空的（不是一团墨）",
          j["armN"] > j["hN"] and j["armUp"] == 0,
          "分开时墨点=%d（重合时=%d） 上方空白=%d" % (j["armN"], j["hN"], j["armUp"]))
    # 扫描把画布涂成了白底 + 覆盖了 transform —— 收工前把它恢复（调产品自己的 resize()，
    # 它会重新设 transform 并重算 W/H；下一帧 render() 就会正常重画）。
    pg.evaluate("()=>{cvx.setTransform(1,0,0,1,0,0);if(typeof resize==='function')resize();}")
    pg.wait_for_timeout(200)

    s.chk("Z 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
    s.skip_report()

def main(viewport=(1400, 900), html=None):
    with Suite(viewport=viewport, html=html or HTML) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        devices_group(s, pg)
        s.skip_report()
    return not s.failed


if __name__ == "__main__":
    ok = main()
    print("R101H_DEVICES_DIAG_OK: %s" % ok)
