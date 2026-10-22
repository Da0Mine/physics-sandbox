# -*- coding: utf-8 -*-
"""临时探针（不入册）：**拖弹簧本体**这条路径的吸附落点。

前两条路径（拖物体 / 直接调函数）都实测锚点 = 0.00px 落在方块表面。
本探针补最后一条：把弹簧**整体平移**到方块附近再松手（走 springTryAnchor），看落点。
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
  var W0=rect(494,552,130,9);
  W0.th=Math.PI/2;
  try{if(W0.mb)Matter.Body.setAngle(W0.mb,Math.PI/2);}catch(e){}
  W0.fixed=true; try{if(W0.mb)Matter.Body.setStatic(W0.mb,true);}catch(e){}
  var W1=rect(cfg.w1x,cfg.w1y,39.75,25);
  var S=makeSpring(503,580.4,616.4,580.4);
  S.len=110;
  S.anc[0]={B:W0};
  if(typeof springAnchorOffset==='function')springAnchorOffset(S,0);
  if(typeof refreshSpringGeom==='function')refreshSpringGeom(S);
  window.__S=S;window.__W0=W0;window.__W1=W1;
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  return {ok:true,mid:[S.x,S.y],e1:[S.e1.x,S.e1.y],w1L:W1.x-W1.hw};
}"""

ST = r"""()=>{
  var S=window.__S,W1=window.__W1;
  var e=S.e1,d=distToHost(W1,e.x,e.y);
  return {t:+performance.now().toFixed(0),
          anc:[!!S.anc[0],!!S.anc[1]],
          e1:[+e.x.toFixed(2),+e.y.toFixed(2)],
          mid:[+S.x.toFixed(2),+S.y.toFixed(2)],
          cur:+(S.cur||0).toFixed(2),len:S.len,
          distToHost:+d.toFixed(2),
          w1L:+(W1.x-(W1.hw||0)).toFixed(2),
          gap:+(W1.x-(W1.hw||0)-e.x).toFixed(2),
          hover:(typeof hoverB!=='undefined'&&hoverB)?((hoverB===S)?'S':((hoverB.i!=null)?('#'+hoverB.i):'?')):null};
}"""


def main():
    htmls = sys.argv[1:] if len(sys.argv) > 1 else ["index.html"]
    print("=" * 112)
    print("拖**弹簧本体**到方块附近松手（走 springTryAnchor）")
    print("=" * 112)
    for targetGap in (20.0, 12.0, 6.0):
        for html in htmls:
            with Suite(html=html, viewport=(1432, 751)) as s:
                pg = s.page
                pg.goto(s.url)
                pg.wait_for_timeout(700)
                r = pg.evaluate(FIX, {"w1x": 778.47, "w1y": 573.68})
                pg.wait_for_timeout(150)
                # 弹簧中点 (559.7,580.4)；方块左边缘 738.72；想让 e1 落在「距左边缘 targetGap」
                #   e1 目标 = 738.72 - targetGap ⇒ 需要平移 dx = e1目标 - 616.4
                e1target = 738.72 - targetGap
                dx = e1target - 616.4
                print("-" * 112)
                print("目标 %s ｜ 计划 e1 到 %.1f（距方块左边缘 %.1fpx）⇒ 平移 %+.1f"
                      % (html, e1target, targetGap, dx))
                pg.mouse.move(559.7, 580.4)          # 弹簧中点（线圈上）
                pg.wait_for_timeout(120)
                h = pg.evaluate(ST)
                print("   hover 命中 = %s（应为 S）" % h["hover"])
                pg.mouse.down()
                pg.wait_for_timeout(60)
                pg.mouse.move(559.7 + dx, 580.4, steps=10)
                pg.wait_for_timeout(80)
                mid = pg.evaluate(ST)
                pg.mouse.up()
                pg.wait_for_timeout(150)
                a = pg.evaluate(ST)
                print("   拖动中：mid=%s e1=%s 与方块间隙=%.2f" % (mid["mid"], mid["e1"], mid["gap"]))
                print("   松手后：anc=%s e1=%s **间隙=%.2fpx** distToHost=%.2f"
                      % (a["anc"], a["e1"], a["gap"], a["distToHost"]))
                print("   ⇒ %s" % ("★ 贴上了（间隙≈0）" if abs(a["gap"]) <= 1.5
                                   else "★★★ 有 %.2fpx 间隙" % a["gap"]))
                pg.screenshot(path="_tmp_spdrag_%g.png" % targetGap,
                              clip={"x": 600, "y": 480, "width": 380, "height": 180})
    print("=" * 112)


if __name__ == "__main__":
    main()
