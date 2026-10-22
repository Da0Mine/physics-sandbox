# -*- coding: utf-8 -*-
"""R83-C 诊断：圆环「一看就不是正圆」——先量，再决定改什么。

用户原话（R83 第③条）：
    「那个空心球一看就不是正圆，要不你尝试着增加多边形的边数，让它尽量接近圆？」

本脚本只打印 / 只截屏，**不改产品**。要回答三个问题：
  Q1  B.pts 是不是规则 N 边形？（顶点半径 vs 弦中点半径 vs 理论外接比）
  Q2  屏幕上那条墨带的中线半径 ρ(θ) 与厚度 t(θ) 随角度的摆动有多大？
      关键判据 = **按实际 N 相位折叠后的峰峰**（N 从页面读出；R83 起段数随半径自适应）。
      若「折线感」真的看得见，ρ 必然带一个周期 2π/N 的锯齿、折叠后不被平均掉；
      宽带噪声则会被抹平。另配谐波 A_N 与「峰峰 / 几何预测」比值作同源性自证。
  Q3  作为对照，实心「圆形」（渲染走 canvas 真弧 cvx.arc）的同口径折叠峰峰是多少？
  Q4  负对照臂 ring300neg48（同夹具，只注入 OUTLINE_PP_MAX=1e9 把 N 锁回 48）——
      同一判据必须**红**，否则 Q2 是摆设。

测量原理（避免 ±0.5px 的像素量化把 0.17px 的效应淹没）：
    画布是**透明**的（render() 第一句 clearRect），墨色 rgba(38,34,28,1) 的 alpha 通道
    就**逐像素等于覆盖度** α∈[0,1]（非预乘，rgb 在部分覆盖时仍为 (38,34,28)）。
    沿每个角度引一条径向射线，用 α 的**一阶矩**定位墨带中线：
        ρ(θ) = Σ α·r / Σ α ,   t(θ) = Σ α·Δr
    一阶矩的精度远优于像素步长（Σ 到 ~19 个样本），可以稳定分辨 0.1px。
    再对 ρ(θ) 做 DFT，看第 6/8/12/24/32/48/64 次谐波幅度。

夹具纪律（本文件同样适用）：
  · 真鼠标全链路：点 #ttoggle → #trow[data-tool=shape] → #tsub[data-shape=…] → 画布拖拽；
  · C0 自证：鼠标落点必须命中 canvas（elementFromPoint），画完必须真的出现 W 体；
  · C1 自证：画布远点 alpha==0（证明「透明 = 未画」，alpha 才能当覆盖度用）；
  · 实体冻结用 Matter.Body.setStatic（W 体在 stepPhysics 里被 continue 跳过、由 Matter 积分，
    所以静态化即可定住；**不设 B.fixed**，免得触发悬浮手柄之类的额外绘制）= 只为测量，
    不改变任何渲染代码路径。
"""
import base64
import math
import os
import sys

from _harness import Suite

# --------------------------------------------------------------------- 页内脚本

FREEZE = r"""()=>{
  var B=null;
  for(var i=0;i<bodies.length;i++)if(bodies[i].kind==='W')B=bodies[i];
  if(!B)return {err:'no-W-body'};
  Matter.Body.setStatic(B.mb,true);       // 只冻结，不设 B.fixed（避免额外绘制）
  Matter.Body.setVelocity(B.mb,{x:0,y:0});
  // ⚠ 线型状态必须显式归零：canvas 的 lineDash 是**上下文状态**，会一直留到下次被改。
  //   实测过一版：拖拽刚结束那几帧，墨带被画成 [6,5] 的虚线（沿路径周期 11px，
  //   与圆圈无关、与多边形无关），于是 Σα 掉到理论值的 0.44，射线大面积「缺墨」，
  //   差点被读成「产品把圆画成了虚线」。清掉 TOOL.drag/stroke 并强制 setLineDash([])，
  //   再等两帧让 drawBoundaries 用实线重画一遍，才是被测对象的真实状态。
  TOOL.drag=null;TOOL.stroke=null;cvx.setLineDash([]);
  window.__B=B;
  return {wshape:B.wshape,rad:B.rad,closed:B.closed,npts:(B.pts||[]).length,
          x:B.x,y:B.y,th:B.th||0,parts:(B.mb&&B.mb.parts)?B.mb.parts.length:0,
          dash:cvx.getLineDash()};
}"""

