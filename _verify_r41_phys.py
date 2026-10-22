# -*- coding: utf-8 -*-
"""_verify_r41_phys.py —— R41 物理效果守卫重建（原文件永久丢失，2026-09-24 按 2026-09-10.md 考古重建）

## 用户原话（2026-09-10，R41 当年契约 A/B/C）
A. g=1000 比 2600 落得慢 2.6×（「调 g 真的影响落体」）
B. bounc=0.2 vs 0.92 回弹不同（「弹性系数影响回弹高度」）
C. scale=2 碰撞框 2×（几何版已被 r41 主守卫 M14 覆盖 ⇒ 本套做**物理效果**版）

## ★语义换代 / 通道记录（判据以当前产品语义为准）
· grav（R71⑬）：右键 g ⇒ 全局 GRAV + engine.gravity.y 同步（非本体 B.grav）。
  公式体重力入口 = stepPhysics(5071)：`if(B.hasG&&...)B.vy+=((B.grav!=null)?B.grav:GRAV)*dt`。
· bounc：specIdForLetter(6122)：v 字母（非 T 体）→ 'bounc'；applyParam 写 B.bounc∈[0,1]。
  walls(5223)：`if(B.bounc!=null)e=B.bounc`，撞地 `B.vy=-|vy|*e`（5254）。
  ★mv 体 hasG=false **不会自己下落** ⇒ 夹具直写 B.hasG=true（仅为下落，不碰被测链）。
· scale：applyParam(6320) → B.scaleParam → refresh(3933) → B.hw/hh ×= scaleParam（非 well 体）。
  物理消费端 walls(5208)：`hh=(B.hh||18)*sc` ⇒ 地面静止位 y=groundY−hh·(B.sc||1)。
  ★mv 无 r 字母 ⇒ 面板无 scale 行 ⇒ P3 用 applyParam 直调（面板接线 M14 已验，本条验物理消费）。

## 3 条判据（+Z9）
  P1  面板 g 输 1000/260（SI）⇒ GRAV==1000 且 gy==1.0；确定性步进 fit 落体斜率，
      与 GRAV=2600 的斜率比 == 1000/2600 ±2%（阻尼因子两次跑相同 ⇒ 比值消掉）。
  P2  mv 体面板 v 行 arm bounc=0.2 / 0.92 两档 ⇒ B.bounc 到位；确定性步进落地反弹，
      e_measured = v_up/((v_imp+G·dt)·damp) ≈ e ±0.015（解析式，damp=0.9992 每步）；
      且回弹顶点 h(0.92) > 10×h(0.2)（过程证据）。
  P3  mv 体落地触地帧 y1==groundY−hh0·sc（±1px，walls 钳制值，与 e 无关）；applyParam
      scale=2 ⇒ hh×2 且重落触地帧 y2==groundY−2·hh0·sc（±1px），抬升量==hh0·sc
      （碰撞框物理 ×2）。★不用 bounc=0 建基线——MP-B 连带教训：P3 不得依赖 bounc 链。
  Z9  全程无 JS 异常。

## 牙（变异体，_mk_mut_r41_phys.py 造，红集两两不重叠）
  MP-A applyParam 摘 GRAV 写入        ⇒ P1 红（GRAV 断言 + 落体比值退化为 1）
  MP-B walls 摘 `e=B.bounc` 覆盖      ⇒ P2 红（arm 0.2 仍按 0.92 反弹，e_measured≈0.92）
  MP-C refresh 摘 scaleParam 几何乘法 ⇒ P3 红（hh 不变，静止位不抬升）

用法：`_verify_r41_phys.py [基线.html]`；末行 `R41_PHYS_ALL_OK: True`（守卫，在册 LEGACY）。
★夹具注意：防碎裂（SHATTER_SPEED=1100 @GRAV=2600 ⇒ 落距必须 <232px，取 ~190px 留裕量）；
  确定性步进 stepPhysics(1/60)（rAF 帧率≠60Hz 会让比值判据 flaky，§56 通则）；
  stepPhysics 单步顺序 = 重力→阻尼→积分→walls ⇒ 反弹步采样语义见 P2 的解析修正式。
"""
import os
import sys

from playwright.sync_api import sync_playwright

import _diag_r118a as A

OK, FAILED = 0, []
DAMP = 0.9992          # stepPhysics 每步速度阻尼（5076：pow(0.9992, dt*60)，dt=1/60 ⇒ 0.9992）
GDT = 2600 / 60.0      # GRAV=2600 时每步 vy 增量


