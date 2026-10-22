# -*- coding: utf-8 -*-
"""_diag_r121a.py —— R121：「小球运动时的**急刹**」的**修后守卫**（守物理，不守缺陷）

## 用户原话（授权本轮的修改方式）
R118：「看来这个圆突然急刹的原因不是滚动摩擦，这个bug还存在，你继续排查……**这个在大学模式中出现**」
R120：「弹跳本来就没有问题啊……有问题的不是那个小球运动时的**急刹**问题吗」
R121（授权改产品）：「我看到的现象是这样的，你就**按照真实世界的物理规律**来进行修改，符合真实
      物理现象就行，反正**真实世界肯定不是会突然急刹这样的事儿发生的**」

## 前身 = `_diag_r120d.py`（定位用；已留档，其 D2/D7/D7b 断言的是**修前**状态，不再作判据）
本文件是它的**极性翻转版**：`_diag_r120d.py` 把「纯滑动注入 + 保留 1/3 + 80ms 内刹完」当**期望**，
那些判据在 R121 修好之后必然红 —— 它们记录的是「缺陷在位」这个历史事实，不是回归。
★这条纪律值得复述：**断言「缺陷在位」的探针不许入册**；修好之后要做的是**重建判据**（本文件），
不是把它删掉（删掉 = 丢掉 A/B 证据）。

## R121 的两处产品改动（本文件守的就是这两条）
  A. 松手注入 `index.html:4758` 一带：原先**只写线速度** ⇒ 球**纯滑动**发射。改成同时注入
     与平动一致的滚动自旋 `ω = v/R`（R = `mb.circleRadius`）⇒ 松手即纯滚动、接触点滑移为 0。
  B. 圆的惯量 `index.html:9183`（创建分支内）：Matter 的 `Body._inertiaScale=4` 让
     `mb.inertia = 4×(½mR²) = 2mR²` ⇒ `λ'=I/(mR²)=2`（圆盘应为 0.5）。改成物理值 `½mR²`。
     「纯滑动→纯滚动」的收敛速度 `v_f = v₀/(1+λ')`：**λ'=2 ⇒ v₀/3（修前实测 33.5%）**；
     **λ'=0.5 ⇒ 2v₀/3（修后实测 67.3%）** —— S1 臂就是这条判据的活体检验。

## 对照臂（唯一变量写死 —— §47.11 纪律；★每臂的开关在 SETUP 里按臂写死，不靠产品现值）
  P1 真手势·大学：鼠标拖球→松手（产品真实路径）      → 期望 ωR/v≈1 且不减速
  P2 真手势·高中：同手势，唯一变量 = 模式             → 期望不减速（μ≡0）
  S1 合成·大学 ω=0     ：**唯一变量 = 自旋**（纯滑动发射）→ 期望保留 ≈2/3（=物理圆盘）
  S2 合成·大学 ω=v/R   ：补上纯滚动自旋                 → 期望保留 100%（对照 S1 的分离臂）
  S3 合成·高中 ω=0     ：唯一变量 = 模式                → 期望不减速
★S1 与 S2 构成**分离臂**：唯一差别只有自旋，保留率差 ~33 个百分点 ⇒ 证明「补自旋」真的起作用，
  而不是「恰好都不减速」。

## 仪器（★原子取数：v 与 ω 必须在**同一次调用**里读）
`__SPY` 包住 `Matter.Body.setVelocity` —— 产品写初速的那一次调用被连人带时刻记下来，
同时在**那一次调用内部**读 `b.angularVelocity`。
  ⚠ 已知滞后（R121 起）：产品现在**先写线速度、再写自旋**，而间谍只挂在 setVelocity 上
    ⇒ `wHere` 必然落后一拍（修后它恒读 0）。**所以 ω 一律取「注入后第一条子步」= `after[0].om`**，
    对真手势臂与合成臂都是同一个口径（合成臂 TRACE 里也是先 setVelocity 后 setAngularVelocity）。
    v 与注入时刻仍由间谍给（那两项不受影响）。
详细轨迹走页面内 `Matter.Events.on(engine,'afterUpdate')`（240 条/模拟秒），不走 Python 往返。

## 判据的「牙齿」在哪（改判据后必须造变异体证明还有牙）
  D1/D2/D6 由**产品那一行 setAngularVelocity** 驱动（删掉它 ⇒ 三条全红）；
  D7/D8 由**产品那一行 setInertia** 驱动（删掉它 ⇒ S1 退回 1/3、λ' 退回 2.0 ⇒ 两条全红）。
  实测（`_mut_r121.py`，见本轮日志）：M-A（去自旋）只红 D1/D2/D6/D7b；M-B（去惯量修）只红 D7/D8。

末行 `R121A_ALL_OK: <bool>`。
"""
import os
import sys

