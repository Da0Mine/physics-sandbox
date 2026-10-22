# -*- coding: utf-8 -*-
"""_diag_r135_misc.py —— 只读取证：**不设置 family 标记的字母**并入「字符组成的体」后会怎样。

候选：`1791105218810`「Q 拖进公式会消失、公式不变」（状态 = **待修复**，产品内 L18166）。
       录屏（`bug_reports/json/1791105218810_8839012d-...json`）显示用户**连拖 3 次 q**
       到画布中部（≈666,395 / 665,377 / 700,389），每次都消失 ⇒ 反复重试。
       ★该录屏 `frames with bs non-empty = 0`（R133i 之前的录制盲区）⇒ 看不出目标体是哪种公式。

## 靶子（读码得到，★不是结论）
字符面板 17 个字母里，只有 8 个会设置 family 标记：
  g→hasG  a→hasA  v→hasV  r→hasR  ½→hasHalf  μ→hasMu  c→hasC  G→hasGrav
剩下 **7 个（t / B / E / q / I / k / x）不设任何标记**（`setF` L5739~5750）。
于是它们在「字符体」里有两条**互不一致**的路：
  · `tokenSeq(B)`：family 0 只 push **质量**（L5848~5850）⇒ 这 7 个字母**不进 glyphs**，
    而 `refresh()` 末尾「不在 glyphs 里的 mem 一律 display:none」（L6270~6272）⇒ **消失**；
    但 family 2 分支**会** push 它们（L5867~5878，只跳 r / 去重 v）⇒ 留在 glyphs 里。
  · `layoutBody(B)`：family 0/2 的 `num` 只装 base / vG / **额外质量** / sq
    （L6104~6123，R135 刚把「额外质量」补进 family 2）⇒ 那 7 个字母**拿不到 sx/sy**。
⇒ 同一个字母，在 family 2 里「显形但不排版 = 叠在体心」，在 family 0 里「直接隐藏 = 消失」。
   `1791105218810` 报的「消失」对应 family 0 / frac 那条；叠在体心对应 family 2 那条。

## 量尺（末态 + 绝对量）
  M0  前提：体造出来了（无 err）、`B.mem` 里确实含目标字母
  M1  **可见性**：目标字母所在 status 二分 —— `disp==='none'` ⇒ **消失**（用户报的那种）
  M2  **排版**：目标字母 `sx/sy` 必须是有限数，且**与体心有一段落差**（>2px）
      —— `sx==null` / `sx≈0 且 sy≈0` ⇒ 根本没被 `placeRun` 写过 = 停在体心
  M3  **重叠**：目标字母的 DOM 矩形与**同体其它字形**两两不重叠（同 `_diag_r135_merge.py` 口径）
  M4  对照臂：`mg`（family 1，走 `layoutBracket` = 全量 `tokenSeq`）必须 **可见 + 已排版 + 无重叠**
      —— 若它也坏，说明量尺本身不能用来归因
  M5  全程无 pageerror / rig 异常

用法：`python _diag_r135_misc.py [index.html]`
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
OUT = sys.argv[2] if len(sys.argv) > 2 else "_diag_r135_misc.log"
M = {}
LINES = []


def say(s):
    LINES.append(s)
    print(s)


def safe(fn, *a, **k):
    try:
        return fn(*a, **k)
    except Exception as e:
        return {"__exc__": "%s: %s" % (type(e).__name__, e)}


# 造体：'promote' 模式 = 自由字母原地提升成体（family 0 的唯一入口）；
#        'preset'  模式 = 走 WHOLE_PRESETS 那 10 个预设。
BUILD = """(o)=>{
  var B=null;
  if(o.mode==='promote'){
    var g0=GD(o.base);
    if(!g0)return {err:'no base glyph '+o.base};
    g0.pop=0;
    freeLetter(g0, W*0.5, H*0.35, 0, 0, true);
    B=promoteFreeLetter(g0);
    if(!B){var bg=W*0.5,byy=H*0.35;B=BODY(bg,byy);}
  }else{
    var ix=null;
    for(var i=0;i<WHOLE_PRESETS.length;i++)if(WHOLE_PRESETS[i].name===o.preset)ix=i;
    if(ix==null)return {err:'no preset '+o.preset};
    B=spawnWhole(WHOLE_PRESETS[ix], W*0.5, H*0.35);
  }
  if(!B)return {err:'no body'};
  window.__B=B;
  var first={family:B.family,mem:(B.mem||[]).length};
  var added=[];
  for(var k=0;k<o.chars.length;k++){
    var g=GD(o.chars[k]);
    if(!g)return {err:'no glyph '+o.chars[k]};
    g.pop=0;
    freeLetter(g, B.x+240, B.y, 0, 0, true);
    attach(B, g);
    added.push(o.chars[k]);
  }
  return {ok:1,mode:o.mode,first:first,added:added,x:Math.round(B.x),y:Math.round(B.y),
          family:B.family,mem:(B.mem||[]).map(function(g){return g.type;})};}"""

DUMP = """(o)=>{
  var B=window.__B;
  if(!B)return {err:'no body'};
  var want=o.want;
  var out={family:B.family,frac:!!B.frac,kind:B.kind||null,
           mem:(B.mem||[]).map(function(g){return g.type;}),
           n:(B.glyphs||[]).length,g:[],dup:0,target:null,overlap:[]};
  /* ★去重（**按对象身份**）+ 记录 rect：`promoteFreeLetter` 造的体里 `massG` 同时在 `mem` 里
     ⇒ `tokenSeq` 会把**同一个对象** push 两遍；不去重就会把同一个 DOM 元素报成"两个字形重叠"
     （改前实测的假红 `["m","m",42,48]`）。★不能按 type 去重：`mv²` 里两个 v 是不同对象。 */
  var uniq=[],seen=[];
  for(var i=0;i<(B.glyphs||[]).length;i++){
    var g=B.glyphs[i];
    if(!g)continue;
    if(seen.indexOf(g)>=0){out.dup++;continue;}
    seen.push(g);
    var rec=null;
    if(g.el){var r=g.el.getBoundingClientRect();
      rec=[Math.round(r.left+r.width/2),Math.round(r.top+r.height/2),
           Math.round(r.width),Math.round(r.height)];}
    var o2={t:g.type,sx:(g.sx==null?null:Math.round(g.sx*10)/10),
            sy:(g.sy==null?null:Math.round(g.sy*10)/10),
            disp:g.el?g.el.style.display:'noel',rect:rec};
    uniq.push(o2);out.g.push(o2);
    if(g.type===want)out.target=o2;
  }
  if(!out.target){
    // 目标字母不在 glyphs 里 —— 直接看 mem 里那个元素的显示状态
    for(var m=0;m<(B.mem||[]).length;m++){
      if(B.mem[m].type===want){
        out.target={t:want,inGlyphs:false,disp:B.mem[m].el?B.mem[m].el.style.display:'noel',
                    sx:(B.mem[m].sx==null?null:Math.round(B.mem[m].sx*10)/10),
                    sy:(B.mem[m].sy==null?null:Math.round(B.mem[m].sy*10)/10)};
        break;
      }
    }
  }else out.target.inGlyphs=true;
  for(var a=0;a<uniq.length;a++)for(var b=a+1;b<uniq.length;b++){
    var A=uniq[a].rect,Bb=uniq[b].rect;
    if(!A||!Bb)continue;
    var dx=Math.abs(A[0]-Bb[0]),dy=Math.abs(A[1]-Bb[1]);
    var ox=(A[2]+Bb[2])/2-dx, oy=(A[3]+Bb[3])/2-dy;
    if(ox>2&&oy>2)out.overlap.push([uniq[a].t,uniq[b].t,Math.round(ox),Math.round(oy)]);
  }
  return out;}"""


def ready(r):
    r.page.wait_for_function(
        "typeof spawnWhole==='function' && typeof attach==='function' && typeof freeLetter==='function'"
        " && typeof promoteFreeLetter==='function'",
        timeout=30000)
    r.page.wait_for_timeout(250)


def run_arm(r, label, want, spec):
    r.reload()
    ready(r)
    b = safe(r.build, BUILD, spec)
    r.tick(20)
    d = safe(r.probe, DUMP, {"want": want})
    tgt = d.get("target")
    verdict = []
    if d.get("__exc__"):
        verdict.append("EXC")
    if tgt is None:
        verdict.append("NO_TARGET(mem 里也没有)")
    else:
        if tgt.get("disp") == "none":
            verdict.append("消失(hidden)")
        elif tgt.get("inGlyphs") is False:
            verdict.append("不在glyphs但可见")
        else:
            sx, sy = tgt.get("sx"), tgt.get("sy")
            if sx is None or sy is None:
                verdict.append("未排版(sx/sy=None)")
            elif abs(sx) < 2 and abs(sy) < 2:
                verdict.append("停在体心(sx≈sy≈0)")
            else:
                verdict.append("已排版")
        hit = [o for o in d.get("overlap", []) if want in (o[0], o[1])]
        if hit:
            verdict.append("重叠%s" % json.dumps(hit, ensure_ascii=False))
    say("[%-16s] build=%s" % (label, json.dumps(b, ensure_ascii=False)))
    say("[%-16s] family=%s frac=%s kind=%s mem=%s n=%s dup=%s"
        % (label, d.get("family"), d.get("frac"), d.get("kind"), d.get("mem"), d.get("n"),
           d.get("dup")))
    for g in d.get("g", []):
        mark = " <<<" if g.get("t") == want else ""
        say("[%-16s]    t=%-3s sx=%-8s sy=%-8s disp=%-8s rect=%s%s"
            % (label, g.get("t"), g.get("sx"), g.get("sy"), g.get("disp"), g.get("rect"), mark))
    if tgt is not None and tgt.get("inGlyphs") is False:
        say("[%-16s]    (目标不在 glyphs) disp=%s sx=%s sy=%s"
            % (label, tgt.get("disp"), tgt.get("sx"), tgt.get("sy")))
    say("[%-16s] overlap=%s" % (label, json.dumps(d.get("overlap"), ensure_ascii=False)))
    say("[%-16s] VERDICT = %s" % (label, " / ".join(verdict)))
    M[label] = {"build": b, "dump": d, "verdict": verdict}
    return verdict


ARMS = [
    # 对照臂：family 1 走 layoutBracket（全量 tokenSeq）—— 必须可见 + 已排版 + 无重叠
    ("ctrl_f1_mg_q", "q", {"mode": "preset", "preset": "mg", "chars": ["q"]}),
    ("ctrl_f1_mg_E", "E", {"mode": "preset", "preset": "mg", "chars": ["E"]}),
    # family 0（纯质量堆叠）：promote m 成体 → 并 M → 并目标字母
    ("f0_mM_q", "q", {"mode": "promote", "base": "m", "chars": ["M", "q"]}),
    ("f0_mM_E", "E", {"mode": "promote", "base": "m", "chars": ["M", "E"]}),
    ("f0_mM_t", "t", {"mode": "promote", "base": "m", "chars": ["M", "t"]}),
    ("f0_mM_I", "I", {"mode": "promote", "base": "m", "chars": ["M", "I"]}),
    # family 2（含 v）：mv 体并目标字母
    ("f2_mv_q", "q", {"mode": "preset", "preset": "mv", "chars": ["q"]}),
    ("f2_mv_E", "E", {"mode": "preset", "preset": "mv", "chars": ["E"]}),
    ("f2_mv_B", "B", {"mode": "preset", "preset": "mv", "chars": ["B"]}),
    ("f2_mv_I", "I", {"mode": "preset", "preset": "mv", "chars": ["I"]}),
    ("f2_mv_t", "t", {"mode": "preset", "preset": "mv", "chars": ["t"]}),
    ("f2_mv_k", "k", {"mode": "preset", "preset": "mv", "chars": ["k"]}),
    ("f2_mv_x", "x", {"mode": "preset", "preset": "mv", "chars": ["x"]}),
    # 分数支（½mv²）：glyphs 由 refresh 的 frac 分支显式拼 ⇒ 看目标字母的下场
    ("f2frac_half_q", "q", {"mode": "preset", "preset": "½mv²", "chars": ["q"]}),
    ("f2frac_half_E", "E", {"mode": "preset", "preset": "½mv²", "chars": ["E"]}),
    # ---- 全谱补测：10 个预设逐个 + q（找出「还有哪些体吞字母」）----
    ("p_mg_q", "q", {"mode": "preset", "preset": "mg", "chars": ["q"]}),
    ("p_ma_q", "q", {"mode": "preset", "preset": "ma", "chars": ["q"]}),
    ("p_mv2_q", "q", {"mode": "preset", "preset": "mv²", "chars": ["q"]}),
    ("p_mv2r_q", "q", {"mode": "preset", "preset": "mv²/r", "chars": ["q"]}),
    ("p_GMmr2_q", "q", {"mode": "preset", "preset": "GMm/r²", "chars": ["q"]}),
    ("p_2GMc2_q", "q", {"mode": "preset", "preset": "2GM/c²", "chars": ["q"]}),
    ("p_mc2_q", "q", {"mode": "preset", "preset": "mc²", "chars": ["q"]}),
    ("p_mggmu_q", "q", {"mode": "preset", "preset": "m(g+gμ)", "chars": ["q"]}),
    # ---- 顺序反向 / R135 原案 的回归臂 ----
    ("promote_m_q_v", "q", {"mode": "promote", "base": "m", "chars": ["q", "v"]}),
    ("promote_m_v_q", "q", {"mode": "promote", "base": "m", "chars": ["v", "q"]}),
    ("promote_m_M_v", "M", {"mode": "promote", "base": "m", "chars": ["M", "v"]}),
    ("p_mv2_M", "M", {"mode": "preset", "preset": "mv²", "chars": ["M"]}),
    ("p_mv_Mm", "M", {"mode": "preset", "preset": "mv", "chars": ["M", "m"]}),
]


def main():
    with Rig(html=HTML, viewport=(1400, 900)) as r:
        for label, want, spec in ARMS:
            run_arm(r, label, want, spec)
        say("pageerrors = %s" % json.dumps(r.pageerrors[:5], ensure_ascii=False))
        say("rig errors = %s" % json.dumps(safe(r.errors), ensure_ascii=False))
    say("MISC_DIAG_DONE")
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(LINES) + "\n")
    # 汇总
    print("---- SUMMARY(%s) ----" % OUT)
    for k, v in M.items():
        print("%-16s %s" % (k, " / ".join(v["verdict"])))


main()
