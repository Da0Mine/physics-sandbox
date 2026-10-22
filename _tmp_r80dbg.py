# -*- coding: utf-8 -*-
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

with Suite(viewport=(1400,900), html="index.html") as s:
    pg = s.page; pg.goto(s.url); pg.wait_for_timeout(900)
    # 建杆 + 笔画
    st = pg.evaluate("""()=>{
      clearAll(); GRAV=2600;
      var rod=makeRod(700,430,0,0); rod.grav=0;
      var stk=mkBoundary([[650,230],[750,230]],{shape:'poly',closed:false});
      window.__rod=rod; window.__stk=stk;
      return {rodKind:rod.kind, inBodies:bodies.indexOf(rod), rodMb:!!rod.mb,
              rodLen:rod.len};}"""
    )
    print("初始:", st)
    # 手动复刻建板
    r = pg.evaluate("""()=>{
      var B=window.__rod;
      var in0=(B.anc[0]?ROD_MIRROR_INSET:0),in1=(B.anc[1]?ROD_MIRROR_INSET:0);
      var ml=Math.max(8,(B.len||170)-in0-in1);
      var tht=B.th||0,ux=Math.cos(tht),uy=Math.sin(tht);
      var mx=B.x+ux*(in1-in0)/2,my=B.y+uy*(in1-in0)/2;
      B.mb=Matter.Bodies.rectangle(mx,my,ml,ROD_HH*2,
            {isStatic:true,friction:0.4,restitution:0,slop:0.02,
             collisionFilter:{group:ROD_HOST_CGROUP}});
      B.mb._rodRef=B;
      Matter.Body.setAngle(B.mb,tht);
      Matter.Composite.add(MW.wLayer,B.mb);
      return {made:!!B.mb, ml:ml, mx:mx, my:my, inWorld:MW.wLayer.bodies.length,
              allBodies:Matter.Composite.allBodies(MW.engine.world).length};}"""
    )
    print("建板:", r)
    pg.wait_for_timeout(1500)
    q = pg.evaluate("""()=>{var B=window.__rod, S=window.__stk;
      return {rodMb:!!B.mb, rodY:B.y,
              stY:(S.rings&&S.rings.length)?null:null,
              stBot:(function(){var w=bndPts(S),m=-1e9;for(var i=0;i<w.length;i++)if(w[i][1]>m)m=w[i][1];return m;})(),
              groundY:groundY};}"""
    )
    print("1.5s 后:", q)
