# -*- coding: utf-8 -*-
"""_verify_r143n_ui.py —— R143-n ①② 守卫：三角「任意一个角到 90° 都吸附」+ 弧心标记简化成一个点。

用户逐字（2026-10-16 第八批）：
  ①「你这个拖角 90° 吸附是有的，但是我的要求是**三个角，任意一个角到达 90 度都要这个效果**，
     而不仅仅只是那一个角」
  ②「那个弧拖半径时的那个**圆心也太难看了，就搞一个点就行了**」

★★① 的语义变更（**这是本轮唯一一处"规格变更"，不是 bug 修复**）：
   改前 `wSnapTri90(B,i)` 只吸**被拖顶点 i 自己的那个角**（Thales：把 P_i 投影到
   「以对边为直径的圆」上）。用户要的是：**i 在动，但到 90° 的是别的角 j** 时也要吸。
   几何：角 j = 90° ⟺ (P_other − P_j)·(P_i − P_j) = 0（other = `3-i-j`）
     ⇒ P_i 必须落在「过 P_j、且垂直于 (P_other − P_j)」的那条**直线**上。
   新增 `wTri90ProjLine(B,i,j)`（直线投影）+ `wTri90Pick(B,i,win)`（在三个角里挑偏差最小、
   且在窗内的；并列时优先 `j===i`）。
   ★★`_tri90` 的语义随之从「**被拖的那个顶点**」改成「**哪个角是直角**」，可以 ≠ 被拖顶点。
     ⇒ 渲染块的 `hard9` 读 `B._tri90`；`soft9`（预热档）**仍按被拖顶点自己的角**。

判据（真鼠标 + 确定性几何，两条独立来源）：
  U 组（几何，确定性；**改前直接红**：`wTri90Pick is not defined`）：
     对 (被拖顶点 i, 目标角 j) 的 **6 个** i≠j 组合，解析地摆一个「角 j ≈ 90°−δ」的三角形，
     调 `wTri90Pick(B,i,win)` ⇒ 必须**选中 j**；再调对应吸附函数 ⇒ **角 j 必须精确 90.000**。
  E 组（真鼠标；**改前红**：`_tri90` 永远 == 被拖顶点）：
     拖顶点 0/1/2 扫过一段，逐帧记 `_tri90` 与该角角度 ⇒ 至少两支出现
     **`_tri90 != 被拖顶点` 且那个角 == 90.000000°** 的帧。
  D 组（②）：拖弧半径手柄，量「**扣掉半径虚线方向后**、环带 6~13px 内的红像素数」：
     圆点 r=3.6 ⇒ **0**；旧画法（圆环 r=4.5 + 十字臂到 9px）⇒ 非 0（实测改前 **151**）。
  Z 全程无 JS 异常

★负对照：`backups/index_20261016_R143n_fa910677_pre.html`
  ⇒ U / E / D 三组全红（U 组是 `typeof` 兜底后的 FAIL，**不崩**）。

运行：`python _verify_r143n_ui.py [html]`   末行：`R143N_UI_ALL_OK: True`
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
OUT = os.path.dirname(os.path.abspath(__file__))
VW, VH = 1400, 900

SETUP_TRI = r"""()=>{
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
  /* ★★R143-n：`wTri90Pick`/`wTri90ProjLine` 是**本轮新加的** ⇒ 必须 `typeof` 兜底
     （负对照要"跑完并报红"，不许 ReferenceError 崩掉）。 */
  return {ok:true,pick:(typeof wTri90Pick==='function'),
          proj:(typeof wTri90ProjLine==='function'),
          angles:wTriAngles(B)};
}"""

UNIT = r"""([i,j,win])=>{
  /* ★夹具构造（解析式；第一版乱摆 pts 造出退化三角形 [0,60,60] ⇒ 全假红，已作废）：
     角 j 是 90° ⟺ (P_other − P_j)·(P_i − P_j) = 0，other = 3−i−j。
     ⇒ 取 P_j=(0,0)、P_other=(L,0)、P_i 沿「与 +x 成 90°−δ」方向 ⇒ 角 j 恰为 90°−δ。 */
  var B=window.__T;
  var out={err:null};
  try{
    if(i===j){out.err='i===j 不由本组覆盖（走 Thales 圆，见 _verify_r143m_trisnap.py）';return out;}
    if(typeof wTri90Pick!=='function'||typeof wTri90ProjLine!=='function'){
      out.err='产品里没有 wTri90Pick / wTri90ProjLine（改前版本就该走到这里）';return out;}
    var L=170,delta=(win>6?4:2)*Math.PI/180.0;
    var other=3-i-j;                          /* 0+1+2=3 */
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

# ★② 的量法（第三版，前两版都栽在量法上，留档）：
#   ① 直接数窗内红像素**最大半径** ⇒ 被「半径虚线」污染（22.63px 全是线，不是标记）；
#   ② 拦 `CanvasRenderingContext2D.prototype.arc/lineTo/moveTo` ⇒ 探针里录到 0 条（原因未查清）。
#   口径：数**环带 6~13px** 里、且**不在半径虚线方向 ±25° 内**的红像素。
#     圆点 r=3.6 ⇒ 环带里一个都没有 = 0；旧画法（环 r=4.5 + 十字臂到 9px）⇒ 臂落在 6~9 ⇒ n>0。
ANN = r"""([cx,cy,dashAng])=>{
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


def main():
    with Suite(html=HTML, viewport=(VW, VH)) as s:
        pg = s.page
        # ══ U 组：三个角的吸附几何（确定性） ══
        print("═══ U 组：拖任一顶点时，三个角的 90° 吸附（确定性几何） ═══")
        pg.goto(s.url)
        pg.wait_for_timeout(800)
        st = pg.evaluate(SETUP_TRI)
        print("  夹具：%s" % {k: st.get(k) for k in ("ok", "pick", "proj", "angles")})
        okU, badU, skipU = 0, [], 0
        for i in range(3):
            for j in range(3):
                if i == j:
                    continue                      # i==j 那一支由 Thales 圆覆盖（_verify_r143m_trisnap.py 管它）
                r = pg.evaluate(UNIT, [i, j, 12.0])
                if r.get("err"):
                    skipU += 1
                good = (r.get("pickGot") == j and r.get("after")
                        and r["after"][j] is not None and abs(r["after"][j] - 90) < 0.02)
                if good:
                    okU += 1
                else:
                    badU.append((i, j, r))
                print("   拖 v%d 吸**角 v%d**：pick=%s dev=%s ｜ 角前 %s → 角后 %s  %s"
                      % (i, j, r.get("pickGot"), r.get("pickDev"),
                         r.get("before"), r.get("after"), "OK" if good else "**FAIL**"))
        s.chk("U ★拖任一顶点时，**另外两个角**的 90° 吸附都能生效（6/6 组合，i≠j）",
              len(badU) == 0 and skipU == 0,
              "失败 %d 组（其中缺符号 %d 组）：%s" % (len(badU), skipU, badU[:2]))

        # ══ E 组：真鼠标 —— 扫出「吸到了别的角」 ══
        print("")
        print("═══ E 组：真鼠标拖顶点，看有没有吸到**别的角** ═══")
        nOther, nExact = 0, 0
        for qi in (0, 1, 2):
            pg.evaluate(SETUP_TRI)
            hs = pg.evaluate("()=>{var B=window.__T,o=[];for(var i=0;i<3;i++){"
                             "var w=wWorldOf(B,B.pts[i][0],B.pts[i][1]);o.push([w.x,w.y]);}return o;}")
            sx, sy = hs[qi]
            m1, m2 = hs[(qi + 1) % 3], hs[(qi + 2) % 3]
            ux, uy = (m1[0] + m2[0]) / 2.0 - sx, (m1[1] + m2[1]) / 2.0 - sy
            L = math.hypot(ux, uy) or 1
            ux, uy = ux / L, uy / L
            pg.mouse.move(1200, 780)
            pg.wait_for_timeout(120)
            pg.mouse.move(sx, sy)
            pg.wait_for_timeout(80)
            pg.mouse.down()
            pg.wait_for_timeout(60)
            found = []
            for k in range(1, 27):
                # 朝「对边中点」拖（自己的角变大、会扫过 90°），同时另外两个角在变小
                pg.mouse.move(sx + ux * 6 * k, sy + uy * 6 * k)
                pg.wait_for_timeout(22)
                rr = pg.evaluate("()=>{var B=window.__T,a=wTriAngles(B);"
                                 "return {t90:(B._tri90==null?null:(B._tri90|0)),a:a};}")
                if rr["t90"] is not None and rr["t90"] != qi:
                    found.append((k, rr["t90"], rr["a"][rr["t90"]]))
            pg.mouse.up()
            pg.wait_for_timeout(80)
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
              nOther >= 2 and nExact >= 2,
              "吸到别的角 %d 支 / 其中精确 90° 的 %d 支" % (nOther, nExact))

        # ══ D 组：弧心标记简化成一个点 ══
        print("")
        print("═══ D 组：弧心标记（拖半径手柄时）═══")
        pg.goto(s.url)
        pg.wait_for_timeout(800)
        sa = pg.evaluate(SETUP_ARC)
        if sa.get("err"):
            s.chk("D ★圆心只剩一个点", False, sa["err"])
        else:
            ell = sa["ell"]
            cx = sa["c"][0] + ell["lcx"]
            cy = sa["c"][1] + ell["lcy"]
            am = (ell["a0"] + ell["a1"]) / 2.0
            mx = sa["c"][0] + ell["lcx"] + math.cos(am) * ell["rx"]
            my = sa["c"][1] + ell["lcy"] + math.sin(am) * ell["ry"]
            print("  弧心=(%.1f,%.1f) 弧中点=(%.1f,%.1f)" % (cx, cy, mx, my))
            dashAng = math.atan2(my - cy, mx - cx)
            pg.mouse.move(mx, my)
            pg.wait_for_timeout(120)
            pg.mouse.down()
            pg.wait_for_timeout(120)
            ux, uy = mx - cx, my - cy
            L = math.hypot(ux, uy) or 1
            ux, uy = ux / L, uy / L
            for k in range(1, 7):
                pg.mouse.move(mx + ux * 5 * k, my + uy * 5 * k)
                pg.wait_for_timeout(30)
            pg.wait_for_timeout(160)
            st2 = pg.evaluate("()=>({gk:(grab&&grab.kind)||null,ge:(grab&&grab.edge)||null})")
            nn = pg.evaluate(ANN, [cx, cy, dashAng])
            pg.screenshot(path=os.path.join(OUT, "_shot_r143n_arcdot.png"))
            pg.mouse.up()
            pg.wait_for_timeout(80)
            print("  拖动中：grab=%s/%s ｜ 扣掉虚线方向后、环带 6~13px 内的红像素 n=%d"
                  % (st2["gk"], st2["ge"], nn))
            s.chk("D ★圆心只剩**一个点**（6~13px 环带、扣掉虚线方向后红像素 = 0；"
                  "旧「圆环 + 十字臂」≈9px 会非零，改前实测 151）",
                  nn == 0, "n=%d（非 0 ⇒ 弧心还有额外的线/环）" % nn)

        print("")
        s.chk("Z 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
        if s.failed:
            print("  失败断言：%s" % s.failed)
        print("R143N_UI_ALL_OK: %s" % (not s.failed))


if __name__ == "__main__":
    main()
