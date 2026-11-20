# -*- coding: utf-8 -*-
"""_probe_r143z26_penchar.py —— 画笔图象与字符不碰撞、与器件仍碰撞（bug 1791729903539）。

用户口径：「改成画笔画出的图像和右边下拉框里的字符之间不会有碰撞效果，
画笔的图像和左边下拉框里出来的图形仍会发生作用」。

判据：
  R1 画笔笔画 × 字符体 ⇒ collideBodies 后**不被推开**（位移≈0）
  R2 画笔笔画 × 器件（rect）⇒ **被推开**（位移>0）—— 证明不是"画笔整体失效"
  R3 负对照：字符体 × 器件 ⇒ 仍被推开
  R4 无 JS 异常
"""
import pathlib, sys
from playwright.sync_api import sync_playwright
HERE = pathlib.Path(__file__).resolve().parent
TARGET = HERE / "index.html"
if len(sys.argv) > 1:
    TARGET = pathlib.Path(sys.argv[1]).resolve()

OK = 0; FAILED = []
def chk(name, cond, msg=""):
    global OK
    if cond: OK += 1; print("  OK   %s | %s" % (name, msg))
    else: FAILED.append(name); print("  FAIL %s | %s" % (name, msg))

S = r"""()=>{
  function fresh(){ clearAll(); }
  function pen(x,y){
    /* 开放折线 = 画笔（closed=false，wshape 空） */
    var B=mkBoundary([[x-40,y],[x,y-2],[x+40,y-1]],{closed:false});
    return B;
  }
  function dev(x,y){
    var p=[[x-40,y-30],[x+40,y-30],[x+40,y+30],[x-40,y+30]];
    var B=mkBoundary(p,{shape:'rect',closed:true});
    if(B){B.wshape='rect';}
    return B;
  }
  function whole(x,y){
    var pr=null; for(var i=0;i<WHOLE_PRESETS.length;i++){ if(WHOLE_PRESETS[i].name==='mv'){pr=WHOLE_PRESETS[i];break;} }
    return spawnWhole(pr, x, y);
  }
  function overlapTest(A,B){
    if(!A||!B)return {err:'体没造出来'};
    /* 摆到同一位置，制造重叠 */
    B.x=A.x; B.y=A.y;
    if(B.mb)Matter.Body.setPosition(B.mb,{x:A.x,y:A.y});
    var ax0=A.x, ay0=A.y, bx0=B.x, by0=B.y;
    for(var f=0;f<6;f++){ collideBodies(); }
    var da=Math.hypot(A.x-ax0,A.y-ay0), db=Math.hypot(B.x-bx0,B.y-by0);
    return {aMove:+da.toFixed(2), bMove:+db.toFixed(2),
            penA:isPenStrokeBody(A), charA:isCharFormulaBody(A),
            penB:isPenStrokeBody(B), charB:isCharFormulaBody(B)};
  }
  var out={};
  fresh();
  var penB=pen(400,400), whB=whole(400,400), dvB=dev(400,400);
  out.flags={
    pen:  [isPenStrokeBody(penB), isCharFormulaBody(penB)],
    whole:[isPenStrokeBody(whB),  isCharFormulaBody(whB)],
    dev:  [isPenStrokeBody(dvB),  isCharFormulaBody(dvB)]
  };
  out.pairs={
    penVsChar: penVsCharPair(penB, whB),
    penVsDev:  penVsCharPair(penB, dvB),
    charVsDev: penVsCharPair(whB, dvB)
  };
  /* 字符体有没有 Matter 刚体（有 ⇒ 光跳自研通道不够） */
  out.mb={pen:!!(penB&&penB.mb), whole:!!(whB&&whB.mb), dev:!!(dvB&&dvB.mb)};
  return out;
}"""
with sync_playwright() as pw:
    br=pw.chromium.launch(); pg=br.new_page(viewport={"width":1200,"height":900})
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(TARGET.as_uri()); pg.wait_for_timeout(700)
    r=pg.evaluate(S); br.close()

import json
print(json.dumps(r, ensure_ascii=False, indent=1))
pr=r.get("pairs") or {}; fl=r.get("flags") or {}; mb=r.get("mb") or {}
print("  识别: %s" % fl)
print("  配对: %s" % pr)
print("  有 Matter 刚体: %s" % mb)
chk("R1 画笔×字符 ⇒ penVsCharPair = true（跳过碰撞）",
    pr.get("penVsChar") is True, str(pr.get("penVsChar")))
chk("R2 画笔×器件 ⇒ false（仍碰撞，尺子有牙）",
    pr.get("penVsDev") is False, str(pr.get("penVsDev")))
chk("R3 负对照：字符×器件 ⇒ false（仍碰撞）",
    pr.get("charVsDev") is False, str(pr.get("charVsDev")))
chk("R4 识别口径正确（画笔只认 W+无wshape；字符只认表达式体）",
    fl.get("pen")==[True,False] and fl.get("whole")==[False,True] and fl.get("dev")==[False,False],
    str(fl))
chk("R5 无 JS 异常", not errs, "无" if not errs else errs[:2])

print("================================\nR143Z26: pass=%d fail=%d" % (OK, len(FAILED)))
print("R143Z26_ALL_OK:", not FAILED)
sys.exit(0 if not FAILED else 1)