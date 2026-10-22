# -*- coding: utf-8 -*-
# _diag_r131f.py —— 绳穿透空中物体：定位失败模式。
#   用户：「但是现在绳子还是会穿透空中的物体」。
#   现有碰撞只查**节点**（Query.point）：节点在体外、中间的**段**横穿薄板时查不到 ——
#   这是「绳子搭在薄板上从中间切过去」的候选机理。
#   两个案：
#     A 静态搭板：绳双端锚定、长度>跨度 ⇒ 垂下来搭在薄板上 —— 量 ①节点在体内数 ②段中点在体内数
#     B 动态荡过：摆锤带着绳荡过悬浮方块 —— 逐帧量穿透帧数与深度
# 用法：python _diag_r131f.py [html]
import os, sys
from playwright.sync_api import sync_playwright

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

SETUP_A = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE='uni';
  var g=placeDevice('ground',700,900);
  function circ(cx,cy,r){var p=[];for(var k=0;k<48;k++){var a=k/48*6.2832;p.push([cx+Math.cos(a)*r,cy+Math.sin(a)*r]);}
    var c=mkBoundary(p,{shape:'circle',rad:r,closed:true});c.fixed=true;if(c.mb)Matter.Body.setStatic(c.mb,true);return c;}
  var A=circ(430,300,40), C2=circ(770,300,40);
  var plank=placeDevice('ground',600,520,240);   // 薄板（厚 18px）横在两锚点中间下方
  var rope=makeRope(430,340,770,340);            // 跨度 340 = len
  springTryAnchor(rope);
  springSetLen(rope,560);                        // 加长 140px ⇒ 中央垂深 ~150px，真正搭上板（板顶 511）
  window.__rope=rope;window.__plank=plank;
  return {a0:!!(rope.anc[0]&&rope.anc[0].B===A),a1:!!(rope.anc[1]&&rope.anc[1].B===C2),
          len:rope.len,nodes:rope.nodes.length,plankY:plank.y,plankH:plank.hh};
}"""

MEAS = r"""()=>{
  var r=window.__rope,plank=window.__plank;
  if(!r||!r.nodes)return null;
  var pts=[[r.e0.x,r.e0.y]];
  for(var i=0;i<r.nodes.length;i++)pts.push([r.nodes[i].x,r.nodes[i].y]);
  pts.push([r.e1.x,r.e1.y]);
  var nodeIn=0,midIn=0,minDist=1e9;
  for(i=0;i<pts.length;i++){
    var hits=Matter.Query.point([plank.mb],{x:pts[i][0],y:pts[i][1]});
    if(hits&&hits.length)nodeIn++;
    var q=hostClosestPoint(plank,pts[i][0],pts[i][1]);
    if(q){var dd=Math.hypot(q.x-pts[i][0],q.y-pts[i][1]);if(dd<minDist)minDist=dd;}
  }
  for(i=0;i<pts.length-1;i++){
    var mx=(pts[i][0]+pts[i+1][0])/2,my=(pts[i][1]+pts[i+1][1])/2;
    var h2=Matter.Query.point([plank.mb],{x:mx,y:my});
    if(h2&&h2.length)midIn++;
  }
  return {nodeIn:nodeIn,midIn:midIn,minDist:+minDist.toFixed(2)};
}"""

SETUP_B = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE='uni';
  var g=placeDevice('ground',700,1200);
  var box=placeDevice('ground',600,420,160);     // 悬浮薄板
  var ap=[];for(var k=0;k<48;k++){var a=k/48*6.2832;ap.push([330+Math.cos(a)*40,300+Math.sin(a)*40]);}
  var A=mkBoundary(ap,{shape:'circle',rad:40,closed:true});A.fixed=true;if(A.mb)Matter.Body.setStatic(A.mb,true);
  var rope=makeRope(330,340,690,340);
  springTryAnchor(rope);
  var bp=[];for(k=0;k<48;k++){a=k/48*6.2832;bp.push([690+Math.cos(a)*28,340+Math.sin(a)*28]);}
  var Bc=mkBoundary(bp,{shape:'circle',rad:28,closed:true});
  springTryAnchorByHost(Bc);
  Matter.Body.setVelocity(Bc.mb,{x:9,y:0});      // 摆锤向右荡过板端
  window.__rope=rope;window.__plank=box;
  return {ok:1,len:rope.len,nodes:rope.nodes.length};
}"""

