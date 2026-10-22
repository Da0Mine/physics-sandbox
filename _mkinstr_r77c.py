# -*- coding: utf-8 -*-
"""生成 `_dbg_r77c/index.html`：把「弹簧触底块」的三处状态打点写进产品副本（不改产品本体）。

要回答的问题（`_diag_r77_wall.py` 已证明损失只由挡板引起，且表观恢复系数随撞击速度变化：
v_in≈23 px/帧 时 e≈0.84，v_in≤8.7 px/帧（= minLen）时 e≡1.00）：

  挡板里哪一步把速度改小了？三个候选：
   ① 位置修正（setPosition）—— 理论上「平移」不改速度，但要实测
   ② 反射（setVelocity）—— 理论上 |v| 不变、只翻号，但要实测
   ③ 弹力在此帧的冲量（f·dt/(m·60)）—— 合法但可能被重复/方向错

打点位置（都在 stepSprings 的 G-collision 块内）：
  A. 进块时（算完 penG）：d / projG / crossed / dEff / penG / vrelM / 两端轴向速度 / ux / 宿主间距
  B. 位置修正之后、反射之前：宿主间距 + 两端轴向速度
  C. 整块结束（springSyncEnds 之后）：同 B 的三个量
宿主间距 sep = h1.mb.position.x − h0.mb.position.x，是本夹具里 d 的严格仿射量（d = sep − 64.65），
用它避开「e0/e1 是上一帧同步的缓存值」这个坑。

跑法：D:/python3.12.1/python.exe _mkinstr_r77c.py   （然后跑 _diag_r77c.py）
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "index.html")
OUTDIR = os.path.join(HERE, "_dbg_r77c")

# --- A：进块 ---------------------------------------------------------------
A_OLD = "      var penG=minLen-projG;"
A_NEW = (A_OLD + "\n"
         "      {var _g=window;_g.__wall=_g.__wall||[];"
         "_g.__wcur={fr:(_g.__cf||0),"
         "d:+d.toFixed(3),projG:+projG.toFixed(3),cross:crossedG?1:0,"
         "dEff:+dEff.toFixed(3),penG:+penG.toFixed(3),"
         "vrelM:+vrelM.toFixed(4),ux:+ux.toFixed(3),"
         "v0:(h0f?(h0.mb.velocity.x*ux+h0.mb.velocity.y*uy):0).toFixed(4),"
         "v1:(h1f?(h1.mb.velocity.x*ux+h1.mb.velocity.y*uy):0).toFixed(4),"
         "sep:((h0f&&h1f)?(h1.mb.position.x-h0.mb.position.x):0).toFixed(3)};}")

# --- B：位置修正之后、速度响应之前 ------------------------------------------
B_OLD = "      // R77：速度响应也走 Matter 口径（同一帧、同一来源、同一单位，不再跨通道换算）。"
B_NEW = ("      {var _c=window.__wcur;if(_c){"
         "_c.sep2=((h0f&&h1f)?(h1.mb.position.x-h0.mb.position.x):0).toFixed(3);"
         "_c.v0b=((h0f)?(h0.mb.velocity.x*ux+h0.mb.velocity.y*uy):0).toFixed(4);"
         "_c.v1b=((h1f)?(h1.mb.velocity.x*ux+h1.mb.velocity.y*uy):0).toFixed(4);}}\n"
         + B_OLD)

# --- C：整块结束（该 springSyncEnds 带唯一注释）-----------------------------
C_OLD = "      springSyncEnds(B);                       // 宿主已移动，端点/几何重新计算"
C_NEW = ("      {var _c=window.__wcur;if(_c){"
         "_c.sep3=((h0f&&h1f)?(h1.mb.position.x-h0.mb.position.x):0).toFixed(3);"
         "_c.v0c=((h0f)?(h0.mb.velocity.x*ux+h0.mb.velocity.y*uy):0).toFixed(4);"
         "_c.v1c=((h1f)?(h1.mb.velocity.x*ux+h1.mb.velocity.y*uy):0).toFixed(4);"
         "_c.uxc=+ux.toFixed(3);"
         "window.__wall.push(_c);window.__wcur=null;}}\n"
         + C_OLD)


def main():
    src = open(SRC, encoding="utf-8").read()
    n = 0
    for old, new, tag in ((A_OLD, A_NEW, "A"), (B_OLD, B_NEW, "B"), (C_OLD, C_NEW, "C")):
        c = src.count(old)
        if c != 1:
            print("!! 注入点 %s 命中 %d 次（必须恰好 1 次），中止" % (tag, c))
            sys.exit(1)
        src = src.replace(old, new, 1)
        n += 1
    # 帧计数器（探针侧的采样器会写 window.__cf）
    src = src.replace("function stepSprings(dt){", "function stepSprings(dt){\n  window.__cf=(window.__cf||0)+1;", 1)
    os.makedirs(OUTDIR, exist_ok=True)
    open(os.path.join(OUTDIR, "index.html"), "w", encoding="utf-8").write(src)
    print("注入 %d 处 + 帧计数 → %s" % (n, os.path.join(OUTDIR, "index.html")))
    import ast
    print("（JS 无法 ast 自检，改由 _diag_r77c.py 里 pageerror 兜底）")


if __name__ == "__main__":
    main()
