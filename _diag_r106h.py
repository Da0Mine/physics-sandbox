# -*- coding: utf-8 -*-
"""_diag_r106h.py —— 用户清单第 1 项：**光滑铰链「硬是要扯出条线来」**。

用户原话（R106 第二轮）：「铰链就硬是要扯出条线来」；本轮追问「截图 1 里从盒子上角扯出来的
那根是轻质杆还是光滑铰链？」⇒ 用户明确回答：**是光滑铰链**。

## 机制假设（读码定位，本探针负责量它）
`drawHinge` 只在 `!bothAnc && d>1.5` 时画那条臂（R104-5 有意为之）。而**半连接**（只锚住一端）
时，自由端走的是 `stepSprings` 里的通用 `_freeTk` 跟随：

```js
if(!fmoved){fEnd.x+=hostF.x-tk.hx; fEnd.y+=hostF.y-tk.hy;}   // ← 只补【平移】
```

`hostF.x/hostF.y` 是宿主的**质心** ⇒ 宿主绕自身转动时它**一个字节都不变**，自由端原地不动；
而**已锚端** `e0 = springAnchoredWorld(B,0) = A.x + R(A.th)·offset` 是**沿弧线走**的
⇒ `d = |e0 − e1| ≈ r·θ`（r = 质心到锚点距离，θ = 转角）。铰链 `len≡0`（销是一个点），
这个 d 天生该恒为 0 ⇒ 拉出来的那条臂就是用户看到的「硬是要扯出条线」。

## 组别（真物理 + 真渲染像素，只量产物）
  H1 夹具自证：铰链只锚上**一端**、且锚在方框上（R102 禁止两端同宿主）
  H2 静置：d 应为 0、画面上销外 20px 无墨
  H3 ★方框自转 30° 后：d 是否 ≈ r·θ（假设成立 ⇒ 拉出可见的臂）
  H4 ★真实手势：方框放在地面上，鼠标拖它 → 摩擦让它翻倒/转动，量末态 d
  H5 ★画面上「销外 20px 以外的墨点数」（= 用户看见的那条线）
  NEG 负对照：双端锚定（两端各锚一个物体）⇒ 绝不该画臂

用法：D:/python3.12.1/python.exe _diag_r106h.py [基线.html]
"""
import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".html") else "index.html"
print("R106h 光滑铰链·半连接扯线体检   基线 = %s" % HTML)