GEOM = r"""()=>{
  var B=window.__B,n=B.pts.length,vs=[],mids=[];
  for(var i=0;i<n;i++){
    var p=B.pts[i],q=B.pts[(i+1)%n];
    vs.push(Math.hypot(p[0],p[1]));
    mids.push(Math.hypot((p[0]+q[0])/2,(p[1]+q[1])/2));
  }
  function mm(a){var lo=1e9,hi=-1e9;for(var i=0;i<a.length;i++){if(a[i]<lo)lo=a[i];if(a[i]>hi)hi=a[i];}return [lo,hi];}
  return {n:n,vert:mm(vs),chord:mm(mids),rad:B.rad,
          circumTheory:1/Math.cos(Math.PI/n)};
}"""

# 径向覆盖度剖面（alpha 即覆盖度）—— 一阶矩定位墨带中线
#
# ⚠ 量测仪器纪律（第一版在这里翻过车，见下方 v2 注释）：
#   采样点的**位置**必须用双线性插值，绝不能 Math.round 到整像素——
#   整像素吸附会让「墨带内落到几个样本、每个样本在哪」随角度拍频，
#   给 ρ(θ) 注入 ~±0.5px 的**伪**摆动（第一版实测峰峰 1.96px、RMS 0.511px，
#   而 48 边形几何只允许 0.34px），把真正要测的 0.17px 效应整个淹掉。
MEAS = r"""(opt)=>{
  var B=window.__B;
  var m=cvx.getTransform();
  var wx=B.x,wy=B.y;
  var px=m.a*wx+m.c*wy+m.e, py=m.b*wx+m.d*wy+m.f;
  var s=(Math.abs(m.a)+Math.abs(m.d))/2;          // canvas px / world px
  var cw=cv.width,ch=cv.height;
  var img=cvx.getImageData(0,0,cw,ch).data;
  function A(ix,iy){
    if(ix<0||iy<0||ix>=cw||iy>=ch)return 0;
    return img[(iy*cw+ix)*4+3]/255;
  }
  function alpha(x,y){
    // ⚠ 像素**中心**约定：索引 ix 的像素覆盖 [ix, ix+1)，中心在 ix+0.5。
    //   第一版直接在整数坐标上做双线性 ⇒ 采样格整体平移 (−0.5,−0.5)，而它在射线方向上的
    //   投影是 0.707·cos(θ−225°) ⇒ 给 ρ(θ) 注入一个 pp=1.41px 的**一次谐波**（预测峰在
    //   225.0°，实测 224.5°，吻合）。减去 0.5 后这条伪影整条消失。
    x-=0.5;y-=0.5;
    var x0=Math.floor(x),y0=Math.floor(y),fx=x-x0,fy=y-y0;
    return A(x0,y0)*(1-fx)*(1-fy)+A(x0+1,y0)*fx*(1-fy)
          +A(x0,y0+1)*(1-fx)*fy+A(x0+1,y0+1)*fx*fy;
  }
  // C1 自证：远点是否真的透明（透明 ⇒ alpha 可当覆盖度）
  var far=alpha(opt.farx*s,opt.fary*s);
  // 全局墨迹包围盒（α>0.5）—— 一眼看出墨到底画在哪、有没有缺扇区
  var bx0=1e9,by0=1e9,bx1=-1e9,by1=-1e9,inkN=0;
  for(var iy=0;iy<ch;iy+=1)for(var ix=0;ix<cw;ix+=1){
    if(img[(iy*cw+ix)*4+3]>128){inkN++;if(ix<bx0)bx0=ix;if(ix>bx1)bx1=ix;if(iy<by0)by0=iy;if(iy>by1)by1=iy;}
  }
  // 「异己墨迹」：以环心为中心 ±(R+70) 的方框内、环带以外是否还有墨（手柄/UI 之类）
  var R=B.rad*s, stray=0, box=Math.round((B.rad+70)*s);
  for(var dx=-box;dx<=box;dx+=1){
    for(var dy=-box;dy<=box;dy+=1){
      var d=Math.hypot(dx,dy);
      if(d<R+14*s)continue;                        // 环带（含描边）以内不算
      if(A(Math.round(px)+dx,Math.round(py)+dy)>0.12)stray++;
    }
  }
  var N=opt.n, rho=[], tt=[], miss=0, dpr2=cw/Math.max(1,W);
  var dr=0.2*s, missTh=[], accArr=[], rpeak=[];
  for(var k=0;k<N;k++){
    var th=k/N*2*Math.PI, ct=Math.cos(th), st=Math.sin(th);
    var acc=0,mom=0,r,amax=-1,rmax=null;
    for(r=R-12*s; r<=R+12*s; r+=dr){
      var a=alpha(px+ct*r,py+st*r);
      acc+=a; mom+=a*r;
      if(a>amax){amax=a;rmax=r;}
    }
    accArr.push(Math.round(acc*100)/100);
    rpeak.push(amax>0.05?Math.round(rmax/s*100)/100:null);
    if(acc<0.8){miss++;rho.push(null);tt.push(null);
                if(missTh.length<8)missTh.push(Math.round(th*180/Math.PI));continue;}
    rho.push(mom/acc/s);
    tt.push(acc*dr/s);
  }
  // 全画布 Σα（与「α>0.5 面积」对照：若两者矛盾，说明墨带的 α 不足 1）
  var sumA=0;
  for(var q=3;q<img.length;q+=4)sumA+=img[q]/255;
  return {dpr:dpr2,scale:s,px:px,py:py,farAlpha:far,stray:stray,
          n:N,dr:dr/s,rho:rho,thick:tt,miss:miss,missTh:missTh,rad:B.rad,
          inkN:inkN,inkBox:[bx0,by0,bx1,by1],sumAlpha:Math.round(sumA),
          accArr:accArr,rpeak:rpeak,
          fingerprint:cv.width+'x'+cv.height};
}"""

