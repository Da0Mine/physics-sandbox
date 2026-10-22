# -*- coding: utf-8 -*-
"""生成 R143-e「凹槽/半凹槽/圆环 尺寸编辑」的**负对照变异体**（判据的牙）。

★纪律 L044：判据必须能被变异体打红 —— 打不红说明尺子在空转。
★纪律：变异体的锚点**逐字**取自产品源码（改产品后要回头核对锚点，见 OPS §H）。

两个变异体（各对应一类「最像真 bug」的错写法）：
  A `_tmp_mut_tub_center.html` —— 把仿射的**不动点**从「对角」换成「包围盒中心」
     （= 最naive 的「缩放」写法：绕中心缩放，两个角一起动）
     （期望：E21「被拖的角跟到指针 ∧ **对角不动**」判红）
  B `_tmp_mut_tub_noth0.html` —— 把 tub/trough 与 ring 的「建体前归零 `B.th`」退回旧写法
     （期望：E24 三条判红；E21/E22/E23 全绿 —— 证明「只在 th=0 下测」的尺子是瞎的）

※另外两个**曾被当成必需、实测是死代码**的块（别再写回去）：
  · 「重建后把定点扳回」：实测 `|dxf|` 恒 < 0.01（有/无它，定点漂移与物理↔渲染间隙都是 0.000）
  · 「质心搬家」：删掉后定点漂移/间隙同样 0.000（`buildMatterBody` 的原点重定位已等价补偿），
    保留只为让 `wRefitBox` 在重定位前量到正确原点。见 `_tmp_probe_tubsnap.py`。
"""
import io

SRC = "index.html"

# --- A：把不动点从「对角 F」换成「包围盒中心」---
BLK_F = """  var cs=wTubCorners(B),D=cs[ci],F=cs[(ci+2)%4];
"""
REP_F = """  var cs=wTubCorners(B),D=cs[ci],F=cs[(ci+2)%4];
  F=[(cs[0][0]+cs[2][0])/2,(cs[0][1]+cs[2][1])/2];   // MUTANT A：绕包围盒中心缩放（错写法）
"""

BLK_TH_TUB = """  var th0=B.th||0;
  B.th=0;
  rebuildWBody(B,th0);
"""
REP_TH_TUB = """  rebuildWBody(B,B.th);
"""

BLK_TH_RING = """  var thR=B.th||0;
  B.th=0;
  rebuildWBody(B,thR);
"""
REP_TH_RING = """  rebuildWBody(B,B.th);
"""


def mutate(out, pairs):
    txt = io.open(SRC, encoding="utf-8").read()
    for a, b in pairs:
        n = txt.count(a)
        if n != 1:
            raise SystemExit("锚点命中 %d 次（应为 1）：%r" % (n, a[:70]))
        txt = txt.replace(a, b)
    io.open(out, "w", encoding="utf-8", newline="").write(txt)
    print("写出 %s（%d 字符）" % (out, len(txt)))


mutate("_tmp_mut_tub_center.html", [(BLK_F, REP_F)])
mutate("_tmp_mut_tub_noth0.html", [(BLK_TH_TUB, REP_TH_TUB), (BLK_TH_RING, REP_TH_RING)])

