# -*- coding: utf-8 -*-
# _diag_r131.py —— R131 四项验证
#   A：高中模式绳挂 4000kg 下坠——不脱钩（d≤len+2、锚点钉材料点：绳端与宿主表面距离≤2px）
#   B：柔性绳阻断+耷拉——绳荡过固定板被挡住，稳定后节点不穿透且贴表面
#   C：铰链不吸附绳——铰链放到绳端旁，anc 不指向绳
#   D：wair 全局——设置后场上所有 W 体 mb.frictionAir 同步
# 用法：python _diag_r131.py
import os
from playwright.sync_api import sync_playwright

SETUP_AB = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE='high';
  var g=placeDevice('ground',700,900);
  // 上端固定圆（static）+ 绳 + 下端 4000kg 圆
  var ap=[];for(var k=0;k<48;k++){var a=k/48*6.2832;ap.push([600+Math.cos(a)*45,250+Math.sin(a)*45]);}
  var A=mkBoundary(ap,{shape:'circle',rad:45,closed:true});A.fixed=true;if(A.mb)Matter.Body.setStatic(A.mb,true);
  var bp=[];for(k=0;k<48;k++){a=k/48*6.2832;bp.push([600+Math.cos(a)*40,700+Math.sin(a)*40]);}
  var Bc=mkBoundary(bp,{shape:'circle',rad:40,closed:true});
  if(Bc.mb)Matter.Body.setMass(Bc.mb,4000);
  var rope=makeRope(600,295,600,660);
  springTryAnchor(rope);
  Matter.Sleeping.set(A.mb,false);Matter.Sleeping.set(Bc.mb,false);
  window.__A=A;window.__B=Bc;window.__rope=rope;
  return {ok:1,len:rope.len,anc0:rope.anc[0]?rope.anc[0].B===A:null,anc1:rope.anc[1]?rope.anc[1].B===Bc:null,
          mB:Bc.mb?Math.round(Bc.mb.mass):null,nodes:rope.nodes?rope.nodes.length:0};
}"""

WATCH_AB = r"""()=>{
  var A=window.__A,B=window.__B,r=window.__rope;
  var d=Math.hypot(r.e1.x-r.e0.x,r.e1.y-r.e0.y);
  // 绳端钉材料点：锚点应始终在宿主表面（hostClosestPoint 距离 ≤2px）
  var gapA=null,gapB=null;
  if(r.anc[0]&&r.anc[0].B){var q0=hostClosestPoint(A,r.e0.x,r.e0.y);gapA=q0?Math.hypot(q0.x-r.e0.x,q0.y-r.e0.y):null;}
  if(r.anc[1]&&r.anc[1].B){var q1=hostClosestPoint(B,r.e1.x,r.e1.y);gapB=q1?Math.hypot(q1.x-r.e1.x,q1.y-r.e1.y):null;}
  return {d:+d.toFixed(1),over:+(d-r.len).toFixed(2),gapA:gapA==null?null:+gapA.toFixed(2),gapB:gapB==null?null:+gapB.toFixed(2),
    yB:+B.y.toFixed(1),nodes:r.nodes?r.nodes.length:0};
}"""

SETUP_B = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE='uni';
  var g=placeDevice('ground',700,900);
  // 固定板（阻断物）在空中 (600,450) 水平放置
  var plank=placeDevice('ground',600,450,240);   // 地面器件=固定板
  // 绳锚点 A(430,300) 固定圆，绳长 340，末端自由摆锤会荡过板
  var ap=[];for(var k=0;k<48;k++){var a=k/48*6.2832;ap.push([430+Math.cos(a)*40,300+Math.sin(a)*40]);}
  var A=mkBoundary(ap,{shape:'circle',rad:40,closed:true});A.fixed=true;if(A.mb)Matter.Body.setStatic(A.mb,true);
  var rope=makeRope(430,340,770,340);
  springTryAnchor(rope);
  // 摆锤挂末端
  var bp=[];for(k=0;k<48;k++){a=k/48*6.2832;bp.push([770+Math.cos(a)*30,340+Math.sin(a)*30]);}
  var Bc=mkBoundary(bp,{shape:'circle',rad:30,closed:true});
  springTryAnchorByHost(Bc);
  window.__A=A;window.__rope=rope;window.__plank=plank;
  return {ok:1,len:rope.len,anc0:rope.anc[0]?rope.anc[0].B===A:null,anc1:rope.anc[1]?rope.anc[1].B===Bc:null,
          nodes:rope.nodes?rope.nodes.length:0,plankY:plank.y};
}"""

