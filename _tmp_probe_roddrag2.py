# -*- coding: utf-8 -*-
"""临时探针（不入册）：照抄录屏 `rec_2026-10-15-09-15-11.json` 的精确场景，**大幅拖杆**。

录屏逐帧实测（修复前）：拖动中 **球被拖走 137px**、**杆端↔锚点最大分离 19.08px**；
用户原话「这还是可以拖动且错位啊」。

场景（逐字照抄 init）：
  W#0 墙 (707,263.5) a=π hw130 hh9  |  T#1 杆 (647.01,331.63) a=-0.7782 len170 anc=[1,1] ancI=[0,2] oy=[-9,0]
  W#2 球 (587.01,390.76) circle r=32.25  |  W#3 地面 (620.75,436.5) hw128.25 hh9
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
  var WALL=rect(707,263.5,130,9);
  if(!WALL)return {err:'no-wall'};
  WALL.th=Math.PI; try{if(WALL.mb)Matter.Body.setAngle(WALL.mb,Math.PI);}catch(e){}
  WALL.fixed=true; try{if(WALL.mb)Matter.Body.setStatic(WALL.mb,true);}catch(e){}
  var GND=rect(620.75,436.5,128.25,9);
  if(GND){GND.fixed=true; try{if(GND.mb)Matter.Body.setStatic(GND.mb,true);}catch(e){}}
  var BALL=rect(587.01,390.76,32.25,32.25);
  if(!BALL)return {err:'no-ball'};
  BALL.wshape='circle'; BALL.rad=32.25;
  var T=makeRod(647.01,331.63,0,0);
  if(!T)return {err:'no-rod'};
  T.len=170;
  try{if(T.mb)Matter.Body.setAngle(T.mb,-0.7782);}catch(e){}
  T.th=-0.7782;
  T.anc[0]={B:WALL};  if(typeof springAnchorOffset==='function')springAnchorOffset(T,0);
  T.anc[1]={B:BALL};  if(typeof springAnchorOffset==='function')springAnchorOffset(T,1);
  if(typeof rodSyncAnchors==='function')rodSyncAnchors(T,1/240);
  window.__T=T;window.__WALL=WALL;window.__BALL=BALL;window.__GND=GND;
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  return {ok:true,rod:[T.x,T.y,T.th],ball:[BALL.x,BALL.y],len:T.len};
}"""

ST = r"""()=>{
  var T=window.__T,BALL=window.__BALL;
  if(!T)return {err:'no-T'};
  var L=(T.len||170)/2, a=T.th||0;
  var e0={x:T.x+Math.cos(a)*L, y:T.y+Math.sin(a)*L};
  var e1={x:T.x-Math.cos(a)*L, y:T.y-Math.sin(a)*L};
  function aw(i){
    var an=T.anc[i]; if(!an||!an.B)return null;
    var h=an.B,c=Math.cos(h.th||0),s=Math.sin(h.th||0);
    return {x:h.x+an.ox*c-an.oy*s, y:h.y+an.ox*s+an.oy*c};
  }
  var a0=aw(0), a1=aw(1);
  return {t:+performance.now().toFixed(0),
          anc:[!!T.anc[0],!!T.anc[1]],
          sep0:a0?+Math.hypot(e0.x-a0.x,e0.y-a0.y).toFixed(3):null,
          sep1:a1?+Math.hypot(e1.x-a1.x,e1.y-a1.y).toFixed(3):null,
          rod:[+T.x.toFixed(2),+T.y.toFixed(2),+(T.th||0).toFixed(4)],
          ball:[+BALL.x.toFixed(2),+BALL.y.toFixed(2)],
          hover:(typeof hoverB!=='undefined'&&hoverB)?((hoverB===T)?'T':((hoverB.i!=null)?('#'+hoverB.i):'?')):null};
}"""


def main():
    htmls = sys.argv[1:] if len(sys.argv) > 1 else ["index.html"]
    print("=" * 112)
    print("照抄录屏场景，大幅拖杆：球会不会被拖走 / 杆端会不会错位")
    print("=" * 112)
    for html in htmls:
        with Suite(html=html, viewport=(1432, 751)) as s:
            pg = s.page
            pg.goto(s.url)
            pg.wait_for_timeout(700)
            r = pg.evaluate(FIX, {})
            if r.get("err"):
                print("   [%s] 夹具失败 %s" % (html, r.get("err")))
                continue
            pg.wait_for_timeout(150)
            s0 = pg.evaluate(ST)
            print("-" * 112)
            print("目标：%s" % html)
            print("   静止：杆=%s 球=[%.1f,%.1f]  anc=%s  sep=(%.3f, %.3f)"
                  % (s0["rod"][:2], s0["ball"][0], s0["ball"][1], s0["anc"], s0["sep0"], s0["sep1"]))
            mx, my = r["rod"][0], r["rod"][1]
            pg.mouse.move(mx, my)
            pg.wait_for_timeout(150)
            print("   hover 命中 = %s（应为 T）" % pg.evaluate(ST).get("hover"))
            pg.mouse.down()
            pg.wait_for_timeout(60)
            worst0 = worst1 = 0.0
            for i in range(1, 23):
                pg.mouse.move(mx + i * 6.0, my + i * 4.0, steps=2)
                pg.wait_for_timeout(40)
                st = pg.evaluate(ST)
                if st.get("sep0") is not None:
                    worst0 = max(worst0, st["sep0"])
                if st.get("sep1") is not None:
                    worst1 = max(worst1, st["sep1"])
            pg.mouse.up()
            pg.wait_for_timeout(200)
            e = pg.evaluate(ST)
            dball = math.hypot(e["ball"][0] - s0["ball"][0], e["ball"][1] - s0["ball"][1])
            drod = math.hypot(e["rod"][0] - s0["rod"][0], e["rod"][1] - s0["rod"][1])
            dth = abs(e["rod"][2] - s0["rod"][2])
            print("   拖动中最大分离：sep0=%.2f  sep1=%.2f   （录屏修复前 19.08）" % (worst0, worst1))
            print("   球位移=%.1fpx（录屏修复前 137）  杆中点位移动=%.1fpx  杆转角变化=%.4f rad" % (dball, drod, dth))
            ok = worst0 <= 1.0 and worst1 <= 1.0 and dball <= 3.0
            print("   ⇒ %s" % ("★ 满足用户期望：拖不动、不错位" if ok
                               else "★★★ 仍可拖动/错位（sep=%.2f 球动了%.1fpx）" % (max(worst0, worst1), dball)))
    print("=" * 112)


if __name__ == "__main__":
    main()
