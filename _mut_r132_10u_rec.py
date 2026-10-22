# -*- coding: utf-8 -*-
"""R132-10u：验牙 `_verify_r132_10u_rec.py`（录屏快照 / 30 秒限时）。

做法：把产品复制一份，三处锚点**同时退回改前口径**：
  M1 删掉时长门 `if(recNow()-REC.t0>=REC_MS){recAutoStop();return;}`
     ⇒ 录满 30 秒不会停（回到「一直录」的旧行为）
  M2 `recSnap` 里的 `if(full){…}` 全改成 `if(false){…}`（共 2 处：mem 块 + ptsF 块）
     ⇒ 起点快照不再带「物理身份」字段
  M3 `recPayload` 的 `v:2` 改回 `v:1`，并把 `env:recEnv()` 置空
     ⇒ 导出结构退版本、环境指纹丢失
期望：真产品 8/8 绿；变异体命中红线 {V2,V4,V5,V6}，而 V0/V1/V3/V7 仍绿
（★红线只含它该打的那几条 —— V1 是常量口径、V3 是「逐帧不许带重字段」的体积护栏，
  这两条在本变异下本来就该绿；若它们也红说明判据之间互相污染）。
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
MUT = os.path.join(HERE, "_tmp_mut_10u_rec.html")
GUARD = "_verify_r132_10u_rec.py"

M1_OLD = "  if(recNow()-REC.t0>=REC_MS){recAutoStop();return;}\n"
M1_NEW = "  /* MUT: 时长门已移除（回到「一直录」的旧行为） */\n"

M2_OLD = "if(full){"
M2_NEW = "if(false){"

M3_OLD = "var payload={v:2,kind:'sandbox-rec',savedAt:new Date().toISOString(),\n    meta:{},env:recEnv(),init:REC.init,dropped:REC.drop,"
M3_NEW = "var payload={v:1,kind:'sandbox-rec',savedAt:new Date().toISOString(),\n    meta:{},env:null,init:REC.init,dropped:REC.drop,"


def make_mutant():
    t = io.open(REAL, encoding="utf-8").read()
    for nm, old, cnt in (("M1", M1_OLD, 1), ("M2", M2_OLD, 2), ("M3", M3_OLD, 1)):
        got = t.count(old)
        assert got == cnt, "%s 锚点命中 %d 处（期望 %d）—— 变异体与产品不同版本基线" % (nm, got, cnt)
    t2 = t.replace(M1_OLD, M1_NEW).replace(M2_OLD, M2_NEW).replace(M3_OLD, M3_NEW)
    assert t2 != t and t2.count(M2_NEW) == 2
    io.open(MUT, "w", encoding="utf-8", newline="\n").write(t2)
    return len(t) - len(t2)


def run(html):
    p = subprocess.run([PY, os.path.join(HERE, GUARD), html],
                       capture_output=True, text=True, encoding="utf-8", errors="replace",
                       cwd=HERE, timeout=900)
    out = (p.stdout or "") + (p.stderr or "")
    ok = re.search(r"R132_10U_REC_ALL_OK:\s*(True|False)", out)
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
    redline = {"V2", "V4", "V5", "V6"}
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
    print("MUT_R132_10U_REC_ALL_OK: %s" % ok)
    sys.exit(0 if ok else 1)


main()
