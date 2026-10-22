# -*- coding: utf-8 -*-
"""_diag_r201.py —— 给 r106g 的**穿透判据**换一把能用的尺子（先量后改的"量"那一步）。

已查明的事实（由 `_diag_r200.py` 实测 + 产品源码坐实）：
  1. r106g 的 `penmax` 来自 `Matter.Collision.collides(B.mb, A.mb)` 的 `depth`
     —— 那是**纯几何 SAT**，**完全不看 `collisionFilter`**。
  2. 但产品在 R131-41/R131-38 起，明确把「铰链连接的两个宿主」设成**同一负碰撞组**
     （`rodSyncNoCollide`），即**要求它们互不碰撞**（用户原话：「铰链连接的两物体相互间
     不用边界判定，可以相互重叠」）。
  3. 于是这把尺子量的是「如果它们碰，会重叠多深」—— 与产品语义**正好相反**。
     而且 `_diag_r200.py` 的对照实验显示：把 B 沿 y 抬到离地面 50px，`depth` 依然是 0，
     说明该读数还受别的因素支配（A/B 已同组时 `collides` 的行为不再对应真实接触）。
  4. 同源证据在产品源码里有前例（`index.html` 约 4133 行）：
     「同一时刻 f 的 Matter 配对表里存着的碰撞深度只有 **0.139px**，而直接调
       Collision.collides 是 **28.58px**」—— 项目自己早就知道这两个数不是一回事。

⇒ 正确做法：**换尺子，不是改阈值**。穿透 = 用户看得见的「方块陷进地面/墙里」，
  应当量**几何位置**：
     · 竖直穿透 = (B 底面 y) − (地面顶面 y)，正数才叫陷进去
     · 水平穿透 = (墙左面 x) − (B 右面 x)，正数才叫陷进去
  本 diag 就是在**多个基线上**把这两把新尺子与旧尺子并排量一遍，确认：
     a) 新尺子在当前产品上给出"未穿透"（≤0）；
     b) 新尺子在**旧基线**上也给"未穿透"（否则差异不是本轮引入，不能当回归判据）；
     c) 旧尺子的读数**跨基线剧烈漂移**（4.659 / 2.219 / 14.874 / 36.241 / 20.9 / 39.921），
        证明它是相位相关的混沌量、不能当判据（项目纪律：混沌夹具的末态只当观测）。

用法： /d/python3.12.1/python.exe -u _diag_r201.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

BASES = [
    ("index.html", "当前"),
    ("backups/index_2026-09-30_R131-63_pre_snapfix.html", "R131-63_pre"),
    ("backups/index_2026-09-29_R131-50_post.html", "R131-50"),
    ("backups/index_2026-09-29_R131-41_post.html", "R131-41"),
    ("backups/index_2026-09-29_R131-40_post.html", "R131-40"),
    ("backups/index_20260920_R105_pre.html", "R105_pre（探针 A/B 记录的旧基线）"),
]

FIX = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];if(!B.dead)try{killBody(B);}catch(e){}}
  ensureMatter();
  function box(x0,y0,x1,y1,fixed){
    var K=mkBoundary([[x0,y0],[x1,y0],[x1,y1],[x0,y1]],{shape:'poly',closed:true});
    if(K&&fixed){K.fixed=true;Matter.Body.setStatic(K.mb,true);}
    if(K&&K.mb)Matter.Sleeping.set(K.mb,false);
    return K;}
  var A=box(400,680,1180,720,true);    // 地面：上表面 y=680
  var W=box(1180,320,1220,680,true);   // 右墙：左表面 x=1180
  var B=box(1145,650,1180,680,false);  // 自由方块：右面贴墙、底边贴地
  var H=makeHinge(1162.5,680);springTryAnchor(H);
  window.__A=A;window.__B=B;window.__W=W;window.__H=H;
  return {ok:!!(A&&B&&W&&H),
          Hanc:[H.anc[0]?((H.anc[0].B===A)?'A':((H.anc[0].B===B)?'B':'W')):null,
                H.anc[1]?((H.anc[1].B===A)?'A':((H.anc[1].B===B)?'B':'W')):null],
          Bx:B.x,By:B.y,Bhw:B.hw,Bhh:B.hh,
          Gtop:680,Wleft:1180,
          Ag:A.mb?A.mb.collisionFilter.group:null,
          Bg:B.mb?B.mb.collisionFilter.group:null,
          Wg:W.mb?W.mb.collisionFilter.group:null};}"""

