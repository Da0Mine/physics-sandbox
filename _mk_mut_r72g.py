# -*- coding: utf-8 -*-
"""_mk_mut_r72g.py —— r72-G 夹具重建后的「打靶」变异体生成器（证明 G 组判据仍有牙）

背景：R127 修对复合体惯量后，r72 的 G 组夹具（**默认深弧 + 0.35 rad 倾角 + ~430px 高空**）
在真物理下落进「滚翻 180°」末态 ⇒ 夹具红（`th=-3.142`、`gap=-1.08px`、`_snapped=False`）。
用户拍板：**保留物理（它是对的）、把夹具换成姿态稳健的落低吸附臂**
（浅弧 `a∈[1.0, pi-1.0]` + 净空 120px + 倾角 0.12 rad）。★换了夹具就必须**重新证明夹具还有牙**
（R105⑧：「改判据之后必须造变异体」）—— 否则等于把一条永远不会红的判据留在册里。

两具（**全部不入册**，但**不许删** —— 它们是重建后 G 组判据的 A/B 证据）：

  M-K  `_mut_r72g_K_nosnap.html` —— 摘掉 R72-G 的「安定后自动吸附」那一步
       （`10276` 的 `if(snapWToGround(B))B._snapped=true;` → 注释）。
       ★只摘这一处：**拖拽松手**那条吸附路径（`4805` 的 `snapWToGround(B,true)`）**原样保留**
         ⇒ 一次**精准打靶**，打的正是 G 组要测的那条通道（自由落体安定触发）。
       ⇒ 期望：**G1 红**（`_snapped` 永远 false）；G2/G3 看物理末态，**如实记录不美化**。

  M-L  `_mut_r72g_L_nolevel.html` —— 吸附仍然置位、位置仍然贴地，**只摘掉「摆平朝向」**
       （`10391` 的 `B.th=(B.th||0)-d;` → 注释）⇒ 期望 **G3 红**（末态倾角停在 +0.120 附近，
       不被纠正回 0）而 **G1 保持绿** ⇒ 证明 G3 不是 G1 的复读机（两条判据测不同的东西）。

★变异必须打对靶：每处替换自检**命中 == 1**，否则大声报错并退出 ——
  命中 0 说明锚点写错了（变异体其实没变），命中 >=2 说明锚点不唯一（会改到别的地方）。
★纯 LF 读写（newline=''），不引入 CRLF。
"""
import os
import sys

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.html")

MUTS = [
    ("_mut_r72g_K_nosnap.html",
     "        if(snapWToGround(B))B._snapped=true;\n",
     "        /* M-K：摘掉 R72-G 「安定后自动吸附」（G1 应红；拖拽松手那条路径 4805 未动） */\n"),

    ("_mut_r72g_L_nolevel.html",
     "  B.th=(B.th||0)-d;\n",
     "  /* M-L：吸附时**不**摆平朝向（G3 应红、G1 应绿 —— 证明两条判据测不同的东西） */\n"),

    # ★M-L 实测**全绿**（2026-09-23）：浅弧落在**平地**上，重力自己就会把弧摆平
    #   ⇒ 「摘掉摆平」这一步在该夹具下几乎无影响 ⇒ G3 分辨不出这种缺陷。
    #   于是补一具**搬歪**形态，用来判定 G2/G3 的牙到底长什么样（是"抓不住"还是"只在
    #   搬歪形态上有牙"）。
    ("_mut_r72g_M_skew.html",
     "  B.th=(B.th||0)-d;\n",
     "  B.th=(B.th||0)-d+1.2;   /* M-M：吸附后把姿态**多转 1.2rad**（搬歪）⇒ G2/G3 应红 */\n"),

    # ★G0/G1/G2 至今（K/L/M 三具）都没红过 G2 ⇒ 补一具把**竖直位置**搬错的，
    #   用来判定 G2 到底是"抓不住"还是"只在竖直搬错的形态上有牙"。
    ("_mut_r72g_N_sink.html",
     "  B.y+=groundY-(lo2+BND_INK);\n",
     "  B.y+=groundY-(lo2+BND_INK)+40;   /* M-N：吸附后竖直搬错 40px（往地里按）⇒ G2 应红 */\n"),

    # ★M-N 实测**末态绿**（40px 被穿透恢复推回）⇒ 加码到 200px（够深到地面板以下），
    #   试探 G2 的牙到底能不能造出来。若仍绿，就如实记为「G2 的牙未被证明」。
    ("_mut_r72g_P_deep.html",
     "  B.y+=groundY-(lo2+BND_INK);\n",
     "  B.y+=groundY-(lo2+BND_INK)+200;   /* M-P：吸附后深埋 200px ⇒ 试能否稳定打红 G2 */\n"),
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
        # 负向自检：变异后的新形态必须**恰好出现 1 次**（说明替换真的落到了那一处）
        if out.count(new) != 1:
            print("  !! %s 替换后新形态命中 %d 次 ⇒ 撞车，停" % (name, out.count(new)))
            ok = False
            continue
        p = os.path.join(os.path.dirname(BASE), name)
        with open(p, "w", encoding="utf-8", newline="") as f:
            f.write(out)
        print("  OK  %-32s %d 字节（%+d）"
              % (name, len(out.encode("utf-8")),
                 len(out.encode("utf-8")) - len(src.encode("utf-8"))))
    print("\nMUT_R72G_ALL_OK: %s" % ok)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
