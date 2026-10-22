# -*- coding: utf-8 -*-
"""临时探针（不入册）：复现用户截图里的「弹簧端点离方块还有一段距离」= 虚空吸附。

用户截图（`clipboard-2026-10-15T08-27-00-396Z`）：墙 + 水平弹簧（左端连墙）+ 方块坐在地面上，
弹簧右端画了一个**实心圆点**，但它**离方块左边缘还有约 12px**。用户说「这都没固定到物体上，虚空吸附」。

本探针照抄这个位形：把方块挪到「左边缘距弹簧自由端 ~12px」的位置，**松手**，
然后问：端点到底贴没贴到方块表面？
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
  // 墙：竖条（260 长、18 厚）
  var WALL=rect(cfg.wallx,cfg.wally,9,130);
  if(!WALL)return {err:'no-wall'};
  WALL.fixed=true; try{if(WALL.mb)Matter.Body.setStatic(WALL.mb,true);}catch(e){}
  // 方块
  var BOX=rect(cfg.boxx,cfg.boxy,70,55);
  if(!BOX)return {err:'no-box'};
  // 弹簧：水平，左端连墙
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

# 把方块摆到指定位置，然后**直接调**「拖物体松手」那条吸附入口（用户路径），最后量间隙
TRY = r"""(cfg)=>{
  var S=window.__S,BOX=window.__BOX;
  function gap(){
    var e=S.e1, d=distToHost(BOX,e.x,e.y), q=hostClosestPoint(BOX,e.x,e.y);
    return {e1:[+e.x.toFixed(2),+e.y.toFixed(2)],
            anc:[!!S.anc[0],!!S.anc[1]],
            cur:+(S.cur||0).toFixed(2),len:S.len,
            distToHost:+d.toFixed(2),
            nearest:q?[+q.x.toFixed(2),+q.y.toFixed(2)]:null,
            inside:(typeof hostInsideInk==='function')?hostInsideInk(BOX,e.x,e.y):null,
            ox1:S.anc[1]?S.anc[1].ox:null, oy1:S.anc[1]?S.anc[1].oy:null,
            box:[+BOX.x.toFixed(2),+BOX.y.toFixed(2)],
            boxL:+(BOX.x-(BOX.hw||0)).toFixed(2)};
  }
  try{Matter.Body.setPosition(BOX.mb,{x:cfg.bx,y:cfg.by});BOX.x=cfg.bx;BOX.y=cfg.by;}catch(e){}
  if(typeof refreshSpringGeom==='function')refreshSpringGeom(S);
  var before=gap();
  if(typeof springTryAnchorByHost==='function')springTryAnchorByHost(BOX);
  var after=gap();
  // 吸附后端点应当落在方块**表面上**：distToHost 应 ≈ 0
  return {before:before,after:after,
          gapAfter:after.distToHost,
          onSurface:after.distToHost<=1.0};
}"""


def run(s, pg, url, tag, bx):
    pg.goto(url)
    pg.wait_for_timeout(700)
    cfg = {"wallx": 300.0, "wally": 400.0, "boxx": bx, "boxy": 400.0,
           "e0x": 309.0, "e0y": 400.0, "e1x": 500.0, "e1y": 400.0, "len": 110}
    r = pg.evaluate(FIX, cfg)
    if r.get("err"):
        print("   [%s] 夹具失败 %s" % (tag, r["err"]))
        return
    pg.wait_for_timeout(120)
    out = pg.evaluate(TRY, {"bx": bx, "by": 400.0})
    b, a = out["before"], out["after"]
    print("   [%s] 方块左边缘 x=%.1f ｜ 弹簧自由端 e1=%s" % (tag, b["boxL"], b["e1"]))
    print("        吸附前：distToHost=%.2f  端点在方块内=%s  anc=%s"
          % (b["distToHost"], b["inside"], b["anc"]))
    print("        吸附后：anc=%s  e1=%s  **到方块表面距离=%.2fpx**  （应 ≈0 才算贴上）"
          % (a["anc"], a["e1"], out["gapAfter"]))
    print("        ⇒ %s" % ("★ 贴上了" if out["onSurface"] else
                            "★★★ 虚空吸附：端点离方块表面还有 %.2fpx" % out["gapAfter"]))


def main():
    htmls = sys.argv[1:] if len(sys.argv) > 1 else ["index.html"]
    print("=" * 112)
    print("复现「弹簧端点离方块还有一段距离」（用户截图 clipboard-2026-10-15T08-27-00-396Z）")
    print("=" * 112)
    # 方块左边缘 = bx-70。e1=500 ⇒ 想要「左边缘距 e1 = 12px」⇒ bx-70-500 = 12 ⇒ bx = 582
    for bx, why in ((582.0, "左边缘距端点 12px（截图情形）"),
                    (575.0, "左边缘距端点 5px"),
                    (600.0, "端点已在方块内部 30px")):
        print("-" * 112)
        for html in htmls:
            with Suite(html=html, viewport=(1432, 751)) as s:
                run(s, s.page, s.url, "%s | %s" % (html, why), bx)
    print("=" * 112)


if __name__ == "__main__":
    main()
