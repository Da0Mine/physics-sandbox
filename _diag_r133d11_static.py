# -*- coding: utf-8 -*-
"""诊断（只报 DONE，不入册）：R133d-11 —— `mb.isStatic` 到底拦住了谁？他们的几何会不会动？
① 清场后 bodies 里有谁 isStatic；
② 弹簧/绳/铰链/杆 的 mb.isStatic 与「几何是否随时间变化」。
"""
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
    r = pg.evaluate("""()=>{
      clearAll(); GRAV=2600;
      var out=[];
      function rec(tag,o){
        out.push({tag:tag, kind:o.kind, hasMb:!!o.mb,
                  mbStatic:(o.mb?!!o.mb.isStatic:null),
                  fixed:!!o.fixed, frozen:trailFrozen(o),
                  cen:o.e0?[Math.round((o.e0.x+o.e1.x)/2),Math.round((o.e0.y+o.e1.y)/2)]
                        :(typeof o.x==='number'?[Math.round(o.x),Math.round(o.y)]:null)});
      }
      // 弹簧：一端挂在高处的自由落体上 ⇒ 端点会动
      var o1=shapeOutline('rect',380,150,140,140);
      var A=mkBoundary(o1.pts,{shape:o1.shape});
      A.y=200; if(A.mb){Matter.Body.setPosition(A.mb,{x:A.x,y:A.y});Matter.Sleeping.set(A.mb,false);}
      var S=makeSpring(A.x+40,A.y,760,A.y);S.anc[0]={B:A};springAnchorOffset(S,0);
      S.anc[1]=null; springSyncEnds(S);
      rec('弹簧(一端挂落体)',S); rec('落体A',A);
      window.__S=S; window.__A=A;
      out.push({bodiesAll:bodies.map(function(x){return x.kind+':'+(x.mb?('mb'+(x.mb.isStatic?'S':'D')):'-')+'/'+(x.fixed?'F':'');}).join(' | ')});
      return out;}""")
    for x in r: say("  ", x)
    say("  --- 1.2s 后（几何有没有动）---")
    pg.wait_for_timeout(1200)
    r2 = pg.evaluate("""()=>({S_cen:[Math.round((window.__S.e0.x+window.__S.e1.x)/2),Math.round((window.__S.e0.y+window.__S.e1.y)/2)],
      S_frozen:trailFrozen(window.__S), A_y:Math.round(window.__A.y)})""")
    say("  ", r2)
    say("PAGEERRORS:", errs if errs else "无"); say("DONE"); b.close()
