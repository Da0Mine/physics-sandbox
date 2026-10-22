# -*- coding: utf-8 -*-
"""_tmp_e1c_probe.py —— 一次性侦察（**只读，不改产品**）E① 的第三轮：真实 rAF + 真实时序。

前两轮都在 `_rig` 的**手泵模式**（`tick()` 同步步进物理、产品自己的 rAF 链不跑）下测，
`#panelToggle` 每次都点得动。本轮把 rAF 交还浏览器（`clock_mode()`），用**墙钟**等黑洞
自然演化（stage 0 坍缩 0.8s → stage 1），全程只用 `wait_for_timeout` 不用 `tick`，
并且额外在**黑洞刚出现的那 1 秒内**抢点一次。

判据：真实点击后 `body.touch-panel-folded` 是否翻转。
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
SPAWN = ("(a)=>{ try{var B=spawnWhole(WHOLE_PRESETS[a], W/2, H/2); "
         "return B?{bh:!!B.bh,x:Math.round(B.x),y:Math.round(B.y)}:null;}catch(e){return String(e);} }")

BHS = ("()=>({live:(function(){var n=0;for(var i=0;i<bodies.length;i++){var b=bodies[i];"
       "if(b.bh&&!b.bh.dead)n++;}return n;})(),stage:(function(){for(var i=0;i<bodies.length;i++){"
       "var b=bodies[i];if(b.bh&&!b.bh.dead)return b.bh.stage;}return -1;})(),"
       "fin:!!BH_FINALE,ph:(BH_FINALE?BH_FINALE.ph:null),nbody:bodies.length})")

TG = """()=>{
  var t=document.getElementById('panelToggle');
  if(!t)return {miss:true};
  var r=t.getBoundingClientRect();
  var cx=Math.round(r.left+r.width/2), cy=Math.round(r.top+r.height/2);
  var el=document.elementFromPoint(cx,cy);
  return {cx:cx,cy:cy,l:Math.round(r.left),t:Math.round(r.top),
    dpr:window.devicePixelRatio, iw:window.innerWidth,
    folded:document.body.classList.contains('touch-panel-folded'),
    open:t.classList.contains('open'),
    pe:getComputedStyle(t).pointerEvents,
    hit:el?{tag:el.tagName,id:el.id||'',
            isTG:!!(el.id==='panelToggle'||(el.closest&&el.closest('#panelToggle')))}:null};}"""


def show(tag, d):
    print("[%s] %s" % (tag, json.dumps(d, ensure_ascii=False)))


try:
    with Rig(html=HTML, viewport=(1400, 900)) as r:
        pg = r.page
        ix = r.probe(FIND_IX)
        ensure_panel_open(pg)
        nq = r.clock_mode()          # 还原真实 rAF（墙钟臂）
        print("clock_mode 接管回调数=%s" % nq)
        pg.wait_for_timeout(300)

        print("\n===== D0 真实 rAF · 无黑洞对照 =====")
        show("D0", r.probe(TG))
        s = r.probe(TG)
        pg.mouse.click(s["cx"], s["cy"])
        pg.wait_for_timeout(250)
        print("    -> folded %s -> %s" % (s["folded"], r.probe(TG)["folded"]))
        # 点回去（保证后面黑洞时是展开态）
        s = r.probe(TG)
        pg.mouse.click(s["cx"], s["cy"])
        pg.wait_for_timeout(250)
        print("    -> folded 回 %s" % r.probe(TG)["folded"])

        print("\n===== D1 黑洞刚出现（1s 内抢点）=====")
        print("spawn ->", r.build(SPAWN, ix))
        pg.wait_for_timeout(300)     # stage 0 坍缩中
        show("D1_stage", r.probe(BHS))
        s = r.probe(TG)
        pg.mouse.click(s["cx"], s["cy"])
        pg.wait_for_timeout(200)
        a = r.probe(TG)
        print("    -> folded %s -> %s  (hit=%s)" % (s["folded"], a["folded"], (a["hit"] or {}).get("id")))
        show("D1_after", a)

        print("\n===== D2 黑洞活着（真实等到 stage 1）=====")
        pg.wait_for_timeout(1500)
        show("D2_bh", r.probe(BHS))
        s = r.probe(TG)
        pg.mouse.click(s["cx"], s["cy"])
        pg.wait_for_timeout(200)
        a = r.probe(TG)
        print("    -> folded %s -> %s  (hit=%s)" % (s["folded"], a["folded"], (a["hit"] or {}).get("id")))

        print("\n===== D3 连续 5 次真实点击（黑洞在场）=====")
        flip = 0
        for k in range(5):
            s = r.probe(TG)
            pg.mouse.click(s["cx"], s["cy"])
            pg.wait_for_timeout(180)
            a = r.probe(TG)
            if a["folded"] != s["folded"]:
                flip += 1
            else:
                print("    !! 第%d 次没翻转（folded 停在 %s）" % (k + 1, a["folded"]))
        print("    翻转次数 = %d/5" % flip)

        print("\n===== D4 触屏 pointerType=touch 点击（黑洞在场）=====")
        s = r.probe(TG)
        pg.touchscreen.tap(s["cx"], s["cy"])
        pg.wait_for_timeout(250)
        a = r.probe(TG)
        print("    -> tap 后 folded %s -> %s" % (s["folded"], a["folded"]))

        print("\npageerrors=%s rig_err=%s" % (r.pageerrors[:3], r.errors().get("err")))
except Exception as e:      # 探针绝不抛
    print("PROBE_EXC: %r" % (e,))
print("E1C_PROBE_DONE: True")
