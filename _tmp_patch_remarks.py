# -*- coding: utf-8 -*-
"""把 _gen_bugfix.py 里第二批 42 行的备注 "录屏待分析" 换成「机检档位」。

★纪律：
  - **只改备注，不改状态**（状态继续「未判定」——机器预筛 ≠ 人工判定）。
  - 逐行精确替换，断言「恰好改了 42 行」，改完打印对照。
  - newline='\n'（Windows 翻成 \r\n 会让后续 Edit 的多行锚点全失配）。
"""
import io, json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
GEN = os.path.join(HERE, "_gen_bugfix.py")
AN = os.path.join(HERE, "_buganalysis2.json")

an = {x["id"].split("_")[0]: x for x in json.load(io.open(AN, encoding="utf-8"))}
assert len(an) == 42, len(an)


def remark(r):
    if not r or not r.get("ok"):
        return "机检:解析失败"
    if r.get("empty"):
        return "机检:无画面"
    return "机检:检出异常" if (r.get("flags") or []) else "机检:未检出异常"


src = io.open(GEN, encoding="utf-8", newline="").read()
assert "\r" not in src, "源文件含 CR，先查换行"
lines = src.split("\n")

pat = re.compile(r'^(\s*\("(\d{13})", ".*", "未判定", ")录屏待分析("\),)$')
changed, table = 0, []
for i, ln in enumerate(lines):
    m = pat.match(ln)
    if not m:
        continue
    bid = m.group(2)
    assert bid in an, "清单无此编号：" + bid
    rk = remark(an[bid])
    lines[i] = m.group(1) + rk + m.group(3)
    changed += 1
    table.append((bid, rk, " | ".join(an[bid].get("flags") or [])[:60]))
assert changed == 42, "改了 %d 行（应为 42）" % changed

out = "\n".join(lines)
assert len(out) > 8000, len(out)
assert '"未判定", "录屏待分析"' not in out, "还有残留的旧备注"
io.open(GEN, "w", encoding="utf-8", newline="\n").write(out)

from collections import Counter
c = Counter(t[1] for t in table)
print("已改 %d 行；档位分布：%s" % (changed, dict(c)))
for bid, rk, fl in table:
    print("  %s  %-12s %s" % (bid, rk, fl))
