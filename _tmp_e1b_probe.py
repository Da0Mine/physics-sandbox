# -*- coding: utf-8 -*-
"""_tmp_e1b_probe.py —— 一次性侦察（**只读，不改产品**）E① 的第二轮。

第一轮结论：黑洞**安静在场**（stage 1，终局未开始）时 `#panelToggle` 完全可点。
本轮补两个更贴近用户描述的窗口：
  B  终局（finale）**全程** —— 循环 tick 直到 `BH_FINALE` 出现，在 pull/suck/shake/fly
     各阶段各点一次把手
  C  **触屏界面**（`UI_MODE='touch'`）下重复「黑洞在场」那一组
每个测点都记：folded 翻转结果 + `elementFromPoint` 命中体 + 覆盖层剖面 + finale 相位。
纪律：探针绝不抛异常。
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
       "ph:(BH_FINALE?BH_FINALE.ph:null),nbody:bodies.length,nfl:freeL.length,"
       "dock:(function(){var n=0,c=panel.querySelectorAll('.char');"
       "for(var j=0;j<c.length;j++){var rf=c[j]._letterRef;if(rf&&rf.state==='dock')n++;}return n;})()})")

TG = """()=>{
  var t=document.getElementById('panelToggle');
  if(!t)return {miss:true};
  var r=t.getBoundingClientRect();
  var cx=Math.round(r.left+r.width/2), cy=Math.round(r.top+r.height/2);
  var el=document.elementFromPoint(cx,cy);
  var cs=getComputedStyle(t);
  var out={cx:cx,cy:cy,l:Math.round(r.left),t:Math.round(r.top),
    folded:document.body.classList.contains('touch-panel-folded'),
    open:t.classList.contains('open'),
    pe:cs.pointerEvents, vis:cs.visibility, op:cs.opacity, z:cs.zIndex,
    inView:(r.top>=0&&r.bottom<=window.innerHeight&&r.left>=0&&r.right<=window.innerWidth),
    hit:el?{tag:el.tagName,id:el.id||'',
            cls:(typeof el.className==='string'?el.className.slice(0,44):''),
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
  out.stack=stack.slice(0,10);
  return out;}"""


def show(tag, d):
    print("[%s] %s" % (tag, json.dumps(d, ensure_ascii=False)))


def click_and_report(r, pg, tag):
    s = r.probe(TG)
    before = s.get("folded")
    pg.mouse.click(s["cx"], s["cy"])
    pg.wait_for_timeout(200)
    a = r.probe(TG)
    flipped = (a.get("folded") != before)
    show(tag + "_pre", s)
    print("    -> real_click flipped=%s  (folded %s -> %s, hit=%s)"
          % (flipped, before, a.get("folded"), (a.get("hit") or {}).get("id")))
    return flipped, a


try:
    with Rig(html=HTML, viewport=(1400, 900)) as r:
        pg = r.page
        ix = r.probe(FIND_IX)

        print("\n===== B 终局全程（黑洞 + 等它吃掉面板里的字符）=====")
        ensure_panel_open(pg)
        r.build(SPAWN, ix)
        fin_at = -1
        for i in range(1, 46):
            r.tick(60)
            s = r.probe(BHS)
            if s.get("fin"):
                fin_at = i * 60
                break
        show("B_fin_at", {"fin_at": fin_at, "st": r.probe(BHS)})
        if fin_at > 0:
            for k in range(1, 6):
                st = r.probe(BHS)
                print("  -- phase=%s nbody=%s nfl=%s dock=%s" %
                      (st.get("ph"), st.get("nbody"), st.get("nfl"), st.get("dock")))
                click_and_report(r, pg, "B_fin_%d" % k)
                r.tick(30)
            show("B_fin_end", r.probe(BHS))
            r.tick(400)
            show("B_after_fin", r.probe(BHS))
            click_and_report(r, pg, "B_after")
        else:
            print("  !! 终局未在 45s 内开始")

        print("\n===== C 触屏界面（UI_MODE=touch）黑洞在场 =====")
        r.reload()
        pg.wait_for_timeout(200)
        r.probe("()=>{try{setUIMode('touch');}catch(e){return String(e);}return 1;}")
        pg.wait_for_timeout(300)
        ensure_panel_open(pg)
        show("C_ui", r.probe("()=>({touch:document.body.classList.contains('touch-ui'),"
                             "folded:document.body.classList.contains('touch-panel-folded')})"))
        r.build(SPAWN, ix)
        r.tick(90)
        show("C_bh", r.probe(BHS))
        click_and_report(r, pg, "C_click")

        print("\npageerrors=%s rig_err=%s" % (r.pageerrors[:3], r.errors().get("err")))
except Exception as e:      # 探针绝不抛
    print("PROBE_EXC: %r" % (e,))
print("E1B_PROBE_DONE: True")
