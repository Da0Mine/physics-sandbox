# -*- coding: utf-8 -*-
"""量「只有无效信息的 bug 记录」到底有多少条（用完即弃的调查脚本）。

口径：名字里含「无有效信息」的，再拆三档 ——
  pure  = 名字**没有**括号补充、且备注里**没有**修复说明  ⇒ 真正「只有无效信息」
  paren = 名字带括号补充（如「你」无有效信息（字母乱飞））⇒ 其实含线索
  fixed = 已标注 R137 修复说明 ⇒ 已经产生有效信息
"""
import io
import re
from collections import Counter


class Perm(dict):
    def __missing__(self, k):
        return ""


src = io.open("_gen_bugfix.py", encoding="utf-8").read()
i = src.index("ROWS = [")
j = src.index("\n]", i)
ns = Perm()
exec(src[i:j + 2] + "\n", ns)
rows = [tuple(r) for r in ns["ROWS"]]
print("解析到 =", len(rows))

pure, paren, fixed = [], [], []
for r in rows:
    bid, name, st, note = r[0], r[1], r[2], (r[3] if len(r) > 3 else "")
    if "无有效信息" not in name:
        continue
    if re.search(r"无有效信息[（(]", name):
        paren.append((bid, name, st, note))
    elif st == "已修复" or "R137" in str(note):
        fixed.append((bid, name, st, note))
    else:
        pure.append((bid, name, st, note))

print("\n[★] 纯「无有效信息」 =", len(pure))
for r in pure:
    print("   ", r[0], r[1], "|", r[2], "|", str(r[3])[:30])
print("\n[◇] 名字带括号补充 =", len(paren))
for r in paren:
    print("   ", r[0], r[1], "|", r[2])
print("\n[◇] 已带修复说明 =", len(fixed))
for r in fixed:
    print("   ", r[0], r[1], "|", r[2])
print("\npure 状态分布:", dict(Counter(r[2] for r in pure)))
print("pure 里备注为空的:", sum(1 for r in pure if not str(r[3]).strip()))
io.open("_tmp_pure_ids.txt", "w", encoding="utf-8").write(
    "\n".join(r[0] for r in pure))
print("ids -> _tmp_pure_ids.txt")
