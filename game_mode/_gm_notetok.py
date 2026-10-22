# -*- coding: utf-8 -*-
"""注释删减的**硬校验**：剥掉注释后，两个文件的「非注释内容」必须逐字一致。

## 为什么需要它

「删注释」是唯一一类**看起来零风险、实则不可逆**的改动：删错一行真因/口径，
将来改这段代码的人（很可能就是下一个会话的我）会**踩同一个坑再返工一次**。
行数比对、语法校验都不够 —— 语法校验对注释根本不敏感（`_gm_syntax.py` 照样
报 `ALL_OK: True`），行级「代码行一致」也漏掉**同一行内代码与注释混排**的情况。

⇒ 唯一够硬的判据：**把两边的注释都剥掉、空白规范化之后，字符流必须逐字相同。**

## 实现要点（为什么不是随手一个正则）

JS 里 `//` 与 `/* */` 会出现在**字符串、模板串**内部；`'\\''` 这类转义还会让
朴素的引号配对跑偏。所以这里是一个**五态词法扫描**：
`code / '…' / "…" / `…` / line-cmt / block-cmt`，字符串态处理 `\\` 转义。

★正则字面量 `/…/` **不特殊处理** —— 两边用**同一个**扫描器，误判对两侧是对称的
⇒ 只要「非注释内容」没被改动，结果仍然逐字一致。这不影响本工具的结论强度。

★规范化口径：**折叠全部连续空白为一个空格**（成一条 token 流）。
  理由见 `norm()` 的注释：删注释必然会留下不同数量的空格（取决于原注释两侧有没有空格），
  不折叠就会假红；而空白多寡不改变 JS 语义，所以这是"判执行相关内容"的正确口径。

用法：
  D:/python3.12.1/python.exe _gm_notetok.py --selftest             # 自检（含 6 个陷阱样例）
  D:/python3.12.1/python.exe _gm_notetok.py <改前.html> <改后.html>
    ⇒ 末行 `NOTETOK_OK` / `NOTETOK_DIFF @ 字符N: 前/后`
"""
import argparse
import io
import sys


def strip_comments(s):
    """五态词法扫描：注释替换成单个空格，其余原样保留（换行保留）。"""
    out = []
    i, n = 0, len(s)
    st = "code"
    while i < n:
        c = s[i]
        if st == "code":
            if c == "/" and i + 1 < n and s[i + 1] == "/":
                st = "line"; out.append(" "); i += 2; continue
            if c == "/" and i + 1 < n and s[i + 1] == "*":
                st = "block"; out.append(" "); i += 2; continue
            if c == "'":
                st = "sq"; out.append(c); i += 1; continue
            if c == '"':
                st = "dq"; out.append(c); i += 1; continue
            if c == "`":
                st = "tpl"; out.append(c); i += 1; continue
            out.append(c); i += 1; continue
        if st in ("sq", "dq", "tpl"):
            out.append(c)
            if c == "\\" and i + 1 < n:
                out.append(s[i + 1]); i += 2; continue
            if (st == "sq" and c == "'") or (st == "dq" and c == '"') or (st == "tpl" and c == "`"):
                st = "code"
            i += 1; continue
        if st == "line":
            if c == "\n":
                st = "code"; out.append("\n")
            i += 1; continue
        if st == "block":
            if c == "*" and i + 1 < n and s[i + 1] == "/":
                st = "code"; i += 2; continue
            if c == "\n":
                out.append("\n")
            i += 1; continue
    return "".join(out)


def norm(t):
    """折叠**全部**连续空白为一个空格 —— 即成一条"token 流"。

    ★为什么必须折叠：`strip_comments()` 把注释换成**一个空格**（不换会粘连 token，
    如 `a/*c*/b` → `ab`）。于是「注释两侧原有的空格」会原样留着：
    `a /*c*/ b` 剥完是 **3** 个空格、`a/*c*/b` 剥完是 **1** 个。
    删注释时这两种都合法 ⇒ 若不折叠就会**假红**。
    ★折叠的代价：字符串内部的连续空白变化会被漏检（`'a  b'` → `'a b'`）。
    这是**有意接受**的 —— 本尺子判的是「执行相关内容一字未动」，
    而空白多寡不改变 JS 语义。
    """
    return " ".join(t.split())


def canon(path):
    with io.open(path, "r", encoding="utf-8", newline="") as f:
        return norm(strip_comments(f.read()))


SELFTEST = [
    ("var a=1; // tail\n", "var a=1;\n"),
    ("var s='http://x'; /* c */ var b=2;\n", "var s='http://x';  var b=2;\n"),
    ("var s=\"a/*b*/c\";\n", "var s=\"a/*b*/c\";\n"),
    ("var t=`x//y`;\n", "var t=`x//y`;\n"),
    ("var e='don\\'t'; // x\n", "var e='don\\'t';\n"),
    ("/* multi\n   line */var z=3;\n", "var z=3;\n"),
]


def selftest():
    bad = 0
    for idx, (src, want) in enumerate(SELFTEST):
        got = norm(strip_comments(src))
        exp = norm(want)
        ok = got == exp
        if not ok:
            bad += 1
        print("  样例 %d %s ｜ got=%r want=%r" % (idx, "OK" if ok else "★FAIL", got, exp))
    print("VERDICT: %s" % ("NOTETOK_SELFTEST_OK" if bad == 0 else "NOTETOK_SELFTEST_FAIL"))
    return 0 if bad == 0 else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("a", nargs="?")
    ap.add_argument("b", nargs="?")
    ap.add_argument("--selftest", action="store_true")
    A = ap.parse_args()
    if A.selftest:
        sys.exit(selftest())
    if not A.a or not A.b:
        print("用法：_gm_notetok.py <改前> <改后>  或  --selftest")
        sys.exit(2)
    x, y = canon(A.a), canon(A.b)
    if x == y:
        # 顺带给出 token 流量级，便于判断真的在处理产品而不是空文件
        print("去注释 token 流一致：%d 字符" % len(x))
        print("VERDICT: NOTETOK_OK")
        sys.exit(0)
    n = min(len(x), len(y))
    k = next((i for i in range(n) if x[i] != y[i]), n)
    lo = max(0, k - 60)
    print("★首个差异 @ 字符 %d / 共 前%d 后%d" % (k, len(x), len(y)))
    print("  前：…%s" % x[lo:k + 60])
    print("  后：…%s" % y[lo:k + 60])
    print("VERDICT: NOTETOK_DIFF")
    sys.exit(1)


if __name__ == "__main__":
    main()
