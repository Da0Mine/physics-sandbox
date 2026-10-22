# -*- coding: utf-8 -*-
"""诊断（只报 DONE，不入册）：R133d-4 —— `mkBoundary` 造的体到底冻不冻？

起因：记忆里有一条「★boundary 是静态的 ⇒ trailFrozen 必判 true ⇒ 永远不出轨迹」，
但 `_verify_r133_trail_ui.py` 第 69 行的自注写的是「没有 mb ⇒ 不算 frozen ⇒ 会采样」，
而且 U10 实测到点数 48→0。两者矛盾，必须量。

顺便量：`fixed` 与 `mb.isStatic` 在这个产品里各由谁置位（决定「隐藏冻结体那一行」的判据）。
"""
import os
import sys
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
TARGET = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "index.html")
URL = "file:///" + TARGET.replace("\\", "/")
out = []


def say(s):
    print(s)
    out.append(s)


try:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        br = pw.chromium.launch()
        pg = br.new_page(viewport={"width": 1440, "height": 900})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL)
        pg.wait_for_timeout(900)

        a = pg.evaluate("""()=>{
          var o=shapeOutline('rect',380,180,140,140);   // ★五参，别少传（少传 ⇒ NaN ⇒ mkBoundary 返 null）
          var A=mkBoundary(o.pts,{shape:o.shape});
          if(!A)return {null:true};
          window.__A=A;
          return {hasMb:!!A.mb, fixed:!!A.fixed, inBodies:bodies.indexOf(A),
            frozen:trailFrozen(A), kind:A.kind, wshape:A.wshape,
            mbStatic:A.mb?!!A.mb.isStatic:null};}""")
        say("mkBoundary 体：%s" % a)
        if not a.get("null"):
            pg.evaluate("()=>{window.__A.trailOn=1;}")
            pg.wait_for_timeout(1200)
            b = pg.evaluate("""()=>({pts:window.__A.trail?window.__A.trail.length:0,
              y:Math.round(window.__A.y),en:!!trailEnabled(window.__A),fz:trailFrozen(window.__A)})""")
            say("开了 trailOn=1 跑 1.2s：%s   ⇒ %s" %
                (b, "会采点（记忆里那条「boundary 是静态的」是**错的**）" if b["pts"] > 2
                    else "确实不出轨迹（记忆里那条成立）"))

        # 哪些实体真的 frozen：扫一遍自然场景里的静态/固定体
        s = pg.evaluate("""()=>{var out=[];
          for(var i=0;i<bodies.length;i++){var B=bodies[i];
            out.push({kind:B.kind,wshape:B.wshape,hasMb:!!B.mb,
              mbStatic:B.mb?!!B.mb.isStatic:null,fixed:!!B.fixed,fz:trailFrozen(B)});}
          return out;}""")
        say("")
        say("当前 bodies 里的冻结情况：")
        for r in s:
            say("   %s" % r)

        say("")
        say("PAGEERRORS: %s" % (errs if errs else "无"))
        br.close()
except Exception:
    say("!! 诊断异常（已吞掉）：")
    say(traceback.format_exc())

print("")
print("DONE")
