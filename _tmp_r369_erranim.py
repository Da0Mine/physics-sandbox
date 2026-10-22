# -*- coding: utf-8 -*-
"""_tmp_r369_erranim.py —— 验 Error 提示的**匀速**上浮（用户：不要「上浮→卡顿→再消失」）。

做法：在页面里直接调 `errTip`，按**真实时间**等间隔采样 `.errtip` 的屏幕 top，
比较每段位移 —— 匀速 ⇒ 各段近似相等；旧缓动 ⇒ 第一段很大、中间一段几乎为 0。
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
N = 8

def run(pg, n=N):
    pg.evaluate("()=>{var o=document.querySelectorAll('.errtip');for(var i=0;i<o.length;i++)o[i].remove();window.__s=[];}")
    pg.evaluate("()=>{window.__t0=performance.now();errTip(700,400,'Error');return 1;}")
    xs = []
    for i in range(n):
        pg.wait_for_timeout(int(1700 / n))
        xs.append(pg.evaluate("()=>{var e=document.querySelector('.errtip');"
                              "if(!e)return null;var r=e.getBoundingClientRect();"
                              "return {t:performance.now()-window.__t0,y:r.top,o:getComputedStyle(e).opacity};}"))
    return xs

with Rig(html=HTML, viewport=(1400, 900)) as r:
    pg = r.page
    pg.evaluate("()=>1")
    xs = [x for x in run(pg) if x]
    print("采样 (ms, top, opacity)：")
    for x in xs:
        print("   %7.1f  top=%8.2f  α=%s" % (x["t"], x["y"], x["o"]))
    steps = [xs[i+1]["y"] - xs[i]["y"] for i in range(len(xs)-1)]
    print("每段位移：%s" % "  ".join("%.2f" % s for s in steps))
    if steps:
        mag = [abs(x) for x in steps]
        # 匀减速判据：①逐段位移**单调递减**（容 15% 测量噪声）②**没有任何一段反弹**
        #   （旧版就是「先上浮 → 中段塌到 0.90px → 再反弹回 13.43px」，正是用户说的卡顿）
        dec = all(mag[i] >= mag[i+1]*0.85 for i in range(len(mag)-1))
        norev = all(mag[i+1] <= mag[i]*1.10 for i in range(len(mag)-1))
        print("每段位移(绝对值)：%s" % "  ".join("%.2f" % m for m in mag))
        print("逐段递减=%s  无反弹=%s  ⇒ %s" % (dec, norev,
              "**匀减速** ✔" if (dec and norev) else "非匀减速/有卡顿 ✘"))
    print("TMP_R369_DONE")
