# -*- coding: utf-8 -*-
"""_diag_r105u.py —— r104 组 F（R104-9「铰链连两自由体：拖一个，另一个跟着走」）的**拖动期**内视。

## 为什么要看这个

机制②补丁（绕销展开）落地后 `_probe_r104.py` 只剩 F2 一条红，而且是**边缘值**：

    基线                     ΔA(拖动期)   ΔB(拖动期)   相对差 / 容差(25%)
    R105 机制②之前（无展开）   231.4        204.6        11.6%   ← 绿，余量 2.2×
    机制② EPS=0.15            231.6        173.7        25.0%   ← 卡线
    机制② EPS=5.0（现值）      231.0        172.0        25.5%   ← 微红

⇒ 差值**与 EPS 无关**（0.15 与 5.0 几乎一样），只与「展开在不在」有关。所以不能用「抬阈值」
   敷衍过去，必须看清拖动期到底发生了什么。

## 夹具（照抄 `_probe_r104.py` 的 `__Ffix`，不改一个数）

    A = 80×80 方块 @(360,300)（x 320..400）／B = 80×80 方块 @(440,300)（x 400..480）
    销钉 @(400,300) = **两块共享的那条边**，两端分别锚在 A 右沿中点与 B 左沿中点
    GRAV=0；真鼠标从 A 的左沿中点 (320,300) 沿 +x 拖 260px（`drag_from` 原样调用）

## 量什么（都是产物，且都在**拖动期**内）

  · A/B 的 x 位移（与 r104 的 F2 同口径：零点 = 夹具自报出生点）
  · A/B 的**转角跨度**（度）—— 判断「B 少走的那 60px 到底是**它自己转了**，还是被什么压住了」
  · 拖动期两块方块之间的**穿透深度**（Matter SAT）—— 展开是「为了不互埋」而动手的，那就该看到
    互埋被压住；若互埋本来就没有，展开就是在管不该管的事
  · 销的 d（约束残差）
  · 展开的 calls / over（入口深度超阈值次数）/ nonzero（真的转了）

## 判读

  两种可能，读数能分开：
    (a) 后补丁 B 的转角跨度**明显变大**（跟着 A 一起转）且穿透被压住 ⇒ 「两体像刚性装配体
        一样绕抓取点整体转动」，是**更物理**的行为，F2 的「相对差 ≤25%」是拿「允许互埋的旧
        状态」标定出来的过期标尺（与 R104 的 r74/r94 同类），应**重写判据**而不是放松阈值；
    (b) 后补丁 B 的转角跨度没变、穿透也没变 ⇒ 那是展开在**无谓地压制** B 的平移，属产品过度
        修正，应改产品。

用法： D:/python3.12.1/python.exe _diag_r105u.py [基线html名]
"""
import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite
from _probe_r104 import drag_from

HTML = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".html") else "index.html"
print("R105u 组 F 拖动期内视  基线 = %s" % HTML)

MKBOX = r"""()=>{
  window.__hasUF=(typeof hingeContactUnfold==='function');
  window.__ufStat={calls:0,over:0,nonzero:0,depMax:0,depOver:0};
  if(window.__hasUF){
    if(!window.__uf0){window.__uf0=window.hingeContactUnfold;window.__EPSnow=HINGE_UF_EPS;}
    window.hingeContactUnfold=function(B,h0,h1){
      var s=window.__ufStat;s.calls++;
      try{ if(h0&&h1&&h0.mb&&h1.mb){var dep=hingePairDepth(h0.mb,h1.mb);
          if(dep>s.depMax)s.depMax=dep; if(dep>HINGE_UF_EPS)s.over++;} }catch(e){}
      var r=window.__uf0.apply(null,arguments);
      if(r>0)s.nonzero++;
      return r;};
  }
  window.__mkbox=function(x,y,h){
    var K=mkBoundary([[x-h,y-h],[x+h,y-h],[x+h,y+h],[x-h,y+h]],{shape:'poly',closed:true});
    if(K){K.hw=h;K.hh=h;} return K;};
  window.__fix=function(B,v){B.fixed=v;if(B.mb)Matter.Body.setStatic(B.mb,!!v);return 1;};
  window.__grav=function(on){
    if(window.__g0==null)window.__g0=GRAV;
    GRAV=on?window.__g0:0; if(MW&&MW.engine)MW.engine.gravity.y=GRAV/1000; return GRAV;};
  window.__d=function(S){return Math.hypot(S.e1.x-S.e0.x,S.e1.y-S.e0.y);};
  window.__tok=0;
  window.__watch2=function(){
    window.__W2=[];window.__tok++;var k=window.__tok;
    function tick(){
      if(window.__tok!==k)return;
      try{
        var A=window.__A,B=window.__B,H=window.__S;
        var pen=0;
        try{var c=Matter.Collision.collides(A.mb,B.mb);pen=(c&&c.collided)?+c.depth.toFixed(4):0;}catch(e){pen=-9;}
        window.__W2.push({ax:+A.x.toFixed(3),ay:+A.y.toFixed(3),bx:+B.x.toFixed(3),by:+B.y.toFixed(3),
          ath:+((A.th||0)*180/Math.PI).toFixed(4),bth:+((B.th||0)*180/Math.PI).toFixed(4),
          d:+Math.hypot(H.e1.x-H.e0.x,H.e1.y-H.e0.y).toFixed(4),pen:pen});
      }catch(e){}
      requestAnimationFrame(tick);}
    requestAnimationFrame(tick);return k;};
  window.__unwatch2=function(){window.__tok++;return 1;};
  window.__stat2=function(){
    var W=window.__W2||[],n=W.length;if(!n)return {n:0};
    var aths=W.map(function(r){return r.ath;}),bths=W.map(function(r){return r.bth;});
    var pms=W.map(function(r){return r.pen;}),ds=W.map(function(r){return r.d;});
    return {n:n,A0:W[0].ax,A1:W[n-1].ax,B0:W[0].bx,B1:W[n-1].bx,
            dA:+(W[n-1].ax-W[0].ax).toFixed(1),dB:+(W[n-1].bx-W[0].bx).toFixed(1),
            ath0:W[0].ath,ath1:W[n-1].ath,
            athSpan:+(Math.max.apply(null,aths)-Math.min.apply(null,aths)).toFixed(2),
            bth0:W[0].bth,bth1:W[n-1].bth,
            bthSpan:+(Math.max.apply(null,bths)-Math.min.apply(null,bths)).toFixed(2),
            penMax:+Math.max.apply(null,pms).toFixed(4),
            dMax:+Math.max.apply(null,ds).toFixed(4)};};
  return 'r105u_ready';}"""

