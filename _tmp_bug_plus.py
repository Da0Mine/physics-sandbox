# -*- coding: utf-8 -*-
"""_tmp_bug_plus.py —— 只读探针：公式预设 `m(g+gμ)` 在世界里到底显示成什么（用户 bug 1791043250702
「你确定这公式打字打对了吗？+跑哪了」）。

同时把 10 个预设的「排版 token 串」与「实际可见字形」并排打出来 —— 用来判断那条 bug 属于
「排版口径」还是「显示口径」，以及在 R135b 之后是否仍然存在。
只报 DONE，不改产品、不入册。
"""
import json
import sys

sys.path.insert(0, r"D:\Workbuddy 工作文件\2026-09-03-15-20-58")
from _rig import Rig  # noqa: E402

JS = r"""(ix)=>{
  clearAll();
  var B=spawnWhole(WHOLE_PRESETS[ix], 700, 420);
  if(!B) return {err:'no body'};
  var seq=[];
  try{ seq=tokenSeq(B).map(function(g){return (g&&(g.ch||g.type))||'?';}); }catch(e){ seq=['ERR:'+e]; }
  var shown=[];
  var chars=document.querySelectorAll('#cv ~ * .char, .char');
  for(var i=0;i<chars.length;i++){
    var el=chars[i], g=el._letterRef||el._glyph||null;
    if(!el.textContent) continue;
    shown.push(el.textContent);
  }
  // 只取本体的字形：通过 B.glyphs / B.mem 的对象身份
  function tag(g){ if(!g) return null; return g.ch||g.type||'?'; }
  var gl=(B.glyphs||[]).map(function(g){return {
      ch:tag(g), inMem:(B.mem||[]).indexOf(g)>=0,
      disp:(g.el&&g.el.style)?g.el.style.display:null,
      op:(g.el&&g.el.style)?g.el.style.opacity:null,
      x:(g.el&&g.el.style)?g.el.style.left:null};});
  return {name:WHOLE_PRESETS[ix].name, tex:WHOLE_PRESETS[ix].tex,
          family:B.family, mem:(B.mem||[]).map(tag),
          seq:seq, glyphs:gl, allShown:shown};
}"""

with Rig(html="index.html", viewport=(1400, 900)) as r:
    for ix in range(10):
        r.page.evaluate("()=>{try{setUIMode('desktop');applyUIModeClasses();}catch(e){}}")
        d = r.probe(JS, ix)
        print("=" * 90)
        print("[%d] %s" % (ix, d.get("name")))
        print("    tex   =", d.get("tex"))
        print("    family=", d.get("family"), " mem=", d.get("mem"))
        print("    seq   =", "".join([str(x) for x in d.get("seq") or []]))
        disp = []
        for g in d.get("glyphs") or []:
            hidden = (g["disp"] == "none")
            disp.append("%s%s" % (g["ch"], "(隐)" if hidden else ""))
        print("    显示   =", " ".join(disp))
    print("\npageerrors =", r.pageerrors)
print("BUGPLUS_DONE")
