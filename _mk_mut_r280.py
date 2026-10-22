# -*- coding: utf-8 -*-
"""R132-2 变异体验牙重建器。

★为什么重建：m1..m4 是在 **R132-2（吸收游离 v）之前** 的基线上生成的，
  它们的红线里会混进 A5b/A20 的假阳性 —— 这样"只打该打的判据"就没法证明。
  ⇒ 全部从**当前产品** `index.html`（R132-2）重新派生，每个只改一处。

跑完把 `_mut_r280/MUT_R280_ALL_OK: True` 打出来才算通过（每处锚点命中恰好 1 次）。
"""
import io, os, sys

SRC = "index.html"
OUT = "_mut_r280"

raw = io.open(SRC, "r", encoding="utf-8", newline="").read()

# (文件名, 锚点原文, 替换后, 变异意图)
MUTS = [
    ("m1_phase.html",
     "var dy=Math.sin(BOSS.platT*1.05+R.ph)*amp;",
     "var dy=Math.sin(BOSS.platT*1.05+0)*amp;",
     "三行上下相位全部同相（摘掉随机相位）⇒ 应打红 A13b"),
    ("m2_hold.html",
     "var BOSS_HOLD=8.0;",
     "var BOSS_HOLD=1.5;",
     "平台只停 1.5s ⇒ 应打红 A15"),
    ("m3_scroll.html",
     "  var target=2*W;                       // 墨迹总长目标 = 2 个视口宽（半行 + 一行 + 半行）",
     "  var target=4*W;   /* ★变异体 m3：式子长度不再自适应屏幕宽度 */",
     "式子长度不自适应（4 个视口宽）⇒ 应打红 A12b + A25"),
    ("m4_half.html",
     "var BOSS_LH=98;",
     "var BOSS_LH=16;",
     "行距缩到 16（远小于项盒高 100）⇒ 行序被挤坏 ⇒ 应打红 A14"),
    ("m6_ekkill.html",
     "    bossDissolveEk(Ek);",
     "    /* ★变异体 m6：不吸收 Ek（退回「公式单独挂在平台上方」的旧行为） */",
     "爆发时不吸收 Ek（它继续独立挂在平台上）⇒ 应打红 A21"),
    ("m7_scale.html",
     ".bossterm{display:inline-flex;align-items:center;flex:none;font-size:48px;color:#26221C;",
     ".bossterm{display:inline-flex;align-items:center;flex:none;font-size:19px;color:#26221C;",
     "平台字号退回 19px（用户抱怨的「你把它们缩小了」）⇒ 应打红 A24"),
    ("m8_nofracbar.html", "", "", "占位（下面单独构造）"),
    # ---- ★★R132-6 新增：A27/A28 的守卫必须有牙 ----
    ("m9_barnopop.html",
     """      var extra2=(B.pop&&B.pop>0)?popScale(B.pop):1;
      var scb=extra2*(B.sc||1)*(B.infl||1);
      if(TIME_SCALE<=0&&scb<0.6)scb=1;""",
     """      var extra2=1;   /* ★变异体 m9：分数线退回不乘 pop（用户抱怨的原貌） */
      var scb=extra2*(B.sc||1)*(B.infl||1);
      if(TIME_SCALE<=0&&scb<0.6)scb=1;""",
     "分数线退回只乘 B.sc（不随脉冲缩）⇒ 应打红 A27"),
    ("m10_slotnocent.html",
     """        var sK=(B.sc||1)>1e-9?(sc2/(B.sc||1)):1;
        place(g2,B.x+(s2.x-B.x)*sK+ox,B.y+(s2.y-B.y)*sK+oy,th2,sc2,true);""",
     """        var sK=1;   /* ★变异体 m10：字形中心不随尺寸同比 ⇒ 各自原地缩小 ⇒ 散架 */
        place(g2,B.x+(s2.x-B.x)*sK+ox,B.y+(s2.y-B.y)*sK+oy,th2,sc2,true);""",
     "字形中心不随尺寸同比缩放（散架）⇒ 应打红 A28"),
    # ---- ★★R132-7 新增：A29（公式菜单分数线零回归）的守卫必须有牙 ----
    #   ★为什么挑这个锚点：`mthHTML()` 是**所有** `.mfrac` 的唯一产地
    #     （菜单 `#fmgrid`、参数面板、boss 平台都走它）。删掉这根线，
    #     菜单立刻丢线（`fracInsertBars` 够不着非 boss 路径）；
    #     而 boss 平台因为 `fracInsertBars` 有**幂等兜底**会补回来 ⇒ A26 仍绿。
    #     ⇒ 这是一个**只打 A29** 的干净变异体（正好证明 A29 覆盖的是独有盲区）。
    ("m11_nomenubar.html",
     "'<span class=\"fracbar\"></span>'+",
     "''+   /* ★变异体 m11：mthHTML 不再输出分数线 ⇒ 公式菜单丢线 */",
     "mthHTML 不输出 .fracbar ⇒ 应打红 A29（菜单分数线丢失）"),
    # ---- ★★R132-9 新增：模型换成「同一条条带铺两行 + 跨行传送」后的守卫必须有牙 ----
    #   m12 打「跨行相位」这条**机制**：行 k 的平移量退回不叠加 k·W
    #       ⇒ A12（解析：tx[k] ≡ tx[0]+k·W）与 A30（行为：同一项在两行的两处必须差一个行宽）
    #         两条同时红 —— 它们量的是同一件事的两个面（机制 / 行为），不是连带假红。
    ("m12_rowphase.html",
     "    R.track.style.transform='translate3d('"
     "+(((BOSS.x0||0)-i*W+BOSS_PAD_X)).toFixed(2)+'px,0,0)';",
     "    R.track.style.transform='translate3d('"
     "+((BOSS.x0||0)+BOSS_PAD_X).toFixed(2)+'px,0,0)';   /* ★变异体 m12：行间不叠加行宽 */",
     "行间相位关系被破坏（每行都用同一个 x0）⇒ 应打红 A12 + A30"),
    ("m13_anchor.html",
     "  BOSS.x0=x0;              // ★首行起点（让第 1 项居中）",
     "  BOSS.x0=0;   /* ★变异体 m13：不做居中补偿 ⇒ ½mv² 从屏幕最左开始 */",
     "首行起点不做居中补偿 ⇒ 应打红 A31"),
    ("m15_barjitter.html",
     """      sp.style.cssText='position:absolute;left:'+lefts[ti].toFixed(2)+'px;top:50%;'
                      +'font-size:'+_fs+'px;'
                      +'transform:translateY(-50%)';""",
     """      sp.style.cssText='position:absolute;left:'+lefts[ti].toFixed(2)+'px;top:50%;'
                      +'font-size:'+_fs+'px;'
                      +'transform:translateY(calc(-50% + '+((ti%3)*6)+'px))';   /* ★变异体 m15 */""",
     "逐项竖向抖动 ⇒ 应打红 A32（分数线不同高）"),
    #   m16 打「揭示顺序」+「字符袋长度」：退回 `for(d=0;d<m;d++)` 的双推写法
    #       ⇒ 每一项被推两次：BOSS.chars 长度翻倍（A26 的 chars==bossTotalChars 红），
    #         归属项序列也不再是 0,1,m−1,2,… （A33 红）。
    ("m16_order.html",
     "  for(var oi=2;oi<m;oi++)order.push(oi);",
     "  for(var oi=1;oi<m;oi++)order.push(oi);   /* ★变异体 m16：基准项被推两次 */",
     "揭示顺序退化（基准项推两次、字符袋翻倍）⇒ 应打红 A26 + A33"),
]

