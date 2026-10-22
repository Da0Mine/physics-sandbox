# -*- coding: utf-8 -*-
"""_verify_r143g_rot90.py —— R143-g「旋转手柄的 90° 吸附精度」守卫（**已入册**）。

用户原话：「还有那个弹簧在旋转到90度时的自动吸附到底是不是90度，我怎么感觉目视有点歪斜，
再同步检查一下杆和绳子」。

## 为什么要有这份守卫
「拖到 90° 却歪着」是一个**只有真拖一次才看得见**的缺陷：
  · 判据若只查 `snapAngle90()` 这个纯函数，它一直是对的（`Math.round(a/(π/2))*(π/2)`）；
  · 真正错的是**支点**：单端锚定的弹簧由 `springRotate` 绕**锚定端**转，而拖拽侧原来拿的是
    `tAnchor` = **中点** ⇒ 中点每帧跟着动（实测拖 90° 的过程中跑了 (−30.9,+49.4) px）
    ⇒ `a1` 从**移动的支点**上量角 ⇒ `raw` 自反馈漂移 ⇒ 松手后轴角只有 **63.96°**。
  · 而且**按下与拖动必须同源**：`grab.a0` 在按下那一刻算好，只改拖动侧会差出「按下点到两个
    支点的夹角」——实测那样改反而从 −26° 变成 **+44°**。

## 判据
  R1 前提：手柄出现（否则后面全在空转）
  R2 两端**自由**的弹簧：拖到 90° ⇒ 轴角 90.000±0.05 ｜ 拖到 88°（带内）⇒ **吸到** 90 ｜
     拖到 80°（带外 10°）⇒ **保持** 80±0.6（带外不吸，uni 模式允许自由斜角）
  R3 ★两端**单端锚定**的弹簧：拖到 90° ⇒ 轴角 90.000±0.05（**本次修的这条**）
  R4 ★**单端锚定**的轻绳：同上（同类通道，一起守）
  R5 **杆**：拖到 90° ⇒ 90.000±0.05
  R6 **两端都锚定**的弹簧**没有**旋转手柄（规格：几何由宿主决定，`springCanRotate`）
  R7 全程无 JS 异常

负对照（实测）：`_tmp_mut_rotpivot.html`（把 `rotPivotOf` 退回 `tAnchor`）⇒ **R3/R4 红**
（本夹具实测 67.746816° / 69.115801°；另一处夹具 `_tmp_probe_rot90.py` 实测 63.96°）。

用法：`/d/python3.12.1/python.exe -u _verify_r143g_rot90.py [其它.html]`
末行：`R143GROT_ALL_OK: True/False`
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
TOL = 0.05          # 精确吸附的容差（度）：只允许浮点噪声
TOL_FREE = 0.6      # 「带外保持自由角」的容差（度）：仪器把指针取整到像素 ⇒ 有 ~0.4° 粒度

JS_BUILD = r"""(what)=>{
  clearAll(); GRAV=2600;
  var GY=groundY, y=GY-220, H=null, H2=null;
  if(what==='spring_1'||what==='rope_1'||what==='spring_2'){   /* ★夹具坑：spring_2 也要宿主，漏了会变成「自由弹簧」（R6 假红） */
    H=mkBoundary([[240-40,y-30],[240+40,y-30],[240+40,y+30],[240-40,y+30]],
                 {shape:'rect',closed:true});
    if(H){H.fixed=true;if(H.mb)Matter.Body.setStatic(H.mb,true);}
  }
  var E=null;
  if(what.indexOf('spring')===0) E=makeSpring(560,y,660,y);
  else if(what.indexOf('rope')===0) E=makeRope(560,y,660,y);
  else if(what==='rod') E=makeRod(560,y,0,0);
  if(!E)return {err:'no-obj'};
  if(what==='spring_1'&&H){E.anc[0]={B:H};springAnchorOffset(E,0);}
  if(what==='rope_1'&&H){E.anc[0]={B:H};springAnchorOffset(E,0);}
  if(what==='spring_2'&&H){
    E.anc[0]={B:H};springAnchorOffset(E,0);
    H2=mkBoundary([[900-40,y-30],[900+40,y-30],[900+40,y+30],[900-40,y+30]],
                  {shape:'rect',closed:true});
    if(H2){H2.fixed=true;if(H2.mb)Matter.Body.setStatic(H2.mb,true);}
    if(H2){E.anc[1]={B:H2};springAnchorOffset(E,1);}}
  if(typeof refreshSpringGeom==='function'&&E.kind==='S')refreshSpringGeom(E);
  window.__E=E;
  return {ok:true};
}
"""

JS_HOVER_PT = r"""()=>{
  var E=__E;
  return {x:+(((E.e0?E.e0.x:E.x)+(E.e1?E.e1.x:E.x))/2).toFixed(2),
          y:+(((E.e0?E.e0.y:E.y)+(E.e1?E.e1.y:E.y))/2).toFixed(2)};
}"""

# 角度口径**按种类分派**：杆(T)没有 e0/e1，它的朝向就是 B.th
JS_STATE = r"""()=>{
  var E=__E, isS=(E.kind==='S');
  var ax = isS ? Math.atan2(E.e1.y-E.e0.y,E.e1.x-E.e0.x) : (E.th||0);
  return {kind:E.kind, deg:+(ax*180/Math.PI).toFixed(6),
          /* ★仪器用**产品实际用的那个支点**（`rotPivotOf`，唯一真源） */
          /* ★改前基线上没有 `rotPivotOf`（L071 负对照要能跑）⇒ 回落 `tAnchor`，正是旧口径 */
          rotPivot:(function(){var q=(typeof rotPivotOf==='function')?rotPivotOf(E):tAnchor(E);
            return {x:+q.x.toFixed(3),y:+q.y.toFixed(3)};})(),
          handleOn:(function(){var h=document.getElementById('handle');
            return h?h.classList.contains('on'):null;})()};
}"""


def rotate_to(pg, target_deg):
    """真鼠标把旋转旋钮拖到「raw = target_deg」的位置；返回 (状态, 说明)"""
    st0 = pg.evaluate(JS_STATE)
    h = pg.evaluate("""()=>{var e=document.getElementById('handle');if(!e)return null;
        var q=e.getBoundingClientRect();if(q.width<1)return null;
        return {x:q.left+q.width/2,y:q.top+q.height/2,on:e.classList.contains('on')};}""")
    if not h or not h["on"]:
        return None, st0
    piv = st0["rotPivot"]
    a0 = math.atan2(h["y"] - piv["y"], h["x"] - piv["x"])
    th0 = math.radians(st0["deg"])
    a1 = a0 + (math.radians(target_deg) - th0)
    r = max(90.0, math.hypot(h["x"] - piv["x"], h["y"] - piv["y"]))
    tx, ty = piv["x"] + r * math.cos(a1), piv["y"] + r * math.sin(a1)
    pg.mouse.move(round(h["x"]), round(h["y"]))
    pg.wait_for_timeout(120)
    pg.mouse.down()
    pg.wait_for_timeout(80)
    for i in range(1, 13):
        pg.mouse.move(round(h["x"] + (tx - h["x"]) * i / 12.0),
                      round(h["y"] + (ty - h["y"]) * i / 12.0))
        pg.wait_for_timeout(18)
    pg.wait_for_timeout(80)
    pg.mouse.up()
    pg.wait_for_timeout(250)
    return pg.evaluate(JS_STATE), None


def rot_trial(pg, s, what, target, tag):
    """建场景 → 真拖到 target → 断言"""
    pg.evaluate(JS_BUILD, what)
    pg.wait_for_timeout(300)
    hp = pg.evaluate(JS_HOVER_PT)
    pg.mouse.move(round(hp["x"]), round(hp["y"]))
    pg.wait_for_timeout(200)
    st, st0 = rotate_to(pg, target)
    if st is None:
        return None, "手柄没出现（hover=(%.0f,%.0f)）" % (hp["x"], hp["y"])
    exp = 90.0 if abs(target - 90.0) <= 8.0 else target
    tol = TOL if exp == 90.0 else TOL_FREE
    ok = abs(st["deg"] - exp) <= tol
    return ok, "目标 %.1f° ⇒ 实际 %.6f°（期望 %.3f ± %.2f）" % (target, st["deg"], exp, tol)


with Suite(viewport=(1500, 1000), html=HTML) as s:
    pg = s.page
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(s.url)
    pg.wait_for_function("typeof makeSpring === 'function'", timeout=30000)
    pg.wait_for_timeout(600)

    print("PHYS_MODE=%s  SNAP_DEG=%s" % (pg.evaluate("()=>PHYS_MODE"), pg.evaluate("()=>SNAP_DEG")))

    # R1 前提
    pg.evaluate(JS_BUILD, "spring")
    pg.wait_for_timeout(300)
    hp = pg.evaluate(JS_HOVER_PT)
    pg.mouse.move(round(hp["x"]), round(hp["y"]))
    pg.wait_for_timeout(220)
    s.chk("R1 前提：悬浮弹簧后旋转手柄出现（否则后面全在空转）",
          pg.evaluate("()=>document.getElementById('handle').classList.contains('on')") is True,
          "handleOn=%s" % pg.evaluate("()=>document.getElementById('handle').classList.contains('on')"))

    # R2 两端自由的弹簧：带内吸 / 带外不吸
    ok90, msg90 = rot_trial(pg, s, "spring", 90.0, "free")
    s.chk("R2a ★两端自由的弹簧：拖到 90° ⇒ 轴角**精确** 90°", ok90 is True, msg90 or "")
    ok88, msg88 = rot_trial(pg, s, "spring", 88.0, "free")
    s.chk("R2b ★同上：拖到 88°（带内 2°）⇒ **吸到** 90°", ok88 is True, msg88 or "")
    ok80, msg80 = rot_trial(pg, s, "spring", 80.0, "free")
    s.chk("R2c ★同上：拖到 80°（带外 10°）⇒ **保持** 80°（带外不吸，uni 允许斜弹簧）",
          ok80 is True, msg80 or "")

    # R3 ★单端锚定（本次修的这条）
    ok1, msg1 = rot_trial(pg, s, "spring_1", 90.0, "anchored")
    s.chk("R3 ★★**单端锚定**的弹簧：拖到 90° ⇒ 轴角 90.000（修前实测只有 63.96°）",
          ok1 is True, msg1 or "")

    # R4 单端锚定的轻绳（同类通道）
    ok4, msg4 = rot_trial(pg, s, "rope_1", 90.0, "rope")
    s.chk("R4 ★**单端锚定**的轻绳：拖到 90° ⇒ 轴角 90.000（与弹簧同一条通道）",
          ok4 is True, msg4 or "")

    # R5 杆
    ok5, msg5 = rot_trial(pg, s, "rod", 90.0, "rod")
    s.chk("R5 ★**杆**：拖到 90° ⇒ 90.000（杆的朝向就是 B.th，本来就是精确的）",
          ok5 is True, msg5 or "")

    # R6 两端都锚定的弹簧没有旋转手柄（规格）
    pg.evaluate(JS_BUILD, "spring_2")
    pg.wait_for_timeout(300)
    hp = pg.evaluate(JS_HOVER_PT)
    pg.mouse.move(round(hp["x"]), round(hp["y"]))
    pg.wait_for_timeout(300)
    s.chk("R6 规格：**两端都锚定**的弹簧**不出现**旋转手柄（几何由宿主决定，改它没有意义）",
          pg.evaluate("()=>document.getElementById('handle').classList.contains('on')") is False,
          "handleOn=%s" % pg.evaluate("()=>document.getElementById('handle').classList.contains('on')"))

    s.chk("R7 全程无 JS 异常", not errs, "pageerrors=%s" % errs[:2])
    print("R143GROT_ALL_OK:", not s.failed)
