# -*- coding: utf-8 -*-
"""诊断：面板把手在两版（desktop / touch）下 连点 3 次 的折叠-展开相位。
背景：上一轮无头跑（maxTouchPoints=10 ⇒ 触屏）出现「第二次点击没展开」的可疑现象，
      需先判是「量尺假红」还是「产品真 bug」。
只报 DONE，不入册。
"""
import os, sys, json
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.join(HERE, "index.html").replace("\\", "/")

Q = """()=>{
  var tg=document.getElementById('panelToggle');
  var pan=document.getElementById('panel');
  var cs=tg?getComputedStyle(tg):null, r=tg?tg.getBoundingClientRect():null;
  return {ui:(typeof uiTouch==='function'?uiTouch():null),
          cls:document.body.className,
          folded:document.body.classList.contains('touch-panel-folded'),
          open:tg?tg.classList.contains('open'):null,
          tf:pan?getComputedStyle(pan).transform:null,
          hit:(function(){if(!r)return null;var e=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);
                return e?(e.id||e.className||e.tagName):null;})()};
}"""

def run(mode):
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": 1867, "height": 900})
        if mode:
            pg.add_init_script("try{localStorage.setItem('sandbox_ui_mode','%s')}catch(e){}" % mode)
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL)
        pg.wait_for_function("typeof openSettings === 'function'", timeout=30000)
        pg.wait_for_timeout(600)
        print("=== mode=%s ===" % mode)
        print(" init  ", json.dumps(pg.evaluate(Q), ensure_ascii=False))
        for i in range(3):
            pg.click("#panelToggle")
            pg.wait_for_timeout(450)
            print(" click%d" % (i + 1), json.dumps(pg.evaluate(Q), ensure_ascii=False))
        print(" errs  ", errs)
        b.close()

for m in ("desktop", "touch", None):
    run(m)
print("DIAG_R134_TOGGLE2 DONE")
