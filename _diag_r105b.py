# -*- coding: utf-8 -*-
"""_diag_r105b.py —— R105-4（拖杆到高处：连接物体自己脱离下落）/ R105-5（拖绳到高处：绳被拉长）先量后改。

用户原话：
  ·「轻质杆连接物体后，拖动杆到高处不松手，连接的物体会自己脱离下落，松手才回弹」
  ·「轻绳也是如此，拖到高处不动，绳子会随着物体的下落而被拉长，不是说绳子不可被拉长吗」

量什么（都是**产物**：杆端/绳端与锚点之间的几何残差，不是「函数被调用」）：
  B 组（杆）：杆一端锚在自由方块上 → 真鼠标抓杆身竖直上提 → **停住不动 1.5s** → 逐帧量
              resid = |rodEndWorld(rod,k) − springAnchoredWorld(rod,k)|，同时量方块 y。
              判据分「拖动期（指针在动）」「停顿期（指针静止 ≥3 帧）」两段分开看 ——
              用户报的正是**停住不动**那一段（§2「瞬态与稳态必须分开量」）。
  C 组（绳）：绳一端锚在自由方块上、另一端自由 → 真鼠标抓绳身竖直上提 → 停住 1.5s → 逐帧量
              d = |e1−e0| vs rope.len。用户规格 R104-4：绳不可拉长 ⇒ d 不得超 len。

仪器坑（本轮新增，别踩回去）：
  · Playwright 的 evaluate(串) 若串的 CompletionValue 是函数，会被**立刻调用一次**；若内部引用
    MW/GRAV 而 MW 还是 null 就崩。⇒ 注入串一律包成 `()=>{...; return 'ready';}`。
  · 页面刚加载时 MW 为 null（没有刚体前 ensureMatter 没跑过）⇒ 夹具先 ensureMatter() 再动 gravity。
"""
import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

