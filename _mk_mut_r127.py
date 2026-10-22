# -*- coding: utf-8 -*-
"""_mk_mut_r127.py —— R127 变异体生成器（证明 `_diag_r122c.py` 新增的 H*/P* 判据各有牙）

纪律：**改判据之后必须造变异体证明判据还有牙齿**（R105⑧）。R127 新增两组判据
（`H<shape>` = 根 lam≈1.0、`P<shape>` = 逐 part lam≈1.0），所以要**分别**证明两组都能红
—— 否则就是「加了一条永远不会红的判据」（等于没加）。

三具（**全部不入册**，但**不许删** —— 它们是新判据的 A/B 证据）：

  M-H  `_mut_r127_H_nocall.html` —— 摘掉 `segCompound` 的 `segCompoundInertia(...)` 调用（回退 R127）
       ⇒ 期望：**H* 与 P* 全红**。H* 退回改前实测值（trough 0.8108 / tub 0.6087 /
         ring 0.013 / arc ≈0.011）；P* 退回 **4.0**（`_inertiaScale` 缩放本身）。

  M-I  `_mut_r127_I_nopart.html` —— 保留根的重算，**只摘掉「逐 part 写回」那一步**
       ⇒ 期望：**H* 全绿、P* 全红**。
       ★这具证明 P* 不是 H* 的复读机（M-I 只红 `P*`、H* 全绿）。
         ★★（2026-09-23 源码核实后**纠正**）求解器读的是**根**而不是 part：`Pair.update`
         立刻折回 `collision.parentA/parentB`，`Resolver.solveVelocity` 的力矩臂也量自根
         ⇒ 「只改根、不改 part」在**物理行为上等价于改对了**（不是"等于没修"）。
         P* 因此**不是行为判据**，而是**口径一致性**判据 —— 防止将来有人误以为 part 惯量
         无所谓而把那一步删掉（那会让 `mb.parts[i].inertia` 与根口径不一致，排查时极具误导性）。
         真正的行为真源是根 ⇒ 见 M-H（H* 全红）。

  M-J  `_mut_r127_J_scale.html` —— 把 `Matter.Body._inertiaScale`（**模块级静态**）误写成
       体实例属性 `p._inertiaScale`（= `undefined`）⇒ `||1` 兜底 ⇒ ① 退化成空操作
       ⇒ 期望：**H* 与 P* 全红**，且 H* 读数是**超调**而不是偏小
         （trough 1.6081 = 4×0.203+0.797、tub 1.4565 = 4×0.152+0.848）。
       ★这具锁住的是**本轮的实盘首跑错误**（2026-09-23 真踩过，逐位吻合后才认出来的）：
         把它固化成变异体 ⇒ 以后谁再写回 `p._inertiaScale`，守卫会立刻红。

★变异必须打对靶：下面每处替换都**自检命中次数 == 1**，否则大声报错并退出 ——
  命中 0 说明锚点写错了（变异体其实没变），命中 ≥2 说明锚点不唯一（会改到别的地方）。
★纯 LF 读写（newline=''），不引入 CRLF。
"""
import os
import sys

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.html")

MUTS = [
    ("_mut_r127_H_nocall.html",
     "  if(parts.length>1)return segCompoundInertia(Matter.Body.create({parts:parts}));"
     "   // ★R127：合成后立刻补惯量\n",
     "  if(parts.length>1)return Matter.Body.create({parts:parts});"
     "   /* M-H：摘掉 R127 的惯量补齐（回退到库的 Σpart.inertia，漏平行轴） */\n"),

    ("_mut_r127_I_nopart.html",
     "    if(!p.isStatic&&Ip>0)Matter.Body.setInertia(p,Ip);\n",
     "    /* M-I：只改根、**不**写 part（求解器读 part 的 inverseInertia ⇒ 应由 P* 判据抓住） */\n"),

    ("_mut_r127_J_scale.html",
     "  var SC=(Matter.Body&&isFinite(Matter.Body._inertiaScale)&&Matter.Body._inertiaScale>0)\n"
     "           ?Matter.Body._inertiaScale:1;"
     "    // ★模块级静态！**不是** p._inertiaScale（首跑踩坑，见上）\n",
     "  var SC=1;   /* M-J：误读体实例属性 p._inertiaScale(=undefined) ⇒ ||1 兜底 ⇒ ① 空操作 */\n"),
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
        p = os.path.join(os.path.dirname(BASE), name)
        with open(p, "w", encoding="utf-8", newline="") as f:
            f.write(out)
        print("  OK  %-32s %d 字节（%+d）"
              % (name, len(out.encode("utf-8")),
                 len(out.encode("utf-8")) - len(src.encode("utf-8"))))
    print("\nMUT_R127_ALL_OK: %s" % ok)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
