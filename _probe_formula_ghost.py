# -*- coding: utf-8 -*-
"""判据：公式跟随预览是「虚影」，落地后是「实影」（2026-12-13 用户要求）。

K1 跟随中：字母 computedStyle.opacity ≈ 0.32、filter 含 blur
K2 落地后：opacity 恢复 1、filter 为空
K3 无 JS 异常
"""
import json
import pathlib
import sys

from playwright.sync_api import sync_playwright

HERE = pathlib.Path(r"D:\Workbuddy 工作文件\2026-09-03-15-20-58")
results = []


def ck(name, ok, detail=""):
    results.append((name, ok))
    print(("OK   " if ok else "FAIL ") + name + ("  | " + detail if detail else ""))


def style_of(pg):
    return pg.evaluate("""()=>{
      var f=(typeof FORMULA_FOLLOW!=='undefined')?FORMULA_FOLLOW:null;
      var B=f&&f.B; if(!B)return null;
      var g=(B.glyphs||[])[0], e=g&&g.el; if(!e)return null;
      var cs=getComputedStyle(e);
      return {op:cs.opacity, filter:cs.filter, ch:(e.textContent||'').trim()};
    }""")


with sync_playwright() as pw:
    br = pw.chromium.launch()
    pg = br.new_page(viewport={"width": 1432, "height": 751}, has_touch=True)
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto((HERE / "index.html").as_uri())
    pg.wait_for_timeout(1500)

    # 点开公式菜单 → 点第一个公式（鼠标）
    pg.click("#ttoggle"); pg.wait_for_timeout(250)
    pg.evaluate("""()=>{var b=document.querySelector('.tbtn[data-tool="formula"]');if(b)b.click();}""")
    pg.wait_for_timeout(350)
    it = pg.evaluate("""()=>{var i=document.querySelectorAll('#fmgrid .fmitem')[0];var r=i.getBoundingClientRect();return {x:r.left+r.width/2,y:r.top+r.height/2};}""")
    pg.mouse.click(it["x"], it["y"]); pg.wait_for_timeout(200)
    pg.mouse.move(700, 330); pg.wait_for_timeout(600)

    s1 = style_of(pg)
    print("跟随中:", json.dumps(s1, ensure_ascii=False))
    ok1 = s1 and abs(float(s1["op"]) - 0.32) < 0.06 and "blur" in (s1["filter"] or "")
    ck("K1 跟随中是**虚影**（opacity≈0.32 + blur）", bool(ok1), json.dumps(s1, ensure_ascii=False)[:160])

    # 落地
    pg.mouse.click(700, 330); pg.wait_for_timeout(120)
    s2 = pg.evaluate("""()=>{
      var best=null,bd=1e9;
      for(var i=0;i<bodies.length;i++){var B=bodies[i];if(!B||B.dead||!B.mem||!B.mem.length)continue;
        var d=Math.hypot(B.x-700,B.y-330); if(d<bd){bd=d;best=B;}}
      if(!best)return null;
      var g=(best.glyphs||[])[0], e=g&&g.el; if(!e)return null;
      var cs=getComputedStyle(e);
      return {op:cs.opacity, filter:cs.filter, follow:!!best._follow, ch:(e.textContent||'').trim()};
    }""")
    print("落地后:", json.dumps(s2, ensure_ascii=False))
    ok2 = (s2 and abs(float(s2["op"]) - 1.0) < 0.06
           and (s2["filter"] or "none").strip() in ("", "none")
           and s2["follow"] is False)
    ck("K2 落地后是**实影**（opacity=1、无 blur、_follow=false）", bool(ok2), json.dumps(s2, ensure_ascii=False)[:160])

    ck("K3 无 JS 异常", len(errs) == 0, str(errs[:2]))
    br.close()

print("\nGHOST_ALL_OK:", all(r[1] for r in results))
sys.exit(0 if all(r[1] for r in results) else 1)
