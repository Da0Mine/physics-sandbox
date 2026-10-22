# -*- coding: utf-8 -*-
"""_mut_r143_retired.py —— R143 守卫 **S22（残影池进存档）** 的**牙**（两个变异）。

变异 A「**不记**残影池」：`if(rts.length){fx.rt=rts;…}` → 注释掉
  ⇒ 存档里没有残影 ⇒ 加载后池子空 ⇒ **S22c 红**（S22d 也红，因为没条目）。

变异 B「记了但**不重基时间戳**」：`t:tnow-(tbase-q3[2])` → `t:q3[2]`（原样塞回）
  ⇒ **S22c 仍绿**（条数/点数/开关/外观都对！）、但 **S22d 红**：
     跨会话读回后 `trailTime` 归零（1.07）而时间戳还是旧一局的（≈2.18）
     ⇒ 年龄变成 **负数**（≈ −1.11）⇒ `alphaAt = 1-(负数)/life > 1` ⇒ 残影**满不透明**，
     且 `trailTime-t > life` 恒假 ⇒ **永不过期**（产品自己的 `trailCfgForDraw` 注释里就警告过这一条）。
  ★这正是「只看有没有存、不看时间基准」会漏掉的那一半 —— 单靠 S22c 抓不到它。

判据：真产品全绿 ∧ A 让 S22c 红 ∧ B 让 S22d 红（且 B 下 S22c 保持绿）
      ⇒ `MUT_R143_RETIRED_ALL_OK: True`
"""
import io
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REAL = os.path.join(HERE, "index.html")
GUARD = os.path.join(HERE, "_verify_r143_scenes.py")
PY = sys.executable

# (名字, [(锚点, 替换)], {要红的判据: True/False})
CASES = [
    ("A 不记残影池",
     [("if(rts.length){fx.rt=rts;fx.tt=+((typeof trailTime!=='undefined')?trailTime:0).toFixed(2);}",
       "/* 变异 A：不记残影池 */")],
     {"S22c": True, "S22d": True}),
    ("B 记了但不重基时间戳",
     [("ent2.trail.push({x:q3[0],y:q3[1],t:tnow-(tbase-q3[2])});",
       "ent2.trail.push({x:q3[0],y:q3[1],t:q3[2]});")],
     {"S22c": False, "S22d": True}),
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

print("先跑真产品（只跑一次，两个变异复用这个结论）")
out_real = run("index.html")
real_green = ("R143SCENES_ALL_OK: True" in out_real)
print("真产品全绿: %s\n" % real_green)

allok = real_green
for nm, reps, expect in CASES:
    m = os.path.join(HERE, "_tmp_mut_r143_retired.html")
    src = t
    for a, b in reps:
        src = src.replace(a, b, 1)
    io.open(m, "w", encoding="utf-8", newline="\n").write(src)
    out = run(os.path.basename(m))
    print("================ 变异 %s ================" % nm)
    for line in out.splitlines():
        if "S22" in line and (line.strip().startswith("OK") or line.strip().startswith("FAIL")):
            print(line)
    mut_red = ("R143SCENES_ALL_OK: False" in out)
    ok = mut_red
    for lab, want_red in expect.items():
        got_red = is_red(out, lab + " ")
        print("   %s 期望红=%s 实测红=%s  %s" % (lab, want_red, got_red, "OK" if got_red == want_red else "✗"))
        if got_red != want_red:
            ok = False
    print("   变异体整体为红: %s  ⇒ 本变异成立: %s\n" % (mut_red, ok))
    allok = allok and ok
    try:
        os.remove(m)
    except Exception:
        pass

print("MUT_R143_RETIRED_ALL_OK: %s" % allok)