# ★m8 单独构造：让 build 期**分数线一开场就全亮**（退化成「一堆完整的空分数框」）。
#   做法：`.fracbar` 不加 `bcharg` 类 ⇒ 不纳入逐字符序列 ⇒ 永远 opacity=1。
#   ⇒ 应打红 A26（bar==nfrac 会变 0==15）。

ok = True
for fname, old, new, why in MUTS:
    if fname == "m8_nofracbar.html":
        continue
    n = raw.count(old)
    if n != 1:
        print("  FAIL 锚点命中 %d 次（应为 1）：%s  <- %s" % (n, fname, old[:60]))
        ok = False
        continue
    io.open(os.path.join(OUT, fname), "w", encoding="utf-8", newline="").write(raw.replace(old, new))
    print("  OK   %s  <%s>" % (fname, why))

# m5：最小变异 —— 只删 killLetter(f) 一行（保留 absorbed 自增与控制流）
#     ★第一版删过头导致 ReferenceError ⇒ A5/A6/A6b/A7 全 nan 假红，不是我们要的。
#
# ★★定位方法：从「吸收段」的唯一注释锚点往后，找第一条裸露的 killLetter 调用行。
#   这段代码里 killLetter(f) 只出现一次，但为防将来重排，用「段内截取」而不是全文 count。
SEG_START = "★R132-2（`_tmp_r280_stray.py` 实测）"
i0 = raw.find(SEG_START)
if i0 < 0:
    print("  FAIL m5：找不到吸收段注释锚点 %s" % SEG_START)
    ok = False
