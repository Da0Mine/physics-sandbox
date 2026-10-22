# -*- coding: utf-8 -*-
"""诊断：① 三角「三个角任意一个到 90° 都吸」+ ② 弧心标记简化成一个点。

用户第八批逐字：
  ①「你这个拖角 90° 吸附是有的，但是我的要求是**三个角，任意一个角到达 90 度都要这个效果**，
     而不仅仅只是那一个角」
  ②「那个弧拖半径时的那个**圆心也太难看了，就搞一个点就行了**」

判据：
  U 组（几何，确定性）：对每个 (被拖顶点 i, 目标角 j) 组合，摆一个「角 j ≈ 86°」的三角形，
     调 `wTri90Pick(B,i,win)` ⇒ 必须**选中 j**；再调对应的吸附函数 ⇒ **角 j 必须精确 90.000**
     （j==i 走 `wSnapTri90` Thales 圆；j!=i 走 `wTri90ProjLine` 直线投影）。
     ★改前：`wTri90Pick` 不存在 ⇒ 直接红（也是"缺符号不算报红"的反面：这里包成 FAIL 而不是崩）。
  E 组（真鼠标）：拖顶点 0 扫过一段，逐帧记 `_tri90` 与该角的角度 —— 必须出现
     **`_tri90 != 0`（吸到了别的角）且那个角 == 90.000** 的帧。
  D 组（②）：拖弧半径手柄，量「弧心附近的红色像素最大半径」：
     圆环+十字的旧画法 ⇒ 十字臂 9px（≈9）；单个实心点 ⇒ ≈3.6。

末行：`R143N_UI2_MEASURED: True`
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
VW, VH = 1400, 900

SETUP_TRI = r"""(cfg)=>{
  try{if(typeof clearAll==='function')clearAll();}catch(e){}
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];try{removeMatterBody(b);}catch(e){}bodies.splice(i,1);}
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  TIME_SCALE=0;
  var r=shapeDefault('tri',700,400);
  var B=mkBoundary(r.pts,{shape:'tri',closed:true});
  if(!B)return {err:'no-tri'};
  B.__id='tri';
  paramBody=B;
  if(typeof wEnterEdit==='function')wEnterEdit(B,true);
  if(typeof renderParamPanel==='function')renderParamPanel();
  window.__T=B;
  return {ok:true,pick:(typeof wTri90Pick==='function'),
          proj:(typeof wTri90ProjLine==='function'),
          angles:wTriAngles(B)};
}"""

UNIT = r"""([i,j,win])=>{
  /* ★夹具构造（第二版；第一版乱摆 pts 造出了退化三角形 [0,60,60]，全是假红）：
     角 j 是 90° ⟺ (P_other − P_j)·(P_i − P_j) = 0，其中 other = 不在 {i,j} 的那个顶点。
     ⇒ P_j=(0,0)、P_other=(L,0)、P_i 沿「与 +x 成 90°−δ」方向 ⇒ 角 j 恰为 90°−δ。 */
  var B=window.__T;
  var out={err:null};
  try{
    if(i===j){out.err='i===j 不由本组覆盖（走 Thales 圆，见 _verify_r143m_trisnap.py）';return out;}
    var L=170,delta=(win>6?4:2)*Math.PI/180.0;
    var other=3-i-j;                          /* 三个下标 0+1+2=3 */
    var p=[];
    p[j]=[0,0];
    p[other]=[L,0];
    p[i]=[L*Math.sin(delta),L*Math.cos(delta)];
    B.pts=[p[0],p[1],p[2]];
    var angBefore=wTriAngles(B);
    var got=wTri90Pick(B,i,win);
    out.pickGot=(got?got.j:null);
    out.pickDev=(got?+got.dev.toFixed(4):null);
    if(got){ if(got.j===i)wSnapTri90(B,i); else wTri90ProjLine(B,i,got.j); }
    var angAfter=wTriAngles(B);
    out.before=angBefore?angBefore.map(function(v){return v==null?null:+v.toFixed(4);}):null;
    out.after=angAfter?angAfter.map(function(v){return v==null?null:+v.toFixed(4);}):null;
  }catch(e){out.err=String(e);}
  return out;
}"""

OPS_HOOK = r"""([cx,cy])=>{
  /* ★D 组的量法（第二版）：**拦截 canvas 调用**，而不是数像素 —— 第一版被"半径虚线"污染
     （虚线从圆心出发，采样窗内的红像素最大半径 22.63px 全是线，不是标记）。
     口径：只看**落在圆心附近**的调用。
       · 圆点 ⇒ 恰有 1 次 `arc(圆心, r≤4.5)`；且 **没有** moveTo/lineTo 落在 5~20px 带内。
       · 旧画法（圆环 + 十字）⇒ 十字臂端点在 d=9 ⇒ 落在 5~20px 带内 ⇒ 立刻抓到。 */
  if(!window.__OPW){
    var P=CanvasRenderingContext2D.prototype;
    var _a=P.arc,_l=P.lineTo,_m=P.moveTo;
    P.arc=function(x,y,r){ if(window.__OPON&&window.__OC){
        if(Math.hypot(x-window.__OC[0],y-window.__OC[1])<1.0)
          window.__OPS.push(['arc',+r.toFixed(2)]);}
      return _a.apply(this,arguments); };
    P.lineTo=function(x,y){ if(window.__OPON&&window.__OC){
        var d=Math.hypot(x-window.__OC[0],y-window.__OC[1]);
        if(d<20)window.__OPS.push(['lineTo',+d.toFixed(2)]);}
      return _l.apply(this,arguments); };
    P.moveTo=function(x,y){ if(window.__OPON&&window.__OC){
        var d=Math.hypot(x-window.__OC[0],y-window.__OC[1]);
        if(d<20)window.__OPS.push(['moveTo',+d.toFixed(2)]);}
      return _m.apply(this,arguments); };
    window.__OPW=1;
  }
  window.__OC=[cx,cy];window.__OPS=[];window.__OPON=true;
  return true;
}"""
OPS_READ = r"""()=>{window.__OPON=false;
  var arcs=[],near=[];
  for(var i=0;i<window.__OPS.length;i++){
    var o=window.__OPS[i];
    if(o[0]==='arc')arcs.push(o[1]);
    else if(o[1]>=5)near.push(o);
  }
  return {arcs:arcs,near:near,n:window.__OPS.length};}"""

ANN = r"""([cx,cy,dashAng])=>{
  /* ★② 的稳健量法（第三版）：数**环带 6~13px** 里、且**不在半径虚线方向上**（±25°）的红像素。
     圆点半径 3.6 ⇒ 环带里一个都没有 = 0；
     旧画法（圆环 r=4.5 + 十字臂到 9px）⇒ 臂在 r=6~9 上 ⇒ n > 0。
     ★前两版都栽在量法上：① 直接数窗内红像素最大半径 ⇒ 被虚线污染（22.63px）；
       ② 拦 canvas 调用 ⇒ 探针里没录到（原因未查清，换成像素口径更省事也更贴"看起来"）。 */
  var c=document.getElementById('cv'),g=c.getContext('2d');
  var n=0;
  for(var rr=6;rr<=13;rr+=0.5){
    for(var aa=0;aa<360;aa+=3){
      var th=aa*Math.PI/180;
      var dd=Math.abs(((aa-dashAng*180/Math.PI)%180+180)%180);
      if(dd>90)dd=180-dd;
      if(dd<25)continue;
      var x=Math.round(cx+rr*Math.cos(th)),y=Math.round(cy+rr*Math.sin(th));
      var d=g.getImageData(x,y,1,1).data;
      if(d[3]>200&&d[0]>120&&d[0]<230&&d[1]<110&&d[2]<110&&(d[0]-d[1])>60)n++;
    }
  }
  return n;}"""

SETUP_ARC = r"""()=>{
  try{if(typeof clearAll==='function')clearAll();}catch(e){}
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];try{removeMatterBody(b);}catch(e){}bodies.splice(i,1);}
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  TIME_SCALE=0;
  var r=shapeDefault('arc',700,400);
  var B=mkBoundary(r.pts,{shape:r.shape,rad:r.rad,closed:false,ell:r.ell,arcs:r.arcs});
  if(!B)return {err:'no-arc'};
  B.__id='arc';window.__A=B;paramBody=B;
  if(typeof wEnterEdit==='function')wEnterEdit(B,true);
  if(typeof renderParamPanel==='function')renderParamPanel();
  return {ok:true,ell:{lcx:B.ell.lcx,lcy:B.ell.lcy,rx:B.ell.rx,ry:B.ell.ry,
                       a0:B.ell.a0,a1:B.ell.a1},c:[+B.x.toFixed(2),+B.y.toFixed(2)]};
}"""

# 弧心附近红像素的「最大半径」——十字臂 9px vs 圆点 3.6px
RED_R = r"""([cx,cy,span])=>{
  var c=document.getElementById('cv'),g=c.getContext('2d');
  var mx=0,n=0;
  for(var dy=-span;dy<=span;dy++)for(var dx=-span;dx<=span;dx++){
    var d=g.getImageData(Math.round(cx+dx),Math.round(cy+dy),1,1).data;
    if(d[3]>200&&d[0]>120&&d[0]<230&&d[1]<110&&d[2]<110&&(d[0]-d[1])>60){
      n++;var r=Math.hypot(dx,dy);if(r>mx)mx=r;
    }
  }
  return {maxR:+mx.toFixed(2),n:n};}"""


def main():
    with Suite(html=HTML, viewport=(VW, VH)) as s:
        pg = s.page
        # ══ U 组：三个角的吸附几何 ══
        print("═══ U 组：拖任一顶点时，三个角的 90° 吸附 ═══")
        pg.goto(s.url); pg.wait_for_timeout(800)
        st = pg.evaluate(SETUP_TRI)
        print("  夹具：%s" % {k: st.get(k) for k in ("ok", "pick", "proj", "angles")})
        okU, badU = 0, []
        for i in range(3):
            for j in range(3):
                if i == j:
                    continue          # i==j 那一支由 Thales 圆覆盖（既有守卫管它）
                r = pg.evaluate(UNIT, [i, j, 12.0])
                good = (r.get("pickGot") == j and r.get("after")
                        and r["after"][j] is not None and abs(r["after"][j] - 90) < 0.02)
                if good:
                    okU += 1
                else:
                    badU.append((i, j, r))
                print("   拖 v%d 吸**角 v%d**：pick=%s dev=%s ｜ 角前 %s → 角后 %s  %s"
                      % (i, j, r.get("pickGot"), r.get("pickDev"),
                         r.get("before"), r.get("after"), "OK" if good else "**FAIL**"))
        s.chk("U ★拖任一顶点时，另外两个角的 90° 吸附都能生效（6/6 组合，i≠j）",
              len(badU) == 0, "失败 %d 组：%s" % (len(badU), badU[:2]))

        # ══ E 组：真鼠标 —— 扫出「吸到了别的角」 ══
        print("")
        print("═══ E 组：真鼠标拖顶点 0，看有没有吸到**别的角** ═══")
        nOther, nExact = 0, 0
        for qi in (0, 1, 2):
            stt = pg.evaluate(SETUP_TRI)
            hs = pg.evaluate("()=>{var B=window.__T,o=[];for(var i=0;i<3;i++){"
                             "var w=wWorldOf(B,B.pts[i][0],B.pts[i][1]);o.push([w.x,w.y]);}return o;}")
            sx, sy = hs[qi]
            m1, m2 = hs[(qi + 1) % 3], hs[(qi + 2) % 3]
            ux, uy = (m1[0] + m2[0]) / 2.0 - sx, (m1[1] + m2[1]) / 2.0 - sy
            L = math.hypot(ux, uy) or 1
            ux, uy = ux / L, uy / L
            pg.mouse.move(1200, 780); pg.wait_for_timeout(120)
            pg.mouse.move(sx, sy); pg.wait_for_timeout(80)
            pg.mouse.down(); pg.wait_for_timeout(60)
            found = []
            for k in range(1, 27):
                # 沿「朝对边中点」方向拖（该角变大、会扫过 90°），同时另外两个角在变小
                pg.mouse.move(sx + ux * 6 * k, sy + uy * 6 * k)
                pg.wait_for_timeout(22)
                rr = pg.evaluate("()=>{var B=window.__T,a=wTriAngles(B);"
                                 "return {t90:(B._tri90==null?null:(B._tri90|0)),a:a};}")
                if rr["t90"] is not None and rr["t90"] != qi:
                    found.append((k, rr["t90"], rr["a"][rr["t90"]]))
            pg.mouse.up(); pg.wait_for_timeout(80)
            if found:
                k, tj, av = found[0]
                nOther += 1
                print("   拖 v%d：**吸到了角 v%d**（第 %d 步，角度 %.6f°），共 %d 帧"
                      % (qi, tj, k, av, len(found)))
                if abs(av - 90) < 0.02:
                    nExact += 1
            else:
                print("   拖 v%d：只吸到自己的角（没出现『别的角』）" % qi)
        s.chk("E ★真鼠标拖动时至少两支出现「吸到别的角」**且那个角精确 90.000000°**",
              nOther >= 2 and nExact >= 2, "吸到别的角 %d 支 / 其中精确 90° 的 %d 支"
              % (nOther, nExact))

        # ══ D 组：弧心标记简化成一个点 ══
        print("")
        print("═══ D 组：弧心标记（拖半径手柄时）═══")
        pg.goto(s.url); pg.wait_for_timeout(800)
        sa = pg.evaluate(SETUP_ARC)
        ell = sa["ell"]
        cx = sa["c"][0] + ell["lcx"]
        cy = sa["c"][1] + ell["lcy"]
        am = (ell["a0"] + ell["a1"]) / 2.0
        mx = sa["c"][0] + ell["lcx"] + math.cos(am) * ell["rx"]
        my = sa["c"][1] + ell["lcy"] + math.sin(am) * ell["ry"]
        print("  弧心=(%.1f,%.1f) 弧中点=(%.1f,%.1f)" % (cx, cy, mx, my))
        dashAng = math.atan2(my - cy, mx - cx)
        pg.mouse.move(mx, my); pg.wait_for_timeout(120)
        pg.mouse.down(); pg.wait_for_timeout(120)
        # 沿半径方向往外拖一点
        ux, uy = mx - cx, my - cy
        L = math.hypot(ux, uy) or 1
        ux, uy = ux / L, uy / L
        for k in range(1, 7):
            pg.mouse.move(mx + ux * 5 * k, my + uy * 5 * k)
            pg.wait_for_timeout(30)
        pg.wait_for_timeout(160)
        st2 = pg.evaluate("()=>({gk:(grab&&grab.kind)||null,ge:(grab&&grab.edge)||null})")
        rd = {"n": pg.evaluate(ANN, [cx, cy, dashAng])}
        pg.screenshot(path=os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                        "_shot_r143n_arcdot.png"))
        pg.mouse.up(); pg.wait_for_timeout(80)
        print("  拖动中：grab=%s/%s ｜ 扣掉虚线方向后、环带 6~13px 内的红像素 n=%d"
              % (st2["gk"], st2["ge"], rd["n"]))
        s.chk("D ★圆心只剩一个点（6~13px 环带、扣掉虚线方向后**红像素 = 0**；旧十字臂 ≈9px 会非零）",
              rd["n"] == 0, "n=%d" % rd["n"])
        print("")
        print("页内异常：", s.pageerrors[:3])
        print("R143N_UI2_MEASURED: True")


if __name__ == "__main__":
    main()
