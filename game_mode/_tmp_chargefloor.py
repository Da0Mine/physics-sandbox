# -*- coding: utf-8 -*-
"""_tmp_chargefloor.py —— scratch 实证（**不入册**）：需求⑪ 「蓄力时到发射后，
发射体不受地面边界（`walls()`）的影响」。

用户原话（2026-10-09）：
    「把发射体发射出去后，**由于过大**，松手的时候可能这个**有一部分在地面以下**，
      所以新建一个需求，在发射体**发射蓄力时和发射中**，发射体**不受弹弓左边的地面
      边界的影响**，指的时间段只是**蓄力时到发射后**。」

## 为什么必须拿 `walls()` 的调用数当尺子

源码口径（先量后判，不是推理）：
  · `stepPhysics` 末尾 L6482 调 `walls(B)`；`walls()` 的地面夹子 L6681
    `if(cyp+hh>groundY){ …; cyp=groundY-hh; B.x=cxp-ox; B.y=cyp-oy; }`
    ★对 **orb 体**（mv²/r）`cyp` 取的是**墨迹点**（`ox=B.orb.gx-B.x`，L6655）⇒ 被钳的是
      表达式那一点，还会先走 `shatterIfFast(|vy|)`（≥`SHATTER_SPEED`=1100 就散架）。
  · △★**末态看不出来**：蓄力期位置由 `gameTick` 的挂载支路每帧**重写**
    （`_w.x=_pcx; _w.y=_pcy+_R`，L18594），它跑在 `stepPhysics` **之后**
    ⇒ 就算 `walls()` 钳了，下一句又被指针值覆盖 ⇒ **末态"跟手"这件事在两代都成立**，
      拿它当判据 = 重言式。⇒ 唯一能分辨的观测量是「`walls()` 到底有没有被调用于这颗体」。
  · 两条守卫（源码级）：
      蓄力期 —— `grab.kind==='body' && grab.obj===B` ⇒ L6449 `continue`；
      飞行期 —— `B._shotBody && B._shotBody.mv2r` ⇒ L6447 `continue`。
    两者都在 L6482 之前 ⇒ 该体**根本走不到** `walls()`。

## 四臂（每条都给绝对量）

  A **产品实测**：蓄力窗口 + 飞行窗口内，`walls()` 对该 mv²/r 体的调用数 = **0**。
  B **仪器/材料对照**：手动 `window.walls(B)` 一次（**先快照、跑完立刻还原**，零副作用）
    ⇒ 必须出现 `mv2r:true` 的记录，且 `dy < 0`（真把它从地面以下钳回来）
    ⇒ 证明「这个函数对这颗体是有作用的」且「wrapper 看得见」。
    ★这条是 A 的**灵敏度证明**：没有它，"调用数=0"可能只是仪器瞎了。
  C **实质**：蓄力窗口内末态出现 `ink.y + hh − groundY > 30px`（表达式真有 30px 以上
    在地面以下），且这些帧 `walls` 调用数仍为 0 ⇒ 例外是**实质的**，不是"本来就没越界"。
  D **飞行期体还活着**：飞行窗口内该体始终 `bodies.indexOf(B) >= 0`（没被摘出）。

## 口径（与产品同源，写在探针里独立复算，不读产品任何 pen/判据字段）
  hh  = `B.hh`（该体 35.25）          ｜ 中心 = `(B.x, B.y − R)`（`orbGeom`）
  ink = `(orb.gx, orb.gy)`（`tickOrbs` 写） ｜ groundY 由 `window.groundY` 读
  would = `ink.y + hh − groundY`   —— ★与 `walls()` 的地面判据逐字同式

用法：
  D:/python3.12.1/python.exe _tmp_chargefloor.py --tag CFLOOR --shot _tmp_chargefloor_shot
"""
import argparse
import pathlib
import sys

