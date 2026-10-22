# -*- coding: utf-8 -*-
"""临时探针（不入册）：复刻 `rec_2026-10-15-02-25-14.json` 的「弹簧吸附物体后猛冲」。

录屏里的关键事实（**从 frames 直接读出，不是推的**）：
  frame 489 (t=8153.7)：anc=[1,0]  e0=[503,580.4] e1=[616.4,580.4] cur=113.4
                         W#1 静止 (778.47, 573.68)  v=(0, 0)
  frame 490 (t=8170.5)：anc=[1,1]  e0=[503,580.4] e1=[46.2,533.7]  cur=459.2  ← e1 突变
                         W#1 (555.98,530.84)  v=(36049.35, -14.40)   ← 爆炸
  frame 491 (t=8187.1)：e1=[1097.8,527.4]，而 W#1.x-39.75 = 1097.81 ⇒ **之后又完全吻合**

⇒ 症状：① e1 与「宿主锚点」不一致（虚空吸附）② cur 从 113 突增到 459（4.2 倍）⇒ 巨大弹力（猛冲）

本探针复刻 frame 489 的场景，再用**真鼠标**把 W#1 拖到弹簧自由端 e1 上松手（用户路径：
「拖物体到弹簧端点旁 ⇒ 松手即吸附」，产品入口 = `springTryAnchorByHost`）。
"""
import math
import sys

from _harness import Suite