WATCH = r"""()=>{
  window.__S=[];window.__on=true;
  function tick(){
    if(!window.__on)return;
    var B=window.__B,A=window.__A,W=window.__W,o={t:1};
    if(B){
      o.py=+(B.y+B.hh).toFixed(3);          // B 底面
      o.px=+(B.x+B.hw).toFixed(3);          // B 右面
      o.bx=+B.x.toFixed(3);o.by=+B.y.toFixed(3);
      /* 旧尺子（原样保留，用来证明它漂移） */
      var pen=0;
      try{
        if(A&&A.mb&&B.mb){var c=Matter.Collision.collides(B.mb,A.mb);
          if(c&&c.collided)pen=Math.max(pen,c.depth);}
        if(W&&W.mb&&B.mb){var c2=Matter.Collision.collides(B.mb,W.mb);
          if(c2&&c2.collided)pen=Math.max(pen,c2.depth);}
      }catch(e){}
      o.penOld=+pen.toFixed(3);
      /* 新尺子：几何穿透（正数=真陷进去） */
      o.penY=+(o.py-680).toFixed(3);
      o.penX=+(1180-o.px).toFixed(3);
    }
    window.__S.push(o);
    requestAnimationFrame(tick);}
  requestAnimationFrame(tick);return 1;}"""

STAT = r"""()=>{
  var S=window.__S||[],n=S.length,h=S.slice(Math.floor(n/2));
  function mx(k){var m=-1e9;for(var i=0;i<h.length;i++){var v=h[i][k];if(v!=null&&v>m)m=v;}return m===-1e9?null:+m.toFixed(3);}
  function mn(k){var m=1e9;for(var i=0;i<h.length;i++){var v=h[i][k];if(v!=null&&v<m)m=v;}return m===1e9?null:+m.toFixed(3);}
  function span(k){var a=mn(k),b=mx(k);return (a==null||b==null)?null:+(b-a).toFixed(3);}
  return {n:h.length,
          penOldMax:mx('penOld'),
          penYMax:mx('penY'),penYSpan:span('penY'),
          penXMax:mx('penX'),penXSpan:span('penX'),
          pyMin:mn('py'),pxMax:mx('px')};}"""


def run(pg, s, html, name):
    pg.goto(s.url if hasattr(s, "url") else html)
    pg.wait_for_timeout(900)
    st = pg.evaluate(FIX)
    pg.evaluate(WATCH)
    # 真鼠标：抓 B 中心，往右下推（压向墙角），然后按住 2s
    cur = pg.evaluate("()=>({x:window.__B.x,y:window.__B.y})")
    pg.mouse.move(cur["x"], cur["y"])
    pg.wait_for_timeout(80)
    pg.mouse.down()
    pg.wait_for_timeout(80)
    for i in range(1, 7):
        pg.mouse.move(cur["x"] + 20 * i / 6, cur["y"] + 25 * i / 6)
        pg.wait_for_timeout(30)
    pg.wait_for_timeout(2000)
    r = pg.evaluate(STAT)
    pg.evaluate("()=>{window.__on=false;}")
    pg.mouse.up()
    print("  %-30s 旧尺子 penmax=%8s ｜ 新尺子 竖穿=%8s (跨度%7s) 横穿=%8s (跨度%7s) ｜ B 底面最低=%8s B 右面最右=%8s"
          % (name, r["penOldMax"], r["penYMax"], r["penYSpan"],
             r["penXMax"], r["penXSpan"], r["pyMin"], r["pxMax"]))
    return st, r


def main():
    print("=" * 152)
    print("r106g 穿透尺子对照：旧（纯几何 SAT depth）vs 新（几何位置，正数=真陷进去）")
    print("=" * 152)
    print("  约定：地面顶面 y=680，墙左面 x=1180，方块半高 15 / 半宽 17.5")
    print("  新尺子 竖穿 = B底面y − 680（>0 才是陷进地面）；横穿 = 1180 − B右面x（>0 才是陷进墙）\n")
    for html, name in BASES:
        with Suite(viewport=(1400, 900), html=html) as s:
            pg = s.page
            st, r = run(pg, s, html, name)
            print("      碰撞组 A.g=%s B.g=%s W.g=%s（同值 = 产品要求互不碰撞）；铰链锚=%s"
                  % (st.get("Ag"), st.get("Bg"), st.get("Wg"), st.get("Hanc")))
    print("\n" + "=" * 152)
    print("判读：新尺子在**每条基线**上都应给出 ≤0（未陷进去）⇒ 说明它量的是用户可见的穿透、")
    print("      且跨基线稳定 ⇒ 可以当判据。旧尺子跨基线漂移一个数量级 ⇒ 只能当观测。")
    print("DIAG_R201_DONE")


main()
