# -*- coding: utf-8 -*-
"""_diag_r200.py —— 查清 _diag_r106g 的**穿透读数 30~40px 从哪来**（判"是产品还是仪器"）。

为什么必须查（现状与探针自载差一个数量级）：
  `_diag_r106g.py` 自己的 A/B 结论写着「旧基线 4.659 / 新 2.219（阈值 4.65 = 2·BND_INK）」，
  但现在同一份夹具跑出来是：
      R131-50   静置 penmax=39.921   按住 39.06
      R131-63pre 静置 penmax=14.874   按住 36.241
      当前       静置 penmax=20.9     按住 30.475
  ⇒ 两边都远超阈值、且**跨基线口径已经漂了**。若直接改判据就是把红改绿蒙混，必须先定性。

已排除/待验的三条假设：
  H1  `Matter.Collision.collides(A,B)` **不看 collisionFilter.group** ⇒ 即使产品把 A↔B 设成
      同一负组（"不碰撞"），探针照样量到几何重叠 ⇒ 这把尺子量的不是"产品允许的穿透"。
  H2  夹具给的几何**本来就重叠**（B 的底边 y=680 与地面 A 的顶边 y=680 相切；
      B 的右面 x=1180 与墙 W 的左面 x=1180 相切）—— 相切处浮点/SAT 的最小穿透轴可能报出
      **整条边长的深度**（B 宽 35px、高 30px，与 39.9 同量级）。
  H3  产品的 `mkBoundary` 对边界有膨胀（BND_INK 或 slop），使"贴住"实际是"压进去"。

本 diag 逐条量：
  ① 产品侧当前的碰撞组：A/B/W 的 `collisionFilter.group`（看 H1 是否成立）
  ② 直接对**三对**（B-A / B-W / A-W）各量 depth，看最大值落在哪一对
  ③ 把 B 沿 y 上抬 0.0 / 0.5 / 1.0 / 2.0 / 5.0 / 40.0 px 各量一次 depth
     ⇒ 若 depth 随上抬量**线性下降且在上抬 40px 时才归零**，说明 H2 成立（量的是边长）
  ④ 同样把 B 沿 x 左移一波（离墙远一点）
  ⑤ 用产品自己的口径复量：`Matter.Collision.collides` 的 `collided` 标志 vs depth

判读：
  · 若 ③ 显示 depth ≈ 边长 − 上抬量 ⇒ 探针的 penmax 是**几何相切处的伪深度**（H2），
    G2c 这把尺子量不到"产品允许的穿透" ⇒ 应换尺子（改量 **B 质心相对地面的 y**，
    即"方块底面是否落到地面下方"），而不是改阈值。
  · 若 ① 显示 A/B/W 同组、且产品另有办法禁止穿透 ⇒ H1 成立，尺子必须换。

用法： /d/python3.12.1/python.exe -u _diag_r200.py [基线.html]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
print("=" * 116)
print("r106g 穿透读数定性：几何伪深度 vs 产品真穿透   基线 = %s" % HTML)
print("=" * 116)

FIX = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];if(!B.dead)try{killBody(B);}catch(e){}}
  ensureMatter();
  function box(x0,y0,x1,y1,fixed){
    var K=mkBoundary([[x0,y0],[x1,y0],[x1,y1],[x0,y1]],{shape:'poly',closed:true});
    if(K&&fixed){K.fixed=true;Matter.Body.setStatic(K.mb,true);}
    if(K&&K.mb)Matter.Sleeping.set(K.mb,false);
    return K;}
  var A=box(400,680,1180,720,true);    // 地面：上表面 y=680，底边=groundY
  var W=box(1180,320,1220,680,true);   // 右墙：左表面 x=1180
  var B=box(1145,650,1180,680,false);  // 自由方块：右面 1180 贴墙、底边 680 贴地
  window.__A=A;window.__B=B;window.__W=W;
  /* 产品函数跑一遍（这是被测对象：它会设 collisionFilter.group） */
  if(typeof rodSyncNoCollide==='function')rodSyncNoCollide();
  return {Ax:A.x,Ay:A.y,Ahw:A.hw,Ahh:A.hh,
          Wx:W.x,Wy:W.y,Whw:W.hw,Whh:W.hh,
          Bx:B.x,By:B.y,Bhw:B.hw,Bhh:B.hh,
          Ag:(A.mb?A.mb.collisionFilter.group:null),
          Bg:(B.mb?B.mb.collisionFilter.group:null),
          Wg:(W.mb?W.mb.collisionFilter.group:null),
          Astatic:!!(A.mb&&A.mb.isStatic),Bstatic:!!(B.mb&&B.mb.isStatic),
          Averts:(A.mb?A.mb.vertices.length:0),Bverts:(B.mb?B.mb.vertices.length:0)};}"""

# 三对 depth + 产品的 collisionFilter 判定
PAIRS = r"""()=>{
  var A=window.__A,B=window.__B,W=window.__W,out={};
  function pair(n,x,y){
    var o={};
    try{
      var c=Matter.Collision.collides(x.mb,y.mb,true);
      o.collided=!!(c&&c.collided);
      o.depth=(c&&c.collided)?+c.depth.toFixed(3):0;
      /* Matter 的 canCollide 门（collisionFilter）单独量：这是产品口径 */
      o.canCollide=(typeof Matter.Collision.canCollide==='function')
        ?Matter.Collision.canCollide(x.mb.collisionFilter,y.mb.collisionFilter):null;
    }catch(e){o.err=String(e);}
    out[n]=o;}
  pair('BA',B,A);pair('BW',B,W);pair('AW',A,W);
  /* 产品自己的"是否该碰"判定（用 Matter.Detector 会查 filter；这里直接读 filter） */
  out.Bg=B.mb.collisionFilter.group;out.Ag=A.mb.collisionFilter.group;
  out.Wg=W.mb.collisionFilter.group;
  return out;}"""

