# -*- coding: utf-8 -*-
"""_diag_r228.py —— 用手泵**精确量** MEMORY.md 登记的唯一未决杆问题：
「多杆链在可达范围内『按住不动』时仍有 ~9.5px 残余」（R131-62 记录）。

## 为什么必须重做这个夹具
r178 用的是**墙钟 + 合成 pointermove 事件**，而 r212 已证明墙钟读数不可重复。
链解（`rodDragPinChain`）是**逐子步**跑的，它对「每帧几个子步」极敏感 ⇒ 必须手泵固定 dt=1/60。

## 夹具（照抄 r178，但改成手泵驱动）
  W1（**固定**）─杆1─ W2（中间宿主）─杆2─ W3（被拖）
  · 三体两杆：W2 上同时挂着杆1的「左端材料点」与杆2的「右端材料点」——**两个不同的材料点**
    ⇒ 链解若只平移不转动，两个约束未必能同时满足（这就是残余的机制假说）。
  · 地面在场（重力让链下垂，制造非平凡几何）。

## 两臂
  A 组：停在**可达范围内**（|W1−W3| ≤ 两杆之和）
  B 组：拖到**超出链长**（对照：应「被拉住但不分离」，R131-62 已解决）

读数（末段 120 帧）：W2/W3 的 span（抖）、drift（漂）、r1/r2 两端残差 max、锚定是否保持。

用法： /d/python3.12.1/python.exe -u _diag_r228.py [html]
"""
import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

