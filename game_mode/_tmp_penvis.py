# -*- coding: utf-8 -*-
"""_tmp_penvis.py —— 【scratch，不入册】量「mv²/r 的渲染末态穿模量」。

## 为什么要这一支
`_gm_q_meteor.py` 的 M4 读的是**产品内部** `stats.maxPen` —— 那是
`shotVsBox()` 返回的 `C.pen`，即**检测瞬间、位置修正之前**的穿透量。
它混了两种完全不同的东西：
  (a) 位置修正「没修干净」造成的**真实可见穿模**（末态里表达式真的插进方块）；
  (b) 碰撞点**采样步长**造成的「一帧跨多少 px」——步长大 ⇒ 首帧检测时
      已经深入方块，但这在**末态里已被推出**，肉眼看不见。

v7i（需求⑪⑫）把推进量从「墨迹点」改成「轨道中心」后，碰撞点
= 中心 + Rk·(cos,sin)，多了一份**绕中心公转**的速度 ⇒ 采样步长变大 ⇒ (b) 项涨。
所以必须先分清到底是 (a) 还是 (b)。

## 量法（**纯外部复算**，不读产品任何 pen 字段）
rAF 采样器排在产品 `frame()` **之后** ⇒ 拿到的就是**这一帧渲染的末态**。
在探针里按 `shotVsBox` 的**同一套数学**独立复算碰撞点（墨迹点）到全场 W 方块的
最大穿透 `pen_vis`。`pen_vis` 才是「画面上看得见的穿模」。
同时打印产品口径 `stats.maxPen` 作对照 —— 两者之差就是 (b) 项。

用法：
  D:/python3.12.1/python.exe _tmp_penvis.py --tag CUR
  D:/python3.12.1/python.exe _tmp_penvis.py --tag V7H --url file:///.../_backups/index_20261009_v7h%2B_1fdfb11c_pre-orbitcenter.html
"""
import argparse
import pathlib
import sys

from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument("--tag", default="CUR")
ap.add_argument("--url", default=None)
ap.add_argument("--vw", type=int, default=1400)
ap.add_argument("--vh", type=int, default=900)
ap.add_argument("--settle", type=int, default=1500)
ap.add_argument("--dx", type=float, default=-130.0)
ap.add_argument("--dy", type=float, default=48.0)
ap.add_argument("--wait", type=int, default=6000)
ap.add_argument("--series", type=int, default=0, help=">0 时打印前 N 帧的逐帧序列")
ap.add_argument("--freeze-above", type=float, default=0.0,
                help=">0 时：末态 pen 首次超过它 ⇒ **冻结画面**（停在那一帧）")
ap.add_argument("--freeze-frame", type=int, default=0,
                help=">0 时：飞行第 N 帧 ⇒ 冻结画面")
ap.add_argument("--shot", default=None, help="冻结后截图存到该路径")
A = ap.parse_args()
URL = A.url or pathlib.Path("index.html").resolve().as_uri()

CAM_JS = """()=>{const g=window.__game;return (g&&g.CAM)?{m:g.CAM.mode}:null;}"""

GEOM_JS = """()=>{
  const g=window.__game; if(!g) return null;
  let B=null;
  for(let i=0;i<bodies.length;i++){const b=bodies[i];
    if(b&&!b.dead&&b._ammoMv2r&&b.orb){B=b;break;}}
  if(!B) return null;
  return {camx:g.CAM.x, rx:g.sl.rx, ry:g.sl.ry, R:(B.orb.R||120),
          bx:B.x, by:B.y, hw:B.hw, hh:B.hh, th:B.th,
          loadWhole:!!g.sl.loadWhole, loadB:(g.sl.loadB===B)};}"""

