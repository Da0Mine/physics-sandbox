# -*- coding: utf-8 -*-
"""临时探针 2：把调色板的 m 拖到画布上，看 freeL 到底怎么变。
只读产品、只报 DONE，用完即删。"""
import os, json
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.join(HERE, "index.html").replace("\\", "/")

JS = r"""
()=>{
  function rect(el){ if(!el)return null; try{var r=el.getBoundingClientRect();
    return [Math.round(r.left),Math.round(r.top),Math.round(r.width),Math.round(r.height)];}catch(e){return null;} }
  var free=[];
  for(var i=0;i<freeL.length;i++){var d=freeL[i];
    free.push({i:i, ch:String(d.ch), state:String(d.state), dead:!!d.dead,
      inBody:!!d.inBody, hasBody:!!d.body, wx:Math.round(d.wx||0), wy:Math.round(d.wy||0),
      rect:rect(d.el), elCls:(d.el&&String(d.el.className))||null});}
  var chars=[];
  var nodes=document.querySelectorAll('.char');
  for(var j=0;j<nodes.length;j++){
    var r=rect(nodes[j]);
    if(!r)continue;
    if(r[1]>-400&&r[1]<800)
      chars.push({txt:String(nodes[j].textContent||'').slice(0,4), rect:r, cls:String(nodes[j].className)});
  }
  return {nfl:freeL.length, free:free, nBodies:bodies.length,
          bodies:bodies.map(function(B){return {k:B.kind, mem:(B.mem||[]).map(function(x){return x.ch||x.type;}).join(''),
            x:Math.round(B.x), y:Math.round(B.y), fixed:!!B.fixed, hasMb:!!B.mb, nfix:B.nfix};}),
          charCount:chars.length, chars:chars};
}
"""

JS_WATCH = r"""
()=>{ window.__W=window.__W||[];
  if(window.__W.length>4000)return -1;
  function row(){
    var o={t:+(performance.now()).toFixed(0), nfl:freeL.length, ents:[]};
    for(var i=0;i<freeL.length;i++){var d=freeL[i];
      o.ents.push({i:i,ch:String(d.ch),st:String(d.state),wx:Math.round(d.wx||0),wy:Math.round(d.wy||0),
        on:(typeof d.trailOn==='undefined')?'undef':String(d.trailOn), en:!!trailEnabled(d),
        pts:(d.trail===null?-1:(d.trail?d.trail.length:-2))});}
    for(var j=0;j<bodies.length;j++){var B=bodies[j];
      o.ents.push({b:j,k:String(B.kind),on:(typeof B.trailOn==='undefined')?'undef':String(B.trailOn),
        en:!!trailEnabled(B), pts:(B.trail===null?-1:(B.trail?B.trail.length:-2)),
        x:Math.round(B.x),y:Math.round(B.y)});}
    window.__W.push(o);
  }
  (function loop(){row();requestAnimationFrame(loop);})();
  return 1;
}
"""


def main():
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        pg = br.new_page(viewport={"width": 1432, "height": 751}, device_scale_factor=2)
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL); pg.wait_for_timeout(1500)
        pg.evaluate("()=>{var t=document.getElementById('panelToggle');if(t)t.click();}")
        pg.wait_for_timeout(500)
        print("== 展开后 ==")
        print(json.dumps(pg.evaluate(JS), ensure_ascii=False))

        # 真实鼠标：从调色板 m (中心 1225,57) 拖到画布 (900,300)
        pg.mouse.move(1225, 57); pg.wait_for_timeout(60)
        pg.mouse.down(); pg.wait_for_timeout(60)
        for k in range(1, 9):
            pg.mouse.move(1225 + (900 - 1225) * k / 8.0, 57 + (300 - 57) * k / 8.0)
            pg.wait_for_timeout(45)
        pg.mouse.up(); pg.wait_for_timeout(400)
        print("== 拖出并松手后 ==")
        print(json.dumps(pg.evaluate(JS), ensure_ascii=False))
        print("pageerrors:", len(errs), errs[:3])
        br.close()
    print("DONE")


main()
