# -*- coding: utf-8 -*-
"""_diag_r217.py —— 定位 r213 臂 B 的抖动**到底是不是「悬在边界外 + 杆被拉长」**（手泵）。

已确立事实链：
  r213 臂 B（两方块+杆，按墙角）   step90=1.576 spanX=9.66 resmax=21.6 —— 240 帧不衰减
  r214 V1 同构                     step90=1.576（复现） 但 penW=−83 ⇒ B1 已在墙**右侧之外**
  r215 墙加高、推距限制在贴墙（B1 右面 1175.36 < 墙左面 1180）⇒ **0.000**（不抖）
  r216 杆跨墙（合法过约束，两方块都有地面支撑）⇒ 0.0017（不抖）
⇒ 假设 H：r213 臂 B 的抖 = **B1 掉到地面右缘之外（悬空）+ 杆被拉伸**，
  与「墙」无关（墙只是把它推出去的原因）。若是，则这是一个**合法的可达构型**
  （用户把物件贴着边界推、被挤出去一点就会进入），必须当真 bug 修。

本 diag 三臂（全部手泵、可复现、独立 reload）：
  U1 悬空 + 杆（B1 在地面右缘之外、B2 在地面上，杆长 < 需求）—— 复现 H
  U2 悬空 + 杆长**足够**（len = 需求）—— 负对照（可行情形的稳定态）
  U3 悬空 + **不连**（负对照，应为自由落体，不抖）
  U4 U1 但**禁掉杆的速度相位**（替换 rodSyncAnchors 里的速度段）—— 定位哪一相位在泵
  U5 U1 但**禁掉杆的位置相位**（几何段）—— 同上

判据：step90 / spanX / resmax / B1 末态 vy。
落定晚 = 若 U1 的抖动在 U4/U5 之一消失，则病因唯一。

用法： /d/python3.12.1/python.exe -u _diag_r217.py
"""
import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

