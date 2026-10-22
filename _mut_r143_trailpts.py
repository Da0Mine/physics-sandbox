# -*- coding: utf-8 -*-
"""_mut_r143_trailpts.py —— R143 守卫 **S23（轨迹的点 / 设置项 / 时间戳重基）** 的**牙**。

三个变异，分别钉住这条功能的三处：
  A「体只记设置、**不记轨迹点**」：去掉 `if(tp.length>=2){o.tr=tp;HAVE_TR=1;}`
    ⇒ 存档里没有 `tr` ⇒ 加载后体没有轨迹 ⇒ **S23c 红**
    （这正是**修之前**的真实状态：通用捕获对数组上限 64 项 ⇒ 120 点整条被拒）。
  B「记了但**不重基时间戳**」：`t:tn0-(tb0-pk[2])` → `t:pk[2]`
    ⇒ 跨会话 `trailTime` 归零而时间戳还是旧一局的 ⇒ 年龄**为负** ⇒
      **S23c 红**（`age0` 跑出容忍区间）＋ **S23f 红**（年龄为负 ⇒ 满不透明永不淡出）。
  C「自由字符**不补轨迹设置项**」：去掉 `if(L2.trailOn!=null)lo.tOn=L2.trailOn;`
    ⇒ 字母读回后 `trailOn` 是 undefined ⇒ 开关白开、点也不画 ⇒ **S23e 红**。

判据：真产品全绿 ∧ 每个变异**红的正是预期那几条** ⇒ `MUT_R143_TRAILPTS_ALL_OK: True`
"""
import io
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REAL = os.path.join(HERE, "index.html")
MUT = os.path.join(HERE, "_tmp_mut_r143_trailpts.html")
GUARD = os.path.join(HERE, "_verify_r143_scenes.py")
PY = sys.executable

CASES = [
    ("A 体不记轨迹点",
     [("        if(tp.length>=2){o.tr=tp;HAVE_TR=1;}", "        /* 变异 A：不记体的轨迹点 */")],
     {"S23c": True}),
    ("B 体不重基时间戳",
     [("        ta.push({x:pk[0],y:pk[1],t:tn0-(tb0-pk[2])});",
       "        ta.push({x:pk[0],y:pk[1],t:pk[2]});")],
     {"S23c": True, "S23f": True}),
    ("C 自由字符不补轨迹设置项",
     [("      if(L2.trailOn!=null)lo.tOn=L2.trailOn;",
       "      /* 变异 C：不记自由字符的轨迹开关 */")],
     {"S23e": True}),
]


def run(html):
    r = subprocess.run([PY, "-u", GUARD, html], cwd=HERE,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.stdout + r.stderr


def is_red(out, label):
    return any(l.strip().startswith("FAIL") and label in l for l in out.splitlines())


t = io.open(REAL, encoding="utf-8").read()
for nm, reps, _ in CASES:
    for a, b in reps:
        assert t.count(a) == 1, "锚点不唯一（%d 处）：%s" % (t.count(a), a)

print("先跑真产品（只跑一次，三个变异复用这个结论）")
out_real = run("index.html")
real_green = ("R143SCENES_ALL_OK: True" in out_real)
print("真产品全绿: %s\n" % real_green)

allok = real_green
for nm, reps, expect in CASES:
    m = os.path.join(HERE, "_tmp_mut_r143_trailpts.html")
    src = t
    for a, b in reps:
        src = src.replace(a, b, 1)
    io.open(m, "w", encoding="utf-8", newline="\n").write(src)
    out = run(os.path.basename(m))
    print("================ 变异 %s ================" % nm)
    for line in out.splitlines():
        s = line.strip()
        if s.startswith("FAIL") and "S23" in line:
            print("  " + line[:150])
    mut_red = ("R143SCENES_ALL_OK: False" in out)
    ok = mut_red
    for lab, want in expect.items():
        got = is_red(out, lab + " ")
        print("   %s 期望红=%s 实测红=%s  %s" % (lab, want, got, "OK" if got == want else "✗"))
        if got != want:
            ok = False
    print("   变异体整体为红: %s  ⇒ 本变异成立: %s\n" % (mut_red, ok))
    allok = allok and ok
    try:
        os.remove(m)
    except Exception:
        pass

print("MUT_R143_TRAILPTS_ALL_OK: %s" % allok)
