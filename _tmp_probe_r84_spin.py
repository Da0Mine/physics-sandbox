# -*- coding: utf-8 -*-
"""临时探针（不入册）：量「单端锚定弹簧 · 高中模式」下手柄拖动的**跳格阈值**，
并判断**手柄绘制圆心**与**交互支点**是否同源。

背景（R143-g 收尾时发现）：
  R143-g 把旋转**交互支点**从中点（`tAnchor`）改成了**锚定端**（`rotPivotOf`），
  理由是单端锚定弹簧绕中点转会因锚定约束把端点拉回（实测目标角只到 63.96°）。
  但产品的 **`#handle` 绘制圆心**仍绕**中点**（@9776 `s2={x:B.x,y:B.y}`）
  ⇒ 两个口径**不同源**。推算：用户目视拖 Δ 时产品算出的 raw 偏差被压小 ⇒ 体感「转不动」。

  本探针同时打印「真手柄位置（DOM）」与两个候选圆心的距离，一眼看出它画在哪个口径上；
  然后**从真手柄按下**，分别按两个口径转 Δ，量首跳阈值 Δ。

判读：
  · 同源（绘制圆心 == 交互支点）⇒ 首跳 Δ ≈ SNAP_DEG(8°)  【正常】
  · 不同源                        ⇒ 首跳 Δ 远大于 8°（实测 75°）【体感「转不动」】
"""
import sys

from _harness import Suite

