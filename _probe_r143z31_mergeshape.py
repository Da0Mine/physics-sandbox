# -*- coding: utf-8 -*-
"""_probe_r143z31_mergeshape.py —— 逐个组合体：手工合并 vs 预设，排版必须一致。

用户 2026-11-25：「找找是不是还有其他的组合体也是这样，按理说要能组合」。
bug 1792157366474 的根因是 `tokenSeq` 的 family-1 分支用 `B.mem.length` 判断要不要加括号，
而 attach 把 massG 也 push 进了 mem ⇒ 手工合并被误判成「要加括号」⇒ 排出 m(g+) 的残缺式。
本判据对 WHOLE_PRESETS 里**每一个**组合体做同一条对照：
   A 臂（基准）：spawnWhole(预设) 的 glyphs 序列
   B 臂（玩家路径）：逐个字母 freeLetter + attach 拼出来
   要求两臂的 glyphs 序列 **逐项相等**，且 hw 相差 ≤2px。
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
  function alpha(ch){
    var d=GD(ch); if(!d)return null;
    d.pop=0; d.sx=0; d.sy=0; d.state='free';
    return d;
  }
  function put(d,x,y){
    d.wx=x; d.wy=y;
    if(freeL.indexOf(d)<0)freeL.push(d);
    placeLetter(d);
  }
  function glyphsOf(B){
    if(!B)return null;
    try{ syncGlyphs(); render(); }catch(e){}
    return (B.glyphs||[]).map(function(g){return g.type||g.ch;});
  }
  var res=[];
  for(var p=0;p<WHOLE_PRESETS.length;p++){
    var pre=WHOLE_PRESETS[p];
    var row={name:pre.name, mass:pre.mass, mem:(pre.mem||[]).join('')};
    /* A 臂 */
    clearAll();
    var A=spawnWhole(pre,600,400);
    row.preset={glyphs:glyphsOf(A), hw:A?Math.round(A.hw):null, hh:A?Math.round(A.hh):null};
    /* B 臂：先放质量，再逐个并入 mem */
    clearAll();
    var x0=600, y0=400;
    var md=alpha(pre.mass);
    if(!md){ row.err='mass 字母造不出来'; res.push(row); continue; }
    put(md,x0,y0);
    var B=promoteFreeLetter(md);
    if(!B){ row.err='promote 失败'; res.push(row); continue; }
    var step=[];
    (pre.mem||[]).forEach(function(ch){
      var d=alpha(ch);
      if(!d){ step.push(ch+':noGlyph'); return; }
      put(d,B.x,B.y);
      var ok=false;
      try{ ok=attach(B,d); }catch(e){ step.push(ch+':throw'); return; }
      step.push(ch+':'+(ok?'ok':'REJECT'));
    });
    row.steps=step;
    row.manual={glyphs:glyphsOf(B), hw:B?Math.round(B.hw):null, hh:B?Math.round(B.hh):null};
    row.manualMem=(B.mem||[]).map(function(g){return g.type;}).join('');
    res.push(row);
  }
  return res;
}"""
with sync_playwright() as pw:
    br=pw.chromium.launch(); pg=br.new_page(viewport={"width":1200,"height":900})
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(TARGET.as_uri()); pg.wait_for_timeout(900)
    rows=pg.evaluate(S); br.close()

print("  组合体               预设 glyphs        手工 glyphs        判定")
for r in rows:
    if r.get("err"):
        chk("C %s" % r["name"], False, r["err"]); continue
    a=(r["preset"] or {}).get("glyphs") or []
    b=(r["manual"] or {}).get("glyphs") or []
    same = (a == b)
    reject = [s for s in (r.get("steps") or []) if "REJECT" in s or "throw" in s or "noGlyph" in s]
    hwok = abs(((r["preset"] or {}).get("hw") or 0) - ((r["manual"] or {}).get("hw") or 0)) <= 2
    print("  %-18s %-18s %-18s %s" % (r["name"], "".join(a), "".join(b),
          "OK" if (same and not reject) else ("形状不同" if not same else "有字母被拒")))
    chk("C %-10s 手工合并 == 预设（含无被拒字母）" % r["name"],
        same and not reject,
        "preset=%s manual=%s steps=%s mem=%s" % (a, b, r.get("steps"), r.get("manualMem")))
    chk("C %-10s 包围盒一致（|Δhw|≤2）" % r["name"], hwok,
        "preset.hw=%s manual.hw=%s" % ((r["preset"] or {}).get("hw"), (r["manual"] or {}).get("hw")))
chk("C-LAST 无 JS 异常", not errs, "无" if not errs else errs[:2])

print("================================\nR143Z31: pass=%d fail=%d" % (OK, len(FAILED)))
print("R143Z31_ALL_OK:", not FAILED)
sys.exit(0 if not FAILED else 1)