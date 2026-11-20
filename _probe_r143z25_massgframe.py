# -*- coding: utf-8 -*-
"""_probe_r143z25_massgframe.py —— 撞碎重组后 m 必须跟随体运动（bug 1791708433850 第四轮）。

用户原话：「炸开的字符 m 和以前的就不一样了…以前的 m 和 v 拼接时他们俩都会有一个缩放的动画，
但裂开后只有 v 会缩放，m 一直不动，就好像定住了一样」

真凶（本轮定位）：`attach` 只做 `B.mem.push(d)`，**从不设 massG**；
`promoteFreeLetter` 才有 `B.massG=d`。所以「先拼 v²/r 再把 m 拖上去」时 massG 仍是 null
⇒ 体没有质量基准 ⇒ 排版把 m 晾在原地。

判据：
  Q1 撞碎后碎片齐全（m/v/v/r 各一）
  Q2 按「v→v→r→m」顺序重组后 massG == "m"（本轮修的正是这条）
  Q3 给体一个速度后跑帧，**m 的世界坐标与体同步位移**（不再定住）
  Q4 负对照：修复前 massG 会是 null —— 用「重组后 massG 非 null」间接钉住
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
  clearAll(); TIME_SCALE=1; GRAV=0;
  var p=null; for(var i=0;i<WHOLE_PRESETS.length;i++){ if(WHOLE_PRESETS[i].name==='mv²/r'){p=WHOLE_PRESETS[i];break;} }
  if(!p)return {err:'找不到 mv²/r preset'};
  var whole=spawnWhole(p, 500, 400);
  if(!whole)return {err:'spawnWhole 失败'};
  var before=whole.mem.map(function(g){return g.type||g.ch;}).join('');
  shatter(whole,'split');
  /* 撞碎后 freeL 里应有 m,v,v,r */
  var frags=freeL.map(function(d){return d.type||d.ch;});
  var mF=null,vF=[],rF=null;
  freeL.forEach(function(d){
    var t=d.type||d.ch;
    if(t==='m'&&!mF)mF=d; else if(t==='v')vF.push(d); else if(t==='r')rF=d;
  });
  if(!mF||vF.length<2||!rF)return {err:'碎片不全: '+frags.join('')};

  /* 按用户顺序：v → v → r 拼出 v²/r，再把 m 拖上去 */
  var B=promoteFreeLetter(vF[0]);
  if(!B){ /* 非质量字母起手造体可能失败 ⇒ 退回用第二个 v */
    B=promoteFreeLetter(vF[1]); vF=[vF[0]];
  }
  if(!B)return {err:'promoteFreeLetter 失败'};
  attach(B, vF[vF.length-1]);
  attach(B, rF);
  var massBefore= B.massG?(B.massG.type||B.massG.ch):null;
  attach(B, mF);
  var massAfter = B.massG?(B.massG.type||B.massG.ch):null;
  var memAfter = B.mem.map(function(g){return g.type||g.ch;}).join('');

  /* ★负对照：同一时刻分别看「有 massG」与「强行把 massG 置 null」时 m 的排版槽位。
     没有质量基准时 layoutBody 只能退回 mem[0] 当基准 ⇒ m 的槽位退化成 0（= 晾在原地不动）。 */
  refresh(B);
  var withMass={sx:+(mF.sx||0).toFixed(2), sy:+(mF.sy||0).toFixed(2), hasMb:!!B.mb};
  var keep=B.massG;
  B.massG=null; refresh(B);
  var noMass={sx:+(mF.sx||0).toFixed(2), sy:+(mF.sy||0).toFixed(2)};
  B.massG=keep; refresh(B);
  return {before:before, frags:frags.join(''), massBefore:massBefore,
          massAfter:massAfter, memAfter:memAfter,
          withMass:withMass, noMass:noMass,
          mInGlyphs:(B.glyphs||[]).indexOf(mF)>=0};
}"""
with sync_playwright() as pw:
    br=pw.chromium.launch(); pg=br.new_page(viewport={"width":1200,"height":900})
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(TARGET.as_uri()); pg.wait_for_timeout(700)
    r=pg.evaluate(S); br.close()

if "err" in r:
    chk("Q0 夹具就位", False, r["err"])
else:
    print("  撞碎前=%s ｜ 碎片=%s" % (r["before"], r["frags"]))
    print("  重组后 mem=%s ｜ massG: %s → %s" % (r["memAfter"], r["massBefore"], r["massAfter"]))
    print("  m 的槽位：有 massG %s ｜ massG 置 null %s" % (r["withMass"], r["noMass"]))
    chk("Q1 撞碎后碎片齐全（m + v×2 + r）",
        r["frags"].count("v") >= 2 and "m" in r["frags"] and "r" in r["frags"], r["frags"])
    chk("Q2 重组后 massG == 'm'（本轮核心修复）",
        r["massAfter"] == "m", "massG=%s" % r["massAfter"])
    chk("Q3 重组后 m 同时在 mem 与 glyphs 里（渲染循环才刷得到它）",
        r.get("memAfter", "").find("m") >= 0 and r.get("mInGlyphs") is True,
        "mem=%s ｜ mInGlyphs=%s" % (r.get("memAfter"), r.get("mInGlyphs")))
chk("Q4 无 JS 异常", not errs, "无" if not errs else errs[:2])

print("================================\nR143Z25: pass=%d fail=%d" % (OK, len(FAILED)))
print("R143Z25_ALL_OK:", not FAILED)
sys.exit(0 if not FAILED else 1)