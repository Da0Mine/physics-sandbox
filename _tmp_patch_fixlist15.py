# -*- coding: utf-8 -*-
"""R143-b：把 15 条 bug 清单条目按用户 2026-10-14 的逐条指示改状态（+ 部分加备注）。

改动面 = **两处数据**（都不是整块覆盖，只动那 15 行）：
  ① `_gen_bugfix.py` 的 `ROWS`（唯一真源）
  ② `index.html` 内联 `BUGFIX_LIST`（`js()` 单引号格式的数据行）
`bug_reports/bug_list.md` 是**提交档案**（无状态列）⇒ 不动；`bug_repro.html` 已不存在。

做法：**按 id 定位行 → 用「引号包住的 旧状态 + 旧备注」这对已知原文做精确替换**
（每行必须恰好命中 1 次、总数必须恰好 15 行），带断言、写盘前全量校验；失败则一个字节都不写。
"""
import io, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PY = os.path.join(HERE, "_gen_bugfix.py")
HTML = os.path.join(HERE, "index.html")

FIX_NOTE = "新版本复现过程中未发现有异常，可能在版本更新中已被修复"
PEND_NOTE = "未包含有效信息"
BAR = "\uff5c"          # ｜（全角竖线 —— 与既有 `机检:…｜R133f 已修复：…` 同一字符）

# id -> (新状态, 新备注)
NEW = {
    # ---- 已修复 + 追加「新版本未复现」结论（档位原文保留在行首，按 R132-11 只追加口径）----
    "1791343434232": ("已修复", "机检:检出异常" + BAR + FIX_NOTE),
    "1791305111884": ("已修复", "机检:检出异常" + BAR + FIX_NOTE),
    "1791304787274": ("已修复", "机检:无画面" + BAR + FIX_NOTE),
    "1791296117687": ("已修复", "机检:未检出异常" + BAR + FIX_NOTE),
    "1791280171429": ("已修复", "机检:检出异常" + BAR + FIX_NOTE),
    # ---- 已修复、用户**未要求**改备注 ⇒ 备注一个字不动（档位留在原样）----
    "1791279970830": ("已修复", "机检:检出异常"),
    "1791308255483": ("已修复", "机检:检出异常"),
    "1791308239180": ("已修复", "机检:检出异常"),
    "1791307989577": ("已修复", "机检:检出异常"),
    "1791306247429": ("已修复", "机检:无画面"),
    "1791305916635": ("已修复", "机检:检出异常"),
    # ---- 已修复、原备注为空 ⇒ 直接写结论（无档位前缀可留）----
    "1791127892592": ("已修复", FIX_NOTE),
    "1791043250702": ("已修复", FIX_NOTE),
    # ---- 待提交 + 「未包含有效信息」----
    "1791304943366": ("待提交", "机检:未检出异常" + BAR + PEND_NOTE),
    "1791295184655": ("待提交", "机检:检出异常" + BAR + PEND_NOTE),
}

# 旧值（从文件里实测抓出来的，用于断言「改的是我以为的那一行」）
OLD = {
    "1791343434232": ("待修复", "机检:检出异常"),
    "1791305111884": ("待修复", "机检:检出异常"),
    "1791304787274": ("待修复", "机检:无画面"),
    "1791296117687": ("待修复", "机检:未检出异常"),
    "1791280171429": ("待修复", "机检:检出异常"),
    "1791279970830": ("待修复", "机检:检出异常"),
    "1791308255483": ("待修复", "机检:检出异常"),
    "1791308239180": ("待修复", "机检:检出异常"),
    "1791307989577": ("待修复", "机检:检出异常"),
    "1791306247429": ("待修复", "机检:无画面"),
    "1791305916635": ("待修复", "机检:检出异常"),
    "1791127892592": ("待修复", ""),
    "1791043250702": ("待修复", ""),
    "1791304943366": ("待修复", "机检:未检出异常"),
    "1791295184655": ("待修复", "机检:检出异常"),
}


def patch(path, q, lo, hi_marker, label):
    txt = io.open(path, encoding="utf-8").read()
    lines = txt.split("\n")
    # 限定区间：只在这段里改（防同名 id 出现在别处被误伤）
    i0 = 0 if lo is None else next(i for i, l in enumerate(lines) if lo in l)
    i1 = len(lines) if hi_marker is None else next(i for i, l in enumerate(lines) if hi_marker in l and i > i0)
    done = {}
    for i in range(i0, i1):
        ln = lines[i]
        for cid, (ost, ont) in OLD.items():
            if (q + cid + q) not in ln:
                continue
            old_tail = re.escape(q + ost + q) + r"\s*,\s*" + re.escape(q + ont + q)
            n = len(re.findall(old_tail, ln))
            if n != 1:
                print("!! %s 第 %d 行 id=%s 的「旧状态+旧备注」命中了 %d 次（应为 1）"
                      % (label, i + 1, cid, n))
                return None, None
            nst, nnt = NEW[cid]
            new_tail = q + nst + q + ", " + q + nnt + q if q == '"' else q + nst + q + "," + q + nnt + q
            lines[i] = re.sub(old_tail, new_tail.replace("\\", "\\\\"), ln, count=1)
            done[cid] = i + 1
    return lines, done


def main():
    bad = 0
    # ---------- ① _gen_bugfix.py ----------
    lines, done = patch(PY, '"', "ROWS = [", "def ids_from_md", "_gen_bugfix.py")
    if lines is None:
        sys.exit(1)
    miss = sorted(set(NEW) - set(done))
    if miss:
        print("!! _gen_bugfix.py 未命中 %d 条：%s" % (len(miss), miss)); bad += 1
    if len(done) != 15:
        print("!! _gen_bugfix.py 命中 %d 条（应为 15）" % len(done)); bad += 1
    py_out = "\n".join(lines)

    # ---------- ② index.html 内联 ----------
    lines2, done2 = patch(HTML, "'", "var BUGFIX_LIST=[", None, "index.html")
    if lines2 is None:
        sys.exit(1)
    miss2 = sorted(set(NEW) - set(done2))
    if miss2:
        print("!! index.html 未命中 %d 条：%s" % (len(miss2), miss2)); bad += 1
    if len(done2) != 15:
        print("!! index.html 命中 %d 条（应为 15）" % len(done2)); bad += 1
    html_out = "\n".join(lines2)

    if bad:
        print("== 中止，未写盘 =="); sys.exit(1)

    io.open(PY, "w", encoding="utf-8", newline="\n").write(py_out)
    io.open(HTML, "w", encoding="utf-8", newline="\n").write(html_out)
    print("OK 两处各改 15 行：")
    for cid in NEW:
        print("   %s  %s -> %s   [py 行 %d / html 行 %d]"
              % (cid, OLD[cid][0], NEW[cid][0], done[cid], done2[cid]))


main()
