# -*- coding: utf-8 -*-
"""先量：Matter 的碰撞流水线里，哪些函数是可挂载的钩子？圆体当前如何被表示？"""
import os, sys
from playwright.sync_api import sync_playwright
URL = "file:///" + os.path.abspath("index.html").replace("\\", "/")
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_page(viewport={"width":1400,"height":900})
    pg.goto(URL); pg.wait_for_timeout(700)
    print(pg.evaluate("""()=>{
      var out={};
      out.hasCollision = !!(Matter.Collision && Matter.Collision.collides);
      out.hasDetector  = !!(Matter.Detector && Matter.Detector.collisions);
      out.hasPairs     = !!(Matter.Pairs && Matter.Pairs.update);
      out.hasResolver  = !!(Matter.Resolver && Matter.Resolver.solvePosition);
      out.engineUpdate = Matter.Engine.update.toString().slice(0,900);
      out.detCollisions = out.hasDetector ? Matter.Detector.collisions.toString().slice(0,700) : '';
      out.collidesSrc = out.hasCollision ? Matter.Collision.collides.toString().slice(0,300) : '';
      return out;}"""))
    # 造一个圆 + 一条直线段，看 Matter 报出的接触面
    r = pg.evaluate("""()=>{
      var st=[],B=mkBoundary([[400,500],[600,500]],{shape:'line',closed:false});
      var ball=mkBoundary([[500,300]],{shape:'circle'});
      ball.rad=20; ball.th=0;
      return {kinds:Object.keys(ball), wshape:ball.wshape, rad:ball.rad,
              mbType:ball.mb?ball.mb.label:null,
              cr:ball.mb?ball.mb.circleRadius:null,
              nv:ball.mb?ball.mb.vertices.length:null};
    }""")
    print("圆体表示:", r)
    br.close()
