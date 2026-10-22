# -*- coding: utf-8 -*-
"""诊断（只报 DONE，不入册）：R133d-10 —— 复现 r66 组6，为什么**弹簧面板**丢了轨迹行。"""
import os
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.join(HERE, "index.html").replace("\\", "/")
say = lambda *a: print(*a, flush=True)
with sync_playwright() as pw:
    b = pw.chromium.launch(); pg = b.new_page(viewport={"width":1280,"height":860})
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL); pg.wait_for_function("typeof makeSpring === 'function'", timeout=30000)
    pg.wait_for_timeout(700)
    pg.evaluate("""()=>{clearAll();GRAV=2600;
      var y0=groundY-40;
      var r1=shapeOutline('rect',430,y0-30,430+60,y0+30);
      var A=mkBoundary(r1.pts,{shape:'poly',closed:true});
      var r2=shapeOutline('rect',600,y0-30,600+60,y0+30);
      var B=mkBoundary(r2.pts,{shape:'poly',closed:true});
      var S=makeSpring(A.x+30,A.y,B.x-B.hw,A.y);S.anc[0]={B:A};springAnchorOffset(S,0);
      S.anc[1]={B:B};springAnchorOffset(S,1);springSyncEnds(S);
      window.__A=A;window.__B=B;window.__S=S;return true;}""")
    pg.wait_for_timeout(1000)
    mid = pg.evaluate("()=>[(window.__S.e0.x+window.__S.e1.x)/2,(window.__S.e0.y+window.__S.e1.y)/2]")
    say("弹簧中点:", [round(v,1) for v in mid])
    # 真实右键链路
    pg.mouse.move(mid[0]-3, mid[1]-3); pg.wait_for_timeout(60)
    pg.mouse.move(mid[0], mid[1]); pg.wait_for_timeout(150)
    pg.mouse.click(mid[0], mid[1], button='right'); pg.wait_for_timeout(220)
    mg = pg.evaluate("()=>({menuOn:document.getElementById('menu').classList.contains('on')," 
                     "who:(menuBody===window.__S?'S':(menuBody===window.__A?'A':(menuBody===window.__B?'B':'?')))," 
                     "letter:(menuLetter?menuLetter.ch:null)})")
    say("右键菜单:", mg)
    it = pg.query_selector('#menu [data-act="param"]')
    say("参数按钮 hide?", (it.get_attribute('class') if it else None))
    if it: it.click(); pg.wait_for_timeout(260)
    st = pg.evaluate("""()=>({paramWho:(paramBody===window.__S?'S':(paramBody===window.__A?'A':(paramBody===window.__B?'B':'?'))),
      paramLetter:(paramLetter?paramLetter.ch:null),
      tgt:(trailTarget()===window.__S?'S':(trailTarget()===window.__A?'A':(trailTarget()===window.__B?'B':'?'))),
      owner:(trailOwner(trailTarget())===window.__S?'S':(trailOwner(trailTarget())===window.__A?'A':(trailOwner(trailTarget())===window.__B?'B':'?'))),
      tgtInBody:!!(trailTarget()&&trailTarget().inBody), tgtBodySet:!!(trailTarget()&&trailTarget().body),
      frozenS:trailFrozen(window.__S),
      sFixed:!!window.__S.fixed, sDead:!!window.__S.dead, sHasMb:!!window.__S.mb,
      sInBody:!!window.__S.inBody, sBodySet:!!window.__S.body,
      hasPtrail:!!document.getElementById('ptrail'),
      rows:document.querySelectorAll('#prows .prow').length})""")
    say("面板状态:", st)
    say("PAGEERRORS:", errs if errs else "无"); say("DONE"); b.close()
