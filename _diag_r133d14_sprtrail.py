# -*- coding: utf-8 -*-
"""一次性诊断（只报 DONE，不入册、不删）：R133d 收窄 `trailFrozen` 之后，
**弹簧**（静态壳 `_kinShell` 的器件）这一行回来了 —— 但它的开关到底能不能出点？
（不能的话就是「把假开关又装回去」，与 R133d 的规格正相反。）

夹具照抄 `_verify_r66.py` 组6：A = mkBoundary（动态）、S = 弹簧两端锚在 A/B 上、B = mkBoundary。
★「先开开关、再让它动」（`trailPush` 有 `trailEnabled` 门控，开关前位移不记）。
"""
import os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.join(HERE, "index.html").replace("\\", "/")

with sync_playwright() as pw:
    b = pw.chromium.launch()
    pg = b.new_page(viewport={"width": 1280, "height": 860})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL)
    pg.wait_for_function("typeof makeSpring === 'function'", timeout=30000)
    pg.wait_for_timeout(600)

    mk = pg.evaluate("""()=>{
      if(typeof clearAll==='function')clearAll();
      GRAV=2600;
      var y0=groundY-40;
      var r1=shapeOutline('rect',430,y0-30,430+60,y0+30);
      var A=mkBoundary(r1.pts,{shape:'poly',closed:true});
      var r2=shapeOutline('rect',600,y0-30,600+60,y0+30);
      var B=mkBoundary(r2.pts,{shape:'poly',closed:true});
      var S=makeSpring(A.x+30,A.y,B.x-B.hw,A.y);
      S.anc[0]={B:A};springAnchorOffset(S,0);
      S.anc[1]={B:B};springAnchorOffset(S,1);springSyncEnds(S);
      window.__A=A;window.__B=B;window.__S=S;
      return {kinds:bodies.map(function(x){return x.kind;}).join(','),
              smbStatic:!!(S.mb&&S.mb.isStatic), sKinShell:!!(S.mb&&S.mb._kinShell),
              frozen:trailFrozen(S)};}""")
    pg.wait_for_timeout(900)
    pg.evaluate("()=>{openParams(window.__S);return true;}")
    pg.wait_for_timeout(300)
    row = pg.evaluate("""()=>({hasRow:!!document.getElementById('ptrail'),
      smbStatic:!!(window.__S.mb&&window.__S.mb.isStatic),
      sKinShell:!!(window.__S.mb&&window.__S.mb._kinShell),
      frozen:trailFrozen(window.__S),
      onV:(typeof window.__S.trailOn==='undefined'?'undefined':String(window.__S.trailOn))})""")
    txt = ""
    try:
        pg.locator("#ptrail .tsw").click(timeout=8000)
    except Exception as e:
        txt = "点不到: %s" % str(e)[:100]
    pg.wait_for_timeout(300)
    after = pg.evaluate("""()=>({on:String(window.__S.trailOn),en:!!trailEnabled(window.__S),
      pts:(window.__S.trail?window.__S.trail.length:0)})""")
    # ★先开后动：把两个宿主整体抬起 220px，让弹簧中点跟着走
    #   ★★这里**必须**走 Matter 写位置：W 体的位置真源是 `B.mb.position`（产品每帧反向同步
    #     `B.x/B.y`），裸写 `A.y-=200` 会被下一帧覆盖 ⇒ 看起来「物体没动、点数不涨」
    #     （首轮实测就是这个假红：`pts` 停在 1，而 `sx/sy` 只挪了 8px）。
    pg.evaluate("""()=>{
      [[window.__A,220],[window.__B,220]].forEach(function(t){
        var o=t[0];if(!o||!o.mb)return;
        Matter.Body.setPosition(o.mb,{x:o.mb.position.x,y:o.mb.position.y-t[1]});
        Matter.Body.setVelocity(o.mb,{x:0,y:0});
      });
      return true;}""")
    pg.wait_for_timeout(1500)
    fin = pg.evaluate("""()=>({pts:(window.__S.trail?window.__S.trail.length:0),
      aPts:(window.__A.trail?window.__A.trail.length:0),
      bPts:(window.__B.trail?window.__B.trail.length:0),
      sx:+window.__S.x.toFixed(1),sy:+window.__S.y.toFixed(1)})""")
    print("夹具:", mk)
    print("面板:", row, "点击异常=", txt or "无")
    print("开启后:", after)
    print("先开后动:", fin)
    print("PAGEERRORS:", errs[:3] if errs else "无")
    b.close()
print("DONE")
