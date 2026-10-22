# -*- coding: utf-8 -*-
import os, sys
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.abspath("index.html").replace("\\", "/")
SETUP = r"""()=>{
  function wipe(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];removeMatterBody(B);bodies.splice(i,1);}}
  wipe();
  PHYS_MODE='uni';
  GRAV=2600; if(typeof MW!=='undefined'&&MW)MW.engine.gravity.y=2.6;
  var g=placeDevice('ground',700,380);
  var S=makeSpring(700,395,700,480);
  springTryAnchor(S);
  var sq=mkBoundary([[640,480],[760,480],[760,600],[640,600]],{shape:'rect',closed:true});
  springTryAnchor(S);
  var e1=springEnd(S,1);
  return {e1:[e1.x,e1.y], e0:[springEnd(S,0).x,springEnd(S,0).y],
          anc0:!!(S.anc[0]&&S.anc[0].B), anc1:!!(S.anc[1]&&S.anc[1].B),
          anc0Host:(S.anc[0]&&S.anc[0].B)?(S.anc[0].B.gnd?'ground':(S.anc[0].B===sq?'square':'?')):null,
          anc1Host:(S.anc[1]&&S.anc[1].B)?(S.anc[1].B.gnd?'ground':(S.anc[1].B===sq?'square':'?')):null,
          d1:(typeof distToHost==='function')?distToHost(sq,e1.x,e1.y):null,
          sqExists:!!sq, sqPos:sq?[sq.x,sq.y]:null,
          Slen:S.len, Se0:[S.e0.x,S.e0.y], Se1:[S.e1.x,S.e1.y]};
}"""
with sync_playwright() as p:
    br = p.chromium.launch()
    pg = br.new_page(viewport={"width":1400,"height":900})
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL); pg.wait_for_timeout(1200)
    r = pg.evaluate(SETUP)
    br.close()
for k,v in r.items(): print(k,"=",v)
print("errs:",errs)
