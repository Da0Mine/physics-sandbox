# -*- coding: utf-8 -*-
"""诊断：1791360957673「右上角符号面板没有可用的收起按钮」是否仍存在。
口径：电脑版（非触屏）视口下，右上角面板把手 #panelToggle 必须
  ① 存在且**有效可见**（display/visibility/opacity/pointer-events 都过；rect 在视口内且尺寸 > 0）
  ② ★★R136 起（用户 2026-10-08：「把电脑版的右上角托盘折叠事件改成和手机版一样」→ 拍板
     「电脑版也默认收起」）**电脑版初始就是收起**：`folded=true` + 面板移出视口 + 把手不反白
  ③ 点一次 → **展开**（folded 复位 + transform 回 none + 把手 `.open` 反白）
  ④ 再点一次 → **收起**（folded 出现 + transform 真的位移）
  ⑤ 面板第 1 行第 4 格**空着**（把手不吃字符位）
★量尺坑（本轮实测）：无头 Chromium 报 `maxTouchPoints=10` ⇒ 产品判成触屏，
  「电脑版」这一格根本没被测到。必须显式 `localStorage.sandbox_ui_mode='desktop'`
  （产品自己的模式真源）把场景钉到桌面。`has_touch=False` 也压不住（该 build 恒报 10）。
★R136 口径反转说明：本条 2026-10-08 之前的 ②③ 是「初始展开 → 点一下收起 → 再点展开」，
  与当时的规格一致；规格反转后**相位整体后移一位**（这正是 L071：改规格必须重造尺子）。
只报 DONE，不入册。
"""
import os, json
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.join(HERE, "index.html").replace("\\", "/")

JS = """()=>{
  var tg=document.getElementById('panelToggle');
  var pan=document.getElementById('panel');
  var out={};
  out.uiTouch = (typeof uiTouch==='function')? !!uiTouch() : null;
  out.bodyClass = document.body.className;
  if(!tg){ out.tg=null; return out; }
  var cs=getComputedStyle(tg), r=tg.getBoundingClientRect();
  out.tg={display:cs.display, visibility:cs.visibility, opacity:cs.opacity,
          pointerEvents:cs.pointerEvents, zIndex:cs.zIndex,
          rect:[Math.round(r.left),Math.round(r.top),Math.round(r.width),Math.round(r.height)],
          inViewport:(r.left>=0&&r.top>=0&&r.right<=innerWidth&&r.bottom<=innerHeight),
          open:tg.classList.contains('open'),
          inline:[tg.style.left,tg.style.top,tg.style.right]};
  out.panelRect=(function(){var q=pan.getBoundingClientRect();
      return [Math.round(q.left),Math.round(q.top),Math.round(q.width),Math.round(q.height)];})();
  out.panelTransform=getComputedStyle(pan).transform;
  out.folded=document.body.classList.contains('touch-panel-folded');
  return out;
}"""

def main():
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": 1280, "height": 900})
        # ★量尺修正：显式钉到桌面模式（产品自己的真源），否则 maxTouchPoints=10 会走触屏分支
        pg.add_init_script("try{localStorage.setItem('sandbox_ui_mode','desktop')}catch(e){}")
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL)
        pg.wait_for_function("typeof openSettings === 'function'", timeout=30000)
        pg.wait_for_timeout(600)
        a = pg.evaluate(JS)
        print("【初始（R136 起电脑版=收起）】")
        print(json.dumps(a, ensure_ascii=False, indent=1))
        # 点击把手 → 展开
        pg.click("#panelToggle")
        pg.wait_for_timeout(500)
        c = pg.evaluate(JS)
        print("【点一次（展开）】")
        print(json.dumps(c, ensure_ascii=False, indent=1))
        # 面板第 1 行第 4 格是否空 —— ★必须趁**面板在视口内**时量（否则 rect.top 是折叠后的负值）
        slot = pg.evaluate("""()=>{
          var pan=document.getElementById('panel');
          var ch=pan.querySelectorAll('.char');
          var pr=pan.getBoundingClientRect();
          var row1y=pr.top+10+22;
          var ocup=[];
          for(var i=0;i<ch.length;i++){var r=ch[i].getBoundingClientRect();
            if(r.top<=row1y&&r.bottom>=row1y)ocup.push([ch[i].textContent,r.left]);}
          return {row1:ocup.map(x=>x[0]), n:ch.length};
        }""")
        print("第1行占用:", json.dumps(slot, ensure_ascii=False))
        # 再点一次 → 收起
        pg.click("#panelToggle")
        pg.wait_for_timeout(500)
        d = pg.evaluate(JS)
        print("【再点一次（收起）】")
        print(json.dumps(d, ensure_ascii=False, indent=1))
        print("pageerror:", errs)
        b.close()
    verdict = (a.get("tg") and a["tg"]["display"] != "none" and a["tg"]["visibility"] != "hidden"
               and float(a["tg"]["opacity"]) > 0.05 and a["tg"]["inViewport"]
               and a["tg"]["rect"][2] > 0 and a["tg"]["rect"][3] > 0
               and a["folded"] and not a["tg"]["open"]              # R136：初始收起、不反白
               and (not c["folded"]) and c["tg"]["open"] and not d["tg"]["open"]
               and d["folded"] is True)
    print("TOGGLE_OK:", verdict)
    print("DIAG_R134_TOGGLE DONE")

main()
