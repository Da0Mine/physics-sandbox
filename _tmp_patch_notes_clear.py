# -*- coding: utf-8 -*-
"""R143-d：把「已修复」条目里**我自写的修复结论备注**全部清空（用户 2026-10-14 第三轮追加：
   「还有这里这种的，不要搞这么长段话，就直接已修复就行，**我没特意说备注的不要自己搞一大段备注**」）。

★用户指的是截图里那种 `R138 已修复：单端锚定的轻质弹簧不施加任何力 —— …`（我自作主张写的历史结论）。
⇒ **保留口径 = 用户点名给过备注原文的 9 条**：
   · 7 条 `新版本复现过程中未发现有异常，可能在版本更新中已被修复`（= 用户 R143-b 逐条口述的备注）
   · 2 条 `2.0版本已修复，需刷新网页加载新资源`（= 更早那轮用户「指定备注」，守卫 U8/U8b 一直钉着）
  其余「已修复」的备注**一律清空**（其中 6 条上轮 R143-c 已变空，本轮实际动 **17** 条）。

改动面 = 两处数据：① `_gen_bugfix.py` 的 `ROWS` → ② `index.html` 内联 `BUGFIX_LIST`
★★**两个坑沿用 R143-c 的结论**：
  ① **同族条目备注可逐字相同**（R132-11 那 8 条 / R133f 那 3 条）⇒ 不能全文找备注，
     必须限定到「该 id 起点 → 下一个条目起点」的窗口；
  ② **长备注在源码里被拆成多段字符串**（Python 隐式拼接）⇒ 只能按「状态字段之后的第一个引号」
     到「窗口内最后一个引号」定位整段，再整体抹掉。
"""
import io, os, sys, importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
PY = os.path.join(HERE, "_gen_bugfix.py")
HTML = os.path.join(HERE, "index.html")

KEEP = {"新版本复现过程中未发现有异常，可能在版本更新中已被修复",     # 用户点名（7 条）
        "2.0版本已修复，需刷新网页加载新资源"}                        # 历史指定备注（2 条）

_buf, sys.stdout = sys.stdout, io.StringIO()
spec = importlib.util.spec_from_file_location("gbf", PY)
gbf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gbf)
sys.stdout = _buf

CH = {}
for r in gbf.ROWS:
    cid, st, note = r[0], r[2], r[3]
    if st == "已修复" and note not in KEEP and note != "":
        CH[cid] = note
fx = [r for r in gbf.ROWS if r[2] == "已修复"]
print("已修复 %d 条 ⇒ 保留 %d（用户点名）/ 已空 %d / **本轮清空 %d**"
      % (len(fx), sum(1 for r in fx if r[3] in KEEP),
         sum(1 for r in fx if r[3] == ""), len(CH)))
assert len(CH) == 17, "本轮应清空 17 条，实为 %d" % len(CH)


def patch(path, q, nextrow, label):
    txt = io.open(path, encoding="utf-8").read()
    done = 0
    for cid, old in CH.items():
        i = txt.index(q + cid + q)
        nxt = txt.find(nextrow, i)
        if nxt == -1:
            nxt = len(txt)
        seg = txt[i:nxt]
        st_tag = q + "已修复" + q
        if seg.count(st_tag) != 1:
            print("!! %s id=%s 窗口内 `%s` 出现 %d 次" % (label, cid, st_tag, seg.count(st_tag)))
            return None, None
        sp = seg.index(st_tag)
        k = seg.index(q, sp + len(st_tag))     # 状态之后的第一个引号 = 备注起始引号
        e = seg.rindex(q)                      # 窗口内最后一个引号 = 备注结束引号
        if e <= k:
            print("!! %s id=%s 备注引号区间异常 k=%d e=%d" % (label, cid, k, e))
            return None, None
        inner = seg[k + 1:e]
        # 粗核对（★不能用 `old.split("\n")[0] in inner` —— 跨行条目的 inner 里含**源码换行+引号**，
        # 与 Python 解析后的整串不相等；用前 24 字符做前缀核对即可）
        if old and old[:24] not in inner:
            print("!! %s id=%s 抹除目标与预期不符：%r" % (label, cid, inner[:60]))
            return None, None
        seg = seg[:k + 1] + seg[e:]                       # ⇒ `""`
        txt = txt[:i] + seg + txt[nxt:]
        done += 1
    return txt, done


bad = 0
py_out, n1 = patch(PY, '"', '\n    ("', "_gen_bugfix.py")
if py_out is None:
    sys.exit(1)
if n1 != 17:
    print("!! _gen_bugfix.py 命中 %d（应为 17）" % n1); bad += 1

html_out, n2 = patch(HTML, "'", "\n  ['", "index.html")
if html_out is None:
    sys.exit(1)
if n2 != 17:
    print("!! index.html 命中 %d（应为 17）" % n2); bad += 1

if bad:
    print("== 中止，未写盘 =="); sys.exit(1)

io.open(PY, "w", encoding="utf-8", newline="\n").write(py_out)
io.open(HTML, "w", encoding="utf-8", newline="\n").write(html_out)
print("OK 两处各清空 17 条：")
for cid, old in CH.items():
    print("   %s  %r -> ''" % (cid, old[:46]))
