# -*- coding: utf-8 -*-
"""_diag_r135_e2e.py —— 端到端（**真鼠标事件**）复核 R135b 的两条修复。

`_diag_r135_misc.py` 是**直接调 `attach(B,g)`** 造的末态 —— 那是夹具口径。
用户真实路径 = 按住字符面板里的字母 → 拖到目标体上 → 松手 ⇒ 走 `DD.pointerup`
（产品里「点选放置」的唯一真源）。本脚本用 Playwright 的**真鼠标事件**（page.mouse）
走完这条路，确认修复在真实路径上同样成立。

臂：
  E1  family 2（`mv` 体）+ 真拖 `q`  ⇒ 期望：q **可见**、有 sx/sy、与 m/v **不重叠**
  E2  family 0（自由 `m` 提升 → 并 `M`）+ 真拖 `q` ⇒ 同上（改前这里是**消失**）
  E3  R135 原案：`mv` 体 + 真拖 `M` ⇒ 期望不重叠
  E4  未覆盖面（诚实记档）：`mc²` 体 + 真拖 `q` ⇒ 期望**仍然消失**（本轮有意不修）

用法：`python _diag_r135_e2e.py [index.html] [out.log]`
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
OUT = sys.argv[2] if len(sys.argv) > 2 else "_diag_r135_e2e.log"
LINES = []


def say(s):
    LINES.append(s)
    print(s)


def safe(fn, *a, **k):
    try:
        return fn(*a, **k)
    except Exception as e:
        return {"__exc__": "%s: %s" % (type(e).__name__, e)}


SETUP = """(o)=>{
  /* 造目标体 + 把字母面板里那个字符的位置交回 Python（真鼠标要从那里按下去）。
     ★把目标体设成 static：拖放要走十几帧，动态体会在重力下掉走，落点就偏了。 */
  var B=null;
  if(o.mode==='promote'){
    var g0=GD(o.base);
    g0.pop=0;
    freeLetter(g0, W*0.5, H*0.40, 0, 0, true);
    B=promoteFreeLetter(g0);
    for(var k=0;k<o.pre.length;k++){
      var gp=GD(o.pre[k]);gp.pop=0;
      freeLetter(gp, B.x+260, B.y, 0, 0, true);
      attach(B, gp);
    }
  }else{
    var ix=null;
    for(var i=0;i<WHOLE_PRESETS.length;i++)if(WHOLE_PRESETS[i].name===o.preset)ix=i;
    if(ix==null)return {err:'no preset '+o.preset};
    B=spawnWhole(WHOLE_PRESETS[ix], W*0.5, H*0.40);
  }
  if(!B)return {err:'no body'};
  window.__B=B;
  if(B.mb)Matter.Body.setStatic(B.mb,true);
  B.fixed=true;
  var src=window[o.srcVar];
  if(!src||!src.el)return {err:'no dock letter '+o.srcVar};
  var r=src.el.getBoundingClientRect();
  return {ok:1,sx:r.left+r.width/2,sy:r.top+r.height/2,
          bx:Math.round(B.x),by:Math.round(B.y),
          family:B.family,mem:(B.mem||[]).map(function(g){return g.type;}),
          srcState:src.state};}"""

DUMP = """(o)=>{
  var B=window.__B;
  if(!B)return {err:'no body'};
  var want=o.want;
  var mem=[],seen=[];
  for(var i=0;i<(B.mem||[]).length;i++){
    var g=B.mem[i];
    mem.push({t:g.type,disp:g.el?g.el.style.display:'noel',
              sx:(g.sx==null?null:Math.round(g.sx*10)/10),
              sy:(g.sy==null?null:Math.round(g.sy*10)/10),
              inBody:!!g.body,state:g.state||null});
  }
  var gl=[],recs=[];
  for(var j=0;j<(B.glyphs||[]).length;j++){
    var gg=B.glyphs[j];
    if(seen.indexOf(gg)>=0)continue;seen.push(gg);
    var rec=null;
    if(gg.el){var r=gg.el.getBoundingClientRect();
      rec=[Math.round(r.left+r.width/2),Math.round(r.top+r.height/2),
           Math.round(r.width),Math.round(r.height)];}
    var item={t:gg.type,disp:gg.el?gg.el.style.display:'noel',
              sx:(gg.sx==null?null:Math.round(gg.sx*10)/10),
              sy:(gg.sy==null?null:Math.round(gg.sy*10)/10),rect:rec};
    gl.push(item);recs.push(item);
  }
  var ov=[];
  for(var a=0;a<recs.length;a++)for(var b=a+1;b<recs.length;b++){
    var A=recs[a].rect,Bb=recs[b].rect;
    if(!A||!Bb)continue;
    var dx=Math.abs(A[0]-Bb[0]),dy=Math.abs(A[1]-Bb[1]);
    var ox=(A[2]+Bb[2])/2-dx,oy=(A[3]+Bb[3])/2-dy;
    if(ox>2&&oy>2)ov.push([recs[a].t,recs[b].t,Math.round(ox),Math.round(oy)]);
  }
  var tgt=null;
  for(var k=0;k<mem.length;k++)if(mem[k].t===want)tgt=mem[k];
  return {family:B.family,memTypes:mem.map(function(x){return x.t;}),mem:mem,
          glyphs:gl,overlap:ov,target:tgt};}"""


def ready(r):
    r.page.wait_for_function(
        "typeof spawnWhole==='function' && typeof attach==='function'"
        " && typeof freeLetter==='function' && typeof promoteFreeLetter==='function'",
        timeout=30000)
    r.page.wait_for_timeout(250)


def drag_and_drop(r, src, dst, steps=14):
    """真鼠标：从 src 按下去 → 分 steps 移到 dst → 松手（每步推 1 帧）。"""
    r.page.mouse.move(src[0], src[1])
    r.page.mouse.down()
    r.tick(2)
    for i in range(1, steps + 1):
        x = src[0] + (dst[0] - src[0]) * i / steps
        y = src[1] + (dst[1] - src[1]) * i / steps
        r.page.mouse.move(x, y)
        r.tick(1)
    r.page.mouse.up()
    r.tick(12)


def run_arm(r, label, want, spec, src_var):
    r.reload()
    ready(r)
    s = safe(r.build, SETUP, dict(spec, srcVar=src_var))
    if s.get("err") or s.get("__exc__"):
        say("[%s] SETUP FAIL %s" % (label, json.dumps(s, ensure_ascii=False)))
        return {"verdict": ["SETUP_FAIL"]}
    r.tick(10)
    drag_and_drop(r, (s["sx"], s["sy"]), (s["bx"], s["by"]))
    d = safe(r.probe, DUMP, {"want": want})
    tgt = d.get("target")
    verdict = []
    if tgt is None:
        verdict.append("mem 里没有目标字母（根本没并入）")
    else:
        if tgt.get("disp") == "none":
            verdict.append("消失(hidden)")
        elif tgt.get("sx") is None or tgt.get("sy") is None:
            verdict.append("未排版(sx/sy=None)")
        else:
            verdict.append("已排版(sx=%s)" % tgt.get("sx"))
        hit = [o for o in d.get("overlap", []) if want in (o[0], o[1])]
        if hit:
            verdict.append("重叠%s" % json.dumps(hit, ensure_ascii=False))
    say("[%s] setup=%s" % (label, json.dumps(s, ensure_ascii=False)))
    say("[%s] family=%s memTypes=%s" % (label, d.get("family"), d.get("memTypes")))
    for g in d.get("glyphs", []):
        mark = " <<<" if g.get("t") == want else ""
        say("[%s]    glyph t=%-3s disp=%-6s sx=%-8s sy=%-8s rect=%s%s"
            % (label, g.get("t"), g.get("disp"), g.get("sx"), g.get("sy"), g.get("rect"), mark))
    for m in d.get("mem", []):
        if m.get("t") == want:
            say("[%s]    mem   t=%-3s disp=%-6s sx=%-8s sy=%-8s state=%s"
                % (label, m.get("t"), m.get("disp"), m.get("sx"), m.get("sy"), m.get("state")))
    say("[%s] overlap=%s" % (label, json.dumps(d.get("overlap"), ensure_ascii=False)))
    say("[%s] VERDICT = %s" % (label, " / ".join(verdict)))
    return {"verdict": verdict, "dump": d, "setup": s}


ARMS = [
    ("E1 mv + 真拖q", "q", {"mode": "preset", "preset": "mv", "pre": []}, "qO"),
    ("E2 自由m+M + 真拖q", "q", {"mode": "promote", "base": "m", "pre": ["M"]}, "qO"),
    ("E3 mv + 真拖M", "M", {"mode": "preset", "preset": "mv", "pre": []}, "M2O"),
    ("E4 mc² + 真拖q(已知未覆盖)", "q", {"mode": "preset", "preset": "mc²", "pre": []}, "qO"),
]


def main():
    res = {}
    with Rig(html=HTML, viewport=(1400, 900)) as r:
        for label, want, spec, src in ARMS:
            res[label] = run_arm(r, label, want, spec, src)
        say("pageerrors = %s" % json.dumps(r.pageerrors[:5], ensure_ascii=False))
        say("rig errors = %s" % json.dumps(safe(r.errors), ensure_ascii=False))
    say("E2E_DIAG_DONE")
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(LINES) + "\n")
    print("---- SUMMARY(%s) ----" % OUT)
    for k, v in res.items():
        print("%-30s %s" % (k, " / ".join(v["verdict"])))


main()
