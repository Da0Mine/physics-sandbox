# -*- coding: utf-8 -*-
"""_tmp_r340_ab.py —— 圆弧爆炸（R132-9l）修法的对照臂生成器（不改 index.html）。

## 推导结论（由 _diag_r339 产品内部真值 + 解析对账互证）
`buildMatterBody` 在 `B.th=0` 下建体（顶点 = `B.x + pts`），建完用
`setAngle(prevTh)` **绕质心**转；而渲染 `drawBoundaries` 是
`translate(B.x)→rotate(B.th)→pts`，即绕**原点 B.x** 转。两者恒差 `(I−R(θ))ρ̄`
（ρ̄ = 本地几何的质量加权质心偏移）。而补偿量取 `R(−prevTh)·δw` ⇒ 闭环递推
    ρ̄ ← (I − R(−θ))·ρ̄ ,  谱半径 = 2|sin(θ/2)|
θ=0 → 0（一轮归零）、θ=60° → 1、θ=141.73° → 1.8895（发散）——正是
「拖弧端点、把弧转过大角度后才飞出屏幕」的原因。

## 修法（两处，必须同时）
 ① 旋转改**绕渲染原点 O=(B.x,B.y)**：先按 Matter 语义 `setAngle`（绕质心），
    再平移 `T = (I − R(prevTh))·δw` —— 二者合成即「绕 O 转」。
 ② 补偿量退回**世界位移**：建体在 th=0 下做，本地系与世界系重合 ⇒ 直接加 `δw`
    （R75 加的 `R(−prevTh)` 正是让 ρ̄ 变成乘性递推的那一步）。
两者合起来 ⇒ 物理顶点 ≡ 渲染几何，且下一轮 `ρ̄_new = 0` ⇒ **一步进入不动点**。
th=0 时 `R(0)=I`、`T=0`，两处都退化为原行为（逐字节等价）。

## 臂
    fixA  ①+②（闭合支不动）
    fixB  fixA + 闭合支的 R72-F 补偿也退回世界位移（同一类口径错误）
    armZ  只做 ①（绕原点转，但补偿量保留 R(−prevTh)）—— 预期仍发散，用来证「两处缺一不可」
"""
import io
import os
import sys

SRC = "index.html"
TMP = "_tmp_r340"

A_MAIN_DX_OLD = "  var dx=dxw*cT+dyw*sT,dy=-dxw*sT+dyw*cT;\n"
A_MAIN_DX_NEW = ("  var dx=dxw,dy=dyw;   /* ★R132-9l：补偿量 = 世界位移本身"
                 "（建体在 th=0 下，本地系与世界系重合） */\n")

A_SETANGLE_OLD = "  if(prevTh)Matter.Body.setAngle(mb,prevTh);\n"
A_SETANGLE_NEW = ("  if(prevTh){Matter.Body.setAngle(mb,prevTh);\n"
                  "    /* ★R132-9l：上一步 setAngle 是**绕质心**转，而渲染是绕**原点**转。\n"
                  "     * 再平移 T=(I−R(prevTh))·δw 使合成 = 绕渲染原点 O=(B.x_old,B.y_old) 转\n"
                  "     * ⇒ Matter 顶点与 traceWPath 画出来的世界几何**逐点重合**。 */\n"
                  "    var _tqx=(1-cT)*dxw+sT*dyw,_tqy=-sT*dxw+(1-cT)*dyw;\n"
                  "    if(_tqx||_tqy){Matter.Body.setPosition(mb,{x:mb.position.x+_tqx,y:mb.position.y+_tqy});\n"
                  "      B.x=mb.position.x;B.y=mb.position.y;}\n"
                  "  }\n")

A_CLOSED_OLD = "      var fx=fxw*cT+fyw*sT,fy=-fxw*sT+fyw*cT;\n"
A_CLOSED_NEW = "      var fx=fxw,fy=fyw;   /* ★R132-9l：同 ① 口径（世界位移直加） */\n"

ARMS = [
    ("armZ_rotate_only.html", [(A_MAIN_DX_OLD, None), (A_SETANGLE_OLD, A_SETANGLE_NEW)],
     "只做①（绕原点转）"),
    ("fixA_main.html", [(A_MAIN_DX_OLD, A_MAIN_DX_NEW), (A_SETANGLE_OLD, A_SETANGLE_NEW)],
     "①+②（主补偿）"),
    ("fixB_closed.html", [(A_MAIN_DX_OLD, A_MAIN_DX_NEW), (A_SETANGLE_OLD, A_SETANGLE_NEW),
                          (A_CLOSED_OLD, A_CLOSED_NEW)],
     "①+②+闭合支同口径"),
]


def main():
    raw = io.open(SRC, "r", encoding="utf-8", newline="").read()
    os.makedirs(TMP, exist_ok=True)
    for name, ops, why in ARMS:
        out = raw
        ok = True
        for old, new in ops:
            n = out.count(old)
            if n != 1:
                print("  FAIL %s 锚点命中 %d 次（应为 1）：%r" % (name, n, old[:50]))
                ok = False
                break
            if new is not None:
                out = out.replace(old, new)
        if not ok:
            continue
        assert len(out) > 800000, "长度自检失败"
        p = os.path.join(TMP, name)
        io.open(p, "w", encoding="utf-8", newline="\n").write(out)
        print("  OK   %-24s <%s>" % (name, why))
    print("_TMP_R340_AB_ALL_OK: True")
    return 0


if __name__ == "__main__":
    sys.exit(main())