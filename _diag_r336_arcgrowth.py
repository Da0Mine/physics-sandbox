# -*- coding: utf-8 -*-
"""_diag_r336_arcgrowth.py —— 只量不改：定位「arcSetAngle 闭环里位置乘性增长」的**具体一步**。

## 背景（_diag_r330 / r332 / r334 / r335 的结论）
· 真实鼠标拖端点 ⇒ 指数发散；手工连续调 arcSetAngle（th=0）⇒ 一个像素都不动。
· 2x2 因子拆解（r334）：**唯一触发因子 = th != 0**（a1 是否触底无关）。
· r335：纯 arcSetAngle 循环里 B.x 发散到 -3.4e4，但**世界椭圆圆心 wc 恒定**。

## 本支要回答
`buildMatterBody` 末尾的重定位补偿在 th=0 时是恒等（位置完全不动），th!=0 时是什么让它
**相乘**而不是**收敛/线性**？推导（纸面）给出的是「lc 收敛、B.x 每轮加常量」——
与实测「指数」矛盾 ⇒ 必有一步与纸面假设不符。逐轮打印：

    k | 本轮 buildMatterBody 的 pre.x / post.x / δlc | wc_pre / wc_post | mb.parts / mb.angle

判据口径：wc_pre 与 wc_post 应逐轮相等（锚点不漂）；δlc 与 R(−rt)·(pre.x − mb_raw.x) 应一致；
若 δlc 自身逐轮**加倍**，则乘性源就在补偿内部；若 δlc 恒定而 B.x 加倍，则乘性源在别处。
"""

import math
import sys

from _harness import Suite

JS_SETUP = r"""(thDeg)=>{
  for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];
    if(B.kind==='W'){if(B.mb&&MW)Matter.Composite.remove(MW.wLayer,B.mb);B.dead=true;}}
  var r=shapeArcPts(560,420,150,150,0,Math.PI/2);
  var B=mkBoundary(r.pts,{shape:'arc',closed:false,ell:r.ell});
  if(!B)return null;
  window.__ARC=B;
  B.vx=0;B.vy=0;B.om=0;
  B.fixed=true;B.editLock=true;                 // 模拟「按住手柄」：editLock 让重建后保持 static
  if(B.mb)Matter.Body.setStatic(B.mb,true);
  var th=thDeg*Math.PI/180;
  var bc=arcWorldCenter(B);
  B.th=th;if(B.mb)Matter.Body.setAngle(B.mb,th);
  var ac=arcWorldCenter(B);
  B.x+=bc.x-ac.x;B.y+=bc.y-ac.y;                // 把世界椭圆圆心摆回原位（姿态变化不该移动几何）
  if(B.mb)Matter.Body.setPosition(B.mb,{x:B.x,y:B.y});
  arcResample(B);
  // ---- 打桩：记录每次 buildMatterBody 前后的关键量 --------------------------------------
  // ★自噬坑：全局 `function buildMatterBody` 与 `window.buildMatterBody` 是**同一个绑定**，
  //   第二次执行本 setup 时 `buildMatterBody` 已是我上次装的包装函数 ⇒ 必须缓存**原始引用**，
  //   否则包装器调用自己 → RangeError: Maximum call stack size exceeded（首跑实测）。
  window.__log=[];
  if(!window.__bm_orig)window.__bm_orig=buildMatterBody;
  window.__bm=window.__bm_orig;
  window.buildMatterBody=function(BB){
    var e=BB.ell,e0=BB.pts?BB.pts[0]:null;
    var pre={x:BB.x,y:BB.y,th:BB.th||0,rt:(BB._rebuildTh!=null?BB._rebuildTh:(BB.th||0)),
             lcx:e?e.lcx:null,lcy:e?e.lcy:null,
             p0x:e0?e0[0]:null,p0y:e0?e0[1]:null,
             npts:BB.pts?BB.pts.length:0};
    window.__bm(BB);
    var e2=BB.ell,p0=BB.pts?BB.pts[0]:null;
    window.__log.push({pre:pre,post:{
      x:BB.x,y:BB.y,th:BB.th||0,
      lcx:e2?e2.lcx:null,lcy:e2?e2.lcy:null,
      p0x:p0?p0[0]:null,p0y:p0?p0[1]:null,
      mpx:BB.mb?BB.mb.position.x:null,mpy:BB.mb?BB.mb.position.y:null,
      ang:BB.mb?BB.mb.angle:null,
      np:BB.mb&&BB.mb.parts?BB.mb.parts.length:null,
      hw:BB.hw,hh:BB.hh}});
  };
  return {x:B.x,y:B.y,lcx:B.ell.lcx,a0:B.ell.a0,a1:B.ell.a1};
}"""

JS_READ = r"""()=>{
  var B=window.__ARC;
  if(!B||B.dead)return null;
  var e=B.ell,c=Math.cos(B.th||0),s=Math.sin(B.th||0);
  var wcx=B.x+e.lcx*c-e.lcy*s, wcy=B.x*0+B.y+e.lcx*s+e.lcy*c;
  return {x:B.x,y:B.y,th:B.th||0,a0:e.a0,a1:e.a1,lcx:e.lcx,lcy:e.lcy,wcx:wcx,wcy:wcy,
          npts:B.pts?B.pts.length:0,p0x:B.pts&&B.pts.length?B.pts[0][0]:null};
}"""

