# -*- coding: utf-8 -*-
"""_probe_r143z38_structglyph.py —— 合并后结构字形不得残留（左上角「（）+」堆叠）。

用户 2026-11-25：「将 m 和 g 拼接后界面左上角会出现（）+ 的符号堆叠」。

真因：`ensureSt` 与 `tokenSeq` **口径不一致** ——
  `tokenSeq` 已按「不含 massG 的有效字母」判括号（m+g 只有 1 个 ⇒ 平排 mg），
  而 `ensureSt` 仍用 `B.mem.length>=2`（mem=[m,g] ⇒ 2）⇒ `live('open'/'plus'/'close')`
  照样把「(」「+」「)」创建并挂进 `B.glyphs`；
  `tokenSeq` 的 fin 不含它们 ⇒ refresh 末尾只遍历 mem/massG 去隐藏，结构字形没人管
  ⇒ 三个字形停在 (0,0) 堆着 = 左上角的「（）+」。

判据：
  Q1 mg 合并后：体的 `st` 里没有活着的 open/plus/close
  Q2 左上角（x<80, y<80）没有任何**可见**的 .char
  Q3 60 帧后仍然干净（不会因为物理/重排又冒出来）
  Q4 负对照：真正的 m(g+gμ) 括号**必须照常存在且可见**（没把括号功能一起关掉）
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
  function mkFree(ch,x,y){
    var d=GD(ch); d.pop=0;d.sx=0;d.sy=0; d.wx=x;d.wy=y;d.state='free';
    if(freeL.indexOf(d)<0)freeL.push(d); placeLetter(d); return d;
  }
  function topLeftVisible(){
    var a=[];
    document.querySelectorAll('.char').forEach(function(e){
      var r=e.getBoundingClientRect();
      if(r.width>0&&r.height>0&&getComputedStyle(e).display!=='none'&&r.x<80&&r.y<80){
        a.push({ch:(e.textContent||'').trim(), x:Math.round(r.x), y:Math.round(r.y)});
      }
    });
    return a;
  }
  /* ① mg 手工合并 */
  clearAll();
  var m=mkFree('m',600,420); var Bm=promoteFreeLetter(m);
  var g=mkFree('g',605,420); attach(Bm,g);
  try{ syncGlyphs(); render(); }catch(e){}
  var liveStruct=[];
  for(var k in Bm.st){
    if(!Bm.st.hasOwnProperty(k))continue;
    var sg=Bm.st[k];
    if(!sg||sg.dead)continue;
    var disp=sg.el?getComputedStyle(sg.el).display:null;
    if(disp!=='none')liveStruct.push({k:k, ch:(sg.type||sg.ch), disp:disp});
  }
  out.q1={mem:(Bm.mem||[]).map(function(x){return x.type;}).join(''),
          glyphs:(Bm.glyphs||[]).map(function(x){return x.type;}).join(''),
          liveStruct:liveStruct};
  out.q2=topLeftVisible();
  for(var i=0;i<60;i++){ try{ stepPhysics(1/60); }catch(e){} }
  try{ syncGlyphs(); render(); }catch(e){}
  out.q3=topLeftVisible();
  out.q3body=bodies.indexOf(Bm)>=0;

  /* ② 负对照：m(g+gμ) 的括号必须在 */
  clearAll();
  var pr=WHOLE_PRESETS.filter(function(p){return p.name==='m(g+gμ)';})[0];
  var W=spawnWhole(pr,600,420);
  try{ syncGlyphs(); render(); }catch(e){}
  var st=[];
  for(var k2 in W.st){
    if(!W.st.hasOwnProperty(k2))continue;
    var s2=W.st[k2];
    if(!s2||s2.dead)continue;
    st.push({k:k2, inGlyphs:(W.glyphs||[]).indexOf(s2)>=0,
             disp:s2.el?getComputedStyle(s2.el).display:null});
  }
  out.q4={glyphs:(W.glyphs||[]).map(function(x){return x.type;}).join(''), st:st};
  return out;
}"""
with sync_playwright() as pw:
    br=pw.chromium.launch(); pg=br.new_page(viewport={"width":1200,"height":900})
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(TARGET.as_uri()); pg.wait_for_timeout(900)
    r=pg.evaluate(S); br.close()

q1,q2,q3,q4 = r["q1"], r["q2"], r["q3"], r["q4"]
print("  Q1 mem=%s glyphs=%s liveStruct=%s" % (q1["mem"], q1["glyphs"], q1["liveStruct"]))
print("  Q2 左上角: %s" % (q2,))
print("  Q3 60帧后: %s (体在=%s)" % (q3, r.get("q3body")))
print("  Q4 m(g+gμ): glyphs=%s st=%s" % (q4["glyphs"], q4["st"]))
chk("Q1 mg 合并后没有活着的 open/plus/close 结构字形",
    q1["mem"] == "gm" and q1["glyphs"] == "mg" and len(q1["liveStruct"]) == 0,
    "liveStruct=%s" % q1["liveStruct"])
chk("Q2 左上角没有任何可见的 .char", len(q2) == 0, "%s" % q2)
chk("Q3 60 帧后仍干净（不会重排又冒出来）", len(q3) == 0 and r.get("q3body") is True, "%s" % q3)
live4 = [x for x in q4["st"] if x["inGlyphs"] and x["disp"] != "none"]
chk("Q4 负对照：真正的 m(g+gμ) 括号**照常存在且可见**",
    any(x["k"] == "open" for x in live4) and any(x["k"] == "plus" for x in live4)
    and any(x["k"] == "close" for x in live4),
    "st=%s" % q4["st"])
chk("Q5 无 JS 异常", not errs, "无" if not errs else errs[:2])

print("================================\nR143Z38: pass=%d fail=%d" % (OK, len(FAILED)))
print("R143Z38_ALL_OK:", not FAILED)
sys.exit(0 if not FAILED else 1)