# -*- coding: utf-8 -*-
"""_diag_r119e.py —— 诊断：GRAV=0 隔离台上「e_eff = −1.000」到底是真反弹还是假读数

`_diag_r119d.py` 在 A 臂（修复关）也量到 e_eff = −1.000（当 110px/s 那一格才是 0），
与 `_diag_r119.py` 的 A 臂 −0.14 直接矛盾 ⇒ **先怀疑尺子**（通则：改前也绿 = 尺子失效告警）。
本探针只干一件事：把一个 110px/s 的入射过程逐子步打出来，并记录 collisionStart。

要回答的三个问题：
 1. 球到底动没动？x 的轨迹是什么形状（匀速 → 撞 → 反向）？
 2. `positionPrev` 差值在这个配置下还等不等于「求解器速度」？
 3. 撞击瞬间 collisionStart 有没有触发、pair.restitution 是多少、normal 指向哪？

★★首跑踩到的两个坑（都记进 _reg_all.sh 的 R119 注释块了）：
 ① **直接写 `mb.position` 不会动 vertices/bounds** ⇒ 宽相看不见球 ⇒ 球穿墙飞过去，
    量出 A 臂 e_eff = −1.000 的假绿。必须 `Matter.Body.setPosition`。
 ② **忘了设 `window.__L.restFix`** ⇒ 标着「A 臂」的那次实际跑的是**修复开着**的分支
    （110px/s 读到 −57.2px/s = 0.52×110），与 r119d 的 A 臂 0.000 直接矛盾。
    ⇒ 凡「唯一变量 = 某开关」的夹具，SETUP 里必须把开关按臂写死（这里已补 `restFix:!!arg.fix`）。
"""
import os
import sys

from playwright.sync_api import sync_playwright

HTML = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "index.html")
URL = "file:///" + HTML.replace("\\", "/")
VW, VH = 1400, 900
WALL_X, GAP, Y = 700.0, 12.0, 400.0
KICK_V = 110

SETUP = r"""(arg)=>{
  function wipe(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];removeMatterBody(B);bodies.splice(i,1);}}
  wipe();
  PHYS_MODE='uni';
  if(typeof ensureMatter==='function')ensureMatter();
  GRAV=0;
  if(MW&&MW.engine&&MW.engine.gravity)MW.engine.gravity.y=0;
  window.__L={vs:[],ev:[],hooked:false,wall:null,ball:null,restFix:!!arg.fix};
  var w=mkBoundary([[700,-400],[716,-400],[716,1300],[700,1300]],{shape:'rect',closed:true});
  if(w&&w.mb)Matter.Body.setStatic(w.mb,true);
  window.__L.wall=w;
  return {mw:!!MW,wall:!!(w&&w.mb),gr:MW&&MW.engine?MW.engine.gravity.y:null,
          wallPos:w&&w.mb?[+w.mb.position.x.toFixed(1),+w.mb.position.y.toFixed(1)]:null,
          wallVerts:w&&w.mb?w.mb.vertices.map(function(v){return [+v.x.toFixed(1),+v.y.toFixed(1)];}):null};
}"""

DRAW_BALL = r"""()=>{TOOL.mode='shape';TOOL.shape='circle';TOOL.armedKey='shape:circle';}"""