def chk(name, cond, msg):
    global OK
    if cond:
        OK += 1; print("  OK   %s | %s" % (name, msg))
    else:
        FAILED.append(name); print("  FAIL %s | %s" % (name, msg))


def make_url(html):
    return "file:///" + os.path.abspath(html).replace("\\", "/")


def lsq_slope(ys, x0):
    """最小二乘斜率（vy 对步号线性拟合）——§0.2 估计器通则。"""
    n = len(ys)
    xs = list(range(x0, x0 + n))
    mx = sum(xs) / n; my = sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    return sxy / sxx


# 造体 + 开面板（右键字母参数；窗口留 __B 供后续 evaluate）
SETUP = r"""(arg)=>{
  clearAll();
  GRAV=2600;                                     // P1 面板会再改；P2/P3 需要真实重力
  if(typeof ensureMatter==='function')ensureMatter();
  var B=spawnWhole(WHOLE_PRESETS[arg.preset],arg.x,arg.y);
  if(!B)return {err:'no-body'};
  if(arg.hasG){B.hasG=true;}                     // ★夹具臂：mv 无 g 不下落；被测链不含 hasG
  var d=null;
  if(arg.letter){
    var cand=[B.massG].concat(B.mem);
    for(var i=0;i<cand.length;i++){if(cand[i]&&cand[i].type===arg.letter){d=cand[i];break;}}
    if(!d)return {err:'no-letter-'+arg.letter};
  }
  openParams(B,d);
  var rows=document.querySelectorAll('#prows > .prow');
  var out={ok:true,nrows:rows.length,owns:[],hh:B.hh,sc:(B.sc==null?1:B.sc),
           groundY:groundY,
           gy:(typeof MW!=='undefined'&&MW&&MW.engine)?MW.engine.gravity.y:null};
  for(var j=0;j<rows.length;j++)out.owns.push((rows[j].querySelector('.pown')||{}).textContent||'');
  window.__B=B; window.__d=d;
  return out;
}"""

# 面板行输入框（change 事件；SI 换算由产品输入链自做——M7 已验）
ROW_IN = r"""(arg)=>{
  var rows=document.querySelectorAll('#prows > .prow');
  var row=rows[arg.row];
  if(!row)return {err:'no-row'};
  var nu=row.querySelector('input[type=\"number\"]');
  if(!nu)return {err:'no-input'};
  nu.value=arg.val;
  nu.dispatchEvent(new Event('change',{bubbles:true}));
  var B=window.__B;
  return {ok:true,GRAV:GRAV,
          gy:(MW&&MW.engine)?MW.engine.gravity.y:null,
          bounc:(B.bounc==null)?null:B.bounc,hh:B.hh,y:B.y,vy:B.vy};
}"""

# P1：确定性自由落体采样（mg 体，y 从 260 落 28 步 < 700 不触地）
FALL_P1 = r"""()=>{
  var B=window.__B;
  B.x=500;B.y=260;B.vx=0;B.vy=0;
  var ys=[];
  for(var i=0;i<28;i++){stepPhysics(1/60);if(i>=2)ys.push(B.vy);}
  return {ys:ys,yEnd:B.y};
}"""

# P2：确定性落体+反弹全程采样（mv 体，从 groundY−hh−190 落下，防碎裂）
FALL_P2 = r"""()=>{
  var B=window.__B;
  var y0=groundY-(B.hh||18)-190;
  B.x=500;B.y=y0;B.vx=0;B.vy=0;
  var ys=[],yy=[];
  for(var i=0;i<260;i++){stepPhysics(1/60);ys.push(B.vy);yy.push(B.y);}
  return {ys:ys,yy:yy,y0:y0,groundY:groundY,hh:B.hh};
}"""

