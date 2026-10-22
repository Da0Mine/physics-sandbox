# -*- coding: utf-8 -*-
"""R143-h2 验收：拖动**已锚定**的杆时，杆端不许与锚点分离（用户：「固定的点被拖脱钩了」）。

用户逐字（2026-10-15）：
> 「杆不是已经固定在球和地面了吗，不应该往那边拖不动吗，但是拖这个，它为了使它能拖动，
>  而将原本固定的点给拖钩了」

录屏 `rec_2026-10-15-07-50-45.json` 逐帧（墙 + 杆 + 球 + 地面，杆 `anc=[1,1]`）：
  静止 杆端↔球心 **0.00px** → 拖动中最大 **21.94px** → 松手后 **0.03px**。

根因（两处「为了让杆能拖得动」的让路，都要改）：
  · `rodSyncAnchors` 开头：`if(grab.obj===B&&(grab.kind==='body'||'rodlen'))return false;`
  · `rodIntegrate`：`if(grab.kind==='body'&&grab.obj===B)return false;`
  —— 抓杆身时连**锚点投影**一起跳过 ⇒ 杆完全归指针、锚定端不被拉回。
修法：抓杆身时**不再让路**（锚点投影照跑）；★只保留 `rodlen`（长度手柄）的让路。

实测：拖动中最大分离 **25.85px → 0.06px**，球位置不变（拖不动）。

末行：`R143H2_ALL_OK: True/False`
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

FIX = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  if(window.__colOrig)Matter.Collision.collides=window.__colOrig;
  PHYS_MODE='uni';
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  function rect(cx,cy,hw,hh){return mkBoundary([[cx-hw,cy-hh],[cx+hw,cy-hh],[cx+hw,cy+hh],[cx-hw,cy+hh]],
                                               {shape:'poly',closed:true});}
  var WALL=rect(707,263.5,130,9);
  if(!WALL)return {err:'no-wall'};
  WALL.th=Math.PI; try{if(WALL.mb)Matter.Body.setAngle(WALL.mb,Math.PI);}catch(e){}
  WALL.fixed=true; try{if(WALL.mb)Matter.Body.setStatic(WALL.mb,true);}catch(e){}
  var GND=rect(620.75,436.5,128.25,9);
  if(GND){GND.fixed=true; try{if(GND.mb)Matter.Body.setStatic(GND.mb,true);}catch(e){}}
  /* ★场景逐字照抄录屏 `rec_2026-10-15-09-15-11.json` 的 init —— 上一版用了自己编的位形，
     结果**不触发** `rodDragPinHosts` 的「搬宿主」那一趟 ⇒ R4 是**假绿**（改前也通过）。
     现在的位形才会走到那条路（录屏实测：球被拖走 137px、杆端分离 19.08px）。 */
  var BALL=rect(587.01,390.76,32.25,32.25);
  if(!BALL)return {err:'no-ball'};
  BALL.wshape='circle'; BALL.rad=32.25;
  var T=makeRod(647.01,331.63,0,0);
  if(!T)return {err:'no-rod'};
  T.len=170;
  try{if(T.mb)Matter.Body.setAngle(T.mb,-0.7782);}catch(e){}
  T.th=-0.7782;
  if(cfg.oneEnd){
    T.anc[1]={B:BALL};                       // 只锚球那一端 ⇒ 应当仍能绕它转
  }else{
    T.anc[0]={B:WALL};
    T.anc[1]={B:BALL};
  }
  if(typeof springAnchorOffset==='function'){
    if(T.anc[0])springAnchorOffset(T,0);
    if(T.anc[1])springAnchorOffset(T,1);
  }
  if(typeof rodSyncAnchors==='function')rodSyncAnchors(T,1/240);
  window.__T=T;window.__WALL=WALL;window.__BALL=BALL;
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  return {ok:true};
}"""

ST = r"""()=>{
  var T=window.__T,BALL=window.__BALL;
  if(!T)return {err:'no-T'};
  var L=(T.len||170)/2, a=T.th||0;
  var e0={x:T.x+Math.cos(a)*L, y:T.y+Math.sin(a)*L};
  var e1={x:T.x-Math.cos(a)*L, y:T.y-Math.sin(a)*L};
  function aw(i){
    var an=T.anc[i]; if(!an||!an.B)return null;
    var h=an.B,c=Math.cos(h.th||0),s=Math.sin(h.th||0);
    return {x:h.x+an.ox*c-an.oy*s, y:h.y+an.ox*s+an.oy*c};
  }
  var a0=aw(0), a1=aw(1);
  return {t:+performance.now().toFixed(0),
          anc:[!!T.anc[0],!!T.anc[1]],
          sep0:a0?+Math.hypot(e0.x-a0.x,e0.y-a0.y).toFixed(3):null,
          sep1:a1?+Math.hypot(e1.x-a1.x,e1.y-a1.y).toFixed(3):null,
          rod:[+T.x.toFixed(2),+T.y.toFixed(2),+(T.th||0).toFixed(4)],
          ball:[+BALL.x.toFixed(2),+BALL.y.toFixed(2)],
          hover:(typeof hoverB!=='undefined'&&hoverB)?((hoverB===T)?'T':((hoverB.i!=null)?('#'+hoverB.i):'?')):null};
}"""


