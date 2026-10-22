# -*- coding: utf-8 -*-
"""字节级改 _reg_all.sh 的 R132-10o 注释块（口径同步 10v 的机检档位）。
★必须保持 LF-only；写完自查 CR/LF，并跑 bash -n。
"""
import io, os

P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_reg_all.sh")
raw = io.open(P, "rb").read()
assert b"\r" not in raw, "文件本来就不是 LF-only，先查清再动"
t = raw.decode("utf-8")

OLD = """#     U6 行数==86；**U6b 前 42 行必须是第二批**（状态「未判定」∧备注「录屏待分析」∧首末编号
#     对得上 ∧顺序同 bug_list.md）——防「并进来了但插错位置」；U7 状态分布 = 未判定 42 /
#     待修复 41 / 已修复 2 / 待提交 1（**且 len(st)==4**，防冒出第五种状态）；U9 拆成
#     「空备注 41 ∧ 录屏待分析 42」；U10 唯一 86。
#   ★★该批**录屏尚未下载分析 ⇒ 状态只能写「未判定」，绝不能写「待修复」**——写「待修复」
#     等于凭空断言 bug 存在（记忆 §五：没量过就不下结论）。
"""
NEW = """#     U6 行数==86；**U6b 前 42 行必须是第二批**（状态「未判定」∧备注 ∈ 机检档位三选一 ∧首末
#     编号对得上 ∧顺序同 bug_list.md）——防「并进来了但插错位置」；U7 状态分布 = 未判定 42 /
#     待修复 41 / 已修复 2 / 待提交 1（**且 len(st)==4**，防冒出第五种状态）；U9 =「空备注 41 ∧
#     机检档位 检出 20 / 未检出 18 / 无画面 4」（三数取自 `_buganalysis2.json`，42/42 ok）；U10 唯一 86。
#   ★★该批**状态只能写「未判定」，绝不能写「待修复」**——写「待修复」等于凭空断言 bug 存在
#     （记忆 §五：没量过就不下结论）；备注只写**机器预筛档位**（`_an_bugs.py`），不许冒称人工判定。
#     42 条录屏已全部下载（~207 MB）并机器预筛 ⇒ 检出异常 20 / 未检出异常 18 / 录屏无画面 4。
"""

OLD2 = """#     真产品 5/5 绿、变异体 5/5 红 —— 新增的 U7b 有牙。"""
NEW2 = """#     真产品 6/6 绿（含新增 U9b 档位分布）、变异体 6/6 红 —— 新批次的尺子有牙。"""

for a, b, tag in ((OLD, NEW, "10v 注释块"), (OLD2, NEW2, "变异体行")):
    n = t.count(a)
    assert n == 1, "%s 命中 %d 次（应为 1）" % (tag, n)
    t = t.replace(a, b)

out = t.encode("utf-8")
assert b"\r" not in out
io.open(P, "wb").write(out)
print("已写回 _reg_all.sh：%d -> %d 字节" % (len(raw), len(out)))
print("CR=%d  LF=%d" % (out.count(b"\r"), out.count(b"\n")))