# 4× 最近邻放大截图（先把合成背景铺上，免得透明区在查看器里发黑）
ZOOM = r"""(opt)=>{
  var B=window.__B;
  var m=cvx.getTransform();
  var px=m.a*B.x+m.c*B.y+m.e, py=m.b*B.x+m.d*B.y+m.f;
  var half=opt.half*m.a, Z=opt.z;
  var W2=Math.round(half*2*Z);
  var t=document.createElement('canvas');t.width=W2;t.height=W2;
  var g=t.getContext('2d');
  g.fillStyle='#F4F1EA';g.fillRect(0,0,W2,W2);          // 复现用户看到的米色底
  g.imageSmoothingEnabled=false;
  g.drawImage(cv, px-half, py-half, half*2, half*2, 0,0, W2,W2);
  if(opt.ideal){
    // 只作**人眼对照**的参考线：半径 = opt.ideal 的纯青色圆，叠在墨迹之上
    g.strokeStyle='#00B4E6';g.lineWidth=Math.max(1,Z*0.5);
    g.beginPath();g.arc(W2/2,W2/2,opt.ideal*m.a*Z,0,6.2832);g.stroke();
  }
  return t.toDataURL('image/png');
}"""


# --------------------------------------------------------------------- DFT 谐波

def harmonics(rho, ns=(6, 8, 12, 16, 24, 32, 48, 64, 96)):
    """对 ρ(θ) 做 DFT，返回 {次数: 幅度}。空值跳过（miss）。"""
    vals = [(k, v) for k, v in enumerate(rho) if v is not None]
    if not vals:
        return {}, 0.0
    mean = sum(v for _, v in vals) / len(vals)
    N = len(rho)
    out = {}
    for n in ns:
        re = im = 0.0
        for k, v in vals:
            th = 2 * math.pi * k / N
            re += (v - mean) * math.cos(n * th)
            im += (v - mean) * math.sin(n * th)
        out[n] = 2.0 * math.hypot(re, im) / len(vals)
    return out, mean