from playwright.sync_api import sync_playwright

import _diag_r120c as C

A = C.A                       # _diag_r118a（URL/视口/画球/取轨迹都在那边）
SETUP = C.SETUP.replace("PHYS_MODE='uni'", "PHYS_MODE=arg.mode||'uni'")
assert SETUP != C.SETUP, "模式补丁没打上"

# ---- 间谍：抓「产品写初速」那一次调用 + 该时刻的自旋（原子取数）----
SPY = r"""()=>{
  window.__SPY=[];
  window.__TUP=null;
  if(!window.__UP0){
    window.__UP0=1;
    // ★「哪一次 sv 才是松手注入」不能靠猜（产品每帧也在写速度）：
    //   记下 pointerup 的页面内时刻，注入 = 该时刻之前最后一次 sv。
    window.addEventListener('pointerup',function(){window.__TUP=performance.now();},true);
  }
  if(!window.__SV0){
    window.__SV0=Matter.Body.setVelocity;
    window.__SA0=Matter.Body.setAngularVelocity;
    Matter.Body.setVelocity=function(b,v){
      try{ if(b&&b.circleRadius&&v&&typeof v.x==='number'){
        window.__SPY.push({t:+performance.now().toFixed(1),tag:'sv',
          vx:+(v.x*60).toFixed(1),vy:+(v.y*60).toFixed(1),
          wHere:+((b.angularVelocity||0)*60).toFixed(3),R:+b.circleRadius.toFixed(2)});
      } }catch(e){}
      return window.__SV0.apply(this,arguments);
    };
    Matter.Body.setAngularVelocity=function(b,w){
      try{ if(b&&b.circleRadius){
        window.__SPY.push({t:+performance.now().toFixed(1),tag:'sa',
          w:+(w*60).toFixed(3),R:+b.circleRadius.toFixed(2)});
      } }catch(e){}
      return window.__SA0.apply(this,arguments);
    };
  }
  return {installed:true};
}"""

# ★几何自证：把场上每个 W 圆都报出来（不假设「最后一个 W 圆就是我画的球」——
#   R120D 第一版就栽在这上面：点一下画球得到 r=72.33 的默认大圆，而 KICK/TRACE 各自
#   挑到不同的体 ⇒ R 全错、抓球点落在墨迹之外 ⇒ 手势臂 v=0）
GEO = r"""()=>{
  var out=[];
  for(var i=0;i<bodies.length;i++){
    var b=bodies[i];
    if(b.kind!=='W')continue;
    out.push({i:i,wshape:b.wshape,rad:(b.rad==null?null:+b.rad),
      cr:(b.mb&&b.mb.circleRadius)?+b.mb.circleRadius.toFixed(2):null,
      x:(b.mb&&b.mb.position)?+b.mb.position.x.toFixed(1):null,
      y:(b.mb&&b.mb.position)?+b.mb.position.y.toFixed(1):null,
      fixed:!!b.fixed});
  }
  return {n:out.length,w:out};
}"""

