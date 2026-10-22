# -*- coding: utf-8 -*-
# _diag_r179b.py —— 把「杆端 vs 锚点」残差拆开：到底是 位置错、角度错、还是 长度错
import os, sys, math
from playwright.sync_api import sync_playwright
HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

SETUP = """()=>{
  closeMenu&&closeMenu();
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  for(var k=freeL.length-1;k>=0;k--)killLetter(freeL[k]);
  PHYS_MODE='uni';TIME_SCALE=1;TOOL.mode=null;
  if(grab){grab.kind=null;grab.obj=null;}window.__ptrDown=false;
  placeDevice('ground',600,760);
  function box(x,y){var B=mkBoundary([[x-30,y-30],[x+30,y-30],[x+30,y+30],[x-30,y+30]],{shape:'poly',closed:true});
    Matter.Sleeping.set(B.mb,false);return B;}
  var W1=box(230,330), W2=box(430,330), W3=box(630,330);
  W1.fixed=true;if(W1.mb)Matter.Body.setStatic(W1.mb,true);
  var r1=makeRod(330,330); rodPlaceEnds(r1,260,330,400,330,true); rodTryAnchor(r1);
  var r2=makeRod(530,330); rodPlaceEnds(r2,460,330,600,330,true); rodTryAnchor(r2);
  window.__W1=W1;window.__W2=W2;window.__W3=W3;window.__r1=r1;window.__r2=r2;
  return {a1:[!!(r1.anc&&r1.anc[0]),!!(r1.anc&&r1.anc[1])],
          a2:[!!(r2.anc&&r2.anc[0]),!!(r2.anc&&r2.anc[1])],
          L1:+r1.len.toFixed(2),L2:+r2.len.toFixed(2),
          rodL1:r1._rodL,rodL2:r2._rodL};}"""

# 逐根杆：打印 中心/角度/len/_rodL/两端锚点/两端杆端
DETAIL = """()=>{
  function one(r,name){
    var A=[],E=[];
    for(var i=0;i<2;i++){var a=springAnchoredWorld(r,i),e=rodEndWorld(r,i);
      A.push(a?[+a.x.toFixed(3),+a.y.toFixed(3)]:null);
      E.push(e?[+e.x.toFixed(3),+e.y.toFixed(3)]:null);}
    return {name:name,c:[+r.x.toFixed(2),+r.y.toFixed(2)],
      th:+(r.th*180/Math.PI).toFixed(3),len:+r.len.toFixed(3),rodL:r._rodL,
      A:A,E:E,
      res:[A[0]&&E[0]?+Math.hypot(A[0][0]-E[0][0],A[0][1]-E[0][1]).toFixed(3):null,
           A[1]&&E[1]?+Math.hypot(A[1][0]-E[1][0],A[1][1]-E[1][1]).toFixed(3):null],
      adist:(A[0]&&A[1])?+Math.hypot(A[1][0]-A[0][0],A[1][1]-A[0][1]).toFixed(3):null,
      anc:[!!r.anc[0],!!r.anc[1]]};}
  var o={r1:one(window.__r1,'r1'),r2:one(window.__r2,'r2')};
  var W2=window.__W2;
  o.W2=[+W2.x.toFixed(3),+W2.y.toFixed(3),+(W2.th*180/Math.PI).toFixed(3)];
  o.W2mb=[+W2.mb.position.x.toFixed(3),+W2.mb.position.y.toFixed(3),+(W2.mb.angle*180/Math.PI).toFixed(3)];
  o.W3=[+window.__W3.x.toFixed(3),+window.__W3.y.toFixed(3),+(window.__W3.th*180/Math.PI).toFixed(3)];
  o.grab=(grab&&grab.obj)?(grab.obj===window.__W3?'W3':grab.obj===window.__W2?'W2':grab.obj.kind):null;
  return o;}"""

def show(tag, o):
    print("--- %s ---" % tag)
    for k in ("r1", "r2"):
        d = o[k]
        print("  %s 残余=%s 锚距=%s  len=%s _rodL=%s  th=%s° c=%s" %
              (k, d["res"], d["adist"], d["len"], d["rodL"], d["th"], d["c"]))
        print("     锚点0=%s 杆端0=%s" % (d["A"][0], d["E"][0]))
        print("     锚点1=%s 杆端1=%s" % (d["A"][1], d["E"][1]))
    print("  W2 产品=%s  Matter=%s" % (o["W2"], o["W2mb"]))
    print("  W3 %s  grab=%s" % (o["W3"], o["grab"]))

with sync_playwright() as p:
    br = p.chromium.launch()
    pg = br.new_page(viewport={"width": 1200, "height": 860})
    pg.on("pageerror", lambda ex: print("  [PAGEERROR]", str(ex)[:200]))
    pg.goto("file:///" + os.path.abspath(HTML).replace("\\", "/"))
    pg.wait_for_timeout(900)
    s0 = pg.evaluate(SETUP)
    print("夹具: 杆1锚定=%s 杆2锚定=%s L1=%s(_rodL=%s) L2=%s(_rodL=%s)" %
          (s0["a1"], s0["a2"], s0["L1"], s0["rodL1"], s0["L2"], s0["rodL2"]))
    show("静置（未拖）", pg.evaluate(DETAIL))

    c = pg.evaluate("()=>[Math.round(window.__W3.x),Math.round(window.__W3.y+30)]")
    pg.evaluate("""([x,y])=>{var el=document.elementFromPoint(x,y)||document.body;
      el.dispatchEvent(new PointerEvent('pointerdown',{clientX:x,clientY:y,pointerType:'mouse',button:0,
        bubbles:true,cancelable:true,isPrimary:true}));}""", c)
    for i in range(8):
        pg.evaluate("""([x,y])=>{document.dispatchEvent(new PointerEvent('pointermove',{clientX:x,clientY:y,
          pointerType:'mouse',bubbles:true,cancelable:true,isPrimary:true}));}""", [300, 250])
        pg.wait_for_timeout(30)
    pg.wait_for_timeout(1200)
    show("拖到 (300,250) 停 1.2s", pg.evaluate(DETAIL))

    # 冻结物理：GRAV=0 且 TIME_SCALE=0，纯看几何求解是否收敛
    pg.evaluate("()=>{window.__g0=GRAV;GRAV=0;}")
    pg.wait_for_timeout(400)
    show("GRAV=0 后 0.4s", pg.evaluate(DETAIL))
    pg.evaluate("()=>{GRAV=window.__g0;}")
    br.close()
print("DONE")
