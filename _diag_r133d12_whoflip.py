# -*- coding: utf-8 -*-
"""诊断（只报 DONE，不入册）：R133d-12 —— 若去掉 `trailFrozen` 的 `mb.isStatic` 条款，
哪些实体从「冻结」翻成「不冻结」？它们会不会动？（决定该不该动这条口径）
"""
import os, json
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.join(HERE, "index.html").replace("\\", "/")
say = lambda *a: print(*a, flush=True)
with sync_playwright() as pw:
    b = pw.chromium.launch(); pg = b.new_page(viewport={"width":1280,"height":860})
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL); pg.wait_for_function("typeof makeGround === 'function'", timeout=30000)
    pg.wait_for_timeout(700)
    made = pg.evaluate("""()=>{
      clearAll(); GRAV=2600;
      var y0=groundY-120, tags=[];
      function add(n,o){ if(o){o.__tag=n; tags.push(n);} else tags.push(n+':null'); return o; }
      add('地面', makeGround(300,y0,300));
      add('传送带', makeBelt(760,y0,0));
      add('弹簧', makeSpring(1100,y0,1320,y0));
      add('轻绳', makeRope(1100,y0-160,1320,y0-160));
      add('光滑铰链', makeHinge(1150,y0-260));
      add('杆', makeRod(520,y0-260,0,0));
      add('引力场', spawnField('g', 900, 260, 0, 0));
      window.__T=tags;
      return tags;}""")
    say("  造出:", made)
    pg.wait_for_timeout(1400)
    r = pg.evaluate("""()=>{
      var out=[];
      for(var i=0;i<bodies.length;i++){
        var o=bodies[i];
        out.push({tag:o.__tag||o.kind, kind:o.kind, hasMb:!!o.mb,
          mbStatic:(o.mb?!!o.mb.isStatic:null), fixed:!!o.fixed, dead:!!o.dead,
          frozen:trailFrozen(o),
          wouldFlip:(!!(o.mb&&o.mb.isStatic)&&!o.fixed&&!o.dead),
          x:(typeof o.x==='number'?Math.round(o.x):null),
          y:(typeof o.y==='number'?Math.round(o.y):null)});
      }
      return {inBodies:out,
              groundWallsInBodies:bodies.filter(function(o){return o.kind==='W'&&o.mb&&o.mb.isStatic&&!o.fixed;}).length};}""")
    for x in r["inBodies"]:
        say("   ", json.dumps(x, ensure_ascii=False))
    say("  会翻转的条数 =", sum(1 for x in r["inBodies"] if x["wouldFlip"]))
    # 它们动不动？（看 x/y 随时间变不变）
    p1 = pg.evaluate("()=>bodies.map(function(o){return (o.__tag||o.kind)+':'+Math.round(o.x)+','+Math.round(o.y);})")
    pg.wait_for_timeout(1200)
    p2 = pg.evaluate("()=>bodies.map(function(o){return (o.__tag||o.kind)+':'+Math.round(o.x)+','+Math.round(o.y);})")
    say("  T0:", p1); say("  T1:", p2)
    say("PAGEERRORS:", errs if errs else "无"); say("DONE"); b.close()
