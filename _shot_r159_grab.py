# -*- coding: utf-8 -*-
# _shot_r159_grab.py —— R131-59 截图自测：右键菜单 + 拖完之后字形是否还在字符身上
import os, sys
from playwright.sync_api import sync_playwright
HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
JS_DOWN = """([x,y])=>{var el=document.elementFromPoint(x,y)||document.body;
  el.dispatchEvent(new PointerEvent('pointerdown',{clientX:x,clientY:y,pointerType:'mouse',button:0,
    bubbles:true,cancelable:true,isPrimary:true}));}"""
JS_UP = """([x,y])=>{document.dispatchEvent(new PointerEvent('pointerup',{clientX:x,clientY:y,
  pointerType:'mouse',button:0,bubbles:true,cancelable:true,isPrimary:true}));}"""
JS_MOVE = """([x,y])=>{document.dispatchEvent(new PointerEvent('pointermove',{clientX:x,clientY:y,
  pointerType:'mouse',bubbles:true,cancelable:true,isPrimary:true}));}"""
JS_MENU = """([x,y])=>{var el=document.elementFromPoint(x,y)||document.body;
  el.dispatchEvent(new MouseEvent('contextmenu',{clientX:x,clientY:y,button:2,bubbles:true,cancelable:true}));}"""

def glide(pg, a, b, n=8, wait=14):
    for i in range(1, n + 1):
        pg.evaluate(JS_MOVE, [a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n])
        pg.wait_for_timeout(wait)

with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_page(viewport={"width": 1200, "height": 860})
    pg.on("pageerror", lambda ex: print("  [PAGEERROR]", str(ex)[:200]))
    pg.goto("file:///" + os.path.abspath(HTML).replace("\\", "/"))
    pg.wait_for_timeout(900)
    pg.evaluate("()=>setUIMode('desktop')"); pg.wait_for_timeout(500)
    pal = pg.evaluate("""()=>{for(var i=0;i<ALL.length;i++){var d=ALL[i];
      if(d.ch==='a'&&d.state==='dock'){var r=d.el.getBoundingClientRect();
        return [Math.round(r.left+r.width/2),Math.round(r.top+r.height/2)];}} return null;}""")
    pg.evaluate(JS_DOWN, pal)
    glide(pg, pal, [620, 300])
    pg.evaluate(JS_UP, [620, 300])
    pg.wait_for_timeout(700)
    c = pg.evaluate("""()=>{var d=freeL[0];var r=d.el.getBoundingClientRect();
      return [Math.round(r.left+r.width/2),Math.round(r.top+r.height/2)];}""")
    pg.evaluate(JS_MENU, c)            # 右键 → promote（旧版此后元素被钉死）
    pg.wait_for_timeout(320)
    pg.screenshot(path="_shot_r131_59_a.png")
    print("① 右键菜单已开:", pg.evaluate("()=>document.getElementById('menu').classList.contains('on')"))
    pg.evaluate("()=>closeMenu()")
    # 再拖两次，看字形是不是一直跟着字符走
    for tgt in ([760, 430], [880, 520]):
        c = pg.evaluate("""()=>{var d=freeL[0];var r=d.el.getBoundingClientRect();
          return [Math.round(r.left+r.width/2),Math.round(r.top+r.height/2)];}""")
        pg.evaluate(JS_DOWN, c)
        glide(pg, c, tgt)
        pg.evaluate(JS_UP, tgt)
        pg.wait_for_timeout(350)
    info = pg.evaluate("""()=>{var d=freeL[0];var r=d.el.getBoundingClientRect();
      var bad=[];
      for(var i=0;i<ALL.length;i++){var g=ALL[i];
        if(!g||g.dead||!g.el||g.state==='dock'||g.el.parentNode!==document.body)continue;
        var rr=g.el.getBoundingClientRect();
        if(Math.hypot((rr.left+rr.width/2)-(g.wx||0),(rr.top+rr.height/2)-(g.wy||0))>25)
          bad.push({ch:g.ch,wx:g.wx,wy:g.wy,cx:Math.round(rr.left+rr.width/2),cy:Math.round(rr.top+rr.height/2)});}
      return {wx:Math.round(d.wx),wy:Math.round(d.wy),
              cx:Math.round(r.left+r.width/2),cy:Math.round(r.top+r.height/2),
              nChar:document.querySelectorAll('.char').length,state:d.state,bad:bad};}""")
    print("② 拖两次之后:", info)
    pg.screenshot(path="_shot_r131_59_b.png")
    br.close()
print("DONE")
