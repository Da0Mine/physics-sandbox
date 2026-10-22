# -*- coding: utf-8 -*-
"""临时诊断（不入册）：直接调 `springTryAnchorByHost`，量「吸附这一步」到底改了什么。

目的：把「鼠标时序」这个变量拿掉 —— 只问 `springTryAnchorByHost(W1)` 调用前后
  W1 位置 / 弹簧 e1 / cur / 锚点偏移 各变了多少。
理想：e1 与 cur **完全不变**（吸附不该改写弹簧长度 ⇒ 零冲量）。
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
  var W0=rect(cfg.w0x,cfg.w0y,130,9);
  W0.th=Math.PI/2;
  try{if(W0.mb)Matter.Body.setAngle(W0.mb,Math.PI/2);}catch(e){}
  W0.fixed=true; try{if(W0.mb)Matter.Body.setStatic(W0.mb,true);}catch(e){}
  var W1=rect(cfg.w1x,cfg.w1y,39.75,25);
  var S=makeSpring(cfg.e0x,cfg.e0y,cfg.e1x,cfg.e1y);
  S.len=cfg.len;
  S.anc[0]={B:W0};
  if(typeof springAnchorOffset==='function')springAnchorOffset(S,0);
  if(typeof refreshSpringGeom==='function')refreshSpringGeom(S);
  window.__S=S;window.__W0=W0;window.__W1=W1;
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  return {ok:true};
}"""

# 把 W1 摆到「吸附前」的位置，然后调吸附，前后各读一次
DOIT = r"""(cfg)=>{
  var S=window.__S,W1=window.__W1;
  function snap(tag){
    return {tag:tag, t:+performance.now().toFixed(0),
            w1:[+W1.x.toFixed(2),+W1.y.toFixed(2)],
            e0:[+S.e0.x.toFixed(2),+S.e0.y.toFixed(2)],
            e1:[+S.e1.x.toFixed(2),+S.e1.y.toFixed(2)],
            cur:+(S.cur||0).toFixed(2), len:S.len,
            anc:[!!S.anc[0],!!S.anc[1]],
            ox1:S.anc[1]?S.anc[1].ox:null, oy1:S.anc[1]?S.anc[1].oy:null};
  }
  // 1) 摆到吸附前的位置（用 Matter 口径，避免 B.x 与 mb.position 脱节）
  try{Matter.Body.setPosition(W1.mb,{x:cfg.wx,y:cfg.wy});
      W1.x=cfg.wx;W1.y=cfg.wy;}catch(e){}
  if(typeof refreshSpringGeom==='function')refreshSpringGeom(S);
  var before=snap('before');
  // 2) 直接调吸附入口（产品在 pointerup 里就是这么调的）
  var argD=distToHost(W1,S.e1.x,S.e1.y);
  if(typeof springTryAnchorByHost==='function')springTryAnchorByHost(W1);
  var after=snap('after');
  return {before:before, after:after, distToHost:+argD.toFixed(2)};
}"""


SNAP = r"""()=>{
  var S=window.__S,W1=window.__W1;
  return {t:+performance.now().toFixed(0),
          w1:[+W1.x.toFixed(2),+W1.y.toFixed(2),+(W1.vx||0).toFixed(2),+(W1.vy||0).toFixed(2)],
          e1:[+S.e1.x.toFixed(2),+S.e1.y.toFixed(2)], cur:+(S.cur||0).toFixed(2)};
}"""


def main():
    htmls = sys.argv[1:] if len(sys.argv) > 1 else ["index.html"]
    # 录屏里「吸附前一刻」：W1 中心 (641.47,577.19)，弹簧 e1=(616.4,580.4)
    cfg = {"w0x": 494.0, "w0y": 552.0, "w1x": 778.47, "w1y": 573.68,
           "e0x": 503.0, "e0y": 580.4, "e1x": 616.4, "e1y": 580.4, "len": 110,
           "wx": 641.47, "wy": 577.19}
    print("=" * 112)
    print("吸附这一步改了什么（直接调 springTryAnchorByHost，无鼠标）")
    print("=" * 112)
    for html in htmls:
        with Suite(html=html, viewport=(1432, 751)) as s:
            pg = s.page
            print("-" * 112)
            print("目标：%s" % html)
            print("-" * 112)
            pg.goto(s.url)
            pg.wait_for_timeout(700)
            r = pg.evaluate(FIX, {"w0x": 494.0, "w0y": 552.0, "w1x": 778.47, "w1y": 573.68,
                                  "e0x": 503.0, "e0y": 580.4, "e1x": 616.4, "e1y": 580.4, "len": 110})
            if r.get("err"):
                print("   夹具失败 %s" % r["err"])
                continue
            pg.wait_for_timeout(100)
            d = pg.evaluate(DOIT, cfg)
            b, a = d["before"], d["after"]
            print("   吸附判定 distToHost = %s（SPR_PAD=15 ⇒ <15 才吸）" % d["distToHost"])
            for st in (b, a):
                print("   %-7s W1=%s  e0=%s  e1=%s  cur=%s len=%s  anc=%s  ox1=%s oy1=%s"
                      % (st["tag"], st["w1"], st["e0"], st["e1"], st["cur"], st["len"],
                         st["anc"], st["ox1"], st["oy1"]))
            dl = a["cur"] - b["cur"]
            de = ((a["e1"][0] - b["e1"][0]) ** 2 + (a["e1"][1] - b["e1"][1]) ** 2) ** 0.5
            dw = ((a["w1"][0] - b["w1"][0]) ** 2 + (a["w1"][1] - b["w1"][1]) ** 2) ** 0.5
            print("   ⇒ **e1 位移 = %.2fpx   cur 变化 = %+.2fpx   W1 位移 = %.2fpx**" % (de, dl, dw))
            print("      %s" % ("★ 零冲量（长度不变）" if abs(dl) < 0.5 and dw < 0.5
                                else "★★★ 长度被改写 ⇒ 会凭空产生弹力"))
            # 吸附后让它自由跑一段：看 W1 是否被弹飞
            for ms in (60, 120, 240):
                pg.wait_for_timeout(ms)
                st = pg.evaluate(SNAP)
                print("   +%-4sms W1=%s  e1=%s cur=%s" % (ms, st["w1"], st["e1"], st["cur"]))
    print("=" * 112)


if __name__ == "__main__":
    main()
