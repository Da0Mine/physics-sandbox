# -*- coding: utf-8 -*-
"""_diag_r361_qhole.py —— R132-9y/z 守卫：q 赋予（空心形状 + 孤儿宿主）。

## 用户原话（2026-10-03）
> 「还有那个 q 的赋予问题还是没有解决」

## 两条根因
**R132-9y —— 空心形状里丢 q 找不到目标**：
  `findSolidBodyAt` 用 `Matter.Query.point` 判「在碰撞多边形内部」，而**空心形状**（圆环/空心多边形）
  的碰撞多边形就是那圈墨迹围成的环 ⇒ **环心是空的**；兜底 `distToHost` 量「到墨迹的距离」
  （环心 ≈ 一个半径 ≫ 22px 容差）⇒ 找不到目标 ⇒ q 走 `spawnField('q')` 退化成场源体
  （用户原话「变成只有碰撞箱的字符、赋予不了」）。
  修：补一层「**闭合形状凸包**内（含 22px 容差）」= `bodyFillHit`。笔画（开链）不参与。
**R132-9z —— 面板 q 右键后留下孤儿宿主**：
  面板态右键走 `promoteFreeLetter(d)` 造临时宿主、**立刻从 `bodies[]` 摘掉**，却仍挂在 `d.body`
  ⇒ `promoteFreeLetter` 开头 `if(d.body)return d.body;` 会让**下次右键复用这个已摘除的宿主**。
  实测：改前右键一次后 `qO.hasBody` 变 true。修：菜单照常用 B2，但立刻 `d.body=null`。

## 判据（真鼠标链路）
  H1 空心圆环**中心**丢 q ⇒ 目标 `charge` 有值（改前 undef）
  H2 同场景 ⇒ 场上**不出现** `kind='q'` 场源体（改前 nBodies 2 / kinds='W,q'）
  H3 面板 q 被右键（弹菜单）后 `qO.body` 不残留孤儿（改前 true）
  H4 零回归：实心方块 / 圆 / 手动画一圈
  H5 右键面板字符 ⇒ 菜单**不盖住**它（重叠 0px²、字符中心仍命中自身）
  H6 **菜单开着**就把 q 拖到物体上 ⇒ 仍能赋予（改前：拖拽根本没启动）
  H7 **手绘开放笔画**（V/C 形，质心离墨迹 >22px）落 q 在质心 ⇒ 仍能赋予
     （录屏 `rec_2026-10-03-03-54-59.json`：目标是 `s:'poly'` 笔画、体心 (580,563.7)，
      落点离体心 5~16px；旧判据只认「离墨迹≤22px」⇒ 找不到目标 ⇒ 静默变场源体）
  H8 **场源体不漂移**：q 丢在空处生成的场源体**必须停在松手点**（改前继承鼠标速度、一路滑行，
     4 帧就偏 27px、几十帧后偏 45~58px ⇒ 就是「明明放在物体上却偏了」）
  H9 **抓场源体丢到物体上 = 赋予**（画布上那个 q 是 body 不是字符 ⇒ 改前松手只重新摆位、毫无反应）
  H4d **电荷白名单**（用户 2026-10-03 收窄范围）：矩形/圆形/三角形**器件**可赋；圆环/手绘笔画不可赋
  ★注意：**「真参数」契约（a=qE/m 的 q、m 真的进公式）目前只有独立探针
    `_tmp_r389_realparam.py` 验过，尚未成为本守卫的判据**（H11 的夹具还要调）。
  H10 **下游**：预设矩形器件赋电荷后 ①参数面板出现 `wcharge` 行 ②放进 E 场里**真的被推动**
      （改前力的量级只有 `fx=0.003` ⇒ 物体只得到 ~5.7px/s²，被地面摩擦 208px/s² 吃掉）
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import dock_center  # noqa: E402
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

OK, F = [], []


def chk(name, cond, info=""):
    print(("  OK   " if cond else "  FAIL ") + name + (("  " + info) if info else ""))
    (OK if cond else F).append(name)


FIX = r"""(o)=>{
  /* 档位参数三种形态：字符串（'rect'/'circle'/'ring'/'loop'）／点集数组／对象 */
  if(typeof o==='string')o={shape:o};
  if(Array.isArray(o))o={shape:'poly',closed:false,pts:o};
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  for(var j=freeL.length-1;j>=0;j--){try{killLetter(freeL[j]);}catch(e){}}
  TIME_SCALE=1;ensureMatter();
  var want=(o.shape==='loop')?'rect':o.shape;
  /* ★★R132-9zr **仪器自伤修正**：原来这里 `oo.shape=want` 把**被测的那个值**
     （`shapeOutline` 返回的 `shape` 标识）由夹具**强制覆盖** ⇒ 产品里 `shapeOutline('rect'/'tri')`
     返回 `'poly'`（两者都没身份）时，守卫照样全绿 —— 「守卫绿、产品坏」的原因就在这里。
     ⇒ 改成**用 shapeOutline 的真实返回**：`oo.shape=r.shape`。 */
  var pts,r0,oo;
  if(o.shape==='stroke'){
    /* 手绘**开链**笔画（画笔随手划线）：与预设器件必须能区分开 ⇒ shape 走 'poly'、closed=false */
    pts=[[500,300],[560,430],[620,300]];
    oo={shape:'poly',closed:false,rad:50};
  }else{
    if(o.pts){pts=o.pts;r0={shape:want};}
    else{r0=shapeOutline((o.shape==='loop')?'rect':o.shape,560,350,660,450);pts=r0.pts;}
    oo={shape:r0.shape,rad:o.rad||r0.rad||50,
        closed:(o.closed!==undefined?o.closed:(o.shape!=='loop'))};
  }
  /* 「loop」＝手动画一圈但**没标 closed**（产品里画形状工具都是 closed，
     这条测的是用户拿画笔自己围一圈的情况）⇒ 首尾点重合 ⇒ 应按「视觉上围起来了」处理 */
  if(o.shape==='loop')pts=pts.concat([pts[0]]);
  var T=mkBoundary(pts,oo);
  Matter.Sleeping.set(T.mb,false);
  window.__T=T;
  return {ok:true,shape:want,pts:(T.pts||[]).length,closed:!!T.closed,
          Tx:+T.x.toFixed(1),Ty:+T.y.toFixed(1),
          cx:+T.x.toFixed(1),cy:+T.y.toFixed(1)};}"""

TGT = r"""()=>{var T=window.__T;
  return {charge:(T&&T.charge!==undefined)?T.charge:('undef'),
          nBodies:bodies.length,
          kinds:bodies.map(function(b){return b.kind;}).join(',')};}"""


def drag_q_to_center(pg, r):
    c = dock_center(pg, "q")
    if not c:
        return {"err": "no q"}
    t = pg.evaluate("()=>[window.__T.x,window.__T.y]")
    pg.mouse.move(c[0], c[1])
    pg.wait_for_timeout(60)
    pg.mouse.down()
    pg.wait_for_timeout(60)
    pg.mouse.move((c[0] + t[0]) / 2, (c[1] + t[1]) / 2, steps=14)
    pg.mouse.move(t[0], t[1], steps=14)
    pg.wait_for_timeout(90)
    pg.mouse.up()
    pg.wait_for_timeout(220)
    r.tick(8)
    return pg.evaluate(TGT)


def drop_q_on_empty(pg, r, at=(1106, 376)):
    """把面板 q 丢到空处 ⇒ 生成场源体；返回松手点。"""
    c = dock_center(pg, "q")
    pg.mouse.move(c[0], c[1]); pg.wait_for_timeout(60)
    pg.mouse.down(); pg.wait_for_timeout(60)
    pg.mouse.move((c[0] + at[0]) / 2, (c[1] + at[1]) / 2, steps=12)
    pg.mouse.move(at[0], at[1], steps=12); pg.wait_for_timeout(90)
    pg.mouse.up(); pg.wait_for_timeout(240)
    r.tick(8)
    return {"at": list(at)}


def right_click_panel_q(pg, r):
    c = dock_center(pg, "q")
    pg.mouse.click(c[0], c[1], button="right")
    pg.wait_for_timeout(280)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(150)
    pg.mouse.click(300, 780)
    pg.wait_for_timeout(200)
    r.tick(4)
    return pg.evaluate("()=>({state:qO.state,hasBody:!!qO.body,nBodies:bodies.length})")


def main():
    print("=" * 100)
    print("_diag_r361_qhole —— R132-9y/z：q 赋予（空心形状命中 + 孤儿宿主）")
    print("=" * 100)
    with Rig(html=HTML, viewport=(1400, 900)) as r:
        pg = r.page
        # H1 / H2：空心圆环中心丢 q
        print("[setup ring] %s" % r.build(FIX, "ring"))
        g = drag_q_to_center(pg, r)
        # ★R132-9zl 判据**显式更新**（用户 2026-10-03：「我缩小范围，只有矩形，圆形，三角形
        #   这几个能赋予电荷 q」）：**圆环（ring）不在白名单** ⇒ q 不再赋给它，而是照旧
        #   变成场源体。H1 的原意（"环心里丢 q 要能赋上"）由「白名单内的形状」那条覆盖。
        chk("H1 圆环**不在**电荷白名单 ⇒ q 不赋给它（用户 2026-03 收窄范围的要求）",
            g.get("charge") in (None, "undef"),
            "charge=%s kinds=%s（白名单 = rect/circle/tri）" % (g.get("charge"), g.get("kinds")))
        chk("H2 圆环场景下 q 走场源体兜底（不静默消失、也不并进物体）",
            "q" in str(g.get("kinds")) and g.get("nBodies") == 2,
            "kinds=%s nBodies=%s" % (g.get("kinds"), g.get("nBodies")))
        # H3：面板 q 右键后不留孤儿宿主
        print("[setup rect] %s" % r.build(FIX, "rect"))
        st = right_click_panel_q(pg, r)
        chk("H3 面板 q 被右键后 `qO.body` 不残留孤儿宿主", st.get("hasBody") is False,
            "state=%s hasBody=%s（改前 true ⇒ 下次右键会复用已摘除的宿主）"
            % (st.get("state"), st.get("hasBody")))
        # H4：实心形状零回归
        print("[setup rect] %s" % r.build(FIX, "rect"))
        a1 = drag_q_to_center(pg, r)
        chk("H4a 零回归：实心方块中心丢 q ⇒ charge=1、场上只有它", a1.get("charge") == 1
            and a1.get("nBodies") == 1, "charge=%s kinds=%s" % (a1.get("charge"), a1.get("kinds")))
        print("[setup circle] %s" % r.build(FIX, "circle"))
        a2 = drag_q_to_center(pg, r)
        chk("H4b 白名单内的**圆**：中心丢 q ⇒ charge=1、场上只有它", a2.get("charge") == 1
            and a2.get("nBodies") == 1, "charge=%s kinds=%s" % (a2.get("charge"), a2.get("kinds")))
        # H4c：**手动画一圈**（首尾重合但没标 closed）的框，中心丢 q 也要能赋上
        print("[setup loop] %s" % r.build(FIX, "loop"))
        a3 = drag_q_to_center(pg, r)
        chk("H4c 手动画一圈（首尾重合、**没标 closed**）的框：中心丢 q 也能赋上",
            a3.get("charge") == 1 and a3.get("nBodies") == 1,
            "charge=%s kinds=%s" % (a3.get("charge"), a3.get("kinds")))
        # ---- R132-9za：右键弹出的菜单**盖住刚被右键的字符** ⇒ 紧接着抓它拖出去的那一下
        #      pointerdown 被菜单吃掉 ⇒ 拖拽根本没开始 ⇒「这个字符无法赋予」（与目标物体无关）。
        for ch in ("q", "m", "E"):
            c = dock_center(pg, ch)
            if not c:
                continue
            pg.mouse.click(c[0], c[1], button="right")
            pg.wait_for_timeout(260)
            d = pg.evaluate("""(ch)=>{var e=null,al=document.querySelectorAll('#panel .char');
                for(var i=0;i<al.length;i++){if((al[i].textContent||'').trim()===ch){e=al[i];break;}}
                if(!e)return {err:'miss'};
                var m=document.getElementById('menu');if(!m)return {err:'noMenu'};
                var a=e.getBoundingClientRect(),b=m.getBoundingClientRect();
                var w=Math.max(0,Math.min(a.right,b.right)-Math.max(a.left,b.left));
                var h=Math.max(0,Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top));
                var el=document.elementFromPoint(a.left+a.width/2,a.top+a.height/2);
                return {overlap:Math.round(w*h),
                        onTop:el?((el.id||el.className||el.tagName)+''):'null',
                        menu:[Math.round(b.left),Math.round(b.top),Math.round(b.width),Math.round(b.height)]};}""", ch)
            pg.keyboard.press("Escape"); pg.wait_for_timeout(120)
            pg.mouse.click(1000, 800); pg.wait_for_timeout(170)
            chk("H5 右键面板 %s ⇒ 菜单**不盖住**这个字符（重叠 0px²、字符中心仍是它自己）" % ch,
                d.get("overlap") == 0 and str(d.get("onTop", "")).find("char") >= 0,
                "重叠=%s 字符中心命中=%s 菜单=%s" % (d.get("overlap"), d.get("onTop"), d.get("menu")))
        # ---- R132-9zb：手绘**开放笔画**（V/C 形），q 落在**质心**（离墨迹 >22px）
        STROKES = {"V形": [[500, 300], [560, 430], [620, 300]],
                   "C形": [[640, 320], [560, 300], [520, 360], [520, 420], [560, 470], [640, 450]]}
        for tag, pts in STROKES.items():
            info = r.build(FIX, pts)
            g = drag_q_to_center(pg, r)
            # ★R132-9zl：白名单只有 rect/circle/tri ⇒ **手绘开放笔画不再接受电荷**
            chk("H7 手绘 %s 开放笔画：**不**接受电荷（白名单外 ⇒ 走场源体兜底）" % tag,
                g.get("charge") in (None, "undef"),
                "体心=(%.0f,%.0f) charge=%s kinds=%s" % (info.get("cx", 0), info.get("cy", 0),
                                                        g.get("charge"), g.get("kinds")))
        # ---- R132-9zl：电荷白名单（矩形/圆形/三角形 可赋；手绘笔画/圆轨 不可）
        for tag, shp in (("矩形", "rect"), ("圆形", "circle"), ("三角形", "tri"),
                         ("手绘笔画", "stroke")):
            info2 = r.build(FIX, shp)
            gg = drag_q_to_center(pg, r)
            want = (tag in ("矩形", "圆形", "三角形"))
            got = gg.get("charge") not in (None, "undef")
            chk("H4d 电荷白名单：%s %s被赋予电荷" % (tag, "" if want else "不"),
                got == want, "charge=%s kinds=%s" % (gg.get("charge"), gg.get("kinds")))
        # ---- R132-9zq：预设矩形器件赋电荷后的**下游**（面板读数 + E 场受力）
        info3 = r.build(FIX, "rect")
        st3 = drag_q_to_center(pg, r)
        chk("H10a 预设矩形器件：赋电荷成功且参数面板出现 `wcharge` 行",
            st3.get("charge") not in (None, "undef") and
            pg.evaluate("()=>{try{openParams(window.__T,null);}catch(e){return false;}"
                        "var ok=false;for(var i=0;i<paramRows.length;i++)"
                        "if(paramRows[i].spec.key==='wcharge')ok=true;"
                        "try{closeParams();}catch(e2){}return ok;}"),
            "charge=%s" % st3.get("charge"))
        # ★H10b 必须**去摩擦**再量加速度：带摩擦时 1/4 的力也能推动（改前那份也能过 ⇒ 没牙），
        #   去掉摩擦后加速度直接等于场给的加速度，1× 与 1/4× 一目了然。
        # ★★测量设计（两次踩坑换来的）：
        #  ① 带摩擦量不出来（1/4 的力也推得动 ⇒ 改前也绿，没牙）⇒ **wFrict=0 去摩擦**；
        #  ② 用满场强量不出来 —— 1× 时 6 帧就到 **1500px/s 速度上限**（x 匀速、a 读成 0），
        #  20 帧时撞右墙（a 读成 **−4500**）⇒ 把场强乘一个**小倍率** `eacc=0.05`
        #  ⇒ 目标加速度 75px/s²，20 帧内既不到上限也不撞墙。 */
        pg.evaluate("()=>{window.__T.wFrict=0;applyWFrict(window.__T);window.__T.qsign=1;"
                    "var f=spawnField('E',window.__T.x-120,window.__T.y,0,0);"
                    "f.eacc=0.05;return 1;}")
        r.tick(6)
        _v0 = pg.evaluate("()=>+window.__T.vx.toFixed(2)")
        _x0b = pg.evaluate("()=>window.__T.x")
        r.tick(20)
        _v1 = pg.evaluate("()=>+window.__T.vx.toFixed(2)")
        _x1b = pg.evaluate("()=>window.__T.x")
        _a = (_v1 - _v0) / (20 / 60.0)
        _want = pg.evaluate("()=>E_FIELD_ACC*0.05")
        chk("H10b 带电预设矩形在 E 场里的**加速度 ≈ 场给的值**（0.5×~1.5×；去摩擦 + eacc=0.05 小倍率）",
            0.5 * _want <= _a <= 1.5 * _want,
            "实测 a=%.0f px/s² vs E_FIELD_ACC=%s（比值 %.2f；x %.1f→%.1f，墙在 %s——未撞墙才算）"
            % (_a, _want, _a / _want, _x0b, _x1b, pg.evaluate("()=>W-20")))
        # ---- R132-9zh/9ze：场源体的落点与「抓场源体丢到物体上」
        r.build(FIX, "rect")
        rc = drop_q_on_empty(pg, r)          # 面板 q → 空处 ⇒ 生成场源体
        print("[setup 空处] %s" % rc)
        d0 = pg.evaluate("()=>{for(var i=0;i<bodies.length;i++){var b=bodies[i];"
                         "if(b.kind==='q')return {x:+b.x.toFixed(1),y:+b.y.toFixed(1)};}return null;}")
        r.tick(45)
        d1 = pg.evaluate("()=>{for(var i=0;i<bodies.length;i++){var b=bodies[i];"
                         "if(b.kind==='q')return {x:+b.x.toFixed(1),y:+b.y.toFixed(1)};}return null;}")
        drift = (abs(d1["x"] - rc["at"][0]) + abs(d1["y"] - rc["at"][1])) if (d0 and d1) else 999
        chk("H8 场源体**停在松手点**不漂移（45 帧后总位移 ≤2px）",
            d0 is not None and d1 is not None and drift <= 2.0,
            "松手点=%s 建体=%s 45帧后=%s 总位移=%.1fpx" % (rc["at"], d0, d1, drift))
        # 抓住场源体丢到矩形上 ⇒ 应赋予并清掉场源体
        t = pg.evaluate("()=>[window.__T.x,window.__T.y]")
        c2 = dock_center(pg, "q")
        pg.mouse.move(d1["x"], d1["y"]); pg.wait_for_timeout(60)
        pg.mouse.down(); pg.wait_for_timeout(60)
        pg.mouse.move((d1["x"] + t[0]) / 2, (d1["y"] + t[1]) / 2, steps=12)
        pg.mouse.move(t[0], t[1], steps=12); pg.wait_for_timeout(90)
        pg.mouse.up(); pg.wait_for_timeout(240); r.tick(12)
        g = pg.evaluate(TGT)
        chk("H9 抓**场源体**丢到物体上 ⇒ 真的赋予（并清掉场源体）",
            g.get("charge") not in (None, "undef") and "q" not in str(g.get("kinds")),
            "charge=%s kinds=%s nBodies=%s" % (g.get("charge"), g.get("kinds"), g.get("nBodies")))
        # H6：**菜单开着**就直接把 q 拖到物体上（改前这一步拖拽根本不会启动）
        for shape in ("rect", "circle"):
            print("[setup %s] %s" % (shape, r.build(FIX, shape)))
            c = dock_center(pg, "q")
            pg.mouse.click(c[0], c[1], button="right"); pg.wait_for_timeout(280)
            g = drag_q_to_center(pg, r)
            chk("H6 菜单**开着**就把 q 拖到 %s 上 ⇒ 仍能赋予（改前：拖拽没启动）" % shape,
                g.get("charge") not in (None, "undef"),
                "charge=%s kinds=%s" % (g.get("charge"), g.get("kinds")))
            pg.keyboard.press("Escape"); pg.wait_for_timeout(120)
            pg.mouse.click(1000, 800); pg.wait_for_timeout(170)
    print("-" * 100)
    print("小计：OK=%d  FAIL=%d" % (len(OK), len(F)))
    if F:
        print("失败项：" + repr(F))
    print("R361_ALL_OK: %s" % (len(F) == 0))
    print("DIAG_R361_DONE")


main()
