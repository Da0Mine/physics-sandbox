# -*- coding: utf-8 -*-
"""_mk_mut_r61.py —— R61 变异体生成器（证明重建出来的 `_verify_r61.py` 判据**还有牙**）

纪律：**重建/改判据之后必须造变异体证明判据还有牙齿**（R105⑧）——「改前也绿」= 尺子失效的告警。
本生成器共四具，各打 `hostClosestPoint` / `paramV` / 面板 handler 的一处，并刻意让**红集互不重叠**：

  M-A  打 `hostClosestPoint` 的 W 分支
  M-B  打字母刚体「框内点推到最近的边」那一支
  M-C  打 `paramV` 的弹簧 k/L₀ 专用字段特判
  M-D  打面板「默认」按钮的 handler（R124 新增，守 R124 修的闭包共享缺陷）

  M-A  `_mut_r61_A_nosnap.html` —— W 分支（`inkClosestPoint`）改成**原样返回指针点**
       = 「不吸附到墨迹」= R61 之前的旧行为（当年用户报的就是「没接触就锚定」）。
       ⇒ 期望：A1 六宿主**全红**（返回点离开墨迹，距离可达几十 px；
               最近性不再成立）；★A5 必须**仍绿**（字母刚体走的是无 kind 分支，不经过这里），
               A2/A3/A4/D 全绿 ⇒ 红是**定位过的**，不是「整页崩了」。

  M-B  `_mut_r61_B_noframe.html` —— 字母刚体「框内点推到最近的边」整段短路。
       ⇒ 期望：A5-center / A5-rot **红**（返回点在框内中心，到边界 40px 而不是 0px）；
               A1 六宿主**全绿**（W 宿主不经过这一支）⇒ 与 M-A 的红集**不重叠**。

  M-C  `_mut_r61_C_nokslots.html` —— `paramV` 摘掉弹簧 k/L₀ 的**专用字段特判**
       （= R61 修的第三个 bug 的旧行为：面板永远显示 `spec.def`）。
       ⇒ **实测红集 = {D4, D5, D6}**（A 组 21 条 + D1/D2/D3/D7 全绿）。
       ★D4 是**合取式**（`paramV(sk)==B.ks` **且** `paramV(slen)==B.len`）：摘掉特判后
         `sk` 半边**仍然成立** —— 因为默认时 `B.ks` 恰好 == `spec.def` == 150，特判有没有
         都返回 150；塌掉的是 `slen` 半边（`B.len`=110 ≠ `spec.def`=170）。
         ⇒ 这条恰好**实证**了「光看默认值分不出特判存在与否」，也正是 D5/D6 必须先把字段
           改成偏离值的理由。
       红集 {D4,D5,D6} 与前两具（{A1×6} / {A5-center,A5-rot}）**互不重叠**。

  M-D  `_mut_r61_D_specclosure.html` —— 【R124 新增】把 `renderParamPanel` 里「默认」按钮的
       handler **还原成 R124 修之前的写法**：`dflt.addEventListener('click',function(e){…
       applyParam(paramBody,spec,spec.def)…})` —— 直接闭包引用 `var spec`（**函数作用域**的
       循环变量）⇒ 循环结束后 `spec` 停在**最后一行** ⇒ 面板上**每一行**的「默认」都只改最后一行。
       ⇒ **实测红集 = {D8, D9, D10, D11}** —— ★我预写文档时猜的是「D8/D9/D10 红、D11 绿」，
         **实测把 D11 也打红了，我猜错了**（如实记录，不粉饰）：
         · D8 点 sk 行的「默认」⇒ ks 200 **纹丝不动**（该回落 150）；改的是 sdamp
         · D9 点 slen 行的「默认」⇒ len 220 **纹丝不动**（该回落 170）
         · D10 点 W 体 wmass 行的「默认」⇒ mMul 2 **纹丝不动**（该回落 1）；改的是最后一行 wair
         · D11 点 sk/slen 行**不该**动到最后一行 sdamp ⇒ 5.8 **变成 0.8** ⇒ 红
       ★为什么我猜错：我原以为 D11 是「负对照」（改前改后都该绿）。**它不是。**
         D11 问的是「点 A 行会不会牵连 B 行」，而本缺陷的病理**恰恰就是牵连** ⇒
         D11 是**最直接的探测器**，与 D8/D9 是**互补**而非冗余：
         D8/D9/D10 量「本行没回落」，D11 量「别行被误改」—— 两者覆盖同一病理的**两个面**
         （一个「没做该做的」，一个「做了不该做的」）。
       ⇒ 红集 {D8,D9,D10,D11} 与前三具（{A1×6} / {A5-center,A5-rot} / {D4,D5,D6}）**互不重叠**。

★变异必须打对靶：每处替换**自检命中次数 == 1**，否则大声报错并退出 ——
  命中 0 说明锚点写错（变异体其实没变），命中 ≥2 说明锚点不唯一（会改到别处）。
★纯 LF 读写（newline=''），不引入 CRLF。
"""
import os
import sys

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.html")

