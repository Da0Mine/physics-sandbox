# -*- coding: utf-8 -*-
"""_syntax.py —— 内嵌 JS 语法体检（逐段 `new Function`）。

用途：改完 index.html 先跑它，**再**花时间起浏览器跑探针。理由：探针要靠页面里的函数
（mkBoundary / makeSpring / stepSprings …），一个花括号写错会让整页脚本整体不执行，
探针那边看到的却是「夹具建不起来 / 全场不动」这类**误导性**现象（R89 踩过）。

做法：把 <script> 段逐个抽出来交给 node 的 `new Function(src)` 编译（只编译、不执行，
所以不需要 DOM）。**必须逐段**：整页拼起来编译时，前一段的语法错会把后面所有段一起标红，
定位不到真正出问题的那一段。

用法： C:/Users/28024/.workbuddy/binaries/python/versions/3.13.12/python.exe _syntax.py [index.html]
"""
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
NODE = None
_nb = r"C:\Users\28024\.workbuddy\binaries\node\versions"
if os.path.isdir(_nb):
    for _d in sorted(os.listdir(_nb), reverse=True):      # 取版本号最大的那个（如 22.22.2-5）
        _p = os.path.join(_nb, _d, "node.exe")
        if os.path.isfile(_p):
            NODE = _p
            break
if not NODE:                                              # 兜底：系统 node
    NODE = r"C:\Program Files\nodejs\node.exe"

src = open(os.path.join(HERE, HTML), encoding="utf-8").read()
blocks = [(m.start(1), m.group(1))
          for m in re.finditer(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", src, re.S)]
print("%s: %d 个内联 <script> 段" % (HTML, len(blocks)))

bad = 0
for i, (off, body) in enumerate(blocks):
    if not body.strip():
        continue
    prog = ("try{ new Function(%s); console.log('OK'); }catch(e){ console.log('ERR '+e.message); }\n"
            % json.dumps(body))
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as f:
        f.write(prog)
        path = f.name
    try:
        out = subprocess.run([NODE, path], capture_output=True, text=True, encoding="utf-8")
        line = (out.stdout or out.stderr or "").strip()
    finally:
        os.unlink(path)
    line0 = src[:off].count("\n") + 1          # 段起点换算回 index.html 行号，便于直接跳过去
    if line.startswith("OK"):
        print("  段%-2d  OK    （index.html 第 %d 行起，%d 字符）" % (i, line0, len(body)))
    else:
        bad += 1
        print("  段%-2d  FAIL  （index.html 第 %d 行起）\n        %s" % (i, line0, line[:400]))

# ★★★R143 新增静态规则：**块注释被「三连星号斜杠」提前闭合**。
#   实测事故：注释里写「加粗标记 + 斜杠」会把 `/* ... */` 提前闭合，后面的中文当场变成代码。
#   而**语法检查抓不到** —— 因为 `形状/公式/参数` 恰好是合法的除法表达式（双星号还是幂运算符），
#   整个文件照样能 `new Function` 通过；症状是运行时 `ReferenceError: 形状 is not defined`
#   （页面里 `window.__scn` 直接不存在，所有存档判据一起假死）。
#   ⇒ 只能静态查：源码里**不允许出现**该三连字符。
TRIPLE = "*" + "*/"
hits = [i + 1 for i, ln in enumerate(src.splitlines()) if TRIPLE in ln]

if hits:
    bad += 1
    print("  静态规则 FAIL：块注释会被提前闭合（第 %s 行）" % ", ".join(map(str, hits[:6])))
else:
    print("  静态规则 OK    （无「三连星号斜杠」提前闭合块注释）")

print("SYNTAX_ALL_OK:", bad == 0)
sys.exit(1 if bad else 0)