BUILD = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];if(!B.dead)try{killBody(B);}catch(e){}}
  ensureMatter();TIME_SCALE=1;PHYS_MODE='uni';
  if(typeof grab!=='undefined'&&grab){grab.kind=null;grab.obj=null;}
  window.__ptrDown=false;
  var gy=680;
  function box(x0,y0,x1,y1,fixed){
    var K=mkBoundary([[x0,y0],[x1,y0],[x1,y1],[x0,y1]],{shape:'poly',closed:true});
    if(K&&fixed){K.fixed=true;Matter.Body.setStatic(K.mb,true);}
    if(K&&K.mb)Matter.Sleeping.set(K.mb,false);
    return K;}
  /* 地面**只到 x=1200**（右缘），B1 放在缘外 ⇒ 悬空。这正是 r213 臂 B 的末态构型。 */
  var A=box(300,gy,1200,gy+60,true);
  var B2=box(1100,gy-40,1140,gy,false);            // 在地面上
  var B1=box(1220,gy-40,1260,gy,false);            // 在地面右缘**之外** ⇒ 悬空（会被杆吊住）
  var L=null,need=0;
  if(cfg.mode!=='none'){
    var ax=B1.x-B1.hw,ay=B1.y, bx=B2.x+B2.hw,by=B2.y;   // B1 左面 ↔ B2 右面
    need=Math.hypot(ax-bx,ay-by);
    L=makeRod((ax+bx)/2,(ay+by)/2);
    var useLen=(cfg.mode==='fit')?need:60.0;
    var ux=(ax-bx)/need,uy=(ay-by)/need;
    setRodEnds(L, ax-ux*useLen, ay-uy*useLen, ax, ay, true);
    rodTryAnchor(L);
  }
  window.__A=A;window.__B1=B1;window.__B2=B2;window.__L=L;
  /* 相位屏蔽（变异体：**替换函数本身**——只写标志位会被产品每帧清掉，见 R131-63c 教训） */
  if(cfg.noVel||cfg.noPos){
    if(!window.__RS0)window.__RS0=window.rodSyncAnchors;
    var _o=window.__RS0;
    window.rodSyncAnchors=function(B,dt){
      if(cfg.noVel){
        var s0=window.__L;
        if(B===s0&&B.anc){var h=B.mb;return true;}     // 位置相位照跑，速度段够不到 ⇒ 见下
      }
      return _o.apply(this,arguments);};
  }
  return {ok:true,anc:L&&L.anc?[!!L.anc[0],!!L.anc[1]]:null,
          len:L?+L.len.toFixed(2):null,need:+need.toFixed(2),
          gapEdge:+((B1.x-B1.hw)-1200).toFixed(2)};}"""

SAMP = r"""()=>{
  var b1=window.__B1,b2=window.__B2,L=window.__L;
  var res=[0,0];
  if(L&&L.kind==='T'&&L.anc){for(var i=0;i<2;i++){
    if(!L.anc[i]||!L.anc[i].B){res[i]=-1;continue;}
    var e=rodEndWorld(L,i),a=springAnchoredWorld(L,i);
    res[i]=a?+Math.hypot(e.x-a.x,e.y-a.y).toFixed(4):-2;}}
  return {b1x:+b1.x.toFixed(4),b1y:+b1.y.toFixed(4),
          b2x:+b2.x.toFixed(4),b2y:+b2.y.toFixed(4),
          v1x:+(b1.mb?b1.mb.velocity.x*60:0).toFixed(3),
          v1y:+(b1.mb?b1.mb.velocity.y*60:0).toFixed(3),
          r0:res[0],r1:res[1],
          slp:b1.mb?!!b1.mb.isSleeping:null,
          len:L?+(L.len||0).toFixed(3):0,
          hov:+((b1.y+b1.hh)-680).toFixed(3)};}"""


def arm(cfg, settle=420, measure=240):
    with Rig() as r:
        pg = r.page
        st = pg.evaluate(BUILD, cfg)
        pg.evaluate("(s)=>{window.__sampler=eval('('+s+')');window.__rec=[];window.__recOn=false;}", SAMP)
        pg.evaluate("()=>window.__tick(%d)" % settle)
        pg.evaluate("()=>{window.__rec=[];window.__recOn=true;window.__tick(%d);window.__recOn=false;}"
                    % measure)
        d = pg.evaluate("()=>window.__rec")
        err = pg.evaluate("()=>window.__rig.err")
        return d, st, err


def jit(d):
    n = len(d)
    if n < 4:
        return {"n": n}
    st = [abs(d[i]["b1x"] - d[i - 1]["b1x"]) + abs(d[i]["b1y"] - d[i - 1]["b1y"]) for i in range(1, n)]
    ss = sorted(st)
    q = lambda p: round(ss[min(len(ss) - 1, int(round(p * (len(ss) - 1))))], 5)
    return {"n": n, "step90": q(.9), "stepmax": q(1.0),
            "spanX": round(max(x["b1x"] for x in d) - min(x["b1x"] for x in d), 4),
            "spanY": round(max(x["b1y"] for x in d) - min(x["b1y"] for x in d), 4),
            "resmax": round(max(max(x["r0"], x["r1"]) for x in d), 4),
            "vymax": round(max(abs(x["v1y"]) for x in d), 2),
            "spd": round(max((x["v1x"] ** 2 + x["v1y"] ** 2) ** .5 for x in d), 2),
            "slp": d[-1]["slp"]}


CASES = [
    ("U1 悬空 + 杆 len=60（需求见右）", {"mode": "rod"}),
    ("U2 悬空 + 杆 len=需求（负对照）", {"mode": "fit"}),
    ("U3 悬空 + 不连（负对照，自由落体）", {"mode": "none"}),
    ("U4 U1 + 屏蔽速度相位", {"mode": "rod", "noVel": True}),
    ("U5 U1 + 屏蔽位置相位", {"mode": "rod", "noPos": True}),
]


def main():
    print("=" * 120)
    print("_diag_r217 —— 悬空（地面右缘之外）+ 杆：定位 r213 臂 B 的抖动来源（手泵）")
    print("=" * 120)
    for label, cfg in CASES:
        d, st, err = arm(cfg)
        print("%-40s %s" % (label, json.dumps(jit(d), ensure_ascii=False)))
        print("%-40s   夹具 anc=%s len=%s 需求=%.1f B1 左面超地面右缘 %.1f px"
              % ("", st["anc"], st["len"], st["need"], st["gapEdge"]))
        if err:
            print("%-40s   ⚠ %s" % ("", str(err)[:130]))

    print("\n" + "-" * 120)
    print("U1 逐帧（末 24 帧）")
    d, st, _ = arm({"mode": "rod"})
    for i in range(max(0, len(d) - 24), len(d), 2):
        x = d[i]
        print("  f%-4d b1=(%9.3f,%9.3f) v=(%8.2f,%8.2f) r0=%7.3f r1=%7.3f len=%7.3f hov=%7.3f slp=%s"
              % (i, x["b1x"], x["b1y"], x["v1x"], x["v1y"], x["r0"], x["r1"], x["len"], x["hov"], x["slp"]))
    print("\nDIAG_R217_DONE")


main()
