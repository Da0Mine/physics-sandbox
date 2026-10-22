# -*- coding: utf-8 -*-
"""临时探针（不入册）：**鼠标路径**复现「拖方块靠近弹簧端点 → 松手 → 端点悬空」。

用户截图表明：弹簧右端的锚点圆点在方块**外面**（约 4px），但两边都有圆点 ⇒ 都锚定了。
本探针用真鼠标（不是直接调函数）把方块拖到「左边缘距弹簧自由端 ~12px」处松手，
量松手后端点到底贴没贴方块表面。
"""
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
  return {ok:true,w1:[W1.x,W1.y],e1:[S.e1.x,S.e1.y]};
}"""

ST = r"""()=>{
  var S=window.__S,W1=window.__W1;
  var e=S.e1,d=distToHost(W1,e.x,e.y),q=hostClosestPoint(W1,e.x,e.y);
  return {t:+performance.now().toFixed(0),
          anc:[!!S.anc[0],!!S.anc[1]],
          e1:[+e.x.toFixed(2),+e.y.toFixed(2)],
          cur:+(S.cur||0).toFixed(2),len:S.len,
          distToHost:+d.toFixed(2),
          nearest:q?[+q.x.toFixed(2),+q.y.toFixed(2)]:null,
          w1:[+W1.x.toFixed(2),+W1.y.toFixed(2)],
          w1L:+(W1.x-(W1.hw||0)).toFixed(2),
          /* 锚点世界位置（唯一真源口径） */
          anchorW:(S.anc[1]&&S.anc[1].B)?(function(){var h=S.anc[1].B,c=Math.cos(h.th||0),s=Math.sin(h.th||0);
              return [+(h.x+S.anc[1].ox*c-S.anc[1].oy*s).toFixed(2),
                      +(h.y+S.anc[1].ox*s+S.anc[1].oy*c).toFixed(2)];})():null};
}"""


def main():
    htmls = sys.argv[1:] if len(sys.argv) > 1 else ["index.html"]
    # 目标：方块左边缘距端点 gapPx。按下点相对方块中心的偏移照抄用户录屏 (8.03,-18.18)
    for gapPx in (12.0, 6.0, 3.0, 0.0):
        print("=" * 108)
        for html in htmls:
            with Suite(html=html, viewport=(1432, 751)) as s:
                pg = s.page
                pg.goto(s.url)
                pg.wait_for_timeout(700)
                r = pg.evaluate(FIX, {"w1x": 778.47, "w1y": 573.68})
                pg.wait_for_timeout(150)
                print("目标：%s ｜ 计划让「方块左边缘距端点 = %.1fpx」" % (html, gapPx))
                # 方块中心目标 = e1.x + gap + 39.75
                tgtCx = 616.4 + gapPx + 39.75
                tgtPx = tgtCx + 8.03
                pg.mouse.move(786.5, 555.5)          # 方块上边框（W 体只在墨线上响应）
                pg.wait_for_timeout(120)
                pg.mouse.down()
                pg.wait_for_timeout(60)
                pg.mouse.move(tgtPx, 555.5, steps=8)
                pg.wait_for_timeout(80)
                mid = pg.evaluate(ST)
                pg.mouse.up()
                pg.wait_for_timeout(120)
                a = pg.evaluate(ST)
                print("   拖动中：W1=[%s] 左边缘=%.1f  e1=%s  anc=%s"
                      % (mid["w1"], mid["w1L"], mid["e1"], mid["anc"]))
                print("   松手后：W1=[%s] 左边缘=%.1f  e1=%s  anc=%s  **端点→方块表面=%.2fpx**"
                      % (a["w1"], a["w1L"], a["e1"], a["anc"], a["distToHost"]))
                if a["anc"][1]:
                    print("          锚点世界位置=%s   ← 应落在方块左边缘 (%.1f) 上"
                          % (a["anchorW"], a["w1L"]))
                    ok = abs(a["anchorW"][0] - a["w1L"]) <= 1.5
                    print("          ⇒ %s" % ("★ 锚点贴在方块表面上" if ok
                                              else "★★★ 虚空吸附：锚点离方块表面 %.2fpx" % abs(a["anchorW"][0] - a["w1L"])))
                else:
                    print("          ⇒ 未锚定（端点悬空 %.2fpx）" % a["distToHost"])
                pg.screenshot(path="_tmp_gap_mouse_%g.png" % gapPx,
                              clip={"x": 420, "y": 480, "width": 420, "height": 180})
    print("=" * 108)


if __name__ == "__main__":
    main()