from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument("--tag", default="CFLOOR")
ap.add_argument("--url", default=None)
ap.add_argument("--vw", type=int, default=1400)
ap.add_argument("--vh", type=int, default=900)
ap.add_argument("--settle", type=int, default=1500)
ap.add_argument("--lowdx", type=float, default=-160.0, help="拉点相对锚点的屏幕 dx（<0 往左）")
ap.add_argument("--lowdy", type=float, default=260.0,
                help="拉点相对锚点的屏幕 dy（+y 向下）。260 ⇒ 拉点 100px 在地面线以下，"
                     "且墨迹点绕它转 ±Rk(120) ⇒ 任一瞬时 `ink.y+hh-groundY` 都 >30px "
                     "（否则 B 臂会在「墨迹恰在地面上方」的相位上采样 ⇒ 假红）")
ap.add_argument("--holdms", type=int, default=900, help="蓄力观察窗口（ms）")
ap.add_argument("--flyms", type=int, default=2600, help="飞行观察窗口（ms）")
ap.add_argument("--below-min", type=float, default=30.0,
                help="C 臂：末态「表达式最低点在地面以下」的最小越界量（px）")
ap.add_argument("--shot", default=None, help="蓄力期截图（存 <文件路径>.png）")
ap.add_argument("--clip", type=int, default=0,
                help=">0 ⇒ 额外存一张以**拉点为心**的裁剪截图（边长 = 该值）。★圆心的位置在蓄力期"
                     "是静止的，而表达式恒在「圆心 ±Rk」的圆上 ⇒ 这个框一定框得住它")
A = ap.parse_args()
URL = A.url or pathlib.Path("index.html").resolve().as_uri()

CAM_JS = "()=>{const g=window.__game;return (g&&g.CAM)?{m:g.CAM.mode}:null;}"

GEOM_JS = """()=>{
  const g=window.__game; if(!g) return null;
  let B=null;
  for(let i=0;i<bodies.length;i++){const b=bodies[i];
    if(b&&!b.dead&&b._ammoMv2r&&b.orb){B=b;break;}}
  if(!B) return null;
  return {camx:g.CAM.x, rx:g.sl.rx, ry:g.sl.ry, R:(B.orb.R||120),
          bx:B.x, by:B.y, hh:(B.hh||0), hw:(B.hw||0), k:(B.orb.k||0),
          groundY:window.groundY, wallType:(typeof window.walls),
          loadWhole:!!g.sl.loadWhole, loadB:(g.sl.loadB===B)};}"""

# ★★仪器：包一层 `walls()`（产品在 L6482 用**裸标识符**调用全局 `walls` ⇒ 换 `window.walls`
#   就会被调到）。**纯计数 + 只读快照**：原函数照常执行，绝不改产品任何语义。
#   记录条件：这颗体是 mv²/r ／ 原函数真的写了 x/y ／ 地面判据成立（would>0）。
INSTR = """()=>{
  if(window.__CFW)return 'already';
  const orig=window.walls;
  if(typeof orig!=='function')return 'no-walls';
  window.__CF={n:0,calls:[],pulled:[],manual:false,phase:'idle'};
  window.walls=function(B){
    try{
      window.__CF.n++;
      if(B){
        const sc=B.sc||1, hh=(B.hh||18)*sc;
        const hasOrb=!!(B.orb&&B.orb.k>=0.02&&B.orb.gx!=null);
        const x0=B.x, y0=B.y;
        const cyp0=B.y+(hasOrb?(B.orb.gy-B.y):0);
        const isMv2r=!!B._ammoMv2r, isShot=!!B._shotBody;
        const would=(cyp0+hh)-window.groundY;
        const r=orig(B);
        const dx=B.x-x0, dy=B.y-y0;
        if(isMv2r||(Math.abs(dx)+Math.abs(dy)>0.01)||would>0){
          window.__CF.calls.push({t:Math.round(performance.now()),ph:window.__CF.phase,
            man:!!window.__CF.manual,kind:(B.kind||null),mv2r:isMv2r,shot:isShot,orb:hasOrb,
            hh:+hh.toFixed(2),would:+would.toFixed(2),
            dx:+dx.toFixed(3),dy:+dy.toFixed(3)});
        }
        return r;
      }
      return orig(B);
    }catch(e){ try{window.__CF.err=String(e);}catch(_){}
      try{return orig(B);}catch(_){return undefined;} }
  };
  window.__CFW=1;
  return 'wrapped';
}"""