else:
    i1 = raw.find("    absorbed++;", i0)   # ★R132-9e：原来用的那条 flashHint 已删 ⇒ 换锦点
    if i1 < 0:
        print("  FAIL m5：吸收段尾部锚点找不到")
        ok = False
    else:
        seg = raw[i0:i1]
        cand = "    killLetter(f);\n"
        n = seg.count(cand)
        if n != 1:
            print("  FAIL m5：段内 killLetter(f) 命中 %d 次（应为 1）" % n)
            ok = False
        else:
            seg2 = seg.replace(cand, "")
            io.open(os.path.join(OUT, "m5_stray.html"), "w", encoding="utf-8", newline="").write(
                raw[:i0] + seg2 + raw[i1:])
            print("  OK   m5_stray.html  <吸收时只放粒子不销毁字母 ⇒ 应打红 A5b/A20>")

# ---- m8：分数线不纳入逐字符序列（退回「一开场就挂一排全亮的 ______」）----
#   ★改 `fracInsertBars`：只补元素、**不加 `bcharg` 类**。
#     于是 `.fracbar` 不进 `BOSS.chars`、`bossBuildPlat` 末尾那句
#     `allChars[i].style.opacity='0'` 也管不到它 ⇒ 永远可见。
#   ⇒ 应打红 A26（第一遍副本里 `bar` 计为 0 而 `nfrac`=15）。
M8_ANCHOR = """    if(bar&&bar.classList&&!bar.classList.contains('bcharg'))
      bar.classList.add('bcharg');"""
M8_NEW = """    if(bar&&bar.classList&&!bar.classList.contains('bcharg'))
      void 0;   /* ★变异体 m8：不给分数线加 bcharg ⇒ 它一开场就全亮 */"""
n8 = raw.count(M8_ANCHOR)
if n8 != 1:
    print("  FAIL m8：锚点命中 %d 次（应为 1）" % n8)
    ok = False
else:
    io.open(os.path.join(OUT, "m8_nofracbar.html"), "w", encoding="utf-8", newline="").write(
        raw.replace(M8_ANCHOR, M8_NEW))
    print("  OK   m8_nofracbar.html  <分数线不纳入逐字符序列 ⇒ 应打红 A26>")

print("")
print("_mut_r280/MUT_R280_ALL_OK: %s" % ok)
sys.exit(0 if ok else 1)
