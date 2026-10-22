# -*- coding: utf-8 -*-
"""_diag_r323_snap.py —— 铰链/弹簧对角点的吸附**准不准**（解析对照）。

用户（2026-10-02）：「那个铰链对这个角的吸附好像并没有准确吸附在角上，而是有点偏移…
  你可以画一个小三角形，就像那个跷跷板的那么大，然后再模拟吸附功能测试」

判据（全部解析量，不需要物理步进）：
  S1 三角形建出来之后，`hostCornerSnapPoint` 在**真实角点附近**探针 ⇒ 返回点与真实角点距离 ≤ 0.5px
  S2 旋转 30°/60° 之后同样成立（旋转口径写错只会在非零角暴露）
  S3 `snapPickCandidate` 对**铰链**（kind S + hinge）在角附近 ⇒ 候选点就是角点（≤0.5px）
  S4 负对照：探针离角超过 CORNER_ZONE ⇒ 必须返回 null（否则"到处都吸"）
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

OK, F = [], []


def chk(name, cond, info=""):
    print(("  OK   " if cond else "  FAIL ") + name + (("  " + info) if info else ""))
    (OK if cond else F).append(name)


FIX = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  for(var j=freeL.length-1;j>=0;j--)try{killLetter(freeL[j]);}catch(e){}
  /* 三角形：与跷跷板同量级（约 160×120），落体路径**不需要 refresh()** */
  var r=shapeOutline('tri',600,420,760,540);
  var B=mkBoundary(r.pts,{shape:'tri',closed:true});
  /* ★画出来的形状**不要 refresh()** —— 落体路径只 mkBoundary+ringGo；refresh 需要 massG（会炸） */
  /* ★mkBoundary 不写 .x/.y/.th —— 产品的同步在帧循环里做，这里手动补一次 */
  if(B.mb){B.x=B.mb.position.x;B.y=B.mb.position.y;B.th=B.mb.angle||0;}
  if(B.x==null){B.x=B.mb?B.mb.position.x:680;B.y=B.mb?B.mb.position.y:480;B.th=0;}
  window.__T=B;
  return {ok:true,ptsN:(B.pts||[]).length,x:B.x,y:B.y,th:B.th,
          wshape:B.wshape,kind:B.kind,mb:!!B.mb};
}"""

CORNERS = r"""()=>{
  var B=window.__T,c=Math.cos(B.th||0),s=Math.sin(B.th||0),out=[];
  for(var i=0;i<B.pts.length;i++){
    var p=B.pts[i];
    out.push([B.x+p[0]*c-p[1]*s, B.y+p[0]*s+p[1]*c]);
  }
  return {corners:out,zone:(typeof CORNER_ZONE==='number'?CORNER_ZONE:null)};
}"""

PROBE = r"""()=>{
  var B=window.__T,c=Math.cos(B.th||0),s=Math.sin(B.th||0),out=[];
  for(var i=0;i<B.pts.length;i++){
    var p=B.pts[i];
    var wx=B.x+p[0]*c-p[1]*s, wy=B.y+p[0]*s+p[1]*c;
    /* 探针：真实角点往外偏 6px（模拟"手指按在角附近"） */
    var px=wx+6,py=wy+6;
    var got=hostCornerSnapPoint(B,px,py);
    var far=hostCornerSnapPoint(B,wx+999,wy+999);
    out.push({i:i,wx:+wx.toFixed(2),wy:+wy.toFixed(2),
              gx:got?+got.x.toFixed(2):null,gy:got?+got.y.toFixed(2):null,
              d:got?+Math.hypot(got.x-wx,got.y-wy).toFixed(3):null,
              farNull:(far===null)});
  }
  return out;
}"""