WATCH_B = r"""()=>{
  var r=window.__rope,p=window.__plank;
  var ns=r.nodes||[];
  // 穿透计数：节点落在任何可碰撞体内部
  var mbs=ropeCollidables(),pen=0,onPlank=0;
  for(var i=0;i<ns.length;i++){
    var hits=Matter.Query.point(mbs,{x:ns[i].x,y:ns[i].y});
    if(hits&&hits.length)pen++;
    if(Math.abs(ns[i].y-p.y)<4&&Math.abs(ns[i].x-p.x)<130)onPlank++;
  }
  // 耷拉判定：板上方的节点（y < plank.y-10）与板下方的节点同时存在 = 绳搭板垂下
  var above=0,below=0;
  for(i=0;i<ns.length;i++){if(ns[i].y<p.y-14)above++;if(ns[i].y>p.y+14)below++;}
  return {nodes:ns.length,pen:pen,onPlank:onPlank,above:above,below:below};
}"""

SETUP_C = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE='uni';
  var g=placeDevice('ground',700,900);
  var A=placeDevice('ground',600,300,200);   // 固定板
  var rope=makeRope(600,350,600,500);
  springTryAnchor(rope);                     // 绳上端锚到板
  // 铰链放到绳自由端旁
  var hg=makeHinge(601,498);
  springTryAnchor(hg);
  window.__hg=hg;window.__rope=rope;
  var a0=hg.anc[0],a1=hg.anc[1];
  return {h0:a0?(a0.B.rope?'ROPE':(a0.B.hinge?'HINGE':a0.B.kind)):null,
          h1:a1?(a1.B.rope?'ROPE':(a1.B.hinge?'HINGE':a1.B.kind)):null};
}"""

SETUP_D = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE='uni';
  var g=placeDevice('ground',700,900);
  var ap=[];for(var k=0;k<48;k++){var a=k/48*6.2832;ap.push([600+Math.cos(a)*40,300+Math.sin(a)*40]);}
  var A=mkBoundary(ap,{shape:'circle',rad:40,closed:true});
  var bp=[];for(k=0;k<48;k++){a=k/48*6.2832;bp.push([700+Math.cos(a)*40,300+Math.sin(a)*40]);}
  var Bc=mkBoundary(bp,{shape:'circle',rad:40,closed:true});
  window.__A=A;window.__B=Bc;
  // 模拟面板调 wair=0.1（走 applyParam 咽喉）
  applyParam(A,PARAM_DEFS.wair,0.1);
  return {faA:+A.mb.frictionAir.toFixed(4),faB:+Bc.mb.frictionAir.toFixed(4),
          wA:A.wAir,wB:Bc.wAir,glob:WAIR_GLOBAL};
}"""

def run(pg, setup, steps):
    r = pg.evaluate(setup, {})
    print("setup:", r)
    for label, js, wait in steps:
        if wait: pg.wait_for_timeout(wait)
        if js: print(label, pg.evaluate(js, {}))

def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": 1400, "height": 1000})
        pg.goto("file:///" + os.path.abspath("index.html").replace("\\", "/"))
        pg.wait_for_timeout(700)

        print("=== A: 高中绳挂 4000kg（不脱钩） ===")
        pg.evaluate(SETUP_AB, {})
        pg.wait_for_timeout(300)
        # 抓上端圆提到空中稳住（模拟吊挂）——直接静场 A 已 static，等下坠弹跳落定
        for ms in (500, 1000, 2000, 3000):
            pg.wait_for_timeout(ms if ms==500 else ms-([500,1000,2000,3000][[500,1000,2000,3000].index(ms)-1]))
            print("  t+%dms" % ms, pg.evaluate(WATCH_AB, {}))

        print("=== B: 绳阻断+耷拉 ===")
        pg.evaluate(SETUP_B, {})
        pg.mouse.move(770, 340); pg.wait_for_timeout(80)
        pg.mouse.down(); pg.wait_for_timeout(100)
        # 把摆锤拖到板顶正上方再松手（板 x∈[480,720]、板顶 y≈430）：下坠时链挂板顶、
        # 摆锤垂在板右/下侧 = 真实的「阻断+耷拉」。旧路径拖到板左下方，链在板外松弛
        # （R131-6 只拉不推后松弛链自然下垂、不搭板 —— 旧 below 形态是杆化链伪影）。
        for i in range(1, 16):
            pg.mouse.move(770 - i*11, 340 + i*3); pg.wait_for_timeout(16)
        pg.mouse.up()
        for ms in (800, 2000, 4000):
            pg.wait_for_timeout(ms if ms==800 else ms-([800,2000,4000][[800,2000,4000].index(ms)-1]))
            print("  t+%dms" % ms, pg.evaluate(WATCH_B, {}))

        print("=== C: 铰链不吸绳 ===")
        print(" ", pg.evaluate(SETUP_C, {}))

        print("=== D: wair 全局 ===")
        print(" ", pg.evaluate(SETUP_D, {}))
        br.close()
    print("DONE")

main()
