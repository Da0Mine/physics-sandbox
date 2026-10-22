# -*- coding: utf-8 -*-
"""_diag_r203.py —— R131-63 的静态宿主守卫「漏了一半」的原因定位。

现状（`_diag_r201.py` 实测，同一夹具同一操作）：
    R131-41 / R131-50 / R131-63_pre   陷地 27~29px
    当前（含 R131-63 静态守卫）        陷地 15.4px   ← 只降了一半
而 `_diag_r202.py` 在 R131-41 上逐项回滚，唯一能把陷地打到 −4.65px（完全不陷）的
  是「关掉 ②」= 不让**铰链器件**进入负碰撞组 ⇒ 病因唯一。

那么问题来了：R131-63 的守卫写的是
    if((h0.mb&&h0.mb.isStatic)||(h1.mb&&h1.mb.isStatic))continue;
它应当在「有一端是静态体」时跳过设组。可实测仍有 15px 陷地，且 `_diag_r202` 的
  臂 0 显示 `组 A/B/W=-8670/-8670/0 非零帧 76/76` —— **组一直在被设**，
  连 A（静态地面）都被设了组 ⇒ 我的守卫在 R131-41 这份代码里**根本不存在**（它是 R131-63 才加的）。
  所以要看的是**当前产品**里，为什么守卫在了、却还有 15px。

本 diag 在当前产品上直接问三件事：
  ① rodSyncNoCollide 跑完后，A/B/W 三者的 `collisionFilter.group` 到底是什么？
     （`_diag_r202` 在 R131-41 上量到 A 也被设了组；当前产品若 A 仍是 0，
      说明守卫生效了，那 15px 就另有来源。）
  ② 同一帧里，B 与 A 的 `Matter.Pair` 表项是否存在（= 真实接触解算有没有在跑）？
  ③ 逐帧把「B 底面 y」与「B 受到的约束位移」并排记，看 15px 是**一次陷进去**还是**逐帧累积**。

另外顺手量一个可判别的对照：把铰链**解除**（H.anc 清空）后同样推一次 —— 若此时不陷，
  则 15px 确系「相连」造成。

用法： /d/python3.12.1/python.exe -u _diag_r203.py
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
  if(!cfg.noHinge){
    H=makeHinge(1162.5,680);springTryAnchor(H);
  }
  window.__A=A;window.__B=B;window.__W=W;window.__H=H;
  /* 让产品先把组设一遍 */
  if(typeof rodSyncNoCollide==='function')rodSyncNoCollide();
  window.__S=[];window.__on=true;
  (function tick(){
    if(!window.__on)return;
    var o={t:1};
    o.py=+(B.y+B.hh).toFixed(3);
    o.bx=+B.x.toFixed(3);o.by=+B.y.toFixed(3);
    o.Ag=A.mb?(A.mb.collisionFilter.group|0):null;
    o.Bg=B.mb?(B.mb.collisionFilter.group|0):null;
    o.Wg=W.mb?(W.mb.collisionFilter.group|0):null;
    /* Matter 的配对表里到底有没有 B-A 这一对（真实接触解算在不在跑） */
    try{
      var tb=(MW&&MW.engine&&MW.engine.pairs)?MW.engine.pairs.table:null;
      o.hasPair=!!(tb&&Matter.Pair&&Matter.Pair.id&&tb[Matter.Pair.id(B.mb,A.mb)]);
    }catch(e){o.hasPair='ERR';}
    window.__S.push(o);
    requestAnimationFrame(tick);
  })();
  return {ok:!!(A&&B&&W),
          Ag0:A.mb?(A.mb.collisionFilter.group|0):null,
          Bg0:B.mb?(B.mb.collisionFilter.group|0):null,
          Wg0:W.mb?(W.mb.collisionFilter.group|0):null,
          Astatic:!!(A.mb&&A.mb.isStatic),Bstatic:!!(B.mb&&B.mb.isStatic),
          Hanc:H?[H.anc[0]?((H.anc[0].B===A)?'A':((H.anc[0].B===B)?'B':'W')):null,
                  H.anc[1]?((H.anc[1].B===A)?'A':((H.anc[1].B===B)?'B':'W')):null]:null};}"""

STAT = r"""()=>{
  var S=window.__S||[],n=S.length,h=S.slice(Math.floor(n/2));
  function mx(k){var m=-1e9;for(var i=0;i<h.length;i++){var v=h[i][k];if(v!=null&&v>m)m=v;}return m===-1e9?null:+m.toFixed(3);}
  function last(k){return h.length?h[h.length-1][k]:null;}
  var ids=[];for(var i=0;i<Math.min(h.length,24);i++)ids.push(h[i].py);
  return {n:h.length,pyMin:mx('py'),pyLast:last('py'),
          Ag:last('Ag'),Bg:last('Bg'),Wg:last('Wg'),
          pairFrames:(function(){var c=0;for(var i=0;i<h.length;i++)if(h[i].hasPair===true)c++;return c;})(),
          pySeq:ids};}"""


def run(pg, st, name, press=True):
    print("\n  %s" % name)
    print("    起始组 A=%s B=%s W=%s（A 静态=%s B 静态=%s）铰链锚=%s"
          % (st.get("Ag0"), st.get("Bg0"), st.get("Wg0"),
             st.get("Astatic"), st.get("Bstatic"), st.get("Hanc")))
    if not press:
        return
    cur = pg.evaluate("()=>({x:window.__B.x,y:window.__B.y})")
    pg.mouse.move(cur["x"], cur["y"]); pg.wait_for_timeout(80)
    pg.mouse.down(); pg.wait_for_timeout(80)
    for i in range(1, 7):
        pg.mouse.move(cur["x"] + 20 * i / 6, cur["y"] + 25 * i / 6)
        pg.wait_for_timeout(30)
    pg.wait_for_timeout(2000)
    r = pg.evaluate(STAT)
    pg.evaluate("()=>{window.__on=false;}")
    pg.mouse.up()
    pen = None if r["pyMin"] is None else round(r["pyMin"] - 680.0, 3)
    print("    陷地=%8s px ｜ 末组 A=%s B=%s W=%s ｜ B-A 配对存在的帧=%s/%s ｜ 前 24 帧 B底面y=%s"
          % (pen, r["Ag"], r["Bg"], r["Wg"], r["pairFrames"], r["n"], r["pySeq"]))


def main():
    print("=" * 140)
    print("r106g 陷地：静态守卫是否生效 / 配对表 / 负对照    基线 = %s" % HTML)
    print("=" * 140)
    with Suite(viewport=(1400, 900), html=HTML) as s:
        pg = s.page
        pg.goto(s.url); pg.wait_for_timeout(900)
        for cfg, name in (({"noHinge": False}, "① 当前产品：铰链拴住的方块被推到墙角"),
                          ({"noHinge": True}, "② 负对照：同一几何但**不建铰链**")):
            pg.goto(s.url); pg.wait_for_timeout(800)
            st = pg.evaluate(FIX, cfg)
            run(pg, st, name)
        errs = s.pageerrors
        print("\n[页内错误] %s" % (errs if errs else "无"))
    print("=" * 140)
    print("DIAG_R203_DONE")


main()