PLACE = r"""(arg)=>{
  var B=null;
  for(var i=bodies.length-1;i>=0;i--){
    if(bodies[i].kind==='W'&&bodies[i].wshape==='circle')B=bodies[i];
  }
  if(!B)return {err:'no-ball'};
  window.__L.ball=B;
  var r=B.rad||12, x=arg.wallX-arg.gap-r;
  // ★仪器坑（R119 现场抓到）：**绝不能**直接写 mb.position ——
  //   Matter 的 position 是 vertices 的派生量，直写 position 只挪质心、不动 vertices/bounds，
  //   宽相（Detector）看的是 bounds ⇒ 球对求解器「原地不动」，一路穿过墙还量出 e_eff=−1.000，
  //   而 A 臂（修复关）本该是 0。必须走 Matter.Body.setPosition：它会 Vertices.translate + Bounds.update。
  //   本产品自己的注释也写了这条契约（index.html:2771）：
  //     setPosition(...,true)  ⇒ positionPrev = 旧位置（velocity = delta）
  //     setPosition(...)       ⇒ positionPrev += delta（速度原样保留）
  Matter.Body.setPosition(B.mb,{x:x,y:arg.y});
  Matter.Body.setAngle(B.mb,0);
  B.mb.positionPrev.x=x;B.mb.positionPrev.y=arg.y;   // 归零速度：positionPrev 跟到新位置
  B.mb.anglePrev=0;B.mb.angularVelocity=0;
  B.mb.velocity.x=0;B.mb.velocity.y=0;
  B.mb.force.x=0;B.mb.force.y=0;
  Matter.Sleeping.set(B.mb,false);
  if(!window.__L.hooked){
    window.__L.hooked=true;
    Matter.Events.on(MW.engine,'beforeUpdate',function(){
      var b=window.__L.ball;
      if(b&&b.mb)window.__L.vs.push([+b.mb.position.x.toFixed(2),
                                    +((b.mb.position.x-b.mb.positionPrev.x)*240).toFixed(2),
                                    +b.mb.velocity.x.toFixed(4),
                                    b.mb.isStatic?1:0,
                                    b.mb.isSleeping?1:0]);
    });
    Matter.Events.on(MW.engine,'collisionStart',function(ev){
      var ps=(ev&&ev.pairs)||[];
      for(var i=0;i<ps.length;i++){
        var pr=ps[i],c=pr&&pr.collision;
        if(!c)continue;
        var a=c.parentA||c.bodyA,b=c.parentB||c.bodyB;
        if(a!==window.__L.ball.mb&&b!==window.__L.ball.mb)continue;
        window.__L.ev.push({n:[+c.normal.x.toFixed(3),+c.normal.y.toFixed(3)],
                            rest:pr.restitution,
                            depth:c.depth!=null?+c.depth.toFixed(3):null,
                            A:a===window.__L.wall.mb?'wall':(a===window.__L.ball.mb?'ball':'?'),
                            B:b===window.__L.wall.mb?'wall':(b===window.__L.ball.mb?'ball':'?')});
      }
    });
  }
  window.__L.vs.length=0;window.__L.ev.length=0;
  return {r:+r.toFixed(2),x:+x.toFixed(2),
          mass:+B.mb.mass.toFixed(3),im:+B.mb.inverseMass.toFixed(5),
          rest:B.mb.restitution,fric:B.mb.friction,
          wFrict:(B.wFrict==null?null:B.wFrict),wEffE:(typeof wEffE==='function'?wEffE(B):null),
          staticByDefault:!!B.mb.isStatic,kind:B.kind,wshape:B.wshape};
}"""


def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL)
        pg.wait_for_timeout(900)
        info = pg.evaluate(SETUP, {"fix": False})
        print("SETUP:", info)
        pg.evaluate(DRAW_BALL)
        pg.mouse.move(300, Y - 12)
        pg.mouse.down()
        pg.mouse.move(300, Y + 12, steps=6)
        pg.mouse.up()
        pg.wait_for_timeout(700)
        p1 = pg.evaluate(PLACE, {"wallX": WALL_X, "gap": GAP, "y": Y})
        print("PLACE#1:", p1)
        pg.wait_for_timeout(300)
        p2 = pg.evaluate(PLACE, {"wallX": WALL_X, "gap": GAP, "y": Y})
        print("PLACE#2:", p2)
        pg.evaluate("(v)=>{Matter.Sleeping.set(window.__L.ball.mb,false);"
                    "Matter.Body.setVelocity(window.__L.ball.mb,{x:v/60,y:0});}", KICK_V)
        pg.wait_for_timeout(1500)
        vs = pg.evaluate("()=>window.__L.vs")
        ev = pg.evaluate("()=>window.__L.ev")
        print("\n子步采样 n=%d（[x, vx_px/s, mb.velocity.x, isStatic, isSleeping]）" % len(vs))
        for i, r in enumerate(vs[:6]):
            print("   #%-3d %s" % (i, r))
        print("   ...")
        for i, r in enumerate(vs[-8:]):
            print("   #%-3d %s" % (len(vs) - 8 + i, r))
        xs = [r[0] for r in vs]
        vsx = [r[1] for r in vs]
        print("\nx: min=%.2f max=%.2f 末=%.2f" % (min(xs), max(xs), xs[-1]))
        print("vx: min=%.2f max=%.2f" % (min(vsx), max(vsx)))
        print("collisionStart（球相关）n=%d: %s" % (len(ev), ev[:4]))
        print("页面异常:", errs[:3] if errs else "无")
        print("R119E_DONE: True")
        br.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