TRACE = r"""(arg)=>{
  // ★选体口径：离 arg.near 最近的 W 圆（不是「最后一个」，那会挑到别的圆）
  var B=null,i,b,bd=1e9;
  for(i=0;i<bodies.length;i++){
    b=bodies[i];
    if(b.kind!=='W'||b.wshape!=='circle'||!b.mb||!b.mb.circleRadius)continue;
    var dd=Math.hypot(b.mb.position.x-arg.near.x,b.mb.position.y-arg.near.y);
    if(dd<bd){bd=dd;B=b;}
  }
  if(!B)return {err:'no-ball'};
  var mb=B.mb;
  if(arg.force){
    // ★睡着的体 Matter 直接跳过积分（Engine._bodiesUpdate）⇒ 写了速度也不动。
    //   唤醒要放在写速度**之后**再确认一次，否则读数会全 0 而看不出是夹具的锅。
    Matter.Sleeping.set(mb,false);mb.sleepCounter=0;
    Matter.Body.setVelocity(mb,{x:(arg.force.vx||0)/60,y:(arg.force.vy||0)/60});
    Matter.Body.setAngularVelocity(mb,(arg.force.om||0)/60);
    Matter.Sleeping.set(mb,false);mb.sleepCounter=0;
    var w0a=mb;
    requestAnimationFrame(function(){
      if(w0a&&w0a.isSleeping){
        Matter.Sleeping.set(w0a,false);w0a.sleepCounter=0;
        Matter.Body.setVelocity(w0a,{x:(arg.force.vx||0)/60,y:(arg.force.vy||0)/60});
        Matter.Body.setAngularVelocity(w0a,(arg.force.om||0)/60);
      }
    });
  }
  var R=mb.circleRadius||B.rad;
  window.__L.trace=true;
  window.__L.t0=performance.now();
  var t0=window.__L.t0;
  var v0=Math.hypot(mb.velocity.x,mb.velocity.y)*60, w0=(mb.angularVelocity||0)*60;
  var gen=++window.__L.SG;
  (function tick(){
    if(window.__L.SG!==gen)return;
    var m=B.mb;if(!m||m.dead)return;
    window.__L.frames.push({t:+(performance.now()-t0).toFixed(1),
      x:+m.position.x.toFixed(1),y:+m.position.y.toFixed(1),
      vx:+(m.velocity.x*60).toFixed(1),vy:+(m.velocity.y*60).toFixed(1),
      om:+((m.angularVelocity||0)*60).toFixed(3),sl:!!m.isSleeping});
    if(performance.now()-t0<(arg.ms||3000))requestAnimationFrame(tick);
  })();
  // ★R121-B 的直测：惯量本身（产物，不是「函数被调过」）。
  //   λ' = I/(mR²)：物理圆盘 0.5；未修时 Matter 的 _inertiaScale=4 给 2.0。
  //   ★原子取数：三个量在**同一次 evaluate 内**读完（R105⑫）。
  var _m=mb.mass,_I=mb.inertia,_lam=(_m&&R>0)?(_I/(_m*R*R)):null;
  return {t0:t0,R:+R.toFixed(2),v0:+v0.toFixed(1),w0:+w0.toFixed(3),
          m:+(+_m).toFixed(4),I:+(+_I).toFixed(2),
          lam:(_lam==null?null:+_lam.toFixed(4)),
          roll0:+(w0*R).toFixed(1),pos:[+mb.position.x.toFixed(1),+mb.position.y.toFixed(1)]};
}"""

READ = A.READ                 # READ/画球/取轨迹都在 _diag_r118a


ENV = {}          # R130：页面常量（GRAV / μ 默认）读进来，供判据派生期望值


def arm(pg, name, scn, mode, ball, force, gesture, ms=3000, quiet=False):
    pg.reload()
    pg.wait_for_timeout(900)
    pg.evaluate(SETUP, {"scn": scn, "mode": mode})
    x, cy = ball
    pg.evaluate(A.DRAW_BALL, {})
    # 画球：与 _diag_r118a 同一条路径（按下→拖 r→松开）。★只点一下会落一颗**默认大圆**
    pg.mouse.move(x, cy - 30)
    pg.mouse.down()
    pg.mouse.move(x, cy + 30, steps=6)
    pg.mouse.up()
    pg.wait_for_timeout(1300)
    d = pg.evaluate(A.DROP, {})
    if d.get("err"):
        print("  !! %s 没找到球：%s" % (name, d))
        return None
    geo = pg.evaluate(GEO, {})
    cs = [w for w in geo["w"] if w["wshape"] == "circle" and w["cr"]]
    if not quiet:
        print("   [几何] W 体 %d 个 / 其中圆 %d 个：%s"
              % (geo["n"], len(cs),
                 "; ".join("i%d r=%s @(%s,%s)" % (w["i"], w["cr"], w["x"], w["y"]) for w in cs)))
    if not cs:
        print("  !! %s 场上没有带半径的 W 圆" % name)
        return None
    near = min(cs, key=lambda w: (w["x"] - x) ** 2 + (w["y"] - (cy - 30)) ** 2)
    px, py = near["x"], near["y"] - 0.80 * near["cr"]     # 抓墨迹环（不是圆心）
    if gesture:
        # ★先装间谍、再开轨迹、最后才做手势 —— 中间不留采样空档
        pg.evaluate(SPY, {})
        st = pg.evaluate(TRACE, {"ms": ms, "near": {"x": near["x"], "y": near["y"]}})
        pg.mouse.move(px, py)
        pg.mouse.down()
        for k in range(1, 7):
            pg.mouse.move(px + 16 * k, py)
            pg.wait_for_timeout(12)
        pg.mouse.up()
        pg.wait_for_timeout(ms + 300)
        spy = pg.evaluate("()=>window.__SPY||[]")
        tup = pg.evaluate("()=>window.__TUP")
    else:
        f = dict(force or {})
        if f.get("roll") == "vR":
            f["om"] = (f.get("vx", 240)) / near["cr"]
        f.pop("roll", None)
        st = pg.evaluate(TRACE, {"ms": ms, "force": f, "near": {"x": near["x"], "y": near["y"]}})
        pg.wait_for_timeout(ms + 300)
        spy = []
    rd = pg.evaluate(READ)
    return {"st": st, "spy": spy, "rd": rd, "r": near["cr"], "drop": d, "geo": geo,
            "grab": [px, py], "near": near, "tup": (tup if gesture else None)}


