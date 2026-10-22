#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
_mut_r104ruler.py —— **尺子活体检验**（R104 收尾用）

背景：R104 收尾时 CORE 抓到 3 个回归，其中 2 个是「尺子过期」——判据守的是被 R104-7 **有意废止**
的旧契约（高中②恒 0）或依赖被改掉的**默认手感**（高中默认 ζ=0.71 吃掉自由振荡）。两条判据因此
被**重写/重定界**：

  · `_probe_r74.py` D2b  → 拆成 D2b / D2b2 / D2b3（新契约：D=2ζ√(kμ)；ζ=0⇒D=0；滑块=DIV⇒ζ=1）
  · `_probe_r94.py` B9   → 夹具隔离阻尼（cfg.damp0 ⇒ SETUP 里 S.damp=0）＋ B9′ 自证 S.damp==0

**改写过的判据不许是橡皮图章**。本脚本各做一次**定向变异**，证明它们仍能抓住真正的病：
  变异 A  `r74m_zeta0`  ：`springDamp` 的高中分支 `return 0`（= R104-7 被回退）
                           ⇒ 期望 **只红 D2b2 / D2b3**，其余 11 条全绿
  变异 B  `r94m_freeze` ：在 `stepSprings` 里把 `dirLock` 导轨的**轴向相对速度焊死**
                           （模拟「为了修抖动而冻结导轨」这类过度修正）
                           ⇒ 期望 **只红 B9（轴向仍自由）**，B10 仍绿

产品文件 `index.html` **全程不动**：变异体写到 `_dbg_r104x/`，探针用 `sys.argv[1]` 透传外部 HTML。

用法（必须用带 playwright 的解释器）：
    D:/python3.12.1/python.exe _mut_r104ruler.py
"""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "index.html")
OUT = os.path.join(HERE, "_dbg_r104x")

# --- 变异定义：(名字, 探针, [期望失败断言的 id 前缀], 期望失败条数, old, new) -----------------
MUTANTS = [
    (
        "r74m_zeta0",
        "_probe_r74.py",
        ["D2b2", "D2b3"],
        2,
        """  var z=d/SPR_HIGH_ZETA_DIV;
  var k=springKEff(B?B.ks:SPR_KS_DEF);
  return 2*z*Math.sqrt(k*springRedMass(h0,h1));""",
        "  return 0;   // MUTANT r74m：把 R104-7 退回「高中恒 0」",
    ),
    (
        "r94m_freeze",
        "_probe_r94.py",
        ["B9 竖直导轨轴向仍自由"],
        1,
        "    var vrel=springHostVel(h1,ux,uy, h1?B.e1.x:null,h1?B.e1.y:null)",
        """    // MUTANT r94m：把「导轨轴向自由度」焊死（模拟「为了修抖动而冻结导轨」的过度修正）
    if(B.dirLock&&h0&&h1&&h0.mb&&h1.mb){
      var _w=B.dirLock,__a=h0.mb,__b=h1.mb;
      var _va=__a.velocity.x*_w.ux+__a.velocity.y*_w.uy;
      var _vb=__b.velocity.x*_w.ux+__b.velocity.y*_w.uy;
      var _vm=(_va+_vb)/2;
      __a.velocity.x+=(_vm-_va)*_w.ux;__a.velocity.y+=(_vm-_va)*_w.uy;
      __b.velocity.x+=(_vm-_vb)*_w.ux;__b.velocity.y+=(_vm-_vb)*_w.uy;
    }
"""
        + "    var vrel=springHostVel(h1,ux,uy, h1?B.e1.x:null,h1?B.e1.y:null)",
    ),
]

OK = True
FAILED = []


def note(msg):
    print(msg)


def chk(name, cond, detail=""):
    global OK
    print("  %s %s%s" % ("OK  " if cond else "FAIL", name, (" | " + detail) if detail else ""))
    if not cond:
        OK = False
        FAILED.append(name)


def run_probe(probe, html, timeout=900):
    """跑探针（透传外部 HTML），返回 stdout。"""
    p = subprocess.run(
        [sys.executable, os.path.join(HERE, probe), html],
        cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        timeout=timeout,
    )
    return p.stdout.decode("utf-8", "replace")


def fail_ids(out):
    """抓 `  FAIL <id> ...` 行里的断言 id；同时回报 ALL_OK。"""
    ids = []

    def _grab(m):
        head = m.group("head")
        # 判词里带冒号的截到冒号前（如 "D2b3 R104-7：..." -> 保留整串，前缀匹配用）
        ids.append(head.strip())
        return ""

    re.sub(r"^  FAIL (?P<head>[^\n]+)$", _grab, out, flags=re.M)
    allok = re.search(r"_ALL_OK: (True|False)", out)
    return ids, (allok.group(1) if allok else None)


def main():
    if not os.path.exists(SRC):
        note("找不到 index.html（在 %s）" % HERE)
        return 2
    # 解释器守卫：探针要 playwright，本机只有 D:/python3.12.1/python.exe 装了。
    g = subprocess.run([sys.executable, "-c", "import playwright"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if g.returncode != 0:
        note("本解释器（%s）没有 playwright —— 请用：D:/python3.12.1/python.exe %s"
             % (sys.executable, os.path.basename(__file__)))
        return 2
    src = open(SRC, encoding="utf-8").read()
    os.makedirs(OUT, exist_ok=True)

    # ---- 0. 基线自证：改动前同一套必须全绿，否则变异的结论无从谈起 ----
    note("== 0. 基线（index.html）自证 ==")
    for probe, tag in (("_probe_r74.py", "R74_ALL_OK"), ("_probe_r94.py", "R94_ALL_OK")):
        out = run_probe(probe, SRC)
        ids, allok = fail_ids(out)
        chk("基线 %s 全绿（%s）" % (probe, tag), allok == "True",
            "ALL_OK=%s 失败=%s" % (allok, ids if ids else "无"))

    # ---- 1. 逐条变异 ----
    for name, probe, want_prefix, want_n, old, new in MUTANTS:
        note("\n== 变异 %s → %s ==" % (name, probe))
        if src.count(old) != 1:
            chk("变异写入点唯一（%s）" % name, False,
                "命中 %d 次，必须恰为 1 —— 改对地方才算真变异" % src.count(old))
            continue
        path = os.path.join(OUT, name + ".html")
        open(path, "w", encoding="utf-8", newline="").write(src.replace(old, new))
        chk("变异体已生成（产品文件未动）", True, os.path.relpath(path, HERE))

        out = run_probe(probe, path)
        ids, allok = fail_ids(out)
        chk("%s：探针报红（ALL_OK=False）" % name, allok == "False",
            "ALL_OK=%s 失败=%s" % (allok, ids))
        chk("%s：失败条数恰为 %d（不误伤邻居）" % (name, want_n), len(ids) == want_n,
            "实际 %d 条：%s" % (len(ids), ids))
        hit = all(any(i.startswith(p) for i in ids) for p in want_prefix)
        chk("%s：失败的是期望的靶子 %s" % (name, want_prefix), hit,
            "实际：%s" % ids)

    print("\n" + ("MUT_R104RULER_ALL_OK: True" if OK else "MUT_R104RULER_ALL_OK: False"))
    if FAILED:
        print("失败项：%s" % FAILED)
    return 0 if OK else 1


if __name__ == "__main__":
    sys.exit(main())
