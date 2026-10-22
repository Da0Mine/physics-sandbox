# -*- coding: utf-8 -*-
"""_diag_r135_merge.py —— 只读取证：多质量字母并入「family 2」公式体后是否**重叠**。

候选：`1791296885048`「把 M、m、v 放在一起后互相重叠」（未判定）。
       同族还有 `1791087650098`「v 可堆叠在 G、M 后面」、`1791264593293`「μg+g 无法组合出 M」。

## 读码得到的可疑点（★不是结论，只是要找的靶子）
`layoutBody(B)`（index.html L6079~6114）里，两条分支对「额外的质量字母」处理**不一致**：
  · `family===0`（纯质量堆叠 M+m）：
        for(...) if(isMass(B.mem[mq])&&B.mem[mq]!==base) num.push(...)  ← 每一个质量都排进去
  · `family===2`（含 v / r / ½ 的一般分支，`isFrac` 为假时）：
        num=[base]; if(vG) push vG; if(vCount>=2) push sq;            ← **没有** extras 循环
⇒ 若一个 family-2 的体里还有第二个质量字母（如 m + M + v），它拿不到 `sx/sy`
   （`layoutRun → placeRun` 只写 `num` 里的），而 `refresh()` 末尾又把
   `B.glyphs = tokList(B)` 里**所有**字母当有效字形 ⇒ 那个字母停在**体心**
   = 用户看到的「互相重叠」。
★ 与之对照：`3 ½mv²` 的 mem 是 [½,v,v]，**没有**第二个质量字母 ⇒ 修不修都不该受影响。

## 量尺（末态 + 绝对量）
  G0  前提：体造出来了、`B.family===2`、且 `B.glyphs` 里确实有两个质量字母
  G1  每个 glyph 都有**有限**的 `sx/sy`（`null/undefined` ⇒ 根本没被排版 = 停在体心）
  G2  两个质量字母的**视觉中心**（DOM rect）不重叠：水平间距 ≥ 各自半宽之和 × 0.6
  G3  同一条链的对照臂：「只并质量」（family 0，m+M）必须并排 —— 若它也重叠，
       说明量尺本身坏了，不能归因于 family 2 分支
  G4  全程无 pageerror / rig 异常

用法：`python _diag_r135_merge.py [index.html]`
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
M = {}


def safe(fn, *a, **k):
    try:
        return fn(*a, **k)
    except Exception as e:
        return {"__exc__": "%s: %s" % (type(e).__name__, e)}


# 造体：preset 名 + 依次并入的字符
BUILD = """(o)=>{
  var ix=null;
  for(var i=0;i<WHOLE_PRESETS.length;i++)if(WHOLE_PRESETS[i].name===o.preset)ix=i;
  if(ix==null)return {err:'no preset'};
  var B=spawnWhole(WHOLE_PRESETS[ix], W*0.5, H*0.35);
  window.__B=B;
  var added=[];
  for(var k=0;k<o.chars.length;k++){
    var g=GD(o.chars[k]);
    if(!g)return {err:'no glyph '+o.chars[k]};
    g.pop=0;
    freeLetter(g, B.x+240, B.y, 0, 0, true);
    attach(B, g);
    added.push(o.chars[k]);
  }
  return {ok:1,added:added,x:Math.round(B.x),y:Math.round(B.y),
          family:B.family, mem:(B.mem||[]).length};}"""

DUMP = """()=>{
  var B=window.__B;
  if(!B)return {err:'no body'};
  var out={family:B.family, frac:!!B.frac, mem:(B.mem||[]).map(function(g){return g.type;}),
           n:(B.glyphs||[]).length, g:[], massN:0};
  for(var i=0;i<(B.glyphs||[]).length;i++){
    var g=B.glyphs[i];
    var isMassG=!!(g.type==='m'||g.type==='M');
    if(isMassG)out.massN++;
    var rec=null;
    if(g.el){var r=g.el.getBoundingClientRect();
      rec=[Math.round(r.left+r.width/2),Math.round(r.top+r.height/2),
           Math.round(r.width),Math.round(r.height)];}
    out.g.push({t:g.type, sx:(g.sx==null?null:Math.round(g.sx*10)/10),
                sy:(g.sy==null?null:Math.round(g.sy*10)/10),
                disp:g.el?g.el.style.display:'noel', rect:rec, isMass:isMassG});
  }
  // 两两重叠检测（只看视觉矩形）
  out.overlap=[];
  for(var a=0;a<out.g.length;a++)for(var b=a+1;b<out.g.length;b++){
    var A=out.g[a].rect,Bb=out.g[b].rect;
    if(!A||!Bb)continue;
    var dx=Math.abs(A[0]-Bb[0]), dy=Math.abs(A[1]-Bb[1]);
    var ox=(A[2]+Bb[2])/2-dx, oy=(A[3]+Bb[3])/2-dy;
    if(ox>2&&oy>2)out.overlap.push([out.g[a].t,out.g[b].t,Math.round(ox),Math.round(oy)]);
  }
  return out;}"""


def ready(r):
    r.page.wait_for_function(
        "typeof spawnWhole==='function' && typeof attach==='function' && typeof freeLetter==='function'",
        timeout=30000)
    r.page.wait_for_timeout(250)


def run_arm(r, label, preset, chars):
    r.reload()
    ready(r)
    b = safe(r.build, BUILD, {"preset": preset, "chars": chars})
    r.tick(20)
    d = safe(r.probe, DUMP)
    print("[%s] build=%s" % (label, json.dumps(b, ensure_ascii=False)))
    print("[%s] family=%s frac=%s mem=%s n=%s massN=%s"
          % (label, d.get("family"), d.get("frac"), d.get("mem"), d.get("n"), d.get("massN")))
    for g in d.get("g", []):
        print("[%s]    t=%-3s sx=%-8s sy=%-8s disp=%-8s rect=%s"
              % (label, g.get("t"), g.get("sx"), g.get("sy"), g.get("disp"), g.get("rect")))
    print("[%s] overlap=%s" % (label, json.dumps(d.get("overlap"), ensure_ascii=False)))
    return {"build": b, "dump": d}


def main():
    with Rig(html=HTML, viewport=(1400, 900)) as r:
        # 对照臂：只并质量（family 0）—— 若这条也重叠 ⇒ 量尺坏
        M["ctrl_mass_only"] = run_arm(r, "对照 M+m", "mv", ["M"])   # mv 体 m+ v ... 见下
        # 真对照：造一个只有质量字母的体
        M["ctrl_mass_only2"] = run_arm(r, "对照 m+M", "ma", ["M"])
        # 目标臂：family2 体（m+v）再并一个 M
        M["t_mv_M"] = run_arm(r, "目标 mv+M", "mv", ["M"])
        # 再来一个：family2 体再并一个 m
        M["t_mv_m"] = run_arm(r, "目标 mv+m", "mv", ["m"])
        # family2 + 两个额外质量
        M["t_mv_Mm"] = run_arm(r, "目标 mv+M+m", "mv", ["M", "m"])
        print("pageerrors = %s" % json.dumps(r.pageerrors[:5], ensure_ascii=False))
        print("rig errors = %s" % json.dumps(safe(r.errors), ensure_ascii=False))
    print("MERGE_DIAG_DONE")


main()