MUTS = [
    # M-A：W 宿主不再吸附到墨迹
    ("_mut_r61_A_nosnap.html",
     "  if(host.kind==='W')return inkClosestPoint(host,px,py);\n",
     "  if(host.kind==='W')return {x:px,y:py};   /* M-A 变异：不吸附到墨迹（= R61 前旧行为） */\n"),
    # M-B：字母刚体的「框内点推到最近的边」短路
    ("_mut_r61_B_noframe.html",
     "if(qx===lx&&qy===ly){",
     "if(false){   /* M-B 变异：去掉「框内点推到最近的边」 */"),
    # M-C：paramV 摘掉弹簧 k/L₀ 的专用字段特判
    ("_mut_r61_C_nokslots.html",
     "  if(id==='sk'&&B&&B.kind==='S')return B.ks;\n"
     "  if(id==='slen'&&B&&B.kind==='S')return B.len;\n",
     "  /* M-C 变异：摘掉弹簧 k/L₀ 的专用字段特判（= R61 前旧行为，面板永远显示 spec.def） */\n"),
    # M-D：还原「默认」按钮的闭包共享缺陷（= R124 修的旧行为）
    #   ★R126 更新锚点：R126 把这一行的 `spec2.def` 换成了 `paramDefVal(paramBody,spec2)`
    #     （让「默认值随本体而定」）⇒ 锚点必须跟着改。变异体里**保留** paramDefVal，
    #     只把 IIFE 拆掉 = 精确复原「闭包共享循环变量 spec」这一个缺陷（不混入 R126 的通道）。
    ("_mut_r61_D_specclosure.html",
     "    dflt.addEventListener('click',(function(spec2){\n"
     "      return function(e){e.stopPropagation();applyParam(paramBody,spec2,paramDefVal(paramBody,spec2));renderParamPanel();};\n"
     "    })(spec));\n",
     "    dflt.addEventListener('click',function(e){e.stopPropagation();applyParam(paramBody,spec,paramDefVal(paramBody,spec));renderParamPanel();});   /* M-D 变异：闭包共享循环变量 spec（= R124 前旧行为，每行的「默认」都只改最后一行） */\n"),
]

# ★R125 新增：M-E 需要**两处**替换（把声明从「参数表之前」搬回「文件后半」= 复原修复前的现状），
#   所以另开一张多替换表；main() 把两张表归一成同一个形状处理。
MUTS_MULTI = [
    ("_mut_r61_E_gndlenlate.html",
     [("var GROUND_SPAWN_LEN=260;\n",
       "/* M-E 变异：`GROUND_SPAWN_LEN` 的声明搬回文件后半 = 复原 R125 修之前的现状 */\n"),
      ("var GROUND_TH=18;",
       "var GROUND_SPAWN_LEN=260;\nvar GROUND_TH=18;")]),
    # ★R126 新增 M-F：把 `slen.def` 从「引用 SPR_SPAWN_LEN」改回**写死 170**
    #   = 复原 R97 的「同一语义两处真源」（出生 110 / 默认 170）。
    #   预期红集：{D14}（结构性，最先红）+ {D15}（行为：点默认把弹簧从 110 拉到 170）。
    ("_mut_r61_F_slenlit.html",
     [("def:SPR_SPAWN_LEN},",
       "def:170},   /* M-F 变异：`slen.def` 写死 170（= 出生长度 110 的「两处真源」，复原 R97 现状） */")]),
    # ★R126 新增 M-G：只回退**通道③**（圆的弹性）—— 让「默认」按钮重新用静态 `spec.def`，
    #   而读数仍走 `wBouncDef(B)` ⇒ 圆出厂 e=0.52、点默认却写 0。
    #   预期红集：{D15}（且**只有** W-circle/wbounc 一条红）—— 证明 D15 对通道③独立有牙。
    ("_mut_r61_G_bounclit.html",
     [("    applyParam(paramBody,PARAM_DEFS[spec.key],paramDefVal(paramBody,PARAM_DEFS[spec.key]));\n"
       "    paramBody.pOv=null;",
       "    applyParam(paramBody,PARAM_DEFS[spec.key],spec.def);   /* M-G 变异：圆的「默认」按钮回到静态 def（= 点默认把 e 写成 0） */\n"
       "    paramBody.pOv=null;")]),
]


def main():
    with open(BASE, "r", encoding="utf-8", newline="") as f:
        src = f.read()
    ok = True
    # 归一：把单替换表与多替换表合成同一种形状 [(name, [(old,new), ...]), ...]
    jobs = [(n, [(o, w)]) for n, o, w in MUTS] + list(MUTS_MULTI)
    for name, pairs in jobs:
        out = src
        bad = False
        for old, new in pairs:
            n = out.count(old)
            if n != 1:
                print("  !! %s 锚点命中 %d 次（必须 == 1）⇒ 变异体没造对，停：%r"
                      % (name, n, old[:60]))
                ok = False
                bad = True
                break
            out = out.replace(old, new)
        if bad:
            continue
        assert out != src
        p = os.path.join(os.path.dirname(BASE), name)
        with open(p, "w", encoding="utf-8", newline="") as f:
            f.write(out)
        print("  OK  %-32s %d 字节（%+d，%d 处替换）"
              % (name, len(out.encode("utf-8")),
                 len(out.encode("utf-8")) - len(src.encode("utf-8")), len(pairs)))
    print("\nMUT_R61_ALL_OK: %s" % ok)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
