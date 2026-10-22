# -*- coding: utf-8 -*-
"""R143-c：把「已修复」条目备注里**最开始那段机检说明**删掉（用户 2026-10-14：
   「把那些修复列表里面，已修复的项目，备注里关于最开始机检的说明都删掉」）。

规则（只动**状态 == 已修复**且备注以 `机检:` 开头的行）：
  · 形如 `机检:<档位>｜<结论>`  ⇒ 去掉 `机检:<档位>｜`，**保留结论**（22 条）
  · 形如 `机检:<档位>`（无结论）⇒ 备注变**空串**（6 条）
  · 不含 `机检:` 的（`2.0版本已修复…` 2 条 + 本轮结论 2 条）⇒ **一个字不动**
  · 「待修复」89 条 / 「待提交」4 条 ⇒ **一律不动**（用户点名的是「已修复的项目」）

改动面 = 两处数据：
  ① `_gen_bugfix.py` 的 `ROWS`（唯一真源）→ ② `index.html` 内联 `BUGFIX_LIST`

★★**别按「行」替换**：`ROWS` 里有**跨行的元组**（备注太长时 Python 隐式拼接换行，实测
`1791279286977` 就是），按行匹配会当场失配。正解 = **全文找「引号包住的整段旧备注」**，
要求 ① 全文恰好 1 处、② 该处往前 400 字符内能找到这条的 id（防「备注文本恰好与别的条目相同」）。
带断言、写盘前全量校验，失败一个字节都不写。
"""
import io, os, sys, importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
PY = os.path.join(HERE, "_gen_bugfix.py")
HTML = os.path.join(HERE, "index.html")
BAR = "\uff5c"          # ｜

_buf, sys.stdout = sys.stdout, io.StringIO()
spec = importlib.util.spec_from_file_location("gbf", PY)
gbf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gbf)
sys.stdout = _buf
ROWS = gbf.ROWS

CH = {}
for r in ROWS:
    cid, st, note = r[0], r[2], r[3]
    if st == "已修复" and note.startswith("机检:"):
        CH[cid] = (note, note.split(BAR, 1)[1] if BAR in note else "")
print("待改 %d 条（%d 条保留结论 / %d 条变空串）"
      % (len(CH), sum(1 for _, n in CH.values() if n), sum(1 for _, n in CH.values() if not n)))
assert len(CH) == 28, "待改条数应为 28，实为 %d" % len(CH)
# ★先自检：备注里若含 ASCII 双引号，`"…"` 字面量假说不成立 ⇒ 直接停
badq = [c for c, (o, _) in CH.items() if '"' in o or "'" in o]
assert not badq, "有备注含 ASCII 引号，本脚本的字面量假说不成立：%s" % badq


def patch(path, q, nextrow, label):
    """★★两个坑，正解都不在「整段匹配」上：
    ① **同族条目的备注可以逐字相同**（实测 R133f 那 3 条一模一样 ⇒ 全文出现 3 次）⇒ 必须限定
       到「该 id 起点 → 下一个条目起点」的窗口；
    ② **长备注在源码里被拆成多段字符串**（Python 隐式拼接，实测 `1791279286977` 就是
       `"机检:…（第一段）"\n     "`freeEndOnly`…（第二段）"`）⇒ 「整段旧备注加一对引号」这种
       字面量**必然找不到**。
    ⇒ 正解 = 在窗口内对 **`"机检:` 这个前缀**动手，只删到「行内第一个结束引号」为止：
       有 `｜` ⇒ 留 `｜` 之后的（跨行的后半段字符串原样保留，Python 拼接后仍是完整结论）；
       无 `｜` ⇒ 两个引号贴在一起 = **空串**。"""
    txt = io.open(path, encoding="utf-8").read()
    n = 0
    for cid, (old, new) in CH.items():
        i = txt.index(q + cid + q)
        nxt = txt.find(nextrow, i)
        if nxt == -1:
            nxt = len(txt)
        seg = txt[i:nxt]
        tag = q + "机检:"
        c = seg.count(tag)
        if c != 1:
            print("!! %s id=%s 窗口内 `%s` 出现 %d 次（应为 1）" % (label, cid, tag, c))
            return None, None
        k = seg.index(tag)
        end = seg.find(q, k + 1)          # 备注的结束引号（跨行时 = 第一段结束）
        if end < 0:
            print("!! %s id=%s 找不到备注结束引号" % (label, cid))
            return None, None
        inner = seg[k + 1:end]
        head = inner.split(BAR, 1)[1] if BAR in inner else ""
        seg = seg[:k + 1] + head + seg[end:]
        txt = txt[:i] + seg + txt[nxt:]
        n += 1
    return txt, n


bad = 0
py_out, n1 = patch(PY, '"', '\n    ("', "_gen_bugfix.py")
if py_out is None:
    sys.exit(1)
if n1 != 28:
    print("!! _gen_bugfix.py 命中 %d（应为 28）" % n1); bad += 1

html_out, n2 = patch(HTML, "'", "\n  ['", "index.html")
if html_out is None:
    sys.exit(1)
if n2 != 28:
    print("!! index.html 命中 %d（应为 28）" % n2); bad += 1

if bad:
    print("== 中止，未写盘 =="); sys.exit(1)

io.open(PY, "w", encoding="utf-8", newline="\n").write(py_out)
io.open(HTML, "w", encoding="utf-8", newline="\n").write(html_out)
print("OK 两处各改 28 行：")
for cid in CH:
    o, nn = CH[cid]
    print("   %s  %r -> %r" % (cid, o[:30], nn[:30] if nn else ""))
