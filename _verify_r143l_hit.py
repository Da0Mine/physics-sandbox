# -*- coding: utf-8 -*-
"""_verify_r143l_hit.py —— R143-l ⑥ 守卫：**实心图形内部也能抓握**（含「线优先于内部」的取舍）。

用户逐字（2026-10-16 第六批）：
> 「还有增加需求，由于矩形，圆形，三角形，凹槽和半凹槽是**实心的**，所以现在**抓握其内也能进行抓握**」

被守的产品代码（三处**共享**同一份取舍：`wInSolid` + `wSolidBest`）：
  · `refreshHover()` 的 `hoverW`（悬浮高亮）
  · `cv.pointerdown` 的 `hit`（抓取）
  · `cv.contextmenu` 的 `cmCand`（右键菜单）
规则：① 只有 `rect / circle / tri / trough / tub` 五类；② **线赢内部**；③ 内部之间取**离指针最近**的。

判据（全部**真鼠标** `mouse.move` + `mouse.down`，不直接调产品函数 —— 代理动作 ≠ 用户动作）：
  A 五类**内部深点**（离最近墨线 > 17px ⇒ 在"贴着线"那条命中带 15.65px **之外**，
    所以命中只可能来自"内部"这条新规则）⇒ `hoverW` 命中 ∧ `grab.kind='body'` ∧ `grab.obj` 是同体
  A0 上述前提本身要断言（否则判据会退化成"在量贴线"）
  B 负对照：圆轨(ring) 的**圆心** / 画笔闭合折线(poly) 内部 ⇒ **不命中**（用户没点名这些）
  C 正向对照：六类形状的**墨线中点** ⇒ 必须一直命中（加了内部命中不许丢掉贴线）
  D 「线优先于内部」：小圆**先建**、大矩形**后建**且把圆整个包住 ⇒ 点**圆的墨线**必须命中**圆**
    （没有这条规则时，覆盖式会让数组靠后的矩形抢走它）
  E 同一构型点**圆心**（两个体的内部都命中）⇒ 仍是**圆**（内部候选取"离指针最近"，
    与 `hoverB` 的最近优先同一口径 —— 否则会出现「发光的是矩形、手柄/面板却归圆」）

★负对照（本判据的牙）：`backups/index_20261015_R143k_envfix_2d942763.html`（改前版本）
  ⇒ A 组实测 **5/5 全红**（五类内部点 `hoverW=None`）；B 组本来就是绿的（改前也是"只有线"）。
  ★请**实际跑一遍**这条负对照再引用本套件（A/B 一起才是判据力的证据）。

运行：`python _verify_r143l_hit.py [html]`     末行：`R143L_HIT_ALL_OK: True`
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
VW, VH = 1400, 900
MINGAP = 17.0          # 内部点至少要离最近墨线这么远（> nearInk 命中带 15.65px）

SETUP = r"""()=>{
  try{if(typeof clearAll==='function')clearAll();}catch(e){}
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];try{removeMatterBody(b);}catch(e){}bodies.splice(i,1);}
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  TIME_SCALE=0;
  /* —— 独立 oracle（**不抄产品代码**）：射线法判「点在多边形内」+ 到各边最短距离 ——
     ★签名必须与调用处一致：`inPoly(w,px,py)`。多写两个参数会让 px/py 变 undefined、
     条件恒假、函数恒返回初值 —— 那是「尺子自己骗人」的经典形态（_diag_r143l_solidgrab 踩过）。 */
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
  var SPOTS={rect:[230,180],circle:[560,180],tri:[830,190],tub:[1150,180],
             trough:[230,500],ring:[560,500],pen:[860,500]};
  var out={};
  Object.keys(SPOTS).forEach(function(sh){
    var c=SPOTS[sh],r;
    if(sh==='pen'){                       /* 负对照：手画的**闭合**折线（wshape='poly'） */
      r={pts:[[c[0]-80,c[1]-60],[c[0]+80,c[1]-60],[c[0]+80,c[1]+60],[c[0]-80,c[1]+60]],
         shape:'poly'};
    }else if(sh==='tub'){
      /* tub 必须放大：默认 160×90 的浴缸只剩 ~21px 厚的"肉" ⇒ 挑不出离线 >17px 的内部点 */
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
    var mx=(w[0][0]+w[1][0])/2,my=(w[0][1]+w[1][1])/2;    /* 墨线中点（第 0 段） */
    var bx0=1e9,bx1=-1e9,by0=1e9,by1=-1e9;
    for(var q=0;q<w.length;q++){
      if(w[q][0]<bx0)bx0=w[q][0];if(w[q][0]>bx1)bx1=w[q][0];
      if(w[q][1]<by0)by0=w[q][1];if(w[q][1]>by1)by1=w[q][1];
    }
    var ipx=null,ipy=null,bestD=-1;
    for(var sx=bx0+2;sx<=bx1-2;sx+=3){
      for(var sy=by0+2;sy<=by1-2;sy+=3){
        if(!inPoly(w,sx,sy))continue;
        var dd=distToEdge(w,sx,sy);
        if(dd<17)continue;
        if(dd>bestD){bestD=dd;ipx=sx;ipy=sy;}
      }
    }
    if(sh==='ring'){ipx=B.x;ipy=B.y;}     /* 负对照点固定取**圆心**（"放东西进去"最常点的位置） */
    out[sh]={wshape:B.wshape,closed:!!B.closed,
             ink:[+mx.toFixed(1),+my.toFixed(1)],
             inside:(ipx==null?null:[+ipx.toFixed(1),+ipy.toFixed(1)]),
             insideGap:(ipx==null?null:+distToEdge(w,ipx,ipy).toFixed(2))};
  });
  window.__S=out;
  return out;
}"""

SETUP_E = r"""()=>{
  try{if(typeof clearAll==='function')clearAll();}catch(e){}
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];try{removeMatterBody(b);}catch(e){}bodies.splice(i,1);}
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  TIME_SCALE=0;
  /* ★D/E 组的构型专门给「线赢内部」装上牙齿：小圆**先建**、大矩形**后建**且把圆整个包住
     ⇒ `bodies` 里矩形靠后。点圆的墨线时 `nearInk(圆)` 与 `wInSolid(矩形)` 同时为真：
       有「线赢内部」⇒ 命中圆；没有 ⇒ 覆盖式让靠后的矩形赢。 */
  var r1=shapeDefault('circle',700,400);
  var C=mkBoundary(r1.pts,{shape:'circle',rad:r1.rad,closed:true});
  if(C)C.__id='circle';
  var r2=shapeOutline('rect',560,270,840,530);
  var R=mkBoundary(r2.pts,{shape:'rect',closed:true});
  if(R)R.__id='rect';
  [C,R].forEach(function(B){if(!B)return;B.fixed=true;
    try{if(B.mb)Matter.Body.setStatic(B.mb,true);}catch(e){}});
  if(!C||!R)return {err:'no-overlap'};
  return {order:bodies.filter(function(b){return b.__id;}).map(function(b){return b.__id;}),
          onCircleInk:[+(C.x+C.rad).toFixed(1),+C.y.toFixed(1)],
          inCircleCore:[+C.x.toFixed(1),+C.y.toFixed(1)],
          inRectOnly:[+(R.x+R.hw-20).toFixed(1),+R.y.toFixed(1)]};
}"""

READ = r"""()=>({hw:hoverW?hoverW.__id:null,hb:hoverB?hoverB.__id:null,
                gk:(grab&&grab.kind)?grab.kind:null,
                go:(grab&&grab.obj)?grab.obj.__id:null})"""


def probe_point(pg, pt):
    """真鼠标：移到点 → 读 hoverW/hoverB → 按下 → 读 grab → 抬起。"""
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
    return {"hoverW": hv["hw"], "hoverB": hv["hb"],
            "grab": gv["gk"], "grabObj": gv["go"]}


SOLID = ["rect", "circle", "tri", "tub", "trough"]
OTHER = ["ring", "pen"]


def main():
    with Suite(html=HTML, viewport=(VW, VH)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        st = pg.evaluate(SETUP)
        if "err" in str(st.get("rect", "")):
            s.chk("A0 夹具建立", False, str(st))
            print("R143L_HIT_ALL_OK: False")
            return

        # ---------- A 组 ----------
        gaps = {sh: st[sh].get("insideGap") for sh in SOLID}
        s.chk("A0 前提：五类的「内部点」离最近墨线都 > %.0fpx（在贴线命中带 15.65px 之外）" % MINGAP,
              all(g is not None and g > MINGAP for g in gaps.values()),
              "实测 " + " / ".join("%s=%.1f" % (k, v if v is not None else -1)
                                  for k, v in gaps.items()))
        for sh in SOLID:
            pt = st[sh].get("inside")
            if not pt:
                s.chk("A·%s 内部深点命中" % sh, False, "找不到内部深点（夹具问题）")
                continue
            r = probe_point(pg, pt)
            s.chk("A·%-6s 实心内部深点 %s（离墨线 %.1fpx）⇒ hoverW 命中 ∧ grab=body ∧ obj 同体"
                  % (sh, pt, st[sh]["insideGap"]),
                  r["hoverW"] == sh and r["grab"] == "body" and r["grabObj"] == sh,
                  "hoverW=%s grab=%s/%s" % (r["hoverW"], r["grab"], r["grabObj"]))

        # ---------- B 组（负对照） ----------
        print()
        for sh in OTHER:
            pt = st[sh].get("inside")
            if not pt:
                s.chk("B·%s 不命中" % sh, False, "找不到内部点"); continue
            r = probe_point(pg, pt)
            s.chk("B·%-6s 负对照：内部点 %s（离墨线 %.1fpx）⇒ **不**命中（用户没点名这一类）"
                  % (sh, pt, st[sh]["insideGap"]),
                  r["hoverW"] is None and r["grab"] != "body",
                  "hoverW=%s grab=%s" % (r["hoverW"], r["grab"]))

        # ---------- C 组（正向对照） ----------
        print()
        for sh in SOLID + OTHER:
            pt = st[sh].get("ink")
            r = probe_point(pg, pt)
            s.chk("C·%-6s 墨线中点 %s ⇒ 命中（加了内部命中不许丢掉贴线）"
                  % (sh, pt),
                  r["hoverW"] == sh and r["grab"] == "body",
                  "hoverW=%s grab=%s/%s" % (r["hoverW"], r["grab"], r["grabObj"]))

        # ---------- D / E 组（线优先 + 内部取最近） ----------
        print()
        stE = pg.evaluate(SETUP_E)
        if stE.get("err"):
            s.chk("D0 重叠夹具建立", False, str(stE))
        else:
            s.chk("D0 前提：W 体顺序 = [circle, rect]（矩形**后建**，覆盖式会让它赢）",
                  stE["order"] == ["circle", "rect"], str(stE["order"]))
            print("     圆墨线点 = %s ｜ 圆心 = %s ｜ 只在矩形内部 = %s"
                  % (stE["onCircleInk"], stE["inCircleCore"], stE["inRectOnly"]))
            r = probe_point(pg, stE["onCircleInk"])
            s.chk("D ★线优先于内部：点圆的**墨线**（同时在大矩形内部）⇒ 抓到**圆**而不是矩形",
                  r["hoverW"] == "circle" and r["grabObj"] == "circle",
                  "hoverW=%s hoverB=%s grab=%s" % (r["hoverW"], r["hoverB"], r["grabObj"]))
            r = probe_point(pg, stE["inCircleCore"])
            s.chk("E 圆心（两体内部都命中）⇒ 仍是**圆**（内部候选取离指针最近，与 hoverB 同口径）",
                  r["hoverW"] == "circle" and r["hoverB"] == "circle",
                  "hoverW=%s hoverB=%s（两者必须一致，否则就是「发光 A、面板归 B」）"
                  % (r["hoverW"], r["hoverB"]))
            r = probe_point(pg, stE["inRectOnly"])
            s.chk("E2 只在矩形内部（离矩形墨线 20px）⇒ 命中矩形",
                  r["hoverW"] == "rect" and r["grabObj"] == "rect",
                  "hoverW=%s grab=%s" % (r["hoverW"], r["grabObj"]))

        print()
        s.chk("Z 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
        if s.failed:
            print("  失败断言：%s" % s.failed)
        print("R143L_HIT_ALL_OK: %s" % (not s.failed))


if __name__ == "__main__":
    main()
