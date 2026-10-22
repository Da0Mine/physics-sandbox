# -*- coding: utf-8 -*-
"""_diag_z_touch.py —— Z3 量测：触摸版（含竖屏）的画布/边界墙几何。

问三件事：
  ① 画布 CSS 尺寸与 `W/H` 是否一致（不一致 = 指针坐标与渲染错位，「边界判定」就会歪）；
  ② 四面墙（`MW.wl/wr/wt/ground`）是否真的贴在画布边沿上；
  ③ 一个高速向右飞的球是否能被**右墙**挡住（真正测「边界判定」而不是看代码）。
再对竖屏补一条：当前是否只是「画面被压窄」，有没有任何横屏处理。
"""
import json
import sys

from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

GEO = r"""()=>{
  var cv=document.getElementById('cv');
  var r=cv.getBoundingClientRect();
  function P(mb){return mb?{x:+mb.position.x.toFixed(1),y:+mb.position.y.toFixed(1)}:null;}
  var MWl=window.MW||{};
  return {
    W:window.W, H:window.H, groundY:window.groundY,
    cvCSS:{w:+r.width.toFixed(1),h:+r.height.toFixed(1)},
    cvAttr:{w:cv.width,h:cv.height}, dpr:window.devicePixelRatio,
    inner:{w:window.innerWidth,h:window.innerHeight},
    touch:(typeof isTouchDevice==='function')?!!isTouchDevice():null,
    ui:(typeof UI_MODE!=='undefined')?UI_MODE:null,
    cls:document.body.className,
    walls:{l:P(MWl.wl),r:P(MWl.wr),t:P(MWl.wt),g:P(MWl.ground)},
    mw:!!(MWl&&MWl.engine)
  };
}"""

FLY = r"""()=>{
  clearAll(); ensureMatter(); TIME_SCALE=1; GRAV=0;
  var x=window.W*0.5, y=window.H*0.4;
  var B=mkBoundary([[x-30,y-30],[x+30,y-30],[x+30,y+30],[x-30,y+30]],{closed:true,shape:'poly'});
  B.x=x;B.y=y;
  if(B.mb){Matter.Body.setPosition(B.mb,{x:x,y:y});Matter.Body.setAngle(B.mb,0);
           Matter.Body.setVelocity(B.mb,{x:4000/60,y:0});
           Matter.Body.setAngularVelocity(B.mb,0);Matter.Sleeping.set(B.mb,false);}
  window.__FLY=B;
  return {x:x,y:y,W:window.W,H:window.H};
}"""

FLYREAD = r"""()=>{
  var B=window.__FLY;
  if(!B||!B.mb)return {dead:true};
  return {x:+B.mb.position.x.toFixed(1),y:+B.mb.position.y.toFixed(1),
          vx:+(B.mb.velocity.x*60).toFixed(1),W:window.W,H:window.H};
}"""

for name, vp in (("横屏 1024x768", (1024, 768)),
                 ("竖屏 768x1024", (768, 1024)),
                 ("触屏平板 1366x1024", (1366, 1024))):
    s = Suite(viewport=vp, desktop=False)
    with s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(800)
        g = pg.evaluate(GEO)
        print("\n===== %s =====" % name)
        print("  W/H=%s/%s  groundY=%s  inner=%s  dpr=%s"
              % (g["W"], g["H"], g["groundY"], g["inner"], g["dpr"]))
        print("  #cv CSS=%s  attr=%s" % (g["cvCSS"], g["cvAttr"]))
        print("  touch=%s ui=%s body.class=%r" % (g["touch"], g["ui"], g["cls"]))
        print("  墙：%s" % json.dumps(g["walls"], ensure_ascii=False))
        st = pg.evaluate(FLY)
        pg.wait_for_timeout(1400)
        r = pg.evaluate(FLYREAD)
        print("  球从 x=%.0f 以 4000px/s 向右飞 1.4s → x=%s vx=%s（W=%s）%s"
              % (st["x"], r["x"], r["vx"], r["W"],
                 "  出界！" if r["x"] > r["W"] else "  被挡住 ✓"))
        print("  PAGEERRORS:", s.pageerrors[:3])