def drag_case(pg, url, tag, oneEnd):
    """真鼠标拖杆中点（12 步），返回拖动中的最大分离量。"""
    pg.goto(url)
    pg.wait_for_timeout(700)
    cfg = {"oneEnd": oneEnd}     # 场景坐标已写死在 FIX 里（逐字照抄录屏 init）
    r = pg.evaluate(FIX, cfg)
    if r.get("err"):
        return None, "夹具失败:%s" % r["err"]
    pg.wait_for_timeout(150)
    s0 = pg.evaluate(ST)
    mx, my = 647.01, 331.63      # 杆中点（录屏 init 里的位置）
    pg.mouse.move(mx, my)
    pg.wait_for_timeout(150)
    if pg.evaluate(ST).get("hover") != "T":
        return None, "hover 没命中杆"
    pg.mouse.down()
    pg.wait_for_timeout(60)
    worst0 = worst1 = 0.0
    for i in range(1, 23):
        pg.mouse.move(mx + i * 6.0, my + i * 4.0, steps=2)   # ★大幅拖（模拟用户拖 5 秒）
        pg.wait_for_timeout(40)
        s = pg.evaluate(ST)
        if s.get("sep0") is not None:
            worst0 = max(worst0, s["sep0"])
        if s.get("sep1") is not None:
            worst1 = max(worst1, s["sep1"])
    pg.mouse.up()
    pg.wait_for_timeout(200)
    s2 = pg.evaluate(ST)
    return {"s0": s0, "worst0": worst0, "worst1": worst1, "end": s2}, ""


def main():
    print("=" * 112)
    print("R143-h2 验收：拖动已锚定的杆时，杆端不许与锚点分离    目标=%s" % HTML)
    print("=" * 112)
    with Suite(html=HTML, viewport=(1432, 751)) as s:
        pg = s.page

        # ---- R1~R3：两端都锚定 ⇒ 拖不动、不分离
        d, err = drag_case(pg, s.url, "two", 0)
        s.chk("R1 前提：夹具建好（杆两端锚在球与墙上）且鼠标抓到了杆",
              d is not None, err)
        if d:
            s0, e = d["s0"], d["end"]
            s.chk("R2 前提：静止时杆端与锚点重合（否则后面量的不是同一个东西）",
                  (s0["sep0"] or 9) < 1.0 and (s0["sep1"] or 9) < 1.0,
                  "静止 sep0=%.3f sep1=%.3f" % (s0["sep0"] or -1, s0["sep1"] or -1))
            print("      拖动中最大分离：sep0=%.2f  sep1=%.2f（改前实测 25.85）"
                  % (d["worst0"], d["worst1"]))
            s.chk("R3 ★★拖动**两端都锚定**的杆 ⇒ 杆端与锚点不分离（≤1px）",
                  d["worst0"] <= 1.0 and d["worst1"] <= 1.0,
                  "max sep0=%.2f sep1=%.2f" % (d["worst0"], d["worst1"]))
            drod = math.hypot(e["rod"][0] - s0["rod"][0], e["rod"][1] - s0["rod"][1])
            dth = abs(e["rod"][2] - s0["rod"][2])
            s.chk("R4 ★★两端都锚定 ⇒ **整体拖不动**（球不动 ∧ 杆不动 ∧ 转角不变）",
                  abs(e["ball"][0] - s0["ball"][0]) <= 3.0 and abs(e["ball"][1] - s0["ball"][1]) <= 3.0
                  and drod <= 3.0 and dth <= 0.02,
                  "球 (%.1f,%.1f)→(%.1f,%.1f)  杆位移=%.1fpx  Δ转角=%.4f"
                  % (s0["ball"][0], s0["ball"][1], e["ball"][0], e["ball"][1], drod, dth))
            s.chk("R5 松手后杆端仍贴在锚点上（≤1px）",
                  (e["sep0"] or 9) <= 1.0, "松手 sep0=%.3f" % (e["sep0"] or -1))

        # ---- R6：单端锚定 ⇒ 仍能绕锚点转（不许把这条一起改坏）
        d2, err2 = drag_case(pg, s.url, "one", 1)
        if d2:
            moved = abs(d2["end"]["rod"][2] - d2["s0"]["rod"][2])
            print("      单端锚定：拖动后杆转角变化 = %.4f rad（应 > 0，即转得动）" % moved)
            print("      单端锚定：拖动中最大分离 = %.2fpx（★改前基线实测 1.62 —— 这是固有滞后，"
                  "不是「拖脱钩」那种 25px 级）" % (d2["worst0"] or -1))
            # 这一条**守的是「单端仍能转」**（分离量只是附带项：R3 才是分离的主判据）。
            # 基线实测「单端最大分离」改前 1.62 / 改后 3.07 ⇒ 固有滞后就在这个量级，
            # 阈值取 5 是为了「只抓焊死 / 抓不住 25px 级脱钩」两类，不是给 R3 放水。
            s.chk("R6 ★**单端锚定**的杆拖动时仍能绕锚点转（转角确实变了，不许被这次修复焊死）",
                  moved > 0.05 and d2["worst0"] <= 5.0 and d2["worst1"] <= 5.0,
                  "Δ转角=%.4f rad  max sep0=%.2f sep1=%.2f" % (moved, d2["worst0"], d2["worst1"]))
        else:
            s.chk("R6 ★单端锚定的杆仍能绕锚点转", False, err2)

        s.chk("R7 全程无 JS 异常", not s.pageerrors, "pageerrors=%s" % s.pageerrors[:2])
        print("R143H2_ALL_OK:", not s.failed)
        if s.failed:
            print("FAILED:", s.failed)


if __name__ == "__main__":
    main()