PICK = r"""()=>{
  var B=window.__T,c=Math.cos(B.th||0),s=Math.sin(B.th||0);
  var hinge=makeHinge(B.x,B.y);
  var out=[];
  for(var i=0;i<B.pts.length;i++){
    var p=B.pts[i];
    var wx=B.x+p[0]*c-p[1]*s, wy=B.y+p[0]*s+p[1]*c;
    var cand=snapPickCandidate(wx+6,wy+6,null,hinge);
    out.push({i:i,wx:+wx.toFixed(2),wy:+wy.toFixed(2),
              cand:(cand&&cand.q)?{x:+cand.q.x.toFixed(2),y:+cand.q.y.toFixed(2),
                         d:+Math.hypot(cand.q.x-wx,cand.q.y-wy).toFixed(3)}:null});
  }
  killBody(hinge);
  return out;
}"""



S5 = r"""(cx,cy)=>{
  /* ★端到端：把铰链的一端**正好放在角上**，走产品的真函数 springTryAnchor()，
   *   再问「锚点最后落在哪」——与真实角点的距离就是用户看到的偏移。 */
  var B=window.__T,c=Math.cos(B.th||0),s=Math.sin(B.th||0);
  var px=B.pts[0][0],py=B.pts[0][1];
  var wx=B.x+px*c-py*s, wy=B.y+px*s+py*c;
  var H=makeHinge(wx,wy);
  H.e0={x:wx,y:wy};H.e1={x:wx-320,y:wy};   // 另一端远离一切，只测这一端
  refreshSpringGeom(H);
  springTryAnchor(H);
  var w=(H.anc&&H.anc[0])?springAnchoredWorld(H,0):null;
  var out={corner:[+wx.toFixed(2),+wy.toFixed(2)],
            corners:(function(){var o=[],i,p;for(i=0;i<B.pts.length;i++){p=B.pts[i];
              o.push([+(B.x+p[0]*c-p[1]*s).toFixed(3),+(B.y+p[0]*s+p[1]*c).toFixed(3)]);}return o;})(),
            anchored:w?[+w.x.toFixed(2),+w.y.toFixed(2)]:null,
            d:w?+Math.hypot(w.x-wx,w.y-wy).toFixed(3):null,
            pad:(typeof hostSurfacePad==='function')?+hostSurfacePad(B).toFixed(2):null,
            pushMag:(function(){var q=hingeSurfacePoint(B,{x:wx,y:wy});
              return q?+Math.hypot(q.x-wx,q.y-wy).toFixed(3):null;})()};
  killBody(H);
  return out;}"""


def _miter_expect(corners, k, pad):
    """独立解析期望（**不调用产品任何函数**）：顶点 k 处碰撞壳的斜接角到顶点的距离
    = pad / sin(半内角) —— 壳是 inflateHull（每边外移 pad、顶点取相邻外偏线交点）。"""
    import math
    n = len(corners)
    v = corners[k]
    p = corners[(k - 1) % n]
    q = corners[(k + 1) % n]
    u1 = (p[0] - v[0], p[1] - v[1])
    u2 = (q[0] - v[0], q[1] - v[1])
    L1 = math.hypot(u1[0], u1[1]) or 1.0
    L2 = math.hypot(u2[0], u2[1]) or 1.0
    c = (u1[0] * u2[0] + u1[1] * u2[1]) / (L1 * L2)
    c = max(-1.0, min(1.0, c))
    return pad / math.sin(math.acos(c) / 2.0)