TOOLS = r"""()=>{
  window.__GDEF=(typeof GRAV!=='undefined')?GRAV:2600;
  window.__grav=function(on){
    var v=on?window.__GDEF:0;
    try{GRAV=v;}catch(e){}
    if(typeof MW!=='undefined'&&MW&&MW.engine)MW.engine.gravity.y=v/1000;
    return v;};
  window.__mkbox=function(x,y,h){
    return mkBoundary([[x-h,y-h],[x+h,y-h],[x+h,y+h],[x-h,y+h]],{shape:'poly',closed:true});
  };
  window.__clear=function(){
    for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
    return bodies.length;};
  // ---- B 组夹具：自由方块 + 一端锚在它上面的轻质杆 --------------------------------------
  window.__rodFix=function(rodY){
    var box=window.__mkbox(700,600,40);
    var rod=makeRod(700,rodY,0,0);
    setRodLen(rod,150,true);
    rodPlaceEnds(rod,700,560,700,410,true);
    rodTryAnchor(rod);
    window.__A=box;window.__R=rod;window.__S=null;   // ★互斥：否则采样式子会挑错分支（C 组曾因此假绿）
    var k=(rod.anc[0]?0:(rod.anc[1]?1:-1));
    window.__K=k;
    return {anc:[!!rod.anc[0],!!rod.anc[1]],k:k,len:rod.len,
            box:[+box.x.toFixed(1),+box.y.toFixed(1)],
            rod:[+rod.x.toFixed(1),+rod.y.toFixed(1)]};
  };
  // ---- C 组夹具：自由方块 + 一端锚在它上面的轻绳（另一端自由）----------------------------
  window.__ropeFix=function(){
    var box=window.__mkbox(700,600,40);
    var rope=makeRope(700,560,700,360);
    springTryAnchor(rope);
    window.__A=box;window.__S=rope;window.__R=null;   // ★同上：清掉上一组的杆，采样只走绳分支
    var k=(rope.anc[0]?0:(rope.anc[1]?1:-1));
    window.__K=k;
    return {anc:[!!rope.anc[0],!!rope.anc[1]],k:k,len:rope.len,
            e0:[+rope.e0.x.toFixed(1),+rope.e0.y.toFixed(1)],
            e1:[+rope.e1.x.toFixed(1),+rope.e1.y.toFixed(1)]};
  };
  // ---- 逐帧采样（rAF；判据禁墙钟/帧号 ⇒ 只记「指针是否静止」这个物理标签）------------------
  window.__watch=function(){
    window.__W=[];window.__Won=true;window.__PT=null;window.__PTprev=null;window.__still=0;
    if(!window.__ptBound){
      document.addEventListener('pointermove',function(e){window.__PT=[e.clientX,e.clientY];},true);
      document.documentElement.addEventListener('pointermove',function(e){window.__PT=[e.clientX,e.clientY];},true);
      window.__ptBound=1;
    }
    function tick(){
      if(!window.__Won)return;
      var R=window.__R,S2=window.__S,A=window.__A,row=null;
      var mv=0;
      if(window.__PT){
        if(!window.__PTprev)mv=1;
        else if(Math.abs(window.__PT[0]-window.__PTprev[0])>0.3||
                Math.abs(window.__PT[1]-window.__PTprev[1])>0.3)mv=1;
        window.__PTprev=[window.__PT[0],window.__PT[1]];
      }
      if(mv)window.__still=0;else window.__still=(window.__still||0)+1;
      if(R&&R.kind==='T'&&window.__K>=0){
        var e=rodEndWorld(R,window.__K),w=springAnchoredWorld(R,window.__K);
        var resid=(e&&w)?Math.hypot(e.x-w.x,e.y-w.y):-1;
        row=[+A.x.toFixed(2),+A.y.toFixed(2),+resid.toFixed(3),
             +R.x.toFixed(2),+R.y.toFixed(2),(window.__still>=3)?1:0];
        window.__BR='T';
      }else if(S2&&S2.rope&&window.__K>=0){
        var d=Math.hypot(S2.e1.x-S2.e0.x,S2.e1.y-S2.e0.y);
        row=[+A.x.toFixed(2),+A.y.toFixed(2),+d.toFixed(3),
             +(S2.len||0).toFixed(1),+S2.e1.y.toFixed(2),(window.__still>=3)?1:0];
        window.__BR='S';
      }
      if(row)window.__W.push(row);
      requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);return 1;};
  window.__unwatch=function(){window.__Won=false;return (window.__W||[]).length;};
  window.__wstat=function(){
    var W=window.__W||[],i;
    var mk={n:0,vmax:-1e9,vmin:1e9,vstill:-1e9,nstill:0};
    function acc(o,v,st){o.n++;if(v>o.vmax)o.vmax=v;if(v<o.vmin)o.vmin=v;
      if(st){o.nstill++;if(v>o.vstill)o.vstill=v;}}
    var moving={n:0,vmax:-1e9,vmin:1e9,vstill:-1e9,nstill:0};
    for(i=0;i<W.length;i++){acc(W[i][5]?mk:moving,W[i][2],W[i][5]);}
    // ★稳态判据的正确形状（INVARIANTS §2「瞬态峰值 ≠ 稳定量」；_probe_r104 修订⑩ 踩过 6 次）：
    //   「停顿期」的头几帧仍带着最后一次 mouse.move 的瞬态。取**停顿窗口中点之后**的窗口判稳态。
    var idx=[],sm=0;
    for(i=0;i<W.length;i++)if(W[i][5])idx.push(W[i][2]);
    var half=idx.slice(Math.floor(idx.length/2));
    var hmax=-1e9,hmean=0;
    for(i=0;i<half.length;i++){if(half[i]>hmax)hmax=half[i];hmean+=half[i];}
    if(half.length)hmean/=half.length;
    for(i=0;i<idx.length;i++)sm+=idx[i];
    var mean=idx.length?sm/idx.length:null;
    return {n:W.length,branch:window.__BR||null,moving:moving,still:mk,
            stillLatter:{n:half.length,max:hmax,mean:hmean},
            stillMean:mean,
            len0:W.length?W[0][3]:null,
            y0:W.length?W[0][1]:null,
            y1:W.length?W[W.length-1][1]:null,
            ymin:(function(){var m=1e9;for(var j=0;j<W.length;j++)if(W[j][1]<m)m=W[j][1];return m;})(),
            extra:W.slice(-6)};
  };
  window.__grab=function(){return (typeof grab!=='undefined'&&grab)?{kind:grab.kind,
    obj:(grab.obj&&grab.obj.kind)?grab.obj.kind:(grab.obj?'?':null)}:null;};
  return 'r105b_ready';}"""