# ★★ 采样器：排在产品 frame() 之后 ⇒ 读到**本帧末态**。
#   逐帧独立复算 pen_vis（照抄 shotVsBox 的数学，纯读，不写产品任何字段）。
SAMPLER = """()=>{
  if(window.__PV)return 'already';
  window.__PV=[];
  const inkOf=(B)=>{
    const R=(B.orb&&B.orb.R)||120;
    const Rk=R*Math.max(B.orb?B.orb.k:0,0.001);
    const s=B.orb?(B.orb.spin||0):0;
    return {x:B.x+Rk*Math.cos(s), y:(B.y-R)+Rk*Math.sin(s), Rk:Rk};
  };
  const penOf=(B,ink,rad)=>{
    let best=0,bx=null,by=null,ins=false;
    for(let i=0;i<bodies.length;i++){
      const O=bodies[i];
      if(!O||O.dead||O===B||O.kind!=='W'||O._doomed)continue;
      const hw=(O.hw||30),hh=(O.hh||30),th=O.th||0;
      const cs=Math.cos(th),sn=Math.sin(th);
      const dx=ink.x-O.x, dy=ink.y-O.y;
      const lx=dx*cs+dy*sn, ly=-dx*sn+dy*cs;
      const qx=Math.max(-hw,Math.min(hw,lx)),qy=Math.max(-hh,Math.min(hh,ly));
      const ex=lx-qx,ey=ly-qy,d2=ex*ex+ey*ey;
      const inside=(d2<1e-9);
      const d=inside?0:Math.sqrt(d2);
      const pen=inside?rad:(d<rad?(rad-d):0);
      if(pen>best){best=pen;bx=Math.round(O.x);by=Math.round(O.y);ins=inside;}
    }
    return {pen:best,bx:bx,by:by,ins:ins};
  };
  const sample=()=>{
    try{
      const g=window.__game;
      if(g){
        let B=null;
        for(let i=0;i<bodies.length;i++){const b=bodies[i];
          if(b&&!b.dead&&b._ammoMv2r&&b.orb){B=b;break;}}
        let sh=null;
        for(let i=0;i<(g.shots||[]).length;i++){
          const P=g.shots[i];
          if(P&&P.mv2r&&P._wbody===B){sh=P;break;}
        }
        if(B&&sh&&B._shotBody){
          const rad=Math.max(16,Math.min(B.hw||40,B.hh||26));
          const ink=inkOf(B);
          const p=penOf(B,ink,rad);
          window.__PV.push({rad:+rad.toFixed(2), Rk:+ink.Rk.toFixed(2),
            ix:+ink.x.toFixed(1), iy:+ink.y.toFixed(1),
            pen:+p.pen.toFixed(2), pbx:p.bx, pby:p.by, ins:p.ins?1:0,
            bx:+B.x.toFixed(1), by:+B.y.toFixed(1),
            spin:+(B.orb.spin||0).toFixed(4),
            gx:+sh.gx.toFixed(1), gy:+sh.gy.toFixed(1),
            sp:+Math.hypot(sh.gvx,sh.gvy).toFixed(1),
            impacts:g.stats?g.stats.impacts:null,
            maxPen:g.stats?+(g.stats.maxPen||0).toFixed(2):null});
          /* ★冻结：把画面**停在当前这一帧**。
           * 产品 `frame()` 的结构是 `requestAnimationFrame(frame); …; render();`
           * ⇒ rAF 在本帧**开头**就排好了下一帧，而 render 在**末尾**。
           * 采样器排在 frame 之后运行，此时：
           *   · 覆写 `window.requestAnimationFrame` ⇒ 下一帧跑完之后不再排新帧；
           *   · 覆写 `window.render`（它是**全局函数声明**，L10331）⇒ 下一帧不重绘。
           * 两者叠加 ⇒ 画布上留下的正是**本帧**（含深穿透的那一帧）。 */
          if(!window.__FROZE){
            var _hit=(window.__PVTH>0 && p.pen>window.__PVTH);
            var _fn=(window.__PVFN>0 && window.__PV.length>=window.__PVFN);
            if(_hit||_fn){
              window.__FROZE=_hit?('pen@'+p.pen):('frame@'+window.__PV.length);
              try{ window.requestAnimationFrame=function(){return 0;}; }catch(e){}
              try{ window.render=function(){}; }catch(e){}
            }
          }
        }
      }
    }catch(e){ window.__PV.push({err:String(e)}); }
    requestAnimationFrame(sample);
  };
  requestAnimationFrame(sample);
  window.__PVW=1; return 'wrapped';
}"""


