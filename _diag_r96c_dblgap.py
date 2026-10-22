# -*- coding: utf-8 -*-
"""_diag_r96c_dblgap.py —— 诊断：`_verify_r57.py` 的 57-9（双击解散）为什么会 flaky。

现象（core 里偶发，单跑 3/3 绿，4 路并发时复现 1/4）：
    57-9) 双击整体 -> 解散，弹簧消失、k 和 x 各自回到画布上 | {'sp': 1, 'k': 0, 'x': 0}

产品侧的判定（`index.html` pointerup 的 `dblState` 分支）是**两个条件**：
    ds.body===B  &&  hypot(pointer-ds.x/ds.y) < 14px  &&  now - ds.t < **500ms**
其中 `now = performance.now()` 是**在页面里读的**（事件处理函数执行的那一刻）。

夹具侧的写法（`_verify_r57.py` 57-9）是：
    mouse.down(); mouse.up()        # 第一下
    wait_for_timeout(130)           # 墙钟等 130ms
    mid = evaluate("()=>[__SP.x,__SP.y]")   # ← 一次 CDP 往返，**无界**
    mouse.down(); mouse.up()        # 第二下

假说：那 130ms 是**名义**间隔；真正决定成败的是「页面处理第二个 pointerup 的时刻 − 处理第一个
pointerup 的时刻」。中间夹的那次 `evaluate` 在负载下可以耗掉几百毫秒 ⇒ 页面侧间隔冲破 500ms
⇒ 双击不成立。**这与被测产品无关，是夹具自己把两次点击拉开了。**

本诊断只量一件事：**页面自己记下的那两次点击的时间差**。
  臂 A（复刻夹具写法）：中间夹 evaluate；
  臂 B（把 evaluate 挪到两次点击之前）：中间不夹往返。
两臂都在同一份 index.html 上跑，比较 `gap_page_ms`。若 A 在负载下越过 500ms 而 B 不会，
假说成立，修法就是把 evaluate 挪出去（**只改测试**）。

用法： D:/python3.12.1/python.exe _diag_r96c_dblgap.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

# 在页面里挂一个只读记录器：记下每次 pointerdown/pointerup 的 performance.now()
REC = """()=>{
  window.__ev=[];
  document.addEventListener('pointerdown',function(){window.__ev.push(['d',performance.now()]);},true);
  document.addEventListener('pointerup',function(){window.__ev.push(['u',performance.now()]);},true);
  return true;
}"""
READ = "()=>window.__ev.slice()"


def pairs(ev):
    """把事件流折成『第1下的 up 时刻，第2下的 up 时刻』——两次点击各取 up，正是产品判定的时刻。"""
    us = [t for (k, t) in ev if k == "u"]
    return us


with Suite(viewport=(1400, 900)) as s:
    pg = s.page
    pg.goto(s.url)
    pg.wait_for_timeout(900)
    pg.evaluate(REC)

    N = 8
    gaps = {"A_repro": [], "B_fixed": []}

    for arm in ("A_repro", "B_fixed"):
        for i in range(N):
            pg.evaluate("()=>{window.__ev.length=0;}")
            x, y = 700, 300
            if arm == "A_repro":
                # 复刻 57-9：第一下 → 等 130ms → evaluate → 第二下
                pg.mouse.move(x, y); pg.mouse.down(); pg.mouse.up()
                pg.wait_for_timeout(130)
                pg.evaluate("()=>[0,0]")            # 夹具里读 __SP 位置那一次往返
                pg.mouse.move(x, y); pg.mouse.down(); pg.mouse.up()
            else:
                # 修法：位置读数挪到两次点击**之前**
                pg.evaluate("()=>[0,0]")
                pg.mouse.move(x, y); pg.mouse.down(); pg.mouse.up()
                pg.wait_for_timeout(130)
                pg.mouse.move(x, y); pg.mouse.down(); pg.mouse.up()
            pg.wait_for_timeout(200)
            us = pairs(pg.evaluate(READ))
            if len(us) >= 2:
                gaps[arm].append(us[1] - us[0])
            else:
                gaps[arm].append(float("nan"))

    print("=" * 96)
    print("页面侧「两次点击(up→up)」间隔 —— 产品双击窗 = 500ms")
    print("=" * 96)
    for arm, g in gaps.items():
        ok = [v for v in g if v == v]
        over = [v for v in ok if v >= 500.0]
        print("臂 %-9s n=%d  最大=%8.1fms  最小=%6.1fms  越界(>=500ms)=%d/%d  明细=%s"
              % (arm, len(g), max(ok) if ok else -1, min(ok) if ok else -1,
                 len(over), len(ok), ["%.0f" % v for v in g]))
    a = [v for v in gaps["A_repro"] if v == v]
    b = [v for v in gaps["B_fixed"] if v == v]
    print("\n结论：A 最大 %.1fms vs B 最大 %.1fms  ⇒ %s"
          % (max(a) if a else -1, max(b) if b else -1,
             "假说成立：夹具把两次点击拉开是 flaky 的根因" if a and b and max(a) > max(b) * 1.5
             else "未复现差异 —— 需要在更高负载下再量"))
    print("PAGEERRORS:", s.pageerrors[:2])
