# -*- coding: utf-8 -*-
"""_diag_r105w.py —— `_probe_r102.py` D1（双击铰链 → 至少一端被解开）**在 R105 变红**的定向诊断。

## 为什么写它（已经量到的定位）

core 回归 32 PASS / 1 FAIL（`_probe_r102.py`），3/3 复跑全败 = 真 FAIL。跨基线 A/B：

    R103_post（19:xx）            D1 OK    pos=[500,370]  anc1=null
    R104_final_post（18:13）      D1 OK    pos=[500,370]  anc1=null
    R105_pre（18:57）             D1 OK    pos=[500,370]  anc1=null
    R105_mech2_pre（19:46）       D1 FAIL  pos=[500,368]  anc1=B
    R105_springstop_pre（20:59）  D1 FAIL  同上
    index.html（当前）            D1 FAIL  同上
    ⇒ 回归发生在 **18:57–19:46 窗口**，该窗口的实质改动 = R105-1① 铰链锚点落碰撞面 /
      R105-2 边中点扩到 W 四边形 / R105-4 拖杆逐子步摆宿主 / R105-5 绳单边拉回 / R105-6 hlim→hfix。
      **与 R105-7（挡板）无关** —— 这也被上表最后两行排除（springstop_pre 早于 R105-7 就已红）。

pos 由 370 → 368 正是 `370 − BND_INK(2.325) = 367.675` ⇒ 探针 `C_READ` 读的是 **`H.e0` 本身**，
而 R105-1① 把铰链端点从**墨迹中线**推到了**碰撞面**上 ⇒ 点击坐标整体外移 2.325px。

## 本诊断要分辨的两件事（修法完全不同）

  A. **点击没打中**铰链 ⇒ pointerdown 的拾取没把 `grab` 建立起来、`dblState.t` 永远为 0
     ⇒ 第二次点击的拦截 `dsF.t>0` 不成立 ⇒ 解除逻辑**根本没被调用**。
  B. **打中了但解除被拒** ⇒ `springDisconnectAtPoint` 被调用但返回 false
     （落点不在任何已锚定端点的 SPR_PAD 内）。

办法：把 `springDisconnectAtPoint` 包一层计数器（记录入参、返回值、以及落点到**每条已锚定
端点**的距离），并逐次点击后读 `dblState`；同时**复刻 pointerdown 自己的拾取判据**
（`kind==='S'` 走 `segPointDist(e0,e1,pointer) < SPR_GRAB`）在点击点的结果。

夹具与点击时序逐字复刻 `_probe_r102.py` 的 C_SETUP / C_STEP / C_READ / D1。

用法：D:/python3.12.1/python.exe _diag_r105w.py [基线.html]
"""
import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".html") else "index.html"
print("R105w 双击铰链解除失败：定向诊断   基线 = %s" % HTML)

