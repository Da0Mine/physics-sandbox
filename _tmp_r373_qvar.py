# -*- coding: utf-8 -*-
"""_tmp_r373_qvar.py —— 右键面板 q 之后的**各种后续操作**，逐一测还能不能赋上电荷。

用户：方形/圆形都不行，「只有右键点击了 q 字符，这个字符就无法赋予了」
变体：V1 直接拖（菜单开着）｜V2 关菜单后拖｜V3 右键→参数→改电荷值→关→拖
     ｜V4 右键→参数→改成 0→关→拖 ｜V5 右键→菜单「复制」→拖面板 q
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import dock_center  # noqa: E402
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

FIX = r"""(shape)=>{
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  for(var j=freeL.length-1;j>=0;j--){try{killLetter(freeL[j]);}catch(e){}}
  TIME_SCALE=1;ensureMatter();
  var sh=(shape==='circle')?'circle':'rect';
  var T=mkBoundary(shapeOutline(sh,620,320,800,470).pts,{shape:sh,rad:45,closed:true});
  Matter.Sleeping.set(T.mb,false); window.__T=T;
  return {ok:true,Tx:+T.x.toFixed(1),Ty:+T.y.toFixed(1)};}"""

QS = r"""()=>{return {state:qO.state,hasBody:!!qO.body,hostInWorld:(!!qO.body&&bodies.indexOf(qO.body)>=0),
  qCharge:(qO.qCharge===undefined?'undef':qO.qCharge),
  qVy:(qO.qVy===undefined?'undef':qO.qVy),
  panelQ:(document.querySelectorAll('#panel .char').length),
  nBodies:bodies.length};}"""

TGT = r"""()=>{var T=window.__T;return {charge:(T&&T.charge!==undefined)?T.charge:'undef',
  nBodies:bodies.length,kinds:bodies.map(function(b){return b.kind;}).join(',')};}"""

MENU = r"""(act)=>{var it=document.querySelector('#menu [data-act="'+act+'"]');
  if(!it||it.classList.contains('hide'))return null;
  var r=it.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2];}"""

PARAM = r"""(key)=>{for(var i=0;i<paramRows.length;i++)if(paramRows[i].spec.key===key){
  var e=paramRows[i].nu||paramRows[i].val;var r=e.getBoundingClientRect();
  return {x:r.x+r.width/2,y:r.y+r.height/2,
          val:paramRows[i].val?paramRows[i].val.textContent:null,
          max:paramRows[i].sl?paramRows[i].sl.max:null};}
  return null;}"""


def drag_panel_q_to_target(pg, r):
    c = dock_center(pg, "q")
    t = pg.evaluate("()=>[window.__T.x,window.__T.y]")
    pg.mouse.move(c[0], c[1]); pg.wait_for_timeout(60)
    pg.mouse.down(); pg.wait_for_timeout(60)
    pg.mouse.move((c[0] + t[0]) / 2, (c[1] + t[1]) / 2, steps=14)
    pg.mouse.move(t[0], t[1], steps=14); pg.wait_for_timeout(90)
    pg.mouse.up(); pg.wait_for_timeout(240)
    r.tick(10)
    return pg.evaluate(TGT)


def rc_q(pg, r, act="param", close=True):
    c = dock_center(pg, "q")
    pg.mouse.click(c[0], c[1], button="right"); pg.wait_for_timeout(300)
    p = pg.evaluate(MENU, act) if act else None
    if p:
        pg.mouse.click(p[0], p[1]); pg.wait_for_timeout(340)
    if close:
        pg.keyboard.press("Escape"); pg.wait_for_timeout(140)
        pg.mouse.click(1050, 800); pg.wait_for_timeout(200); r.tick(4)
    return {"clicked": act, "at": p}


def set_param(pg, key, val):
    n = pg.evaluate(PARAM, key)
    if not n:
        return {"err": "no row " + key}
    pg.mouse.click(n["x"], n["y"]); pg.wait_for_timeout(140)
    pg.keyboard.press("Control+a"); pg.keyboard.type(str(val))
    pg.keyboard.press("Enter"); pg.wait_for_timeout(200)
    return {"before": n["val"], "after": pg.evaluate(PARAM, key)}


with Rig(html=HTML, viewport=(1400, 900)) as r:
    pg = r.page
    print("=" * 96); print("_tmp_r373_qvar —— 右键面板 q 之后各变体"); print("=" * 96)
    for shape in ("rect", "circle"):
        print("\n######## 目标=%s ########" % shape)
        for tag, act, close, pv in (("V1 菜单开着直接拖", None, False, None),
                                    ("V2 关菜单后拖", "param", True, None),
                                    ("V3 参数改 5 后拖", "param", True, 5),
                                    ("V4 参数改 0 后拖", "param", True, 0),
                                    ("V5 菜单「复制」后拖", "copy", True, None)):
            r.build(FIX, shape)
            rc = rc_q(pg, r, act, close)
            if pv is not None:
                rc["set"] = set_param(pg, "qcharge", pv)
            q = pg.evaluate(QS)
            res = drag_panel_q_to_target(pg, r)
            ok = res.get("charge") not in (None, "undef")
            print("  %-18s rc=%-42s q=%s" % (tag, str(rc)[:42],
                  str({k: q[k] for k in ("hasBody", "hostInWorld", "qCharge", "panelQ")})))
            print("      %s ⇒ %s" % (("赋予成功 charge=%s" % res["charge"]) if ok
                                     else ("**赋不上** %s" % res), "✔" if ok else "✘"))
