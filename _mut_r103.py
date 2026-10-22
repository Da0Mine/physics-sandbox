# -*- coding: utf-8 -*-
"""_mut_r103.py —— R103 探针的变异测试：每个修复点逐一「变回去」，探针必须在对应组红。

★纪律（INVARIANTS §31.3 / §28.5）：报绿先怀疑变异没生效 —— 每个变异体先确认
  替换真的发生了（count==1），再跑探针；打错靶子的变异不算数（R100① 的教训）。
覆盖：B1 三入口守卫（G2/G3）、E5 拖杆带物（G7）、E7 双击全清（G3）、
      D1 组收窄（G5）、SPR_CGROUP 铰链跳过（G5）、折角限位（G6）、带面 μ（G1）。
      ★M10（限步回转）已移除：挡块（hingeKillOutwardTangential）落地后其效果在
      诚实夹具内不可观测 —— 限步保留作大偏差鲁棒性（引入时实测 14.8→24.8，§40）。
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "index.html")
PY = r"D:/python3.12.1/python.exe"

MUTS = [
    # (名字, 旧串, 新串, 期望变红的组)
    ("M1 ByHost 铰链守卫", "if(hingedToHost)continue;", "/*M1*/;",
     ["G3"]),
    ("M2 rodTryAnchor 守卫", "if(hin3)continue;", "/*M2*/;",
     ["G2"]),
    ("M3 铰链器件锚禁令", "if(h.kind==='S'&&h.hinge)continue;", "/*M3*/;",
     ["G2"]),
    ("M4 拖杆带物关掉", "rh.x+=tdx;rh.y+=tdy;", ";", 
     ["G7"]),
    ("M5 双击解除全清关掉", "hitAny=true;", "hitAny=hitAny&&false;",
     ["G3"]),
    ("M6 HINGE_CGROUP 收窄回退", "if(rodIn){", "if(true){",
     ["G5"]),
    ("M7 铰链宿主重回 -2 组", "if(!S.hinge){", "if(true){",
     ["G5"]),
    # ★M9（折角限位关掉）已从矩阵移除 —— 已知仪器盲区（2026-09-19 六轮实验定案）：
    #   销钉钉在静块边界上时「防撞走廊」与「限位范围」几何重合（fold0=180 ⇒ 都是
    #   悬挂 ±90°）⇒ G5 的碰撞永远兜底；杆|铰链（镜面板豁免）虽裸露限位，但
    #   ①世界角判据不诚实（双摆，杆可绕远端锚转）、②动态段无分离窗口（踢 450~900
    #   扫描两基线贴着走，限位=软停挡不住 ω>19.2rad/s）、③准静态「钉住 vs 单调外翻」
    #   双稳态（悬挂相位 ±2° 决定盆地，同一产品基线两次跑出相反轨迹）⇒ 天生 flaky。
    #   限位行为验证靠人工/截图；详见 _probe_r103.py G6 头注与 INVARIANTS §40。
    # ("M9 折角限位关掉", "var lim=hl*Math.PI/180;", "var lim=Math.PI*2;", ["G6"]),
    ("M11 带面 μ 洗成 0（R103-2 守卫）", "B.wFrict=0.6;applyWFrict(B);",
     "B.wFrict=0;applyWFrict(B);",
     ["G1"]),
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
        mp = os.path.join(HERE, "_mut_r103_tmp.html")
        with open(mp, "wb") as f:
            f.write(mut)
        r = subprocess.run([PY, os.path.join(HERE, "_probe_r103.py"),
                            "_mut_r103_tmp.html"],
                           capture_output=True, text=True, cwd=HERE)
        out = r.stdout + r.stderr
        fails = [ln.strip()[:110] for ln in out.splitlines() if "  FAIL " in ln]
        # 期望按「组」：至少一条期望断言红，且所有红都在期望集合内（不许殃及组外）
        hit = any(any(e in ln for e in expect) for ln in fails)
        others = [ln for ln in fails if not any(e in ln for e in expect)]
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
    print("R103_MUT_ALL_OK:", all_ok)
    return all_ok


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
