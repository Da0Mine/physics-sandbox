# -*- coding: utf-8 -*-
"""R138-E③ 验牙：`_verify_r138_e3.py`（单端锚定的轻质弹簧不施力）。

两个变异体（各自从真产品独立生成一份副本，互不叠加；跑完即删）：
  M-DIRLOCK 把 stepSprings 里那条独立判定 `freeEndOnly=((h0||h1)&&!(h0&&h1));`
             还原成修前写法 `(!B.dirLock&&…)`（= 判定重新被 `!B.dirLock` 前提绑住）
             主红线 {A1,A2}；A3/A4/B1/B2 必须保持绿。
  M-GUIDE   删掉 `springGuideForce` 开头的三行 `_na` 单端门控（= 修前行为）
             主红线 {B1}；A1~A4/B2 必须保持绿。

★红集**不重叠**：M-DIRLOCK 打不到 B1（导向力门控还在），M-GUIDE 打不到 A1/A2（轴向门控还在）
  —— 这是「两条施力通道各有独立攻击者」的直接证据。

★纪律：只读真 index.html，绝不写回；单进程串行；一份输出一个文件。
用法：python _mut_r138_e3.py ⇒ 末行 MUT_R138_E3_ALL_OK: True
"""
import io
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
REAL = os.path.join(HERE, "index.html")
GUARD = "_verify_r138_e3.py"
MUT = os.path.join(HERE, "_tmp_mut_r138_e3.html")

M_DIRLOCK_OLD = "    freeEndOnly=((h0||h1)&&!(h0&&h1));"
M_DIRLOCK_NEW = "    freeEndOnly=(!B.dirLock&&(h0||h1)&&!(h0&&h1));"

M_GUIDE_OLD = ("  var _na=0;\n"
               "  for(var _nk=0;_nk<2;_nk++){var _nx=B.anc[_nk];if(_nx&&_nx.B&&!_nx.B.dead)_na++;}\n"
               "  if(_na<2)return;\n")
M_GUIDE_NEW = ""

CASES = [
    # tag, old, new, 期望命中次数, 主红线, 必须保持绿
    ("M-DIRLOCK", M_DIRLOCK_OLD, M_DIRLOCK_NEW, 1, {"A1", "A2"}, {"A3", "A4", "B1", "B2"}),
    ("M-GUIDE", M_GUIDE_OLD, M_GUIDE_NEW, 1, {"B1"}, {"A1", "A2", "A3", "A4", "B2"}),
]


def make_mutant(old, new, cnt, tag):
    """★每次都从真产品重新读 —— 不叠加，保证「变异体与产品同版本基线」。"""
    t = io.open(REAL, encoding="utf-8", newline="").read()
    got = t.count(old)
    assert got == cnt, ("%s 锚点命中 %d 处（期望 %d）—— 变异体与产品不同版本基线"
                        % (tag, got, cnt))
    t2 = t.replace(old, new)
    assert t2 != t
    io.open(MUT, "w", encoding="utf-8", newline="\n").write(t2)
    return len(t) - len(t2)


def run(html, log):
    p = subprocess.run([PY, os.path.join(HERE, GUARD), html],
                       capture_output=True, text=True, encoding="utf-8", errors="replace",
                       cwd=HERE, timeout=900)
    out = (p.stdout or "") + (p.stderr or "")
    io.open(log, "w", encoding="utf-8", newline="\n").write(out)
    ok = re.search(r"R138E3_ALL_OK:\s*(True|False)", out)
    fails = re.findall(r"^\s*FAIL\s+(\S+)", out, re.M)
    m = re.search(r"pass=(\d+) fail=(\d+)", out)
    return (ok.group(1) == "True" if ok else None), fails, (m.group(0) if m else "?"), out


def main():
    print("真产品基线 = %s" % os.path.basename(REAL))
    r_ok, r_fails, r_sum, _ = run(REAL, os.path.join(HERE, "_mut_r138e3_real.log"))
    print("真产品  : ALL_OK=%s  %s  fails=%s" % (r_ok, r_sum, r_fails))
    if r_ok is not True:
        print("!! 真产品本来就不全绿，先修产品/尺子再验牙")
        print("MUT_R138_E3_ALL_OK: False")
        return 1

    allgood = True
    for tag, old, new, cnt, redline, stay_green in CASES:
        try:
            d = make_mutant(old, new, cnt, tag)
        except AssertionError as ex:
            print("!! %s %s" % (tag, ex))
            allgood = False
            continue
        log = os.path.join(HERE, "_mut_r138e3_%s.log" % tag.replace("-", "").lower())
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

    print("MUT_R138_E3_ALL_OK: %s" % allgood)
    return 0 if allgood else 1


if __name__ == "__main__":
    sys.exit(main())
