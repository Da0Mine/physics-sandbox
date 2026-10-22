# -*- coding: utf-8 -*-
"""_mut_r61_wbounc.py —— 验牙 `_verify_r61.py` D15（**在 R143-p 改了它的夹具之后**）。

背景：R143-p 的 ⑥ 把参数面板改成「高度封顶 + `#prows` 自己滚」（用户逐字「参数面板改成就是
初始打开时那么大小，如果里面有展开项展开了，就靠滑动条来上下滑动」）⇒ 旧夹具「读矩形 → 真鼠标点」
会点到面板**外面**（实测 `W-circle/wbounc` 那行 top=688、而 `#prows` bottom=614，
`elementFromPoint` 命中的是 `cv` 画布）⇒ D15 假红成 `出生 0.52 → 点后 0.55`。

修法只改**夹具**（`_diag_r126a.py::btn` 里先把目标行滚进 `#prows` 可视区），判据一个字没动。
—— 那"改动之后这条尺子还有牙吗"就必须**当场证明**，不能靠记忆。

变异体（M-A，只有一个）：
  `paramDefVal()` 里 `if(spec.key==='wbounc')return wBouncDef(B);` → `return 0.55;`
  = 把「圆的弹性」的默认值做成**常数**（正是 R126 修掉的历史口径）。
  预期主红线：**只有 D15**，且明细里**只有 `W-circle/wbounc` 一条**
  （证明它对通道③独立有牙，不是靠弹簧/绳那两条顺带抓的）。
  `stay_green`：其余 35 条 —— 尤其 D14（默认值与出生常量同源）与 D8~D11/D13（其它行点默认），
  它们不该被这条变异打到。

★全程只读真 `index.html`，绝不写回；变异体跑完即删。单进程串行。
用法：`D:/python3.12.1/python.exe _mut_r61_wbounc.py` ⇒ 末行 `MUT_R61_WBOUNC_ALL_OK: True`
"""
import io
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
REAL = os.path.join(HERE, "index.html")
GUARD = "_verify_r61.py"
GUARD_ARG = "_tmp_mut_r61_wbounc.html"
MUT = os.path.join(HERE, GUARD_ARG)

OLD = "  if(spec.key==='wbounc')return wBouncDef(B);"
NEW = "  if(spec.key==='wbounc')return 0.55;   /* ★_mut_r61_wbounc 变异体 */"

# 「必须保持绿」的判据（不许被这条变异打到）
STAY_GREEN = ["D8", "D9", "D10", "D11", "D12", "D13", "D14"]


def main():
    src = io.open(REAL, encoding="utf-8").read()
    if src.count(OLD) != 1:
        print("!! 锚点不唯一（%d 处），变异体作废 —— 先核对产品有没有改过 `paramDefVal`"
              % src.count(OLD))
        print("MUT_R61_WBOUNC_ALL_OK: False")
        return
    io.open(MUT, "w", encoding="utf-8", newline="\n").write(src.replace(OLD, NEW))
    print("  已生成变异体 %s（锚点 1 处）" % GUARD_ARG)

    try:
        p = subprocess.run([PY, GUARD, GUARD_ARG], cwd=HERE,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        out = p.stdout.decode("utf-8", "replace")
    finally:
        if os.path.exists(MUT):
            os.remove(MUT)
            print("  已删除变异体")

    ok = True

    # 1) 主红线：D15 必须红，且**那一行**的明细里只有 W-circle/wbounc 一条
    #    （只看 D15 那行，别拿整份输出里出现过 "spring/slen" 当依据 —— 那可能是别处的说明文字）
    d15_line = ""
    for ln in out.split("\n"):
        if "[FAIL] D15" in ln:
            d15_line = ln
            break
    d15_red = bool(d15_line)
    only_wbounc = ("W-circle/wbounc" in d15_line
                   and "spring/slen" not in d15_line and "rope/rlen" not in d15_line)
    print("  D15 行 = %s" % (d15_line.strip()[:150] or "（没找到）"))
    ok = ok and d15_red and only_wbounc
    print("  %s ① ★主红线：圆的弹性默认值被做成常数 ⇒ D15 必须红，且只红这一条通道"
          % ("OK  " if (d15_red and only_wbounc) else "FAIL"))

    # 2) 恰好 1 条 FAIL（没有级联污染）
    one_fail = ("总计 36 条，FAIL 1 条" in out)
    print("  %s ② ★恰好 1 条 FAIL（无级联）" % ("OK  " if one_fail else "FAIL"))
    ok = ok and one_fail

    # 3) stay_green：这些必须仍是 OK
    bad = [k for k in STAY_GREEN if ("[FAIL] %s" % k) in out]
    print("  %s ③ stay_green %s 全部仍绿" % ("OK  " if not bad else "FAIL", STAY_GREEN))
    ok = ok and not bad

    # 4) 变异体必须整体判红（尺子确实报了）
    if "R61_ALL_OK: False" not in out:
        ok = False
    print("  %s ④ 变异体整体 R61_ALL_OK: False" % ("OK  " if "R61_ALL_OK: False" in out else "FAIL"))

    print("")
    if not ok:
        print("  ---- 变异体原始输出（末 30 行）----")
        for ln in out.strip().split("\n")[-30:]:
            print("  " + ln)
    print("MUT_R61_WBOUNC_ALL_OK: %s" % ok)


if __name__ == "__main__":
    main()
