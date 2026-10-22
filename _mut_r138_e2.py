# -*- coding: utf-8 -*-
"""R138-E② 验牙：`_verify_r138_e2.py`（普通弹簧只认「物体」做宿主）。

四个变异体（各自从真产品独立生成一份副本，互不叠加；跑完即删）：
  M-E1  删掉 `springTryAnchor` 里的**双向**判定（= 修前：完全不禁）
        主红线 {E1,E1R}；E1c/E1Rc/E2*/E3* 必须保持绿。
  M-E2  删掉 `springTryAnchorByHost` 里的**双向**判定
        主红线 {E2,E2R}；其余保持绿。
  M-E3  删掉 `rodTryAnchor` 里那条「杆端 → 弹簧」判定
        主红线 {E3}；E3c/E3K 保持绿。
  M-E3B 把那条**写宽**成 `h.kind==='S'||h.belt`（= 越界版：连「杆端→轻绳/传送带」也堵）
        主红线 {E3K}（口径守卫：证明「不越界」这件事真的被钉住了）；E3/E3c 保持绿。

★红集互不重叠：M-E1 打不到 E2/E3，M-E2 打不到 E1/E3，M-E3/M-E3B 互为反向
  —— 「三入口各自独立、口径不越界」的直接证据。

★纪律：只读真 index.html，绝不写回；单进程串行；一份输出一个文件。
用法：python _mut_r138_e2.py ⇒ 末行 MUT_R138_E2_ALL_OK: True
"""
import io
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
REAL = os.path.join(HERE, "index.html")
GUARD = "_verify_r138_e2.py"
MUT = os.path.join(HERE, "_tmp_mut_r138_e2.html")

M_E1_OLD = ("      var _pcB=(B.kind==='S'&&!B.hinge&&!B.rope),_pcH=(h.kind==='S'&&!h.hinge&&!h.rope);\n"
            "      if((_pcB&&(h.kind==='S'||h.kind==='T'||h.belt))\n"
            "       ||(_pcH&&(B.kind==='S'||B.kind==='T'||B.belt)))continue;\n")
M_E1_NEW = ""

M_E2_OLD = ("      var _pcS=(S.kind==='S'&&!S.hinge&&!S.rope),_pcH2=(host.kind==='S'&&!host.hinge&&!host.rope);\n"
            "      if((_pcS&&(host.kind==='S'||host.kind==='T'||host.belt))\n"
            "       ||(_pcH2&&(S.kind==='S'||S.kind==='T'||S.belt)))continue;\n")
M_E2_NEW = ""

M_E3_OLD = "      if(h.kind==='S'&&!h.hinge&&!h.rope)continue;\n"
M_E3_NEW = ""
M_E3B_NEW = "      if(h.kind==='S'||h.belt)continue;\n"

CASES = [
    # tag, old, new, 期望命中次数, 主红线, 必须保持绿
    ("M-E1", M_E1_OLD, M_E1_NEW, 1, {"E1", "E1R"}, {"E1c", "E1Rc", "E2", "E2R", "E2c", "E2Rc", "E3", "E3c", "E3K"}),
    ("M-E2", M_E2_OLD, M_E2_NEW, 1, {"E2", "E2R"}, {"E1", "E1c", "E1R", "E1Rc", "E2c", "E2Rc", "E3", "E3c", "E3K"}),
    ("M-E3", M_E3_OLD, M_E3_NEW, 1, {"E3"}, {"E1", "E1c", "E1R", "E1Rc", "E2", "E2c", "E2R", "E2Rc", "E3c", "E3K"}),
    ("M-E3B", M_E3_OLD, M_E3B_NEW, 1, {"E3K"}, {"E1", "E1c", "E1R", "E1Rc", "E2", "E2c", "E2R", "E2Rc", "E3", "E3c"}),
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
    ok = re.search(r"R138E2_ALL_OK:\s*(True|False)", out)
    fails = re.findall(r"^\s*FAIL\s+(\S+)", out, re.M)
    m = re.search(r"pass=(\d+) fail=(\d+)", out)
    return (ok.group(1) == "True" if ok else None), fails, (m.group(0) if m else "?"), out


def main():
    print("真产品基线 = %s" % os.path.basename(REAL))
    r_ok, r_fails, r_sum, _ = run(REAL, os.path.join(HERE, "_mut_r138e2_real.log"))
    print("真产品  : ALL_OK=%s  %s  fails=%s" % (r_ok, r_sum, r_fails))
    if r_ok is not True:
        print("!! 真产品本来就不全绿，先修产品/尺子再验牙")
        print("MUT_R138_E2_ALL_OK: False")
        return 1

    allgood = True
    for tag, old, new, cnt, redline, stay_green in CASES:
        try:
            d = make_mutant(old, new, cnt, tag)
        except AssertionError as ex:
            print("!! %s %s" % (tag, ex))
            allgood = False
            continue
        log = os.path.join(HERE, "_mut_r138e2_%s.log" % tag.replace("-", "").lower())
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

    print("MUT_R138_E2_ALL_OK: %s" % allgood)
    return 0 if allgood else 1


if __name__ == "__main__":
    sys.exit(main())
