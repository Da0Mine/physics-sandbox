# -*- coding: utf-8 -*-
"""_probe_r143z33_mgflow.py —— 用户真实操作序列的端到端验收（bug 1792157366474 第二层）。

用户 2026-11-25：「我修改完数值后再拼，会导致左上角出现一些符号，然后这边也没正确显示」。

两层真因：
  ① `tokenSeq` family-1 用 `B.mem.length` 判括号 ⇒ attach 把 massG 也 push 进 mem
     ⇒ 手工拼的 mg 排成 `m(g+)`（已在 z31 修）
  ② `promoteFreeLetter` 造的体**没有 Matter 刚体**，却仍走自算通道积分 vy
     ⇒ 从高处落地时 vy 超 SHATTER_SPEED ⇒ `shatter(B,'split')` 体被销毁、
       字母变回游离态 ⇒ 用户看到「拼好的没了 + 画面冒出符号」

判据：
  Q1 改参数后（promote 造的无刚体体）与 m 合并，glyphs 必须是 [m,g]（不是 m(g+)）
  Q2 合并体从高处下落落地后**仍在 bodies 里**（不再被撞碎）
  Q3 落地后没有游离字母（freeL 为空）
  Q4 负对照：**有刚体**的体撞墙仍会碎（证明修复没把撞碎功能一起关掉）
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
  /* Q1/Q2/Q3：改参数 → 拼 mg → 高处落下 */
  clearAll();
  var g=GD('g'); g.pop=0; g.sx=0; g.sy=0; freeLetter(g,600,300,0,0,1);
  var B=promoteFreeLetter(g);            /* ← 「改参数」那一步 */
  var m=GD('m'); m.pop=0; m.sx=0; m.sy=0; freeLetter(m,602,300,0,0,1);
  var tgt=findMergeTarget(m);
  if(tgt)attach(tgt,m);
  try{ syncGlyphs(); render(); }catch(e){}
  out.q1 = {glyphs:(B.glyphs||[]).map(function(x){return x.type;}),
            mem:(B.mem||[]).map(function(x){return x.type;}),
            hasMb:!!B.mb};
  var destroyedAt=-1;
  for(var i=0;i<120;i++){
    try{ stepPhysics(1/60); }catch(e){}
    if(bodies.indexOf(B)<0){ destroyedAt=i; break; }
  }
  out.q2 = {destroyedAt:destroyedAt, stillIn:bodies.indexOf(B)>=0, y:Math.round(B.y)};
  out.q3 = {freeN: freeL.filter(function(d){return !d.dead;}).length};

  /* Q4 负对照：**有 mb 的体**撞墙仍会碎 —— 证明修复没把撞碎功能一起关掉。
     产品里没有可直接调用的「造 W 体」入口（形状走 TOOL.shape 的交互流程），
     所以这里给同一个合并体**临时挂一个 Matter 刚体**，再高速撞墙：
     修法的判据是 `if(B.mb && ...)`，只要 mb 存在，旧行为必须原样复现。 */
  clearAll();
  var g2=GD('g'); g2.pop=0; g2.sx=0; g2.sy=0; freeLetter(g2,300,300,0,0,1);
  var B2=promoteFreeLetter(g2);
  var m2=GD('m'); m2.pop=0; m2.sx=0; m2.sy=0; freeLetter(m2,302,300,0,0,1);
  if(findMergeTarget(m2))attach(B2,m2);
  var fakeMb=null;
  try{
    /* MW 是模块内私有变量，**先 ensureMatter() 才可见**（实测：不调它 typeof MW==='undefined'）。 */
    if(typeof ensureMatter==='function')ensureMatter();
    if(typeof Matter!=='undefined'&&Matter.Bodies&&typeof MW!=='undefined'&&MW&&MW.engine){
      fakeMb=Matter.Bodies.rectangle(300,300,60,40);
      Matter.Composite.add(MW.engine.world,fakeMb);
      B2.mb=fakeMb;
    }
  }catch(e){ out.q4Err=String(e); }
  out.q4={hasMb:!!B2.mb};
  /* ★2026-11-25：z37 起合并给 0.7s 豁免（治「刚拼好落地就碎」）⇒ 负对照要先过豁免期，
     否则量到的是豁免而不是「撞碎功能还在」。 */
  if(B2) B2.fragGrace=0;
  if(B2.mb){
    var gone=false;
    for(var j=0;j<90;j++){
      try{ stepPhysics(1/60); }catch(e){}
      if(bodies.indexOf(B2)<0){ gone=true; break; }
    }
    out.q4.shatteredWithMb = gone;
  }
  return out;
}"""
with sync_playwright() as pw:
    br=pw.chromium.launch(); pg=br.new_page(viewport={"width":1200,"height":900})
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(TARGET.as_uri()); pg.wait_for_timeout(900)
    r=pg.evaluate(S); br.close()

q1, q2, q3, q4 = r["q1"], r["q2"], r["q3"], r["q4"]
print("  Q1 glyphs=%s mem=%s mb=%s" % (q1["glyphs"], q1["mem"], q1["hasMb"]))
print("  Q2 销毁帧=%s 仍在=%s y=%s" % (q2["destroyedAt"], q2["stillIn"], q2["y"]))
print("  Q3 游离字母=%s" % q3["freeN"])
print("  Q4 有刚体=%s 撞墙碎=%s" % (q4.get("hasMb"), q4.get("shatteredWithMb")))
chk("Q1 改参数后合并，glyphs == [m,g]（不是 m(g+)）",
    q1["glyphs"] == ["m","g"], "实得 %s" % q1["glyphs"])
chk("Q2 无刚体合并体落地后**仍在 bodies**（不再被撞碎）",
    q2["stillIn"] and q2["destroyedAt"] == -1,
    "destroyedAt=%s stillIn=%s" % (q2["destroyedAt"], q2["stillIn"]))
chk("Q3 落地后**没有游离字母**（不会冒出符号）",
    q3["freeN"] == 0, "游离 %d 个" % q3["freeN"])
chk("Q4 负对照：**有 mb 的体**撞墙仍会碎（没把撞碎功能关掉）",
    q4.get("hasMb") is True and q4.get("shatteredWithMb") is True,
    "hasMb=%s shattered=%s" % (q4.get("hasMb"), q4.get("shatteredWithMb")))
chk("Q5 无 JS 异常", not errs, "无" if not errs else errs[:2])

print("================================\nR143Z33: pass=%d fail=%d" % (OK, len(FAILED)))
print("R143Z33_ALL_OK:", not FAILED)
sys.exit(0 if not FAILED else 1)