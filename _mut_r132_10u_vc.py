# -*- coding: utf-8 -*-
"""R132-10u：验牙 `_verify_r132_10u_vc.py`（手机版 v 输入框打不出 c）。

做法：把产品复制一份，两处锚点**同时退回改前口径**：
  M1 删掉 `nu.type='text';`（连带 inputmode/autocapitalize 那三行也一并撤掉）
     ⇒ vsize 行退回 `<input type="number">` ⇒ 手机数字键盘上够不到 c
  M2 删掉整块 `input` 兜底监听
     ⇒ 手机软键盘/IME 不派发可用 keydown 时没有任何通道能进光速态
期望：真产品 7/7 绿；变异体命中红线 {V1,V2}，而 V0/V3/V4/V5/V6 仍绿
（★红线只含它该打的那两条 —— V3 是「桌面 keydown 通道」的**防回归**判据，M1/M2 都没碰它，
  本来就该绿；V4 是「别把整块面板的输入框都改成 text」的反例门，也该绿）。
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
MUT = os.path.join(HERE, "_tmp_mut_10u_vc.html")
GUARD = "_verify_r132_10u_vc.py"

M1_OLD = """    if(spec.key==='vsize'){
      nu.type='text';
      nu.setAttribute('inputmode','text');
      nu.setAttribute('autocapitalize','off');
      nu.setAttribute('autocomplete','off');
      nu.setAttribute('spellcheck','false');
    }
"""
M1_NEW = """    /* MUT: vsize 行退回 type='number'（手机数字键盘上够不到 c） */
"""

M2_OLD = """      nu.addEventListener('input',(function(nu2,val2){
        return function(){
          var _v=nu2.value;
          if(_v.indexOf('c')>=0||_v.indexOf('C')>=0){nu2.value='';bossLightOn(nu2,val2);}
        };
      })(nu,val));
"""
M2_NEW = """      /* MUT: input 兜底通道已移除 */
"""


def make_mutant():
    t = io.open(REAL, encoding="utf-8").read()
    for nm, old in (("M1", M1_OLD), ("M2", M2_OLD)):
        got = t.count(old)
        assert got == 1, "%s 锚点命中 %d 处（期望 1）—— 变异体与产品不同版本基线" % (nm, got)
    t2 = t.replace(M1_OLD, M1_NEW).replace(M2_OLD, M2_NEW)
    assert t2 != t
    io.open(MUT, "w", encoding="utf-8", newline="\n").write(t2)
    return len(t) - len(t2)


def run(html):
    p = subprocess.run([PY, os.path.join(HERE, GUARD), html],
                       capture_output=True, text=True, encoding="utf-8", errors="replace",
                       cwd=HERE, timeout=900)
    out = (p.stdout or "") + (p.stderr or "")
    ok = re.search(r"R132_10U_VC_ALL_OK:\s*(True|False)", out)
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
    redline = {"V1", "V2"}
    hit = {f.split()[0] for f in m_fails}
    ok = (r_ok is True and m_ok is False and redline.issubset(hit))
    if not redline.issubset(hit):
        print("!! 变异体没有打中红线 %s（实际红：%s）—— 判据没牙" % (sorted(redline), sorted(hit)))
        print(m_out[-2500:])
    try:
        os.remove(MUT)
    except Exception:
        pass
    print("判据有牙（真产品全绿 ∧ 变异体命中红线 %s）: %s" % (sorted(redline), ok))
    print("MUT_R132_10U_VC_ALL_OK: %s" % ok)
    sys.exit(0 if ok else 1)


main()