TOOLS = r"""()=>{
  // ---- 逐字复刻 _probe_r102.py 的 C_SETUP ----
  window.__setup=function(cfg){
    window.__R102={};
    var i;
    for(i=bodies.length-1;i>=0;i--){var b=bodies[i];
      if(typeof removeMatterBody==='function')removeMatterBody(b);bodies.splice(i,1);}
    if(typeof ensureMatter==='function')ensureMatter();
    function box(x,y,h){return mkBoundary([[x-h,y-h],[x+h,y-h],[x+h,y+h],[x-h,y+h]],
                                          {shape:'poly',closed:true});}
    var A=box(cfg.ax,cfg.ay,cfg.ah);A.fixed=true;
    Matter.Body.setStatic(A.mb,true);Matter.Sleeping.set(A.mb,false);
    var B=box(cfg.bx,cfg.by,cfg.bh);B.fixed=true;
    Matter.Body.setStatic(B.mb,true);Matter.Sleeping.set(B.mb,false);
    var H=makeHinge(cfg.ax,cfg.ay-cfg.ah);
    var bt=makeBelt(900,520);
    window.__R102.H=H;window.__R102.A=A;window.__R102.B=B;window.__R102.BELT=bt;
    return {hinge:!!H,belt:!!bt};};
  // ---- 逐字复刻 C_STEP ----
  window.__step=function(cfg){
    var H=window.__R102.H,A=window.__R102.A,B=window.__R102.B;
    var tgt=cfg.onto;
    var host=(tgt==='A')?A:(tgt==='B')?B:window.__R102.BELT;
    var i=(H.anc[0]?1:0);
    if(H.anc[0]&&H.anc[1])return {err:'both already anchored'};
    var q=hostClosestPoint(host,H.e0.x,H.e0.y);
    var px=q?q.x:H.e0.x, py=q?q.y:H.e0.y;
    H.e0.x=px;H.e0.y=py;H.e1.x=px;H.e1.y=py;
    refreshSpringGeom(H);
    springTryAnchor(H);
    function id(h){return h===A?'A':(h===B?'B':(h===window.__R102.BELT?'BELT':(h?'?':'null')));}
    return {anc0:id(H.anc[0]?H.anc[0].B:null),anc1:id(H.anc[1]?H.anc[1].B:null)};};
  // ---- 读数：端点 / 锚 / 偏移 / 拾取判据 ----
  window.__probe=function(px,py){
    var H=window.__R102.H;
    function id(h){return h===window.__R102.A?'A':(h===window.__R102.B?'B':'?');}
    var o={e0:[+H.e0.x.toFixed(3),+H.e0.y.toFixed(3)],
           e1:[+H.e1.x.toFixed(3),+H.e1.y.toFixed(3)],
           cur:(H.cur==null?null:+H.cur.toFixed(3)),
           len:H.len,
           anc:[H.anc[0]?id(H.anc[0].B):null,H.anc[1]?id(H.anc[1].B):null],
           off:[[H.anc[0]?+(H.anc[0].ox||0).toFixed(3):null,H.anc[0]?+(H.anc[0].oy||0).toFixed(3):null],
                [H.anc[1]?+(H.anc[1].ox||0).toFixed(3):null,H.anc[1]?+(H.anc[1].oy||0).toFixed(3):null]],
           SPR_GRAB:SPR_GRAB,SPR_PAD:SPR_PAD,BND_INK:BND_INK};
    // 复刻 pointerdown 对 kind==='S' 的拾取判据
    o.pickSegDist=+segPointDist(H.e0.x,H.e0.y,H.e1.x,H.e1.y,px,py).toFixed(3);
    o.pickHit=(o.pickSegDist<SPR_GRAB);
    // 解除判据（springDisconnectAtPoint 内部的口径）：到每条已锚定端点的距离
    var dd=[];
    for(var i=0;i<2;i++){
      if(!H.anc[i])continue;
      var e=anyEndPoint(H,i);
      dd.push([i, e?+Math.hypot(e.x-px,e.y-py).toFixed(3):null]);
    }
    o.disconnectDist=dd;
    o.dbl={t:dblState.t?Math.round(dblState.t):0,onHinge:(dblState.body===H),
           ageMs:dblState.t?Math.round(performance.now()-dblState.t):null};
    return o;};
  // ---- 计数包装：解除函数被调用了吗？返回什么？ ----
  window.__wrap=function(){
    if(window.__dsc0)return 'already';
    window.__dsc0=springDisconnectAtPoint;
    window.__dscCalls=[];
    springDisconnectAtPoint=function(x,y){
      var r;
      try{r=window.__dsc0(x,y);}catch(e){r='ERR:'+e;}
      window.__dscCalls.push({x:+x.toFixed(2),y:+y.toFixed(2),ret:r});
      return r;};
    return 'wrapped';};
  window.__calls=function(){return window.__dscCalls||[];};
  // ---- 真鼠标路径不可用时也不要紧：这一步只做读数 ----
  return 'r105w_ready';}"""

CFG = dict(ax=500, ay=400, ah=30, bx=700, by=400, bh=30)


