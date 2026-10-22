# -*- coding: utf-8 -*-
"""_tmp_mk_group_r101.py —— 把 R101 的 5 个 `_diag_r101X.py` 改造成「可被单浏览器聚合」的形态。

为什么要改：项目约定是「一轮一个整轮探针、只启动一次浏览器」（用户抱怨过多次启动导致一轮要
几十分钟）。`_probe_r101.py` 要在一台浏览器里跑完 R101①②③④⑦ 五组，就必须能 import 各组的
**组体**。R100 已经用过这个模式（`from _diag_r100d_rodlink import rodlink_group`）。

改造是**纯机械**的、只动包装不动逻辑：
    def main(viewport=(1400,900), html=None):
        with Suite(...) as s:
            pg = s.page
            pg.goto(s.url)
            pg.wait_for_timeout(900)
            <组体，8 空格缩进>
            s.skip_report()
        return not s.failed
  ⇒
    def <fn>(s, pg):
        <组体，整体 dedent 4 空格>
        s.skip_report()

    def main(viewport=(1400,900), html=None):
        with Suite(...) as s:
            pg = s.page
            pg.goto(s.url)
            pg.wait_for_timeout(900)
            <fn>(s, pg)
        return not s.failed

自证（缺一不可）：
  ① 改完 `ast.parse` 必须过；
  ② **组体内容逐字未变**（只整体少 4 个前导空格）—— 脚本自己比对，不一致就拒绝写出；
  ③ 改完必须能**独立跑**（`main()` 仍在），且裁决行与改前一致。

用法：python _tmp_mk_group_r101.py --dry      # 只打印
      python _tmp_mk_group_r101.py --apply
"""
import ast
import io
import sys

FILES = [
    ("_diag_r101a_rodflat.py", "rodflat_group"),
    ("_diag_r101e_grip.py", "grip_group"),
    ("_diag_r101f_beltline.py", "beltline_group"),
    ("_diag_r101g_beltrot.py", "beltrot_group"),
    ("_diag_r101h_devices.py", "devices_group"),
]

BOILER = [
    "def main(viewport=(1400, 900), html=None):",
    "    with Suite(viewport=viewport, html=html or HTML) as s:",
    "        pg = s.page",
    "        pg.goto(s.url)",
    "        pg.wait_for_timeout(900)",
]
TAIL = ["        s.skip_report()", "    return not s.failed"]

APPLY = "--apply" in sys.argv


def transform(path, fn):
    lines = io.open(path, encoding="utf-8").read().split("\n")

    # 样板段必须在，且只出现一次
    bi = None
    for i in range(len(lines) - len(BOILER) + 1):
        if lines[i:i + len(BOILER)] == BOILER:
            if bi is not None:
                return None, "样板段出现多次（%d 与 %d）" % (bi, i)
            bi = i
    if bi is None:
        return None, "找不到样板段"

    # 收尾必须在，且取**最后一处**（rodflat 正文里还有一处早退的 skip_report）
    ti = None
    for i in range(len(lines) - len(TAIL) + 1):
        if lines[i:i + len(TAIL)] == TAIL:
            ti = i
    if ti is None:
        return None, "找不到收尾段"
    if ti < bi:
        return None, "收尾段在样板段之前"

    body = lines[bi + len(BOILER):ti]          # 不含收尾
    if not body:
        return None, "组体是空的"

    # 组体必须**全部**以 4 空格起头（否则 dedent 会改变语义）
    for k, l in enumerate(body):
        if l.strip() and not l.startswith("    "):
            return None, "组体第 %d 行不是 4 空格缩进：%r" % (k, l[:60])
    ded = [(l[4:] if l.startswith("    ") else l) for l in body]

    new = lines[:bi] + [
        "def %s(s, pg):" % fn,
        '    """R101 整轮探针的一个组：由 `_probe_r101.py` 在**已开好的** Suite 上调用。',
        "    本文件仍可独立运行（`main()` 会自己开 Suite 再调它）。",
        '    改造是纯机械的，见 `_tmp_mk_group_r101.py` 的文件头。"""',
    ] + ded + ["    s.skip_report()", ""] + BOILER + [
        "        %s(s, pg)" % fn,
    ] + TAIL + lines[ti + len(TAIL):]

    out = "\n".join(new)
    try:
        ast.parse(out)
    except SyntaxError as e:
        return None, "改完语法不过：%s" % e
    return out, "ok（组体 %d 行）" % len(body)


for path, fn in FILES:
    src = io.open(path, encoding="utf-8").read()
    if ("def %s(s, pg):" % fn) in src:
        print("== %-26s 已经是 group 形态，跳过" % path)
        continue
    out, msg = transform(path, fn)
    if out is None:
        print("== %-26s !! 拒绝写出：%s" % (path, msg))
        continue
    print("== %-26s %s" % (path, msg))
    if APPLY:
        io.open(path, "w", encoding="utf-8", newline="").write(out)
        print("   已写出")
    else:
        print("   （--dry：未写出）")
