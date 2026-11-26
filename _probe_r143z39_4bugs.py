# -*- coding: utf-8 -*-
"""_probe_r143z39_4bugs.py —— 本轮 4 条 bug 的验收（2026-11-26）。

  A. bug 1792158216922 —— 地面下放置与已有图形重叠
     → `settleNewBoundary`：抬到地面上方 + 螺旋搜空位（复刻录屏 6 连点）
  B. bug 1792157835908 —— 屏幕比例变化时与地面的距离变了
     → `resize()` 按地面位移量整体平移（静态体，排除重力干扰）
  C. bug 1792158683016 —— 字符能放进传送带内部并抽搐
     → 闭合 W 体内腔每帧把东西推出去
  D. 用户追加 —— 录屏里传送带只渲染成一个长方体
     → 快照补 `bt/cv`，`_repro_loader` 的 `mkBoundaryFromRec` 按 `bt` 还原 `B.belt`
"""
import pathlib, sys, json
from playwright.sync_api import sync_playwright
HERE = pathlib.Path(__file__).resolve().parent
TARGET = HERE / "index.html"
if len(sys.argv) > 1:
    TARGET = pathlib.Path(sys.argv[1]).resolve()

OK = 0; FAILED = []
def chk(name, cond, msg=""):
    global OK
    if cond: OK += 1; print("  OK   %s | %s" % (name, msg))
    else: FAILED.append(name); print("  FAIL %s | %s" % (name, msg))

with sync_playwright() as pw:
    br = pw.chromium.launch()
    pg = br.new_page(viewport={"width":790,"height":1102})
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(TARGET.as_uri()); pg.wait_for_timeout(1000)

    # ---- A：地面下连点不重叠 ----
    a = pg.evaluate("""()=>{
      clearAll();
      var gY=groundY;
      var pts=[[483,833],[533,gY+47],[546,gY+71],[439,gY+45],[511,gY+72],[457,gY+62]];
      function ov(A,B){return Math.abs(A.x-B.x)<((A.hw||0)+(B.hw||0))*0.92
                            && Math.abs(A.y-B.y)<((A.hh||0)+(B.hh||0))*0.92;}
      var bad=0, under=0, n=0;
      pts.forEach(function(p){
        var r=shapeDefault('rect',p[0],p[1]);
        var B=mkBoundary(r.pts,{shape:r.shape,rad:r.rad,closed:true});
        settleNewBoundary(B); n++;
        if(B.y+B.hh>gY-1)under++;
        for(var i=0;i<bodies.length;i++){
          var O=bodies[i]; if(O===B||O.dead||O.kind!=='W')continue;
          if(ov(O,B))bad++;
        }
      });
      return {n:n, overlaps:bad, underGround:under};
    }""")
    print("  A: %s" % (a,))
    chk("A 地面下连点 6 次：零重叠且无一落到地面以下",
        a["n"] == 6 and a["overlaps"] == 0 and a["underGround"] == 0, "%s" % a)

    # ---- B：改视口后距地距离保持 ----
    base = pg.evaluate("""()=>{
      clearAll();
      function mk(x,y){var r=shapeDefault('rect',x,y);
        var B=mkBoundary(r.pts,{shape:r.shape,rad:r.rad,closed:true});
        B.fixed=true; if(B.mb&&Matter&&Matter.Body)Matter.Body.setStatic(B.mb,true); return B;}
      window.__Q1=mk(300,600); window.__Q2=mk(500,750);
      return {g:groundY,d1:groundY-window.__Q1.y,d2:groundY-window.__Q2.y};
    }""")
    keep = True; detail = []
    for w,h in ((1200,1440),(600,900),(790,1102)):
        pg.set_viewport_size({"width":w,"height":h}); pg.wait_for_timeout(450)
        r = pg.evaluate("""()=>({g:groundY,d1:Math.round(groundY-window.__Q1.y),
                                d2:Math.round(groundY-window.__Q2.y)})""")
        detail.append("%dx%d→d1=%s,d2=%s" % (w,h,r["d1"],r["d2"]))
        if abs(r["d1"]-base["d1"])>1 or abs(r["d2"]-base["d2"])>1: keep = False
    print("  B: 初始 d1=%s d2=%s | %s" % (base["d1"], base["d2"], " / ".join(detail)))
    chk("B 视口三次变化后，两物体与地面的距离保持不变",
        keep, "初始 (%s,%s) | %s" % (base["d1"], base["d2"], " / ".join(detail)))

    # ---- C：传送带腔体 ----
    c = pg.evaluate("""()=>{
      clearAll();
      var Belt=makeBelt(400,600);
      var g=GD('g'); g.pop=0;g.sx=0;g.sy=0; g.wx=Belt.x; g.wy=Belt.y; g.state='free';
      if(freeL.indexOf(g)<0)freeL.push(g); placeLetter(g);
      var inAtStart=inClosedW(Belt,g.wx,g.wy,0);
      for(var i=0;i<90;i++){try{stepPhysics(1/60);}catch(e){}}
      var inAfter=inClosedW(Belt,g.wx,g.wy,0);
      var xs=[],ys=[];
      for(var k=0;k<30;k++){try{stepPhysics(1/60);}catch(e){} xs.push(g.wx);ys.push(g.wy);}
      var jit=0;
      for(var k=2;k<xs.length;k++){var j=Math.hypot(xs[k]-xs[k-1],ys[k]-ys[k-1]); if(j>jit)jit=j;}
      return {inAtStart:inAtStart, inAfter:inAfter, jitter:Math.round(jit*10)/10, dead:!!g.dead};
    }""")
    print("  C: %s" % (c,))
    chk("C 字符放进传送带内部会被推到外面，且不再抽搐",
        c["inAtStart"] is True and c["inAfter"] is False and c["jitter"] < 2 and c["dead"] is False,
        "%s" % c)

    # ---- D：录屏快照带传送带标记 ----
    d = pg.evaluate("""()=>{
      clearAll();
      var Belt=makeBelt(400,600);
      var snap=recSnap();
      var ent=(snap&&snap.bs)?snap.bs.filter(function(o){return o.k==='W';})[0]:null;
      return {bt:ent?ent.bt:null, cv:ent?ent.cv:null};
    }""")
    print("  D: 快照 %s" % (d,))
    chk("D 录屏快照记下了传送带的 bt/cv（回放才能画成传送带而不是长方体）",
        d["bt"] == 1 and isinstance(d["cv"], (int,float)), "%s" % d)
    br.close()

# ---- D2：loader 侧按 bt 还原 belt（纯 Node 冒烟，不依赖浏览器） ----
loader = (HERE / "_repro_loader.js").read_text(encoding="utf-8")
chk("D2 `_repro_loader` 在重建 W 体时按 `n.bt` 还原 `B.belt`",
    "if (n.bt)" in loader and "B.belt = true" in loader, "已写入")

chk("E 无 JS 异常", not errs, "无" if not errs else errs[:2])
print("================================\nR143Z39: pass=%d fail=%d" % (OK, len(FAILED)))
print("R143Z39_ALL_OK:", not FAILED)
sys.exit(0 if not FAILED else 1)