TOOLS = r"""()=>{
  /* ★几何纪律（R106-7 的教训）：mkBoundary 有**防埋地**规则（最低顶点 y 不得超过 groundY=720），
     会整块上推。所以静态地面板的**底边**必须正好落在 720。 */
  window.__box=function(x0,y0,x1,y1,fixed){
    var K=mkBoundary([[x0,y0],[x1,y0],[x1,y1],[x0,y1]],{shape:'poly',closed:true});
    if(!K)return null;
    if(fixed){K.fixed=true;if(K.mb)Matter.Body.setStatic(K.mb,true);}
    return K;};
  window.__clear=function(){
    for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];
      if(!B.dead)try{killBody(B);}catch(e){}}
    window.__A=null;window.__B=null;window.__H=null;
    return bodies.length;};
  /* H1/H2/H3/H4：自由方框 100×100 悬空 + 铰链放在**左边中点** (650,350)
     （★放边中点而非角点，是为了让 H4 的「第二个方框」在左侧有空间摆开、不与 A 重叠；
       顺带这条路径也更贴近用户实际用法 —— 吸附标记本来就指向边中点。） */
  window.__g1=function(){
    window.__clear();ensureMatter();
    var A=window.__box(650,300,750,400,false);      // 左边中点正好 (650,350)
    var H=makeHinge(650,350);                       // 销落在方框左边中点
    springTryAnchor(H);
    window.__A=A;window.__H=H;
    var a0=H.anc[0]?H.anc[0].B:null,a1=H.anc[1]?H.anc[1].B:null;
    return {n0:!!a0,n1:!!a1,a0isA:a0===A,a1isA:a1===A,
            d:+Math.hypot(H.e1.x-H.e0.x,H.e1.y-H.e0.y).toFixed(2),
            e0:[+H.e0.x.toFixed(1),+H.e0.y.toFixed(1)],
            e1:[+H.e1.x.toFixed(1),+H.e1.y.toFixed(1)],
            Ax:+A.x.toFixed(1),Ay:+A.y.toFixed(1),Ath:+(A.th||0).toFixed(4)};};
  /* H4：方框坐在地面上，鼠标拖它 ⇒ 摩擦让它翻倒/转动 */
  window.__g4=function(){
    window.__clear();ensureMatter();
    var G=window.__box(400,680,1000,720,true);      // 地面（上表面 680）
    var A=window.__box(650,630,750,680,false);      // 100×100 方框坐在地上
    var H=makeHinge(650,630);                       // 销落在方框左上角
    springTryAnchor(H);
    window.__A=A;window.__H=H;window.__G=G;
    var a0=H.anc[0]?H.anc[0].B:null,a1=H.anc[1]?H.anc[1].B:null;
    return {n0:!!a0,n1:!!a1,a0isA:a0===A,a1isA:a1===A,
            d:+Math.hypot(H.e1.x-H.e0.x,H.e1.y-H.e0.y).toFixed(2),
            Ax:+A.x.toFixed(1),Ay:+A.y.toFixed(1),Ath:+(A.th||0).toFixed(4)};};
  /* NEG：双端锚定 —— 方框 A + 方块 B，铰链两端各锚一个 ⇒ 绝不该画臂。
     ★销必须**同时**贴住 A 与 B（各在 SPR_PAD=15 内），否则 R102「两端不许同宿主」之外
     还会因为够不着而只锚一端（第一版就栽在这：销 (760,350) 离 A 右边 10px 但离 B 左边 30px）。 */
  window.__gneg=function(){
    window.__clear();ensureMatter();
    var A=window.__box(650,300,750,400,false);      // 100×100，右面 x=750
    var B=window.__box(755,330,815,370,false);      // 60×40，左面 x=755（离 A 右边 5px）
    var H=makeHinge(752,350);                       // 销落在两框之间，两边都在 15px 内
    springTryAnchor(H);
    window.__A=A;window.__B=B;window.__H=H;
    var a0=H.anc[0]?H.anc[0].B:null,a1=H.anc[1]?H.anc[1].B:null;
    return {n0:!!a0,n1:!!a1,a0isA:a0===A,a1isB:a1===B,
            both:!!(a0&&a1),
            d:+Math.hypot(H.e1.x-H.e0.x,H.e1.y-H.e0.y).toFixed(2)};};
  /* 量：d、是否画臂（渲染口径：bothAnc + d）、以及画面上「销外 20px 的墨点数」 */
  window.__armPix=function(){
    var H=window.__H;if(!H)return {err:'no hinge'};
    var W=cv.width,Hh=cv.height;
    cvx.setTransform(1,0,0,1,0,0);
    cvx.fillStyle='#fff';cvx.fillRect(0,0,W,Hh);
    drawHinge(H);
    var img=cvx.getImageData(0,0,W,Hh).data;
    var n=0,far=0;
    var px=(H.e0.x+H.e1.x)/2,py=(H.e0.y+H.e1.y)/2;
    for(var y=0;y<Hh;y++)for(var x=0;x<W;x++){
      var i=(y*W+x)*4;
      if(img[i]<128&&img[i+1]<128&&img[i+2]<128){n++;
        if(Math.hypot(x-px,y-py)>20)far++;}
    }
    cvx.setTransform(1,0,0,1,0,0);
    if(typeof resize==='function')resize();
    return {n:n,far:far};};
  window.__st=function(){
    var H=window.__H,A=window.__A;if(!H)return {t:0};
    var both=!!(H.anc&&H.anc[0]&&H.anc[1]);
    var d=Math.hypot(H.e1.x-H.e0.x,H.e1.y-H.e0.y);
    return {t:1,d:+d.toFixed(2),both:both,arm:(!both&&d>1.5),
            Ath:+(A.th||0).toFixed(4),Ax:+A.x.toFixed(1),Ay:+A.y.toFixed(1)};};
  window.__spin=function(w){if(window.__A&&window.__A.mb)
    Matter.Body.setAngularVelocity(window.__A.mb,w/60);return 1;};
  /* ★H4 关键回归：半连接铰链的**未锚端必须还在销上**，这样「拿第二个物体去连它」仍然可行。
     这是 R71③ 那次的坑（自由端被钉在「沿当前方向、恰好原长」处 ⇒ 第二端永远拴不上），
     本轮的「未锚端 = 已锚端」不能重演它。
     几何：销放在 A 的**左边中点** (650,350)，第二个方框摆在**左侧**（右面离销 6px）
     ⇒ 两边都不重叠，且右面中点离销 6px < SPR_PAD=15。 */
  window.__second=function(){
    var H=window.__H;if(!H)return {err:'no hinge'};
    var d0=Math.hypot(H.e1.x-H.e0.x,H.e1.y-H.e0.y);
    var ux=H.e1.x,uy=H.e1.y;
    var B2=window.__box(ux-6-60,uy-40,ux-6,uy+40,false);   // 右面 = ux-6，中点离销 6px
    window.__B2=B2;
    var before=[!!H.anc[0],!!H.anc[1]];
    springTryAnchor(H);
    var after=[H.anc[0]?(H.anc[0].B===window.__A?'A':(H.anc[0].B===B2?'B2':'?')):null,
               H.anc[1]?(H.anc[1].B===window.__A?'A':(H.anc[1].B===B2?'B2':'?')):null];
    return {dBefore:+d0.toFixed(2),before:before,after:after,
            pin:[+ux.toFixed(1),+uy.toFixed(1)],
            both:!!(H.anc[0]&&H.anc[1])};};
  /* H5：真鼠标拖半连接铰链 —— 用户报的正是**拖动时**扯线（不是自转）。
     方框坐在地上，铰链锚在方框上边中点，鼠标抓**铰链本身**往右上拖 200px 后停住 2s。 */
  window.__g5=function(){
    window.__clear();ensureMatter();
    var G=window.__box(400,680,1000,720,true);      // 地面（上表面 680）
    var A=window.__box(650,580,750,680,false);      // 100×100 坐在地上
    var H=makeHinge(700,580);                       // 销落在上边中点
    springTryAnchor(H);
    window.__A=A;window.__H=H;window.__G=G;
    var a0=H.anc[0]?H.anc[0].B:null,a1=H.anc[1]?H.anc[1].B:null;
    return {n0:!!a0,n1:!!a1,a0isA:a0===A,a1isA:a1===A,
            pin:[+H.e0.x.toFixed(1),+H.e0.y.toFixed(1)]};};
  window.__pin=function(){var H=window.__H;
    return {x:(H.e0.x+H.e1.x)/2,y:(H.e0.y+H.e1.y)/2};};
  window.__grabState=function(){return (typeof grab!=='undefined'&&grab)?
    {kind:grab.kind,obj:(grab.obj&&grab.obj.kind)||null,
     isH:grab.obj===window.__H}:null;};
  return 'r106h_ready';}"""