WATCH_B = r"""()=>{
  var r=window.__rope,plank=window.__plank;
  var pts=[[r.e0.x,r.e0.y]];
  for(var i=0;i<r.nodes.length;i++)pts.push([r.nodes[i].x,r.nodes[i].y]);
  pts.push([r.e1.x,r.e1.y]);
  var nodeIn=0,midIn=0;
  for(i=0;i<pts.length;i++){var h=Matter.Query.point([plank.mb],{x:pts[i][0],y:pts[i][1]});if(h&&h.length)nodeIn++;}
  for(i=0;i<pts.length-1;i++){
    var mx=(pts[i][0]+pts[i+1][0])/2,my=(pts[i][1]+pts[i+1][1])/2;
    var h2=Matter.Query.point([plank.mb],{x:mx,y:my});if(h2&&h2.length)midIn++;}
  return {nodeIn:nodeIn,midIn:midIn};
}"""

SETUP_C = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE='uni';
  var g=placeDevice('ground',700,900);
  function circ(cx,cy,r){var p=[];for(var k=0;k<48;k++){var a=k/48*6.2832;p.push([cx+Math.cos(a)*r,cy+Math.sin(a)*r]);}
    var c=mkBoundary(p,{shape:'circle',rad:r,closed:true});c.fixed=true;if(c.mb)Matter.Body.setStatic(c.mb,true);return c;}
  var A=circ(430,300,40), C2=circ(770,300,40);
  var rope=makeRope(430,340,770,340);            // 跨度 340 = len（完全绷直）
  springTryAnchor(rope);
  // 一个悬浮方块压在绳线正中（绳线 y=340，方块中心 (600,345)，半高 30 ⇒ 覆盖 315~375）
  var blk=mkBoundary([[560,315],[640,315],[640,375],[560,375]],{shape:'poly',closed:true});
  blk.fixed=true;if(blk.mb)Matter.Body.setStatic(blk.mb,true);
  window.__rope=rope;window.__plank=blk;
  return {ok:1,len:rope.len,nodes:rope.nodes.length,de:+Math.hypot(rope.e1.x-rope.e0.x,rope.e1.y-rope.e0.y).toFixed(1)};
}"""

def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": 1400, "height": 1000})
        pg.goto("file:///" + os.path.abspath(HTML).replace("\\", "/"))
        pg.wait_for_timeout(700)
        print("=== A: 静态搭板（垂度搭在薄板上，2.5s）===")
        r = pg.evaluate(SETUP_A, {})
        print("  setup:", r)
        for t in (0.3, 1.0, 2.5):
            pg.wait_for_timeout(int(t * 1000) if t == 0.3 else 700)
            print("   t+%.1fs" % t, pg.evaluate(MEAS, {}))
        print("=== B: 动态荡过悬浮板（3s，每 0.5s 查）===")
        pg.evaluate(SETUP_B, {})
        for t in range(6):
            pg.wait_for_timeout(500)
            print("   t+%.1fs" % ((t + 1) * 0.5), pg.evaluate(WATCH_B, {}))
        print("=== C: 绷直绳 + 方块压线（R131-8 绷直分支是否跳过碰撞）===")
        pg.evaluate(SETUP_C, {})
        for t in range(6):
            pg.wait_for_timeout(500)
            print("   t+%.1fs" % ((t + 1) * 0.5), pg.evaluate(WATCH_B, {}))
        # 截图：A（搭板）与 C（绷直压线）区域放大看
        pg.evaluate(SETUP_A, {}); pg.wait_for_timeout(2500)
        pg.screenshot(path="_shot_rope_A.png", clip={"x":380,"y":250,"width":460,"height":340})
        pg.evaluate(SETUP_C, {}); pg.wait_for_timeout(2500)
        pg.screenshot(path="_shot_rope_C.png", clip={"x":420,"y":240,"width":400,"height":200})
        br.close()
    print("DONE")

main()
