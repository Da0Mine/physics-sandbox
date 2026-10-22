# -*- coding: utf-8 -*-
"""测量 `_reg_all.sh core` 里每个探针的**单次**耗时，按耗时降序输出。

为什么不直接改 `_reg_all.sh` 加计时：
  · `_reg_all.sh` 含 `\\` 续行，改它有专门纪律（Edit / 字节级读写 + 必须跑 `bash -n`）；
  · 它是回归入口，不该为一个诊断需求动它。
⇒ 本脚本**只读** `_reg_all.sh` 解析出 CORE 列表，独立串行跑，自己计时。

★口径要点（读结果时必须知道）：
  1. 这里测的是**单次**耗时。而 `_reg_all.sh` 对「首次不绿」的套件会**重试 2 次**
     ⇒ 实际耗时 ≈ 单次 × 3（FAIL/STALE）或 × 2~3（FLAKY）。折算见输出末尾。
  2. 串行跑，一份输出一份数据（并发写同一文件会插 NUL，且抢 CPU 让耗时失真）。
  3. 探针可能写截图/临时文件 —— 串行安全；**期间禁止改任何探针**（bash 流式读取的老坑）。

用法：D:/python3.12.1/python.exe _time_core.py
输出：屏幕 + `_time_core.log`
"""
import io, os, re, subprocess, sys, time

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

PY = r"D:/python3.12.1/python.exe"
HERE = os.path.dirname(os.path.abspath(__file__))
REG = os.path.join(HERE, "_reg_all.sh")


def parse_list(name):
    """从 _reg_all.sh 里取出 NAME="a b c \\\n   d e" 这种（含续行）的变量。"""
    src = io.open(REG, encoding="utf-8").read()
    m = re.search(r'^%s="(.*?)"\s*$' % re.escape(name), src, re.M | re.S)
    if not m:
        return []
    words = m.group(1).replace("\\\n", " ").split()
    # ★必须过滤（2026-10-04 实测踩到）：`^CORE="(.*?)"\s*$` + DOTALL 在「变量定义后面还紧跟
    #   注释块」时，`.*?` 会越过变量的收尾引号、把注释里的词也吃进来
    #   （实测 CORE 真值 88 项被解析成 104 项，多出 16 个 `#` / `★★2026-…` 之类的词）。
    #   只保留形如 `_xxx.py` 的词 ⇒ 与 `_reg_all.sh` 自己的 for 循环逐项一致。
    return [w for w in words if re.match(r'^_\w+\.py$', w)]


def verdict_of(stdout_text):
    """与 _reg_all.sh 的 verdict() 同口径：取**最后一行**含 ALL_OK 的。"""
    lines = [l for l in stdout_text.split("\n") if "ALL_OK:" in l]
    if not lines:
        return "NORESULT"
    return "PASS" if "True" in lines[-1] else "FAIL"


def main():
    core = parse_list("CORE")
    print("CORE 列表项数 = %d（含磁盘上不存在的 MISS 项）" % len(core))

    rows = []
    total = 0.0
    for i, f in enumerate(core, 1):
        p = os.path.join(HERE, f)
        if not os.path.isfile(p):
            print("[%2d/%d] %8s  MISS  %s" % (i, len(core), "-", f), flush=True)
            rows.append((0.0, "MISS", f))
            continue
        t0 = time.time()
        try:
            r = subprocess.run([PY, p], cwd=HERE, capture_output=True, timeout=600)
            out = r.stdout.decode("utf-8", "replace") + r.stderr.decode("utf-8", "replace")
        except subprocess.TimeoutExpired:
            out = ""
        dt = time.time() - t0
        total += dt
        v = verdict_of(out)
        print("[%2d/%d] %7.1fs  %-8s  %s" % (i, len(core), dt, v, f), flush=True)
        rows.append((dt, v, f))

    print("\n" + "=" * 62)
    print("按耗时降序（前 25 项）：")
    for dt, v, f in sorted(rows, key=lambda x: -x[0])[:25]:
        print("  %7.1fs  %-8s  %s" % (dt, v, f))

    ran = [r for r in rows if r[1] != "MISS"]
    print("\n实跑项 %d / 全部 %d（MISS %d 项，0 耗时）"
          % (len(ran), len(rows), len(rows) - len(ran)))
    print("单次总耗时 = %.1f s = %.1f min" % (total, total / 60.0))

    # 折算 _reg_all.sh 的真实耗时：首次不绿的会重试 2 次
    retry = [r for r in ran if r[1] != "PASS"]
    extra = sum(r[0] * 2 for r in retry)      # 最坏：再跑 2 次
    print("其中首次不绿 %d 项（触发重试）：%s" % (len(retry), [r[2] for r in retry]))
    print("⇒ _reg_all.sh 实际耗时上界 ≈ %.1f s = %.1f min（含重试）"
          % (total + extra, (total + extra) / 60.0))

    io.open(os.path.join(HERE, "_time_core.log"), "w", encoding="utf-8", newline="\n").write(
        "\n".join("%7.2f\t%s\t%s" % r for r in sorted(rows, key=lambda x: -x[0])) + "\n")


main()
