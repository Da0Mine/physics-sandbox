# -*- coding: utf-8 -*-
"""_mut_r102.py —— R102 探针的变异测试：5 个修复点逐一「变回去」，探针必须在对应组红。

★纪律（INVARIANTS §31.3 / §28.5）：报绿先怀疑变异没生效 —— 每个变异体先确认
  替换真的发生了（count==1），再跑探针；且**要求打错靶子的变异不算数**
  （R100① 的教训：关 beltTract 组 G 仍全绿 = 变异打在另一条通道上）。
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "index.html")
PY = r"D:/python3.12.1/python.exe"

# ★R105 收尾：透传基线 + 可选按名字过滤（纪律：变异脚本也要能跨基线 A/B，
#   否则「哪个变异在该基线上红」只能靠改 index.html —— 那太危险）。
#   用法：_mut_r102.py [基线.html] [名字片段]
BASE = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".html") else None
if BASE:
    SRC = os.path.join(HERE, BASE) if not os.path.isabs(BASE) else BASE
ONLY = sys.argv[2] if len(sys.argv) > 2 else None
print("mut_r102 基线 = %s%s" % (SRC, ("  过滤 = %s" % ONLY) if ONLY else ""))

MUTS = [
    # (名字, 旧串, 新串, 允许变红的组内断言集合)  —— M1 的守卫去掉后 C1/C2 **都会**红
    #   （两端立刻同拴 A），所以期望按「组」给，不许组外断言被殃及。
    ("M1 双锚守卫", "if(other&&other.B===h)continue;", "/*M1*/;",
     ["C1", "C2"]),
    ("M2 铰链-带子守卫", "if(B.hinge&&h.belt)continue;", "/*M2*/;",
     ["C3"]),
    ("M3 恢复杆重力",
     "if(B.hasG&&B.kind!=='T'&&!isGravityLetterOnly(B))",
     "if(B.hasG&&!isGravityLetterOnly(B))",
     # ★R105 收尾补记（实测，不是推断）：本变异体**抹掉整个杆子系统** —— A4 实测杆掉 418px，
     #   A5 的物理前提（「重物砸右端 ⇒ 撬得动杠杆」= 杆还在原位）随之消失。A5 实测 dTh
     #   在变异体上贴近阈值抖动：R105_pre 0.1518（擦线过）/ R103_post、R104_final_post、
     #   当前 index.html 0.043~0.049（擦线不过）—— **跨基线非单调 ⇒ 是本变异体固有的近阈值
     #   抖动，不是某一轮的退化**（R103 就已经 BAD）。真产品上 A5 dTh=1.183（阈值的 11.8 倍）。
     #   ⇒ 把 A5 补进期望集合：只是承认「变异体摧毁了 A5 的前提」，**A5 对真产品的判力不变**。
     ["A4", "A5"]),
    ("M4 CONV_DEF 0.5→1.0", "var CONV_DEF=Math.round(0.5*PX_PER_M);",
     "var CONV_DEF=Math.round(1.0*PX_PER_M);",
     ["E1"]),
    ("M5 角度改回永远取整",
     "return Math.abs(a-near*q)<=tol?near*q:a;",
     "return Math.round(a/q)*q;",
     ["E2"]),
    # M6：静置补测关掉（GAP→0 ⇒ 虚压长度 0 ⇒ collides 永不命中）—— 杆无重力后
    # 杠杆接触唯一的维持手段，关掉它 A5 必须红（同时 R80 C4 也会红，那边有登记）。
    ("M6 静置补测关掉", "var ROD_REST_GAP=2;", "var ROD_REST_GAP=0;",
     ["A5"]),
    # ★M7/M8（R105 收尾补登记）：D1 的夹具在 R105 轮被定性为**仪器缺陷**并已修（陈旧/同帧
    #   瞬时坐标 ⇒ 见 INVARIANTS §42.1 尾注）。夹具一动就必须重验判据还有没有牙齿，
    #   否则「修成绿的」可能只是把判据修瞎了。两条都打**双击解除通道**本身：
    #     期望集合按「组」给，且**D1a/D2a（夹具自证）不许跟着红** —— 红必须来自产品。
    #   注意 token 带尾空格：`"D1 "` 不会误匹配 `D1a`。
    ("M7 解除通道掐死（springDisconnectAtPoint 恒 false）",
     "function springDisconnectAtPoint(x,y){",
     "function springDisconnectAtPoint(x,y){return false;",
     ["D1 ", "D2 "]),
    ("M8 双击门永不打开（nowF-dsF.t<500 → <0）",
     "if(dsF.body===B&&dsF.t>0&&nowF-dsF.t<500){",
     "if(dsF.body===B&&dsF.t>0&&nowF-dsF.t<0){",
     ["D1 ", "D2 "]),
]


def main():
    with open(SRC, "rb") as f:
        base = f.read()
    all_ok = True
    for name, old, new, expect in MUTS:
        if ONLY and ONLY not in name:
            continue
        b_old = old.encode("utf-8")
        n = base.count(b_old)
        if n != 1:
            print("!! %s：替换锚点出现 %d 次（应为 1）—— 变异没生效，跳过"
                  % (name, n))
            all_ok = False
            continue
        mut = base.replace(b_old, new.encode("utf-8"))
        mp = os.path.join(HERE, "_mut_r102_tmp.html")
        with open(mp, "wb") as f:
            f.write(mut)
        r = subprocess.run([PY, os.path.join(HERE, "_probe_r102.py"),
                            "_mut_r102_tmp.html"],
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
    print("R102_MUT_ALL_OK:", all_ok)
    return all_ok


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