def report(name, mode, a, note):
    if not a:
        return None
    st, spy = a["st"], a["spy"]
    R = st.get("R") or a["r"]
    L = a["rd"]["L"]
    sub = [s for s in L["sub"] if s.get("t") is not None]
    inj = None
    tup = a.get("tup")
    if spy:
        sv = [s for s in spy if s["tag"] == "sv"]
        if tup is not None:
            cand = [s for s in sv if s["t"] <= tup + 2]
            inj = cand[-1] if cand else (sv[0] if sv else None)
        else:
            inj = sv[-1] if sv else None
    # 注入时刻（相对 t0）
    # ★★2026-10-04 修 flaky（跑 6 次复现 1 次：D1 误读 ωR/v=0.000、D2 连带 slopes 为空）：
    #   根因：`t_inj` 原先只认 `sv`（`setVelocity`）的时刻，而**产品松手是先写线速度、再写自旋**
    #   —— SPY 一直把 `setAngularVelocity` 记成 `tag:'sa'`（见文件头「已知滞后」），
    #   但这里从没用过它。自旋写入一旦落到下一拍，`after[0]`（`t ≥ t_inj−2` 的第一条子步样本）
    #   就落在**自旋生效之前** ⇒ ω=0 ⇒ D1 假红；连带滑移永不收敛 ⇒ `t_conv=None`
    #   ⇒ `slopes` 空 ⇒ D2 假红（run 5 现场：`前后两段减速度 [] px/s²`）。
    #   ⇒ 注入**时刻**改取「`sv` 与紧随其后的 `sa` 两者中较晚的那个」；取值仍从 `sv` 取
    #     （`sa` 记录里没有 `vx`）。窗口 40ms 足够——产品这两句在同一帧内，且拖动过程中不写自旋。
    if inj is not None:
        t_inj = inj["t"] - st["t0"]
        v_inj, w_inj = inj["vx"], inj["wHere"]
        _sa = [s for s in spy if s["tag"] == "sa" and inj["t"] <= s["t"] <= inj["t"] + 40]
        if _sa:
            t_inj = _sa[0]["t"] - st["t0"]
    else:
        t_inj, v_inj, w_inj = 0.0, st["v0"], st["w0"]
    after = [s for s in sub if s["t"] >= t_inj - 2]
    # ★夹具自证：注入那一刻球若是**睡眠体**，Matter 跳过积分 ⇒ 整条轨迹全 0，
    #   那是夹具没造出状态，不是产品行为（§47.11）。这一臂结论作废、大声报出来。
    if after and after[0].get("sl"):
        print("\n== %s (%s) ==" % (name, mode))
        print("   注入：v=%.1f ω=%.3f（R=%.2f）" % (v_inj, w_inj, R))
        print("   ★该臂结论作废：注入时球是睡眠体（sl=1）⇒ Matter 不积分、轨迹全 0。"
              "这不是产品行为，是夹具没唤醒（不得据此判 PASS/FAIL）。")
        return {"invalid": True}
    # ★固定窗口径：峰值只取注入后 60ms 内（避免把后来撞墙的尖峰算进来）；
    #   稳态取 [注入+600ms, 注入+1200ms]（大学早已刹完、高中还没跑到墙）。
    peak = max((abs(s["vx"]) for s in after if s["t"] <= t_inj + 60), default=0)
    tail = [abs(s["vx"]) for s in after if t_inj + 600 <= s["t"] <= t_inj + 1200]
    steady = (sum(tail) / len(tail)) if tail else 0.0
    ratio = (steady / peak) if peak > 1 else 0.0
    # 减速到稳态的墙钟耗时：从**峰值时刻之后**开始扫
    t_brake = None
    i_pk = 0
    for k, s in enumerate(after):
        if abs(s["vx"]) >= peak - 1e-6:
            i_pk = k
            break
    for s in after[i_pk:]:
        if abs(s["vx"]) <= steady * 1.05:
            t_brake = s["t"] - t_inj
            break
    # ---- R121：注入后的**真**自旋与滑移 ----
    # ★ω 取**注入后第一条子步**，不取间谍的 wHere（文件头「已知滞后」：产品先写线速度再写自旋，
    #   间谍只挂在 setVelocity 上 ⇒ 它读到的必然是上一拍的自旋）。
    w_first = after[0]["om"] if after else 0.0
    v_first = after[0]["vx"] if after else 0.0
    roll_first = (w_first * R / v_first) if v_first else 0.0
    # 无滑移占比（「松手即纯滚动」的形态学判据）：只在**注入后 200ms 内 且 速度还没被墙/停打断**
    # 的样本上判 —— 窗口固定，不取「某一瞬间」，也不取 max/min（§43.5）。
    win = [s for s in after if s["t"] <= t_inj + 200 and abs(s["vx"]) > 0.5 * peak]
    ok_slip = [s for s in win if abs(s["vx"] - s["om"] * R) <= 0.05 * abs(s["vx"])]
    slip_share = (len(ok_slip) / len(win)) if win else 0.0
    # 稳态滚动条件
    last = after[-1] if after else {"vx": 0, "om": 0}
    roll_ratio = (w_inj * R / v_inj) if v_inj else 0.0
    print("\n== %s (%s) ==" % (name, mode))
    print("   抓点=(%.0f,%.0f)  取到的球 @(%s,%s)  R=%.2f"
          % (a["grab"][0], a["grab"][1], a["near"]["x"], a["near"]["y"], R))
    print("   注入：v=%8.1f px/s   ω=%7.3f rad/s   ωR=%8.1f  ⇒ ωR/v = %.3f %s"
          % (v_inj, w_inj, w_inj * R, roll_ratio,
             "（★纯滑动，无自旋）" if abs(roll_ratio) < 0.25 else "（带滚动自旋）"))
    print("   ★注入后第一条子步（**判据只看这一行**）：v=%.1f ω=%.3f ⇒ ωR/v=%.3f  %s"
          % (v_first, w_first, roll_first,
             "（松手即纯滚动）" if abs(roll_first - 1) <= 0.15 else
             ("（纯滑动发射）" if abs(roll_first) <= 0.15 else "（自旋与平动不匹配）")))
    print("   无滑移占比=%.0f%%（注入后 200ms 窗口内 |v−ωR|≤5%%·|v| 的样本，%d/%d）   "
          "惯量 λ'=I/(mR²)=%s（圆盘 0.5；未修 2.0）"
          % (slip_share * 100, len(ok_slip), len(win),
             ("%.3f" % st["lam"]) if st.get("lam") is not None else "—"))
    if spy:
        print("   [__SPY] 产品写速度共 %d 次（前 5 / 末 3）：%s"
              % (len(spy),
                 " ".join("%s(t+%.0f,v=%.0f)" % (s["tag"], s["t"] - st["t0"], s.get("vx") or 0)
                          for s in spy[:5])
                 + "   …   "
                 + " ".join("%s(t+%.0f,v=%.0f)" % (s["tag"], s["t"] - st["t0"], s.get("vx") or 0)
                            for s in spy[-3:])))
        if tup is not None:
            print("   [松手] pointerup @ t+%.0fms；判定的注入 = t+%.0fms（v=%.1f ω=%.3f）"
                  % (tup - st["t0"], t_inj, v_inj, w_inj))
    print("   [原始子步] 注入后前 12 条（t/vx/ω/sl）：")
    print("      " + "  ".join("t%.0f:%.0f/%.2f/%d" % (s["t"], s["vx"], s["om"], 1 if s.get("sl") else 0)
                               for s in after[:12]))
    seg = []
    for dt in (10, 25, 50, 100, 200, 500, 1000, 2000):
        hit = None
        for s in after:
            if hit is None or abs((s["t"] - t_inj) - dt) < abs((hit["t"] - t_inj) - dt):
                hit = s
        if hit is not None and abs((hit["t"] - t_inj) - dt) <= max(12.0, dt * 0.25):
            seg.append("+%dms=%.0f" % (dt, hit["vx"]))
    print("   轨迹 vx：%s" % "  ".join(seg))
    # ---------------- R130：滚阻时代的**减速形态学** ----------------
    # 旧口径「保留率 = 稳态窗均值 / 峰值」在 R130 之后**不再**判别「急刹」：滚阻让球本来就该
    # 一路减到停（这正是用户要的：「圆在地面上的停止不应该是一种加速度恒定的运动吗」）。
    # 新口径区分的是**形态**（§43.5 判据形态学：判末态/过程形态，不判某个时刻的读数）：
    #   · 急刹（R121 修前的 bug）：~80ms 内的陡降 + 之后的长平台 ⇒ 前后段斜率比 ≪ 1
    #   · 匀减速（滚阻）：全程斜率恒定 = μ_r·g，直到停
    t_stop = None
    for s in after:
        if abs(s["t"] - t_inj) > 1 and abs(s["vx"]) < 8:
            t_stop = s["t"] - t_inj
            break
    # 滑移收敛时刻 = 第一条「|v−ωR| ≤ 5%·|v| 且还在动」⇒ **纯滑动发射的物理收敛值**在这里量
    # （旧判据在 600~1200ms 那个固定窗里量，R130 之后那一段已经全是滚阻的减速段了 ⇒ 必然读小）
    t_conv, v_conv = None, None
    for s in after:
        if abs(s["vx"]) > 1 and abs(s["vx"] - s["om"] * R) <= 0.05 * abs(s["vx"]):
            t_conv, v_conv = s["t"] - t_inj, abs(s["vx"])
            break
    slopes = []
    if t_stop is not None and t_conv is not None and (t_stop - t_conv) > 100:
        mid = (t_conv + t_stop) / 2.0
        for lo, hi in ((t_conv, mid), (mid, t_stop)):
            w = [(s["t"] - t_inj, abs(s["vx"])) for s in after if lo <= s["t"] - t_inj <= hi]
            if len(w) >= 3:
                n = len(w)
                tb = sum(p[0] for p in w) / n
                vb = sum(p[1] for p in w) / n
                sxy = sum((p[0] - tb) * (p[1] - vb) for p in w)
                sxx = sum((p[0] - tb) ** 2 for p in w)
                if sxx > 1e-9:
                    slopes.append(-sxy / sxx * 1000.0)      # px/s²（t 单位 ms）
    conv_ratio = (v_conv / peak) if (v_conv is not None and peak > 1) else None
    if slopes:
        print("   [R130 形态] 停止时刻 t_stop=%sms｜滑移收敛 t=%sms（v=%.1f，占峰值 %.1f%%）｜"
              "前后两段减速度=%s px/s²"
              % (("%.0f" % t_stop) if t_stop is not None else "—",
                 ("%.0f" % t_conv) if t_conv is not None else "—",
                 v_conv or 0, 100 * (conv_ratio or 0),
                 [round(x) for x in slopes]))
    print("   峰值=%.1f  稳态=%.1f  ⇒ 保留 %.1f%%   刹到稳态耗时≈%s ms   末态 vx=%.1f ω=%.2f"
          % (peak, steady, ratio * 100, ("%.0f" % t_brake) if t_brake is not None else "—",
             last["vx"], last["om"]))
    print("   (%s)" % note)
    return {"peak": peak, "steady": steady, "ratio": ratio, "t_brake": t_brake,
            "roll_ratio": roll_ratio, "v_inj": v_inj, "w_inj": w_inj, "R": R,
            "roll_first": roll_first, "v_first": v_first, "slip_share": slip_share,
            "lam": st.get("lam"), "I": st.get("I"), "m": st.get("m"),
            "t_stop": t_stop, "t_conv": t_conv, "v_conv": v_conv,
            "slopes": slopes, "conv_ratio": conv_ratio}


