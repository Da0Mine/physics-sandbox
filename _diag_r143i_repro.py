# -*- coding: utf-8 -*-
"""诊断（不入册）：动态复现用户截图场景（墙 + 箱子 + 弹簧），逐帧量「端点离宿主表面多远」。

用户逐字（2026-10-15）：
> 「……你看这都没固定到物体上，有一定距离，虚空吸附啊」（附截图 `_user_shot_r2/r3.png`）
截图解析（距离变换，锚点圆点绘制半径 4.4 世界 px ⇒ 图/世界 **缩放 = 8.55/4.4 = 1.943**）：
  两张图里弹簧两端都**画出了锚点圆点**，右端圆点边缘距箱子左边缘墨线 **1.45~1.5 图 px**
  = **0.75 世界 px** —— 静态几何上几乎贴着。

所以「有一定距离」只可能出现在**动态**里：锚点记对之后，某一帧端点没跟上宿主。
本诊断就逐帧量 `|e1 − hostClosestPoint(host, e1)|`（端点偏离宿主表面的量），
以及端点是否落在宿主内部，连跑 2 秒。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

SETUP = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  TIME_SCALE=1;
  function rect(cx,cy,hw,hh){
    return mkBoundary([[cx-hw,cy-hh],[cx+hw,cy-hh],[cx+hw,cy+hh],[cx-hw,cy+hh]],
                      {shape:'poly',closed:true});
  }
  var gy=(typeof groundY!=='undefined')?groundY:601;
  var WALL=rect(400,400,10,180);
  if(!WALL)return {err:'no-wall'};
  WALL.fixed=true;try{if(WALL.mb)Matter.Body.setStatic(WALL.mb,true);}catch(e){}
  /* 箱子：底边刚好落在地面上 */
  var BH=27,BW=42;
  var BOX=rect(700,gy-BH,BW,BH);
  if(!BOX)return {err:'no-box'};
  /* 弹簧：从墙右面 (410,gy-BH) 拉到箱子左面外 10px（模拟用户「拖到附近松手」） */
  var ay=gy-BH, ax=410;
  var S=makeSpring(ax,ay, ax+200, ay);
  if(!S)return {err:'no-spring'};
  window.__WALL=WALL;window.__BOX=BOX;window.__S=S;
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  return {ok:true,gy:gy,wall:{x:WALL.x,y:WALL.y},box:{x:BOX.x,y:BOX.y},len:S.len};
}"""

# 真鼠标：把弹簧右端从 (610, 574) 拖到箱子左面外 10px 处松手
def anchor_js(box_left_x, y):
    return r"""()=>{
  var S=window.__S,BOX=window.__BOX;
  var e=S.e1;
  /* 直接调产品的吸附入口（= pointerup 走的那一条）：把自由端摆在箱子左面外 10px */
  e.x=%f-10; e.y=%f;
  if(typeof refreshSpringGeom==='function')refreshSpringGeom(S);
  var before={x:e.x,y:e.y};
  if(typeof springTryAnchor==='function')springTryAnchor(S);
  var a=S.anc[1];
  return {before:before,after:{x:S.e1.x,y:S.e1.y},
          anchored:!!a, hostIsBox:!!(a&&a.B===BOX),
          insideInk:(typeof hostInsideInk==='function')?hostInsideInk(BOX,S.e1.x,S.e1.y):null};
}""" % (box_left_x, y)

WATCH = r"""()=>{
  var S=window.__S,BOX=window.__BOX;
  if(!window.__W||window.__W.length===0){window.__W=[];}
  var e=S.e1,q=null;
  try{q=hostClosestPoint(BOX,e.x,e.y);}catch(err){}
  var err=q?Math.hypot(e.x-q.x,e.y-q.y):-1;
  window.__W.push({err:+err.toFixed(3),e:+(e.x).toFixed(1),
                   bx:+(BOX.x).toFixed(1),by:+(BOX.y).toFixed(1),
                   ins:(typeof hostInsideInk==='function')?hostInsideInk(BOX,e.x,e.y):null,
                   vx:+(BOX.vx||0).toFixed(0),vy:+(BOX.vy||0).toFixed(0)});
  return window.__W.length;
}"""


def main():
    with Suite(html="index.html", viewport=(1432, 751)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        r = pg.evaluate(SETUP)
        print("setup:", r)
        pg.wait_for_timeout(120)
        # 箱子左面世界 x
        bl = pg.evaluate("()=>window.__BOX.x-(window.__BOX.hw||42)")
        by = pg.evaluate("()=>window.__BOX.y")
        a = pg.evaluate(anchor_js(bl, by))
        print("锚定:", a)
        # 逐帧观测 2 秒
        pg.evaluate("()=>{window.__W=[];}")
        for _ in range(120):
            pg.evaluate(WATCH)
            pg.wait_for_timeout(16)
        w = pg.evaluate("()=>window.__W")
        errs = [x["err"] for x in w if x["err"] >= 0]
        ins = sum(1 for x in w if x["ins"])
        print("样本 %d  最大 err=%.2f 平均=%.2f  端点落在宿主内部帧数=%d"
              % (len(w), max(errs), sum(errs) / len(errs), ins))
        worst = sorted(w, key=lambda x: -x["err"])[:5]
        print("最差 5 帧:", worst)
        print("首 3 帧:", w[:3], " 末 3 帧:", w[-3:])
        s.page.screenshot(path="_diag_r143i_repro.png")


if __name__ == "__main__":
    main()