FIX = r"""()=>{
  clearAll();ensureMatter();
  window.__grav(false);
  var A=window.__mkbox(360,300,40),B=window.__mkbox(440,300,40);
  var H=makeHinge(400,300);
  H.e0={x:400,y:300};H.e1={x:400,y:300};
  H.anc[0]={B:A};springAnchorOffset(H,0);
  H.anc[1]={B:B};springAnchorOffset(H,1);
  springSyncEnds(H);
  window.__A=A;window.__B=B;window.__S=H;
  window.__ufStat={calls:0,over:0,nonzero:0,depMax:0,depOver:0};
  return {ans:[!!H.anc[0],!!H.anc[1]],d0:+window.__d(H).toFixed(2),
          A0:+A.x.toFixed(2),B0:+B.x.toFixed(2),
          grabPt:[+((A.x-(A.hw||40))).toFixed(1),+A.y.toFixed(1)]};}"""

ALIVE = "()=>(MW&&MW.engine&&MW.engine.timing)?MW.engine.timing.timestamp:null"


def run(pg, title, dx=260.0):
    print("\n############ %s ############" % title)
    print("   EPS(产品)=", pg.evaluate("()=>(typeof HINGE_UF_EPS==='number')?HINGE_UF_EPS:'<无机制②>'"))
    f = pg.evaluate(FIX)
    print("   装机", json.dumps(f, ensure_ascii=False))
    pg.evaluate("()=>window.__watch2()")
    t0 = pg.evaluate(ALIVE)
    pg.wait_for_timeout(200)
    drag_from(pg, f["grabPt"][0], f["grabPt"][1], dx, 0.0, steps=12, hold=90)
    pg.evaluate("()=>window.__unwatch2()")
    st = pg.evaluate("()=>window.__stat2()")
    cnt = pg.evaluate("()=>JSON.parse(JSON.stringify(window.__ufStat))")
    print("   %s" % json.dumps(st, ensure_ascii=False))
    print("   展开计数 %s" % json.dumps(cnt, ensure_ascii=False))
    if st.get("n"):
        da, db = abs(st["dA"]), abs(st["dB"])
        print("   ΔA=%.1f ΔB=%.1f 相对差=%.1f%%（容差 25%%）| A 转角跨度=%.1f° B 转角跨度=%.1f°"
              " | 拖动期穿透 max=%.4f 销 max d=%.4f"
              % (da, db, 100.0 * abs(da - db) / max(1e-9, max(da, db)),
                 st["athSpan"], st["bthSpan"], st["penMax"], st["dMax"]))
    return st, cnt


def main():
    s = Suite(viewport=(1400, 900), html=HTML)
    with s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        print("TOOLS:", pg.evaluate(MKBOX))
        st, cnt = run(pg, "F 组：真鼠标从 A 左沿拖 +260px（GRAV=0）")
        print()
        s.chk("U1 两体都真的走了一大段（ΔA、ΔB ≥ 150px）",
              abs(st["dA"]) >= 150 and abs(st["dB"]) >= 150,
              "ΔA=%.1f ΔB=%.1f" % (st["dA"], st["dB"]))
        s.chk("U2 销全程不散架（拖动期 max d ≤ 1.5px）",
              st["dMax"] <= 1.5, "max d=%.4f" % st["dMax"])
        s.chk("Z9 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
        print("   （U3/U4 只回报不断言：判定 (a)/(b) 要在两条基线上比）")

    print("\nDIAG_R105U:", "OK" if not s.failed else "FAIL")


if __name__ == "__main__":
    main()
