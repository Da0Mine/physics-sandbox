# -*- coding: utf-8 -*-
"""_diag_r206.py —— 在**抓取自证**的前提下，把 r106g 的「陷地」量干净（带负对照）。

为什么必须重来（我自己前几轮的读数互相矛盾，不能拿来下结论）：
  `_diag_r203` 当前产品 有铰链 B 底面最低 667.92（不陷）／无铰链 717.53（"陷"37.7）
  `_diag_r204` 当前产品 有铰链 T1 695.60（陷 15.6）／无铰链 T1 717.21（陷 37.2）
  `_diag_r205` 当前产品 按住期间 x 跨度 26.28px、逐帧步长中位 9.85px
  `_diag_r106g` 当前产品 dxy=1.217、penmax=30.475
  同夹具同操作竟然差一个数量级 ⇒ **夹具没夹住**的可能性最大（抓取失败 ⇒ 方块绕销自由摆动）。

本 diag 因此把「抓取自证」写成硬前置（与项目纪律「送达自查用产品口径」一致）：
  按下后必须读到 `grab.kind==='body' && grab.obj===B`；拖到角落后再读一次；
  任何一次读不到 ⇒ 本次作废并如实打印，不参与结论。

另有两条必要对照：
  · 负对照（不建铰链）—— 纯 Matter 接触，若它也"陷"，说明尺子还是错的；
  · 松开指针后静置 1.5s（T2）—— 用户真正看得到"陷进去没有"的时刻。

判读（先量后改）：
  · 若 T2 的「有铰链」在**每条基线**上都 ≥ +5px ⇒ 有一处真穿透需要看；
  · 若只有 R131-41（引入点）在 T2 上 >0、当前产品 ≤0 ⇒ R131-63 的静态守卫已修好它，
    r106g 的 G2c 应改量 T2 而不是「拖动期最深」。

用法： /d/python3.12.1/python.exe -u _diag_r206.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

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
    if(window.__on)window.__S.push([+B.x.toFixed(3),+B.y.toFixed(3),+(B.y+B.hh).toFixed(3)]);
    requestAnimationFrame(tick);
  })();
  return {ok:!!(A&&B&&W), gy0:+(B.y+B.hh).toFixed(3),
          Hanc:H?[H.anc[0]?((H.anc[0].B===A)?'A':((H.anc[0].B===B)?'B':'W')):null,
                  H.anc[1]?((H.anc[1].B===A)?'A':((H.anc[1].B===B)?'B':'W')):null]:null};}"""

GRAB = r"""()=>{
  if(typeof grab==='undefined'||!grab)return {none:true};
  return {kind:grab.kind, same:(grab.obj===window.__B),
          objKind:(grab.obj&&grab.obj.kind)||null};}"""

RESET = r"""()=>{window.__S=[];window.__on=true;return 1;}"""
STOP = r"""()=>{window.__on=false;return (window.__S||[]).length;}"""

STAT = r"""()=>{
  var S=window.__S||[],n=S.length;
  if(!n)return {n:0};
  function mx(k){var m=-1e9;for(var i=0;i<n;i++){var v=S[i][k];if(v>m)m=v;}return +m.toFixed(3);}
  function mn(k){var m=1e9;for(var i=0;i<n;i++){var v=S[i][k];if(v<m)m=v;}return +m.toFixed(3);}
  return {n:n,pyMax:mx(2),pyMin:mn(2),pyLast:+S[n-1][2].toFixed(3),
          yMax:mx(1),yMin:mn(1),xMax:mx(0),xMin:mn(0)};}"""


def one(pg, url, label, noHinge):
    pg.goto(url); pg.wait_for_timeout(800)
    st = pg.evaluate(FIX, {"noHinge": noHinge})
    pg.wait_for_timeout(400)                       # 让它自由沉降站稳
    cur = pg.evaluate("()=>({x:window.__B.x,y:window.__B.y})")
    pg.mouse.move(cur["x"], cur["y"]); pg.wait_for_timeout(120)
    pg.mouse.down(); pg.wait_for_timeout(120)
    g1 = pg.evaluate(GRAB)
    ok1 = bool(g1.get("kind")) and g1.get("same") is True
    # 推到墙角
    for i in range(1, 7):
        pg.mouse.move(cur["x"] + 20 * i / 6, cur["y"] + 25 * i / 6)
        pg.wait_for_timeout(40)
    g2 = pg.evaluate(GRAB)
    ok2 = bool(g2.get("kind")) and g2.get("same") is True
    # T1：按住不动 2s
    pg.evaluate(RESET)
    pg.wait_for_timeout(2000)
    pg.evaluate(STOP)
    t1 = pg.evaluate(STAT)
    # T2：松手静置 1.5s
    pg.mouse.up()
    pg.evaluate(RESET)
    pg.wait_for_timeout(1500)
    pg.evaluate(STOP)
    t2 = pg.evaluate(STAT)
    pen1 = round(t1["pyMax"] - 680.0, 3) if t1.get("pyMax") is not None else None
    pen2 = round(t2["pyMax"] - 680.0, 3) if t2.get("pyMax") is not None else None
    tag = "✔抓取自证" if (ok1 and ok2) else "✘抓取失败(作废)"
    print("    %-22s %s ｜ 起始底面=%7s ｜ T1按住: 最深=%8s(穿%8s) xy跨度=%.3f/%.3f"
          " ｜ T2静置: 最深=%8s(穿%8s) 末值=%8s"
          % (label, tag, st["gy0"], t1.get("pyMax"), pen1,
             (t1["xMax"] - t1["xMin"]), (t1["yMax"] - t1["yMin"]),
             t2.get("pyMax"), pen2, t2.get("pyLast")))
    return (pen1, pen2, ok1 and ok2)


def main():
    print("=" * 152)
    print("r106g「陷地」干净复测（抓取自证 + 负对照 + 分时刻）")
    print("  地面顶面 y=680；「穿」= B 底面最深 y − 680（>0 才是真陷进地面）")
    print("=" * 152)
    bases = [("index.html", "★当前产品"),
             ("backups/index_2026-09-29_R131-41_post.html", "R131-41 引入点"),
             ("backups/index_2026-09-29_R131-40_post.html", "R131-40 引入前"),
             ("backups/index_2026-09-30_R131-63_pre_snapfix.html", "R131-63_pre")]
    for bl, nm in bases:
        with Suite(viewport=(1400, 900), html=bl) as s:
            print("\n[%s]  %s" % (nm, bl))
            one(s.page, s.url, "有铰链（用户场景）", False)
            one(s.page, s.url, "无铰链（负对照）", True)
    print("\n" + "=" * 152)
    print("DIAG_R206_DONE")


main()
