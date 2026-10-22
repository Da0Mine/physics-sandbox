# -*- coding: utf-8 -*-
"""_tmp_r370_qgive.py —— 定位「q 赋予」到底哪条路径坏掉。

用户原话（R132-9m/n 反复出现）：「q 还是老样子…**右键点击了他一下后就赋予不了了**」

本探针沿**真鼠标**走三条路径，每一步都读：
  · 面板那个 q 自身的状态（`state` / `body` / `inBody` / `qCharge`）
  · 目标体的最终 `charge`
  A 全新拖出 → 赋予
  B 先**右键面板 q**（弹菜单）→ 关菜单 → 再拖出 → 赋予
  C 右键面板 q → 「参数」→ 关参数面板 → 再拖出 → 赋予
★只量不改。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import dock_center  # noqa: E402
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

FIX = r"""()=>{
  window.__clean&&window.__clean();
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  for(var j=freeL.length-1;j>=0;j--){try{killLetter(freeL[j]);}catch(e){}}
  TIME_SCALE=1;ensureMatter();
  var T=mkBoundary(shapeOutline('rect',520,330,700,470).pts,{shape:'rect',closed:true});
  Matter.Sleeping.set(T.mb,false);
  window.__T=T;
  return {ok:true,Tx:+T.x.toFixed(1),Ty:+T.y.toFixed(1)};}"""

QSTATE = r"""()=>{var d=(typeof qO!=='undefined')?qO:null;
  if(!d)return {err:'no qO'};
  var r=d.el?d.el.getBoundingClientRect():null;
  return {state:d.state,hasBody:!!d.body,inBody:!!d.inBody,
          qCharge:(d.qCharge===undefined?('undef'):d.qCharge),
          qVy:(d.qVy===undefined?('undef'):d.qVy),
          elX:r?+r.left.toFixed(1):null,elY:r?+r.top.toFixed(1):null,
          nBodies:bodies.length};}"""

TARGET = r"""()=>{var T=window.__T;
  return {charge:(T&&T.charge!==undefined)?T.charge:('undef'),
          nBodies:bodies.length,
          kinds:bodies.map(function(b){return b.kind;}).join(',')};}"""


def drag_q_to_target(pg, r, tag):
    """真鼠标：把面板里的 q 拖到目标体中心。"""
    c = dock_center(pg, "q")
    if not c:
        return {"err": "no q in panel"}
    t = pg.evaluate("()=>[window.__T.x,window.__T.y]")
    pg.mouse.move(c[0], c[1])
    pg.wait_for_timeout(60)
    pg.mouse.down()
    pg.wait_for_timeout(60)
    pg.mouse.move((c[0] + t[0]) / 2, (c[1] + t[1]) / 2, steps=14)
    pg.mouse.move(t[0], t[1], steps=14)
    pg.wait_for_timeout(90)
    pg.mouse.up()
    pg.wait_for_timeout(200)
    r.tick(8)
    return pg.evaluate("()=>({grabKind:(window.grab||{}).kind,freeQ:window.freeL.length})")


def right_click_q(pg, r, open_param=False):
    c = dock_center(pg, "q")
    pg.mouse.click(c[0], c[1], button="right")
    pg.wait_for_timeout(260)
    if open_param:
        p = pg.evaluate("""()=>{var it=document.querySelector('#menu [data-act="param"]');
            if(!it||it.classList.contains('hide'))return null;
            var r=it.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2];}""")
        if p:
            pg.mouse.click(p[0], p[1])
            pg.wait_for_timeout(320)
    # 关掉菜单 / 参数面板
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(160)
    pg.mouse.click(300, 780)
    pg.wait_for_timeout(220)
    r.tick(4)
    return pg.evaluate("()=>({menuOn:document.getElementById('menu').classList.contains('on'),"
                       "pboxOn:document.getElementById('pbox').classList.contains('on')})")


with Rig(html=HTML, viewport=(1400, 900)) as r:
    pg = r.page
    print("=" * 96)
    print("_tmp_r370_qgive —— q 赋予：三条路径对比")
    print("=" * 96)

    print("\n--- A 全新拖出（基线）---")
    print("  setup:", r.build(FIX))
    print("  q 初始:", pg.evaluate(QSTATE))
    print("  drag :", drag_q_to_target(pg, r, "A"))
    print("  目标 :", pg.evaluate(TARGET))

    print("\n--- B 先右键面板 q（只弹菜单）→ 关 → 拖出 ---")
    r.build(FIX)
    print("  q 右键前:", pg.evaluate(QSTATE))
    print("  右键后  :", right_click_q(pg, r, open_param=False), pg.evaluate(QSTATE))
    print("  drag    :", drag_q_to_target(pg, r, "B"))
    print("  目标    :", pg.evaluate(TARGET))

    print("\n--- C 右键面板 q → 打开参数面板 → 关 → 拖出 ---")
    r.build(FIX)
    print("  q 右键前:", pg.evaluate(QSTATE))
    print("  右键+参数:", right_click_q(pg, r, open_param=True), pg.evaluate(QSTATE))
    print("  drag    :", drag_q_to_target(pg, r, "C"))
    print("  目标    :", pg.evaluate(TARGET))
    print("TMP_R370_DONE")