def snap(s, pg, px, py, tag):
    p = pg.evaluate("(a)=>window.__probe(a[0],a[1])", [px, py])
    print("   [%s] e0=%s e1=%s cur=%s len=%s anc=%s off=%s"
          % (tag, p["e0"], p["e1"], p["cur"], p["len"], p["anc"], p["off"]))
    print("        pickSegDist=%.3f (<SPR_GRAB %s ⇒ hit=%s)｜到已锚端点距离=%s｜dblState=%s"
          % (p["pickSegDist"], p["SPR_GRAB"], p["pickHit"], p["disconnectDist"], p["dbl"]))
    return p


def main():
    s = Suite(viewport=(1400, 900), html=HTML)
    with s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        print("TOOLS:", pg.evaluate(TOOLS))
        print("恒量：SPR_GRAB=%s SPR_PAD=%s BND_INK=%s"
              % (pg.evaluate("()=>[SPR_GRAB,SPR_PAD,BND_INK]"), "", ""))
        print("包装解除函数:", pg.evaluate("()=>window.__wrap()"))
        print("夹具:", pg.evaluate("(c)=>window.__setup(c)", CFG))
        print("吸 A:", pg.evaluate("(c)=>window.__step(c)", dict(onto="A")))
        print("吸 B:", pg.evaluate("(c)=>window.__step(c)", dict(onto="B")))
        pg.wait_for_timeout(120)
        p0 = pg.evaluate("()=>window.__probe(0,0)")
        hp = [p0["e0"][0], p0["e0"][1]]
        pos = [round(hp[0]), round(hp[1])]
        print("\n=== 探针读到的点击坐标 hp = H.e0 = %s → 取整 %s ===" % (hp, pos))
        snap(pg, pg, pos[0], pos[1], "点击前（用取整坐标）")
        snap(pg, pg, hp[0], hp[1], "点击前（用未取整坐标）")

        print("\n--- 第一次点击（真鼠标 down/up）---")
        pg.mouse.move(pos[0], pos[1]); pg.mouse.down(); pg.mouse.up()
        pg.wait_for_timeout(120)
        snap(pg, pg, pos[0], pos[1], "第1次点击后")

        print("\n--- 第二次点击（间隔 120ms）---")
        pg.mouse.move(pos[0], pos[1]); pg.mouse.down(); pg.mouse.up()
        pg.wait_for_timeout(400)
        fin = snap(pg, pg, pos[0], pos[1], "第2次点击后")
        print("\n解除函数调用记录:", json.dumps(pg.evaluate("()=>window.__calls()"),
                                          ensure_ascii=False))

        anc = fin["anc"]
        s.chk("W0 夹具自证：铰链两端都应拴上（anc=[A,B]）",
              anc == ["A", "B"], "anc=%s" % anc)
        s.chk("W1 拾取判据自证：点击点必须落在 e0–e1 线段的 SPR_GRAB 内（否则是「没打中」）",
              fin["pickHit"], "segDist=%.3f SPR_GRAB=%s" % (fin["pickSegDist"], fin["SPR_GRAB"]))
        calls = pg.evaluate("()=>window.__calls()")
        s.chk("W2 诊断定性：解除函数**被调用过**（否则是 A 类：点击没打中 ⇒ 装填链断）",
              len(calls) > 0, "调用次数=%d" % len(calls))
        s.chk("W3 诊断定性：落点必须在某个已锚定端点的 SPR_PAD 内（否则是 B 类：打中了但解除被拒）",
              len(fin["disconnectDist"]) > 0 and min(d for _i, d in fin["disconnectDist"]) < 15,
              "距离=%s SPR_PAD=%s" % (fin["disconnectDist"], 15))
        s.chk("W4 结论：双击后至少一端被解开（这是 D1 的原始判据）",
              anc.count(None) >= 1 or anc == ["null", "null"] or (anc[0] != "A" or anc[1] != "B"),
              "anc=%s" % anc)
        s.chk("Z9 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))

    print("\nDIAG_R105W_ALL_OK:", not s.failed, "| failed =", s.failed)


if __name__ == "__main__":
    main()
