# -*- coding: utf-8 -*-
"""诊断：逐预设召唤，检查公式体每个字形是否都**经过排布**（sx/sy 有值）。
动机：1791304943366「动能方程的2被抛下了」——怀疑 hasHalf 体系里那个 '2'(st.h2)
      没被 layoutFrac 排布 ⇒ sx/sy 保持 0 ⇒ 停在体心/漂到别处 = 看起来「被抛下」。
口径：召唤 → 稳定 0.8s → 逐个字形读 {type, text, sx, sy, rect, rel-to-body}。
只报 DONE，不入册。
"""
import os, json
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.join(HERE, "index.html").replace("\\", "/")

DUMP = """(ix)=>{
  var B=null;
  for(var i=bodies.length-1;i>=0;i--){ if(bodies[i].massG||bodies[i].mem.length) {B=bodies[i];break;} }
  if(!B)return {none:true};
  var gs=[];
  for(var k=0;k<B.glyphs.length;k++){
    var g=B.glyphs[k], r=g.el?g.el.getBoundingClientRect():null;
    gs.push({t:g.type, txt:(g.el?g.el.textContent:null),
             stk:!!g.stk, sx:(g.sx==null?null:+g.sx.toFixed(1)), sy:(g.sy==null?null:+g.sy.toFixed(1)),
             disp:(g.el?getComputedStyle(g.el).display:null),
             rel:r?{x:Math.round(r.left-B.x),y:Math.round(r.top-B.y),w:Math.round(r.width),h:Math.round(r.height)}:null});
  }
  return {name:(function(){for(var j=0;j<WHOLE_PRESETS.length;j++){
            var p=WHOLE_PRESETS[j];
            if(p.mass===(B.massG&&B.massG.type)&&p.mem.length===B.mem.length)return p.name;}return '?';})(),
          Bx:Math.round(B.x), By:Math.round(B.y), hw:Math.round(B.hw), hh:Math.round(B.hh),
          frac:!!B.frac, fam:B.family, vCount:B.vCount, rCount:B.rCount,
          hasHalf:!!B.hasHalf, hasR:!!B.hasR, bar:(B.st.bar?[+B.st.bar.sx.toFixed(1),+B.st.bar.sy.toFixed(1)]:null),
          glyphs:gs};
}"""

def main():
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": 1260, "height": 900})
        pg.add_init_script("try{localStorage.setItem('sandbox_ui_mode','desktop')}catch(e){}")
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL)
        pg.wait_for_function("typeof openSettings === 'function'", timeout=30000)
        pg.wait_for_timeout(600)
        names = pg.evaluate("()=>WHOLE_PRESETS.map(p=>p.name)")
        for ix in range(len(names)):
            pg.evaluate("()=>{ if(typeof closeFormulaMenu==='function')closeFormulaMenu();"
                        " var i=bodies.length; for(var k=0;k<i;k++){try{dissolveBody?dissolveBody(bodies[k]):0;}catch(e){}} }")
            pg.evaluate("()=>{ openFormulaMenu(); }")
            pg.wait_for_timeout(200)
            pg.click('.fmitem[data-ix="%d"]' % ix)
            pg.wait_for_timeout(800)
            d = pg.evaluate(DUMP, ix)
            if d.get("none"):
                print("--- ix=%d %s --- 召唤后找不到公式体（bodies=%d）" % (ix, names[ix], pg.evaluate("()=>bodies.length")))
                continue
            unplaced = [g for g in d.get("glyphs", []) if g["sx"] is None or g["sy"] is None]
            hidden = [g for g in d.get("glyphs", []) if g["disp"] == "none"]
            print("--- ix=%d %s ---" % (ix, names[ix]))
            print("   ", json.dumps({k: d.get(k) for k in ("frac", "fam", "vCount", "rCount", "hasHalf", "hw", "hh", "bar")},
                                    ensure_ascii=False))
            for g in d.get("glyphs", []):
                mark = ""
                if g["sx"] is None or g["sy"] is None:
                    mark = "  <== 未排布!"
                if g["disp"] == "none":
                    mark += "  <== 隐藏"
                print("     %-4s txt=%-3s stk=%-5s sx=%-7s sy=%-7s rel=%s%s"
                      % (g["t"], g["txt"], g["stk"], g["sx"], g["sy"],
                         (str(g["rel"]) if g["rel"] else "null"), mark))
            if unplaced or hidden:
                print("     !! 未排布 %d 个 / 隐藏 %d 个" % (len(unplaced), len(hidden)))
        print("pageerror:", errs)
        b.close()
    print("DIAG_R134_PRESETS DONE")

main()