# ★★逐帧采样器（**纯读**）：rAF 自循环，排在产品 `frame()` 之后 ⇒ 读到的就是**末态**。
SAMPLER = """()=>{
  if(window.__SM)return 'already';
  window.__SM=[];
  let prevT=0;
  const sample=()=>{
    try{
      const t=(window.performance&&performance.now)?performance.now():Date.now();
      let B=null;
      for(let i=0;i<bodies.length;i++){const b=bodies[i];
        if(b&&!b.dead&&b._ammoMv2r&&b.orb){B=b;break;}}
      if(B||prevT){
        const gy=(B&&B.orb&&B.orb.gy!=null)?B.orb.gy:null;
        const hh=B?(B.hh||0):null;
        const R=(B&&B.orb&&B.orb.R)||120;
        const k=B&&B.orb?(B.orb.k||0):0;
        window.__SM.push({t:Math.round(t),dt:prevT?Math.round(t-prevT):0,
          ph:(window.__CF?window.__CF.phase:'?'),
          bx:B?+B.x.toFixed(1):null, by:B?+B.y.toFixed(1):null,
          cy:B?+(B.y-R).toFixed(1):null,
          gx:B&&B.orb?+B.orb.gx.toFixed(1):null, gy:(gy==null?null:+gy.toFixed(1)),
          spin:B&&B.orb?+(B.orb.spin||0).toFixed(4):null, k:+k.toFixed(4),
          Rk:B&&B.orb?+(B.orb.R*Math.max(B.orb.k,0.001)).toFixed(2):null,
          below:(gy==null||hh==null)?null:+((gy+hh)-window.groundY).toFixed(2),
          inB:(B?bodies.indexOf(B):-2), shot:B?!!B._shotBody:false,
          nBodies:bodies.length,
          nShots:(window.__game&&window.__game.shots)?window.__game.shots.length:-1});
      }
      prevT=t;
    }catch(e){ window.__SM.push({err:String(e)}); }
    requestAnimationFrame(sample);
  };
  requestAnimationFrame(sample);
  return 'wrapped';
}"""

PULL_JS = """()=>{ const g=window.__game; if(!g)return null;
  return {pull:+(g.sl.pull||0).toFixed(1), pdx:+(g.sl.pdx||0).toFixed(1),
          pdy:+(g.sl.pdy||0).toFixed(1)}; }"""

# ★B 臂：手动把 `walls()` 作用到这颗体上 —— **先快照、跑完立刻逐字段还原**（零副作用）。
MANUAL_JS = """()=>{
  let B=null;
  for(let i=0;i<bodies.length;i++){const b=bodies[i];
    if(b&&!b.dead&&b._ammoMv2r&&b.orb){B=b;break;}}
  if(!B)return {err:'no-body'};
  const sc=B.sc||1, hh=(B.hh||18)*sc;
  const sx=B.x, sy=B.y, sgx=B.orb.gx, sgy=B.orb.gy, ssp=B.orb.spin;
  const would=((B.y+(B.orb.gy-B.y))+hh)-window.groundY;
  const n0=window.__CF.n;
  window.__CF.manual=true;
  window.walls(B);
  window.__CF.manual=false;
  const res={would:+would.toFixed(2), y0:+sy.toFixed(2), y1:+B.y.toFixed(2),
             dy:+(B.y-sy).toFixed(2), dx:+(B.x-sx).toFixed(2),
             callsAdded:window.__CF.n-n0};
  B.x=sx; B.y=sy; B.orb.gx=sgx; B.orb.gy=sgy; B.orb.spin=ssp;
  return res;
}"""


