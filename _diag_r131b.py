# -*- coding: utf-8 -*-
# _diag_r131b.py —— R131 追加两案诊断
#   P：绳链锯齿+跳动（用户截图：两固定盒之间绷直绳画成锯齿且持续跳动）
#      量尺：节点偏离两端连线的最大垂距（锯齿幅度）、相邻两次采样节点位移（跳动幅度）
#   R：抓上物体时下物体不自摆（用户：抓住上面物体，下面的杆+物体应自由运动）
#      场景 R1(uni)/R2(high)：上盒 A 自由、下盒 B、杆连接；真实鼠标抓住 A；B 先被摆到
#      侧偏位形（量尺在 mouse.down 前取），按住不动 2.5s —— B 应像钟摆一样荡回 A 正下方。
#      记录 B.x 收敛过程与 B.mb.isSleeping。
# 用法：python _diag_r131b.py
import os
from playwright.sync_api import sync_playwright

SETUP_P = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE='high';
  var g=placeDevice('ground',700,900);
  function box(cx,cy,r){var p=[];for(var k=0;k<4;k++){var a=k/4*6.2832+0.7854;p.push([cx+Math.cos(a)*r*1.42,cy+Math.sin(a)*r*1.42]);}return mkBoundary(p,{shape:'poly',closed:true});}
  var A=box(600,220,45);A.fixed=true;if(A.mb)Matter.Body.setStatic(A.mb,true);
  var Bc=box(600,520,45);Bc.fixed=true;if(Bc.mb)Matter.Body.setStatic(Bc.mb,true);
  var rope=makeRope(600,265,600,475);       // len=210 = 端距 210 → 绷直
  springTryAnchor(rope);
  window.__rope=rope;window.__A=A;window.__B=Bc;
  return {ok:1,len:rope.len,nodes:rope.nodes?rope.nodes.length:0,
          a0:rope.anc[0]?rope.anc[0].B===A:null,a1:rope.anc[1]?rope.anc[1].B===Bc:null};
}"""

WATCH_P = r"""()=>{
  var r=window.__rope,ns=r.nodes;if(!ns||!ns.length)return{no:1};
  var e0=r.e0,e1=r.e1,dx=e1.x-e0.x,dy=e1.y-e0.y,L=Math.hypot(dx,dy)||1,ux=dx/L,uy=dy/L;
  var dev=0,move=0;
  for(var i=0;i<ns.length;i++){
    var nd=ns[i];
    var t=(nd.x-e0.x)*ux+(nd.y-e0.y)*uy;          // 投影位置
    var px=e0.x+ux*t,py=e0.y+uy*t;
    var dv=Math.hypot(nd.x-px,nd.y-py);
    if(dv>dev)dev=dv;
    var mv=Math.hypot(nd.x-nd.px,nd.y-nd.py);     // verlet 隐含速度=逐帧跳动
    if(mv>move)move=mv;
  }
  return {dev:+dev.toFixed(2),move:+move.toFixed(3),t:performance.now()%1e7|0};
}"""

SETUP_R = r"""(mode)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE=mode;
  var g=placeDevice('ground',700,1200);          // 地面放很低，纯悬空
  function box(cx,cy,r){var p=[];for(var k=0;k<4;k++){var a=k/4*6.2832+0.7854;p.push([cx+Math.cos(a)*r*1.42,cy+Math.sin(a)*r*1.42]);}return mkBoundary(p,{shape:'poly',closed:true});}
  var A=box(600,200,40);                         // 上盒：底面 (600,240)
  var Bc=box(600,440,40);                        // 下盒：顶面 (600,400)
  var rod=makeRod(600,320);
  rodPlaceEnds(rod,600,240,600,400,true);        // 竖直杆 len=160，两端贴两盒表面
  rodTryAnchor(rod);
  A.fixed=true;Matter.Body.setStatic(A.mb,true);   // ★R131-11 竞态修复：抓到之前先钉住
  Matter.Sleeping.set(A.mb,false);Matter.Sleeping.set(Bc.mb,false);
  window.__A=A;window.__B=Bc;window.__rod=rod;
  // 把 B 绕 A 的锚点 (600,240) 转 35°（B 随之转，锚点记在 B 本地系会跟着走）
  var piv={x:600,y:240},L2=200,th=35*Math.PI/180;
  var bx=piv.x+Math.sin(th)*L2,by=piv.y+Math.cos(th)*L2;
  Matter.Body.setAngle(Bc.mb,th);
  Matter.Body.setPosition(Bc.mb,{x:bx,y:by});
  Matter.Sleeping.set(Bc.mb,false);
  return {ok:1,mode:mode,a0:rod.anc[0]?rod.anc[0].B===A:null,a1:rod.anc[1]?rod.anc[1].B===Bc:null,
          Bx:+bx.toFixed(1),By:+by.toFixed(1)};
}"""

SETUP_RF = r"""(mode)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE=mode;
  var g=placeDevice('ground',700,1200);
  function box(cx,cy,r){var p=[];for(var k=0;k<4;k++){var a=k/4*6.2832+0.7854;p.push([cx+Math.cos(a)*r*1.42,cy+Math.sin(a)*r*1.42]);}return mkBoundary(p,{shape:'poly',closed:true});}
  var A=box(600,200,40);
  var Bc=box(600,440,40);
  var rod=makeRod(600,320);
  rodPlaceEnds(rod,600,240,600,400,true);
  rodTryAnchor(rod);
  // 对照：A 直接 fixed（不经过抓握通道）
  A.fixed=true;if(A.mb)Matter.Body.setStatic(A.mb,true);
  Matter.Sleeping.set(Bc.mb,false);
  window.__A=A;window.__B=Bc;window.__rod=rod;
  var piv={x:600,y:240},L2=200,th=35*Math.PI/180;
  var bx=piv.x+Math.sin(th)*L2,by=piv.y+Math.cos(th)*L2;
  Matter.Body.setAngle(Bc.mb,th);
  Matter.Body.setPosition(Bc.mb,{x:bx,y:by});
  Matter.Sleeping.set(Bc.mb,false);
  return {ok:1,mode:mode,fixedA:true,a0:rod.anc[0]?rod.anc[0].B===A:null,a1:rod.anc[1]?rod.anc[1].B===Bc:null};
}"""

WATCH_R = r"""()=>{
  var B=window.__B,A=window.__A,r=window.__rod;
  var err=(function(){var p0=springAnchoredWorld(r,0),p1=springAnchoredWorld(r,1);return +(Math.hypot(p1.x-p0.x,p1.y-p0.y)-r._rodL).toFixed(2);})();
  return {Bx:+B.x.toFixed(1),By:+B.y.toFixed(1),Ax:+A.x.toFixed(1),Ay:+A.y.toFixed(1),
          vmB:B.mb?+(Math.hypot(B.mb.velocity.x,B.mb.velocity.y)*60).toFixed(0):null,
          thB:B.mb?+(B.mb.angle*57.3).toFixed(1):null,
          fa:B.mb?+B.mb.frictionAir.toFixed(3):null,
          sleepB:B.mb?!!B.mb.isSleeping:null,err:err};
}"""

def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": 1400, "height": 1000})
        pg.goto("file:///" + os.path.abspath("index.html").replace("\\", "/"))
        pg.wait_for_timeout(700)

        print("=== P: 绷直绳锯齿+跳动 ===")
        print(" ", pg.evaluate(SETUP_P, {}))
        pg.wait_for_timeout(400)
        for _ in range(6):
            print("  ", pg.evaluate(WATCH_P, {}))
            pg.wait_for_timeout(250)

        for mode in ("uni", "high"):
            print("=== RF(%s): 对照臂 A=fixed 静定，B 应真钟摆震荡 ===" % mode)
            r = pg.evaluate(SETUP_RF, mode)
            print("  setup:", r)
            if not (r.get("a0") and r.get("a1")):
                print("  !! 锚定失败，跳过"); continue
            for tms in (300, 700, 1200, 1800, 2500, 4000, 6000):
                pg.wait_for_timeout(tms if tms == 300 else tms - {300:0,700:300,1200:700,1800:1200,2500:1800,4000:2500,6000:4000}[tms])
                print("   t+%dms" % tms, pg.evaluate(WATCH_R, {}))

            print("=== R(%s): 真实抓握 A 按下不动，B 应钟摆震荡 ===" % mode)
            r = pg.evaluate(SETUP_R, mode)
            print("  setup:", r)
            if not (r.get("a0") and r.get("a1")):
                print("  !! 锚定失败，跳过"); continue
            pg.mouse.move(560, 160); pg.wait_for_timeout(120)   # ★A 是 4 顶点多边形：nearInk 只认采样点 ⇒ 抓左上顶点 (559.8,159.8)
            pg.mouse.down(); pg.wait_for_timeout(120)
            print("   grab:", pg.evaluate("()=>({k:grab?grab.kind:null,isA:grab&&grab.obj===window.__A})" , {}))
            pg.evaluate("()=>{var A=window.__A;A.fixed=false;Matter.Body.setStatic(A.mb,false);Matter.Sleeping.set(A.mb,false);}", {})
            for tms in (300, 700, 1200, 1800, 2500, 4000, 6000):
                pg.wait_for_timeout(tms if tms == 300 else tms - {300:0,700:300,1200:700,1800:1200,2500:1800,4000:2500,6000:4000}[tms])
                print("   t+%dms" % tms, pg.evaluate(WATCH_R, {}))
            pg.mouse.up(); pg.wait_for_timeout(200)
        br.close()
    print("DONE")

main()