def main():
    res = {}
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": A.VW, "height": A.VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(A.URL)
        pg.wait_for_timeout(1000)
        # P1/P2 真手势
        res["P1"] = report("P1 真手势·大学", "uni",
                           arm(pg, "P1", "S1", "uni", (300, 690), None, True),
                           "产品真实路径：鼠标把球拖出去再松手")
        res["P2"] = report("P2 真手势·高中", "high",
                           arm(pg, "P2", "S1", "high", (300, 690), None, True),
                           "唯一变量=模式（高中 μ≡0）")
        # S1/S2/S3 合成
        res["S1"] = report("S1 合成·大学 ω=0", "uni",
                           arm(pg, "S1", "S1", "uni", (300, 690), {"vx": 240, "vy": 0, "om": 0}, False),
                           "唯一变量=自旋（ω=0 ⇒ 纯滑动发射）")
        res["S2"] = report("S2 合成·大学 ω=v/R", "uni",
                           arm(pg, "S2", "S1", "uni", (300, 690), {"vx": 240, "vy": 0, "roll": "vR"}, False),
                           "唯一变量=自旋（补上纯滚动自旋，ω 按**实测** R 算）")
        res["S3"] = report("S3 合成·高中 ω=0", "high",
                           arm(pg, "S3", "S1", "high", (300, 690), {"vx": 240, "vy": 0, "om": 0}, False),
                           "唯一变量=模式")
        # ★R130：μ_r 与 g 都从**页面常量**取（期望值不许手抄数字）
        #   ⚠ 必须在 `with sync_playwright()` **里面**读（放外面会撞 "Event loop is closed"）
        ENV.update(pg.evaluate(
            "()=>({g:GRAV,mu:(typeof PARAM_DEFS!=='undefined'&&PARAM_DEFS.wfrict)"
            "?PARAM_DEFS.wfrict.def:0.08})"))
        br.close()

    print("\n== 判据 ==")
    ok = True

    def chk(tag, cond, msg):
        nonlocal ok
        ok = ok and bool(cond)
        print("  [%s] %-4s %s" % ("OK" if cond else "FAIL", tag, msg))

    p1, p2, s1, s2, s3 = (res.get(k) for k in ("P1", "P2", "S1", "S2", "S3"))
    dead = [k for k, v in res.items() if v and v.get("invalid")]
    if dead:
        print("  !! 以下臂夹具失效、不作判据：%s" % ", ".join(sorted(dead)))
    if p1 and not p1.get("invalid"):
        chk("D1", 0.85 <= p1["roll_first"] <= 1.15,
            "★A 松手注入的是**滚动自旋**：ωR/v=%.3f（期望 1.000；修前 0.000）"
            % p1["roll_first"])
        # （μ_r 与 g 已在上面的 `with` 块里读进 ENV —— 期望值全部从页面常量派生）
        env = ENV
        a_roll = env["mu"] * env["g"]          # 解析减速度 μ_r·g（px/s²）
        print("\n  [环境] GRAV=%.0f  μ默认=%s ⇒ 解析减速度 μ_r·g=%.0f px/s²"
              % (env["g"], env["mu"], a_roll))
        def unif(r):
            """匀减速形态：前后两段减速度之比 ∈[0.7,1.4]（急刹形态这个比值 ≪0.5）"""
            sl = r.get("slopes") or []
            return (len(sl) >= 2 and min(sl) > 0 and 0.7 <= min(sl) / max(sl) <= 1.4)
        sl1 = [x for x in (p1.get("slopes") or [])]
        a1 = (sum(sl1) / len(sl1)) if sl1 else 0.0
        chk("D2", unif(p1) and 0.6 <= a1 / a_roll <= 1.6,
            "★真手势·大学：减速是**匀减速**（前后两段减速度 %s px/s²，比值 %.2f ∈[0.7,1.4]；"
            "均值 %.0f ≈ μ_r·g=%.0f，比值 %.2f ∈[0.6,1.6]）⇒ 不是「急刹后平台」"
            "（旧口径「保留≥95%%」在滚阻时代必然读小，已换成形态判据）"
            % ([round(x) for x in sl1], (min(sl1) / max(sl1)) if len(sl1) >= 2 else 0.0,
               a1, a_roll, a1 / a_roll if a_roll else 0))
        chk("D6", p1["slip_share"] >= 0.90,
            "★松手即纯滚动、无滑移：无滑移占比 %.0f%%（≥90；修前该窗口内读数≈0）"
            % (p1["slip_share"] * 100))
        chk("D8", (p1["lam"] is not None) and 0.45 <= p1["lam"] <= 0.60,
            "★B 圆惯量是**物理圆盘值**：λ'=I/(mR²)=%s（期望 0.5；修前 Matter 给 2.0）"
            % (("%.4f" % p1["lam"]) if p1["lam"] is not None else "—"))
    if p2 and not p2.get("invalid"):
        chk("D3", p2["ratio"] >= 0.90,
            "真手势·高中 保留 %.1f%%（≥90 ⇒ 高中不减速，解释「只在大学出现」）" % (p2["ratio"] * 100))
    if s2 and not s2.get("invalid"):
        sl2 = s2.get("slopes") or []
        a2 = (sum(sl2) / len(sl2)) if sl2 else 0.0
        t_pred = (s2["peak"] / a_roll * 1000.0) if a_roll else 0.0   # v₀/(μ_r·g)，ms
        t_got = s2.get("t_stop")
        chk("D4", unif(s2) and 0.6 <= a2 / a_roll <= 1.6
            and t_got is not None and 0.8 <= t_got / t_pred <= 1.3,
            "合成·大学 ω=v/R（松手即纯滚动）：匀减速 %s px/s²（比值 %.2f∈[0.7,1.4]）、"
            "均值/μ_r·g=%.2f∈[0.6,1.6]；停止时刻 %.0fms ≈ 解析 v₀/(μ_r·g)=%.0fms（比值 %.2f∈[0.8,1.3]）"
            "（旧期望「保留≥95%%」= 无滚阻时代的行为，已作废）"
            % ([round(x) for x in sl2], (min(sl2) / max(sl2)) if len(sl2) >= 2 else 0.0,
               a2 / a_roll if a_roll else 0,
               t_got if t_got is not None else -1, t_pred,
               (t_got / t_pred) if (t_got and t_pred) else 0))
    if s3 and not s3.get("invalid"):
        chk("D5", s3["ratio"] >= 0.90, "合成·高中 保留 %.1f%%" % (s3["ratio"] * 100))
    if s1 and not s1.get("invalid"):
        # ★R130：量点从「600~1200ms 固定窗」换成**滑移收敛那一刻**（物理主张一字未改：
        #   纯滑动发射的收敛值 = 2v₀/3，只由 λ'=1/2 决定）。旧窗在滚阻时代落在**滚阻减速段**，
        #   读到的是「又减了 600ms 之后」的值 ⇒ 必然远小于 2/3，与「收敛值物理不物理」无关。
        chk("D7", s1["conv_ratio"] is not None and 0.60 <= s1["conv_ratio"] <= 0.75,
            "★B 纯滑动发射的收敛值是**物理的 2/3**：滑移收敛那一刻 v/峰值=%.3f"
            "（期望 0.667=v₀/1.5；修前 0.333=v₀/3）｜收敛于 t=%sms（解析 v₀/(3μ_r·g)=%.0fms）"
            % (s1["conv_ratio"] if s1["conv_ratio"] is not None else -1,
               ("%.0f" % s1["t_conv"]) if s1.get("t_conv") is not None else "—",
               (s1["peak"] / (3 * a_roll) * 1000.0) if a_roll else 0))
        if p1 and not p1.get("invalid"):
            sep = abs((p1.get("conv_ratio") or 0) - (s1.get("conv_ratio") or 0))
            chk("D7b", sep >= 0.25,
                "★分离臂：补自旋（收敛值 %.3f）vs 纯滑动（收敛值 %.3f）差 %.1f 个百分点"
                "（≥25 ⇒ 补自旋真的起作用，不是「恰好都不减速」）"
                % (p1.get("conv_ratio") or 0, s1.get("conv_ratio") or 0, sep * 100))
    print("\n== 页面异常 ==")
    print(errs[:5] if errs else "无")
    print("\nR121A_ALL_OK: %s" % (ok and not errs))
    return 0


if __name__ == "__main__":
    sys.exit(main())
