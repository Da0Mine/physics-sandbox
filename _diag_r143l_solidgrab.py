# -*- coding: utf-8 -*-
"""诊断（不入册）：实心图形（矩形/圆/三角/凹槽/半凹槽）的**内部**能不能被真鼠标抓到。

用户逐字（2026-10-16，第六批）：「还有增加需求，由于矩形，圆形，三角形，凹槽和半凹槽
是**实心的**，所以现在**抓握其内也能进行抓握**」。

背景：R57 定的交互模型是「只有线才是边界」（`nearInk`）—— 注释原文写得很清楚：
    「一个 300x200 的矩形在内部任意空白处都会亮起、都能抓——和『只有线是边界』自相矛盾」
用户现在改口径：这五类**实心**形状的**内部**也算命中（能高亮 / 能抓 / 能右键）。
圆轨(ring) / 弧(arc) / 画笔折线(poly) **不在名单**里 —— 它们照旧「只有线」。

本探针在**产品里**量，全部走**真鼠标**（mouse.move / mouse.down，不是直接调 nearInk）：

  A 组（正向）实心五类：内部深点按下 ⇒ 期望 hoverW 命中 + grab.kind==='body'
  B 组（负对照）圆轨(ring) 的**圆心** ⇒ 必须**不**命中
      （用户没把它列进实心名单；而且圆轨内部正是「放东西进去」的地方）
  C 组（负对照）画笔手绘的**闭合折线**(wshape='poly') 内部 ⇒ 改前不命中、改后也**必须不**命中
      （用户只点名那五类 ⇒ 不许扩大范围）
  D 组（正向对照）每类的**墨线中点** ⇒ 改前改后都必须命中（加了内部命中不许丢掉贴线）

内部点不是随手取质心：SETUP 里用**独立 oracle**（射线法 + 到边距离，不抄产品代码）在包围盒内
扫出一个「确实在多边形内部、且离任何一条边 > 30px」的点，并把该点到最近墨线的距离打出来 ——
否则「命中」可能是贴线而不是内部，探针就白跑了。

末行：`R143L_SOLIDGRAB_MEASURED: True`
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
VW, VH = 1400, 900

SETUP = r"""()=>{
  try{if(typeof clearAll==='function')clearAll();}catch(e){}
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];try{removeMatterBody(b);}catch(e){}bodies.splice(i,1);}
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  TIME_SCALE=0;
  /* —— 独立 oracle：射线法判「点在多边形内」+ 到各边最短距离 ——
     ★★踩过的坑（**尺子自己骗人**，第一版就是这么白跑的）：签名原本写成
       `function inPoly(w,i,j,px,py)`（多了两个没用的参数），而调用处按 `inPoly(w,sx,sy)`
       传 ⇒ `px/py` 恒为 `undefined` ⇒ `(yk>undefined)!==(ym>undefined)` 恒为 false
       ⇒ 整个循环条件永假 ⇒ **函数恒返回初值 true**。于是 A 组挑出来的「内部点」其实是
       包围盒里的任意点，对三角形/凹槽这种**非矩形**形状会落在多边形外面 ——
       探针于是报「产品没命中」，而**产品是对的**。
       症状辨识：`oracle 判内=True` 但 `产品 wInSolid=False` 且「离墨线」很大（>30px 却在外侧）。 */
  function inPoly(w,px,py){
    var c=false,n=w.length;
    for(var k=0,m=n-1;k<n;m=k++){
      var xk=w[k][0],yk=w[k][1],xm=w[m][0],ym=w[m][1];
      if(((yk>py)!==(ym>py))&&(px<(xm-xk)*(py-yk)/(ym-yk)+xk))c=!c;
    }
    return c;
  }
  function distToEdge(w,px,py){
    var n=w.length,best=1e9;
    for(var k=0;k<n;k++){
      var a=w[k],b=w[(k+1)%n];
      var ex=b[0]-a[0],ey=b[1]-a[1],L2=ex*ex+ey*ey;
      var t=L2>0?((px-a[0])*ex+(py-a[1])*ey)/L2:0;
      if(t<0)t=0;else if(t>1)t=1;
      var dx=px-(a[0]+ex*t),dy=py-(a[1]+ey*t);
      var d=Math.hypot(dx,dy);if(d<best)best=d;
    }
    return best;
  }
  function worldPts(B){
    var c=Math.cos(B.th||0),s=Math.sin(B.th||0),o=[];
    for(var i=0;i<B.pts.length;i++){var p=B.pts[i];
      o.push([B.x+p[0]*c-p[1]*s,B.y+p[0]*s+p[1]*c]);}
    return o;
  }
  /* —— 形状清单：五类实心 + 两个负对照 —— */
  var SPOTS={rect:[230,180],circle:[560,180],tri:[830,190],tub:[1150,180],
             trough:[230,500],ring:[560,500],pen:[860,500]};
  var out={},STORE={};
  Object.keys(SPOTS).forEach(function(sh){
    var c=SPOTS[sh],r;
    if(sh==='pen'){                       /* 负对照：手画的**闭合**折线（wshape='poly'） */
      r={pts:[[c[0]-80,c[1]-60],[c[0]+80,c[1]-60],[c[0]+80,c[1]+60],[c[0]-80,c[1]+60]],
         shape:'poly'};
    }else if(sh==='tub'){
      /* ★tub 必须**放大**才能测：默认 160×90 的浴缸，弧深 68.8px ⇒ 弧底到箱底只剩 ~21px
         「肉」⇒ 挑不出「离任何墨线 > 15.65px（nearInk 命中带）」的内部点，
         那样的「命中」就分不清是内部命中还是贴线命中（第一版就卡在这，报「找不到内部深点」）。 */
      r=shapeOutline('tub',c[0]-180,c[1]-140,c[0]+180,c[1]+140);
    }else if(sh==='trough'){
      r=shapeOutline('trough',c[0]-170,c[1]-120,c[0]+170,c[1]+120);
    }else{
      r=shapeDefault(sh,c[0],c[1]);
    }
    var closed=(r.shape!=='arc')&&!r.open;
    var B=mkBoundary(r.pts,{shape:r.shape,rad:r.rad,closed:closed,notch:r.notch,
                            ell:r.ell,arcs:r.arcs});
    if(!B){out[sh]={err:'no-body'};return;}
    B.__id=sh;
    B.fixed=true;
    try{if(B.mb)Matter.Body.setStatic(B.mb,true);}catch(e){}
    var w=worldPts(B);
    /* 线点 = 第 0 段的中点（必在墨线上） */
    var mx=(w[0][0]+w[1][0])/2,my=(w[0][1]+w[1][1])/2;
    /* 内点 = 独立 oracle 扫出来的「多边形内 + 离边 > 30px」的点 */
    var bx0=1e9,bx1=-1e9,by0=1e9,by1=-1e9;
    for(var q=0;q<w.length;q++){
      if(w[q][0]<bx0)bx0=w[q][0];if(w[q][0]>bx1)bx1=w[q][0];
      if(w[q][1]<by0)by0=w[q][1];if(w[q][1]>by1)by1=w[q][1];
    }
    var ipx=null,ipy=null,ipd=0,bestD=-1;
    /* 阈值 = 「离任何一条边都够远」：必须**大于 `nearInk` 的命中带**（线半宽 2.325 + 11 = 15.65px），
       否则那个点的命中分不清是「实心内部」还是「贴着线」—— 判据就失去判别力了。 */
    var MINGAP=17;
    for(var sx=bx0+2;sx<=bx1-2;sx+=3){
      for(var sy=by0+2;sy<=by1-2;sy+=3){
        if(!inPoly(w,sx,sy))continue;
        var dd=distToEdge(w,sx,sy);
        if(dd<MINGAP)continue;
        if(dd>bestD){bestD=dd;ipx=sx;ipy=sy;}
      }
    }
    /* ring 的负对照点**固定取圆心**（不是"最深的内部点"）：那里离墨线正好一个半径，
       是「圆轨内部放东西」这个用法最常被点到的位置。 */
    if(sh==='ring'){ipx=B.x;ipy=B.y;}
    STORE[sh]={B:B,ink:[mx,my],inside:[ipx,ipy]};
    out[sh]={wshape:B.wshape,closed:!!B.closed,hw:+(B.hw||0).toFixed(1),
             hh:+(B.hh||0).toFixed(1),rad:B.rad==null?null:+B.rad.toFixed(1),
             ink:[+mx.toFixed(1),+my.toFixed(1)],
             inside:(ipx==null?null:[+ipx.toFixed(1),+ipy.toFixed(1)]),
             insideGap:(ipx==null?null:+distToEdge(w,ipx,ipy).toFixed(2)),
             /* ★诊断用：直接调产品的 `wInSolid`，与探针自己的 oracle 对账（找「为什么没命中」） */
             inSolid:(ipx==null?null:(function(){
               try{return wInSolid(B,ipx,ipy);}catch(e){return 'ERR:'+e.message;}})()),
             oracleIn:(ipx==null?null:inPoly(w,ipx,ipy)),
             npts:B.pts.length,th:+(B.th||0).toFixed(4),
             bx:+B.x.toFixed(2),by:+B.y.toFixed(2)};
  });
  for(var k in STORE)bodies.indexOf(STORE[k].B)>=0&&(STORE[k].B.__store=STORE[k]);
  window.__S=STORE;
  return out;
}"""

SETUP_E = r"""()=>{
  try{if(typeof clearAll==='function')clearAll();}catch(e){}
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];try{removeMatterBody(b);}catch(e){}bodies.splice(i,1);}
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  TIME_SCALE=0;
  /* ★★E 组的构型是**为了给「线赢内部」这条取舍装上牙齿**：
     先建小圆、后建大矩形，且矩形把圆**整个包住** ⇒ `bodies` 里矩形靠后。
     点圆的**墨线**时：`nearInk(圆)` 为真、`wInSolid(矩形)` 也为真。
       · 有「线赢内部」⇒ 命中圆（正确）；
       · 没有 ⇒ 覆盖式让**靠后**的矩形赢（错，且用户会看到「圆明明亮着却拖走外框」）。
     所以这条判据的判别力来自「内部命中的那个排在后面」。 */
  var r1=shapeDefault('circle',700,400);
  var C=mkBoundary(r1.pts,{shape:'circle',rad:r1.rad,closed:true});
  if(C)C.__id='circle';
  var r2=shapeOutline('rect',560,270,840,530);
  var R=mkBoundary(r2.pts,{shape:'rect',closed:true});
  if(R)R.__id='rect';
  [C,R].forEach(function(B){if(!B)return;B.fixed=true;
    try{if(B.mb)Matter.Body.setStatic(B.mb,true);}catch(e){}});
  window.__E={C:C,R:R};
  return {order:bodies.filter(function(b){return b.__id;}).map(function(b){return b.__id;}),
          cAt:[+C.x.toFixed(1),+C.y.toFixed(1)],cRad:+C.rad.toFixed(1),
          rBox:[+R.x.toFixed(1),+R.y.toFixed(1),+R.hw.toFixed(1),+R.hh.toFixed(1)],
          onCircleInk:[+(C.x+C.rad).toFixed(1),+C.y.toFixed(1)],
          inCircleCore:[+C.x.toFixed(1),+C.y.toFixed(1)],
          inRectOnly:[+(R.x+R.hw-20).toFixed(1),+R.y.toFixed(1)]};
}"""

READ = r"""()=>({hw:hoverW?hoverW.__id:null,hb:hoverB?hoverB.__id:null,
                gk:(grab&&grab.kind)?grab.kind:null,
                go:(grab&&grab.obj)?grab.obj.__id:null})"""


def probe_point(pg, pt, label):
    """真鼠标：移到点 → 读 hoverW/hoverB；按下 → 读 grab；抬起。"""
    pg.mouse.move(pt[0], pt[1])
    pg.wait_for_timeout(70)
    pg.mouse.move(pt[0] + 0.7, pt[1])          # 再挪 0.7px：确保 pointermove 真的发过
    pg.wait_for_timeout(70)
    hv = pg.evaluate(READ)
    pg.mouse.down()
    pg.wait_for_timeout(60)
    gv = pg.evaluate(READ)
    pg.mouse.up()
    pg.wait_for_timeout(60)
    return {"label": label, "pt": [round(pt[0], 1), round(pt[1], 1)],
            "hoverW": hv["hw"], "hoverB": hv["hb"],
            "grab": gv["gk"], "grabObj": gv["go"]}


def main():
    with Suite(html=HTML, viewport=(VW, VH)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        st = pg.evaluate(SETUP)
        print("  形状清单（质心/尺寸）：")
        for sh, v in st.items():
            print("    %-7s wshape=%-7s closed=%-5s hw/hh=%s/%s rad=%s  npts=%s th=%s "
                  "中心=(%s,%s)"
                  % (sh, v.get("wshape"), v.get("closed"), v.get("hw"),
                     v.get("hh"), v.get("rad"), v.get("npts"), v.get("th"),
                     v.get("bx"), v.get("by")))
            print("            oracle 判内=%s   产品 wInSolid=%s   内点=%s"
                  % (v.get("oracleIn"), v.get("inSolid"), v.get("inside")))
        names = ["rect", "circle", "tri", "tub", "trough"]     # A 组：实心五类
        negs = ["ring", "pen"]                                  # B/C 组：负对照
        print("")
        print("  ── A 组：实心五类的**内部深点**（期望改后命中）──")
        for sh in names:
            v = st[sh]
            if not v.get("inside"):
                print("    %-7s 找不到内部深点（形状太小？）" % sh); continue
            r = probe_point(pg, v["inside"], sh)
            print("    %-7s 内点=%s 离墨线=%.2fpx  hoverW=%-7s hoverB=%-7s "
                  "grab=%-5s obj=%s"
                  % (sh, r["pt"], v["insideGap"], r["hoverW"], r["hoverB"],
                     r["grab"], r["grabObj"]))
        print("")
        print("  ── B/C 组：负对照（必须**不**命中）──")
        for sh in negs:
            v = st[sh]
            if not v.get("inside"):
                print("    %-7s 找不到内部点" % sh); continue
            r = probe_point(pg, v["inside"], sh)
            print("    %-7s 内点=%s 离墨线=%.2fpx  hoverW=%-7s hoverB=%-7s "
                  "grab=%-5s obj=%s"
                  % (sh, r["pt"], v["insideGap"], r["hoverW"], r["hoverB"],
                     r["grab"], r["grabObj"]))
        print("")
        print("  ── D 组：墨线中点（必须**一直**命中）──")
        for sh in names + negs:
            v = st[sh]
            r = probe_point(pg, v["ink"], sh)
            print("    %-7s 线点=%s  hoverW=%-7s hoverB=%-7s grab=%-5s obj=%s"
                  % (sh, r["pt"], r["hoverW"], r["hoverB"], r["grab"],
                     r["grabObj"]))
        print("")
        print("  ── E 组：**线优先于内部**（小圆先建、大矩形后建把圆整个包住）──")
        stE = pg.evaluate(SETUP_E)
        print("      bodies 顺序（W 体）= %s ｜ 圆(%.1f,%.1f) r=%.1f ｜ 矩形中心(%.1f,%.1f) 半宽/半高=%.1f/%.1f"
              % (stE["order"], stE["cAt"][0], stE["cAt"][1], stE["cRad"],
                 stE["rBox"][0], stE["rBox"][1], stE["rBox"][2], stE["rBox"][3]))
        for key, note, want in [
                ("onCircleInk", "圆的墨线（**同时**在大矩形内部）", "circle"),
                ("inCircleCore", "圆心（两个体的内部都命中）", "—"),
                ("inRectOnly", "只在矩形内部（离矩形墨线 20px）", "rect")]:
            pt = stE[key]
            rr = probe_point(pg, pt, key)
            ok = "" if want == "—" else ("  ⇒ %s" % ("OK" if rr["hoverW"] == want else
                                                     "★期望 %s" % want))
            print("     %-13s 点=%s  hoverW=%-7s hoverB=%-7s grab=%s%s   （%s）"
                  % (key, rr["pt"], rr["hoverW"], rr["hoverB"], rr["grab"], ok, note))
        print("")
        print("页内异常：", s.pageerrors[:3])
        print("R143L_SOLIDGRAB_MEASURED: True")


if __name__ == "__main__":
    main()
