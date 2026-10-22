# -*- coding: utf-8 -*-
"""R139-E① 验牙：`_verify_r139_e1.py`（黑洞在场 ⇒ 托盘强制展开 + 把手锁死）。

三个变异体（各自从真产品独立生成一份副本，互不叠加；跑完即删）：
  M-LOCK       删掉 `#panelToggle` click 里的 `if(trayLocked)return;`
               （= 锁定期间点把手**照样生效**）          主红线 {F3}；F1/F2/F4*/F5/F6/F7/F8 保持绿。
  M-EVERYFRAME 把「锁定期每帧强制展开」降级成「仅刚上锁那一次」
               （= 用户中途切 UI 模式把托盘折回去后**拉不回来**）  主红线 {F4,F4b}；其余保持绿。
  M-UNLOCK     删掉解锁分支（trayLocked 一旦置 true **永不复位**）
               （= 黑洞消失了把手还是点不动）             主红线 {F6,F7}；F1~F5/F8 保持绿。

★三组红集**两两不相交** {F3} / {F4,F4b} / {F6,F7} —— 「上锁 / 锁得住 / 解锁」三个环节各有独立攻击者。
★纪律：只读真 index.html，绝不写回；单进程串行；一份输出一个文件。
用法：python _mut_r139_e1.py ⇒ 末行 MUT_R139_E1_ALL_OK: True
"""
import io
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
REAL = os.path.join(HERE, "index.html")
GUARD = "_verify_r139_e1.py"
MUT = os.path.join(HERE, "_tmp_mut_r139_e1.html")

M_LOCK_OLD = ("    /* ★★R139-E①：黑洞在场期间把手**锁死** —— 连点都不许改变折叠态"
              "（用户需求原文「无法点击」）。 */\n"
              "    if(trayLocked)return;\n")
M_LOCK_NEW = ""

M_EVERY_OLD = ("    if(bt&&bt.classList.contains('touch-panel-folded')){\n"
               "      bt.classList.remove('touch-panel-folded');\n"
               "      var pv0=DD.getElementById('panelToggle');\n"
               "      if(pv0)pv0.classList.add('open');\n"
               "    }\n")
M_EVERY_NEW = ("    if(!trayLocked&&bt&&bt.classList.contains('touch-panel-folded')){\n"
               "      bt.classList.remove('touch-panel-folded');\n"
               "      var pv0=DD.getElementById('panelToggle');\n"
               "      if(pv0)pv0.classList.add('open');\n"
               "    }\n")

M_UNLOCK_OLD = ("  if(trayLocked){          // 黑洞刚消失 ⇒ 解锁（面板维持当前展开态，把手恢复可点）\n"
                "    trayLocked=false;\n"
                "    var pv1=DD.getElementById('panelToggle');\n"
                "    if(pv1&&bt)pv1.classList.toggle('open',!bt.classList.contains('touch-panel-folded'));\n"
                "  }\n")
M_UNLOCK_NEW = ""

CASES = [
    # tag, old, new, 期望命中次数, 主红线, 必须保持绿
    ("M-LOCK", M_LOCK_OLD, M_LOCK_NEW, 1, {"F3"}, {"F1", "F2", "F4", "F4b", "F5", "F6", "F7", "F8"}),
    ("M-EVERYFRAME", M_EVERY_OLD, M_EVERY_NEW, 1, {"F4", "F4b"}, {"F1", "F2", "F3", "F5", "F6", "F7", "F8"}),
    ("M-UNLOCK", M_UNLOCK_OLD, M_UNLOCK_NEW, 1, {"F6", "F7"}, {"F1", "F2", "F3", "F4", "F4b", "F5", "F8"}),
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
    ok = re.search(r"R139E1_ALL_OK:\s*(True|False)", out)
    fails = re.findall(r"^\s*FAIL\s+(\S+)", out, re.M)
    return (ok.group(1) == "True" if ok else None), fails, out


def main():
    print("真产品基线 = %s" % os.path.basename(REAL))
    r_ok, r_fails, _ = run(REAL, os.path.join(HERE, "_mut_r139e1_real.log"))
    print("真产品  : ALL_OK=%s  fails=%s" % (r_ok, r_fails))
    if r_ok is not True:
        print("!! 真产品本来就不全绿，先修产品/尺子再验牙")
        print("MUT_R139_E1_ALL_OK: False")
        return 1

    allgood = True
    for tag, old, new, cnt, redline, stay_green in CASES:
        try:
            d = make_mutant(old, new, cnt, tag)
        except AssertionError as ex:
            print("!! %s %s" % (tag, ex))
            allgood = False
            continue
        log = os.path.join(HERE, "_mut_r139e1_%s.log" % tag.replace("-", "").lower())
        m_ok, m_fails, m_out = run(MUT, log)
        hit = {f.split()[0] for f in m_fails}
        miss = redline - hit
        dirty = stay_green & hit
        one = (m_ok is False) and (not miss) and (not dirty)
        allgood = allgood and one
        print("%s 差%+d字符 变异体 ALL_OK=%s" % (tag, -d, m_ok))
        print("     实际红 = %s" % sorted(hit))
        if miss:
            print("     !! 没打中红线 %s —— 判据没牙" % sorted(miss))
        if dirty:
            print("     !! 污染了本该绿的 %s —— 判据互相打架" % sorted(dirty))
        if not one:
            print(m_out[-2000:])
        try:
            os.remove(MUT)
        except Exception:
            pass

    print("MUT_R139_E1_ALL_OK: %s" % allgood)
    return 0 if allgood else 1


if __name__ == "__main__":
    sys.exit(main())
