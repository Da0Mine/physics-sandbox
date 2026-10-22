# -*- coding: utf-8 -*-
"""注释块「整块外移」：把 index.html 里 ≥N 行的**纯注释块**原文搬进 NOTES_MOVED.md，
产品里原位只留**一行指针**。

## 为什么这里破例用脚本改产品

本项目纪律是「改产品一律 Edit 逐条改，禁脚本整文件重写」（L048：`io.open(P,"w").write(...)`
整文件重写封装踩过坑）。本次例外由用户拍板：≥10 行的块共 **269 块 / 4836 行 / 488 KB**
（占全文 29%），手工编辑要 ~270 次、跨多轮，出错面反而更大。

## 双重硬校验（两者都在**写盘之前**算完；任一不过 ⇒ 一个字都不写）

① **唯一性**：每块按**行号切片**取出（天然唯一），再断言这段原文在源文件里
   **恰好出现 1 次**。
② **执行内容一字未动**：改前/改后各自跑 `_gm_notetok.norm(strip_comments())`
   —— 去注释 + 折叠空白后的 token 流必须**逐字节相等**。
   ★为什么够硬：指针本身也是注释，剥完与原文的纯注释块一样都归一成空；
   而所有**代码**（含混排行里的代码）若被动过，token 流必然不等。

## 附带产物

* `_backups/index_<日期>_pre-notemove_<md5前8>.html` —— 原文件逐字节副本（脚本自己落）。
* `NOTES_MOVED.md` —— 原文存档，用 `<<<NM-#### BEGIN` / `>>>NM-#### END` 包夹
  （**不用代码围栏**：注释里可能出现 ``` 或 ~~~，围栏会串味）。
* `_gm_notemove_<tag>.txt` —— 本次报告。

## 用法

    D:/python3.12.1/python.exe _gm_notemove.py --dry
    D:/python3.12.1/python.exe _gm_notemove.py --apply --min 10 [--limit N] [--tag t2]

`--limit N` = 只搬**体量最大的 N 块**（分档推进时用）。
跑完请照常补跑 `_gm_syntax.py` + 全量回归。
"""
import argparse
import hashlib
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from _gm_notetok import strip_comments, norm  # noqa: E402

SRC = os.path.join(HERE, "index.html")
DOC = os.path.join(HERE, "NOTES_MOVED.md")
BACKUPS = os.path.join(HERE, "_backups")
POINTER_TOKEN = "★[外移 "          # 记数用


def scan(src):
    """五态词法扫描，返回 (stripped, states)。

    stripped 与 `_gm_notetok.strip_comments` **逐字相同**（`main()` 开头断言）。
    states[k] = 第 k 行（0-based）**开头**时的状态，取值 code/sq/dq/tpl/line/block。
    """
    out = []
    states = ["code"]
    st = "code"
    i, n = 0, len(src)
    while i < n:
        c = src[i]
        if st == "code":
            if c == "/" and i + 1 < n and src[i + 1] == "/":
                st = "line"; out.append(" "); i += 2; continue
            if c == "/" and i + 1 < n and src[i + 1] == "*":
                st = "block"; out.append(" "); i += 2; continue
            if c == "'":
                st = "sq"; out.append(c); i += 1; continue
            if c == '"':
                st = "dq"; out.append(c); i += 1; continue
            if c == "`":
                st = "tpl"; out.append(c); i += 1; continue
            out.append(c)
            if c == "\n":
                states.append(st)
            i += 1; continue
        if st in ("sq", "dq", "tpl"):
            out.append(c)
            if c == "\\" and i + 1 < n:
                if src[i + 1] == "\n":      # 续行：也要记一行，否则 states 与 lines 错位
                    states.append(st)
                out.append(src[i + 1]); i += 2; continue
            if (st == "sq" and c == "'") or (st == "dq" and c == '"') or (st == "tpl" and c == "`"):
                st = "code"
            if c == "\n":
                states.append(st)
            i += 1; continue
        if st == "line":
            if c == "\n":
                st = "code"; out.append("\n"); states.append(st)
            i += 1; continue
        if st == "block":
            if c == "*" and i + 1 < n and src[i + 1] == "/":
                st = "code"; i += 2; continue
            if c == "\n":
                out.append("\n"); states.append(st)
            i += 1; continue
    return "".join(out), states


def find_blocks(lines, stripped):
    """与 `_tmp_nt_blocks.py` 同一套「并块」规则（连续纯注释行成块，块内空行允许）。

    ★`stripped` 是**整个字符串**，必须先按行切开 —— 直接 `stripped[k]` 取到的是
    **第 k 个字符**（2026-10-09 首跑就这么写错了：块数 748 vs 正确的 1707，
    挑出的"块"其实是随机代码行；是校验②（token 流不等）在写盘前把它拦下的）。
    """
    sl = stripped.split("\n")
    assert len(sl) == len(lines), "行数错位：%d vs %d" % (len(sl), len(lines))
    is_pure = [sl[k].strip() == "" for k in range(len(lines))]
    blocks = []
    k = 0
    while k < len(lines):
        if not is_pure[k] or lines[k].strip() == "":
            k += 1; continue
        s = k; last = k
        while k < len(lines):
            if is_pure[k] and lines[k].strip() != "":
                last = k; k += 1
            elif (is_pure[k] and lines[k].strip() == "" and k + 1 < len(lines)
                  and is_pure[k + 1] and lines[k + 1].strip() != ""):
                k += 1                       # 块内空行
            else:
                break
        seg = lines[s:last + 1]
        blocks.append({
            "s": s + 1, "e": last + 1, "n": last - s + 1,
            "chars": sum(len(x) + 1 for x in seg),
            "text": "\n".join(seg),
        })
    return blocks


