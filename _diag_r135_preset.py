# -*- coding: utf-8 -*-
"""_diag_r135_preset.py —— 只读取证：整套「公式示例」预设的字形完整性。

针对候选（未判定/待验证，但同族出现 4 次，值得先量）：
  `1791304943366` 动能方程里的 2 被抛下
  `1791140680703` / `1791140295847` 动能方程加入 a 后异常、2 可与 mv 融合
  `1791296885048` 把 M、m、v 放在一起后互相重叠

## 为什么量「字形完整性 + 拖拽后是否跟手」
`½mv²` 的物理表示是 `mem:[HALF,'v','v']`，但它**显示**成 `½`(分子 1/分母 2) + `mv²`。
分母那个「2」是合成字形 `B.st.h2`（`setF` 里的 `live('h2','2')`），
在 `refresh()` 的 frac 分支里被单独 push 进 `B.glyphs`。
⇒ 「2 被抛下」的可能形态只有三种，**都能量**：
   (a) `B.st.h2` 根本没进 `B.glyphs`（⇒ 它不跟体走 = 留在原地）
   (b) 进了 `B.glyphs` 但 `sx/sy` 没被 layoutFrac 写过（⇒ 停在体心，视觉上错位）
   (c) 拖拽后 `slot()` 预测位置与实际 DOM 位置不符（⇒ 跟丢）

## 量尺（末态 + 绝对量）
  Q0  前提：预设造出来了（`B.mem.length>0`），且体没死
  Q1  `B.glyphs` 里每个 glyph 的 `slot(B,g)` 与 `g.wx/g.wy` **逐字**对账，最大偏差 ≤ 3px
  Q2  体在 `B.glyphs` 里的字母**一个都不能**出现在 `freeL`（自由字母）里
  Q3  分母「2」(`B.st.h2`) 必须在 `B.glyphs` 里，且 y 在分数线**下方**
  Q4  拖拽 200px 后上面三条仍然成立（这是用户场景：拖着公式走）
  Q5  全程无 pageerror / rig 异常

用法：`python _diag_r135_preset.py [index.html]`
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


FIND = ("(a)=>{ for(var i=0;i<WHOLE_PRESETS.length;i++){"
        "if(WHOLE_PRESETS[i].name===a)return i;} return -1; }")

SPAWN = ("(a)=>{var ix=null;for(var i=0;i<WHOLE_PRESETS.length;i++)"
         "if(WHOLE_PRESETS[i].name===a)ix=i;"
         "if(ix==null)return {err:'no preset '+a};"
         "var B=spawnWhole(WHOLE_PRESETS[ix], W/2, H/2);"
         "window.__B=B;return {ok:1,x:Math.round(B.x),y:Math.round(B.y)};}")

# 字形对账：slot() 是产品自己的「体坐标 -> 世界坐标」唯一换算（含 th/sc）
AUDIT = """()=>{
  var B=window.__B;
  if(!B)return {err:'no body'};
  if(B.dead)return {err:'body dead'};
  var out={n:(B.glyphs||[]).length, types:[], maxErr:0, worst:null,
           inFree:[], hasH2:false, h2InGlyphs:false, barY:null, h2Y:null,
           frac:!!B.frac, mem:(B.mem||[]).length,
           h2sx:B.st&&B.st.h2?Math.round(B.st.h2.sx*10)/10:null,
           h2sy:B.st&&B.st.h2?Math.round(B.st.h2.sy*10)/10:null,
           barc:B.st&&B.st.bar?1:0, lives:B.livesSet||null};
  for(var i=0;i<(B.glyphs||[]).length;i++){
    var g=B.glyphs[i];
    out.types.push(g.type||g.ch||'?');
    if(g===B.st.h2)out.h2InGlyphs=true;
    var p=slot(B,g);
    var ex=Math.hypot((g.wx||0)-p.x,(g.wy||0)-p.y);
    if(ex>out.maxErr){out.maxErr=ex;out.worst=(g.type||'?');}
    if(freeL.indexOf(g)>=0)out.inFree.push(g.type||'?');
  }
  out.maxErr=Math.round(out.maxErr*100)/100;
  if(B.st&&B.st.h2){out.hasH2=true;out.h2Y=Math.round(B.st.h2.sy*10)/10;}
  if(B.st&&B.st.bar)out.barY=Math.round(B.st.bar.sy*10)/10;
  return out;}"""


def ready(r):
    r.page.wait_for_function(
        "typeof spawnWhole==='function' && typeof slot==='function' && typeof freeL!=='undefined'",
        timeout=30000)
    r.page.wait_for_timeout(250)


NAMES = ["mv²", "½mv²", "mv²/r", "GMm/r²", "2GM/c²", "mc²", "m(g+gμ)", "mg", "ma"]


def main():
    with Rig(html=HTML, viewport=(1400, 900)) as r:
        pg = r.page
        report = {}
        for nm in NAMES:
            r.reload()
            ready(r)
            sp = safe(r.build, SPAWN, nm)
            if not isinstance(sp, dict) or not sp.get("ok"):
                print("[%s] spawn FAIL %s" % (nm, json.dumps(sp, ensure_ascii=False)))
                report[nm] = {"spawn": sp}
                continue
            r.tick(30)
            a1 = safe(r.probe, AUDIT)
            # 拖走 200px（模拟用户拖着公式走）
            r.probe("()=>{window.__ptrDown=true;grab.kind='body';grab.obj=window.__B;"
                    "grab.gx=0;grab.gy=0;grab.glx=0;grab.gly=0;grab.lx=window.__B.x;"
                    "grab.ly=window.__B.y;grab.t=0;grab.svx=0;grab.svy=0;"
                    "grab.start=window.__B.x;grab.axis=null;grab.arc=null;"
                    "pointer.x=window.__B.x;pointer.y=window.__B.y;return 1;}")
            r.drag_to(int(sp["x"]) + 200, int(sp["y"]) - 90, 60)
            r.tick(120)
            a2 = safe(r.probe, AUDIT)
            r.probe("()=>{window.__ptrDown=false;grab.kind=null;grab.obj=null;return 1;}")
            report[nm] = {"before": a1, "after": a2}
            e1 = a1.get("maxErr", a1.get("err"))
            e2 = a2.get("maxErr", a2.get("err"))
            print("[%-8s] before: n=%s maxErr=%s worst=%s h2InGlyphs=%s barY=%s h2Y=%s inFree=%s"
                  % (nm, a1.get("n"), e1, a1.get("worst"), a1.get("h2InGlyphs"),
                     a1.get("barY"), a1.get("h2Y"), a1.get("inFree")))
            print("[%-8s] after : n=%s maxErr=%s worst=%s h2InGlyphs=%s barY=%s h2Y=%s inFree=%s"
                  % (nm, a2.get("n"), e2, a2.get("worst"), a2.get("h2InGlyphs"),
                     a2.get("barY"), a2.get("h2Y"), a2.get("inFree")))
            print("[%-8s] types : %s" % (nm, a1.get("types")))
        M["report"] = report
        M["pageerrors"] = r.pageerrors[:5]
        print("pageerrors = %s" % json.dumps(r.pageerrors[:5], ensure_ascii=False))
        err = safe(r.errors)
        print("rig errors = %s" % json.dumps(err, ensure_ascii=False))
    print("PRESET_DIAG_DONE")


main()
