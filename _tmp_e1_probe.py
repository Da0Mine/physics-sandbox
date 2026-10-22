# -*- coding: utf-8 -*-
"""_tmp_e1_probe.py —— 一次性侦察（**只读，不改产品**）。

问的问题（E① 用户口述 bug 的真因定位）：
  > 「黑洞出现时，右上角托盘的下拉按钮无法点击，保持展开，黑洞消失后才能」

量法：无黑洞 / 有黑洞（stage 1）两种情形，分别对 `#panelToggle` 做
  ① 几何 + computed style + `elementFromPoint` 命中体 + 覆盖层剖面
  ② **真实鼠标点击**（浏览器自己做 hit test）后 folded 是否翻转
  ③ DOM 级 `t.click()`（绕过 hit test）后 folded 是否翻转
②③ 的差异直接区分「坐标点不到」与「点到了但被吞」。

纪律：探针绝不抛异常；产出用完即弃。
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig          # noqa: E402
from _harness import ensure_panel_open   # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

FIND_IX = ("()=>{ for (var i=0;i<WHOLE_PRESETS.length;i++){var p=WHOLE_PRESETS[i];"
           "if(/史瓦西/.test((p.name||'')+(p.note||'')+(p.tex||'')))return i;} return -1; }")
SPAWN = ("(a)=>{ var B=spawnWhole(WHOLE_PRESETS[a], W/2, H/2); "
         "return B?{bh:!!B.bh,x:Math.round(B.x),y:Math.round(B.y)}:null; }")

BHS = ("()=>({live:(function(){var n=0;for(var i=0;i<bodies.length;i++){var b=bodies[i];"
       "if(b.bh&&!b.bh.dead)n++;}return n;})(),fin:!!BH_FINALE,"
       "nbody:bodies.length})")

TG = """()=>{
  var t=document.getElementById('panelToggle');
  if(!t)return {miss:true};
  var r=t.getBoundingClientRect();
  var cx=Math.round(r.left+r.width/2), cy=Math.round(r.top+r.height/2);
  var el=document.elementFromPoint(cx,cy);
  var cs=getComputedStyle(t);
  var out={l:Math.round(r.left),t:Math.round(r.top),w:Math.round(r.width),h:Math.round(r.height),
    cx:cx,cy:cy,
    folded:document.body.classList.contains('touch-panel-folded'),
    open:t.classList.contains('open'),
    pe:cs.pointerEvents, vis:cs.visibility, op:cs.opacity,
    z:cs.zIndex, tf:cs.transform,
    inView:(r.top>=0&&r.bottom<=window.innerHeight&&r.left>=0&&r.right<=window.innerWidth),
    hit:el?{tag:el.tagName,id:el.id||'',
            cls:(typeof el.className==='string'?el.className.slice(0,40):''),
            isTG:!!(el.id==='panelToggle'||(el.closest&&el.closest('#panelToggle')))}:null};
  var stack=[],x=cx,y=cy;
  var all=document.querySelectorAll('body *');
  for(var i=0;i<all.length;i++){var e=all[i];
    if(!e.getClientRects().length)continue;
    var q=e.getBoundingClientRect();
    if(x<q.left||x>q.right||y<q.top||y>q.bottom)continue;
    var s=getComputedStyle(e);
    if(s.pointerEvents==='none')continue;
    stack.push((s.zIndex==='auto'?'-':s.zIndex)+':'+(e.id||e.className||e.tagName));
  }
  out.stack=stack.slice(0,12);
  return out;}"""

PANEL = ("()=>({top:Math.round(document.getElementById('panel').getBoundingClientRect().top),"
         "folded:document.body.classList.contains('touch-panel-folded')})")


def show(tag, d):
    print("[%s] %s" % (tag, json.dumps(d, ensure_ascii=False)))


try:
    with Rig(html=HTML, viewport=(1400, 900)) as r:
        pg = r.page
        ix = r.probe(FIND_IX)
        print("preset_ix=%s" % ix)

        print("\n===== A 无黑洞（对照）=====")
        print("ensure_panel_open ->", ensure_panel_open(pg))
        show("A0", r.probe(TG))
        s0 = r.probe(TG)
        pg.mouse.click(s0["cx"], s0["cy"])
        pg.wait_for_timeout(220)
        show("A1_real_click", r.probe(TG))
        s1 = r.probe(TG)
        pg.mouse.click(s1["cx"], s1["cy"])
        pg.wait_for_timeout(220)
        show("A2_real_click_back", r.probe(TG))

        print("\n===== B 黑洞在场（stage 1）=====")
        r.reload()
        ensure_panel_open(pg)
        r.build(SPAWN, ix)
        r.tick(90)
        show("B_bh", r.probe(BHS))
        show("B0", r.probe(TG))
        s = r.probe(TG)
        pg.mouse.click(s["cx"], s["cy"])
        pg.wait_for_timeout(220)
        show("B1_real_click", r.probe(TG))
        r.probe("()=>{var t=document.getElementById('panelToggle');t.click();return 1;}")
        pg.wait_for_timeout(220)
        show("B2_dom_click", r.probe(TG))
        show("B_panel", r.probe(PANEL))

        err = r.errors()
        print("\npageerrors=%s rig_err=%s" % (r.pageerrors[:3], err.get("err")))
except Exception as e:      # 探针绝不抛
    print("PROBE_EXC: %r" % (e,))
print("E1_PROBE_DONE: True")
