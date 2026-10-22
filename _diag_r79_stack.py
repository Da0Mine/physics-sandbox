# -*- coding: utf-8 -*-
"""只抓解析通道打开后的第一条异常栈。"""
import os, sys
from playwright.sync_api import sync_playwright
URL = "file:///" + os.path.abspath("index.html").replace("\\", "/")
LIVE = open("_diag_r75_live.py", encoding="utf-8").read()
LIVE_SETUP = LIVE.split('JS_SETUP = r"""', 1)[1].split('"""', 1)[0]
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_page(viewport={"width":1400,"height":900})
    pg.goto(URL); pg.wait_for_timeout(800)
    pg.evaluate("""()=>{window.__ERRS=[];
      window.addEventListener('error',function(e){
        if(window.__ERRS.length<3)window.__ERRS.push((e.error&&e.error.stack)||e.message);
      });}""")
    pg.evaluate("()=>{CIRCLE_ANALYTIC=true;clearAll();}")
    pg.wait_for_timeout(200)
    pg.evaluate("(a)=>{window.__LX=a[0];window.__LY=a[1];}", [440.0, 320.0])
    print("setup:", pg.evaluate(LIVE_SETUP))
    pg.wait_for_timeout(12000)
    for e in pg.evaluate("()=>window.__ERRS"):
        print("----")
        print(e)
    # 再看一帧里解析通道实际产出的 collision 长什么样
    print("--- 接触对象 ---")
    print(pg.evaluate("""()=>{
      var b=window.__g.ball.mb,out=[];
      var L=MW.engine.pairs.list;
      for(var i=0;i<L.length;i++){var pr=L[i];
        if(!pr.isActive)continue;
        var ca=pr.bodyA,cb=pr.bodyB;
        var pa=(ca&&ca.parent)||ca, pb=(cb&&cb.parent)||cb;
        if(pa!==b&&pb!==b)continue;
        var c=pr.collision;
        out.push({xA:ca&&ca._circleR, xB:cb&&cb._circleR, dep:c.depth,
                  n:[+c.normal.x.toFixed(3),+c.normal.y.toFixed(3)],
                  sup0:c.supports[0]?[+c.supports[0].x.toFixed(2),+c.supports[0].y.toFixed(2),typeof c.supports[0].body]:null,
                  cnt:c.supportCount, pcc:pr.contactCount,
                  parA:!!c.parentA, parB:!!c.parentB, cX:c._circleX});
      }
      return out;}"""))
    br.close()
