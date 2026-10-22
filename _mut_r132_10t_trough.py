# -*- coding: utf-8 -*-
"""R132-10t：验牙 `_verify_r132_10t_trough.py`。

做法：把产品复制一份，只把 L14975 的修法**退回改前口径**
（`R5=Math.max(2,Math.min(hT,wT-t5))` → `R5=Math.min(hT,wT-t5)`），
然后对「真产品」与「变异体」各跑同一套守卫，期望：
    真产品 = 绿（6/6）
    变异体 = 红（V1/V2/V5 三条命中，其余 3 条仍绿 —— 红线只含它该打的那几条）
若变异体也绿 ⇒ 判据空转（尺子失效），本脚本判 FAIL。
★ 全程只读真 index.html，绝不写回；变异体跑完即删。
"""
import io
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
REAL = os.path.join(HERE, "index.html")
MUT = os.path.join(HERE, "_tmp_mut_10t_trough.html")
GUARD = "_verify_r132_10t_trough.py"

OLD = "var t5=Math.max(12,wT-hT),R5=Math.max(2,Math.min(hT,wT-t5));"
NEW = "var t5=Math.max(12,wT-hT),R5=Math.min(hT,wT-t5);"


def make_mutant():
    t = io.open(REAL, encoding="utf-8").read()
    assert t.count(OLD) == 1, "变异锚点不唯一/未命中（%d 处）—— 变异体与产品不同版本基线" % t.count(OLD)
    t2 = t.replace(OLD, NEW)
    assert t2 != t
    io.open(MUT, "w", encoding="utf-8", newline="\n").write(t2)
    return len(t) - len(t2)


def run(html):
    p = subprocess.run([PY, os.path.join(HERE, GUARD), html],
                       capture_output=True, text=True, encoding="utf-8", errors="replace",
                       cwd=HERE, timeout=600)
    out = (p.stdout or "") + (p.stderr or "")
    ok = re.search(r"R132_10T_TROUGH_ALL_OK:\s*(True|False)", out)
    fails = re.findall(r"^FAIL\s+(\S+)", out, re.M)
    m = re.search(r"pass=(\d+) fail=(\d+)", out)
    return (ok.group(1) == "True" if ok else None), fails, (m.group(0) if m else "?"), out


def main():
    d = make_mutant()
    print("变异体已生成（字符差 %d）：%s" % (d, os.path.basename(MUT)))
    r_ok, r_fails, r_sum, _ = run(REAL)
    m_ok, m_fails, m_sum, m_out = run(MUT)
    print("真产品  : ALL_OK=%s  %s  fails=%s" % (r_ok, r_sum, r_fails))
    print("变异体  : ALL_OK=%s  %s  fails=%s" % (m_ok, m_sum, m_fails))
    redline = {"V1", "V2", "V5"}
    hit = {f.split()[0] for f in m_fails}
    ok = (r_ok is True and m_ok is False and redline.issubset(hit))
    if not redline.issubset(hit):
        print("!! 变异体没有打中红线 %s（实际红：%s）—— 判据没牙" % (sorted(redline), sorted(hit)))
    try:
        os.remove(MUT)
    except Exception:
        pass
    print("判据有牙（真产品全绿 ∧ 变异体命中红线 %s）: %s" % (sorted(redline), ok))
    print("MUT_R132_10T_TROUGH_ALL_OK: %s" % ok)
    sys.exit(0 if ok else 1)


main()
