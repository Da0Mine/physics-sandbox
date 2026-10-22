# -*- coding: utf-8 -*-
"""_diag_r204.py —— 把 r106g 的「陷地」拆成**两个时刻**量，判定它到底是产品穿透还是指针位置。

为什么要拆（`_diag_r203.py` 的读数把结论反转了）：
    同一夹具、同一操作，在**当前产品**上：
      · 有铰链（用户场景）    按住期间 B 底面最低 = 667.92 → "陷地" −11.9px（不陷）
      · 无铰链（负对照）      按住期间 B 底面最低 = 717.53 → "陷地" +37.7px（"陷"得最深）
    负对照没有任何特殊处理、纯 Matter 接触，**最不该穿**却"穿"得最深 ⇒ 这把尺子在
    **按住拖动期间**量到的不是物理穿透，而是**指针把方块拖到了哪**（抓取通道是位置驱动，
    指针往右下走 25px，方块就跟着到地面以下）。r106g 的 G2c 从头到尾量的都是这个量。
    这也顺带解释了它跨基线漂移一个数量级（4.65 / 27.2 / 29.3 / 39.5）—— 取决于各版本
    抓取通道跟手的紧度，而不是穿透。

本 diag 分两个时刻量，并各带负对照：
    T1 按住推到墙角（= r106g 现在的做法）
    T2 松手后静置 1.5s（= 用户真正看得到"陷进去没有"的时刻）
  每个时刻都量「有铰链 / 无铰链」两种几何。

判读：
  · 若 T2 两个几何都 ≤0 ⇒ 产品**没有**穿透，r106g 的 G2c 必须换尺子（改量 T2，或改量
    "松手后 B 底面是否低于地面"），而不是改阈值。
  · 若 T2 有铰链 >0 而无铰链 ≤0 ⇒ 那才是「相连造成的真穿透」，要修产品。

用法： /d/python3.12.1/python.exe -u _diag_r204.py [基线.html]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

FIX = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];if(!B.dead)try{killBody(B);}catch(e){}}
  ensureMatter();
  function box(x0,y0,x1,y1,fixed){
    var K=mkBoundary([[x0,y0],[x1,y0],[x1,y1],[x0,y1]],{shape:'poly',closed:true});
    if(K&&fixed){K.fixed=true;Matter.Body.setStatic(K.mb,true);}
    if(K&&K.mb)Matter.Sleeping.set(K.mb,false);
    return K;}
  var A=box(400,680,1180,720,true);
  var W=box(1180,320,1220,680,true);
  var B=box(1145,650,1180,680,false);
  var H=null;
  if(!cfg.noHinge){H=makeHinge(1162.5,680);springTryAnchor(H);}
  window.__A=A;window.__B=B;window.__W=W;window.__H=H;
  window.__S=[];window.__on=false;
  (function tick(){
    if(window.__on){
      var o={t:1,py:+(B.y+B.hh).toFixed(3),px:+(B.x+B.hw).toFixed(3)};
      window.__S.push(o);
    }
    requestAnimationFrame(tick);
  })();
  return {ok:!!(A&&B&&W),
          gy0:+(B.y+B.hh).toFixed(3),
          Hanc:H?[H.anc[0]?((H.anc[0].B===A)?'A':((H.anc[0].B===B)?'B':'W')):null,
                  H.anc[1]?((H.anc[1].B===A)?'A':((H.anc[1].B===B)?'B':'W')):null]:null};}"""

STAT = r"""()=>{
  var S=window.__S||[],h=S.slice(Math.floor(S.length/2));
  function mx(k){var m=-1e9;for(var i=0;i<h.length;i++){var v=h[i][k];if(v!=null&&v>m)m=v;}return m===-1e9?null:+m.toFixed(3);}
  function mn(k){var m=1e9;for(var i=0;i<h.length;i++){var v=h[i][k];if(v!=null&&v<m)m=v;}return m===1e9?null:+m.toFixed(3);}
  var out={n:h.length,pyMax:mx('py'),pyMin:mn('py'),pxMax:mx('px'),pxMin:mn('px')};
  out.pyMaxLast=S.length?S[S.length-1].py:null;
  return out;}"""


def measure(pg, url, name, noHinge):
    pg.goto(url); pg.wait_for_timeout(800)
    st = pg.evaluate(FIX, {"noHinge": noHinge})
    # ── T1：按住推到墙角 ──
    cur = pg.evaluate("()=>({x:window.__B.x,y:window.__B.y})")
    pg.evaluate("()=>{window.__S=[];window.__on=true;}")
    pg.mouse.move(cur["x"], cur["y"]); pg.wait_for_timeout(80)
    pg.mouse.down(); pg.wait_for_timeout(80)
    for i in range(1, 7):
        pg.mouse.move(cur["x"] + 20 * i / 6, cur["y"] + 25 * i / 6)
        pg.wait_for_timeout(30)
    pg.wait_for_timeout(1500)
    t1 = pg.evaluate(STAT)
    # ── T2：松手后静置 ──
    pg.mouse.up()
    pg.evaluate("()=>{window.__S=[];window.__on=true;}")
    pg.wait_for_timeout(1500)
    t2 = pg.evaluate(STAT)
    pg.evaluate("()=>{window.__on=false;}")
    pen1 = None if t1["pyMax"] is None else round(t1["pyMax"] - 680.0, 3)
    pen2 = None if t2["pyMax"] is None else round(t2["pyMax"] - 680.0, 3)
    print("  %-26s 起始底面=%7s ｜ T1 按住：底面最深=%8s（穿 %8s）x 最右=%8s"
          " ｜ T2 松手静置：底面最深=%8s（穿 %8s）末值=%8s"
          % (name, st["gy0"], t1["pyMax"], pen1, t1["pxMax"],
             t2["pyMax"], pen2, t2["pyLast"] if "pyLast" in t2 else t2["pyMaxLast"]))
    return pen1, pen2


def main():
    print("=" * 148)
    print("r106g「陷地」分时刻判定   基线 = %s" % HTML)
    print("  地面顶面 y=680；「穿」= B 底面最深 y − 680（>0 才是真陷进地面）")
    print("=" * 148)
    for bl, nm in ((HTML, "★当前产品" if HTML == "index.html" else HTML),
                   ("backups/index_2026-09-29_R131-40_post.html", "R131-40（陷地引入前）"),
                   ("backups/index_2026-09-29_R131-41_post.html", "R131-41（陷地引入点）")):
        with Suite(viewport=(1400, 900), html=bl) as s:
            pg = s.page
            print("\n[%s]" % nm)
            measure(pg, s.url, "有铰链（用户场景）", False)
            measure(pg, s.url, "无铰链（负对照）", True)
    print("\n" + "=" * 148)
    print("DIAG_R204_DONE")


main()
