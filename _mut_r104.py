# -*- coding: utf-8 -*-
"""_mut_r104.py —— R104 探针的变异测试：每个修复点逐一「变回去」，探针必须在对应组红。

★纪律（INVARIANTS §31.3 / §28.5）：报绿先怀疑变异没生效 —— 每个变异体先确认
  替换真的发生了（count==1），再跑探针；打错靶子的变异不算数（R100① 的教训）。
  探针会自己打印基线名（_probe_r104.py 顶部），并透传 argv[1] —— 跑的是**真变异体**，
  不是「以为改了其实没改」。

★锚点必须带 **CRLF**（`\r\n`）：index.html 是 CRLF 文件（12044 个 `\r\n`）。多行锚点若写
  `\n`，`base.count()` 会是 0 ⇒ 变异被静默跳过。脚本会把「替换锚点出现 0 次」判成 BAD
  并且置 `MUT_ALL_OK=False`，所以不会变成假绿，但仍要记得去看那一行。
  ★历史上真的发生过一次：M9 的锚点被 R105-2 的代码改动带走（0 次）而没人修，直到
  R105-1 重跑矩阵才暴露 —— **改产品之后要顺手跑一次变异矩阵**。

覆盖 ⇄ 九项需求：
  M1  A组 R104-1 铰链 chip 的销轴（拿掉 ⇒ 图标不再是合页）
  M2  B组 R104-2 绳虚影垂度（归零 ⇒ 虚影退回直线）
  M3  C组 R104-3 绳/铰链的「固定方向」门（收回 ⇒ 菜单条目又冒出来）
  M4  D组 R104-4 绳长（conDragConstrain 的绳分支归零 ⇒ 拖着绳能把绳拉长）
  M5  E/F R104-5 铰链刚性（conDragConstrain 的铰链分支归零 ⇒ 销被拉开、画出一条线）
      ★期望集合写 ["E","F"] 是**如实**的：`var need=S.hinge?…` 这一行同时是 E（另一端
        铁砧 ⇒ 钳位）与 F（另一端可动 ⇒ 搬它）两条分支的公共入口，把铰链分支整个归零
        必然两组同时红 —— 这不是「殃及组外」，是同一处代码的两个用法。
  M6  E组 R104-5 双锚不画臂（drawHinge 的 bothAnc 门拿掉 ⇒ 双锚时又画长臂 = E4 的旧病）
      —— 这条是 E 组**独有**的变异，用来补 M5 的粒度。
  M7  I组 R104-6 杆落下即锚（把 ROD_SNAP 比较半径归 0 ⇒ 端点再也够不着宿主）
  M8  G组 R104-7 高中阻尼语义（ζ 归零 ⇒ 高中模式退回「永远无阻尼」）
  M9  H组 R104-8 边中点吸附（函数恒返回 null ⇒ 退回 R65 的最近表面点）
  ★M10（F组「另一端可动 ⇒ 搬它」分支关掉）已从矩阵移除 —— 已知仪器盲区（2026-09-20 实测定案，
    与 R103 的 M9 同类）。把 `if(hostMovableByConstraint(oh.B)){` 改成 `if(false){` 后，
    用探针 F 夹具逐帧实测：
      · 另一个物体**照样跟走**：ΔA=232.0 / ΔB=204.3（产品：231.4 / 204.6）—— 分辨不出。
        原因是 hingeSolve 的 conPull/conProj（R104-4 已给它 allowGrab + CON_DRAG_STEP）本身
        就能把另一个 W 体拖过来 ⇒ 这条分支在**位置**上是冗余的。
      · **稳态**读数反而更好：中位 1.069、max 1.425（产品 1.217 / 1.217）。
      · 唯一可观测的差别是「指针跳变那一帧」的**瞬态峰值** 6.209px（产品 1.217）。
    而瞬态峰值正是本轮修订⑩刚刚判定为**不可作判据**的量（纯渲染变异 M2/M6 都能把它顶到 2.8；
    它取的是旋转相位，不是产品行为）⇒ 想在稳态判据里抓住 M10，数学上不可能。
    该分支保留的理由因此改述为：①它的**铁砧**那一臂是承重的（M5 已证明 E/F 会红）；
      ②可动那一臂给的是「本帧 d 恒等于 target」的精确语义 + 5 倍瞬态余量（快拖鲁棒性）。
    用户可见的「跟着走」改由 F2 的**正向断言**把关（ΔA、ΔB 都 ≥150px 且相对差 ≤25%）——
    它不是恒真的：拖拽没抓住时 ΔA=0 ⇒ 必红。
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "index.html")
PY = r"D:/python3.12.1/python.exe"

MUTS = [
    # (名字, 旧串, 新串, 期望变红的组)
    ("M1 铰链 chip 销轴拿掉",
     "M12 3.2v17.6", "M12 3.2v0.1", ["A"]),
    ("M2 绳虚影垂度归零（退回直线）",
     "var ROPE_GHOST_SAG=50;", "var ROPE_GHOST_SAG=0;", ["B"]),
    ("M3 绳/铰链的「固定方向」门收回",
     "if(db)db.classList.toggle('hide',B.kind!=='S'||!!B.rope||!!B.hinge);",
     "if(db)db.classList.toggle('hide',B.kind!=='S');", ["C"]),
    ("M4 绳长约束归零（拖绳能把绳拉长）",
     "var need=S.hinge?d:(d-(S.len||0));",
     "var need=S.hinge?d:0;", ["D"]),
    ("M5 铰链刚性归零（销被拉开 ⇒ 画出一条线）",
     "var need=S.hinge?d:(d-(S.len||0));",
     "var need=S.hinge?0:(d-(S.len||0));", ["E", "F"]),
    ("M6 双锚时照旧画臂（R104-5 前的旧病）",
     "var bothAnc=!!(B.anc&&B.anc[0]&&B.anc[1]);",
     "var bothAnc=false;", ["E"]),
    ("M7 杆落下即锚（吸附半径归 0）",
     "var e=rodEndWorld(B,i),bd=ROD_SNAP,hit=null;",
     "var e=rodEndWorld(B,i),bd=0,hit=null;", ["I"]),
    ("M8 高中阻尼语义归零（ζ=0）",
     "var z=d/SPR_HIGH_ZETA_DIV;", "var z=0;", ["G"]),
    # ★M9 锚点重接（2026-09-20，R105-1 时点）：原锚点 `if(!host||host.dead||host.kind)return null;`
    #   已被 R105-2（「画的方框也参与边中点吸附」）改写成两句，替换数变成 0 —— 变异静默跳过，
    #   矩阵从那时起就**失效**了（`MUT_ALL_OK` 会被 `替换锚点出现 0 次` 判红，所以没被瞒过去，
    #   但也没人去修）。这里改锚在新增的那句上：把它变成 `if(true)return null;`，
    #   函数对**所有**宿主恒返回 null = 原意「退回 R65 的最近表面点」。
    ("M9 边中点吸附关掉（恒返回 null）",
     "if(host.kind==='W')return wQuadMidSnapPoint(host,px,py);",
     "if(true)return null;", ["H"]),
    # ★M11 是 R105-1 机制② 给 F2 **重写判据**之后新加的牙齿（2026-09-20）。
    #   F2 现在多了一条「另一端 B 跟着 A **一起转**」。M11 就造这个失败模式：把铰链当**刚接**
    #   —— 每帧把其中一个宿主的转角钉回 0（= 焊死、不许相对转动），期望 **只红 F2**。
    #   ★第一版 M11（清零两宿主的**角速度**）没被抓住 —— 本工程的转动是**位置写入**驱动的
    #   （conDragConstrain / setPosition 那条路），角速度清零拦不住转角变化。这条教训登记在
    #   文件头：**造变异之前先确认被测量是由哪条通道驱动的**，否则变异根本没碰到靶子。
    ("M11 两自由体铰链：把相对转动焊死（每帧把另一端转角钉回 0）",
     "function hingeSolve(B,dt,h0,h1){\r\n  if(!h0||!h1)return;",
     "function hingeSolve(B,dt,h0,h1){\r\n  if(!h0||!h1)return;\r\n"
     "  if(h0.mb&&h1.mb&&!h0.mb.isStatic&&!h1.mb.isStatic&&Matter.Body.setAngle)"
     "{Matter.Body.setAngle(h1.mb,0);}",
     ["F"]),
    # ★M10 见文件头注：稳态判据抓不住它（分支在位置上冗余），已按仪器盲区登记、不列入矩阵。
]


def main():
    with open(SRC, "rb") as f:
        base = f.read()
    all_ok = True
    for name, old, new, expect in MUTS:
        b_old = old.encode("utf-8")
        n = base.count(b_old)
        if n != 1:
            print("!! %s：替换锚点出现 %d 次（应为 1）—— 变异没生效，跳过"
                  % (name, n))
            all_ok = False
            continue
        mut = base.replace(b_old, new.encode("utf-8"))
        mp = os.path.join(HERE, "_mut_r104_tmp.html")
        with open(mp, "wb") as f:
            f.write(mut)
        r = subprocess.run([PY, os.path.join(HERE, "_probe_r104.py"),
                            "_mut_r104_tmp.html"],
                           capture_output=True, text=True, cwd=HERE)
        out = r.stdout + r.stderr
        # 探针的 FAIL 行格式： "  FAIL <组>|<断言名>"
        fails = [ln.strip()[:110] for ln in out.splitlines() if "  FAIL " in ln]
        hit = any(any(("FAIL %s|" % e) in ln for e in expect) for ln in fails)
        others = [ln for ln in fails
                  if not any(("FAIL %s|" % e) in ln for e in expect)]
        verdict = "OK " if (hit and not others) else "BAD"
        if verdict == "BAD":
            all_ok = False
        print("[%s] %s" % (verdict, name))
        print("     期望红: %s" % expect)
        for ln in fails:
            print("     实际FAIL: %s" % ln)
        if not fails:
            print("     实际FAIL: （全绿 —— 变异没被抓住！）")
        try:
            os.remove(mp)
        except OSError:
            pass
    print("R104_MUT_ALL_OK:", all_ok)
    return all_ok


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
