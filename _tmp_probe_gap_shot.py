# -*- coding: utf-8 -*-
"""临时探针（不入册）：复刻用户截图的位形并**截图**，量「线圈端帽 ↔ 方块」的距离。

用户截图 `clipboard-2026-10-15T08-27-00-396Z`：墙 + 水平弹簧（左端连墙）+ 方块。
逐像素量到的关键量（图坐标）：
  · 墙 x∈[163,176]   · 线圈锯齿 x∈[215,341]   · **端帽(实心圆) x∈[341,358] 中心≈349**
  · 方块左边框 x∈[360,369]（高 97px）   ⇒ 端帽右缘距方块 **2px**
本探针照抄这个位形，**吸附之后**截图，用同样的方法量一次：应该也是 ~2px 才说明行为一致。
"""
import math
import sys

from _harness import Suite

FIX = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  if(window.__colOrig)Matter.Collision.collides=window.__colOrig;
  PHYS_MODE='uni';
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  function rect(cx,cy,hw,hh){return mkBoundary([[cx-hw,cy-hh],[cx+hw,cy-hh],[cx+hw,cy+hh],[cx-hw,cy+hh]],
                                               {shape:'poly',closed:true});}
  var WALL=rect(cfg.wallx,cfg.wally,9,130);
  if(!WALL)return {err:'no-wall'};
  WALL.fixed=true; try{if(WALL.mb)Matter.Body.setStatic(WALL.mb,true);}catch(e){}
  var BOX=rect(cfg.boxx,cfg.boxy,70,55);
  if(!BOX)return {err:'no-box'};
  var S=makeSpring(cfg.e0x,cfg.e0y,cfg.e1x,cfg.e1y);
  if(!S)return {err:'no-spring'};
  S.len=cfg.len;
  S.anc[0]={B:WALL};
  if(typeof springAnchorOffset==='function')springAnchorOffset(S,0);
  if(typeof refreshSpringGeom==='function')refreshSpringGeom(S);
  window.__S=S;window.__WALL=WALL;window.__BOX=BOX;
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  return {ok:true};
}"""

ATTACH = r"""()=>{
  var S=window.__S,BOX=window.__BOX;
  try{Matter.Body.setPosition(BOX.mb,{x:582,y:400});BOX.x=582;BOX.y=400;}catch(e){}
  if(typeof refreshSpringGeom==='function')refreshSpringGeom(S);
  var pre=distToHost(BOX,S.e1.x,S.e1.y);
  if(typeof springTryAnchorByHost==='function')springTryAnchorByHost(BOX);
  var post=distToHost(BOX,S.e1.x,S.e1.y);
  // 线圈退让量（产品自己的口径）
  var ux=S.e1.x-S.e0.x,uy=S.e1.y-S.e0.y,d=Math.hypot(ux,uy)||1;ux/=d;uy/=d;
  var surf=(typeof springHostSurfDist==='function')?springHostSurfDist(BOX,S.e1.x,S.e1.y,-ux,-uy):null;
  return {anc:[!!S.anc[0],!!S.anc[1]],
          e1:[+S.e1.x.toFixed(2),+S.e1.y.toFixed(2)],
          preDist:+pre.toFixed(2),postDist:+post.toFixed(2),
          coilRetreat:surf===null?null:+surf.toFixed(2),
          boxL:+(BOX.x-BOX.hw).toFixed(2),boxR:+(BOX.x+BOX.hw).toFixed(2),
          box:[+BOX.x.toFixed(2),+BOX.y.toFixed(2)]};
}"""


def main():
    htmls = sys.argv[1:] if len(sys.argv) > 1 else ["index.html"]
    print("=" * 108)
    print("复刻截图位形：墙(300,400) + 水平弹簧 309→500 + 方块左边缘 512（距端点 12px）")
    print("=" * 108)
    for html in htmls:
        with Suite(html=html, viewport=(1432, 751)) as s:
            pg = s.page
            print("-" * 108)
            print("目标：%s" % html)
            print("-" * 108)
            pg.goto(s.url)
            pg.wait_for_timeout(700)
            r = pg.evaluate(FIX, {"wallx": 300.0, "wally": 400.0, "boxx": 582.0, "boxy": 400.0,
                                  "e0x": 309.0, "e0y": 400.0, "e1x": 500.0, "e1y": 400.0, "len": 110})
            if r.get("err"):
                print("   夹具失败 %s" % r["err"])
                continue
            pg.wait_for_timeout(150)
            a = pg.evaluate(ATTACH)
            print("   吸附前 端点→方块 距离 = %.2fpx" % a["preDist"])
            print("   吸附后 anc=%s  e1=%s  端点→方块 距离 = %.2fpx" % (a["anc"], a["e1"], a["postDist"]))
            print("   方块 [%.1f, %.1f]   e1.x=%.1f   线圈退让量 = %s px"
                  % (a["boxL"], a["boxR"], a["e1"][0], a["coilRetreat"]))
            print("   ⇒ 锚点在方块表面上：%s（postDist≈0 即贴住）"
                  % ("是" if a["postDist"] <= 1.0 else "**否**"))
            # 放大截图：把 e1 附近裁出来，与用户截图同尺度对比
            pg.screenshot(path="_tmp_gap_scene.png", clip={"x": 250, "y": 320, "width": 400,
                                                           "height": 160})
            pg.screenshot(path="_tmp_gap_full.png")
            print("   截图 → _tmp_gap_scene.png（e1 附近局部） / _tmp_gap_full.png")
    print("=" * 108)


if __name__ == "__main__":
    main()
