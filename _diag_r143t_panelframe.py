# -*- coding: utf-8 -*-
"""_diag_r143t_panelframe.py —— 为什么 `1792157366474` 的面板还是没出现？（先量，别猜）

跑法：python _diag_r143t_panelframe.py <编号> <毫秒>
输出：那一刻 elementFromPoint 命中什么、派发右键后 menuBody/menuLetter 是什么、
      openParams 能不能调、#pbox 有没有 on 类、面板矩形多大。
"""
import io
import json
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
SHORT = sys.argv[1] if len(sys.argv) > 1 else "1792157366474"
MS = float(sys.argv[2]) if len(sys.argv) > 2 else 3000.0

# 录屏
import glob
p = glob.glob(os.path.join(HERE, "bug_reports", "json", SHORT + "_*.json"))[0]
d = json.load(io.open(p, encoding="utf-8"))
rec = d["rec"]
frames = rec["frames"]
meta = rec["meta"]
k = min(range(len(frames)), key=lambda i: abs((frames[i].get("t") or 0) - MS))

# 面板计划（复用渲染器里的同一份实现）
sys.path.insert(0, HERE)
import importlib.util
spec = importlib.util.spec_from_file_location("mkv", os.path.join(HERE, "_mk_bug_video.py"))
src = io.open(os.path.join(HERE, "_mk_bug_video.py"), encoding="utf-8").read()
src = src.replace("\nmain()\n", "\n")          # 别让它跑整批渲染
ns = {"__file__": os.path.join(HERE, "_mk_bug_video.py"), "__name__": "_mk_bug_video_diag"}
exec(compile(src, "_mk_bug_video.py", "exec"), ns)
plan = ns["panel_plan"](rec, frames, len(frames))
print("帧 #%d t=%.1fms  计划=%s" % (k, frames[k].get("t") or 0, plan[k]))

pagehtml = io.open(os.path.join(HERE, "index.html"), encoding="utf-8").read() \
    + "\n<script>\n" + io.open(os.path.join(HERE, "_repro_loader.js"), encoding="utf-8").read() + "\n</script>\n"

with sync_playwright() as pw:
    b = pw.chromium.launch()
    pg = b.new_page(viewport={"width": int(meta["W"]), "height": int(meta["H"])})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.set_content(pagehtml, wait_until="domcontentloaded")
    pg.wait_for_function("() => !!(window.__repro && window.__repro.buildFrame)", timeout=60000)
    pg.evaluate("()=>{SB=window.__repro;SB.pause();try{SB.setUIMode('desktop')}catch(e){}}")
    out = pg.evaluate("""(a)=>{
      var R=a.rec, k=a.k;
      SB.buildFrame({meta:R.meta}, R.frames[k]);
      /* ★顺序与 `_mk_bug_video.py` 的 JS_STEP 一致：先 syncGlyphs（写 freeL 的 wx/wy），再谈面板 */
      try { if (typeof syncGlyphs==='function') syncGlyphs(); } catch(e){}
      try { if (typeof render==='function') render(); } catch(e){}
      var U=a.plan;
      if(!U) return {plan:null};
      /* ★★**与渲染器同一个入口** `SB.ctxAt`（一份实现）—— 别在这里再抄一遍命中逻辑 */
      var r = SB.ctxAt(U);
      var pb=document.getElementById('pbox');
      r.plan=U;
      r.pboxOn = pb?pb.classList.contains('on'):null;
      r.pboxRect = pb?JSON.stringify(pb.getBoundingClientRect()):null;
      r.prows = document.querySelectorAll('#prows *').length;
      r.paramTitle = ((document.querySelector('#pbox .ptitle')||{}).textContent)||null;
      r.freeL = (typeof freeL!=='undefined')?freeL.length:null;
      if (r.B && typeof openParams==='function') {
        openParams(r.B, r.L||null);
        var pb2=document.getElementById('pbox');
        r.pboxOnAfter = pb2?pb2.classList.contains('on'):null;
        r.prowsAfter = document.querySelectorAll('#prows *').length;
        r.paramTitleAfter = ((document.querySelector('#pbox .ptitle')||{}).textContent)||null;
      }
      /* ★B/L 是产品对象（循环引用），**不许**回传 Python —— 只回传标量 */
      r.kindB = r.B ? (r.B.kind || 'body') : null;
      r.chL = r.L ? (r.L.ch || '?') : null;
      r.Ltype = r.L ? String(r.L.type) : null;
      r.Lstate = r.L ? String(r.L.state) : null;
      r.Lwx = r.L ? Math.round(r.L.wx||0) : null;
      r.Lwy = r.L ? Math.round(r.L.wy||0) : null;
      r.paramDefN = (r.B ? (function(){ try{ return (r.L? paramDefForLetter(r.B,r.L) : paramDef(r.B)).length; }catch(e){ return 'err:'+e.message; } })() : null);
      r.paramDefBody = (r.B ? (function(){ try{ return paramDef(r.B).length; }catch(e){ return 'err:'+e.message; } })() : null);
      /* ★兜底尝试：不要字母、只开**体**面板 —— 看能不能至少出一块面板 */
      if (r.B) {
        try {
          openParams(r.B, null);
          var pb3=document.getElementById('pbox');
          r.bodyPanelOn = pb3?pb3.classList.contains('on'):null;
          r.bodyProws = document.querySelectorAll('#prows *').length;
          r.bodyTitle = ((document.querySelector('#pbox .ptitle')||{}).textContent)||null;
        } catch(e) { r.bodyPanelErr = e.message; }
      }
      delete r.B; delete r.L;
      return r;
    }""", {"rec": {"meta": meta, "frames": frames}, "k": k, "plan": plan[k]})
    print("测量：", json.dumps(out, ensure_ascii=False)[:1100])
    print("页内错误：", errs[:3])
    b.close()