def main():
    print("=" * 100)
    print("_tmp_r329_snap —— 角点吸附精度（解析对照）")
    print("=" * 100)
    with Rig(html=HTML, viewport=(1400, 900)) as r:
        pg = r.page
        try:
            info = r.build(FIX)
        except Exception as e:                        # noqa: BLE001
            print("  !! 夹具构造失败：%s" % str(e).split("\n")[0])
            print("  （refresh 对画出来的形状可能不适用 —— 见日志）")
            raise SystemExit(1)
        print("[setup] %s" % info)

        for tag, ang in [("0°", 0.0), ("30°", 0.5236), ("60°", 1.0472)]:
            pg.evaluate("(a)=>{var B=window.__T;B.th=a;"
                        "if(B.mb){Matter.Body.setAngle(B.mb,a);"
                        "Matter.Body.setPosition(B.mb,{x:B.x,y:B.y});}return 1;}", ang)
            cw = pg.evaluate(CORNERS)
            got = pg.evaluate(PROBE)
            ds = [g["d"] for g in got if g["d"] is not None]
            bad = [g for g in got if g["d"] is None or g["d"] > 0.5]
            far_ok = all(g["farNull"] for g in got)
            chk("S1/S2 旋转 %s：探针在真实角点旁 6px ⇒ 吸附点与真实角点距离 ≤0.5px（三角 3 个角）" % tag,
                len(ds) == len(got) and not bad,
                "角点=%s  实测吸附距离=%s  最差=%s"
                % ([[g["wx"], g["wy"]] for g in got], ds,
                   max(ds) if ds else None))
            chk("S4 负对照 旋转 %s：探针离角 999px ⇒ 必须返回 null（不许到处都吸）" % tag,
                far_ok, "三处 far 探针都返回 null=%s" % far_ok)

        pg.evaluate("()=>{var B=window.__T;B.th=0;if(B.mb)Matter.Body.setAngle(B.mb,0);return 1;}")
        pick = pg.evaluate(PICK)
        ds2 = [p["cand"]["d"] for p in pick if p["cand"]]
        bad2 = [p for p in pick if not p["cand"] or p["cand"]["d"] > 0.5]
        s5 = pg.evaluate(S5, [0, 0])
        # ★S5 判据**显式更新**（R132-9o，不是放宽）：
        #   旧口径写「偏移量 == pad」——那正是 R132-9j 时代「顶点处沿**单条边法线**推 pad」的结果，
        #   而几何上那一点**不是**碰撞壳的角点：壳角点在**相邻两条外偏线的交点**上，离顶点
        #   `pad/sin(半内角)`（直线段上 sin=1 ⇒ 退化成 pad，所以旧口径只在平直边上对）。
        #   缺口 = pad(1/sinψ − 1)：直角 0.96px，本夹具那个顶点(内角 53.13°，ψ=26.565°) = 2.874px。
        #   它让两个铰链宿主的碰撞壳在销处多戳出去、稳态互埋 > `HINGE_UF_EPS(2.0)`
        #   ⇒ 接触解算与销互相追打 ⇒ 强制的极限环（_tmp_r354_miter_ab.py 实测：
        #   互埋 3.16/3.55/58.18/5.63px → 改后 0.00px；高中段 θ 极差 87.0° → 0.000°）。
        #   新口径守的是「落点 = **壳的斜接角**」：期望值由**独立解析式**（不上产品代码）算出，
        #   并且要求 d ≥ pad（不等于 0 ⇒ R132-9j 的「跳过外推」回归仍会被抓住）。
        exp5 = _miter_expect(s5["corners"], 0, s5["pad"] or 0) if s5["corners"] else None
        chk("S5 ★端到端：铰链一端放在角上 ⇒ 走 springTryAnchor() 后锚点落在**碰撞壳的斜接角**"
            "（偏移 = pad/sin(半内角)，独立解析式）",
            s5["d"] is not None and exp5 is not None
            and abs(s5["d"] - exp5) <= 0.15 and s5["d"] >= (s5["pad"] or 0) - 0.05,
            "角点=%s  锚点落位=%s  偏移=%.3fpx | 解析期望 pad/sin(ψ)=%.3fpx"
            "（宿主表面 pad=%.2fpx、hingeSurfacePoint 单独推出去 %.3fpx，两者应相等）"
            % (s5["corner"], s5["anchored"], (s5["d"] if s5["d"] is not None else -1),
               exp5 or -1, s5["pad"] or 0, s5["pushMag"] or 0))
        chk("S3 `snapPickCandidate`（铰链探角）：候选点 = 角点（≤0.5px）且不是质心/中点",
            len(ds2) == len(pick) and not bad2,
            "三个角的候选=%s" % [p["cand"] for p in pick])
    print("-" * 100)
    print("小计：OK=%d  FAIL=%d" % (len(OK), len(F)))
    if F:
        print("失败项：" + repr(F))
    print("R323_ALL_OK: %s" % (len(F) == 0))
    print("DIAG_R323_DONE")


main()
