# -*- coding: utf-8 -*-
"""_diag_r338_arcfix.py —— R132-9l 圆弧端点拖动「数值爆炸」的守卫（红/绿判据 + 变异体验牙）。

## 根因（本支取证的目标；改前必红、改后必绿）

用户原话：「拖动圆弧两端加长延生时，圆弧和上面的按钮就不断抽搐和卡bug，最后直接飞出整个屏幕」。

链条（_diag_r330 / r334 / r336 / r337 逐层取证）：
 1. 按住端点手柄 ⇒ pointermove 的 `grab.kind==='arcedit'` ⇒ arcSetAngle ⇒ arcResample ⇒
    rebuildWBody ⇒ buildMatterBody。指针不动时这是个**闭环**（指针角由世界椭圆圆心算出）。
 2. `buildMatterBody` **在 th=0 下建体**（`bndPts` 此时给 `B.x + pts`），建完末尾把
    `B.x` 搬到 `mb.position`（复合体质心）。而渲染走 `drawBoundaries` 的
    `translate(B.x)+rotate(B.th)+pts` ⇒ **建体坐标系（不转）与渲染坐标系（转 th）是两套**。
    只有 th=0 时两者才重合。
 3. 补偿量因此必须二选一：
      · `δ_local = R(−th)·δ_world` ⇒ **渲染不动**（R75 选的，注释写明「画面不动一个像素」）
      · `δ_local = δ_world`        ⇒ **物理=渲染**
    两者只在 `δ_world = 0`（即 B.x 已在质心）时才同时成立。
 4. 于是 th≠0 时每轮重建都留下非零 `δ_world`，与「下一轮 arcResample 用 lc 重算 pts」
    耦合成乘性递推：
         v_{n+1} = (I − R(−th))·v_n        （v = B.x 相对世界锚点的漂移；ρ = 本地质心偏移）
    实测 ΔB.x 序列 43.470 106.984 226.756 427.610 717.088 1033.498 1129.644
    与解析预测   43.470 106.983 226.754 427.607 717.086 1033.498 1129.654 **逐位吻合**。
    谱半径 = 2|sin(θ/2)|：θ=0° → 0（一轮归零）、θ=60° → 1、θ=141.73° → **1.8895 > 1**。
    ⇒ 「只有把弧转过大角度再拖端点才炸」的完整解释。

## 本支的判据（★判「行为」，不是判「机制」）
  A1 有界性     拖动 12 轮后 |B.x| < 1e3 —— 未修版本 1e5~1e6 量级
  A2 世界锚点   世界椭圆圆心 wc 全程漂移 < 0.05px（表示层不许漂）
  A3 **物理≡渲染**  每轮 `|mb.bounds 中心 − bndPts bbox 中心|` 全程 < 5px
                —— 未修版本 120 → 229 → 433 → 819（等比增长）；修复后应恒 ≈ 段厚残差
  A4 手柄功能   a1 确实跟随指针（拖到 +40°/目标角后误差 < 2°），弧真的在延长
  A5 可见性     拖完 12 轮后弧的世界 bbox 中心仍在视口内（200..1200, 200..700）
  A6 无异常     pageerror 为空

★变异体验牙（`_mk_mut_r338.py` 生成）：
  m1 把 arcResample 里新增的「质心对齐」整段删掉（退化为修复前）⇒ A1/A3 必须红
  m2 只把对齐的世界位移方向写反（去掉 R(th)）⇒ A2/A3 必须红
"""
import math
import os
import sys

from _harness import Suite

TARGET = os.environ.get("R338_HTML", "index.html")