def sanitize_head(line):
    h = line.strip()
    h = h.replace("*/", "* /").replace("/*", "/ *")
    h = re.sub(r"\s+", " ", h)
    return h[:48]


def existing_max_nid(doc_path):
    if not os.path.exists(doc_path):
        return 0
    with io.open(doc_path, "r", encoding="utf-8", newline="") as f:
        ids = re.findall(r"NM-(\d{4})", f.read())
    return max([int(x) for x in ids]) if ids else 0


def existing_batches(doc_path):
    if not os.path.exists(doc_path):
        return 0
    with io.open(doc_path, "r", encoding="utf-8", newline="") as f:
        return len(re.findall(r"^## 第 \d+ 批", f.read(), re.M))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--min", type=int, default=10)
    ap.add_argument("--limit", type=int, default=0, help="0=全部")
    ap.add_argument("--tag", default="run1")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--doc", default=DOC)
    ap.add_argument("--src", default=SRC)
    A = ap.parse_args()

    report = []

    def out(s=""):
        print(s)
        report.append(s)

    src = io.open(A.src, "r", encoding="utf-8", newline="").read()
    lines = src.split("\n")
    stripped_ref = strip_comments(src)
    stripped, states = scan(src)
    if stripped != stripped_ref:
        out("★扫描器与 _gm_notetok.strip_comments 不一致 —— 拒绝继续（先修工具）")
        out("VERDICT: NOTEMOVE_TOOLBAD")
        _dump(A, report); return 2
    if len(states) != len(lines):
        out("★states(%d) 与 lines(%d) 错位 —— 拒绝继续" % (len(states), len(lines)))
        out("VERDICT: NOTEMOVE_TOOLBAD")
        _dump(A, report); return 2

    blocks = find_blocks(lines, stripped)
    sel = [b for b in blocks if b["n"] >= A.min]
    sel.sort(key=lambda b: -b["chars"])
    if A.limit:
        sel = sel[:A.limit]
    sel.sort(key=lambda b: b["s"])       # 按行号升序切

    out("源：%s" % os.path.basename(A.src))
    out("改前：%d 行 / %d 字符 / %d 字节  md5=%s"
        % (len(lines) - 1, len(src), len(src.encode("utf-8")),
           hashlib.md5(src.encode("utf-8")).hexdigest()))
    out("注释块共 %d 块；≥%d 行 = %d 块（本次选 %d 块）"
        % (len(blocks), A.min, len([b for b in blocks if b["n"] >= A.min]), len(sel)))
    out("-" * 96)

    # ---- 逐块判「能否安全外移」：块必须以 code 态进出（自带开合） ----
    movers, skips = [], []
    for b in sel:
        b_start = states[b["s"] - 1]
        b_after = states[b["e"]] if b["e"] < len(states) else "code"
        if b_start != "code" or b_after != "code":
            skips.append((b, "非自包含（进入态=%s / 离开态=%s）" % (b_start, b_after)))
        else:
            movers.append(b)

    # ---- 唯一性断言 ----
    for b in movers:
        cnt = src.count(b["text"])
        if cnt != 1:
            skips.append((b, "原文出现 %d 次（应为 1）" % cnt))
    movers = [b for b in movers if not any(b is x for x, _ in skips)]

    # ---- 约束：只搬「整行都在注释里」的块；指针不引入新代码 ----
    base = existing_max_nid(A.doc)
    inplace = []            # (s_idx, e_idx, newline) 0-based 闭区间
    entries = []
    for i, b in enumerate(movers, base + 1):
        nid = "NM-%04d" % i
        indent = re.match(r"^[ \t]*", lines[b["s"] - 1]).group(0)
        head = sanitize_head(lines[b["s"] - 1])
        ptr = ("%s/* %s%s] 原 L%d-%d（%d 行）→ NOTES_MOVED.md ｜ 首行：%s */"
               % (indent, POINTER_TOKEN, nid, b["s"], b["e"], b["n"], head))
        inplace.append((b["s"] - 1, b["e"] - 1, ptr))
        entries.append((nid, b))

    # ---- 在内存里拼出新文件 ----
    drop = {}
    for s_i, e_i, ptr in inplace:
        drop[s_i] = (e_i, ptr)
    new_lines = []
    k = 0
    while k < len(lines):
        if k in drop:
            e_i, ptr = drop[k]
            new_lines.append(ptr)
            k = e_i + 1
        else:
            new_lines.append(lines[k])
            k += 1
    new_src = "\n".join(new_lines)

    # ---- 校验②：执行内容一字未动 ----
    a_tok, b_tok = norm(stripped_ref), norm(strip_comments(new_src))
    same = (a_tok == b_tok)
    # ★期望值是「**原本就有**的指针 + 本次新增」——只写 len(entries) 会让"复跑"假红
    #   （文件里已有上次外移留下的指针 ⇒ 计数对不上）。2026-10-09 首跑踩过。
    pre_ptr = src.count(POINTER_TOKEN)
    want_ptr = pre_ptr + len(entries)
    got_ptr = new_src.count(POINTER_TOKEN)

    out("本次拟外移 %d 块 / %d 行 / %d 字符；跳过 %d 块"
        % (len(entries), sum(b["n"] for _, b in entries),
           sum(b["chars"] for _, b in entries), len(skips)))
    for b, why in skips:
        out("  SKIP L%d-%d（%d 行）：%s" % (b["s"], b["e"], b["n"], why))
    out("校验① 唯一性：%d 块全部「原文恰好 1 次」" % len(entries))
    out("校验② 去注释 token 流：改前 %d 字符 / 改后 %d 字符 ⇒ %s"
        % (len(a_tok), len(b_tok), "**逐字节相等**" if same else "★不等"))
    out("指针计数：期望 %d / 实得 %d" % (want_ptr, got_ptr))
    new_bytes = len(new_src.encode("utf-8"))
    out("改后预估：%d 行 / %d 字符 / %d 字节（−%d 字节）"
        % (len(new_lines) - 1, len(new_src), new_bytes, len(src.encode("utf-8")) - new_bytes))
    out("-" * 96)

    if not same or got_ptr != want_ptr:
        out("★校验未过 ⇒ **一个字都不写**")
        out("VERDICT: NOTEMOVE_DIFF")
        _dump(A, report); return 1
    if not entries:
        out("没有可外移的块（可能已经搬过了）")
        out("VERDICT: NOTEMOVE_IDENT")
        _dump(A, report); return 0
    if not A.apply:
        out("（--dry 模式，未写盘）")
        out("VERDICT: NOTEMOVE_DRYRUN")
        _dump(A, report); return 0

    # ---- 备份（逐字节副本）再写盘 ----
    md5 = hashlib.md5(src.encode("utf-8")).hexdigest()
    if not os.path.isdir(BACKUPS):
        os.makedirs(BACKUPS)
    bkp = os.path.join(BACKUPS, "index_%s_pre-notemove_%s.html"
                       % ("20261009", md5[:8]))
    with io.open(bkp, "w", encoding="utf-8", newline="") as f:
        f.write(src)
    out("备份 → _backups/%s" % os.path.basename(bkp))

    tmp = A.src + ".notemove.tmp"
    with io.open(tmp, "w", encoding="utf-8", newline="") as f:
        f.write(new_src)
    os.replace(tmp, A.src)

    # ---- 存档（追加式） ----
    batch = existing_batches(A.doc) + 1
    head_new = (u""
                if os.path.exists(A.doc) else
                u"# 从 game_mode/index.html 外移的注释原文\n\n"
                u"> **规则**：index.html 里对应位置只留一行指针\n"
                u"> `/* ★[外移 NM-####] 原 Lx-y（n 行）→ NOTES_MOVED.md ｜ 首行：… */`；\n"
                u"> 本文件保存**原文一字不改**。查找：搜 `NM-0123`，或按原行号搜 `L17920`。\n"
                u">\n"
                u"> **为什么外移**：注释占 index.html 全文 59%（约 1.0 MB），其中 ≥10 行的块\n"
                u"> 就有 269 块 / 488 KB。整块搬出后，产品里只留指针，改代码时不必吞下整片散文；\n"
                u"> 原文随时可在本文件按 NM 号取回。\n\n")
    with io.open(A.doc, "a", encoding="utf-8", newline="") as f:
        f.write(head_new)
        f.write(u"## 第 %d 批（2026-10-09，≥%d 行，%d 块）\n\n" % (batch, A.min, len(entries)))
        for nid, b in entries:
            f.write(u"### %s ｜ 原 L%d-%d ｜ %d 行 ｜ %d 字符\n\n"
                    % (nid, b["s"], b["e"], b["n"], b["chars"]))
            f.write(u"<<<%s BEGIN\n" % nid)
            f.write(b["text"])
            f.write(u"\n>>>%s END\n\n" % nid)
    out("存档 → %s（第 %d 批，%s 起）" % (os.path.basename(A.doc), batch, entries[0][0]))
    out("改后 md5=%s" % hashlib.md5(new_src.encode("utf-8")).hexdigest())
    out("VERDICT: NOTEMOVE_OK")
    _dump(A, report)
    return 0


def _dump(A, report):
    p = os.path.join(HERE, "_gm_notemove_%s.txt" % A.tag)
    with io.open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(report) + "\n")
    print("报告 -> %s" % os.path.basename(p))


if __name__ == "__main__":
    sys.exit(main())
