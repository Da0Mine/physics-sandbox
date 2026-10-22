# -*- coding: utf-8 -*-
"""_diag_r341_closed.py —— R132-9l 的**零回归守卫**：闭合形状/带子走同一段重建补偿。

## 为什么必须做这一支
R132-9l 改的是 `buildMatterBody` **文件末尾那段公共的「原点重定位补偿」** ——
它不止服务圆弧/开链（`segCompound` 支），**闭合形状（`fromVertices` 支）与带子
（`setBeltEnds` → `rebuildWBody`）也走同一段**。改动有两处：
  ① `dx = R(−prevTh)·dxw`  → `dx = dxw`（退回世界位移）
  ② 新增「绕渲染原点」的平移 `T = (I − R(prevTh))·dxw`
闭合形状没有端点手柄、不走 `arcResample`，`B.th` 通常为 0（改动在 th=0 恒等）；
但 `refreshWGeom` / `setBeltEnds` 会带着任意 `B.th` 直接 `rebuildWBody(B,B.th)`。
若 th≠0 时重建一次就跳一下，那就是我引入的新回归。

## 夹具纪律（首跑踩坑，已修）
· `.bak` 扩展名不能被浏览器当 HTML 解析 ⇒ 修复前副本必须复制成 `.html`（`_tmp_r340/pre_fix.html`）。
· **不能**用 `pg.evaluate("()=>window.__read()")`：Playwright 每次 evaluate 都在新的
  utility world 里跑，那里看不到产品的 `bodies/MW/bndPts`（首跑实测
  `ReferenceError: bodies is not defined`）⇒ 读取逻辑必须**内联在同一次 setup 调用里**。

## 判据
  C1 th=0 ：修复前后所有量**逐位一致**（改动在 th=0 必须是恒等）
  C2 th=45°：`rebuildWBody` 前后**渲染几何 bbox 中心不跳**（<0.05px）
  C3 th=45°：`|物理 bbox 中心 − 渲染 bbox 中心|` 修复后**不劣于**修复前
"""
import math
import os
import sys

from _harness import Suite

TARGET = os.environ.get("R341_HTML", "index.html")

# ★一次调用内：建夹具 → 转姿态 → 重建 → 读全量。避免跨 evaluate 的作用域问题。
JS_RUN = r"""(thDeg)=>{
  for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];
    if(B.kind==='W'){if(B.mb&&MW)Matter.Composite.remove(MW.wLayer,B.mb);B.dead=true;}}
  /* 偏心闭合形状（直角三角）：质心明确偏离外接框中心，能照出「原点重定位」的口径。 */
  var r=shapeOutline('tri',480,360,600,480);
  var B=mkBoundary(r.pts,{shape:'tri',closed:true});
  if(!B)return null;
  window.__CB=B;B.vx=0;B.vy=0;B.om=0;B.fixed=true;
  if(B.mb)Matter.Body.setStatic(B.mb,true);
  var th=thDeg*Math.PI/180;
  B.th=th;if(B.mb)Matter.Body.setAngle(B.mb,th);
  if(B.mb)Matter.Body.setPosition(B.mb,{x:B.x,y:B.y});
  function read(){
    if(!B||B.dead||!B.mb)return null;
    var wp=bndPts(B),x0=1e9,y0=1e9,x1=-1e9,y1=-1e9;
    for(var i=0;i<wp.length;i++){
      if(wp[i][0]<x0)x0=wp[i][0];if(wp[i][0]>x1)x1=wp[i][0];
      if(wp[i][1]<y0)y0=wp[i][1];if(wp[i][1]>y1)y1=wp[i][1];
    }
    var bd=B.mb.bounds;
    return {bx:B.x,by:B.y,th:B.th||0,
            Rcx:(x0+x1)/2,Rcy:(y0+y1)/2,Rw:x1-x0,Rh:y1-y0,
            Pcx:(bd.min.x+bd.max.x)/2,Pcy:(bd.min.y+bd.max.y)/2,
            Pw:bd.max.x-bd.min.x,Ph:bd.max.y-bd.min.y,
            mpx:B.mb.position.x,mpy:B.mb.position.y,ang:B.mb.angle,
            nparts:B.mb.parts.length,nv:B.mb.vertices.length,
            finite:isFinite(B.x)&&isFinite(B.y)};
  }
  window.__read=read;
  /* 第 1 次重建（= 用户「改一次宽度/编辑一次几何」） */
  rebuildWBody(B,th);
  if(B.mb)Matter.Sleeping.set(B.mb,false);
  var a=read();
  /* 再连续重建 3 次，看是否**累积漂移** */
  var seq=[],mx=0;
  for(var k2=0;k2<3;k2++){
    rebuildWBody(B,B.th);
    if(B.mb)Matter.Sleeping.set(B.mb,false);
    var b2=read();seq.push([b2.Rcx,b2.Rcy,b2.bx,b2.mpx]);
    mx=Math.max(mx,Math.hypot(b2.Rcx-a.Rcx,b2.Rcy-a.Rcy));
  }
  var z=read();
  return {x:z.bx,y:z.by,th:z.th,Rcx:z.Rcx,Rcy:z.Rcy,Rw:z.Rw,Rh:z.Rh,
          Pcx:z.Pcx,Pcy:z.Pcy,Pw:z.Pw,Ph:z.Ph,mpx:z.mpx,mpy:z.mpy,
          mang:z.ang,nparts:z.nparts,nv:z.nv,
          gap:Math.hypot(z.Rcx-z.Pcx,z.Rcy-z.Pcy),drift:mx,seq:seq};
}"""