def main():
    s = Suite(viewport=(1400, 900))
    with s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        print("TOOLS:", pg.evaluate(TOOLS))
        pg.evaluate("()=>{ensureMatter();return 1;}")

        # ---------------- B 组：轻质杆 ----------------
        print("\n=== B 组：轻质杆锚在自由方块上，抓杆上提后**停住不动** ===")
        info = pg.evaluate("()=>window.__rodFix(455)")
        print("  夹具:", json.dumps(info, ensure_ascii=False))
        s.chk("B0 杆真的锚上了", info["k"] >= 0, "k=%s anc=%s" % (info["k"], info["anc"]))
        mid = pg.evaluate("()=>[window.__R.x,window.__R.y]")
        print("  抓取点（杆心）:", mid)

        pg.evaluate("()=>window.__watch()")
        pg.mouse.move(mid[0], mid[1])
        pg.wait_for_timeout(80)
        pg.mouse.down()
        pg.wait_for_timeout(60)
        g = pg.evaluate("()=>window.__grab()")
        print("  pointerdown 后 grab =", g)
        s.chk("B1 pointerdown 抓到的是杆", g and g["kind"] == "body" and g["obj"] == "T", str(g))
        # 竖直上提 160px（8 步）
        for i in range(1, 9):
            pg.mouse.move(mid[0], mid[1] - 160 * i / 8)
            pg.wait_for_timeout(25)
        pg.wait_for_timeout(120)
        # ★关键：停住不动 1.5s（用户报的就是这一段）
        pg.wait_for_timeout(1500)
        st = pg.evaluate("()=>window.__wstat()")
        print("  B 组统计:", json.dumps(st, ensure_ascii=False))
        pg.mouse.up()
        pg.wait_for_timeout(700)
        st2 = pg.evaluate("()=>window.__wstat()")
        pg.evaluate("()=>window.__unwatch()")
        print("  B 组松手后:", json.dumps(st2["extra"], ensure_ascii=False))

        s.chk("B0b 采样走的是杆分支（夹具自证）", st["branch"] == "T", "branch=%s" % st["branch"])
        s.chk("B2 拖动期（指针在动）杆端没被甩开",
              st["moving"]["n"] == 0 or st["moving"]["vmax"] < 8.0,
              "moving max=%.2f (n=%d)" % (st["moving"]["vmax"], st["moving"]["n"]))
        s.chk("B3 ★停顿期（指针静止）杆端仍贴住锚点（R105-4 的判词）",
              st["stillLatter"]["n"] > 0 and st["stillLatter"]["max"] < 2.0
              and st["stillMean"] < 1.0,
              "停顿后半窗 max=%.2f mean=%.2f ｜ 全窗 max=%.2f mean=%.2f (n=%d)"
              % (st["stillLatter"]["max"], st["stillLatter"]["mean"],
                 st["still"]["vmax"], st["stillMean"], st["still"]["n"]))
        s.chk("B4 方块被整体提上去了（装配体跟随，不是原地不动）",
              st["ymin"] < info["box"][1] - 60,
              "box y: %.1f → min %.1f" % (info["box"][1], st["ymin"]))
        tail = st2["extra"][-1][2] if st2["extra"] else -1
        s.chk("B5 松手后杆端回到锚点（≤3px）", tail < 3.0,
              "松手末帧 resid=%.3f" % tail)
        dbg = pg.evaluate("""()=>{var R=window.__R;
          var e=rodEndWorld(R,window.__K),w=springAnchoredWorld(R,window.__K);
          var a=R.anc[window.__K];
          return {e:[+e.x.toFixed(1),+e.y.toFixed(1)],w:[+w.x.toFixed(1),+w.y.toFixed(1)],
                  host:a&&a.B?[+a.B.x.toFixed(1),+a.B.y.toFixed(1)]:null,
                  rod:[+R.x.toFixed(1),+R.y.toFixed(1)],intN:window.__intN||0};}""")
        print("  B5 debug:", dbg)

        # ---------------- C 组：轻绳 ----------------
        print("\n=== C 组：轻绳一端锚在自由方块上（另一端自由），抓绳上提后**停住不动** ===")
        pg.evaluate("()=>{window.__clear();}")
        pg.wait_for_timeout(120)
        info2 = pg.evaluate("()=>window.__ropeFix()")
        print("  夹具:", json.dumps(info2, ensure_ascii=False))
        s.chk("C0 绳真的锚上了", info2["k"] >= 0, "k=%s anc=%s" % (info2["k"], info2["anc"]))
        midy = (info2["e0"][1] + info2["e1"][1]) / 2
        print("  抓取点（绳中点）:", info2["e0"][0], midy)
        pg.evaluate("()=>window.__watch()")
        pg.mouse.move(info2["e0"][0], midy)
        pg.wait_for_timeout(80)
        pg.mouse.down()
        pg.wait_for_timeout(60)
        g2 = pg.evaluate("()=>window.__grab()")
        print("  pointerdown 后 grab =", g2)
        s.chk("C1 pointerdown 抓到的是绳", g2 and g2["kind"] == "body" and g2["obj"] == "S", str(g2))
        for i in range(1, 8):
            pg.mouse.move(info2["e0"][0], midy - 140 * i / 7)
            pg.wait_for_timeout(25)
        pg.wait_for_timeout(120)
        pg.wait_for_timeout(1500)
        st3 = pg.evaluate("()=>window.__wstat()")
        print("  C 组统计:", json.dumps(st3, ensure_ascii=False))
        pg.mouse.up()
        pg.wait_for_timeout(700)
        st4 = pg.evaluate("()=>window.__wstat()")
        pg.evaluate("()=>window.__unwatch()")

        L = st3["len0"]
        s.chk("C1b 采样走的是绳分支（夹具自证）", st3["branch"] == "S",
              "branch=%s len=%.1f" % (st3["branch"], L))
        s.chk("C2 ★停顿期绳长没超 len（R105-5 的判词）",
              st3["stillLatter"]["n"] > 0 and st3["stillLatter"]["max"] <= L + 2.0,
              "停顿后半窗 max=%.2f vs len=%.1f ｜ 全窗 max=%.2f (n=%d)"
              % (st3["stillLatter"]["max"], L, st3["still"]["vmax"], st3["still"]["n"]))
        s.chk("C3 全程绳长没超 len+2", st3["moving"]["vmax"] <= L + 2.0,
              "all max=%.2f vs len=%.1f" % (st3["moving"]["vmax"], L))
        s.chk("C4 松手后绳长也没超 len+2", st4["still"]["vmax"] <= L + 2.0,
              "after max=%.2f" % st4["still"]["vmax"])

        s.chk("Z9 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))

    print("\nDIAG_R105B_ALL_OK:", not s.failed, "| failed =", s.failed)


if __name__ == "__main__":
    main()
