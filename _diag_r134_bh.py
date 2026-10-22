# -*- coding: utf-8 -*-
"""诊断：1791345349922 / 1791345277178 / 1791344905133
「黑洞公式后，无法收起字母表，关闭重开无用」是否仍存在。

复现：从左上角工具栏「公式示例」召唤 2GM/c² ⇒ 它自行坍缩成黑洞 ⇒ 吃掉场上所有字符
      （含右上角面板里的）⇒ 终局。终局前后都必须**仍能收起/展开**右上角符号面板。
量尺：显式桌面模式（无头 Chromium 恒报 maxTouchPoints=10）；视口 1260×900 与报录屏一致
      （用户反复点 (1214,71) —— 正是面板第 1 行第 4 格 = 把手位）。
只报 DONE，不入册。
"""
import os, json
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.join(HERE, "index.html").replace("\\", "/")

STATE = """()=>{
  var tg=document.getElementById('panelToggle');
  var pan=document.getElementById('panel');
  if(!tg)return {tg:false};
  var cs=getComputedStyle(tg),r=tg.getBoundingClientRect();
  var chars=pan.querySelectorAll('.char');
  var vis=0;for(var i=0;i<chars.length;i++){if(getComputedStyle(chars[i]).display!=='none')vis++;}
  var hole=null;
  try{for(var b=0;b<bodies.length;b++){if(bodies[b].bh){hole={stage:bodies[b].bh.stage,r:Math.round(bodies[b].bh.r||0)};break;}}}catch(e){}
  return {tg:true,display:cs.display,vis:cs.visibility,op:cs.opacity,
          rect:[Math.round(r.left),Math.round(r.top)],inVp:(r.right<=innerWidth&&r.bottom<=innerHeight),
          folded:document.body.classList.contains('touch-panel-folded'),
          open:tg.classList.contains('open'),
          tf:getComputedStyle(pan).transform,
          nChars:chars.length, nVis:vis,
          nBodies:(function(){try{return bodies.length;}catch(e){return -1;}})(),
          nFree:(function(){try{return freeL.length;}catch(e){return -1;}})(),
          hole:hole,
          finale:(typeof BH_FINALE!=='undefined'&&BH_FINALE)?BH_FINALE.ph:null,
          bossing:document.body.classList.contains('bossing')};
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
        print("init   ", json.dumps(pg.evaluate(STATE), ensure_ascii=False))
        # 召唤 2GM/c²
        pg.evaluate("()=>{ openFormulaMenu(); }")
        pg.wait_for_timeout(300)
        pg.click('.fmitem[data-ix="7"]')
        pg.wait_for_timeout(400)
        print("spawned", json.dumps(pg.evaluate(STATE), ensure_ascii=False))
        # 等黑洞出现 + 终局
        hit_hole = hit_fin = False
        for i in range(120):                      # 最多 60s
            pg.wait_for_timeout(500)
            s = pg.evaluate(STATE)
            if s.get("hole") and not hit_hole:
                hit_hole = True
                print("  t=%.1fs 黑洞出现 %s" % (i * 0.5, json.dumps(s, ensure_ascii=False)))
            if s.get("finale") and not hit_fin:
                hit_fin = True
                print("  t=%.1fs 终局 %s" % (i * 0.5, json.dumps(s, ensure_ascii=False)))
            if hit_fin and not s.get("finale"):
                break
        s_end = pg.evaluate(STATE)
        print("after  ", json.dumps(s_end, ensure_ascii=False))
        # 终局后：把手还能不能用？
        # ★★R136：判据从「固定相位（点一次=收起、再点=展开）」改成**与初始相位无关的翻转律**
        #   —— 用户拍板「电脑版也默认收起」后初始相位反转了，若还钉死「第一次必须 folded」
        #   就会假红。真正要守的产品语义只有一条：**每次点击都把折叠态翻一次**（能收能展）。
        f0 = bool(s_end.get("folded"))
        ok_clicks = []
        for i in range(2):
            pg.click("#panelToggle")
            pg.wait_for_timeout(450)
            t = pg.evaluate(STATE)
            ok_clicks.append({"folded": t["folded"], "tf": t["tf"],
                              "display": t["display"], "op": t["op"]})
        print("toggle after finale: init_folded=%s %s" % (f0, json.dumps(ok_clicks, ensure_ascii=False)))
        print("pageerror:", errs)
        good = (s_end.get("tg") and s_end["display"] != "none" and float(s_end["op"]) > 0.05
                and len(ok_clicks) == 2
                and bool(ok_clicks[0]["folded"]) != f0          # 点一次 ⇒ 翻转
                and bool(ok_clicks[1]["folded"]) == f0)         # 再点 ⇒ 翻回
        print("BH_TOGGLE_OK:", good)
        b.close()
    print("DIAG_R134_BH DONE")

main()