def main():
    s = Suite(viewport=(1400, 900), html=HTML)
    with s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        pg.evaluate(TOOLS)
        pg.evaluate("()=>{ensureMatter();return 1;}")

        # ---------- H1/H2/H3：悬空方框 + 左上角铰链 ----------
        print("\n" + "=" * 70)
        print("H1–H4 自由方框 100×100 悬空 + 铰链放在**左边中点** (650,350)")
        print("=" * 70)
        f = pg.evaluate("()=>window.__g1()")
        print("  夹具:", json.dumps(f, ensure_ascii=False))
        s.chk("H1a 夹具自证：铰链只锚上**一端**（R102 禁止两端同宿主）",
              (f["n0"] and not f["n1"]) or (f["n1"] and not f["n0"]),
              "anc=[%s,%s]" % (f["n0"], f["n1"]))
        s.chk("H1b 夹具自证：那一端确实锚在方框 A 上",
              f["a0isA"] or f["a1isA"], "a0isA=%s a1isA=%s" % (f["a0isA"], f["a1isA"]))
        pg.wait_for_timeout(700)
        st0 = pg.evaluate("()=>window.__st()")
        pix0 = pg.evaluate("()=>window.__armPix()")
        print("  静置:", json.dumps(st0, ensure_ascii=False), " 像素:", json.dumps(pix0))
        s.chk("H2a 静置时两端重合（d ≤1.5px）", st0["d"] is not None and st0["d"] <= 1.5,
              "d=%.2f" % st0["d"])
        s.chk("H2b 静置时销外 20px 无墨（画面上没有那条线）",
              pix0["far"] == 0, "far=%s" % pix0["far"])
        # 自转 30°（真值 rad/s；MU-01：setter 口径 = 每 1/60s）
        r = pg.evaluate("()=>{var A=window.__A;return [A.x,A.y,A.th||0];}")
        print("  旋转前: A=(%.1f,%.1f) th=%.4f" % (r[0], r[1], r[2]))
        pg.evaluate("()=>window.__spin(60)")          # 60 rad/s
        pg.wait_for_timeout(700)
        st1 = pg.evaluate("()=>window.__st()")
        pix1 = pg.evaluate("()=>window.__armPix()")
        print("  自转后:", json.dumps(st1, ensure_ascii=False), " 像素:", json.dumps(pix1))
        # 几何预测：d ≈ r·Δθ（r = 质心到锚点距离 = 50√2 = 70.7）
        print("  几何预测 d ≈ r·Δθ = 70.7 × Δθ；实测 Δθ=%.4f rad" % st1["Ath"])
        s.chk("H3 ★方框转动后两端仍重合（d ≤1.5px，铰链 len≡0 销是一个点）",
              st1["d"] is not None and st1["d"] <= 1.5,
              "d=%.2fpx（Δθ=%.4f rad ⇒ 若只补平移则 d≈r·θ）" % (st1["d"], st1["Ath"]))
        s.chk("H3b ★画面上销外 20px 无墨（没有扯出来的那条线）",
              pix1["far"] == 0, "far=%s" % pix1["far"])
        pg.wait_for_timeout(200)

        # ---------- H4：半连接仍能连上第二个物体（防 R71③ 的坑） ----------
        print("\n" + "-" * 70)
        print("H4 ★关键回归：半连接的未锚端仍在销上 ⇒ 第二个物体还能连上（防 R71③ 复演）")
        print("-" * 70)
        f2 = pg.evaluate("()=>window.__second()")
        print("  结果:", json.dumps(f2, ensure_ascii=False))
        s.chk("H4 ★把第二个方框放到销旁边后，铰链两端都锚上了（第二端没被钉死）",
              f2.get("both") is True, "after=%s" % f2.get("after"))
        pg.wait_for_timeout(300)

        # ---------- H5：真鼠标拖半连接铰链（用户报的正是拖动时） ----------
        print("\n" + "-" * 70)
        print("H5 ★真实手势：方框坐地上、铰链锚其上边中点；鼠标抓**铰链**拖 200px 后停住 2s")
        print("-" * 70)
        f5 = pg.evaluate("()=>window.__g5()")
        print("  夹具:", json.dumps(f5, ensure_ascii=False))
        pg.wait_for_timeout(600)
        pin = pg.evaluate("()=>window.__pin()")
        pg.mouse.move(pin["x"], pin["y"])
        pg.wait_for_timeout(60)
        pg.mouse.down()
        pg.wait_for_timeout(60)
        gs = pg.evaluate("()=>window.__grabState()")
        print("  pointerdown 后 grab =", gs)
        s.chk("H5a 夹具自证：抓到的是铰链本身", bool(gs and gs.get("isH")), str(gs))
        pcur = pg.evaluate("()=>({x:pointer.x,y:pointer.y})")
        for i in range(1, 7):
            pg.mouse.move(pcur["x"] + 200 * i / 6, pcur["y"] - 160 * i / 6)
            pg.wait_for_timeout(25)
        pg.wait_for_timeout(1500)
        st5 = pg.evaluate("()=>window.__st()")
        pix5 = pg.evaluate("()=>window.__armPix()")
        pg.mouse.up()
        print("  拖动末态:", json.dumps(st5, ensure_ascii=False), " 像素:", json.dumps(pix5))
        s.chk("H5b ★拖动半连接铰链时两端仍重合（d ≤1.5px）",
              st5["d"] is not None and st5["d"] <= 1.5, "d=%.2fpx" % st5["d"])
        s.chk("H5c ★拖动时画面上没有那条线（销外 20px 无墨）",
              pix5["far"] == 0, "far=%s" % pix5["far"])
        pg.wait_for_timeout(300)

        # ---------- NEG：双端锚定 ----------
        print("\n" + "-" * 70)
        print("NEG 负对照：双端锚定（A 与 B 各锚一端）⇒ 绝不该画臂")
        print("-" * 70)
        fn = pg.evaluate("()=>window.__gneg()")
        print("  夹具:", json.dumps(fn, ensure_ascii=False))
        if fn.get("both"):
            pg.wait_for_timeout(700)
            stn = pg.evaluate("()=>window.__st()")
            pixn = pg.evaluate("()=>window.__armPix()")
            print("  双锚后:", json.dumps(stn, ensure_ascii=False), " 像素:", json.dumps(pixn))
            s.chk("NEGa 双端锚定时不画臂（far==0）", pixn["far"] == 0, "far=%s" % pixn["far"])
        else:
            s.skipped.append("NEG 双端锚定（夹具没锚上两端）")

        s.chk("Z9 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
    s.skip_report()
    print("\nDIAG_R106H_ALL_OK:", not s.failed, "| failed =", s.failed)


if __name__ == "__main__":
    main()