FIX = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  if(window.__colOrig)Matter.Collision.collides=window.__colOrig;
  PHYS_MODE=cfg.phmode||'uni';
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  function rect(cx,cy,hw,hh){return mkBoundary([[cx-hw,cy-hh],[cx+hw,cy-hh],[cx+hw,cy+hh],[cx-hw,cy+hh]],
                                               {shape:'rect',closed:true});}
  // W0 = 录屏的竖墙：260x18 的矩形绕 90°
  var W0=rect(cfg.w0x,cfg.w0y,130,9);
  if(!W0)return {err:'no-W0'};
  W0.th=Math.PI/2;
  try{if(W0.mb)Matter.Body.setAngle(W0.mb,Math.PI/2);}catch(e){}
  W0.fixed=true;
  try{if(W0.mb)Matter.Body.setStatic(W0.mb,true);}catch(e){}
  // W1 = 录屏里被拖的 rect
  var W1=rect(cfg.w1x,cfg.w1y,39.75,25);
  if(!W1)return {err:'no-W1'};
  // 弹簧：水平 (503,580.4)→(616.4,580.4)，自然长度 110
  var S=makeSpring(cfg.e0x,cfg.e0y,cfg.e1x,cfg.e1y);
  if(!S)return {err:'no-spring'};
  S.len=cfg.len;
  S.anc[0]={B:W0};
  if(typeof springAnchorOffset==='function')springAnchorOffset(S,0);
  if(typeof refreshSpringGeom==='function')refreshSpringGeom(S);
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  window.__S=S;window.__W0=W0;window.__W1=W1;
  return {ok:true,e0:[S.e0.x,S.e0.y],e1:[S.e1.x,S.e1.y],len:S.len,
          ox:[S.anc[0]?S.anc[0].ox:null,null],oy:[S.anc[0]?S.anc[0].oy:null,null],
          w1:[W1.x,W1.y],w0:[W0.x,W0.y]};
}"""

ST = r"""()=>{  var S=window.__S,W1=window.__W1;
  if(!S)return {err:'no-S'};
  var a1=S.anc[1], a0=S.anc[0];
  var g=function(B){return B?{near:(B===W1)?'W1':((B===window.__W0)?'W0':(B.i!=null?('#'+B.i):'?')),
      x:+B.x.toFixed(2),y:+B.y.toFixed(2),th:+((B.th||0)).toFixed(4)}:null;};
  return {
    t:+performance.now().toFixed(0),
    anc:[!!S.anc[0],!!S.anc[1]],
    anc0:g(a0&&a0.B), anc1:g(a1&&a1.B),
    ox0:a0?a0.ox:null, oy0:a0?a0.oy:null,
    ox1:a1?a1.ox:null, oy1:a1?a1.oy:null,
    e0:[+S.e0.x.toFixed(2),+S.e0.y.toFixed(2)],
    e1:[+S.e1.x.toFixed(2),+S.e1.y.toFixed(2)],
    len:S.len, cur:+(S.cur||0).toFixed(2),
    mid:[+(S.x||0).toFixed(2),+(S.y||0).toFixed(2)],
    w1:[+W1.x.toFixed(2),+W1.y.toFixed(2),+(W1.vx||0).toFixed(2),+(W1.vy||0).toFixed(2)],
    /* 宿主锚点应有的世界位置（与产品同一口径：h.x + R(h.th)·(ox,oy)） */
    wantE1:(a1&&a1.B)?(function(){var h=a1.B,c=Math.cos(h.th||0),s=Math.sin(h.th||0);
        return [+(h.x+a1.ox*c-a1.oy*s).toFixed(2),+(h.y+a1.ox*s+a1.oy*c).toFixed(2)];})():null,
    canvas:(function(){var cr=cvx.canvas.getBoundingClientRect(),m=cvx.getTransform();
      function scr(p){return [m.a*p.x+m.c*p.y+m.e, m.b*p.x+m.d*p.y+m.f];}
      var w=scr({x:W1.x,y:W1.y});
      return {rect:[+cr.left.toFixed(1),+cr.top.toFixed(1),+cr.width.toFixed(1),+cr.height.toFixed(1)],
              w1canvas:[+w[0].toFixed(2),+w[1].toFixed(2)],
              w1vp:[+(cr.left+w[0]).toFixed(2),+(cr.top+w[1]).toFixed(2)],
              m:[m.a,m.b,m.c,m.d,Math.round(m.e),Math.round(m.f)]};})(),
    hover:(typeof hoverB!=='undefined'&&hoverB)?((hoverB===W1)?'W1':((hoverB.i!=null)?('#'+hoverB.i):'?')):null
  };
}"""


def dump(tag, st):
    if st.get("err"):
        print("   [%s] ERR %s" % (tag, st["err"]))
        return
    print("   [%-12s] t=%-7s anc=%s anc1宿主=%s" % (tag, st["t"], st["anc"], st["anc1"]))
    print("                  e0=%s e1=%s len=%s cur=%s mid=%s"
          % (st["e0"], st["e1"], st["len"], st["cur"], st["mid"]))
    if st["wantE1"]:
        dx = st["e1"][0] - st["wantE1"][0]
        dy = st["e1"][1] - st["wantE1"][1]
        print("                  ★宿主锚点应为 %s  实测 e1=%s  **偏差 (%.2f, %.2f) |d|=%.2fpx**"
              % (st["wantE1"], st["e1"], dx, dy, math.hypot(dx, dy)))
    print("                  ox1=%s oy1=%s   W1=%s (vx,vy)" % (st["ox1"], st["oy1"], st["w1"]))


def run(s, pg, url, tag):
    pg.goto(url)
    pg.wait_for_timeout(700)
    cfg = {"phmode": "uni", "w0x": 494.0, "w0y": 552.0,
           "w1x": 778.47, "w1y": 573.68, "e0x": 503.0, "e0y": 580.4,
           "e1x": 616.4, "e1y": 580.4, "len": 110}
    r = pg.evaluate(FIX, cfg)
    if r.get("err"):
        print("   [%s] 夹具失败: %s" % (tag, r["err"]))
        return
    pg.wait_for_timeout(120)
    print("   [%s] 夹具就绪  e0=%s e1=%s len=%s  ox0=%s oy0=%s  W1=%s"
          % (tag, r["e0"], r["e1"], r["len"], r["ox"], r["oy"], r["w1"]))
    st0 = pg.evaluate(ST)
    dump("before-drag", st0)
    cv = st0.get("canvas")
    print("        画布 rect=%s  m=%s  W1 画布内=%s 视口=%s"
          % (cv["rect"], cv["m"], cv["w1canvas"], cv["w1vp"]))

    # ★W 体只在**墨线（轮廓）上**响应 hover（nearInk）—— 点中心空白抓不到。
    #   录屏里用户 down 在 (786.5,555.5) = W1 的**上边框**上，照抄。
    grabx, graby = 786.5, 555.5
    pg.mouse.move(grabx, graby)
    pg.wait_for_timeout(90)
    print("        hover 命中 = %s（应为 W1）" % pg.evaluate(ST).get("hover"))
    pg.mouse.down()
    pg.wait_for_timeout(50)
    pg.mouse.move(649.5, 559.0, steps=4)
    pg.wait_for_timeout(40)
    dump("dragging", pg.evaluate(ST))
    pg.mouse.up()
    pg.wait_for_timeout(40)
    dump("just-up", pg.evaluate(ST))
    pg.wait_for_timeout(60)
    dump("up+100ms", pg.evaluate(ST))
    pg.wait_for_timeout(200)
    dump("up+300ms", pg.evaluate(ST))


def main():
    htmls = sys.argv[1:] if len(sys.argv) > 1 else ["index.html"]
    print("=" * 112)
    print("弹簧吸附「虚空吸附 + 猛冲」复现（照抄 rec_2026-10-15-02-25-14.json 的 frame 489 场景）")
    print("=" * 112)
    for html in htmls:
        with Suite(html=html, viewport=(1432, 751)) as s:
            print("-" * 112)
            print("目标：%s" % html)
            print("-" * 112)
            run(s, s.page, s.url, html)
    print("=" * 112)


if __name__ == "__main__":
    main()
