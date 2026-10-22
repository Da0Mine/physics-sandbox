# -*- coding: utf-8 -*-
"""_probe_r97.py —— R97 验收：让「从器件面板拖出来的弹簧」与「k 和 x 拼出来的弹簧」默认参数一致；
   并把器件 chip 的中文名改成 title 悬浮提示。

用户 R97 原话（本条相关的两句）：
  「还有那个弹簧拖出来的应该要和那个拼出来的参数一致」
  「且直接用弹簧当做图标，不要再在按钮上写一个弹簧，鼠标悬浮时出现弹簧字样即可」

━━ 先量后改（`_diag_r97_sprparam.py` 实测，两条路径逐字段对比 48 个字段）━━━━━━━━━━━━━━━
  差异 10 个，其中**只有 1 个是独立参数**：
    · `len`  kx=110（= `clamp(两字母间距,110,340)` 的**下限**） vs 面板=170（旧的 SPR_SPAWN_LEN）
    · `cur`/`hw`/`th`/`_ax`/`_ay`/`x`/`y` —— 全是 len 与落点的**派生量**
    · `pop`/`orbPulse` —— 落体动画标记（与 spawnWhole/copyBody 同源，有意保留）
  物理参数 `ks=50` / `bounc=0` / `mass=1` / `anc=[null,null]` **本来就逐字段相同**。
  ⇒ 修法 = 把 SPR_SPAWN_LEN 从 170 改成 110（= kx 拼接实际拿到的那一个）。

━━ 这一版钉住的契约 ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

组 A（★本轮核心：两条入口的默认参数一致）：
  A1 用**真实鼠标手势**把 k 和 x 拼成弹簧 ⇒ 它的 len == SPR_SPAWN_LEN
     （即「拼出来的」与「面板放出来的」默认自然长度是同一个数）。
  A2 面板放出的弹簧 与 kx 拼出的弹簧，在**独立物理参数**上逐字段相同：
     len / ks / bounc / mass / anc 两两相等。
  A3 派生量关系一致：两条路径都满足 `hw == len/2`、`cur == len`（原长、未接宿主）。
     ★ th / _ax / _ay / x / y 的差异只来自**落点方向与位置**，属观测量，不入判据（打印出来）。
  A4 负对照（防 A2 恒真）：两条路径的 `anc` 都必须是「两头都没接上」，且 `ks` 必须等于
     `SPR_KS_DEF` 而不是「随便一个相等的数」—— 即 A2 比的是**具体值**，不是「两边都 undefined」。

组 B（chip 呈现：只有图标，名字走悬浮）：
  B1 chip 内**有且仅有一个 svg**、**可见文字为空**。
  B2 chip 的 title 含「弹簧」（悬浮时出现字样）。
  B3a/b/c ★R100② 重新定界后的契约（旧契约「两行按钮盒子逐条 CSS 相同」已被用户要求**故意打破**）：
     a) 器件图标放大到 30px，且横向占按钮 ≥55%（「大半个按钮」）；
     b) 形状行**一字未动**（svg 16px / padding 9px / stroke 2.2）—— 这是回归保护；
     c) 同构的其余部分仍逐项相同（高/圆角/gap），差异集合**恰好** = {paddingLeft, svgW}。
     ⚠ 量法：两行互斥，必须**各自展开时量各自可见的那个**（§29.5 / §32.4）。
  B4 负对照：形状行 chip 本来也没有可见文字 ⇒ 证明 B1 抓的是「器件行去掉了文字」这件事本身
     （若 B4 不成立，说明 B1 是在量一个整个子行都恒真的性质）。

组 C（派生入口跟着走）：
  C1 落点虚影的**起止点** == 落点 ± SPR_SPAWN_LEN/2（虚影长度不许写死第二个常数）。

组 E（卫生）：
  E9 全程无 JS 异常。

━━ 能力体检（旧基线）━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
`typeof SPR_SPAWN_LEN==='undefined'` / 没有 [data-device="spring"] / 没有 [data-tool="device"]
⇒ 整组**大声 SKIP**（并把体检到的实测值原样打出来），绝不 Traceback、绝不假绿。

━━ 本探针**不**覆盖的东西（有意为之）━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
**图标本身长什么样**。「器件」类别按钮的图标没有机器判据（见 INVARIANTS §30.2；试过的
「类别图标 ≠ chip 图标」是白测）。候选图与最终选型都靠 `_r97_icon_candidates.html` +
`_shot_r97_icons.py` 出图**人眼核对**。别在下一轮再给它补一条假判据。

用法： D:/python3.12.1/python.exe _probe_r97.py [index.html]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite, dock_center

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
print("=" * 122)
print("R97 验收 —— 器件弹簧默认参数 vs kx 拼接一致；器件 chip 名称改走悬浮提示    基线 = %s" % HTML)
print("=" * 122)

VW, VH = 1400, 900
P_PANEL = (700, 300)          # 面板点选放出的落点
P_GHOST = (820, 430)          # 拖出虚影的落点

# ---- 页面内只读观测器 ------------------------------------------------------------------
SPR_JS = """()=>{
  var a=bodies.filter(function(b){return b.kind==='S'&&!b.dead;});
  return a.map(function(b){
    return {x:+b.x.toFixed(3),y:+b.y.toFixed(3),len:b.len,cur:+b.cur.toFixed(3),
            ks:b.ks,bounc:b.bounc,mass:b.mass,hw:+b.hw.toFixed(3),th:+b.th.toFixed(5),
            e0:[+b.e0.x.toFixed(2),+b.e0.y.toFixed(2)],e1:[+b.e1.x.toFixed(2),+b.e1.y.toFixed(2)],
            anc:[b.anc[0],b.anc[1]]};
  });
}"""

FEAT_JS = """()=>({spawn:(typeof SPR_SPAWN_LEN!=='undefined')?SPR_SPAWN_LEN:null,
                   ksDef:(typeof SPR_KS_DEF!=='undefined')?SPR_KS_DEF:null,
                   chip:!!document.querySelector('#dsub [data-device="spring"]'),
                   btn:!!document.querySelector('#trow [data-tool="device"]'),
                   tsub:!!document.querySelector('#tsub .tbtn'),
                   ghost:(typeof drawDeviceGhost==='function')})"""

CHIP_JS = """()=>{
  var b=document.querySelector('#dsub [data-device="spring"]');
  if(!b)return null;
  var r=b.getBoundingClientRect();
  var cs=getComputedStyle(b);
  var s=b.querySelector('svg');
  return {cx:r.x+r.width/2,cy:r.y+r.height/2,title:b.getAttribute('title')||'',
          visible:b.textContent.trim(),svgs:b.querySelectorAll('svg').length,
          box:[cs.width,cs.height,cs.paddingLeft,cs.paddingRight,cs.borderRadius,cs.gap],
          usedW:+r.width.toFixed(2),usedH:+r.height.toFixed(2),
          svgW:s?getComputedStyle(s).width:null,svgH:s?getComputedStyle(s).height:null,
          sw:s?s.getAttribute('stroke-width'):null};
}"""

SHAPECHIP_CSS = """()=>{
  var b=document.querySelector('#tsub .tbtn');
  if(!b)return null;
  var cs=getComputedStyle(b);
  var r=b.getBoundingClientRect();
  var s=b.querySelector('svg');
  // 形状行按钮里有可见文字吗？（rect/circle 那些 chip 的 label 是否真的都是图标）
  return {visible:b.textContent.trim(),box:[cs.width,cs.height,cs.paddingLeft,cs.paddingRight,
          cs.borderRadius,cs.gap],
          usedW:+r.width.toFixed(2),usedH:+r.height.toFixed(2),
          svgW:s?getComputedStyle(s).width:null,svgH:s?getComputedStyle(s).height:null,
          sw:s?s.getAttribute('stroke-width'):null};
}"""


def drag_letter(pg, ch, tx, ty):
    p = dock_center(pg, ch)
    if p is None:
        print("   !! 面板里没有 '%s'" % ch)
        return False
    pg.mouse.move(p[0], p[1]); pg.mouse.down()
    pg.mouse.move((p[0] + tx) / 2, (p[1] + ty) / 2, steps=8)
    pg.mouse.move(tx, ty, steps=8); pg.wait_for_timeout(40); pg.mouse.up()
    pg.wait_for_timeout(1200)          # 等它滑停（见 _verify_r57.py drag_letter 的说明）
    return True


def drop_on_free(pg, ch, other):
    base = pg.evaluate("""(c)=>{var d=freeL.filter(function(q){return q.ch===c;})[0];
      if(!d)return null;var r=d.el.getBoundingClientRect();
      return [r.x+r.width/2,r.y+r.height/2];}""", other)
    if base is None:
        print("   !! 画布上没有自由的 '%s'" % other)
        return False
    return drag_letter(pg, ch, base[0] + 30, base[1])


with Suite(viewport=(VW, VH), html=HTML) as s:
    pg = s.page
    pg.goto(s.url)
    pg.wait_for_timeout(900)

    # ---- 能力体检 -------------------------------------------------------------------
    feat = pg.evaluate(FEAT_JS)
    print("\n能力体检：%s" % feat)
    if not (feat["spawn"] is not None and feat["chip"] and feat["btn"] and feat["ghost"]):
        print("SKIP 本基线没有 R96/R97 的器件入口（缺 SPR_SPAWN_LEN / 器件 chip / 器件按钮）")
        print("     实测值：%s" % feat)
        print("     整组不跑 —— 这是能力缺失，不是产品回归。")
        print("R97_ALL_OK: True   (SKIP)")
        raise SystemExit(0)
    SPAWN = feat["spawn"]

    pg.evaluate("()=>{window.__G=GRAV;GRAV=0;}")     # 关重力：本轮测参数，不测落体

    # ================================ 组 A 两条入口参数一致 =========================
    print("\n---- 组 A 两条入口的默认参数一致（★本轮核心契约）----")
    pg.evaluate("()=>clearAll()"); pg.wait_for_timeout(350)
    # A 臂：真实手势拼 kx
    drag_letter(pg, 'k', 560, 380)
    drop_on_free(pg, 'x', 'k')
    kx = pg.evaluate(SPR_JS)
    s.chk("A1 用真实手势把 k 和 x 拼出来 ⇒ len == SPR_SPAWN_LEN（两条路径默认长度是同一个数）",
          len(kx) == 1 and kx[0]["len"] == SPAWN,
          "kx.len=%s SPR_SPAWN_LEN=%s" % (kx[0]["len"] if kx else None, SPAWN))

    # B 臂：面板点选放出
    pg.evaluate("()=>clearAll()"); pg.wait_for_timeout(350)
    pg.click("#ttoggle"); pg.wait_for_timeout(150)
    pg.click('#trow [data-tool="device"]'); pg.wait_for_timeout(150)
    pg.mouse.click(P_PANEL[0], P_PANEL[1]); pg.wait_for_timeout(300)
    pn = pg.evaluate(SPR_JS)

    if len(kx) == 1 and len(pn) == 1:
        A, B = kx[0], pn[0]
        fields = ["len", "ks", "bounc", "mass", "anc"]
        diff = [(f, A[f], B[f]) for f in fields if A[f] != B[f]]
        s.chk("A2 独立物理参数逐字段相同（len/ks/bounc/mass/anc）",
              not diff, "A=%s\n        B=%s\n        diff=%s"
              % ({f: A[f] for f in fields}, {f: B[f] for f in fields}, diff if diff else "无"))
        s.chk("A3 派生量关系一致：两条路径都 hw==len/2 且 cur==len（原长、未接宿主）",
              abs(A["hw"] - A["len"] / 2) < 1e-6 and abs(A["cur"] - A["len"]) < 1e-6
              and abs(B["hw"] - B["len"] / 2) < 1e-6 and abs(B["cur"] - B["len"]) < 1e-6,
              "A: hw/len=%.4f cur-len=%.4f | B: hw/len=%.4f cur-len=%.4f"
              % (A["hw"] / A["len"], A["cur"] - A["len"], B["hw"] / B["len"], B["cur"] - B["len"]))
        s.chk("A4 负对照：比的是**具体值** —— 两端都未接（anc 全 null）且 ks == SPR_KS_DEF",
              A["anc"] == [None, None] and B["anc"] == [None, None]
              and A["ks"] == feat["ksDef"] and B["ks"] == feat["ksDef"],
              "anc A=%s B=%s | ks A=%s B=%s SPR_KS_DEF=%s"
              % (A["anc"], B["anc"], A["ks"], B["ks"], feat["ksDef"]))
        print("        （观测量，不入判据）落点/方向差异：A.x=%.1f A.y=%.1f th=%.5f | B.x=%.1f B.y=%.1f th=%.5f"
              % (A["x"], A["y"], A["th"], B["x"], B["y"], B["th"]))
    else:
        s.chk("A2 独立物理参数逐字段相同（len/ks/bounc/mass/anc）", False,
              "有一臂没造出弹簧：kx=%d 面板=%d" % (len(kx), len(pn)))
        s.chk("A3 派生量关系一致：两条路径都 hw==len/2 且 cur==len（原长、未接宿主）", False, "同上")
        s.chk("A4 负对照：比的是具体值", False, "同上")

    # ================================ 组 B chip 呈现 ==============================
    print("\n---- 组 B chip 呈现（只有图标，名字走悬浮提示）----")
    chip = pg.evaluate(CHIP_JS)
    s.chk("B1 器件 chip 内**有且仅有一个 svg**、**可见文字为空**",
          chip is not None and chip["svgs"] == 1 and chip["visible"] == "",
          "svg数=%s 可见文字=%r" % (chip["svgs"], chip["visible"]) if chip else "chip 不存在")
    s.chk("B2 chip 的 title 含「弹簧」（悬浮时出现字样）",
          chip is not None and "弹簧" in chip["title"],
          "title=%r" % (chip["title"] if chip else None))
    # ★尺子自身的坑（R97 实测 / §29.5 / §32.4）：#tsub 与 #dsub 是**互斥**的，量 #tsub 时它正好
    #   是隐藏的 —— getComputedStyle 对隐藏元素返回**指定值**（width:'auto'）而不是用后值，
    #   getBoundingClientRect 更是全 0。⇒ 判据必须**各自展开时量各自可见的那个**。
    # ① 器件行此刻是展开的 ⇒ `chip` 已在上面（器件展开状态下）量过，用后值可用。
    # ② 打开形状行（#dsub 会自动收起）⇒ 在**它可见时**量形状行。
    pg.click('#trow [data-tool="shape"]'); pg.wait_for_timeout(250)
    sc = pg.evaluate(SHAPECHIP_CSS)
    # ★ R100② 重新定界（2026-09-19）-----------------------------------------------------------------
    # 旧判据是「器件行与形状行的按钮盒子**逐条** CSS 相同」。R100② 的用户要求
    #   「还有器件里面的这些图标也太小了吧，你好歹要占按钮的大半位置吧？」
    # **故意打破**了它（器件图标 16→30px，按钮 46→48px）。按纪律「新要求放宽旧判据时，
    # 先查更早的显式用户要求，再把适用面重新定界」—— 不是删掉，而是把契约改写成：
    #   ① 器件图标**真的放大了**，且占按钮「大半」（横向 ≥55%）；
    #   ② 形状行**一字未动**（回归保护：svg 仍 16px / padding 仍 9px / stroke 仍 2.2）；
    #   ③ 「同构」剩下的那部分仍逐项相同（高 38 / 圆角 12 / gap 5），
    #      差异集合必须**恰好**等于本轮刻意改的两条 {paddingLeft, 图标尺寸}。
    # 实测（_tmp_css_measure.py，两行各自展开时量用后值）：
    #   器件 48×38 pad 8px svg 30px sw 1.8 | 形状 46×38 pad 9px svg 16px sw 2.2
    s.chk("B3a 器件图标放大到 30px 且占按钮大半（横向 ≥55%）",
          chip is not None and chip["svgW"] == "30px" and chip["svgH"] == "30px"
          and chip["usedW"] > 0 and float(chip["svgW"][:-2]) / chip["usedW"] >= 0.55,
          "svg=%s×%s 按钮用后宽=%.1f ⇒ 占比　%.1f%%"
          % (chip["svgW"] if chip else None, chip["svgH"] if chip else None,
             chip["usedW"] if chip else -1,
             100.0 * float(chip["svgW"][:-2]) / chip["usedW"] if chip and chip["usedW"] else -1))
    s.chk("B3b 形状行一字未动（svg 仍 16px / padding 仍 9px / stroke 仍 2.2）",
          sc is not None and sc["svgW"] == "16px" and sc["svgH"] == "16px"
          and sc["box"][2] == "9px" and sc["sw"] == "2.2",
          "svg=%s×%s padL=%s stroke=%s"
          % (sc["svgW"] if sc else None, sc["svgH"] if sc else None,
             sc["box"][2] if sc else None, sc["sw"] if sc else None))
    shared = ["height", "borderRadius", "gap"]
    diffKeys = []
    if chip is not None and sc is not None:
        # box = [width,height,paddingLeft,paddingRight,borderRadius,gap]
        if chip["box"][1] != sc["box"][1]: diffKeys.append("height")
        if chip["box"][4] != sc["box"][4]: diffKeys.append("borderRadius")
        if chip["box"][5] != sc["box"][5]: diffKeys.append("gap")
        if chip["box"][2] != sc["box"][2]: diffKeys.append("paddingLeft")
        if chip["svgW"] != sc["svgW"]: diffKeys.append("svgW")
    s.chk("B3c 同构部分仍逐项相同，差异恰好只有 padding 与图标尺寸",
          chip is not None and sc is not None
          and not [k for k in diffKeys if k in shared]
          and sorted(diffKeys) == ["paddingLeft", "svgW"],
          "共有属性差异=%s（必须为空）| 全部差异=%s（必须恰好 {paddingLeft, svgW}）"
          % ([k for k in diffKeys if k in shared], sorted(diffKeys)))
    pg.click('#trow [data-tool="device"]'); pg.wait_for_timeout(200)   # 收尾：回到器件行
    s.chk("B4 负对照：形状行 chip 本来也没有可见文字 ⇒ B1 抓的是「器件行去掉了文字」而非恒真",
          sc is not None and sc["visible"] == "",
          "形状行 chip 可见文字=%r" % (sc["visible"] if sc else None))

    # ================================ 组 C 虚影长度跟随 ============================
    print("\n---- 组 C 落点虚影的长度跟着 SPR_SPAWN_LEN 走 ----")
    pg.evaluate("()=>clearAll()"); pg.wait_for_timeout(250)
    pg.evaluate("""()=>{
      window.__pen={n:0,last:null};
      var mc=cvx.moveTo.bind(cvx),lc=cvx.lineTo.bind(cvx),sc2=cvx.stroke.bind(cvx);
      window.__penOn=true;
      cvx.moveTo=function(x,y){if(window.__penOn){window.__pen.cur=[[x,y]];}return mc(x,y);};
      cvx.lineTo=function(x,y){if(window.__penOn&&window.__pen.cur){window.__pen.cur.push([x,y]);}
        return lc(x,y);};
      cvx.stroke=function(){if(window.__penOn&&window.__pen.cur){window.__pen.n++;
        window.__pen.last=window.__pen.cur;window.__pen.cur=null;}return sc2();};
    }""")
    pg.wait_for_timeout(150)
    pg.evaluate("()=>setToolMode(null)"); pg.wait_for_timeout(80)   # 先归零，再武装一次（不受 B 段末尾状态影响）
    pg.click('#trow [data-tool="device"]')
    pg.wait_for_timeout(150)
    chip2 = pg.evaluate(CHIP_JS)
    okPen = False
    pen = None
    if chip2 and chip2["cx"] > 5:
        pg.mouse.move(chip2["cx"], chip2["cy"]); pg.wait_for_timeout(50)
        pg.mouse.down(); pg.wait_for_timeout(50)
        pg.mouse.move(chip2["cx"] + 40, chip2["cy"] + 40, steps=4); pg.wait_for_timeout(60)
        pg.mouse.move(P_GHOST[0], P_GHOST[1], steps=8); pg.wait_for_timeout(150)
        pen = pg.evaluate("()=>{window.__penOn=false;return {n:window.__pen.n,last:window.__pen.last};}")
        half = SPAWN / 2.0
        want0 = (P_GHOST[0] - half, P_GHOST[1])
        want1 = (P_GHOST[0] + half, P_GHOST[1])
        if pen["last"]:
            p0, p1 = pen["last"][0], pen["last"][-1]
            okPen = (abs(p0[0] - want0[0]) <= 1.2 and abs(p0[1] - want0[1]) <= 1.2
                     and abs(p1[0] - want1[0]) <= 1.2 and abs(p1[1] - want1[1]) <= 1.2)
        pg.mouse.up(); pg.wait_for_timeout(200)
    s.chk("C1 虚影起止点 == 落点 ± SPR_SPAWN_LEN/2（长度没写死第二个常数）",
          okPen, "want=(%s,%s)..(%s,%s) got=%s..%s strokes=%s"
          % (P_GHOST[0] - SPAWN / 2, P_GHOST[1], P_GHOST[0] + SPAWN / 2, P_GHOST[1],
             pen["last"][0] if pen and pen["last"] else None,
             pen["last"][-1] if pen and pen["last"] else None, pen["n"] if pen else None))

    # ================================ 组 E 卫生 =========================================
    print("\n---- 组 E 卫生 ----")
    s.chk("E9 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:3]))

    sr = s.skip_report()
    print("\nR97_ALL_OK: %s   SKIP=%s" % (not s.failed, sr))
    if s.failed:
        print("失败项：%s" % s.failed)