def main():
    lines = []

    def out(s):
        print(s)
        lines.append(s)

    def finish(code=0):
        pathlib.Path("_tmp_penvis_%s.txt" % A.tag).write_text(
            "\n".join(lines), encoding="utf-8")
        sys.exit(code)

    with sync_playwright() as pw:
        br = pw.chromium.launch()
        ctx = br.new_context(viewport={"width": A.vw, "height": A.vh},
                             device_scale_factor=1)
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
            out("[%s] VERDICT: PENVIS_INCONCLUSIVE" % A.tag)
            br.close()
            finish(0)

        g0 = pg.evaluate(GEOM_JS)
        if not g0:
            out("[%s] INCONCLUSIVE：找不到 mv²/r 弹药体" % A.tag)
            out("[%s] VERDICT: PENVIS_INCONCLUSIVE" % A.tag)
            br.close()
            finish(0)

        out("[%s] 弹药体 hw=%s hh=%s th=%s ｜ orb.R=%s ⇒ rad=wholeRad=%s"
            % (A.tag, g0.get("hw"), g0.get("hh"), g0.get("th"), g0.get("R"),
               max(16, min(g0.get("hw") or 40, g0.get("hh") or 26))))

        px, py = g0["bx"] - g0["camx"], g0["by"] - g0["R"]
        SX, SY = g0["rx"] - g0["camx"], g0["ry"]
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
            out("[%s] INCONCLUSIVE：弹药没被弹弓挂上" % A.tag)
            out("[%s] VERDICT: PENVIS_INCONCLUSIVE" % A.tag)
            pg.mouse.up()
            br.close()
            finish(0)
        out("[%s] 挂载成立" % A.tag)

        if pg.evaluate(SAMPLER) != "wrapped":
            out("[%s] INCONCLUSIVE：采样器没装上" % A.tag)
            out("[%s] VERDICT: PENVIS_INCONCLUSIVE" % A.tag)
            br.close()
            finish(0)

        tx, ty = SX + A.dx, SY + A.dy
        for i in range(1, 14):
            pg.mouse.move(SX + (tx - SX) * i / 13.0, SY + (ty - SY) * i / 13.0)
            pg.wait_for_timeout(16)
        pg.wait_for_timeout(120)
        pg.mouse.up()

        # 起飞点：清掉挂载期的记录，并装上冻结参数
        pg.wait_for_timeout(120)
        pg.evaluate("(o)=>{if(window.__PV)window.__PV.length=0;"
                    "window.__PVTH=o.th;window.__PVFN=o.fn;window.__FROZE=null;}",
                    {"th": A.freeze_above, "fn": A.freeze_frame})

        if A.freeze_above > 0 or A.freeze_frame > 0:
            t = 0
            while t < A.wait and not pg.evaluate("()=>window.__FROZE||null"):
                pg.wait_for_timeout(30)
                t += 30
            fz = pg.evaluate("()=>window.__FROZE||null")
            out("[%s] 冻结触发 = %s（等待 %d ms）" % (A.tag, fz, t))
            if A.shot:
                pg.wait_for_timeout(150)
                pg.screenshot(path=A.shot)
                out("[%s] 冻结帧截图 → %s" % (A.tag, A.shot))
        else:
            t = 0
            while t < A.wait:
                pg.wait_for_timeout(50)
                t += 50

        rec = [r for r in (pg.evaluate("()=>window.__PV||[]")) if "err" not in r]
        stat = pg.evaluate("""()=>{const g=window.__game;
            return {impacts:g.stats.impacts, maxPen:+(g.stats.maxPen||0).toFixed(2),
                    log:(g.stats.impLog||[]).map(e=>({pen:e.pen,bx:e.bx,by:e.by}))};}""")

        out("[%s] 飞行采样 %d 帧 ｜ 命中 %d 次" % (A.tag, len(rec), stat["impacts"]))
        if not rec:
            out("[%s] INCONCLUSIVE：飞行期一帧都没采到" % A.tag)
            out("[%s] VERDICT: PENVIS_INCONCLUSIVE" % A.tag)
            br.close()
            finish(0)

        pens = [r["pen"] for r in rec]
        n_gt8 = sum(1 for p in pens if p > 8.0)
        n_gt4 = sum(1 for p in pens if p > 4.0)
        n_gt1 = sum(1 for p in pens if p > 1.0)
        out("[%s] ★渲染末态 pen_vis：max=%.2f ｜ >8px 的帧 %d ｜ >4px %d ｜ >1px %d ｜ 帧数 %d"
            % (A.tag, max(pens), n_gt8, n_gt4, n_gt1, len(pens)))
        out("[%s] 产品口径 stats.maxPen = %s（检测瞬间、修正前）｜ 两者之差 = (b) 采样深度项"
            % (A.tag, stat["maxPen"]))
        out("[%s] 逐次命中的 pen（产品口径）= %s"
            % (A.tag, [e["pen"] for e in stat["log"]]))

        # 逐帧序列（只印 pen>1 的那些帧 + 上下文一行）
        deep = [(i, r) for i, r in enumerate(rec) if r["pen"] > 1.0]
        out("[%s] pen_vis>1px 的帧共 %d 个（前 40 个）：" % (A.tag, len(deep)))
        for i, r in deep[:40]:
            out("      f=%-4d pen=%-6s Rk=%-6s ink=(%s,%s) 撞块(%s,%s) ins=%s "
                "sp=%-7s spin=%s"
                % (i, r["pen"], r["Rk"], r["ix"], r["iy"], r["pbx"], r["pby"],
                   r["ins"], r["sp"], r["spin"]))

        if A.series:
            out("[%s] 前 %d 帧原始序列：" % (A.tag, A.series))
            for i, r in enumerate(rec[:A.series]):
                out("      f=%-4d pen=%-7s Rk=%-6s ink=(%s,%s) bx=%s by=%s spin=%s sp=%s"
                    % (i, r["pen"], r["Rk"], r["ix"], r["iy"], r["bx"], r["by"],
                       r["spin"], r["sp"]))

        ok = max(pens) <= 8.0
        out("[%s] errors = %s" % (A.tag, errs[:2] if errs else "无"))
        out("[%s] VERDICT: %s（末态穿模上限 8.0px）"
            % (A.tag, "PENVIS_OK" if ok else "PENVIS_BAD"))
        br.close()
        finish(0)


main()
