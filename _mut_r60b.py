# -*- coding: utf-8 -*-
"""_mut_r60b.py —— `_verify_r60b.py` 的变异体生成器 / 一键复验器（R120）。

背景：本套件（弹力的力矩通道 τ = r×F）要求「每条判据都有牙齿」。8 个变异体各自只注入
**一处**，期望「只红该判据负责的那几条」。8 个 885KB 的 HTML 副本没必要入库（7MB），
按 `_mk_mut_r101.py` / `_mut_r104.py` 的先例，**留生成器**：注入点写在这里，随时可复现。

用法：
    D:/python3.12.1/python.exe _mut_r60b.py            # 只生成到 _dbg_r60b/（并自检唯一性）
    D:/python3.12.1/python.exe _mut_r60b.py run        # 生成 + 逐个跑套件 + 打印红集
    D:/python3.12.1/python.exe _mut_r60b.py run M4_clampeirc   # 只跑一个

★自检（缺一不可）：每个注入点必须在 `index.html` 里**恰好出现 1 次** —— 注入是空操作时
  不许它假通过（`.count()!=1` 直接 assert 失败）。注入点写错 = 变异体照样绿 = 假验证，
  R96c 的「变异打错分支」就是这个坑。

实测红集（2026-09-23，R120；产品文件全程未改）：
    M1_notau     tlim=1e12            → B1 B2 B3 B4 B6
    M2_nodiv60   漏 /60               → A1 A6 B1 B2 B3 B4
    M3_maxarm    min → max            → B1 B2 B3 B4
    M4_clampeirc 圆也夹                → **只 B3**
    M5_nolock    删 _lockRot 门        → **只 A7**
    M6_abs       Math.abs(tq)         → A2 B5 **C2**
    M7_dt2       dt²                  → A1 **A5** A6 B2 B3
    M8_hwonly    min → rw2            → B1 B2 B3 B4 **B4b**
⇒ A1/A2/A5/A6/A7/B1/B2/B3/B4/B4b/B5/B6 各有专属变异体；A3/A4 是近恒等式（语义文档型），
  如实登记为「没有专属变异体」，不许当守卫引用（详见套件头）。
"""
import io
import os
import re
import subprocess
import sys

SRC = "index.html"
OUT = "_dbg_r60b"
PY = sys.executable

# 名称 → (原文, 变异)
MUTATIONS = {
    "M1_notau":     ("var tlim=SPR_TAU_G*GRAV*m*Math.min(rw2,rh2);",
                     "var tlim=1e12;"),
    "M2_nodiv60":   ("Matter.Body.setAngularVelocity(h.mb,h.mb.angularVelocity+tq/Iu*dt/60);",
                     "Matter.Body.setAngularVelocity(h.mb,h.mb.angularVelocity+tq/Iu*dt);"),
    "M3_maxarm":    ("var tlim=SPR_TAU_G*GRAV*m*Math.min(rw2,rh2);",
                     "var tlim=SPR_TAU_G*GRAV*m*Math.max(rw2,rh2);"),
    "M4_clampeirc": ("if(!h.rad&&GRAV>0){", "if(GRAV>0){"),
    "M5_nolock":    ("if(h._lockRot)px=null;", ""),
    "M6_abs":       ("var tq=rx*fy-ry*fx;", "var tq=Math.abs(rx*fy-ry*fx);"),
    "M7_dt2":       ("Matter.Body.setAngularVelocity(h.mb,h.mb.angularVelocity+tq/Iu*dt/60);",
                     "Matter.Body.setAngularVelocity(h.mb,h.mb.angularVelocity+tq/Iu*dt*dt/60);"),
    "M8_hwonly":    ("var tlim=SPR_TAU_G*GRAV*m*Math.min(rw2,rh2);",
                     "var tlim=SPR_TAU_G*GRAV*m*rw2;"),
}


def build(only=None):
    src = io.open(SRC, encoding="utf-8", newline="").read()
    if not os.path.isdir(OUT):
        os.makedirs(OUT)
    made = []
    for name, (a, b) in MUTATIONS.items():
        if only and name != only:
            continue
        n = src.count(a)
        assert n == 1, ("注入点不唯一（%d 处）—— 变异体无效，先修注入点：%s" % (n, name))
        p = os.path.join(OUT, name + ".html")
        io.open(p, "w", encoding="utf-8", newline="").write(src.replace(a, b))
        print("  %-13s ✓ 注入 1 处  %s" % (name, a[:56]))
        made.append(p)
    return made


def run(only=None):
    made = build(only)
    for p in made:
        out = subprocess.run([PY, "_verify_r60b.py", p], capture_output=True, text=True,
                             encoding="utf-8", errors="replace").stdout
        reds = [m.group(1) for m in re.finditer(r"^  FAIL (\S+)", out, re.M)]
        ok = re.findall(r"R60B_ALL_OK: (\w+)", out)
        print("%-13s %s  红：%s" % (os.path.basename(p), ok[-1] if ok else "?", " ".join(reds)))


if __name__ == "__main__":
    args = sys.argv[1:]
    if args and args[0] == "run":
        run(args[1] if len(args) > 1 else None)
    else:
        print("生成到 %s/ ：" % OUT)
        build(args[0] if args else None)
        print("（复验：%s _mut_r60b.py run）" % PY)
