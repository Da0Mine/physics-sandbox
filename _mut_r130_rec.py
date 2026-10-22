# -*- coding: utf-8 -*-
"""R132-10v：验牙 `_verify_r130_rec.py`（记录模式：按钮 / 只读 / 快照同源 / 环形缓冲 / 30 秒限时）。

★为什么要重做：本守卫 docstring 一直写着「M-A/M-B/M-C」三条牙，但**从来没有对应的变异体文件**
（`grep -rln _verify_r130_rec` 只命中守卫自己 + `_reg_all.sh`）⇒ 文档与事实不符。
R132-10v 因为用户⑤把时长上限从 90s 收到 30s，R6 判据过期（`REC_MAX` 5400→3600）必须重写，
连带把这条守卫的牙补齐。

四个变异体（各自独立生成一份副本，互不叠加）：
  M-A `if(recbtn)recbtn.addEventListener('click',…` 加 `false&&` ⇒ 点按钮不再起录
      主红线 {R1b,R3,R5}（按钮无效 / 操作没被记 / 导不出）；
      连带红 {R2,R2b,R2c,R5b,R7} 是**级联**（它们都以「已经在录」为前提），不算污染。
  M-B `recSnap` 里 `o.mu/o.e` 换源成 `mb.friction/mb.restitution`
      主红线 {R2b}（μ/e 不再与面板同源；面板 0.25/0.4 vs Matter 默认值）。
  M-C `REC_MAX` 3600 → 1e9（帧数硬兜底失效）
      主红线 {R6a}。
  M-D `REC_MS` 30000 → 1e9（时长上限失效）
      主红线 {R6b}。

★每个变异体都附一组「**必须保持绿**」的判据（`stay_green`），用来证明判据之间没有互相污染
  —— 尤其 R4（记录只读）与 R6a/R6b 分属不同语义，M-A/M-B 不该打到它们。
★全程只读真 index.html，绝不写回；每个变体跑完即删。单进程串行，一份输出一个文件。
用法：D:/python3.12.1/python.exe _mut_r130_rec.py ⇒ 末行 MUT_R130_REC_ALL_OK: True
"""
import io
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
REAL = os.path.join(HERE, "index.html")
GUARD = "_verify_r130_rec.py"
MUT = os.path.join(HERE, "_tmp_mut_r130_rec.html")

M_A_OLD = "if(recbtn)recbtn.addEventListener('click',function(){"
M_A_NEW = "if(false&&recbtn)recbtn.addEventListener('click',function(){"

M_B_OLD = ("    if(typeof wEffMu==='function')o.mu=+wEffMu(B).toFixed(4);\n"
           "    if(typeof wEffE==='function')o.e=+wEffE(B).toFixed(4);")
M_B_NEW = ("    o.mu=+((B.mb&&B.mb.friction!=null)?B.mb.friction:0).toFixed(4);\n"
           "    o.e=+((B.mb&&B.mb.restitution!=null)?B.mb.restitution:0).toFixed(4);")

M_C_OLD = "var REC_MAX=3600;"
M_C_NEW = "var REC_MAX=1000000000;"

M_D_OLD = "var REC_MS=30000;"
M_D_NEW = "var REC_MS=1000000000;"

CASES = [
    # name, old, new, 期望次数, 主红线, 必须保持绿
    ("M-A", M_A_OLD, M_A_NEW, 1,
     {"R1b", "R3", "R5"}, {"R4", "R6a", "R6b"}),
    ("M-B", M_B_OLD, M_B_NEW, 1,
     {"R2b"}, {"R1b", "R4", "R5", "R6a", "R6b"}),
    ("M-C", M_C_OLD, M_C_NEW, 1,
     {"R6a"}, {"R1b", "R2b", "R4", "R5", "R6b"}),
    ("M-D", M_D_OLD, M_D_NEW, 1,
     {"R6b"}, {"R1b", "R2b", "R4", "R5", "R6a"}),
]


def make_mutant(old, new, cnt, tag):
    """★每次都从真产品重新读 —— 不叠加，保证「变异体与产品同版本基线」。"""
    t = io.open(REAL, encoding="utf-8", newline="").read()
    got = t.count(old)
    assert got == cnt, ("%s 锚点命中 %d 处（期望 %d）—— 变异体与产品不同版本基线"
                        % (tag, got, cnt))
    t2 = t.replace(old, new)
    assert t2 != t and t2.count(new) == cnt
    io.open(MUT, "w", encoding="utf-8", newline="\n").write(t2)
    return len(t) - len(t2)


def run(html, log):
    p = subprocess.run([PY, os.path.join(HERE, GUARD), html],
                       capture_output=True, text=True, encoding="utf-8", errors="replace",
                       cwd=HERE, timeout=900)
    out = (p.stdout or "") + (p.stderr or "")
    io.open(log, "w", encoding="utf-8", newline="\n").write(out)
    ok = re.search(r"R130REC_ALL_OK:\s*(True|False)", out)
    # ★本守卫的 chk 是 `  FAIL <name> | <msg>`（前导两空格）⇒ 不能用 ^FAIL
    fails = re.findall(r"^\s*FAIL\s+(\S+)", out, re.M)
    m = re.search(r"pass=(\d+) fail=(\d+)", out)
    return (ok.group(1) == "True" if ok else None), fails, (m.group(0) if m else "?"), out


def main():
    print("真产品基线 = %s" % os.path.basename(REAL))
    r_ok, r_fails, r_sum, _ = run(REAL, os.path.join(HERE, "_mut_r130_real.log"))
    print("真产品  : ALL_OK=%s  %s  fails=%s" % (r_ok, r_sum, r_fails))
    if r_ok is not True:
        print("!! 真产品本来就不全绿，先修产品/尺子再验牙")
        print("MUT_R130_REC_ALL_OK: False")
        return 1

    allgood = True
    for tag, old, new, cnt, redline, stay_green in CASES:
        try:
            d = make_mutant(old, new, cnt, tag)
        except AssertionError as ex:
            print("!! %s %s" % (tag, ex))
            allgood = False
            continue
        log = os.path.join(HERE, "_mut_r130_%s.log" % tag.replace("-", "").lower())
        m_ok, m_fails, m_sum, m_out = run(MUT, log)
        hit = {f.split()[0] for f in m_fails}
        miss = redline - hit
        dirty = stay_green & hit
        one = (m_ok is False) and (not miss) and (not dirty)
        allgood = allgood and one
        print("%s 差%+d字符 变异体 ALL_OK=%s %s" % (tag, -d, m_ok, m_sum))
        print("     实际红 = %s" % sorted(hit))
        if miss:
            print("     !! 没打中红线 %s —— 判据没牙" % sorted(miss))
        if dirty:
            print("     !! 污染了本该绿的 %s —— 判据互相打架" % sorted(dirty))
        if not one:
            print(m_out[-2200:])
        try:
            os.remove(MUT)
        except Exception:
            pass

    print("MUT_R130_REC_ALL_OK: %s" % allgood)
    return 0 if allgood else 1


if __name__ == "__main__":
    sys.exit(main())