# 沿 y 上抬 s 后重测（抬之前先清速度，避免落回来）
LIFT = r"""(s)=>{
  var B=window.__B;
  Matter.Body.setPosition(B.mb,{x:B.x,y:B.y-s});
  Matter.Body.setVelocity(B.mb,{x:0,y:0});
  Matter.Body.setAngularVelocity(B.mb,0);
  B.y=B.y-s;
  Matter.Sleeping.set(B.mb,false);
  return 1;}"""

# 沿 x 左移 s
SHIFT = r"""(s)=>{
  var B=window.__B;
  Matter.Body.setPosition(B.mb,{x:B.x-s,y:B.y});
  Matter.Body.setVelocity(B.mb,{x:0,y:0});
  Matter.Body.setAngularVelocity(B.mb,0);
  B.x=B.x-s;
  Matter.Sleeping.set(B.mb,false);
  return 1;}"""

READ = r"""()=>{
  var A=window.__A,B=window.__B,W=window.__W,out={};
  function pair(n,x,y){
    try{var c=Matter.Collision.collides(x.mb,y.mb,true);
      out[n]=(c&&c.collided)?+c.depth.toFixed(3):0;}catch(e){out[n]='ERR';}}
  pair('BA',B,A);pair('BW',B,W);
  out.Bx=+B.x.toFixed(2);out.By=+B.y.toFixed(2);
  out.Bbot=+(B.y+B.hh).toFixed(2);       // 方块底面 y
  out.Gtop=680;                          // 地面顶面 y（夹具常量）
  out.Wleft=1180;
  out.Bright=+(B.x+B.hw).toFixed(2);
  return out;}"""


def main():
    with Suite(viewport=(1400, 900), html=HTML) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        st = pg.evaluate(FIX)
        print("\n[夹具几何]")
        for k in sorted(st):
            print("   %-10s %s" % (k, st[k]))
        print("\n[三对几何 depth —— Matter.Collision.collides 是纯几何，不看 collisionFilter]")
        pr = pg.evaluate(PAIRS)
        for k in ("BA", "BW", "AW"):
            print("   B-%s : %s" % (k[1], pr.get(k)))
        print("   产品设的碰撞组： A.g=%s  B.g=%s  W.g=%s%s"
              % (pr.get("Ag"), pr.get("Bg"), pr.get("Wg"),
                 "   ← 三者相同 ⇒ 产品明确要求它们**互不碰撞**" if
                 pr.get("Ag") == pr.get("Bg") == pr.get("Wg") else ""))

        print("\n[① 沿 y 上抬 B：depth 随距离怎么变]  （若 depth ≈ B 半高·2 − 上抬量 ⇒ 是「边长相切」的伪深度）")
        print("   %8s %10s %10s %12s %12s" % ("上抬px", "B-A depth", "B-W depth", "B 底面y", "B 右面x"))
        pg.goto(s.url)
        pg.wait_for_timeout(800)
        pg.evaluate(FIX)
        for lift in (0.0, 0.5, 1.0, 2.0, 5.0, 10.0, 20.0, 35.0, 50.0):
            pg.evaluate(LIFT, lift)
            pg.wait_for_timeout(90)
            r = pg.evaluate(READ)
            print("   %8.1f %10s %10s %12s %12s"
                  % (lift, r.get("BA"), r.get("BW"), r.get("Bbot"), r.get("Bright")))

        print("\n[② 沿 x 左移 B（离墙）：depth 随距离怎么变]  （若 depth ≈ B 半宽·2 − 左移量 ⇒ 同样是伪深度）")
        print("   %8s %10s %10s %12s %12s" % ("左移px", "B-A depth", "B-W depth", "B 底面y", "B 右面x"))
        pg.goto(s.url)
        pg.wait_for_timeout(800)
        pg.evaluate(FIX)
        for sh in (0.0, 0.5, 1.0, 2.0, 5.0, 10.0, 20.0, 35.0, 50.0):
            pg.evaluate(SHIFT, sh)
            pg.wait_for_timeout(90)
            r = pg.evaluate(READ)
            print("   %8.1f %10s %10s %12s %12s"
                  % (sh, r.get("BA"), r.get("BW"), r.get("Bbot"), r.get("Bright")))

        print("\n[③ 让物理自己跑 1s（自由沉降），再看 B 底面落在哪]")
        pg.goto(s.url)
        pg.wait_for_timeout(800)
        pg.evaluate(FIX)
        pg.wait_for_timeout(1000)
        r = pg.evaluate(READ)
        print("   1s 后 %s" % r)
        print("   ⇒ B 底面 %.2f 对地面顶面 680：%s"
              % (r["Bbot"], "在地面上方（未穿地）" if r["Bbot"] <= 680.5 else
                 "★穿进地面 %.2fpx" % (r["Bbot"] - 680)))
        errs = s.pageerrors
        print("\n[页内错误] %s" % (errs if errs else "无"))
    print("=" * 116)
    print("DIAG_R200_DONE")


main()
