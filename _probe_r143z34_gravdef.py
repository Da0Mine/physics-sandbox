# -*- coding: utf-8 -*-
"""_probe_r143z34_gravdef.py —— 面板里改 g 的数值后，值必须真的存下来并被克隆继承。

用户 2026-11-25 第三轮：「调节了数值的 g 和 m 就拼不起来了」。
真因：`applyParam` 的 `key==='grav'` 分支**漏了 `charDefWrite`** —— 同族（vsize/vang/asize/
aang/qcharge）都有「dock 单例记进 CHAR_DEF」的处理，唯独 grav 只改了全局 GRAV，
字符自己没记住 ⇒ 从面板拖出的 g 克隆拿不到改过的值。

判据：
  G1 dock 里的 g 改 grav ⇒ CHAR_DEF['g'].grav 记下来了
  G2 从面板拖出的克隆 charDefFill 之后**带上了**这个值（gravField == 改后的值）
  G3 世界里那个 g 改 grav ⇒ 写回它自己（paramLetter.grav）
  G4 全局 GRAV 照改（R71⑬ 的语义没被推翻）
  G5 改过数值的 g 与 m 仍能合成 mg，且 glyphs == [m,g]
"""
import pathlib, sys, json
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
  var out={};
  var VAL=1200;
  /* ① dock 里的 g */
  clearAll();
  var gDock=GD('g'); gDock.state='dock';
  var tmpB=promoteFreeLetter(gDock);
  var bi=bodies.indexOf(tmpB); if(bi>=0)bodies.splice(bi,1); gDock.body=null;
  try{ openParams(tmpB, gDock); }catch(e){ out.openErr=String(e); }
  applyParam(tmpB, PARAM_DEFS.grav, VAL);
  out.g1 = {charDef: (typeof CHAR_DEF!=='undefined'&&CHAR_DEF['g'])?CHAR_DEF['g'].grav:null,
            gravGlobal: GRAV};

  /* ② 从面板拖出的克隆 */
  var t2=GD('g'); t2.cat=1; t2.pop=0; t2.state='grab'; t2.body=null;
  t2.wx=600; t2.wy=400; t2.w=F*0.7; t2.h=F;
  charDefFill(t2);
  out.g2 = {gravField: t2.grav};

  /* ③ 世界里那个 g 改 grav */
  clearAll();
  var gW=GD('g'); gW.pop=0; gW.sx=0; gW.sy=0; freeLetter(gW,600,400,0,0,1);
  var BW=promoteFreeLetter(gW);
  try{ openParams(BW, gW); }catch(e){}
  applyParam(BW, PARAM_DEFS.grav, 2000);
  out.g3 = {letterGrav: gW.grav, bodyGrav: BW.grav};
  out.g4 = {gravGlobal: GRAV};

  /* ⑤ 改过数值的 g + m 能否拼 */
  clearAll();
  var g2b=GD('g'); g2b.pop=0; g2b.sx=0; g2b.sy=0; freeLetter(g2b,600,400,0,0,1);
  var Bg=promoteFreeLetter(g2b);
  applyParam(Bg, PARAM_DEFS.grav, VAL);
  var m=GD('m'); m.pop=0; m.sx=0; m.sy=0; freeLetter(m,602,400,0,0,1);
  var tgt=findMergeTarget(m);
  out.g5 = {found:!!tgt, can:tgt?canMerge(tgt,m):null};
  if(tgt)attach(tgt,m);
  out.g5.glyphs=(Bg.glyphs||[]).map(function(x){return x.type;});
  out.g5.mem=(Bg.mem||[]).map(function(x){return x.type;});
  /* G7：**所有字符型参数**在 dock 里改后都要记进 CHAR_DEF（不只 grav）——
     用户第三轮暴露的是 grav，但同族审计发现 m/M/r/μ/B/E/I 七项**全都没记**
     （只有 q 是对的）⇒ 「面板里改了数值、拖出来还是默认值」是一整族缺陷。 */
  var cases=[
    {ch:'m',key:'mass',val:3,field:'mass'},
    {ch:'M',key:'massM',val:5,field:'massCap'},
    {ch:'r',key:'scale',val:2,field:'scaleParam'},
    {ch:'μ',key:'frict',val:0.5,field:'frict'},
    {ch:'B',key:'bz',val:2,field:'Bz'},
    {ch:'E',key:'eacc',val:500,field:'eacc'},
    {ch:'I',key:'iacc',val:500,field:'iacc'},
    {ch:'q',key:'qcharge',val:2,field:'qCharge'}
  ];
  out.g7=[];
  cases.forEach(function(c){
    clearAll();
    var d=GD(c.ch); if(!d){out.g7.push({ch:c.ch,ok:false,why:'no glyph'});return;}
    d.state='dock';
    var B=promoteFreeLetter(d);
    if(!B){out.g7.push({ch:c.ch,ok:false,why:'promote null'});return;}
    var bi=bodies.indexOf(B); if(bi>=0)bodies.splice(bi,1); d.body=null;
    try{ openParams(B,d); }catch(e){}
    var spec=PARAM_DEFS[c.key];
    if(!spec){out.g7.push({ch:c.ch,ok:false,why:'no spec'});return;}
    applyParam(B,spec,c.val);
    var t2=GD(c.ch); t2.cat=1; t2.pop=0; t2.state='grab'; t2.body=null;
    charDefFill(t2);
    out.g7.push({ch:c.ch, key:c.key, want:c.val, got:t2[c.field],
                 ok:(t2[c.field]===c.val)});
  });
  return out;
}"""
with sync_playwright() as pw:
    br=pw.chromium.launch(); pg=br.new_page(viewport={"width":1200,"height":900})
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(TARGET.as_uri()); pg.wait_for_timeout(900)
    r=pg.evaluate(S); br.close()

g1,g2,g3,g4,g5 = r["g1"],r["g2"],r["g3"],r["g4"],r["g5"]
print("  G1 CHAR_DEF=%s GRAV=%s" % (g1["charDef"], g1["gravGlobal"]))
print("  G2 克隆 gravField=%s" % g2["gravField"])
print("  G3 字母 grav=%s 体 grav=%s" % (g3["letterGrav"], g3["bodyGrav"]))
print("  G4 GRAV=%s" % g4["gravGlobal"])
print("  G5 glyphs=%s mem=%s" % (g5.get("glyphs"), g5.get("mem")))
chk("G1 dock 改 grav ⇒ CHAR_DEF['g'].grav 记下来了",
    g1["charDef"] == 1200, "实得 %s" % g1["charDef"])
chk("G2 面板拖出的克隆**继承**了改过的值",
    g2["gravField"] == 1200, "实得 %s" % g2["gravField"])
chk("G3 世界里的 g 改 grav ⇒ 写回它自己",
    g3["letterGrav"] == 2000 and g3["bodyGrav"] == 2000,
    "letter=%s body=%s" % (g3["letterGrav"], g3["bodyGrav"]))
chk("G4 全局 GRAV 照改（R71⑬ 语义不变）",
    g4["gravGlobal"] == 2000, "实得 %s" % g4["gravGlobal"])
chk("G5 改过数值的 g 仍能与 m 合成 mg，且 glyphs == [m,g]",
    g5.get("found") and g5.get("glyphs") == ["m","g"],
    "found=%s glyphs=%s" % (g5.get("found"), g5.get("glyphs")))
bad7=[x for x in r.get("g7",[]) if not x.get("ok")]
chk("G7 **所有字符型参数**（m/M/r/μ/B/E/I/q）在面板改后都能被克隆继承",
    len(r.get("g7",[])) == 8 and not bad7,
    "不通过的: %s" % bad7 if bad7 else "8/8")
chk("G6 无 JS 异常", not errs, "无" if not errs else errs[:2])

print("================================\nR143Z34: pass=%d fail=%d" % (OK, len(FAILED)))
print("R143Z34_ALL_OK:", not FAILED)
sys.exit(0 if not FAILED else 1)