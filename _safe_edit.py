# -*- coding: utf-8 -*-
"""_safe_edit.py —— 单文件大 HTML 的**原子安全编辑**工具。

## 为什么需要它（2026-11-26 的教训，用户问「为什么这一轮搞了这么久」）

那天的时间基本都花在返工上，四类事故都源于「直接改目标文件」：

  1. `io.open(p,"w")` 先截断文件，随后抛异常（一个 tuple 笔误）
     ⇒ **index.html 变成 0 字节**，只能从 git 恢复，7 项改动全部重做。
  2. 按**行号**插入函数，插到了外层函数的 `for` 闭合之后
     ⇒ 函数成了局部函数（`typeof xxx === 'undefined'`），要整块挪出来。
  3. 删一段代码时用锚点把相邻的 `walls(B);` 一起删掉
     ⇒ 三个判据红（物体不再被地面拦住）。
  4. 一次脚本里改 7 处，第 5 处断言失败 ⇒ 全部没生效，**从头再来**。

## 这个工具怎么根治

- **永不直接写目标文件**：改写 `.tmp` → 语法检查 → 通过了才 `os.replace` 原子替换。
  中途任何失败，原文件**一个字节都不会变**。
- **一次一处、断言唯一**：每条改动要求 `old` 在文件里**恰好出现 1 次**，否则当场报错并
  指出出现了几次（附上下文），不用等下一条才发现。
- **宁可什么都不做**：所有改动先在内存里全部应用成功，才落盘；任何一条失败 ⇒ 整体放弃。
- **自动备份**：落盘前把原文件存成 `<name>.bak-<时间戳>`，`--restore` 可一键回滚。

## 用法

  # 1) 只做语法检查（等价于 _syntax.py，但可指定任意文件）
  python _safe_edit.py --check index.html

  # 2) 应用一批改动（改动写在 JSON 里，避免命令行转义地狱）
  python _safe_edit.py --file index.html --patch patch.json

  patch.json = [
    {"old": "...原文...", "new": "...新文...", "tag": "改了什么"},
    ...
  ]

  # 3) 回滚到最近一次备份
  python _safe_edit.py --file index.html --restore

  # 4) 只看会不会成功，不写盘
  python _safe_edit.py --file index.html --patch patch.json --dry-run

## 配合的规矩（写进操作习惯）

- 改完只跑**相关判据**（几秒~1 分钟），全量回归留到提交前跑**一次**。
- 删代码用「带上下文的整段锚点」，不要只给一行；删完立刻 `--check`。
- 判据红先问「是不是我改出来的」：**用上一个 commit 的原版跑同一判据对照**。
  2026-11-26 就是这样确认 `_probe_r72.py` / `_diag_r109.py` 是既有 flaky 而不是新 bug。
"""
import argparse
import io
import json
import os
import re
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))


def read_text(path):
    with io.open(path, encoding="utf-8", newline="") as f:
        return f.read()


def write_text(path, text):
    with io.open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def syntax_ok(path):
    """用项目里的 _syntax.py 检查；它对 index.html 会分段做 node --check。"""
    checker = os.path.join(HERE, "_syntax.py")
    if not os.path.exists(checker):
        print("  ! 找不到 _syntax.py，跳过语法检查")
        return True
    r = subprocess.run([sys.executable, checker, path], cwd=HERE,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = (r.stdout or "") + (r.stderr or "")
    ok = "SYNTAX_ALL_OK: True" in out or "SYNTAX_ALL_OK:True" in out
    if not ok:
        tail = [x for x in out.split("\n") if x.strip()][-8:]
        print("  语法检查失败：")
        for x in tail:
            print("    " + x)
    return ok


def apply_patch(text, patches):
    """全部应用成功才返回新文本；任何一条失败抛 SystemExit（原文件不受影响）。"""
    for idx, p in enumerate(patches, 1):
        old, new = p.get("old", ""), p.get("new", "")
        tag = p.get("tag") or ("#%d" % idx)
        if not old:
            raise SystemExit("  第 %d 条（%s）：old 为空" % (idx, tag))
        cnt = text.count(old)
        if cnt != 1:
            print("  ✗ 第 %d 条（%s）：原文命中 %d 次（必须恰好 1 次）" % (idx, tag, cnt))
            if cnt == 0:
                head = old.strip().split("\n")[0][:80]
                print("    锚点首行：%s" % head)
            else:
                pos = 0
                for k in range(min(cnt, 3)):
                    pos = text.find(old, pos)
                    lo = max(0, pos - 70)
                    print("    上下文 %d：…%s…" % (k + 1, text[lo:pos + 60].replace("\n", "⏎")))
                    pos += 1
            raise SystemExit("  整体放弃，原文件未改动")
        text = text.replace(old, new, 1)
        print("  ✓ %d/%d %s" % (idx, len(patches), tag))
    return text


def backup(path):
    stamp = time.strftime("%Y%m%d-%H%M%S")
    dst = "%s.bak-%s" % (path, stamp)
    shutil.copy2(path, dst)
    return dst


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", default="index.html")
    ap.add_argument("--patch", help="JSON 文件：列表，每项 {old,new,tag}")
    ap.add_argument("--check", nargs="?", const="__self__", help="只做语法检查")
    ap.add_argument("--restore", action="store_true", help="回滚到最近一次 .bak-*")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    if a.check:
        target = a.file if a.check == "__self__" else a.check
        ok = syntax_ok(target)
        print("SYNTAX_ALL_OK: %s" % ok)
        return 0 if ok else 1

    path = a.file if os.path.isabs(a.file) else os.path.join(HERE, a.file)

    if a.restore:
        cands = sorted([f for f in os.listdir(os.path.dirname(path))
                        if f.startswith(os.path.basename(path) + ".bak-")])
        if not cands:
            print("没有可回滚的备份")
            return 1
        src = os.path.join(os.path.dirname(path), cands[-1])
        shutil.copy2(src, path)
        print("已回滚到 %s（%d 字节）" % (cands[-1], os.path.getsize(path)))
        return 0

    if not a.patch:
        print("需要 --patch 或 --check 或 --restore")
        return 2

    text = read_text(path)
    before_len = len(text)
    patches = json.loads(read_text(a.patch))
    print("原文 %d 字节，%d 条改动：" % (before_len, len(patches)))

    new_text = apply_patch(text, patches)
    print("改后 %d 字节（%+d）" % (len(new_text), len(new_text) - before_len))

    if a.dry_run:
        print("--dry-run：全部通过，未写盘")
        return 0

    # 先写临时文件，检查通过才原子替换 —— 这是「写坏文件」那一类事故的唯一解
    tmp = path + ".tmp-edit"
    write_text(tmp, new_text)
    if not syntax_ok(tmp):
        try:
            os.remove(tmp)
        except OSError:
            pass
        print("✗ 语法检查失败，**原文件未改动**")
        return 1

    bk = backup(path)
    os.replace(tmp, path)
    print("✓ 已落盘（备份 %s）" % os.path.basename(bk))
    return 0


if __name__ == "__main__":
    sys.exit(main())