FIX = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  if(window.__colOrig)Matter.Collision.collides=window.__colOrig;
  PHYS_MODE=cfg.phmode||'high';
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  var cx=cfg.cx, ay=cfg.ay, by=cfg.by;
  function blk(x,y,h){return mkBoundary([[x-h,y-h],[x+h,y-h],[x+h,y+h],[x-h,y+h]],
                                        {shape:'poly',closed:true});}
  var S=makeSpring(cx,ay,cx,by);
  if(!S)return {err:'no-spring'};
  if(cfg.mode==='one'){
    var b=blk(cx,by,18);
    if(!b)return {err:'no-blk'};
    b.fixed=true;Matter.Body.setStatic(b.mb,true);
    S.anc[1]={B:b};springAnchorOffset(S,1);
  }
  refreshAllPairs();
  window.__S=S;
  function deg(r){return Math.round(r*18000/Math.PI)/100;}
  return {mode:cfg.mode,phmode:PHYS_MODE,th0:deg(S.th),
          anc:[!!S.anc[0],!!S.anc[1]],len:S.len,cur:S.cur,
          e0:springEnd(S,0),e1:springEnd(S,1),x:S.x,y:S.y};
}"""

SPIN = r"""(deltas)=>{
  var S=window.__S;if(!S)return {err:'no-S'};
  var M={x:S.x,y:S.y};                                   // 中点
  var pv={x:S.x,y:S.y}, pt='mid(fallback)';               // 交互支点（产品口径）
  if(typeof rotPivotOf==='function'){pv=rotPivotOf(S);pt='rotPivotOf';}
  var th=S.th||0, hh=Math.max(30,(S.hh||24))+26;
  function rot(pt2,c,a){var c2=Math.cos(a),s2=Math.sin(a),vx=pt2.x-c.x,vy=pt2.y-c.y;
    return {x:c.x+vx*c2-vy*s2, y:c.y+vx*s2+vy*c2};}
  /* 真手柄位置（DOM）—— 转成**世界坐标**（与下面 scr 同一尺子）。
     `cvx` 是 2D context ⇒ 画布元素是 `cvx.canvas`；`m` 是本产品无旋转的纯缩放/平移。 */
  var el=document.getElementById('handle'), H=null, m=cvx.getTransform();
  if(el){var r=el.getBoundingClientRect(), cr=cvx.canvas.getBoundingClientRect();
    var vx=r.left+r.width/2-cr.left, vy=r.top+r.height/2-cr.top;
    H={x:(vx-m.e)/m.a, y:(vy-m.f)/m.d};}
  var hMid={x:M.x +Math.sin(th)*hh, y:M.y -Math.cos(th)*hh};   // 若圆心=中点
  var hPv ={x:pv.x+Math.sin(th)*hh, y:pv.y-Math.cos(th)*hh};   // 若圆心=支点
  function scr(p){return [m.a*p.x+m.c*p.y+m.e, m.b*p.x+m.d*p.y+m.f];}
  var aMid={},aPv={};
  for(var i=0;i<deltas.length;i++){
    var a=deltas[i]*Math.PI/180;
    aMid[deltas[i]]=scr(rot(H,M,a));
    aPv[deltas[i]]=scr(rot(H,pv,a));
  }
  function dist(a,b){return Math.hypot(a.x-b.x,a.y-b.y);}
  return {handle:H?scr(H):null, handleWorld:H, mid:scr(M), pivot:scr(pv), pivotSrc:pt,
          hMid:scr(hMid), hPv:scr(hPv),
          dFromMid:H?dist(H,hMid):null, dFromPv:H?dist(H,hPv):null,
          aroundMid:aMid, aroundPv:aPv, th:th*180/Math.PI};
}"""

THQ = r"""()=>{var S=window.__S;return {th:(S.th||0)*180/Math.PI};}"""


def run(s, pg, url, tag, deltas):
    pg.goto(url)
    pg.wait_for_timeout(700)
    st = pg.evaluate(FIX, {"mode": "one", "phmode": "high", "cx": 700, "ay": 200.0, "by": 400.0})
    pg.wait_for_timeout(300)
    if st.get("err"):
        print("   [%s] 夹具失败 %s" % (tag, st["err"]))
        return
    # 先把指针放中点上让手柄出现，再读真手柄
    pg.mouse.move(700, 300)
    pg.wait_for_timeout(160)
    p0 = pg.evaluate(SPIN, deltas)
    print("   [%s] 弹簧 (%.0f,%.0f)→(%.0f,%.0f)   中点 (%.0f,%.0f)   支点源=%s 支点 (%.0f,%.0f)"
          % (tag, st["e0"]["x"], st["e0"]["y"], st["e1"]["x"], st["e1"]["y"],
             p0["mid"][0], p0["mid"][1], p0["pivotSrc"], p0["pivot"][0], p0["pivot"][1]))
    H = p0["handleWorld"]
    print("       真手柄(DOM) (%.1f,%.1f)  |H−中点圆心|=%.1fpx  |H−支点圆心|=%.1fpx  ⇒ 画在%s"
          % (H["x"], H["y"], p0["dFromMid"], p0["dFromPv"],
             "中点" if p0["dFromMid"] < p0["dFromPv"] else "支点"))
    Hscr = p0["handle"]

    for arm, key in (("M 绕中点", "aroundMid"), ("P 绕支点", "aroundPv")):
        pg.mouse.move(700, 300)
        pg.wait_for_timeout(140)
        pg.mouse.move(Hscr[0], Hscr[1])
        pg.wait_for_timeout(80)
        pg.mouse.down()
        pg.wait_for_timeout(70)
        q = pg.evaluate(THQ)
        th0 = q["th"]
        grab = pg.evaluate("()=>{return (typeof grab!=='undefined'&&grab)?grab.kind:'-';}")
        row = []
        for d in deltas:
            tgt = p0[key][str(d)]
            pg.mouse.move(tgt[0], tgt[1], steps=6)
            pg.wait_for_timeout(90)
            row.append((d, pg.evaluate(THQ)["th"]))
            pg.mouse.move(Hscr[0], Hscr[1], steps=6)
            pg.wait_for_timeout(70)
        pg.mouse.up()
        pg.wait_for_timeout(60)
        first = None
        for d, th in row:
            if abs(th - th0) > 1e-6:
                first = d
                break
        print("       %s：grab=%s th0=%.1f°  首跳 Δ=%s    %s"
              % (arm, grab, th0, ("%g°" % first) if first is not None else "**始终不跳**",
                 "  ".join("%g°→%.0f°" % (d, t) for d, t in row)))


def main():
    htmls = sys.argv[1:] if len(sys.argv) > 1 else ["index.html"]
    deltas = [2, 5, 8, 10, 12, 20, 30, 45, 60, 75, 90]
    print("=" * 112)
    print("单端锚定弹簧 · 高中模式 · 手柄跳格阈值扫描（Δ = 指针相对**真手柄**转过的角度）")
    print("=" * 112)
    for html in htmls:
        with Suite(html=html, viewport=(1400, 900)) as s:
            print("-" * 112)
            print("目标：%s" % html)
            print("-" * 112)
            run(s, s.page, s.url, html, deltas)
    print("=" * 112)


if __name__ == "__main__":
    main()
