# -*- coding: utf-8 -*-
"""_r115_del_roll.py —— R115：把「滚动摩擦」整条链从 index.html 里删干净（一次性改动脚本）。

用户原话（2026-09-22）：「大概是引入了滚动摩擦导致的问题，把滚动摩擦的参数调节删了，
回退回之前没有滚动摩擦的相关圆的运动代码，就只留一个调节摩擦系数的」。
AskUserQuestion 追问后确认：**两个模式都有问题**；范围 = **只删滚动摩擦，保留高中「滚就是滚」**。

删（R91① 的全部）：
  · `/* ---- R91 滚动摩擦 + 高中纯滚动 ---- */` 注释块里 ① 的部分
  · `wRollEff()`、`ROLL_GRIP_SLIP`、`applyWRoll()`（含其行注释）
  · stepMatter 子步循环里的 `applyWRoll(BW,false);` 调用
保留（R91②）：`highPureRoll()` —— 用户明确选了「只删滚动摩擦」。

★为什么用 shell/python 脚本而不是逐段 Edit：`applyWRoll` 函数体 60+ 行、内含 `{`/`}`/字符串/
注释，逐段 Edit 要精确复制上百行文本；改成**两个唯一锚点之间的整段切除**后，
区间边界由锚点保证，出错面小得多。
★必须 binary 读写：本文件是 **CRLF**，文本模式会把它整体转成 LF（整份 diff 失真，且
`_reg_all.sh` 里那条「CRLF 多行锚点必须带 \r\n」的教训就是这么来的）。锚点全部落在**单行内**，
所以不带换行符也能唯一定位。
"""
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(HERE, sys.argv[1] if len(sys.argv) > 1 else "index.html")

src = io.open(P, "rb").read().decode("utf-8")
orig = src

# ---------------------------------------------------------------- ① 主切段
A = "/* ---- R91（用户⑦拍板）滚动摩擦 + 高中纯滚动"
B = "// R91②：高中纯滚动约束"
NEW = (
    "/* ---- 高中纯滚动（R91② **保留**）；R91① 滚动摩擦已于 R115 **整体移除** ----------\r\n"
    "   ★R115（用户 2026-09-22）：「大概是引入了滚动摩擦导致的问题，把滚动摩擦的参数调节删了，\r\n"
    "     回退回之前没有滚动摩擦的相关圆的运动代码，就只留一个调节摩擦系数的」。\r\n"
    "     追问确认：两个模式都有问题；范围 = 只删滚动摩擦、保留「滚就是滚」。\r\n"
    "   已删（R91① 全套）：滚动摩擦参数定义 / 面板读数 / 参数写入 / 「本体」映射 / 参数面板行 /\r\n"
    "     逐物配对表渲染分支；它的生效值函数；每子步对 ω 做衰减的那个消费函数；\r\n"
    "     纯滚动门限常量；stepMatter 子步循环里的调用；pairOv 三兄弟的第三字段 roll。\r\n"
    "   保留（R91②）：下面的 highPureRoll —— 它不是摩擦，是纯滚动的**运动学约束**\r\n"
    "     （只写 ω、不改速度），用户明确选了「只删滚动摩擦」。\r\n"
    "   ⇒ 圆的摩擦调节现在**只剩 μ 一个旋钮**。\r\n"
    "   ⇒ ★副作用（已告知用户）：纯滚动从此**没有任何耗散通道** —— 大学模式默认 air=0（R73-C\r\n"
    "     用户要求）+ Matter 的滑动摩擦对「接触点无相对滑移」的纯滚动不产生切向冲量\r\n"
    "     ⇒ 理想的球会一直滚下去（想让它停就调 μ 或空气阻力）。 */\r\n"
)
ia = src.index(A)
ib = src.index(B, ia)
assert ib > ia, "锚点顺序错"
src = src[:ia] + NEW + src[ib:]

# ---------------------------------------------------------------- ② 调用点
pat = re.compile(r"[ \t]*applyWRoll\(BW,false\);[ \t]*\r?\n")
src, n = pat.subn("", src)
assert n == 1, "applyWRoll 调用点命中 %d 次（期望 1）" % n

# ---------------------------------------------------------------- ③ 残留自检
# ★只看**代码行**：本轮为留档写下的大量 R115 注释里会提到被删符号的名字（「已删：xyz()」），
#   全文子串匹配会把它们算成残留 —— 那是仪器假阳性，不是删漏了。
def code_only(s):
    out = []
    for ln in s.splitlines():
        t = ln.strip()
        if t.startswith("//") or t.startswith("*") or t.startswith("/*"):
            continue
        i = ln.find("//")
        out.append(ln[:i] if i >= 0 else ln)
    return "\n".join(out)


code = code_only(src)
bad = []
for tok in ("wRollEff", "ROLL_GRIP_SLIP", "applyWRoll", "B.wRoll", "wroll:"):
    if tok in code:
        bad.append(tok)
leave = []
for tok in ("function highPureRoll(B){", "wfrict"):
    if tok not in code:
        leave.append(tok)
if bad:
    print("!! 代码里仍有残留：%s" % bad)
    sys.exit(2)
if leave:
    print("!! 误删了应当保留的：%s" % leave)
    sys.exit(3)

io.open(P, "wb").write(src.encode("utf-8"))
print("R115_DEL_ROLL_OK  删除 %d 字节（%d → %d）" % (len(orig) - len(src), len(orig), len(src)))
print("  保留自检通过：highPureRoll / wfrict 都在")