def minmax(a):
    b = [x for x in a if x is not None]
    return (min(b), max(b)) if b else (float("nan"), float("nan"))


def rms(a):
    b = [x for x in a if x is not None]
    if not b:
        return float("nan")
    m = sum(b) / len(b)
    return math.sqrt(sum((x - m) ** 2 for x in b) / len(b))


def main():
    ok = True
    with Suite(viewport=(1400, 900)) as s:
        pg = s.page
        # 臂表：(tag, shape, 半径R, 画布中心 (cx,cy), 视口, 建体前注入, 是否负对照)
        # 加 R=300 的大环臂 —— 折线感（矢高 = R*(1/cos(pi/N)-1)）随 R 线性放大，
        # 若用户看到的是「大圆不圆」，症状必须在 R=300 上重现才有解释力。
        # 最后一个臂是**负对照**：与 ring300 同一夹具，只注入一处差异（OUTLINE_PP_MAX 抬到 1e9
        # ⇒ outlineSides 退回旧的固定 48 段）。若 Q2 的「<0.35px」判据真有判别力，这一臂必须红。
        # 注入是否生效由返回值自证（返回 outlineSides(300)，期望恰好 48）——
        # 注入是空操作时不许它假通过。
        arms = [
            ("ring80", "ring", 80.0, (700.0, 300.0), (1400, 900), None, False),
            ("circle80", "circle", 80.0, (700.0, 300.0), (1400, 900), None, False),
            ("ring300", "ring", 300.0, (750.0, 400.0), (1500, 1000), None, False),
            ("circle300", "circle", 300.0, (750.0, 400.0), (1500, 1000), None, False),
            ("ring300neg48", "ring", 300.0, (750.0, 400.0), (1500, 1000),
             "()=>{OUTLINE_PP_MAX=1e9;return outlineSides(300);}", True),
        ]
        for tag, shape, R, (cx, cy), vp, inject, neg in arms:
            print("=" * 78)
            print("臂 %s  （data-shape=%s，目标 R=%.0f）%s"
                  % (tag, shape, R, "  【负对照：段数锁回 48】" if neg else ""))
            print("=" * 78)
            pg.set_viewport_size({"width": vp[0], "height": vp[1]})
            pg.goto(s.url)
            pg.wait_for_timeout(800)
            if inject:
                inj = pg.evaluate(inject)
                s.chk("%s N0 负对照注入已生效（outlineSides(300) 应=48）" % tag,
                      inj == 48, "注入后 outlineSides(300)=%s（若不是 48，这臂在量空气）" % inj)

            # ---- 真鼠标选形状 ----
            pg.click("#ttoggle")
            pg.wait_for_timeout(150)
            pg.click('#trow [data-tool="shape"]')
            pg.wait_for_timeout(200)
            pg.click('#tsub [data-shape="%s"]' % shape)
            pg.wait_for_timeout(200)
            st = pg.evaluate("()=>({shape:TOOL.shape,mode:TOOL.mode})")
            s.chk("%s 选中形状（TOOL.shape=%s）" % (tag, shape),
                  st["shape"] == shape and st["mode"] == "shape", str(st))

            # ---- C0 自证：起终点都必须命中 canvas ----
            x0, y0 = cx - R, cy - R
            x1, y1 = cx + R, cy + R
            hit = pg.evaluate(
                "([a,b,c,d])=>{function f(x,y){var e=document.elementFromPoint(x,y);"
                "return e?(e.id||e.tagName):null;}return [f(a,b),f(c,d)];}",
                [x0, y0, x1, y1])
            s.chk("%s C0 拖拽起终点都命中画布" % tag, hit == ["cv", "cv"],
                  "(%d,%d)->%s  (%d,%d)->%s" % (x0, y0, hit[0], x1, y1, hit[1]))

            # ---- 真鼠标拖 2R×2R ----
            pg.mouse.move(x0, y0)
            pg.mouse.down()
            pg.mouse.move(x0 + R * 0.6, y0 + R * 0.6, steps=6)
            pg.wait_for_timeout(30)
            pg.mouse.move(x1, y1, steps=8)
            pg.wait_for_timeout(40)
            pg.mouse.up()
            fr = pg.evaluate(FREEZE)
            s.chk("%s C0 画完出现 W 体且已冻结" % tag,
                  "err" not in fr and fr.get("wshape") == shape and fr.get("closed") is True,
                  str(fr))
            if "err" in fr:
                ok = False
                continue
            print("    冻结态：rad=%.3f  pts=%d  parts=%d  th=%.4f  中心=(%.1f,%.1f)"
                  % (fr["rad"], fr["npts"], fr["parts"], fr["th"], fr["x"], fr["y"]))
            s.chk("%s C0 实测半径 ≈ 目标（±1px）" % tag, abs(fr["rad"] - R) < 1.0,
                  "rad=%.3f 目标=%.1f" % (fr["rad"], R))

            # ---- Q1 几何 ----
            g = pg.evaluate(GEOM)
            vmm, cmm = g["vert"], g["chord"]
            print("    Q1 几何：n=%d  顶点半径 %.4f..%.4f（跨度 %.4f）"
                  % (g["n"], vmm[0], vmm[1], vmm[1] - vmm[0]))
            print("             弦中点半径 %.4f..%.4f（跨度 %.4f）"
                  % (cmm[0], cmm[1], cmm[1] - cmm[0]))
            print("             实测 顶点/弦中点 = %.6f ，理论 1/cos(pi/%d) = %.6f"
                  % (vmm[0] / cmm[0], g["n"], g["circumTheory"]))
            # 圆环的散度检查：48 边形必须是规则的（所有顶点同半径）
            # ⚠ 第一版把阈值定在 1e-6，实测跨度 1.16e-4 ⇒ FAIL。查下来是**真缺陷但量级无关**：
            #   shapeOutline 的整圈角步长写的是截断字面量 `6.2832`（= 2π − 1.47e-5），
            #   48 段累计少转 1.47e-5 rad ⇒ 多边形的**长度质心**偏离几何中心约 6e-5 px，
            #   mkBoundary 减掉这个质心后顶点半径就带 ±6e-5 的摆动。物理/视觉都远在噪声以下。
            #   阈值改成 1e-3 px（比「肉眼可见」低三个数量级），把这笔账如实打印出来。
            if shape == "ring":
                span_v = vmm[1] - vmm[0]
                s.chk("%s Q1 B.pts 规则度：顶点半径跨度 < 1e-3 px" % tag,
                      span_v < 1e-3, "跨度=%.3e px" % span_v)
                s.chk("%s Q1 弦中点半径 ≈ rad（偏差 < 1e-3 px）" % tag,
                      abs(cmm[0] - g["rad"]) < 1e-3 and abs(cmm[1] - g["rad"]) < 1e-3,
                      "弦中点=%.6f rad=%.6f" % (cmm[0], g["rad"]))
                print("        ↳ 该 %.2e 的账：R83 已把整圈角步长从截断字面量 6.2832 改成 "
                      "2*Math.PI，质心偏移随之消失（旧版 48 段实测 1.16e-4、阈值 1e-6 曾因此报红）；"
                      "残余只是浮点求和序的舍入。" % span_v)

            # ---- Q2/Q3 屏幕墨带 ----
            pg.wait_for_timeout(160)      # 让 drawBoundaries 用归零后的线型重画两帧
            me = pg.evaluate(MEAS, {"n": 1440, "farx": 200, "fary": 150})
            s.chk("%s C1 量测时线型已归零（getLineDash 为空）" % tag,
                  fr.get("dash") == [], "dash=%s" % (fr.get("dash"),))
            s.chk("%s C1 画布远点(200,150) alpha==0（透明 ⇒ alpha 可当覆盖度）" % tag,
                  me["farAlpha"] == 0, "farAlpha=%s  画布=%s dpr=%.2f"
                  % (me["farAlpha"], me["fingerprint"], me["dpr"]))
            s.chk("%s C1 环带外无「异己墨迹」（手柄/UI 未混入）" % tag,
                  me["stray"] == 0, "stray=%d px" % me["stray"])
            # ---- 先落截图（即使后面某些射线 miss 也要留下证据） ----
            url0 = pg.evaluate(ZOOM, {"half": R + 38.0, "z": 3 if R <= 120 else 1,
                                      "ideal": me["rad"]})
            raw0 = base64.b64decode(url0.split(",", 1)[1])
            fn0 = "_diag_r83b_%s_zoom.png" % tag
            with open(fn0, "wb") as fh:
                fh.write(raw0)
            print("    放大截图（3×，带青色理想圆参考线）→ %s（%d bytes）"
                  % (fn0, len(raw0)))
            print("    墨迹包围盒 (α>0.5)：x %d..%d  y %d..%d  墨像素 %d 个；心画在 (%.1f,%.1f)"
                  % (me["inkBox"][0], me["inkBox"][2], me["inkBox"][1], me["inkBox"][3],
                     me["inkN"], me["px"], me["py"]))
            # ---- 墨量守恒自证：全画布 Σα 应与「理想圆: 2πR·4.65」量级一致 ----
            ideal = 2 * math.pi * me["rad"] * 4.65
            print("    Σα（全画布）= %d px²，理想满圈墨量 = 2πR·4.65 = %.0f px²，比值 %.3f"
                  % (me["sumAlpha"], ideal, me["sumAlpha"] / ideal))
            s.chk("%s C1 墨量守恒：Σα / 2πR·4.65 ∈ [0.97, 1.03]（墨带完整、α 满值）" % tag,
                  0.97 <= me["sumAlpha"] / ideal <= 1.03,
                  "比值=%.3f（虚线/半透明/缺段都会把它拉低）" % (me["sumAlpha"] / ideal))
            # 逐角墨量：命中处 acc≈4.65/0.2=23；缺口处 ≈0。打印直方图 + 前 90° 的 sparkline
            aa = me["accArr"]
            hist = {}
            for v in aa:
                hist[int(min(v, 30) // 2)] = hist.get(int(min(v, 30) // 2), 0) + 1
            print("    acc 直方图（bin=2，末箱=30+）：" +
                  " ".join("%d-%d:%d" % (b * 2, b * 2 + 2, hist[b]) for b in sorted(hist)))
            spark = ""
            for v in aa[:360]:
                spark += " " if v < 0.5 else (("." if v < 8 else ("o" if v < 20 else "#")))
            print("    前 90° 墨量 sparkline（' '=无墨  '.'=半量  'o'=七成  '#'=满量）：")
            for i in range(0, 360, 90):
                print("      %3d° |%s|" % (i, spark[i:i + 90]))
            # 缺口在圆周上的分布（按 5° 分箱统计 miss 数）
            bins = [0] * 72
            for k, v in enumerate(aa):
                if v < 0.8:
                    bins[int(k * 0.25 // 5)] += 1
            print("    缺口分布（每 5° 一箱，单位=射线数）：")
            print("      " + " ".join("%d" % b for b in bins))
            _ = me["rpeak"]
            s.chk("%s C1 径向射线全部命中墨带（miss==0）" % tag,
                  me["miss"] == 0, "miss=%d/1440  首几个缺角(度)=%s" % (me["miss"], me["missTh"]))
            if me["miss"]:
                ok = False
                continue

            rho, th_ = me["rho"], me["thick"]
            rmn, rmx = minmax(rho)
            tmn, tmx = minmax(th_)
            imax = max(range(len(rho)), key=lambda i: rho[i] if rho[i] is not None else -1e9)
            imin = min(range(len(rho)), key=lambda i: rho[i] if rho[i] is not None else 1e9)
            print("    Q2 墨带中线半径 ρ：均值 %.4f  极差 %.4f..%.4f  峰峰 %.4f  标准差 %.4f"
                  % (sum(rho) / len(rho), rmn, rmx, rmx - rmn, rms(rho)))
            print("       ρ 最大在 %.2f°（%.4f），最小在 %.2f°（%.4f）"
                  % (imax * 0.25, rho[imax], imin * 0.25, rho[imin]))
            print("       墨带厚度  t：均值 %.4f  极差 %.4f..%.4f  峰峰 %.4f（理论 2*BND_INK=%.3f）"
                  % (sum(th_) / len(th_), tmn, tmx, tmx - tmn, 2 * 2.325))
            # 谐波表：除固定表外还要含**本臂实际段数** N —— R83 起段数随半径变，
            # 原来只查 48 次谐波，对 71 段的环等于在量空气。
            Nsides = g["n"]
            nsl = sorted(set((6, 8, 12, 16, 24, 32, 48, 64, 96, Nsides)))
            hh, mean = harmonics(rho, ns=tuple(nsl))
            print("       角谐波幅度（px）：" + "  ".join("%d:%.5f" % (n, hh[n])
                                                          for n in sorted(hh)))
            a48, aN = hh.get(48, 0), hh.get(Nsides, 0)
            # 理论预测（R83 修正）：ρ(θ) 是**墨带中线**，也就是多边形各边所在的**弦**。
            #   弦上一点到环心的距离：在**弦中点**最小（= 内切半径 = rad，Q1 已逐位证过），
            #   在**顶点**最大（= 外接半径 rad/cos(π/N)）。
            #   ⇒ 折线感在 ρ 上的峰峰 = rad·(1/cos(π/N) − 1)，**没有** 2 倍。
            #   第二版写成 2·rad·(1/cos(π/48)−1)（那是「描边外缘」的峰峰，且当时 N 恒 48），
            #   于是「理论」比实测大 2.1 倍，看着像仪器偏小 —— 其实是公式错。
            if shape == "ring":
                # 圆环：墨带中线**就是**碰撞几何的弦 ⇒ ρ 上的折线感 = 弦心距摆动
                pred_pp = g["rad"] * (1 / math.cos(math.pi / Nsides) - 1)
                print("       理论：ρ 峰峰 = rad·(1/cos(pi/%d)−1) = %.4f px   （N=%d，rad=%.1f）"
                      % (Nsides, pred_pp, Nsides, g["rad"]))
            else:
                # 实心「圆」：渲染走 canvas 真弧 cvx.arc，与它那 32 边形碰撞体**无关** ⇒ 理论为 0。
                #   拿 B.pts.length=32 去算理论会得出 300·(1/cos(π/32)−1)=1.45px 的**假**预测，
                #   再被实测的 0.02px 判成 FAIL —— 那是仪器在冤枉产品（R83 修）。
                pred_pp = 0.0
                print("       理论：真弧描边 ⇒ ρ 峰峰 = 0（B.pts 的 %d 边形只用于碰撞，不参与描边）"
                      % Nsides)
            # 噪声底：取「非 N 倍数」的谐波当参考量级（是真分面就会落在 N 上，不是就摊在别处）
            cand = [hh.get(k, 0) for k in (64, 96, 16, 8) if k % Nsides]
            noise = max(cand) if cand else 0.0
            print("    → A%d=%.5f  A48=%.5f  A96=%.5f  ⟹ A_N/噪声 = %.2f"
                  % (Nsides, aN, a48, hh.get(96, 0),
                     (aN / noise) if noise > 1e-9 else float("inf")))

            # ---- 相位折叠（最决定性的一步）----
            # 把 ρ(θ) 按**本臂实际多边形周期** 360/N 折叠平均，每周期取 30 个相位格点。
            # 若那点峰峰真是「折线感」（周期恰为 360/N），折叠后锯齿**不会**被平均掉，
            # 仍是一个 ~pred_pp 的方波；若它只是宽带噪声/量化残差，折叠后会被抹成接近直线。
            #
            # ⚠ R83 修正（本文件的第二处仪器错误）：第二版把周期写死成 48（per=30、range(48)）。
            #   R83 起 N 随半径变，对 R=300（N=71）按 7.5° 折叠会把**真实分面部分平均掉**，
            #   给出 0.0157px 的**假通过**（真值 ≈0.29px，差 19 倍）。折叠周期必须取自页面。
            #   数学校验：N=48 时 step=len(rho)/N=1440/48=30 是整数，x=j+m·30 ⇒ 线性插值退化为
            #   原实现逐位相同，故新旧口径在 48 段臂上可直接对比。
            P = 30
            step = len(rho) / float(Nsides)
            fold = []
            for j in range(P):
                vals = []
                for m_ in range(Nsides):
                    x = j * step / P + m_ * step
                    i0 = int(math.floor(x)) % len(rho)
                    fr_ = x - math.floor(x)
                    i1 = (i0 + 1) % len(rho)
                    v0, v1 = rho[i0], rho[i1]
                    if v0 is None or v1 is None:
                        continue
                    vals.append(v0 * (1 - fr_) + v1 * fr_)
                fold.append(sum(vals) / len(vals) if vals else None)
            fmm = minmax(fold)
            fpp = fmm[1] - fmm[0]
            fv = [x for x in fold if x is not None]
            fmean = sum(fv) / max(1, len(fv))
            print("       相位折叠（按 %.3f° 周期 = 360/%d，%d 个周期平均）：峰峰 %.4f px  均值 %.4f"
                  % (360.0 / Nsides, Nsides, Nsides, fpp, fmean))
            print("         折叠后逐点：" + " ".join(
                ("%.3f" % (x - fmean)) if x is not None else "  --  " for x in fold))
            if not neg:
                # 判据 1（绝对量）：偏差必须被段数自适应钉住。阈值 0.35 = PP_MAX(0.30) 的 1.17 倍。
                #   判别力由负对照臂背书：同一夹具锁回 48 段时应 ≈0.61px，必须红。
                s.chk("%s Q2 ρ 的周期性摆动峰峰 < 0.35 px（段数自适应生效）" % tag,
                      fpp < 0.35,
                      "折叠峰峰=%.4f px（未折叠 %.4f，含宽带噪声）；N=%d" % (fpp, rmx - rmn, Nsides))
            else:
                # 负对照：只把段数锁回 48，其它全同。它必须**红**，否则说明上面的判据量不出
                # 「段数不够」这件事（饱和型故障照过），Q2 就是摆设。
                s.chk("%s Q2 负对照：段数锁回 48 时折叠峰峰 > 0.45 px（证明 <0.35 有判别力）" % tag,
                      fpp > 0.45, "折叠峰峰=%.4f px（N=%d）" % (fpp, Nsides))
            # 判据 2（同源性自证）：折叠峰峰必须与「由 N 推导的几何值」同量级。
            #   只写「< 0.35」会被「把 ρ 抹平/改大分母」这类故障蒙混过去（饱和型故障它全过）；
            #   加上比值才证明量到的**就是**那圈折线，而不是噪声地板或常数。
            if shape == "ring":
                s.chk("%s Q2b 折叠峰峰 / 几何预测 ∈ [0.6, 1.4]（量到的是折线，不是噪声地板）" % tag,
                      0.6 <= fpp / pred_pp <= 1.4,
                      "实测 %.4f / 理论 %.4f = %.3f" % (fpp, pred_pp, fpp / pred_pp))
            else:
                s.chk("%s Q2b 真弧对照：折叠峰峰 < 0.10 px（无周期分面 ⇒ 只剩噪声）" % tag,
                      fpp < 0.10, "折叠峰峰=%.4f px（真弧没有 N 边形，理论应为 0）" % fpp)

            sys.stdout.flush()

        print("=" * 78)
        print("R83B_DIAG_DONE:", ok and not s.failed)
        if s.failed:
            print("FAILED:", s.failed)


if __name__ == "__main__":
    main()
