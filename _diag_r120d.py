# -*- coding: utf-8 -*-
# ★★ 2026-09-23 / R121：本文件已被 `_diag_r121a.py` **取代**（保留备查，**不入册**）。
#    它是 R120 的**定位仪器**，判据 D1/D2/D6/D7/D7b 断言的是**修前**状态
#    （「注入是纯滑动」「保留 1/3」「80ms 内刹完」「真手势 ≡ 合成纯滑动」）；
#    R121 按用户授权改了产品（松手补滚动自旋 + 圆惯量改回 ½mR²）之后，这五条**必然红**——
#    这正是「缺陷在位」这份历史记录的用途（A/B 证据），**不是回归**。
#    ⇒ 纪律：**断言「缺陷在位」的探针不许入册**；修好后要做的是重建判据（`_diag_r121a.py`），
#      不是删掉本文件（删掉 = 丢掉对照）。
#    本文件在 R121 的实测：改前 P1=33.5%/S1=33.7%，改后 P1=100.0%/S1=67.3%（日志 `_r121_pre.log`
#    / `_r121_post.log`）。
"""_diag_r120d.py —— R120：用户原话「小球运动时的**急刹**」定位仪器

## 用户原话（R118，唯一权威）
「看来这个圆突然急刹的原因不是滚动摩擦，这个bug还存在，你继续排查，看看是什么原因导致的，
  **这个在大学模式中出现**」
R120 用户再确认：「弹跳本来就没有问题啊……有问题的不是那个小球运动时的**急刹**问题吗」

⇒ 症状 = **球在运动中突然急刹**（不是撞墙、不是弹跳）。本文件就是要把它量成一条曲线。

## 假设（先写下来，才能被证伪）
产品 `index.html:4752-4760` 松手注入初速时，**只写线速度**：
    Matter.Body.setVelocity(B.mb,{x:B.vx/60,y:B.vy/60});      // ← 没有 setAngularVelocity
⇒ 球被甩出去时 **ω=0**（纯滑动），而地面 μ=0.08 立刻做「滑动→滚动」过渡。
过渡后的稳态速度 v_f = v₀/(1+I/(mR²))；Matter v0.20 的 `Body._inertiaScale=4`
（全文件唯一真源，grep 命中 1 处）⇒ I = 2mR² ⇒ **v_f = v₀/3** ⇒ 用户看到「急刹到三分之一」。
而高中模式 μ≡0（`wEffMu`：`PHYS_MODE==='high'?0:0.08`）⇒ 无过渡 ⇒ 不减速
⇒ 正好解释用户那句「**这个在大学模式中出现**」。

## 对照臂（把「唯一变量」写死，否则读数互相打架 —— §47.11 纪律）
  P1 真手势·大学：鼠标拖球→松手（产品真实路径），量注入瞬间的 v 与 ω
  P2 真手势·高中：同手势，唯一变量 = 模式       → 预期不刹
  S1 合成·大学 ω=0      ：唯一变量 = 自旋       → 预期刹到 1/3
  S2 合成·大学 ω=v/R    ：补上纯滚动自旋        → 预期不刹（这就是修法方向）
  S3 合成·高中 ω=0      ：唯一变量 = 模式       → 预期不刹

## 仪器（★原子取数：v 与 ω 必须在**同一次调用**里读）
`__SPY` 包住 `Matter.Body.setVelocity` —— 产品写初速的那一次调用被连人带时刻记下来，
同时在**那一次调用内部**读 `b.angularVelocity` ⇒ 「注入时到底有没有自旋」不可能被帧抖动骗过。
详细轨迹走页面内 `Matter.Events.on(engine,'afterUpdate')`（240 条/模拟秒），不走 Python 往返。

末行 `R120D_ALL_OK: <bool>`。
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
  return {t0:t0,R:+R.toFixed(2),v0:+v0.toFixed(1),w0:+w0.toFixed(3),
          roll0:+(w0*R).toFixed(1),pos:[+mb.position.x.toFixed(1),+mb.position.y.toFixed(1)]};
}"""