BUILD = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];if(!B.dead)try{killBody(B);}catch(e){}}
  ensureMatter();TIME_SCALE=1;PHYS_MODE='uni';GRAV=1000;
  if(typeof grab!=='undefined'&&grab){grab.kind=null;grab.obj=null;}
  window.__ptrDown=false;
  function box(x,y){
    var B=mkBoundary([[x-30,y-30],[x+30,y-30],[x+30,y+30],[x-30,y+30]],
                     {shape:'poly',closed:true});
    if(B&&B.mb)Matter.Sleeping.set(B.mb,false);
    return B;}
  var W1=box(260,330),W2=box(420,330),W3=box(580,330);
  W1.fixed=true;
  if(W1.mb){Matter.Body.setStatic(W1.mb,true);Matter.Sleeping.set(W1.mb,false);}
  /* 两根杆：左端 260+30=290 ↔ 420-30=390；右端 450 ↔ 550 */
  var r1=makeRod(340,330); rodPlaceEnds(r1,290,330,390,330,true); rodTryAnchor(r1);
  var r2=makeRod(500,330); rodPlaceEnds(r2,450,330,550,330,true); rodTryAnchor(r2);
  window.__W1=W1;window.__W2=W2;window.__W3=W3;window.__r1=r1;window.__r2=r2;
  window.__l1=r1.len;window.__l2=r2.len;
  function nm(o){return o===W1?'W1':(o===W2?'W2':(o===W3?'W3':'?'));}
  return {a1:[r1.anc[0]?nm(r1.anc[0].B):null,r1.anc[1]?nm(r1.anc[1].B):null],
          a2:[r2.anc[0]?nm(r2.anc[0].B):null,r2.anc[1]?nm(r2.anc[1].B):null],
          len1:+r1.len.toFixed(2),len2:+r2.len.toFixed(2)};}"""

SAMP = r"""()=>{
  function res(r){var o=[];
    for(var i=0;i<2;i++){var e=rodEndWorld(r,i),a=springAnchoredWorld(r,i);
      o.push(a?+Math.hypot(e.x-a.x,e.y-a.y).toFixed(4):null);}
    return o;}
  var W2=window.__W2,W3=window.__W3,r1=window.__r1,r2=window.__r2;
  return {w2:[+W2.mb.position.x.toFixed(4),+W2.mb.position.y.toFixed(4)],
          w3:[+W3.mb.position.x.toFixed(4),+W3.mb.position.y.toFixed(4)],
          r1:res(r1),r2:res(r2),
          d1:+(r1.len-window.__l1).toFixed(3),d2:+(r2.len-window.__l2).toFixed(3),
          anc:[!!(r1.anc&&r1.anc[0]),!!(r1.anc&&r1.anc[1]),
               !!(r2.anc&&r2.anc[0]),!!(r2.anc&&r2.anc[1])]};}"""


def stat(d, win=120):
    n = len(d)
    if n < 20:
        return {"n": n}
    tail = d[-win:]

    def sp(key):
        xs = [t[key][0] for t in tail]
        ys = [t[key][1] for t in tail]
        span = ((max(xs) - min(xs)) ** 2 + (max(ys) - min(ys)) ** 2) ** .5
        drift = ((tail[-1][key][0] - tail[0][key][0]) ** 2
                 + (tail[-1][key][1] - tail[0][key][1]) ** 2) ** .5
        return round(span, 3), round(drift, 3)

    s2, d2 = sp("w2")
    s3, d3 = sp("w3")
    return {"w2span": s2, "w2drift": d2, "w3span": s3, "w3drift": d3,
            "r1max": round(max(max(x for x in t["r1"] if x is not None) for t in tail), 3),
            "r2max": round(max(max(x for x in t["r2"] if x is not None) for t in tail), 3),
            "dlen": max(abs(t["d1"]) for t in tail), "dlen2": round(max(abs(t["d2"]) for t in tail), 3),
            "ancOK": bool(tail[-1]["anc"][0] and tail[-1]["anc"][1]
                          and tail[-1]["anc"][2] and tail[-1]["anc"][3])}


def arm(html, code, label, drag_to, frames=90):
    with Rig(html=html) as r:
        pg = r.page
        st = pg.evaluate(BUILD)
        print("%-26s 夹具 杆1=%s 杆2=%s len=%s/%s" % (label, st["a1"], st["a2"], st["len1"], st["len2"]))
        pg.evaluate("(s)=>{window.__sampler=eval('('+s+')');window.__rec=[];window.__recOn=false;}", SAMP)
        pg.evaluate("()=>window.__tick(240)")          # 静置落稳
        zero = pg.evaluate(SAMP)
        # 抓住 W3（下边缘 = 墨线）并线性拖到目标
        pg.evaluate("""()=>{var W=window.__W3;pointer.x=W.x;pointer.y=W.y;window.__ptrDown=true;
                       grab.kind='body';grab.obj=W;grab.gx=0;grab.gy=0;grab.glx=0;grab.gly=0;
                       grab.lx=pointer.x;grab.ly=pointer.y;grab.t=0;grab.svx=0;grab.svy=0;return 1;}""")
        pg.evaluate("""([x,y,n])=>{var x0=pointer.x,y0=pointer.y;
                       for(var i=1;i<=n;i++){pointer.x=x0+(x-x0)*i/n;pointer.y=y0+(y-y0)*i/n;
                         window.__tick(1);} return 1;}""", [drag_to[0], drag_to[1], frames])
        pg.evaluate("()=>window.__tick(200)")          # 停住再等 200 帧（看是否收敛）
        pg.evaluate("()=>{window.__rec=[];window.__recOn=true;window.__tick(240);window.__recOn=false;}")
        d = pg.evaluate("()=>window.__rec")
        err = pg.evaluate("()=>window.__rig.err")
        print("%-26s 拖动前 w2=%s w3=%s" % ("", zero["w2"], zero["w3"]))
        print("%-26s 末态   w2=%s w3=%s" % ("", d[-1]["w2"], d[-1]["w3"]))
        print("%-26s %s" % ("", json.dumps(stat(d), ensure_ascii=False)))
        if err:
            print("%-26s ⚠ %s" % ("", str(err)[:150]))


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    print("=" * 130)
    print("_diag_r228 —— 多杆链「按住不动」残余（手泵；MEMORY.md 登记的唯一未决杆问题）")
    print("  夹具 W1(fixed)─杆1(100)─W2─杆2(100)─W3（拖 W3）；W1@260,W2@420,W3@580，两杆各 100")
    print("  可达域：|W1−W3| ≤ 200（两杆之和）")
    print("=" * 130)
    print("\n【A 组：停在可达范围内】")
    for tgt, lb in [((420, 430), "A1 拖到 (420,430) 距 W1=164 可达"),
                    ((330, 430), "A2 拖到 (330,430) 距 W1=124 可达"),
                    ((300, 250), "A3 拖到 (300,250) 距 W1=89  可达"),
                    ((400, 380), "A4 拖到 (400,380) 距 W1=149 可达")]:
        arm(html, None, lb, tgt)
    print("\n【B 组：拖到超出链长（对照，应被拉住但不分离）】")
    for tgt, lb in [((700, 430), "B1 拖到 (700,430) 距 W1=452 超链长"),
                    ((730, 250), "B2 拖到 (730,250) 距 W1=476 超链长")]:
        arm(html, None, lb, tgt)
    print("\nDIAG_R228_DONE")


main()