# P3：scale arm 前后的「触地帧钳制位」——walls 顺序 = 积分→钳 y=groundY−hh→反射 vy，
# 触地帧采样 y 恰为钳制值（与恢复系数 e 无关）⇒ 不依赖 bounc 链（MP-B 连带教训）。
REST_P3 = r"""(arg)=>{
  var B=window.__B;
  var y0=groundY-(B.hh||18)-190;                 // 落距恒 190px ⇒ v≈945 < SHATTER 1100
  B.x=500;B.y=y0;B.vx=0;B.vy=0;
  var prev=0;
  for(var i=0;i<80;i++){
    stepPhysics(1/60);
    if(i>2&&B.vy<0&&prev>0)break;                // 触地帧：vy 已反射，y 已钳制
    prev=B.vy;
  }
  return {yTouch:B.y,vTouch:B.vy,hh:B.hh,sc:(B.sc==null?1:B.sc),groundY:groundY};
}"""


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    print("== R41 物理效果守卫重建（调参数真的影响物理：g / bounc / scale） —— 基线 %s =="
          % os.path.basename(html))
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": A.VW, "height": A.VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(make_url(html))
        pg.wait_for_timeout(900)

        # ================= P1：g 参数 → 全局 GRAV → 公式体落体加速度 =================
        d = pg.evaluate(SETUP, {"preset": 0, "x": 500, "y": 300, "letter": "g"})   # mg
        if "err" in d:
            chk("P1 g 面板→GRAV→落体", False, d["err"])
        else:
            sik = pg.evaluate("()=>PARAM_DEFS.grav.siK")
            inp1 = 1000.0 / sik
            d1 = pg.evaluate(ROW_IN, {"row": 0, "op": "input", "val": repr(inp1)})
            a_grav = ("err" not in d1 and abs(d1["GRAV"] - 1000) < 0.5
                      and d1["gy"] is not None and abs(d1["gy"] - 1.0) < 0.001)
            f1 = pg.evaluate(FALL_P1)
            inp2 = 2600.0 / sik
            d2 = pg.evaluate(ROW_IN, {"row": 0, "op": "input", "val": repr(inp2)})
            a_grav2 = ("err" not in d2 and abs(d2["GRAV"] - 2600) < 0.5
                       and d2["gy"] is not None and abs(d2["gy"] - 2.6) < 0.001)
            f2 = pg.evaluate(FALL_P1)
            s1 = lsq_slope(f1["ys"], 2)
            s2 = lsq_slope(f2["ys"], 2)
            ratio = s1 / s2 if s2 else 0.0
            exp_r = 1000.0 / 2600.0
            chk("P1a 面板 g=1000/260 ⇒ GRAV==1000 且 engine.gy==1.0",
                a_grav, "GRAV=%s gy=%s" % (d1.get("GRAV"), d1.get("gy")))
            chk("P1b g=1000 落体斜率比 2600 == 1000/2600 ±2%%（慢 2.6×）",
                a_grav2 and abs(ratio - exp_r) < 0.02 * exp_r,
                "s1=%.3f s2=%.3f px/s/步 ratio=%.4f（期望 %.4f）yEnd=%.0f"
                % (s1, s2, ratio, exp_r, f2.get("yEnd", -1)))
            chk("P1c 2600 明显快于 1000（s2 > 2·s1，过程证据）",
                s2 > 2 * s1, "s1=%.3f s2=%.3f" % (s1, s2))

        # ================= P2：bounc 参数 → walls 反弹恢复系数 =================
        for tag, e_val, ev in [("P2a", "0.2", 0.2), ("P2b", "0.92", 0.92)]:
            d = pg.evaluate(SETUP, {"preset": 2, "x": 500, "y": 500, "letter": "v",
                                    "hasG": True})                                    # mv + hasG 臂
            if "err" in d:
                chk("%s bounc=%.2f 回弹" % (tag, ev), False, d["err"])
                continue
            da = pg.evaluate(ROW_IN, {"row": 0, "op": "input", "val": e_val})
            f = pg.evaluate(FALL_P2)
            ys, yy = f["ys"], f["yy"]
            # 反弹帧：vy 由正（下落，y 向下）翻负的第一步
            idx = None
            for i in range(1, len(ys)):
                if ys[i] < 0 and ys[i - 1] > 0:
                    idx = i; break
            if idx is None or idx < 2:
                chk("%s bounc=%.2f 反弹恢复系数" % (tag, ev), False,
                    "未检出反弹帧 idx=%s" % idx)
                continue
            v_imp = ys[idx - 1]                       # 上一步（仍在下落）
            v_up = -ys[idx]                           # 反弹步（walls 已反射）
            # 解析修正：walls 反射用的是「本步重力+阻尼之后」的 vy
            #   v_up = e·(v_imp + G·dt)·damp  ⇒  e_est = v_up / ((v_imp+G·dt)·damp)
            e_est = v_up / ((v_imp + GDT) * DAMP) if v_imp > 0 else 0.0
            v_impact_max = max(ys[:idx]) if idx else 0.0
            safe = v_impact_max < 1100                # SHATTER_SPEED（碎裂会毁夹具）
            apex = min(yy[idx:idx + 60])              # 反弹后 60 步内最高点（y 最小）
            h = f["yy"][idx] - apex                   # 相对触地点的回弹高度
            chk("%s 面板 v→bounc=%.2f ⇒ B.bounc 到位且反弹 e==e ±0.015（解析式）" % (tag, ev),
                "err" not in da and abs(da.get("bounc") - ev) < 1e-9
                and abs(e_est - ev) <= 0.015 and safe,
                "bounc=%s v_imp=%.1f v_up=%.1f e_est=%.4f（期望 %.2f）vmax=%.0f%s h=%.1fpx"
                % (da.get("bounc"), v_imp, v_up, e_est, ev, v_impact_max,
                   "" if safe else " ⚠碎裂!", h))

        # h(0.92) > 10×h(0.2)：需要两次跑的 h —— 重跑取值（上面循环内变量已覆盖）
        d = pg.evaluate(SETUP, {"preset": 2, "x": 500, "y": 500, "letter": "v", "hasG": True})
        pg.evaluate(ROW_IN, {"row": 0, "op": "input", "val": "0.2"})
        f02 = pg.evaluate(FALL_P2)
        d = pg.evaluate(SETUP, {"preset": 2, "x": 500, "y": 500, "letter": "v", "hasG": True})
        pg.evaluate(ROW_IN, {"row": 0, "op": "input", "val": "0.92"})
        f92 = pg.evaluate(FALL_P2)

        def rebound_h(f):
            ys, yy = f["ys"], f["yy"]
            for i in range(1, len(ys)):
                if ys[i] < 0 and ys[i - 1] > 0:
                    return yy[i] - min(yy[i:i + 60])
            return -1.0
        h02, h92 = rebound_h(f02), rebound_h(f92)
        chk("P2c 回弹高度 h(0.92) > 10×h(0.2)（e²·H 物理，过程证据）",
            h02 > 0 and h92 > 10 * h02,
            "h(0.2)=%.1fpx h(0.92)=%.1fpx 比=%.1f（期望 >10，理论 ≈21）" % (h02, h92, h92 / h02 if h02 > 0 else -1))

        # ================= P3：scale 参数 → 碰撞框 ×2 → 触地钳制位抬升 =================
        # ★用 mg 体（自带 g 字形 ⇒ refresh 重扫后 hasG 恒真）：mv + 直写 hasG 的臂会被
        #   applyParam('scale')→refresh(3414 重扫字形) 洗掉 ⇒ 第二落无重力悬空（_diag_r41p 实证）。
        d = pg.evaluate(SETUP, {"preset": 0, "x": 500, "y": 500, "letter": None})    # mg，零夹具臂
        if "err" in d:
            chk("P3 scale 物理效果", False, d["err"])
        else:
            r1 = pg.evaluate(REST_P3, {})
            y1, hh0, sc, gy = r1["yTouch"], r1["hh"], r1["sc"], r1["groundY"]
            exp1 = gy - hh0 * sc
            pg.evaluate("()=>{applyParam(window.__B,{key:'scale'},2);}")              # M14 已验面板接线
            r2 = pg.evaluate(REST_P3, {})
            y2, hh1 = r2["yTouch"], r2["hh"]
            exp2 = gy - hh1 * sc
            chk("P3a 触地帧钳制位 y1==groundY−hh0·sc ±1px（落地物理基线，e 无关）",
                abs(y1 - exp1) <= 1.0 and r1["vTouch"] < 0,
                "y1=%.2f 期望 %.2f（hh0=%.1f sc=%s gy=%s）vTouch=%.1f"
                % (y1, exp1, hh0, sc, gy, r1["vTouch"]))
            chk("P3b applyParam scale=2 ⇒ hh ×2 ±1（refresh 几何链到位）",
                abs(hh1 - 2 * hh0) <= 1.0,
                "hh0=%.1f hh1=%.1f" % (hh0, hh1))
            chk("P3c scale=2 触地钳制位抬升 == hh0·sc ±1.5px（碰撞框物理 ×2）",
                abs(y2 - exp2) <= 1.0 and abs((y1 - y2) - hh0 * sc) <= 1.5,
                "y2=%.2f 期望 %.2f 抬升=%.2f 期望 %.2f" % (y2, exp2, y1 - y2, hh0 * sc))

        chk("Z9 全程无 JS 异常", not errs, "%s" % (errs[:3] if errs else "无"))
        br.close()
    print("================================")
    print("R41_PHYS: pass=%d fail=%d" % (OK, len(FAILED)))
    if FAILED:
        print("失败项：", FAILED)
    print("R41_PHYS_ALL_OK: %s" % (not FAILED))
    return 0 if not FAILED else 1


if __name__ == "__main__":
    sys.exit(main())
