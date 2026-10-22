# -*- coding: utf-8 -*-
"""临时探针（不入册）：拖动**两端都锚定**的杆时，杆端与锚定宿主是否分离。

用户录屏 `rec_2026-10-15-07-50-45.json`（墙 + 杆 + 球 + 地面）逐帧实测：
  静止时 杆端0↔球心 = **0.00px**；拖动期间最大 **21.94px**；松手后又回到 **0.03px**。
⇒ 拖动时杆端「脱开」了球 ⇒ 用户说的「它为了使它能拖动，而将原本固定的点给拖脱钩了」。

根因候选：`rodIntegrate` 里 `if(grab.kind==='body'&&grab.obj===B)return false;` —— **拖动期间
连锚点投影一起跳过**，于是杆完全归指针、锚点端不被拉回。

判据：拖动过程中「杆端↔锚点」的最大分离量。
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
  var WALL=rect(677.5,305.5,130,9);
  if(!WALL)return {err:'no-wall'};
  WALL.fixed=true; try{if(WALL.mb)Matter.Body.setStatic(WALL.mb,true);}catch(e){}
  var GND=rect(590.5,487,130,9);
  if(GND){GND.fixed=true; try{if(GND.mb)Matter.Body.setStatic(GND.mb,true);}catch(e){}}
  var BALL=rect(563.52,cfg.bally,32.75,32.75);
  if(!BALL)return {err:'no-ball'};
  BALL.wshape='circle'; BALL.rad=32.75;
  var T=makeRod(cfg.rodx,cfg.rody,0,0);
  if(!T)return {err:'no-rod'};
  T.len=170;
  try{if(T.mb)Matter.Body.setAngle(T.mb,cfg.roda);}catch(e){}
  T.th=cfg.roda;
  T.anc[0]={B:BALL};
  if(typeof springAnchorOffset==='function')springAnchorOffset(T,0);
  T.anc[1]={B:WALL};
  if(typeof springAnchorOffset==='function')springAnchorOffset(T,1);
  if(typeof rodSyncAnchors==='function')rodSyncAnchors(T,1/240);
  window.__T=T;window.__WALL=WALL;window.__BALL=BALL;
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  return {ok:true,rod:[T.x,T.y,T.th],ball:[BALL.x,BALL.y]};
}"""

ST = r"""()=>{
  var T=window.__T,BALL=window.__BALL,WALL=window.__WALL;
  if(!T)return {err:'no-T'};
  var L=(T.len||170)/2, a=T.th||0;
  var e0={x:T.x+Math.cos(a)*L, y:T.y+Math.sin(a)*L};
  var e1={x:T.x-Math.cos(a)*L, y:T.y-Math.sin(a)*L};
  // 锚点应有位置（唯一真源口径）
  function aw(i){
    var an=T.anc[i]; if(!an||!an.B)return null;
    var h=an.B,c=Math.cos(h.th||0),s=Math.sin(h.th||0);
    return {x:h.x+an.ox*c-an.oy*s, y:h.y+an.ox*s+an.oy*c};
  }
  var a0=aw(0), a1=aw(1);
  return {t:+performance.now().toFixed(0),
          anc:[!!T.anc[0],!!T.anc[1]],
          d0:a0?+Math.hypot(e0.x-a0.x,e0.y-a0.y).toFixed(2):null,
          d1:a1?+Math.hypot(e1.x-a1.x,e1.y-a1.y).toFixed(2):null,
          d0ball:+Math.hypot(e0.x-BALL.x,e0.y-BALL.y).toFixed(2),
          rod:[+T.x.toFixed(1),+T.y.toFixed(1),+(T.th||0).toFixed(4)],
          ball:[+BALL.x.toFixed(1),+BALL.y.toFixed(1)],
          hover:(typeof hoverB!=='undefined'&&hoverB)?((hoverB===T)?'T':((hoverB.i!=null)?('#'+hoverB.i):'?')):null};
}"""


def run(pg, url, tag):
    pg.goto(url)
    pg.wait_for_timeout(700)
    cfg = {"bally": 440.61, "rodx": 620.51, "rody": 377.55, "roda": 2.3057}
    r = pg.evaluate(FIX, cfg)
    if r.get("err"):
        print("   [%s] 夹具失败 %s" % (tag, r["err"]))
        return
    pg.wait_for_timeout(150)
    s0 = pg.evaluate(ST)
    print("   [%s] 静止：anc=%s  杆端0↔球心=%.2f  杆端0↔锚点=%.2f  杆端1↔锚点=%.2f"
          % (tag, s0["anc"], s0["d0ball"], s0["d0"] or -1, s0["d1"] or -1))
    # 抓杆中点（杆是器件，用中点抓）——hover 需要命中杆
    mx, my = 620.51, 377.55
    pg.mouse.move(mx, my)
    pg.wait_for_timeout(150)
    h = pg.evaluate(ST)
    print("        hover 命中 = %s" % h["hover"])
    pg.mouse.down()
    pg.wait_for_timeout(60)
    worst0 = worst1 = 0.0
    for i in range(1, 13):
        # 沿垂直于杆的方向拖 60px（相当于用户"往那边拖"）
        tgt = (mx + i * 5.0, my - i * 5.0)
        pg.mouse.move(tgt[0], tgt[1], steps=2)
        pg.wait_for_timeout(45)
        s = pg.evaluate(ST)
        if s.get("d0") is not None:
            worst0 = max(worst0, s["d0"])
        if s.get("d1") is not None:
            worst1 = max(worst1, s["d1"])
    pg.mouse.up()
    pg.wait_for_timeout(200)
    s2 = pg.evaluate(ST)
    print("       **拖动中最大分离：杆端0↔锚点 = %.2fpx ｜ 杆端1↔锚点 = %.2fpx**"
          % (worst0, worst1))
    print("       松手后：杆端0↔球心=%.2f  杆端1↔锚点=%.2f  球位置 %s"
          % (s2["d0ball"], s2["d1"] or -1, s2["ball"]))
    ok = worst0 <= 2.0 and worst1 <= 2.0
    print("       ⇒ %s" % ("★ 拖动中锚点不分离（拖不动 = 符合用户期望）" if ok
                           else "★★★ 拖动中锚点分离最多 %.2fpx ⇒ 用户看到的「拖脱钩」" % max(worst0, worst1)))


def main():
    htmls = sys.argv[1:] if len(sys.argv) > 1 else ["index.html"]
    print("=" * 112)
    print("拖「两端都锚定」的杆：杆端与锚点会不会分离（用户：「固定的点被拖脱钩了」）")
    print("=" * 112)
    for html in htmls:
        with Suite(html=html, viewport=(1432, 751)) as s:
            print("-" * 112)
            run(s.page, s.url, html)
    print("=" * 112)


if __name__ == "__main__":
    main()
