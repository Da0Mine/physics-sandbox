# -*- coding: utf-8 -*-
"""_mut_r106h.py —— 变异活体检验（R106-8 光滑铰链扯线）。

纪律（§0.2）：改判据/加修复后必须造**命中该判据守护的失败模式**的变异体，证明判据还有牙齿，
且**只红靶子、不红邻居**。做法：在 index.html 的**临时副本**上打变异（产品文件一字不动），
用 `_diag_r106h.py <变异副本>` 跑，比对失败集合。

变异体（各打一个通道）：
  M1  退回 springSyncEnds 的「未锚端 = 已锚端」对齐   ⇒ 靶子 H2a/H2b/H3/H3b/H5b 必须红
  M2  退回 _freeTk 的 `&&!B.hinge`（铰链又走通用跟随）⇒ ★**冗余通道**：只关它仍应全绿
      （决定性实验 M2b 已证明：两条都关 ⇒ d=317.7px）。故 M2 **期望全绿**，用来登记
      「这条通道不是判据守护者」，而不是「判据没牙」。
  M2b ★决定性：**两条通道同时关** ⇒ 必须红（证明根因确实是「自由端不跟随旋转」）
  M3  SPR_MID_ZONE 退回 80                            ⇒ 不是本探针的靶子（应保持全绿）
                                                        —— 用来证明「判据只咬它守护的那个模式」

用法：D:/python3.12.1/python.exe _mut_r106h.py
"""
import os
import re
import subprocess
import sys
import shutil

PY = r"D:/python3.12.1/python.exe"
SRC = "index.html"
TMP = "_mut_r106h_tmp.html"

ALIGN_OLD = """  if(B.hinge&&(B.anc[0]||B.anc[1])&&!(B.anc[0]&&B.anc[1])){
    var k=B.anc[0]?0:1;                       // k = 已锚的那一端
    var src=(k===0)?B.e0:B.e1,dst=(k===0)?B.e1:B.e0;
    dst.x=src.x;dst.y=src.y;
  }
"""
FREETK_OLD = "&&(h0||h1)&&!(h0&&h1)&&!B.hinge){"
FREETK_NEW = "&&(h0||h1)&&!(h0&&h1)){"

MUTS = [
    ("M1 未锚端对齐退回", [(ALIGN_OLD, "")], "red"),
    ("M2 _freeTk 又让铰链走（冗余通道）", [(FREETK_OLD, FREETK_NEW)], "green"),
    ("M2b ★两条通道同时关（决定性）", [(ALIGN_OLD, ""), (FREETK_OLD, FREETK_NEW)], "red"),
    ("M3 SPR_MID_ZONE 退回 80", [("var SPR_MID_ZONE=30;", "var SPR_MID_ZONE=80;")], "green"),
]


def run(html):
    r = subprocess.run([PY, "_diag_r106h.py", html], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    out = r.stdout
    fails = re.findall(r"^\s*FAIL\s+(\S+)", out, re.M)
    ok = re.search(r"DIAG_R106H_ALL_OK: (\w+)", out)
    return (ok.group(1) if ok else "?"), fails


def main():
    base_ok, base_fails = run(SRC)
    print("=" * 74)
    print("基线 %s : ALL_OK=%s  失败=%d" % (SRC, base_ok, len(base_fails)))
    print("=" * 74)
    if base_fails:
        print("!! 基线就不干净，先修基线：", base_fails)
        sys.exit(1)

    allgood = True
    for name, patches, expect in MUTS:
        with open(SRC, "r", encoding="utf-8", newline="") as f:
            s = f.read()
        bad = False
        for old, new in patches:
            o = old.replace("\n", "\r\n")
            n = new.replace("\n", "\r\n")
            c = s.count(o)
            if c != 1:
                print("!! %-30s 变异点 count=%d（期望 1）⇒ 变异没生效，结论无效" % (name, c))
                bad = True
                break
            s = s.replace(o, n)
        if bad:
            allgood = False
            continue
        with open(TMP, "w", encoding="utf-8", newline="") as f:
            f.write(s)
        try:
            ok, fails = run(TMP)
            print("\n--- %s ---" % name)
            print("    ALL_OK=%s  失败 %d 条" % (ok, len(fails)))
            for x in fails:
                print("      · " + x)
            if expect == "green":
                if fails:
                    print("    ★ 意外红了 ⇒ 判据咬到了不该咬的东西")
                    allgood = False
                else:
                    print("    ✓ 保持全绿（判据只咬它守护的模式 / 已登记为冗余通道）")
            else:
                if not fails:
                    print("    !! 变异后仍全绿 ⇒ 判据没牙！")
                    allgood = False
                else:
                    print("    ✓ 靶子红了（判据有牙）")
        finally:
            if os.path.exists(TMP):
                os.remove(TMP)

    print("\nMUT_R106H_ALL_OK:", allgood)


if __name__ == "__main__":
    main()