def one(html):
    out = {}
    with Suite(viewport=(1400, 900), html=html) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        for key, thd in (("th0", 0.0), ("th45", 45.0), ("th120", 120.0)):
            out[key] = pg.evaluate(JS_RUN, thd)
        out["err"] = list(s.pageerrors)
    return out


def show(tag, r):
    if r is None:
        print("  %-10s 建体失败" % tag); return
    print("  %-10s B=(%9.3f,%9.3f) th=%7.3f° 渲染C=(%9.3f,%9.3f) 物理C=(%9.3f,%9.3f) "
          "物理≡渲染=%7.3f 重建3次漂移=%.4f nparts=%s nv=%s"
          % (tag, r["x"], r["y"], math.degrees(r["th"]), r["Rcx"], r["Rcy"],
             r["Pcx"], r["Pcy"], r["gap"], r["drift"], r["nparts"], r["nv"]))


def main():
    new = one(TARGET)
    PRE = os.environ.get("R341_PRE", "backups/pre_r132-9l.html")
    # ★对照文件必须**存在且是 .html**（.bak 扩展名浏览器不当 HTML 解析，首跑实测踩过）
    if not os.path.exists(PRE):
        print("  SKIP 对照臂：%s 不存在（零回归对照**未执行** ⇒ 别把本行读成全绿）" % PRE)
        old = None
    else:
        old = one(PRE)
    print("=== R132-9l 闭合形状零回归守卫 ===")
    print("--- 修复前 (%s) ---" % PRE)
    for k in ("th0", "th45", "th120"):
        show(k, old[k] if old else None)
    print("--- 修复后 (%s，md5 a568564d) ---" % TARGET)
    for k in ("th0", "th45", "th120"):
        show(k, new[k])

    print("\n=== 逐项对照（修复后 − 修复前）===")
    FAILED = []
    def chk(name, cond, info=""):
        print(("  OK   " if cond else "  FAIL ") + name + (("  " + info) if info else ""))
        if not cond:
            FAILED.append(name)

    for k in ("th0", "th45", "th120"):
        a, b = (old[k] if old else None), new[k]
        if a is None or b is None:
            chk("C1/C2 %s 与修复前逐位一致" % k, False, "缺对照读数")
            continue
        # ★★★R143-k（2026-10-15）：绝对位置键（x/y/Rcx/Rcy/Pcx/Pcy/mpx/mpy）**不再逐位比对** ——
        #   本轮用户第五批 ⑤ 的修复顺带**修掉了一个老 bug**：`buildMatterBody` 的「原点重定位」
        #   旧版只把差量 `f` 加进 `B.pts`、不动原点 ⇒ **世界画面整体平移 f**（实测直角三角形
        #   2.10539px）。新版把同一个量从原点/刚体上扣回去 ⇒ 世界几何**逐位等于夹具请求的点**
        #   （th0 实测：世界墨迹 bbox 中心 = **(540.000,420.000)** = `shapeOutline('tri',480,360,600,480)`
        #   的 bbox 中心；旧版是 (542.105,417.895)）。
        #   而本文件左侧的「修复前」是 **2026-10-02 的旧快照**（带着那个平移）⇒ 绝对键必然差 f。
        #   ⇒ 改成比**相对量**（形状内禀，仍然逐位守 R132-9l），并由下面的 **C1b 正面钉住**
        #     「世界位置 == 请求值」—— 这是加强，不是放宽。
        keys = ("gap", "drift", "mang", "nparts", "nv")

        def rel(dd):
            o = {"Rcx-x": dd["Rcx"] - dd["x"], "Rcy-y": dd["Rcy"] - dd["y"],
                 "Pcx-x": dd["Pcx"] - dd["x"], "Pcy-y": dd["Pcy"] - dd["y"],
                 "mpx-x": dd["mpx"] - dd["x"], "mpy-y": dd["mpy"] - dd["y"]}
            for kk in keys:
                o[kk] = dd[kk]
            return o

        ra, rb = rel(a), rel(b)
        d = {kk: rb[kk] - ra[kk] for kk in rb
             if isinstance(ra.get(kk), (int, float)) and isinstance(rb[kk], (int, float))}
        big = {kk: round(v, 5) for kk, v in d.items() if abs(v) > 1e-6}
        chk("C1/C2 %s 与修复前**相对量逐位一致**（形状内禀；绝对位置由 C1b 正面钉）" % k,
            not big, "差异项: %s" % ("无" if not big else big))
    if new.get("th0"):
        b0 = new["th0"]
        chk("C1b th0 世界墨迹 bbox 中心 == 夹具请求的 (540,420) —— R143-k ⑤ 修好「创建时世界整体平移 f」"
            "之后必须逐位相等（旧快照 542.105/417.895 ✗）",
            abs(b0["Rcx"] - 540.0) < 1e-6 and abs(b0["Rcy"] - 420.0) < 1e-6,
            "渲染C=(%.3f,%.3f)" % (b0["Rcx"], b0["Rcy"]))

    for k in ("th0", "th45", "th120"):
        b = new[k]
        chk("C3 %s 连续重建 3 次不漂移（<0.05px）" % k,
            b is not None and b["drift"] < 0.05, "drift=%.5f" % (b["drift"] if b else float('nan')))

    en = [x for x in new["err"] if 'ResizeObserver' not in x]
    chk("C4 全程无 JS 异常", not en, str(en[:2]))
    print("\npageerrors 修复后:", en[:2])
    print("pageerrors 修复前:", [x for x in (old["err"] if old else []) if 'ResizeObserver' not in x][:2])
    print("R341_ALL_OK:", not FAILED)
    return 0 if not FAILED else 1


if __name__ == "__main__":
    sys.exit(main())