# ★逐字复刻 pointermove 的 grab.kind==='arcedit' 分支（指针固定 px,py）
JS_STEP = r"""(pt)=>{
  var Ab=window.__ARC;
  var wcA=arcWorldCenter(Ab);
  var waA=Math.atan2(pt[1]-wcA.y, pt[0]-wcA.x);
  arcSetAngle(Ab,1,arcParamFromWorldAng(Ab,snapAngle90(waA)));
  return 1;
}"""

JS_DRAIN = r"""(from)=>{
  var L=window.__log,out=[];
  for(var i=from;i<L.length;i++){var o=L[i];
    out.push([o.pre.x,o.pre.y,o.pre.rt,o.pre.lcx,o.pre.lcy,o.pre.p0x,o.pre.npts,
              o.post.x,o.post.y,o.post.lcx,o.post.lcy,o.post.p0x,
              o.post.mpx,o.post.mpy,o.post.ang,o.post.np,o.post.hw,o.post.hh]);}
  return out;
}"""


def rot(x, y, th):
    c, s = math.cos(th), math.sin(th)
    return (x * c - y * s, x * s + y * c)


def run(pg, label, th_deg, n=10):
    print("\n===== %s（th=%g°）=====" % (label, th_deg))
    st = pg.evaluate(JS_SETUP, th_deg)
    pg.wait_for_timeout(80)
    if st is None:
        print("  建体失败"); return
    r0 = pg.evaluate(JS_READ)
    tgt_param = r0["a0"] + math.radians(40)
    tgt_world = tgt_param + r0["th"]
    px = r0["wcx"] + math.cos(tgt_world) * 150.0
    py = r0["wcy"] + math.sin(tgt_world) * 150.0
    print("  指针=(%.2f,%.2f) 目标 param=%.2f°（世界 %.2f°）"
          % (px, py, math.degrees(tgt_param), math.degrees(tgt_world)))
    print("  起: x=%.3f y=%.3f th=%.3f° lc=(%.3f,%.3f) wc=(%.3f,%.3f) a0=%.2f° a1=%.2f°"
          % (r0["x"], r0["y"], math.degrees(r0["th"]), r0["lcx"], r0["lcy"],
             r0["wcx"], r0["wcy"], math.degrees(r0["a0"]), math.degrees(r0["a1"])))

    print("  %-3s | %-11s %-11s %-11s | %-9s %-9s | %-9s %-9s | %-6s %-6s %-6s %-9s"
          % ("k", "pre.x", "post.x", "δlc(旋回)", "wc_pre", "wc_post", "B.x", "mb.x",
             "parts", "ang°", "hw", "p0x"))
    seen = pg.evaluate("()=>window.__log.length")
    last = r0
    for k in range(n):
        pg.evaluate(JS_STEP, [px, py])
        rows = pg.evaluate(JS_DRAIN, seen)
        seen += len(rows)
        r = pg.evaluate(JS_READ)
        if rows:
            for o in rows:
                (prex, prey, rt, plc_x, plc_y, pp0x, pn,
                 pox, poy, polc_x, polc_y, pop0x, mpx, mpy, ang, np_, hw, hh) = o
                # δlc 旋回世界系：R(rt)·δlc —— 「重建给几何带来的世界位移」
                dlx, dly = polc_x - plc_x, polc_y - plc_y
                wx, wy = rot(dlx, dly, rt)
                # 世界椭圆圆心：pre 侧用 pre.x + R(rt)·lc；post 侧用 post.x + R(rt)·lc
                prx, pry = rot(plc_x, plc_y, rt)
                poxr, poyr = rot(polc_x, polc_y, rt)
                wc_pre = (prex + prx, prey + pry)
                wc_post = (pox + poxr, poy + poyr)
                print("  %-3d | %-11.3f %-11.3f (%9.4f,%9.4f) | %-9.3f %-9.3f | %-9.3f %-9.3f | %-6s %-6.3f %-6.2f %-9.3f"
                      % (k, prex, pox, wx, wy, wc_pre[0], wc_post[0],
                         pox, mpx or 0, np_, math.degrees(ang or 0), hw or 0, pop0x or 0))
                print("      | wc.y: pre=%.3f post=%.3f   δlc(本地)=(%9.4f,%9.4f)  Δwc=(%.5f,%.5f)"
                      % (wc_pre[1], wc_post[1], dlx, dly,
                         wc_post[0] - wc_pre[0], wc_post[1] - wc_pre[1]))
        print("  >>> npts=%s a1=%.3f° B=(%.3f,%.3f) wc=(%.3f,%.3f) p0x=%.3f"
              % (r["npts"], math.degrees(r["a1"]), r["x"], r["y"], r["wcx"], r["wcy"], r["p0x"]))
        last = r
        if not (abs(r["x"]) < 1e12 and abs(r["y"]) < 1e12):
            print("  ★ 已越界，提前停")
            break
    return last


def main():
    with Suite(viewport=(1400, 900)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        run(pg, "A  th=0°（对照）", 0.0, n=4)
        run(pg, "B  th=141.73°（发散臂）", 141.73, n=10)
        print("\npageerrors:", [x for x in s.pageerrors if 'ResizeObserver' not in x][:3])
        print("R336_DIAG_DONE")
        return 0


if __name__ == "__main__":
    sys.exit(main())