JS_SETUP = r"""(thDeg)=>{
  for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];
    if(B.kind==='W'){if(B.mb&&MW)Matter.Composite.remove(MW.wLayer,B.mb);B.dead=true;}}
  var r=shapeArcPts(560,420,150,150,0,Math.PI/2);
  var B=mkBoundary(r.pts,{shape:'arc',closed:false,ell:r.ell});
  if(!B)return null;
  window.__ARC=B;B.vx=0;B.vy=0;B.om=0;B.fixed=true;B.editLock=true;
  if(B.mb)Matter.Body.setStatic(B.mb,true);
  var th=thDeg*Math.PI/180;
  var bc=arcWorldCenter(B);
  B.th=th;if(B.mb)Matter.Body.setAngle(B.mb,th);
  var ac=arcWorldCenter(B);
  B.x+=bc.x-ac.x;B.y+=bc.y-ac.y;          // 姿态变化本身不该移动几何
  if(B.mb)Matter.Body.setPosition(B.mb,{x:B.x,y:B.y});
  arcResample(B);
  /* 记录「几何真值」基准：世界椭圆圆心 + 世界 bbox 中心 */
  var R0=window.__read();
  window.__base={wcx:R0.wcx,wcy:R0.wcy,rcx:R0.Rcx,rcy:R0.Rcy,
                 bx:R0.bx,by:R0.by,a1:R0.a1};
  return {x:B.x,y:B.y,a1:B.ell.a1,base:window.__base};
}"""

JS_STEP = r"""(pt)=>{
  var Ab=window.__ARC;
  var wcA=arcWorldCenter(Ab);
  var waA=Math.atan2(pt[1]-wcA.y, pt[0]-wcA.x);
  arcSetAngle(Ab,1,arcParamFromWorldAng(Ab,snapAngle90(waA)));
  return 1;
}"""

# 与 drawBoundaries 同源的渲染几何 + Matter 物理几何，一次 evaluate 内原子取全
JS_READ_SRC = r"""
window.__read=function(){
  var B=window.__ARC;
  if(!B||B.dead||!B.mb)return null;
  var e=B.ell,mb=B.mb,c=Math.cos(B.th||0),s=Math.sin(B.th||0);
  var wp=bndPts(B),rx0=1e9,ry0=1e9,rx1=-1e9,ry1=-1e9;
  for(var i=0;i<wp.length;i++){
    if(wp[i][0]<rx0)rx0=wp[i][0];if(wp[i][0]>rx1)rx1=wp[i][0];
    if(wp[i][1]<ry0)ry0=wp[i][1];if(wp[i][1]>ry1)ry1=wp[i][1];
  }
  var bd=mb.bounds;
  return {bx:B.x,by:B.y,th:B.th||0,a0:e.a0,a1:e.a1,mang:mb.angle,
          Rcx:(rx0+rx1)/2,Rcy:(ry0+ry1)/2,Rw:rx1-rx0,Rh:ry1-ry0,
          Pcx:(bd.min.x+bd.max.x)/2,Pcy:(bd.min.y+bd.max.y)/2,
          Pw:bd.max.x-bd.min.x,Ph:bd.max.y-bd.min.y,
          wcx:B.x+e.lcx*c-e.lcy*s,wcy:B.x*0+B.y+e.lcx*s+e.lcy*c,
          mpx:mb.position.x,mpy:mb.position.y,finite:isFinite(B.x)&&isFinite(B.y)&&isFinite(e.a1)};
};
"""