READ = A.READ                 # READ/画球/取轨迹都在 _diag_r118a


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
    if inj is not None:
        t_inj = inj["t"] - st["t0"]
        v_inj, w_inj = inj["vx"], inj["wHere"]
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
    # 稳态滚动条件
    last = after[-1] if after else {"vx": 0, "om": 0}
    roll_ratio = (w_inj * R / v_inj) if v_inj else 0.0
    print("\n== %s (%s) ==" % (name, mode))
    print("   抓点=(%.0f,%.0f)  取到的球 @(%s,%s)  R=%.2f"
          % (a["grab"][0], a["grab"][1], a["near"]["x"], a["near"]["y"], R))
    print("   注入：v=%8.1f px/s   ω=%7.3f rad/s   ωR=%8.1f  ⇒ ωR/v = %.3f %s"
          % (v_inj, w_inj, w_inj * R, roll_ratio,
             "（★纯滑动，无自旋）" if abs(roll_ratio) < 0.25 else "（带滚动自旋）"))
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
    print("   峰值=%.1f  稳态=%.1f  ⇒ 保留 %.1f%%   刹到稳态耗时≈%s ms   末态 vx=%.1f ω=%.2f"
          % (peak, steady, ratio * 100, ("%.0f" % t_brake) if t_brake is not None else "—",
             last["vx"], last["om"]))
    print("   (%s)" % note)
    return {"peak": peak, "steady": steady, "ratio": ratio, "t_brake": t_brake,
            "roll_ratio": roll_ratio, "v_inj": v_inj, "w_inj": w_inj, "R": R}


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
        chk("D1", p1["roll_ratio"] < 0.25,
            "真手势注入是「纯滑动」：ωR/v=%.3f（<0.25 ⇒ 产品只写了线速度）" % p1["roll_ratio"])
        chk("D2", 0.28 <= p1["ratio"] <= 0.40,
            "真手势·大学 保留 %.1f%%（预期 ≈33.3%%=1/3）" % (p1["ratio"] * 100))
        chk("D6", (p1["t_brake"] is not None) and p1["t_brake"] <= 150,
            "刹到稳态耗时 %.0fms（≤150 ⇒ 「急」字成立：肉眼是一瞬间）"
            % (p1["t_brake"] if p1["t_brake"] is not None else -1))
    if p2 and not p2.get("invalid"):
        chk("D3", p2["ratio"] >= 0.90,
            "真手势·高中 保留 %.1f%%（≥90 ⇒ 高中不减速，解释「只在大学出现」）" % (p2["ratio"] * 100))
    if s2 and not s2.get("invalid"):
        chk("D4", s2["ratio"] >= 0.95,
            "补上 ω=v/R 后 保留 %.1f%%（≥95 ⇒ 这就是修法方向）" % (s2["ratio"] * 100))
    if s3 and not s3.get("invalid"):
        chk("D5", s3["ratio"] >= 0.90, "合成·高中 保留 %.1f%%" % (s3["ratio"] * 100))
    if s1 and not s1.get("invalid"):
        chk("D7", 0.28 <= s1["ratio"] <= 0.40 and s1["t_brake"] is not None and s1["t_brake"] <= 150,
            "合成·大学 ω=0 保留 %.1f%%、耗时 %sms（与真手势同形态 ⇒ 机制同一）"
            % (s1["ratio"] * 100, ("%.0f" % s1["t_brake"]) if s1["t_brake"] is not None else "—"))
        if p1 and not p1.get("invalid"):
            chk("D7b", abs(s1["ratio"] - p1["ratio"]) <= 0.08,
                "真手势 vs 合成 保留率差 %.1f 个百分点（≤8 ⇒ 真手势 ≡ 合成滑动发射）"
                % (abs(s1["ratio"] - p1["ratio"]) * 100))
    print("\n== 页面异常 ==")
    print(errs[:5] if errs else "无")
    print("\nR120D_ALL_OK: %s" % (ok and not errs))
    return 0


if __name__ == "__main__":
    sys.exit(main())