def main():
    lines = []
    FAIL = []
    log = pathlib.Path("_tmp_chargefloor_%s.txt" % A.tag)

    def out(s):
        print(s)
        lines.append(s)

    def finish(code=0):
        log.write_text("\n".join(lines), encoding="utf-8")
        sys.exit(code)

    def check(tag, ok, msg):
        out("[%s]   %s %s : %s" % (A.tag, "OK  " if ok else "FAIL", tag, msg))
        if not ok:
            FAIL.append(tag)

    with sync_playwright() as pw:
        br = pw.chromium.launch()
        ctx = br.new_context(viewport={"width": A.vw, "height": A.vh}, device_scale_factor=1)
        ctx.add_init_script("try{localStorage['sandbox_ui_mode']='desktop';}catch(e){}")
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))

        pg.goto(URL)
        pg.wait_for_timeout(A.settle)
        if pg.evaluate("()=>document.body.classList.contains('touch-panel-folded')"):
            pg.evaluate("()=>document.body.classList.remove('touch-panel-folded')")
            pg.wait_for_timeout(420)
        t = 0
        while t < 15000 and (pg.evaluate(CAM_JS) or {}).get("m") != "play":
            pg.wait_for_timeout(150)
            t += 150
        if (pg.evaluate(CAM_JS) or {}).get("m") != "play":
            out("[%s] INCONCLUSIVE：开场视角没回到 play" % A.tag)
            out("[%s] VERDICT: CFLOOR_BAD" % A.tag)
            br.close()
            finish(0)

        g0 = pg.evaluate(GEOM_JS)
        if not g0:
            out("[%s] INCONCLUSIVE：找不到 mv²/r 弹药体" % A.tag)
            out("[%s] VERDICT: CFLOOR_BAD" % A.tag)
            br.close()
            finish(0)

        out("[%s] 环境：groundY=%s ｜ viewport=%dx%d ｜ R=%s ｜ 体 hw/hh=%s/%s"
            % (A.tag, g0.get("groundY"), A.vw, A.vh, g0.get("R"), g0.get("hw"), g0.get("hh")))
        out("[%s] 仪器：typeof window.walls = %s" % (A.tag, g0.get("wallType")))

        if pg.evaluate(INSTR) != "wrapped":
            out("[%s] INCONCLUSIVE：`walls` 不是全局函数，仪器挂不上" % A.tag)
            out("[%s] VERDICT: CFLOOR_BAD" % A.tag)
            br.close()
            finish(0)
        if pg.evaluate(SAMPLER) != "wrapped":
            out("[%s] INCONCLUSIVE：采样器没装上" % A.tag)
            out("[%s] VERDICT: CFLOOR_BAD" % A.tag)
            br.close()
            finish(0)

        # ---- 挂上弹弓（同 `_gm_q_meteor.py` 的抓取口径：抓可见圆心 = 轨道中心）----
        px, py = g0["bx"] - g0["camx"], g0["by"] - g0["R"]
        SX, SY = g0["rx"] - g0["camx"], g0["ry"]
        out("[%s] 抓取点(屏幕)=(%.1f,%.1f) ｜ 弹弓锚点(屏幕)=(%.1f,%.1f)"
            % (A.tag, px, py, SX, SY))
        pg.evaluate("()=>{if(window.__CF)window.__CF.phase='mount';}")
        pg.mouse.move(px, py)
        pg.wait_for_timeout(60)
        pg.mouse.down()
        pg.wait_for_timeout(80)
        for i in range(1, 21):
            pg.mouse.move(px + (SX - px) * i / 20.0, py + (SY - py) * i / 20.0)
            pg.wait_for_timeout(16)
        pg.wait_for_timeout(300)
        st = pg.evaluate(GEOM_JS)
        if not (st["loadWhole"] and st["loadB"]):
            pg.mouse.move(SX, SY + 6)
            pg.wait_for_timeout(300)
            st = pg.evaluate(GEOM_JS)
        if not (st["loadWhole"] and st["loadB"]):
            out("[%s] INCONCLUSIVE：弹药没被弹弓挂上（loadWhole=%s loadB=%s）"
                % (A.tag, st["loadWhole"], st["loadB"]))
            out("[%s] VERDICT: CFLOOR_BAD" % A.tag)
            pg.mouse.up()
            br.close()
            finish(0)
        out("[%s] 挂载成立（loadWhole=%s loadB=%s）" % (A.tag, st["loadWhole"], st["loadB"]))

        # ---- 蓄力：把拉点拖到**地面线以下** ----
        pg.evaluate("()=>{window.__CF.phase='charge'; if(window.__SM)window.__SM.length=0;}")
        tx, ty = SX + A.lowdx, SY + A.lowdy
        for i in range(1, 15):
            pg.mouse.move(SX + (tx - SX) * i / 14.0, SY + (ty - SY) * i / 14.0)
            pg.wait_for_timeout(16)
        pg.wait_for_timeout(A.holdms)
        pl = pg.evaluate(PULL_JS) or {}
        out("[%s] 蓄力拉点(屏幕)=(%.1f,%.1f)（相对锚点 dx=%.0f dy=%.0f）｜ sl.pull=%s pdx=%s pdy=%s"
            % (A.tag, tx, ty, A.lowdx, A.lowdy, pl.get("pull"), pl.get("pdx"), pl.get("pdy")))

        # ---- B 臂：手动对照（零副作用）----
        #   ★尺子坑（本探针首跑踩到）：墨迹点绕中心转 ±Rk ⇒ `ink.y+hh−groundY` 在同一个
        #     蓄力窗口里是**振荡**的（本例 [−16.45, +223.20]）。单点采样可能正巧落在
        #     "墨迹在地面线上方"的相位 ⇒ `walls()` 当然不动它 ⇒ **假红**。
        #     修法：**等一个地面判据确实成立的相位**再量（不放宽阈值、不改成重言式）。
        man = None
        for _ in range(14):
            cur = pg.evaluate(MANUAL_JS) or {}
            if man is None or (cur.get("would") or -1e9) > (man.get("would") or -1e9):
                man = cur
            if (cur.get("would") or 0) > 20.0:
                break
            pg.wait_for_timeout(40)
        out("[%s] ★B 臂 手动 walls(B)：would=%s ｜ y %.2f → %.2f ｜ dy=%s dx=%s ｜ 新增记录 %s 条"
            % (A.tag, man.get("would"), man.get("y0"), man.get("y1"),
               man.get("dy"), man.get("dx"), man.get("callsAdded")))

        if A.shot:
            pg.screenshot(path=A.shot + ".png")
            out("[%s] 蓄力期截图 → %s.png" % (A.tag, A.shot))
        if A.clip > 0:
            hs = A.clip // 2
            cx = max(hs, min(A.vw - hs, tx))
            cyc = max(hs, min(A.vh - hs, ty))
            box = {"x": cx - hs, "y": cyc - hs, "width": A.clip, "height": A.clip}
            pg.screenshot(path=(A.shot or "_tmp_chargefloor_shot") + "_clip.png", clip=box)
            out("[%s] 裁剪截图（以拉点为心 %dpx）框=%s → %s_clip.png"
                % (A.tag, A.clip, box, A.shot or "_tmp_chargefloor_shot"))

        # ---- 松手 → 飞行 ----
        pg.mouse.up()
        pg.evaluate("()=>{window.__CF.phase='fly';}")
        pg.wait_for_timeout(A.flyms)

        sm = pg.evaluate("()=>window.__SM||[]")
        cf = pg.evaluate("()=>window.__CF||{}")
        calls = cf.get("calls", []) or []

        chg = [r for r in sm if r.get("ph") == "charge" and r.get("err") is None]
        fly = [r for r in sm if r.get("ph") == "fly" and r.get("err") is None]
        cprod = [c for c in calls if not c.get("man")]
        cman = [c for c in calls if c.get("man")]

        out("[%s] 采样：蓄力 %d 帧 ｜ 飞行 %d 帧 ｜ walls 总调用 %d 次（产品 %d ／ 手动 %d）"
            % (A.tag, len(chg), len(fly), cf.get("n", -1), len(cprod), len(cman)))
        if cf.get("err"):
            out("[%s] ★仪器异常：%s" % (A.tag, cf.get("err")))

        # ---- A 臂：产品对这颗体的调用数 ----
        a_hits = [c for c in cprod if c.get("mv2r")]
        a_chg = [c for c in a_hits if c.get("ph") == "charge"]
        a_fly = [c for c in a_hits if c.get("ph") == "fly"]
        other = [c for c in cprod if not c.get("mv2r")]
        other_clamp = [c for c in other if (c.get("would") or 0) > 0 and abs(c.get("dy") or 0) > 0.01]
        out("[%s] A 臂读数：mv²/r 体被调用 蓄力 %d 次 ／ 飞行 %d 次（其余体 %d 次，其中真发生地面钳制 %d 次）"
            % (A.tag, len(a_chg), len(a_fly), len(other), len(other_clamp)))
        # ---- 全部保留记录（逐条打印，便于定位"哪一段窗口被调用了"）----
        out("[%s] 记录明细（保留 %d 条，最多列 24 条）：ph ｜ man ｜ mv2r ｜ shot ｜ would ｜ dx ｜ dy"
            % (A.tag, len(calls)))
        for c in calls[:24]:
            out("[%s]   %-6s man=%-5s mv2r=%-5s shot=%-5s would=%-8s dx=%-8s dy=%-8s"
                % (A.tag, c.get("ph"), c.get("man"), c.get("mv2r"), c.get("shot"),
                   c.get("would"), c.get("dx"), c.get("dy")))
        idle_hits = [c for c in a_hits if c.get("ph") not in ("charge", "fly")]
        if idle_hits:
            out("[%s] ★诊断：mv²/r 体在「蓄力之前」（ph=%s）被调用 %d 次 —— 见上方明细"
                % (A.tag, sorted(set(c.get("ph") for c in idle_hits)), len(idle_hits)))
        # ---- 蓄力期逐帧明细（隔步打，用来核对"表达式画在哪 / 圆心在哪"）----
        step = max(1, len(chg) // 8) if chg else 1
        out("[%s] 蓄力期逐帧（每 %d 帧一条）：" % (A.tag, step))
        for r in chg[::step][:10]:
            out("[%s]   chg t=%-7s bx=%-9s cy=%-9s ink=(%s, %s) spin=%-9s Rk=%-7s below=%-9s"
                % (A.tag, r.get("t"), r.get("bx"), r.get("cy"), r.get("gx"), r.get("gy"),
                   r.get("spin"), r.get("Rk"), r.get("below")))
        check("A1", len(a_chg) == 0,
              "蓄力期 `walls()` 对该 mv²/r 体调用 0 次（实测 %d；被 L6449 grab 守卫挡在 L6482 之前）"
              % len(a_chg))
        check("A2", len(a_fly) == 0,
              "飞行期 `walls()` 对该 mv²/r 体调用 0 次（实测 %d；被 L6447 _shotBody 守卫挡在 L6482 之前）"
              % len(a_fly))
        check("A3", cf.get("n", 0) > 0,
              "仪器活性：wrapper 被产品调用 %d 次（>0 ⇒ 计数真的在跑）" % cf.get("n", -1))

        # ---- B 臂：手动对照证明「这个函数对这颗体确实有钳制作用」----
        bdy = man.get("dy")
        check("B1", (man.get("callsAdded") or 0) >= 1,
              "手动 walls(B) 被 wrapper 记到（新增记录 %s 条）" % man.get("callsAdded"))
        check("B2", bdy is not None and bdy < -1.0,
              "★灵敏度：同一函数作用到同一颗体上，真的把它从地面以下钳回来 dy=%s px（would=%s）"
              % (bdy, man.get("would")))

        # ---- C 臂：蓄力期表达式真的在地面以下 ----
        below = [r["below"] for r in chg if r.get("below") is not None]
        mx = max(below) if below else None
        n_over = len([b for b in below if b > 0])
        out("[%s] C 臂读数：蓄力期末态 below=ink.y+hh−groundY ｜ 帧数 %d ｜ >0 的帧 %d ｜ 最大 %s px"
            % (A.tag, len(below), n_over, ("%.2f" % mx) if mx is not None else "None"))
        check("C1", mx is not None and mx > A.below_min,
              "★实质：蓄力期表达式最低点真的在地面以下 最大 %.2f px > %.1f" % (mx or -1e9, A.below_min))
        if chg:
            r0 = chg[len(chg) // 2]
            out("[%s]   样帧：中心=(%s,%s) ｜ ink=(%s,%s) ｜ spin=%s k=%s Rk=%s ｜ below=%s"
                % (A.tag, r0.get("bx"), r0.get("cy"), r0.get("gx"), r0.get("gy"),
                   r0.get("spin"), r0.get("k"), r0.get("Rk"), r0.get("below")))

        # ---- D 臂：飞行期体仍活着 ----
        idxs = [r.get("inB", -2) for r in fly]
        alive = [i for i in idxs if isinstance(i, int) and i >= 0]
        shotsseen = len(set(r.get("nShots") for r in fly))
        flybelow = [r["below"] for r in fly if r.get("below") is not None]
        out("[%s] D 臂读数：飞行 %d 帧 ｜ 体在 bodies 内的帧 %d ｜ shots 计数样 %d 种 ｜ 飞行期 below 极值 [%s, %s]"
            % (A.tag, len(fly), len(alive), shotsseen,
               ("%.2f" % min(flybelow)) if flybelow else "None",
               ("%.2f" % max(flybelow)) if flybelow else "None"))
        check("D1", len(fly) > 0 and len(alive) == len(fly),
              "飞行期该体始终留在 `bodies`（%d/%d 帧；被摘出 = v7h 那条 `shatterIfFast` 回归）"
              % (len(alive), len(fly)))

        # ---- 松手瞬间的过渡（诊断，不判）：飞行期"自身落地线" vs 松手时的中心高度 ----
        rad = min(g0.get("hw") or 0, g0.get("hh") or 0)
        lim = (g0.get("groundY") or 0) - rad - (g0.get("R") or 120)
        out("[%s] 飞行期自身落地线（中心）= groundY − rad(%.2f) − R(%.1f) = %.2f"
            % (A.tag, rad, g0.get("R") or 120, lim))
        for r in fly[:6]:
            out("[%s]   飞行首帧 cy=%-9s ｜ cy−limit=%-9s ｜ below=%-9s ｜ shot=%s"
                % (A.tag, r.get("cy"), (None if r.get("cy") is None else round(r["cy"] - lim, 2)),
                   r.get("below"), r.get("shot")))
        if chg:
            out("[%s]   松手前末帧 cy=%s ｜ cy−limit=%s"
                % (A.tag, chg[-1].get("cy"),
                   (None if chg[-1].get("cy") is None else round(chg[-1]["cy"] - lim, 2))))

        if errs:
            out("[%s] ★页面异常 %d 条：%s" % (A.tag, len(errs), errs[:2]))
        out("[%s] errors = %s" % (A.tag, ("无" if not errs else "见上")))
        out("[%s] VERDICT: %s" % (A.tag, "CFLOOR_OK" if not FAIL else "CFLOOR_BAD"))
        br.close()
    finish(0)


main()
