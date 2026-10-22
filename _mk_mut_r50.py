# -*- coding: utf-8 -*-
"""_mk_mut_r50.py —— R50 重建守卫 `_verify_r50_blocks.py` 的打靶变异体（证明 A/B/C 三组各有牙）

纪律：**改判据之后必须造变异体证明判据还有牙齿**（R105⑧）。本轮是**重建**（不是改判据），
但同样是新尺子 ⇒ 一样要证明。三具（全部**不入册**，但**不许删** —— 它们是 A/B 证据）：

  M-A `_mut_r50_A_golddot.html` —— 把 R50 ① 删掉的那颗**重心金点**画回来
      （替换 `drawBoundaries` 里那段 "removed ... no longer shows a gold dot" 注释）
      ⇒ 期望：**A1-方块/方框/圆/三角 共 4 条全红**，B/C 组不受牵动。

  M-B `_mut_r50_B_nograv.html` —— `ensureMatter` 里把重力关掉（`E.gravity.y=GRAV/1000` → `0`）
      ⇒ 期望：**B1（倒了）红 + B3（贴地）红**（物体根本不落 ⇒ 末态角 0、悬空）。
      ★这是一条**产品级**缺陷（重力被关）而不是改夹具，所以它能证明 B1 真的在测"倾倒"。

  M-C `_mut_r50_C_noiter.html` —— 求解器位置迭代数 `positionIterations=12` → `0`
      ⇒ 期望：**C 组（叠堆不抖/真的叠成堆）红**（没有位置求解 ⇒ 穿模/乱抖）。

★变异必须打对靶：每处替换自检**命中 == 1**，否则大声报错退出 ——
  命中 0 = 锚点写错（变异体其实没变），命中 >=2 = 锚点不唯一（会改到别的地方）。
★纯 LF 读写（newline=''），不引入 CRLF。
"""
import os
import sys

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.html")

MUTS = [
    ("_mut_r50_A_golddot.html",
     "    // (the centre-of-mass tick that used to be drawn here was a debug marker — removed.\n"
     "    //  The weight distribution still decides the toppling,"
     " it just no longer shows a gold dot.)\n",
     "    /* M-A：把 R50 ① 删掉的**重心金点**画回来（应打红 A1 四条） */\n"
     "    if(B.mb){var gx=B.mb.position.x,gy=B.mb.position.y;\n"
     "      cvx.fillStyle='#ffd54a';cvx.beginPath();cvx.arc(gx,gy,10,0,6.2832);cvx.fill();\n"
     "      cvx.strokeStyle='#ffd54a';cvx.lineWidth=2;cvx.beginPath();\n"
     "      cvx.moveTo(gx,gy);cvx.lineTo(gx,gy+11);cvx.stroke();}\n"),

    # ★首版打的是 `ensureMatter` 里的 `E.gravity.y=GRAV/1000`（`8797`）—— **无效**：
    #   `index.html:10106` 每帧都会再写一次 `MW.engine.gravity.y=GRAV/1000`（注释明说
    #   "gravity is read EVERY frame"）⇒ 变异被当场覆盖，探针全绿 ≠ 判据有牙。
    #   ⇒ 改打**每帧同步**那一处。
    ("_mut_r50_B_nograv.html",
     "  MW.engine.gravity.y=GRAV/1000;\n",
     "  MW.engine.gravity.y=0;   /* M-B：重力关掉 ⇒ 物体不落不倒（应打红 B1 + B3） */\n"),

    ("_mut_r50_C_noiter.html",
     "  E.positionIterations=12;E.velocityIterations=8;",
     "  E.positionIterations=0;E.velocityIterations=8;"
     "   /* M-C：位置求解迭代数归零 ⇒ 叠堆穿模/乱抖（应打红 C 组） */"),
]


def main():
    with open(BASE, "r", encoding="utf-8", newline="") as f:
        src = f.read()
    ok = True
    for name, old, new in MUTS:
        n = src.count(old)
        if n != 1:
            print("  !! %s 锚点命中 %d 次（必须 == 1）⇒ 变异体没造对，停" % (name, n))
            ok = False
            continue
        out = src.replace(old, new)
        assert out != src
        if out.count(new) != 1:
            print("  !! %s 替换后新形态命中 %d 次 ⇒ 撞车，停" % (name, out.count(new)))
            ok = False
            continue
        p = os.path.join(os.path.dirname(BASE), name)
        with open(p, "w", encoding="utf-8", newline="") as f:
            f.write(out)
        print("  OK  %-28s %d 字节（%+d）"
              % (name, len(out.encode("utf-8")),
                 len(out.encode("utf-8")) - len(src.encode("utf-8"))))
    print("\nMUT_R50_ALL_OK: %s" % ok)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
