# -*- coding: utf-8 -*-
"""_probe_r143z49_radcircle.py —— 本轮修复（圆丢失 rad ⇒ 退化成多边形 ⇒ 反重力/抽搐）。

## 真因（录屏 rec_2026-11-29-12-19-14 实证）
那个圆 `s:'circle'`、`hw=39.25`、32 个点，**整个 `rad` 键都不存在**。
`buildMatterBody` 里判的是 `if(B.wshape==='circle' && B.rad)` —— rad 为空时**不成立**，
圆掉进 `else if(B.closed)` 的 `fromVertices`（凸包）分支 ⇒ **没有 `_circleR` 标记**
⇒ R79「圆 vs 环」解析通道不接管 ⇒ 被环的 48 段 9px 小矩形按**原生碰撞**反复推
⇒ 抽搐 + 被顶到内腔上壁（用户说的「反重力贴在上面」）。

## 修
1. `buildMatterBody` 入口：`wshape==='circle'` 且 rad 无效时，用 `hw/hh` 兜底补回。
2. `refresh` 入口同样兜底（另一条会走到 W 体的路径）。
3. **记录侧补全**（用户：「bug 记录肯定要比存档记得东西多啊」）：
   · `o.rad` 缺失时记 `o.radl`（用 hw 兜底备查）
   · 新增 `o.cr`（`mb._circleR`，碰撞壳半径）与 `o.crk`（1=真圆标记在，0=已退化成多边形）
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
    pg = br.new_page(viewport={"width":1432,"height":751})
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(TARGET.as_uri()); pg.wait_for_timeout(1000)

    a = pg.evaluate("""()=>{
      clearAll(); ensureMatter();
      TOOL.cont=false; TOOL.shape='circle';
      TOOL.drag={x0:400,y0:400,x1:480,y1:480}; finishShapeDrag();
      var C=bodies.filter(function(b){return b.wshape==='circle';})[0];
      if(!C)return {err:'circle null'};
      var normal={rad:C.rad, cr:C.mb?C.mb._circleR:null};
      /* 复刻用户场景：rad 丢失 + mb 按凸包重建 */
      C.rad=null;
      try{ Matter.Composite.remove(MW.engine.world, C.mb); }catch(e){}
      C.mb=null;
      buildMatterBody(C);
      var fixed={rad:C.rad, cr:C.mb?C.mb._circleR:null,
                 isTrueCircle:!!(C.mb&&C.mb._circleR!=null&&isFinite(C.mb._circleR))};
      return {normal:normal, fixed:fixed};
    }""")
    print("  A: %s" % json.dumps(a, ensure_ascii=False))
    chk("A1 正常创建的圆本来就有 rad 与 _circleR（回归对照）",
        a["normal"]["rad"] and a["normal"]["cr"], "%s" % a["normal"])
    chk("A2 rad 丢失后 `buildMatterBody` **自动补回**（不再退化成凸包多边形）",
        a["fixed"]["rad"] and abs(a["fixed"]["rad"] - a["normal"]["rad"]) < 0.01, "%s" % a["fixed"])
    chk("A3 补回后它是**真圆**（`_circleR` 有值且有限）—— 这正是环解析通道接管的前提",
        a["fixed"]["isTrueCircle"] is True, "%s" % a["fixed"])

    b = pg.evaluate("""()=>{
      clearAll(); ensureMatter();
      TOOL.cont=false; TOOL.shape='circle';
      TOOL.drag={x0:400,y0:400,x1:480,y1:480}; finishShapeDrag();
      var C=bodies.filter(function(b){return b.wshape==='circle';})[0];
      var s1=recSnap(true), r1=null;(s1.bs||[]).forEach(function(o){if(!r1)r1=o;});
      var normal={rad:r1?r1.rad:null, cr:r1?r1.cr:null, crk:r1?r1.crk:null, radl:r1?r1.radl:null};
      /* rad 丢失（不重建 mb）⇒ 记录侧应给出 radl 兜底 */
      C.rad=null;
      var s2=recSnap(true), r2=null;(s2.bs||[]).forEach(function(o){if(!r2)r2=o;});
      var lost={rad:r2?r2.rad:null, radl:r2?r2.radl:null, cr:r2?r2.cr:null, crk:r2?r2.crk:null};
      return {normal:normal, lost:lost};
    }""")
    print("  B: %s" % json.dumps(b, ensure_ascii=False))
    chk("B1 录屏记 `rad` 与 `cr`(`_circleR`) 与 `crk`=1",
        b["normal"]["rad"] and b["normal"]["cr"] and b["normal"]["crk"] == 1, "%s" % b["normal"])
    chk("B2 rad 丢失时录屏给出 `radl` 兜底（不再是一片空白）",
        b["lost"]["radl"] is not None, "%s" % b["lost"])
    # A4：用户症状「圆直接反重力贴在上面」—— 球放环腔靠上，跑 180 帧应落到腔底
    a4 = pg.evaluate("""()=>{
      clearAll(); ensureMatter();
      TOOL.cont=false; TOOL.shape='ring';
      TOOL.drag={x0:510,y0:165,x1:750,y1:405}; finishShapeDrag();
      var R=bodies.filter(function(b){return b.wshape==='ring';})[0];
      if(R){R.fixed=true; if(R.mb)Matter.Body.setStatic(R.mb,true);}
      TOOL.shape='circle';
      TOOL.drag={x0:616,y0:455,x1:676,y1:515}; finishShapeDrag();
      var C=bodies.filter(function(b){return b.wshape==='circle';})[0];
      if(!C||!C.mb)return {err:'no ball'};
      Matter.Body.setPosition(C.mb,{x:646,y:250}); C.x=646;C.y=250;
      Matter.Body.setVelocity(C.mb,{x:0,y:0});
      var ys=[];
      for(var i=0;i<180;i++){ try{ stepMatter(1/60); }catch(e){} ys.push(C.y); }
      return {crk:!!(C.mb&&C.mb._circleR), ballRad:C.rad,
              yStart:Math.round(ys[0]), yEnd:Math.round(ys[ys.length-1]),
              bottomAt:Math.round(285 + 118 - (C.rad||0))};
    }""")
    print("  A4: %s" % json.dumps(a4, ensure_ascii=False))
    chk("A4 **不再是「反重力贴上壁」**：球从腔内靠上（y≈250）落到腔底（≈373）",
        a4.get("crk") is True and a4.get("yEnd", 0) > 330,
        "crk=%s yStart=%s yEnd=%s 期望腔底=%s" % (a4.get("crk"), a4.get("yStart"), a4.get("yEnd"), a4.get("bottomAt")))
    # A5：用户症状「弹跳的运动能量不守恒」—— 长时间跑必须收敛到静止
    a5 = pg.evaluate("""()=>{
      clearAll(); ensureMatter();
      TOOL.cont=false; TOOL.shape='ring';
      TOOL.drag={x0:462,y0:97,x1:708,y1:343}; finishShapeDrag();
      var R=bodies.filter(function(b){return b.wshape==='ring';})[0];
      if(R){R.fixed=true; if(R.mb)Matter.Body.setStatic(R.mb,true);}
      TOOL.shape='circle';
      TOOL.drag={x0:616,y0:189,x1:678,y1:251}; finishShapeDrag();
      var C=bodies.filter(function(b){return b.wshape==='circle';})[0];
      if(!C||!C.mb)return {err:'no ball'};
      Matter.Body.setPosition(C.mb,{x:647,y:218}); C.x=647;C.y=218;
      Matter.Body.setVelocity(C.mb,{x:-200,y:-600});
      var maxSp=0, tailSp=0;
      for(var i=0;i<1800;i++){
        try{ stepMatter(1/60); }catch(e){}
        var sp=Math.hypot(C.vx||0,C.vy||0);
        if(sp>maxSp)maxSp=sp;
        if(i>=1500)tailSp=Math.max(tailSp,sp);
      }
      return {maxSp:Math.round(maxSp), tailSp:Math.round(tailSp), yEnd:Math.round(C.y), crk:!!(C.mb&&C.mb._circleR)};
    }""")
    print("  A5: %s" % json.dumps(a5, ensure_ascii=False))
    chk("A5 **能量收敛**：1800 帧后尾部速度已归零（不再「越弹越高」）",
        a5.get("tailSp", 999) < 10,
        "峰值=%s 尾部=%s yEnd=%s crk=%s" % (a5.get("maxSp"), a5.get("tailSp"), a5.get("yEnd"), a5.get("crk")))
    br.close()

chk("C 无 JS 异常", not errs, "无" if not errs else str(errs[:2]))
print("================================\nR143Z49: pass=%d fail=%d" % (OK, len(FAILED)))
print("R143Z49_ALL_OK:", not FAILED)
sys.exit(0 if not FAILED else 1)