def run_arm(pg, s, label, th_deg, n=12):
    """拖端点 n 轮。返回 (结果字典, 判据字典)。"""
    res = {"label": label, "th": th_deg}
    st = pg.evaluate(JS_SETUP, th_deg)
    pg.wait_for_timeout(60)
    if st is None:
        return None, {}
    base = st["base"]
    r0 = pg.evaluate("()=>window.__read()")
    # 指针：目标参数角 = a0 + 40°（远离 clamp 边界，排除「触底」这个无关因子）
    tgt_param = r0["a0"] + math.radians(40)
    tgt_world = tgt_param + r0["th"]
    R = 150.0
    px = r0["wcx"] + math.cos(tgt_world) * R
    py = r0["wcy"] + math.sin(tgt_world) * R

    wc_drift = 0.0
    phys_render_gap = 0.0
    last = r0
    for k in range(n):
        pg.evaluate(JS_STEP, [px, py])
        r = pg.evaluate("()=>window.__read()")
        if r is None:
            break
        last = r
        wc_drift = max(wc_drift, math.hypot(r["wcx"] - base["wcx"], r["wcy"] - base["wcy"]))
        phys_render_gap = max(phys_render_gap,
                              math.hypot(r["Rcx"] - r["Pcx"], r["Rcy"] - r["Pcy"]))
        if not r["finite"]:
            break
    if last is None:
        return None, {}
    finite = bool(last["finite"])
    j = {
        "A1 有界性 |B.x|<1e3": finite and abs(last["bx"]) < 1e3,
        "A2 世界锚点漂移<0.05px": wc_drift < 0.05,
        "A3 物理≡渲染 <5px": phys_render_gap < 5.0,
        "A4 手柄跟随指针<2°": finite and abs(math.degrees(last["a1"]) - math.degrees(tgt_param)) < 2.0,
        "A5 仍在视口内": finite and (150 < last["Rcx"] < 1250) and (150 < last["Rcy"] < 750),
    }
    res.update({"bx": last["bx"], "by": last["by"],
                "a1deg": math.degrees(last["a1"]) if finite else float('nan'),
                "tgtdeg": math.degrees(tgt_param),
                "wc_drift": wc_drift, "gap": phys_render_gap,
                "Rcx": last["Rcx"], "Rcy": last["Rcy"],
                "Rw": last["Rw"], "Rh": last["Rh"]})
    print("  %-22s B=(%12.3f,%12.3f) a1=%.3f°(目标 %.3f°) wc漂=%.4f 物理≡渲染间隙=%.3f 渲染C=(%.1f,%.1f)"
          % (label, res["bx"], res["by"], res["a1deg"], res["tgtdeg"],
             wc_drift, phys_render_gap, last["Rcx"], last["Rcy"]))
    return res, j


def main():
    html = TARGET
    print("=== R132-9l 圆弧端点拖动守卫（目标文件 %s）===" % html)
    with Suite(viewport=(1400, 900), html=html) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        pg.evaluate(JS_READ_SRC)          # 先装上 __read

        ARMS = [("th=0°（对照·旋后不动）", 0.0),
                ("th=90°（谱半径1.414）", 90.0),
                ("th=141.73°（谱半径1.8895）", 141.73),
                ("th=180°（谱半径2.0）", 180.0)]
        allj = {}
        for label, thd in ARMS:
            res, j = run_arm(pg, s, label, thd, n=12)
            pg.evaluate(JS_READ_SRC)
            if res is None:
                allj[label] = {"A1 有界性 |B.x|<1e3": False}
                continue
            allj[label] = j

        # ---- 判据汇总：每条判据在**全部臂**上都要成立 ----
        print("\n--- 判据汇总（每臂 × 每判据）---")
        names = ["A1 有界性 |B.x|<1e3", "A2 世界锚点漂移<0.05px", "A3 物理≡渲染 <5px",
                 "A4 手柄跟随指针<2°", "A5 仍在视口内"]
        for nm in names:
            ok = all(allj[a].get(nm, False) for a, _ in ARMS)
            detail = " ".join("%s=%s" % (_short(l), "Y" if allj[l].get(nm, False) else "N")
                              for l, _ in ARMS)
            s.chk(nm, ok, detail)
        s.chk("A6 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))

        print("\npageerrors:", [x for x in s.pageerrors if 'ResizeObserver' not in x][:3])
    print("R338_ARC_ALL_OK:", not s.failed)
    return 0


def _short(l):
    return l.split("（")[0].replace("th=", "").replace("°", "")


if __name__ == "__main__":
    sys.exit(main())